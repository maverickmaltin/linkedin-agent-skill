# The LinkedIn agent skill

Connect Claude to your LinkedIn. Eleven free Claude skills, each doing a
different job on your account:

- **Posts** off 21 proven hook formulas, in your voice.
- **Comments** on other people's posts.
- **Replies**: handles the comments under yours, sorted by which ones matter.
- A **profile optimizer**: scores your profile out of 100 and rewrites what lost
  points.
- A **weekly plan**: what to post, when to post it, and who to engage with.
- **The humanizer**: kills the em dashes and the words that sound like AI,
  strips the invisible characters AI text carries (the "watermark" people talk
  about), and scores your post on five AI-detection checks before you see it.

Free, MIT. No signup, no API key, nothing to connect. **Nothing gets posted
until you say yes.** These skills write. You post.

Built on [Jake Schincariol's linkedin-agent-skill](https://github.com/Jakeschincariol/linkedin-agent-skill),
which did the hard work. This copy keeps his 11 skills and tools and adds a
one-line install and a few fixes ([what's different](#whats-different-in-this-copy)).

## Install in 30 seconds
1. Open the **Claude desktop app** and click **Code**. Under the message box,
   keep **Local** picked and choose a folder.
2. Paste this link and say **install this skill**:

```
https://github.com/maverickmaltin/linkedin-agent-skill
install this skill
```

3. Start a new Code chat and try it: *write me a LinkedIn post about* and one
   idea.

You need a paid Claude plan (Pro or higher), because the Code tab isn't on the
Free plan. It has to be **Code**: pasting the link into a normal chat doesn't
install anything.

### What "install this skill" does

It puts the 11 skill folders in `~/.claude/skills/`, where Claude Code finds
personal skills in every session. On a Mac, Linux, or Windows with Git Bash,
that's one command:

```bash
mkdir -p ~/.claude/skills && cd ~/.claude/skills && curl -fsSL https://github.com/maverickmaltin/linkedin-agent-skill/archive/refs/heads/main.tar.gz | tar -xz && cp -R linkedin-agent-skill-main/skills/li-* . && rm -rf linkedin-agent-skill-main && ls -d li-*
```

It downloads this repo, copies the 11 `skills/li-*` folders across, deletes the
download and lists what's installed: `li-audit` to `li-repurpose`. Cloning the
repo and copying the same folders does the same thing. `templates/voice.md`
stays where it is: the skills write your own voice file from your posts the
first time.

After installing:

- **New skills show up in a new Code chat.** If typing `/li-` shows nothing,
  start one, or type `/reload-skills`.
- **Python 3 runs the humanizer's scores.** Check with `python3 --version`. On
  a Mac, if it's missing, a box from Apple offers to install it for free.

To remove it all: `rm -rf ~/.claude/skills/li-* ~/.claude/linkedin` (the second
folder holds your voice file and log).

### Other ways to install

- **As a plugin**, inside Claude Code: `/plugin marketplace add maverickmaltin/linkedin-agent-skill`,
  then `/plugin install linkedin-agent@linkedin-agent-skill`. Plugin commands
  get a prefix: `/linkedin-agent:li-post`.
- **For one project only:** copy the `skills/li-*` folders into that project's
  `.claude/skills/` instead.
- **No Claude Code?** Paste any single `SKILL.md` at the top of a chat and it
  runs as a mode. You lose the two Python tools, which is most of the point of
  `/li-human`.

## Try these first

| Say this | What you get |
| --- | --- |
| `/li-post` + one idea | Three hooks from 21 formulas, one full draft, humanized and scored before you see it |
| *Plan my week on LinkedIn* | What to post each day, when, and the 10 people to engage with |
| *Rewrite my LinkedIn profile* + your headline and About | A score out of 100 and the rewrites, fix-first |
| `/li-comment` + a post you pasted | Comment options on someone else's post, never "Great post!" |
| `/li-reply` + the comments on your post | Every comment sorted, replies written in the order that matters |
| `/li-human` + any draft | The cleaned post, every change it made, and its five scores |

The first time, a skill asks for three of your own posts and writes
`~/.claude/linkedin/voice.md` from them. Every skill reads that file, so
everything after sounds like you. You can also fill in
[`templates/voice.md`](templates/voice.md) yourself.

## The eleven

| command | what it does |
| --- | --- |
| `/li-post` | One idea into a post. Three hook options from [21 formulas](skills/li-post/hooks.json), one full draft, humanized before you see it. |
| `/li-comment` | Comments on other people's posts. Nine types, picked by what the post actually is. Never "Great post!". |
| `/li-reply` | Handles the replies under your own post. Sorts every comment into lead / substance / peer / support / noise, then writes in that order. |
| `/li-profile` | The profile optimizer. Scores your profile against a [12-part rubric](skills/li-profile/rubric.json) out of 100, then rewrites in fix-first order. |
| `/li-plan` | Plans your week: what to post, when to post it, and the 10 people to engage with. Writes `~/.claude/linkedin/plan.md`. |
| `/li-human` | **The humanizer.** Kills the em dashes and AI-sounding words, strips the invisible characters, scores the post on five AI-detection checks. See below. |
| `/li-carousel` | Document posts. Slide-by-slide copy, the cover that earns the swipe, and the PDF to upload. |
| `/li-repurpose` | One video, newsletter or transcript into a week of posts that each stand alone. |
| `/li-dm` | The 200-character invite note, the first message, and the two follow-ups. Two. |
| `/li-inbox` | Triages the inbox into lead / recruiter / peer / ask / spam, and tells you which tell gave the sequence away. |
| `/li-audit` | Post-mortem on what you have already published. Ranks by engagement rate and reach multiple, not impressions. |

## The humanizer (`/li-human`)

`/li-human` ships two Python scripts with no dependencies. They run on your
machine, on your text, and nothing is uploaded. Claude runs them for you; to
run one by hand, use the paths below from the repo folder.

```bash
python3 skills/li-human/humanize.py draft.txt --report # clean it, show every change
python3 skills/li-human/detect.py draft.txt            # score it, five checks
python3 skills/li-human/detect.py before.txt after.txt # prove the delta
```

**What comes out automatically:**

- **Invisible characters.** Zero-width spaces and joiners, word joiners, soft
  hyphens, byte-order marks, Unicode tag characters, non-breaking and narrow
  spaces. Your keyboard does not make these. They survive copy-paste and they
  are invisible in every editor you own.
- **Typography.** Em dash to comma, en dash to hyphen, curly quotes to
  straight, ellipsis to three dots.
- **The lexicon.** 113 stock words and phrases with plain-English
  replacements - delve, leverage, robust, seamless, crucial, testament to, "in
  today's fast-paced world", "let that sink in" - with capitalisation preserved
  and URLs untouched. It lives in
  [`slop.json`](skills/li-human/slop.json) and it is meant to be edited.
  "a"/"an" in front of a swapped word is corrected ("a crucial step" becomes
  "an important step"). Words with an everyday meaning too (leverage,
  journey, landscape, ecosystem, Arsenal...) aren't swapped: they're listed
  for you to check, because "we have leverage" must not become "we have use".

**What gets flagged instead of fixed:** "It's not just X, it's Y", "It isn't
about X. It's about Y.", "X is more than a title. It's a mindset.", runs of
"They build. They create. They empower.", "Clarity. Focus. Growth.", staged
"The result?" lines, "Here's the thing:", "No X. No Y. Just Z.", engagement
bait, repost-and-follow calls to action, hashtag walls, uniform sentence
length. Changing the shape of a sentence needs judgement, so those are handed
back for a rewrite rather than mangled by a regex. Two or more of them and the
draft can't PASS, whatever its scores.

**The five checks**, scored 0-100, higher is more human:

| check | what it measures |
| --- | --- |
| BURSTINESS | sentence-length variation. Advisory: see below. |
| SPECIFICITY | numbers, names and concrete markers per 100 words |
| SLOP DENSITY | lexicon hits per 100 words |
| FINGERPRINT | invisible characters, em dashes, curly quotes per 1,000 |
| VOICE | contractions, person, structural tells |

The verdict weights the mean at 60% and the **weakest single check** at 40%,
because a detector only needs one signal to fire. BURSTINESS counts toward
the mean but can never be that weakest signal. Essay-style AI writing keeps
sentence lengths even, but LinkedIn-style AI writing is full of one-line
fragments and varies more than people do, so on its own it can't call a
post. BURSTINESS and SPECIFICITY are both pulled toward a neutral 50 on
short posts, where there isn't enough text to judge.

Run against `tests/li-human/corpus/ai/01-leadership-mindset.txt`, a stock
"leadership is more than a title. It's a mindset." post:

```
  BURSTINESS    ##########..............  41.5
  SPECIFICITY   #.......................   4.4    0 concrete markers
  SLOP DENSITY  ........................   0.0    3 stock terms, 4.1 per 100 words
  FINGERPRINT   ######################## 100.0
  VOICE         #################.......  70.0    7 structural tells
  ------------------------------------------------------------
  HUMAN SCORE   ######..................  25.9   FLAGGED
```

After `humanize.py`, with the flagged structures still unrewritten:

```
  25.9 FLAGGED  ->  41.5 FLAGGED   (+15.6)
```

Still FLAGGED, and it should be. The script removed the stock phrases, but
the post still says nothing specific and is built from template shapes. No
script fixes that: a real number, a name and one rewritten sentence do.

## The fine print, which is the honest part

**These skills do not post to LinkedIn, and they should not.** There is no
official API for posting to a personal profile without an approved partner
app, and automating the site with a browser or a third-party tool violates
[LinkedIn's User Agreement](https://www.linkedin.com/legal/user-agreement) and
gets accounts restricted. So every skill here ends the same way: a copy-ready
block, and you paste it. That is not a limitation bolted on afterwards, it is
the design. It is also why the approval gate is real rather than a setting.

**The five checks are local heuristics, not detector APIs.** They are modelled
on the signals public detectors key on, and they run entirely on your machine.
They are not GPTZero, Originality, Copyleaks, Winston or Turnitin, they do not
call those services, and they cannot promise those verdicts. Fixing what they
measure tends to move those numbers, because they are measuring the same
underlying things. That is the whole claim. Nobody can honestly sell you
"undetectable", and anybody who does is selling you something.

**The invisible-character pass is real and it is narrow.** It removes the
zero-width and format characters that end up in generated text and survive a
copy-paste. That is a genuine, checkable fingerprint. It is not a claim about
defeating a cryptographic watermarking scheme, and this repo does not make
one.

**Nothing here fabricates.** No invented metrics, clients or outcomes go under
your name. If a draft needs a number you have not given, it comes back with
`{{your number}}` in it and a flag, every time.

## Files

```
skills/li-post/hooks.json        21 hook formulas: template, example, what it is for, how it gets ruined
skills/li-human/slop.json        the lexicon: 113 terms, 17 invisible classes, 14 structural tells
skills/li-human/structures.py    the structural checks both scripts share
skills/li-human/humanize.py      the three cleaning passes
skills/li-human/detect.py        the five-check panel
skills/li-profile/rubric.json    the 100-point profile score
templates/voice.md               your voice profile. Fill this in first.
tests/li-human/                  the test set for the humanizer (below)
```

## Testing the humanizer

`tests/li-human/` holds the evidence for the structural checks, and it isn't
installed with the skills.

```bash
python3 tests/li-human/eval.py       # tell cases + corpus numbers
python3 tests/li-human/eval.py -v    # plus one line per post
```

- `tells.json`: for each structural tell, lines it must catch and lines it
  must leave alone. Any miss fails the run. Add a line before changing a regex.
- `humanize_cases.json`: inputs and the exact text `humanize.py` must
  return, for the swaps that used to write broken English ("a important",
  "let people to grow", "My process at Set"). Any miss fails the run.
- `corpus/ai/` and `corpus/human/`: 20 labelled posts each. The run reports
  how many on each side get flagged.

Results on this set:

| | AI posts flagged | human posts flagged |
| --- | --- | --- |
| 1+ structural tell, old checks | 25% | 0% |
| 1+ structural tell, now | 85% | 5% |
| 2+ structural tells, now | 55% | 0% |
| `detect.py` verdict not PASS, old scoring | 80% | 60% |
| `detect.py` verdict not PASS, now | 75% | 10% |
| `detect.py` verdict FLAGGED, now | 30% | 0% |

The old scoring sent 12 of 20 human posts to REVIEW or FLAGGED, 10 of them
on BURSTINESS alone. Now it sends 2, both to REVIEW and both short. The cost
is 5 AI posts that now PASS. Two were written to read as human (specific
numbers, casual tone), and no local check should be expected to catch those.
The other three are generic posts with one tell each, a follow-for-more or
a rocket emoji. One tell doesn't block a PASS, because people write those
shapes too.

Read every number here with one caveat. The "human" posts were written to
resemble real ones, not collected from LinkedIn, and the same person wrote
the checks and the posts, so they flatter the checks. Treat the verdict as a
prompt to look, not a judgement. To test with real posts, put them in
`DIR/ai` and `DIR/human` and run `eval.py --corpus DIR`.

## What's different in this copy

Everything above is Jake's work. Changes in this copy, Dec 2026:

- **One-line install from the Code tab.** Paste the link and say "install this
  skill". It works on a fresh setup (creates `~/.claude/skills` if it's missing)
  and doesn't need git.
- **Fixes:** the humanizer's Python tools are found from any folder
  (`${CLAUDE_SKILL_DIR}`), dollar amounts in the skills no longer get garbled by
  Claude Code's argument substitution, and `/li-post` no longer promises the
  link-in-the-first-comment trick.
- **The humanizer says when its score misleads:** very short text like a
  one-line comment, and words a post names on purpose.
- **Humanizer fixes from a real run:** curly apostrophes no longer hide AI
  phrases or contractions from the score, "delve into" counts once instead of
  twice, spelled-out numbers ("five times") count as specifics like digits do,
  and deleting a phrase no longer leaves stray punctuation behind ("But,
  that's").
- **Fixes from a second run:** the humanizer no longer drops the comma at the
  end of a line or capitalises a line that carries on a sentence, and it now
  says how many lines it changed. Names like ChatGPT, GitHub and LinkedIn
  count as specifics (hashtags don't).

## Credit

Made by Jake Schincariol, [opusjake.ai](https://opusjake.ai). The original is
[github.com/Jakeschincariol/linkedin-agent-skill](https://github.com/Jakeschincariol/linkedin-agent-skill),
and his full write-up is at [opusjake.ai/r/linkedin-agent](https://opusjake.ai/r/linkedin-agent).
This copy is kept by Maverick Maltin ([@mavgpt](https://www.instagram.com/mavgpt/)).
Not affiliated with LinkedIn.

Sibling repo, same idea for Instagram:
[instagram-agent-skill](https://github.com/maverickmaltin/instagram-agent-skill).

## License

MIT, Jake's license, kept as is. Take it, change it, ship it.
