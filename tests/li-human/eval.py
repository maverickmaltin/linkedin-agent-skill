#!/usr/bin/env python3
"""
eval.py - measure the humanizer's structural checks and detector on a labelled set.

Two parts:

  1. TELL CASES   tells.json: for every structural tell, lines it must catch
                  and lines it must leave alone. Any miss fails the run.
  2. CORPUS       corpus/ai/*.txt and corpus/human/*.txt: whole posts with a
                  known label. Reports how often each side is flagged, by the
                  structural tells and by detect.py's verdict.

Usage
  python3 tests/li-human/eval.py                    # both parts, summary
  python3 tests/li-human/eval.py -v                 # plus one line per post
  python3 tests/li-human/eval.py --skill-dir PATH   # score another copy, e.g. an
                                                    # older checkout, to compare
  python3 tests/li-human/eval.py --corpus DIR       # your own posts: DIR/ai, DIR/human

Exit code 1 if a tell case fails. Corpus numbers are reported, not gated:
they are the thing you're trying to move, not a test that passes.
"""

import argparse
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
DEFAULT_SKILL = os.path.join(REPO, "skills", "li-human")


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def tell_finder(skill_dir, lex):
    """find(text) -> set of tell ids, for this copy of the skill.

    Copies from before structures.py existed only had the regexes in
    slop.json. Score those the way their detect.py did, so the comparison
    is fair.
    """
    path = os.path.join(skill_dir, "structures.py")
    if os.path.exists(path):
        mod = load_module("structures_under_test", path)
        return lambda text: {t["id"] for t in mod.find_tells(text, lex)}

    def legacy(text):
        text = text.translate(str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'}))
        text = re.sub(r"\s*—\s*", ", ", text)
        found = set()
        for s in lex["structures"]:
            try:
                if re.search(s["regex"], text, re.MULTILINE):
                    found.add(s["id"])
            except re.error:
                pass
        return found
    return legacy


def run_cases(find, cases_path):
    cases = json.load(open(cases_path, encoding="utf-8"))["cases"]
    failures, total = [], 0
    for tell, groups in cases.items():
        for line in groups.get("catch", []):
            total += 1
            if tell not in find(line):
                failures.append(("missed", tell, line))
        for line in groups.get("pass", []):
            total += 1
            if tell in find(line):
                failures.append(("false hit", tell, line))
    return total, failures


def read_corpus(root):
    out = {}
    for label in ("ai", "human"):
        d = os.path.join(root, label)
        out[label] = [(f, open(os.path.join(d, f), encoding="utf-8").read())
                      for f in sorted(os.listdir(d)) if f.endswith(".txt")]
    return out


def pct(n, d):
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "0/0"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--skill-dir", default=DEFAULT_SKILL)
    ap.add_argument("--corpus", default=os.path.join(HERE, "corpus"))
    ap.add_argument("--cases", default=os.path.join(HERE, "tells.json"))
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    skill = os.path.abspath(args.skill_dir)
    lex = json.load(open(os.path.join(skill, "slop.json"), encoding="utf-8"))
    find = tell_finder(skill, lex)
    detect = load_module("detect_under_test", os.path.join(skill, "detect.py"))

    print(f"\nskill: {skill}")

    # 1. Tell cases
    total, failures = run_cases(find, args.cases)
    print(f"\n1. TELL CASES  {total - len(failures)}/{total} correct")
    for kind, tell, line in failures:
        print(f"   {kind:<9} {tell:<16} {line!r}")
    limits = json.load(open(args.cases, encoding="utf-8")).get("known_limits", {})
    tripped = [(t, line) for t, lines in limits.items() for line in lines if t in find(line)]
    if tripped:
        print(f"   known limits, human lines still tripped ({len(tripped)}):")
        for t, line in tripped:
            print(f"     {t:<16} {line!r}")

    # 1b. Humanizer output cases
    hcases_path = os.path.join(HERE, "humanize_cases.json")
    if os.path.exists(hcases_path):
        hum = load_module("humanize_under_test", os.path.join(skill, "humanize.py"))
        hdata = json.load(open(hcases_path, encoding="utf-8"))
        limits = {c["input"] for c in hdata.get("known_limits", [])}
        hfail, htotal = [], 0
        for c in hdata["cases"]:
            out = hum.humanize(c["input"], json.load(open(os.path.join(skill, "slop.json"),
                                                          encoding="utf-8")))[0].strip()
            if c["input"] in limits:
                continue
            htotal += 1
            if out != c["expect"]:
                hfail.append((c["input"], c["expect"], out))
        print(f"\n1b. HUMANIZE CASES  {htotal - len(hfail)}/{htotal} correct"
              + (f", {len(limits)} known limit(s) not scored" if limits else ""))
        for inp, exp, out in hfail:
            print(f"   in:   {inp!r}\n   want: {exp!r}\n   got:  {out!r}")
        failures = failures + [("humanize", "", i) for i, _, _ in hfail]

    # 2. Corpus
    corpus = read_corpus(args.corpus)
    stats = {}
    rows = []
    for label, posts in corpus.items():
        s = stats[label] = {"n": len(posts), "tell1": 0, "tell2": 0,
                            "notpass": 0, "flagged": 0, "score": 0.0}
        for name, text in posts:
            tells = find(text)
            results, overall, verdict = detect.run(text, lex)
            s["tell1"] += len(tells) >= 1
            s["tell2"] += len(tells) >= 2
            s["notpass"] += verdict != "PASS"
            s["flagged"] += verdict == "FLAGGED"
            s["score"] += overall
            rows.append((label, name, overall, verdict, sorted(tells)))

    ai, hu = stats["ai"], stats["human"]
    print(f"\n2. CORPUS  {ai['n']} AI posts, {hu['n']} human posts\n")
    print(f"   {'':<34} {'AI (want high)':<16} {'human (want low)'}")
    print(f"   {'1+ structural tell':<34} {pct(ai['tell1'], ai['n']):<16} {pct(hu['tell1'], hu['n'])}")
    print(f"   {'2+ structural tells':<34} {pct(ai['tell2'], ai['n']):<16} {pct(hu['tell2'], hu['n'])}")
    print(f"   {'detect.py verdict not PASS':<34} {pct(ai['notpass'], ai['n']):<16} {pct(hu['notpass'], hu['n'])}")
    print(f"   {'detect.py verdict FLAGGED':<34} {pct(ai['flagged'], ai['n']):<16} {pct(hu['flagged'], hu['n'])}")
    print(f"   {'mean human score':<34} {ai['score'] / max(ai['n'], 1):<16.1f} {hu['score'] / max(hu['n'], 1):.1f}")

    if args.verbose:
        print()
        for label, name, overall, verdict, tells in rows:
            print(f"   {label:<6} {name:<28} {overall:5.1f} {verdict:<8} {', '.join(tells)}")
    print()
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
