# CLAUD_204 — L&T Heavy Civil Construction Safety Quiz

Multilingual (EN / தமிழ் / हिंदी) safety-awareness assessment for **L&T Construction, Heavy Civil
Infrastructure**. Ships as both a plain static website and a SCORM 1.2 package from the same folder.

- **Live:** https://kuvira.in/LNT-heavy-civil-safety-quiz/
- **Repo:** `github.com/arulbabu/CLAUD_204_LMS_Sairam`
- **Deploy:** see `DEPLOYMENT.md`
- **Narration:** see `VOICEOVER.md`

## Current state

| | |
|---|---|
| Questions | **91** (68 safety + 23 Environment) |
| Languages | English, Tamil, Hindi — question + all 4 options + narration |
| Audio clips | 1647 (549 × 3 languages) |
| Images | 68 scene photos + 100 option photos (safety questions only) |
| Timer | 30 s per question, configurable 5–600 s in Settings |
| Files in site folder | 1831 |

## Layout of the repo

```
scorm-quiz/                 ← THE DELIVERABLE. Static site + SCORM package.
  index.html                  landing screen + quiz card + settings overlay + result screen
  imsmanifest.xml             SCORM 1.2 manifest (stale file list — see DEPLOYMENT.md)
  css/style.css
  js/quiz-data.js             the question bank, as `var QUIZ_QUESTIONS = [...]`
  js/quiz-engine.js           all quiz logic
  js/quiz-audio.js            narration player (chains, hover priority, mute)
  js/quiz-lqip.js             progressive image loading (blur stand-in)
  js/scorm-api-wrapper.js     SCORM 1.2 LMSInitialize/score/Finish, no-ops standalone
  assets/images/              q<N>.jpg scenes, options/q<N>-<L>.jpg answer tiles
  assets/audio/{en,ta,hi}/    narration
  assets/fonts/               Lexend woff2 (never a Google Fonts CDN link — LMS is offline)

SOURCE/                     ← generators and build scripts (not shipped)
  environment_questions.json  source of truth for the 23 Environment questions (EN/TA/HI + key)
  add_environment_questions.py appends them into quiz-data.js (idempotent)
  add_environment_vo.py        appends their entries into vo_script.json (idempotent)
  build_quiz_data.py           original 1-70 bank builder (from the xlsx)
  build_vo_script.py           original 1-70 vo_script builder
  gen_vo_edge.py               edge-tts narration generator (free; takes a qno range)
  gen_vo.py                    Gemini TTS generator (credits depleted, 402)
  gen_scenes.py / gen_api.py / gen_batch.py   Nano Banana Pro image generation
  optimize_images.py           downscale + JPEG re-encode before shipping
  capture_env.py               headless-Chrome screenshot sweep of the Environment questions
  build_env_sheet.py           builds the client HTML screenshot sheet
  deploy_kuvira.sh             the deploy (S3 + SSM)
  Quiz_Images/, Generated_*/   raw source imagery
  gemini_key.txt               NOT in git (.gitignore)

vo_script.json              ← spoken script, generated. Source of truth for audio filenames.
all_questions_en.json       ← original English bank. STALE: does not carry v2-v4 fixes.
translations.json           ← original TA/HI translations for questions 1-70.
```

## Question bank — the numbering rules that matter

`quiz-data.js` is the **only** authoritative bank. `all_questions_en.json` + `translations.json`
predate three rounds of client feedback — **never regenerate `quiz-data.js` from them**, you will
silently revert fixes. Append instead (see `SOURCE/add_environment_questions.py`).

- **`qno` is stable and never renumbered.** Questions 29 and 36 were removed on client feedback v2;
  the bank runs 1–28, 30–35, 37–70, 71–93. Audio filenames and image filenames key off `qno`.
- **The UI numbers by display position** — "Question 69 of 91" while `qno` is 71. When the client's
  feedback doc says "Q59", that is a *display position*, not a `qno`. Resolve it by grepping a
  distinctive phrase out of a dump of the live data; do not assume an arithmetic offset.
- The Environment questions carry **`srcNo`** = the client doc's own numbering (1–22, 24 — their doc
  has no 23). Quote `srcNo` back to the client, work internally in `qno`.

### Data model, per question

```js
{
  qno: 71,
  category: "Environment",
  question:     { en: "...", ta: "...", hi: "..." },
  image:        "assets/images/q71.jpg",        // omit entirely when there is no scene photo
  imageCaption: "",
  optionImages: { A: "assets/images/options/q71-A.jpg", ... },   // only where real photos exist
  options: { A: { en, ta, hi }, B: {...}, C: {...}, D: {...} },
  correct: "C",
  warning: { ... }                               // optional "Warning Info" panel, shown on reveal
}
```

Categories: PPE, Work at Height, Tools Handling, Electrical, Scaffolding, Excavation, Civil,
Fire Safety, Crane & Rigging, General EHS, Health, Life Saving Rules, **Environment**.

Answer distribution was deliberately rebalanced to 17/17/17/17 across A–D over the 68 safety
questions (client: *"most answers are at a or b, I don't see any answer in option D"*). The 23
Environment answers are **fixed by the client's own option order** (A×3 / B×9 / C×6 / D×5) and were
not rebalanced.

## Engine behaviour worth knowing before you change anything

Each of these is a client decision, not a default — don't "fix" them back.

- **Landing screen first.** `init()` wires listeners and builds the question order but must NOT call
  `loadQuestion(0)`. Only the Start button does. This also unblocks browser audio autoplay, so
  question 1's narration actually plays.
- **Single-page, no scroll, at every viewport.** `body`, `.quiz-card`, `.quiz-body` all
  `overflow: hidden`; every block flexes to fit. Verify with
  `document.documentElement.scrollHeight === window.innerHeight` at 1600×900, 1366×768, 768×1024,
  390×844 **and** 375×667 — the small-phone case is where fixed paddings reintroduce a scrollbar.
- **One timer only**, in the card header. No duplicate inside the question card.
- **Timeout is silent** — plays nothing, reveals nothing. The correct answer stays hidden until the
  learner presses Show Answer.
- **Show Answer never says an unselected option was wrong.** Revealing without answering plays a
  neutral "cold" line, not "that's not right".
- **Controls live inside the card header**, right-aligned next to the logo — not in a separate bar.
- **Image-less questions** (the whole Environment section) get `.no-scene-image` on `.quiz-body`;
  the CSS collapses the empty image column so options run full width. The engine shipped the class
  but the stylesheet originally had no rule for it — that was added in this round.
- Settings overlay: voice-over, random order, pause timer, click-timer-to-pause, seconds per
  question, auto-reveal answer, Show Answer button, Previous button.

## Imagery

Generated with **Nano Banana Pro** (`gemini-3-pro-image`), 16:9 for scenes, 4:3 for option tiles,
~18 s and ~600 KB each. The client logo is attached as an `inline_data` part and its placement
described in the prompt. A deterministic art-rules block is appended to **every** prompt (yellow
helmet with fastened chin strap, logo on helmet front and vest, blurred background, one worker,
no hazard unless the question is about that hazard) — a per-image brief alone forgets them.

For an **edit** request ("remove the workman", "change the helmet colour") attach the *current*
image as a second `inline_data` part and say so in the prompt. A from-scratch text prompt cannot
preserve the composition.

Option-image prompts must be derived from the option **text currently at each letter**, not from a
letter-keyed prompt file — the answer rebalance moved the letters.

## Client review process

The client reviews in rounds and expects a **before/after HTML document per round**, with an
overlay wipe slider per change at native capture resolution (1600 px), as a folder (`index.html` +
`img/`) zipped — base64-inlining 1600 px shots blows past 60 MB. Reference builders:
`D:\LMS_FEEDBACK\build_report.py` / `build_report_v2.py`, capture via `D:\LMS_FEEDBACK\capture.py`.

**Capture the BEFORE screenshots as the very first action of a round, before touching any code.**
There is no way to recover them afterwards.

Never silently drop an instruction that can't be applied literally — apply the closest defensible
reading and flag it as "needs your confirmation" in the report.

### Round history

| Round | What changed |
|---|---|
| v1 | 70 questions, EN/TA/HI, Gemini imagery, Gemini TTS |
| v2 | Q29 + Q36 removed (→68), answers rebalanced to 17/17/17/17, Warning Info panel, timer moved into the card, full-screen layout |
| v3 | Show-Answer never says an unselected option was wrong; Q45/Q62/Q63 rewording; 20 images regenerated |
| v4 | 21 client-supplied images installed; timer enlarged to 62 px |
| v5 (this round) | **Environment section: 23 questions (qno 71–93), EN/TA/HI text + 414 narration clips, no images.** `.no-scene-image` CSS added. Deployed to kuvira.in. |

## Screenshots / QA tooling

`SOURCE/capture_env.py` drives **its own headless Chrome over raw CDP** — never the user's browser
(they will tell you to stop). It takes two shots per question (question state, Show-Answer state),
asserts each revealed answer against the key, and writes `_log.json`.

```bash
C:/Python313/python.exe SOURCE/capture_env.py <outdir> --url <url> --port 9344
C:/Python313/python.exe SOURCE/build_env_sheet.py <outdir> <out.html>
```

`websocket-client` is the CDP transport; playwright is not installed.

## Known gaps / backlog

- `imsmanifest.xml` lists 11 files; it should list all 1831. Tolerated by the client's LMS so far.
- `all_questions_en.json` and `translations.json` are stale (pre-v2). Either regenerate them from
  `quiz-data.js` or stop treating them as inputs.
- The box hosting the site is at 84% disk.
- Vercel project is blocked and should be considered abandoned.
