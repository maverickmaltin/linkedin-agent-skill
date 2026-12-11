---
name: li-human
description: >-
  The humanizer. Kills the em dashes and the words that sound like AI, strips
  the invisible characters AI text carries (the "watermark" people talk about),
  then scores the post on five AI-detection checks before it goes out. Nothing
  is posted until the user says yes. Use for LinkedIn posts, comments, replies
  and DMs from this pack, or when the user asks to humanize, de-slop or "will
  this get flagged" about something they are posting on LinkedIn.
---

# li-human: the humanizer

Two tools live in this folder and they both actually run. Use them. Do not
eyeball this.

```bash
python3 "${CLAUDE_SKILL_DIR}/humanize.py" draft.txt --report        # clean it, show what changed
python3 "${CLAUDE_SKILL_DIR}/detect.py" draft.txt                    # score it, five checks
python3 "${CLAUDE_SKILL_DIR}/detect.py" before.txt after.txt         # prove the delta
```

The scripts sit in this skill's folder, normally
`~/.claude/skills/li-human/`. Input and output files stay in the user's
working folder.

Both read `slop.json`, which is the lexicon: 100+ stock words and phrases with
plain-English replacements, 17 invisible character classes, 11 typographic
substitutions, and 14 structural tells (`structures.py` adds the ones a
regex can't see). It is meant to be edited. If the user
has a word they always use that the lexicon strips, remove it from the file.

## What gets fixed automatically

**1. Invisible characters.** Zero-width spaces and joiners, word joiners,
soft hyphens, byte-order marks, Unicode tag characters, non-breaking and
narrow spaces. A keyboard does not produce these. They survive copy-paste,
they are invisible in every editor, and they are the single most mechanical
thing in generated text. `humanize.py` deletes every one, including any
remaining Unicode format character it does not have a name for.

**2. Typography.** Em dash to comma, en dash to hyphen, curly quotes to
straight, ellipsis to three dots, bullet character to hyphen. The em dash pass
is the one that matters: it collapses ` — ` to `, ` and then cleans up the
double punctuation that leaves behind.

**3. The slop lexicon.** delve, leverage, robust, seamless, crucial, tapestry,
testament to, moreover, "in today's fast-paced world", "let that sink in" and
the rest, each swapped for a plain word, with capitalisation preserved and
URLs left untouched.

## What does NOT get fixed automatically

Structural tells get **flagged, not rewritten**, because changing the shape of
a sentence needs judgement:

- "It's not just X, it's Y", "They don't just X. They Y." and "not only X
  but also Y"
- Negate, then reframe: "It isn't about X. It's about Y."
- "X is more than a title. It's a mindset."
- Parallel runs: three short sentences opening on the same word ("They
  build trust. They create space. They empower people.")
- Fragment triads: "Clarity. Focus. Growth."
- "No X. No Y. Just Z."
- Staged reveals: "The result?" and "Why?" lines
- Announcement openers: "Here's the thing:", "Let that sink in."
- Rocket, fire, bulb, sparkle and dart emoji
- Hashtag walls
- Reflex engagement bait: "Thoughts?", "Agree?", "I'd love to hear your
  thoughts", "What's one lesson you've learned...?"
- Repost and follow-for-more calls to action
- Uniform sentence length and uniform bullet length

Two or more structural tells and `detect.py` won't give a PASS, whatever the
five scores say. One is a nudge: people write "it wasn't just the money, it
was the hours" too, so read it before rewriting.

That list is your job. Rewrite each flagged line by hand, keeping the meaning,
then re-run `detect.py`. This is the part that moves the score from REVIEW to
PASS, and it is the part a script cannot do.

## The five checks

`detect.py` scores five signals 0-100, higher is more human:

| check | what it measures | machine looks like |
| --- | --- | --- |
| BURSTINESS | sentence-length variation (advisory) | every sentence the same length |
| SPECIFICITY | numbers, names, concrete markers per 100 words | abstract nouns, no figures |
| SLOP DENSITY | lexicon hits per 100 words | stock vocabulary |
| FINGERPRINT | invisible chars, em dashes, curly quotes per 1k chars | typographically perfect |
| VOICE | contractions, person, structural tells | no contractions, staged reveals |

The verdict weights the mean at 60% and the **weakest single check** at 40%,
because a detector only needs one signal to fire. PASS needs an overall of 70+
with no check below 55. BURSTINESS is the exception: it counts toward the
mean, but it can't be the weakest signal or block a PASS, because
LinkedIn-style AI posts vary their sentence length more than people do. On
short posts, BURSTINESS and SPECIFICITY sit near 50: there isn't enough text
to judge. Don't make a draft choppier to raise BURSTINESS.

## Say this honestly

These are five local heuristics modelled on the signals public detectors key
on. They run entirely on the user's machine and nothing is uploaded. They are
**not** GPTZero, Originality, Copyleaks, Winston or Turnitin, they do not call
those APIs, and they cannot promise those verdicts. Fixing what they measure
does tend to move those numbers, because they are measuring the same
underlying things. That is the claim. Do not make a bigger one on the user's
behalf, and do not tell a user their text is undetectable.

## Order of operations

1. `humanize.py draft.txt -o clean.txt --report`
2. Read the structural flags. Rewrite those lines yourself. Then read each
   swap in its sentence: the script fixes "a"/"an" but otherwise swaps
   words without reading the sentence, so "a total game-changer" comes out
   "a total big deal" and "took a deep dive into" comes out "took a
   breakdown into". Fix any that read wrong. Words under "CHECK THESE
   WORDS" weren't swapped because they have a plain meaning too: change
   them only where they're filler.
3. `detect.py draft.txt clean.txt` to show the before and after.
4. If the verdict is not PASS, fix the weakest check named in the output and
   go again. Two rounds is normal. Five means the draft was written by
   formula, and the fix is a different draft, not more passes.
5. Show the user the cleaned text and the score. Never the score alone.

`detect.py` exits with code 1 when the verdict is REVIEW or FLAGGED. That is
the score, not a crash: read the panel and carry on.

When the score misleads:

- **Very short text** (a bio, a one-line comment): every check sits at a
  neutral 50, so the verdict means "too short to judge". Go by the artefacts
  and flags instead.
- **Words named on purpose.** If the draft quotes an AI word to make a point
  (a post about AI words), `humanize.py` still swaps it. Put it back, and say
  the slop score counts it.
