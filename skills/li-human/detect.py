#!/usr/bin/env python3
"""
detect.py - a five-check panel that scores how machine-written a draft looks.

What this is:  five local heuristics modelled on the signals public AI
detectors actually measure - sentence-length variation, concreteness, stock
vocabulary, typographic fingerprint, and voice. Every score is computed on
your machine from the text alone. Nothing is uploaded.

What this is NOT:  GPTZero, Originality, Copyleaks, Winston or Turnitin.
It does not call their APIs and it cannot promise their verdict. It catches
the things they all key on, which is why fixing them tends to move their
numbers too - but the only honest claim is the one on this line.

Each check returns a HUMAN score from 0 to 100. Higher is better.

Usage
  python3 detect.py draft.txt
  pbpaste | python3 detect.py -
  python3 detect.py draft.txt --json
  python3 detect.py before.txt after.txt      # compare two drafts
"""

import argparse
import json
import os
import re
import statistics
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
LEX = os.path.join(HERE, "slop.json")
sys.path.insert(0, HERE)
from structures import find_tells  # noqa: E402

SENT_RE = re.compile(r"[^.!?\n]+[.!?]*")
WORD_RE = re.compile(r"[A-Za-z']+")
CONTRACTIONS = re.compile(r"\b\w+'(?:s|t|re|ve|ll|d|m)\b", re.IGNORECASE)
PRONOUNS = re.compile(r"\b(i|me|my|mine|we|us|our|you|your)\b", re.IGNORECASE)
NUMBERS = re.compile(r"\b\d[\d,.]*%?\b|\$\d")
# Names: "Claude", and camel case like ChatGPT, GitHub, LinkedIn and YouTube.
# A name inside a hashtag or a handle is not a specific: hashtag walls are a tell.
PROPER = re.compile(r"(?<![.!?]\s)(?<!^)(?<![#@])\b[A-Z][a-z](?:[a-z]+|[a-z]*[A-Z][A-Za-z]*)\b", re.MULTILINE)
# "five times" is as concrete as "5 times". "one" is left out: it is a pronoun
# far more often than a number.
NUMBER_WORDS = re.compile(
    r"\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|"
    r"twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|"
    r"hundred|thousand|million|billion|dozen)\b", re.IGNORECASE)


def clamp(n):
    return max(0.0, min(100.0, n))


def scale(value, human, machine):
    """Map value onto 0-100 where `human` -> 100 and `machine` -> 0."""
    if human == machine:
        return 50.0
    return clamp((value - machine) / (human - machine) * 100)


def words(text):
    return WORD_RE.findall(text)


# BURSTINESS needs this many sentences to count in full. Fewer, and its score
# is pulled toward a neutral 50: six sentences can't show a rhythm.
BURST_FULL_AT = 10


def check_burstiness(text):
    """Sentence-length variation. Advisory: shown, never decisive.

    Essay-style model prose writes even sentences, which is where this check
    comes from. LinkedIn-style model posts don't: they're full of one-line
    fragments and vary more than people do (tests/li-human: 0.53 for the AI
    posts, 0.46 for the human ones). So it counts toward the mean only, it
    can't be the weakest signal that blocks a PASS, and short posts get
    pulled toward neutral.
    """
    # Every sentence counts, "It did." too: dropping short ones threw away
    # exactly the variation people write.
    lens = [len(s.split()) for s in SENT_RE.findall(text) if s.split()]
    if len(lens) < 4:
        return 50.0, "too short to judge"
    mean = statistics.mean(lens)
    cv = statistics.pstdev(lens) / mean if mean else 0
    raw = scale(cv, human=0.70, machine=0.22)
    weight = min(1.0, len(lens) / BURST_FULL_AT)
    score = 50 + (raw - 50) * weight
    detail = f"variation {cv:.2f} across {len(lens)} sentences (want 0.55+)"
    if weight < 1:
        detail += f", {len(lens)} of {BURST_FULL_AT} needed to count in full"
    return score, detail


SPEC_FULL_AT = 80


def check_specificity(text):
    """Numbers, names and concrete nouns. Slop is abstract."""
    w = words(text)
    if len(w) < 25:
        return 50.0, "too short to judge"
    per100 = 100 / len(w)
    hits = (len(NUMBERS.findall(text)) + len(NUMBER_WORDS.findall(text))
            + len(set(PROPER.findall(text))))
    density = hits * per100
    raw = scale(density, human=6.0, machine=0.5)
    # A 40-word take with no numbers isn't abstract, it's short. Pull short
    # posts toward neutral the way BURSTINESS does.
    weight = min(1.0, len(w) / SPEC_FULL_AT)
    score = 50 + (raw - 50) * weight
    detail = f"{hits} concrete markers, {density:.1f} per 100 words (want 4+)"
    if weight < 1:
        detail += f", {len(w)} of {SPEC_FULL_AT} words needed to count in full"
    return score, detail


def check_slop(text, lex):
    """Stock vocabulary density against the lexicon."""
    w = words(text)
    if not w:
        return 50.0, "empty"
    hits, found = 0, []
    # Longest first, and blank each match out, so "delve into" counts once
    # and not twice ("delve into" and "delve").
    scan = text
    for entry in sorted(lex["words"] + lex["phrases"],
                        key=lambda e: len(e["find"]), reverse=True):
        pattern = re.compile(r"\b" + re.escape(entry["find"]).replace(r"\ ", r"\s+") + r"\b",
                             re.IGNORECASE)
        n = len(pattern.findall(scan))
        if n:
            hits += n
            found.append(entry["find"])
            scan = pattern.sub(lambda m: " " * len(m.group(0)), scan)
    density = hits * 100 / len(w)
    score = scale(density, human=0.0, machine=4.0)
    detail = f"{hits} stock terms, {density:.1f} per 100 words"
    if found:
        detail += " (" + ", ".join(sorted(found)[:4]) + (", ..." if len(found) > 4 else "") + ")"
    return score, detail


def check_fingerprint(text):
    """Characters a phone keyboard does not produce."""
    invisible = sum(1 for c in text if unicodedata.category(c) == "Cf")
    em = text.count("—")
    curly = sum(text.count(c) for c in "‘’“”")
    ellip = text.count("…")
    nbsp = sum(text.count(c) for c in "   ")
    total = invisible * 4 + em * 2 + curly + ellip + nbsp
    per1k = total * 1000 / max(len(text), 1)
    score = scale(per1k, human=0.0, machine=12.0)
    detail = (f"{invisible} invisible, {em} em dash, {curly} curly quote, "
              f"{ellip} ellipsis, {nbsp} hard space")
    return score, detail


def check_voice(text, lex):
    """Contractions, person, and the shapes models default to."""
    w = words(text)
    if len(w) < 25:
        return 50.0, "too short to judge"
    per100 = 100 / len(w)
    contractions = len(CONTRACTIONS.findall(text)) * per100
    person = len(PRONOUNS.findall(text)) * per100
    found = find_tells(text, lex)
    tells = sum(t["count"] for t in found)
    names = [t["id"] for t in found]
    bullets = [len(b.split()) for b in re.findall(r"(?m)^\s*[-*•]\s+(.+)$", text)]
    uniform = (len(bullets) >= 3 and statistics.pstdev(bullets) < 1.6)
    score = (scale(contractions, human=3.0, machine=0.0) * 0.35
             + scale(person, human=8.0, machine=1.0) * 0.35
             + clamp(100 - tells * 22) * 0.30)
    if uniform:
        score -= 12
        names.append("uniform-bullets")
    detail = (f"{contractions:.1f} contractions, {person:.1f} personal pronouns "
              f"per 100 words, {tells} structural tell(s)")
    if names:
        detail += " [" + ", ".join(names) + "]"
    return clamp(score), detail


TELLS_BLOCK_PASS = 2

CHECKS = ["BURSTINESS", "SPECIFICITY", "SLOP DENSITY", "FINGERPRINT", "VOICE"]
# The checks that can block a PASS on their own. See check_burstiness.
DECISIVE = ["SPECIFICITY", "SLOP DENSITY", "FINGERPRINT", "VOICE"]


def plain(text):
    """The text as a reader sees it, for every check but FINGERPRINT.

    Curly quotes, em dashes and the ellipsis character are scored once, in
    FINGERPRINT. Left in, they would also hide words and shapes from the
    other checks: "Here’s the thing" is not the straight-quoted phrase in
    the lexicon, "it’s" is not a contraction to a straight-quote regex, and
    "It’s not just X — it’s Y" slips past the tell it is the textbook case of.
    """
    text = text.translate(str.maketrans({"‘": "'", "’": "'",
                                         "“": '"', "”": '"'}))
    text = text.replace("…", "...")
    return re.sub(r"\s*—\s*", ", ", text)


def spoken(text):
    """Lines broken mid-sentence, read as the one sentence they are.

    Scripts are written one beat per line. A line that ends on a comma, or on
    no punctuation with the next line carrying on in lower case, is one
    sentence: scoring every beat as its own sentence makes any script look
    machine-even.
    """
    out = []
    for line in text.split("\n"):
        prev = out[-1].rstrip() if out else ""
        nxt = line.lstrip()
        if prev and nxt and (prev.endswith(",")
                             or (prev[-1] not in ".!?:;" and nxt[0].islower())):
            out[-1] = prev + " " + nxt
        else:
            out.append(line)
    return "\n".join(out)


def run(text, lex):
    results = {}
    seen = spoken(plain(text))
    results["BURSTINESS"] = check_burstiness(seen)
    results["SPECIFICITY"] = check_specificity(seen)
    results["SLOP DENSITY"] = check_slop(seen, lex)
    results["FINGERPRINT"] = check_fingerprint(text)
    results["VOICE"] = check_voice(seen, lex)
    scores = [results[c][0] for c in CHECKS]
    decisive = [results[c][0] for c in DECISIVE]
    # The weakest check drags the verdict: a detector only needs one signal.
    # BURSTINESS counts toward the mean but can't be that one signal.
    overall = statistics.mean(scores) * 0.6 + min(decisive) * 0.4
    verdict = "PASS" if overall >= 70 and min(decisive) >= 55 else (
        "REVIEW" if overall >= 50 else "FLAGGED")
    # Two or more structural tells and the draft can't PASS, whatever the
    # numbers say. In the test set (tests/li-human), no human post had two;
    # over half the AI posts did. One tell is a nudge: people write
    # "it wasn't just the money, it was..." too.
    tells = sum(t["count"] for t in find_tells(seen, lex))
    if verdict == "PASS" and tells >= TELLS_BLOCK_PASS:
        verdict = "REVIEW"
    return results, overall, verdict


def bar(score, width=24):
    filled = round(score / 100 * width)
    return "#" * filled + "." * (width - filled)


def render(results, overall, verdict, label=None, out=sys.stdout):
    title = "AI DETECTION PANEL" + (f"  -  {label}" if label else "")
    print("\n" + title, file=out)
    print("=" * max(len(title), 62), file=out)
    for name in CHECKS:
        score, detail = results[name]
        print(f"  {name:<13} {bar(score)} {score:5.1f}", file=out)
        print(f"  {'':<13} {detail}", file=out)
    print("-" * 62, file=out)
    print(f"  {'HUMAN SCORE':<13} {bar(overall)} {overall:5.1f}   {verdict}", file=out)
    if verdict != "PASS":
        weakest = min(DECISIVE, key=lambda c: results[c][0])
        if (overall >= 70 and results[weakest][0] >= 55):
            print(f"\n  The numbers pass, but {TELLS_BLOCK_PASS}+ structural tells block it."
                  " Rewrite the tells named under VOICE.", file=out)
        else:
            print(f"\n  Weakest signal: {weakest}. Fix that first.", file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="Score how machine-written a draft looks.")
    ap.add_argument("input", nargs="?", default="-", help="file, or - for stdin")
    ap.add_argument("compare", nargs="?", help="second file, to show before/after")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--lexicon", default=LEX)
    args = ap.parse_args()

    lex = json.load(open(args.lexicon, encoding="utf-8"))
    read = lambda p: sys.stdin.read() if p == "-" else open(p, encoding="utf-8").read()

    targets = [(args.input, read(args.input))]
    if args.compare:
        targets.append((args.compare, read(args.compare)))

    payload = []
    for name, text in targets:
        results, overall, verdict = run(text, lex)
        payload.append({
            "source": name,
            "checks": {k: {"score": round(v[0], 1), "detail": v[1]} for k, v in results.items()},
            "human_score": round(overall, 1),
            "verdict": verdict,
        })

    if args.json:
        print(json.dumps(payload if args.compare else payload[0], indent=2))
        return

    for (name, text), p in zip(targets, payload):
        results, overall, verdict = run(text, lex)
        render(results, overall, verdict, label=os.path.basename(name) if args.compare else None)
    if args.compare:
        a, b = payload
        delta = b["human_score"] - a["human_score"]
        print(f"  {a['human_score']:.1f} {a['verdict']}  ->  "
              f"{b['human_score']:.1f} {b['verdict']}   ({delta:+.1f})\n")

    sys.exit(0 if payload[-1]["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
