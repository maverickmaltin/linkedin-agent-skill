"""
structures.py - the structural tells, shared by humanize.py and detect.py.

A structural tell is a sentence *shape* that models default to: "It isn't
about X. It's about Y.", "They build. They create. They empower.", a staged
"The result?" line. A word list can't catch these. They're flagged, never
rewritten, because fixing them means rewriting the sentence.

Two kinds live here:

  - regex tells, kept in slop.json under "structures" so they can be edited
    without touching code;
  - code tells, below, for shapes a regex can't see: runs of sentences that
    open on the same word.

Every tell is run on normalised text (straight quotes, no em dashes), so
"It’s not just X — it’s Y" is the same tell as "It's not just X, it's Y".

The test set in tests/li-human/ checks every tell against sentences it must
catch and sentences it must leave alone. Change a regex, run
`python3 tests/li-human/eval.py`.
"""

import re

SENT_RE = re.compile(r"[^.!?\n]+[.!?]*")
FIRST_WORD = re.compile(r"[A-Za-z][A-Za-z']*")

# Anaphora: a run of short sentences that all open on the same word.
ANAPHORA_MIN_RUN = 3
ANAPHORA_MAX_WORDS = 12
# "I called. I asked. I waited." is how people tell a story. Leave "I" alone.
ANAPHORA_SKIP = {"i"}


def normalise(text):
    """Straight quotes, three-dot ellipses, em dashes read as commas."""
    text = text.translate(str.maketrans({"‘": "'", "’": "'",
                                         "“": '"', "”": '"'}))
    text = text.replace("…", "...")
    text = re.sub(r"\s*—\s*", ", ", text)
    return re.sub(r"[ \t]+–[ \t]+", ", ", text)


def _first_word(sentence):
    m = FIRST_WORD.search(sentence)
    return m.group(0).lower() if m else ""


def anaphora_runs(text):
    """Count runs of 3+ consecutive short sentences opening on the same word.

    "They build trust. They create space. They empower people." is one run.
    Bullets and line breaks count as sentence breaks, so a stacked list of
    "You ..." lines is a run too.
    """
    sents = [s.strip() for s in SENT_RE.findall(text) if s.strip()]
    runs, i = 0, 0
    while i < len(sents):
        word = _first_word(sents[i])
        j = i + 1
        if word and word not in ANAPHORA_SKIP and len(sents[i].split()) <= ANAPHORA_MAX_WORDS:
            while (j < len(sents) and _first_word(sents[j]) == word
                   and len(sents[j].split()) <= ANAPHORA_MAX_WORDS):
                j += 1
        if j - i >= ANAPHORA_MIN_RUN:
            runs += 1
            i = j
        else:
            i += 1
    return runs


CODE_TELLS = [
    {
        "id": "anaphora",
        "name": "Parallel run: 3+ short sentences opening on the same word",
        "fix": "Keep the strongest one. Fold the others into a sentence that doesn't march.",
        "count": anaphora_runs,
    },
]


def _compiled(lex):
    cache = lex.setdefault("_compiled", {})
    out = []
    for s in lex["structures"]:
        if s["id"] not in cache:
            try:
                cache[s["id"]] = re.compile(s["regex"], re.MULTILINE)
            except re.error:
                cache[s["id"]] = None
        if cache[s["id"]] is not None:
            out.append((s, cache[s["id"]]))
    return out


def find_tells(text, lex):
    """Every structural tell in `text`: [{id, name, fix, count}], in lexicon order."""
    text = normalise(text)
    found = []
    for s, pattern in _compiled(lex):
        n = sum(1 for _ in pattern.finditer(text))
        if n:
            found.append({"id": s["id"], "name": s["name"], "fix": s["fix"], "count": n})
    for t in CODE_TELLS:
        n = t["count"](text)
        if n:
            found.append({"id": t["id"], "name": t["name"], "fix": t["fix"], "count": n})
    return found
