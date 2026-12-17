# Master prompt — continuing this project on a new computer

Paste the block below as your first message in a fresh session on the new machine.
Then say what you actually want done.

---

```
I'm continuing the CLAUD_204 L&T Heavy Civil Construction Safety Quiz project on a new
computer. Clone and read the repo before doing anything:

  git clone https://github.com/arulbabu/CLAUD_204_LMS_Sairam.git

Read these three files first, they are the full handoff:
  PROJECT.md     — what the project is, the data model, the numbering rules, client
                   decisions you must not "fix" back, round history, known gaps
  DEPLOYMENT.md  — how to deploy to https://kuvira.in/LNT-heavy-civil-safety-quiz/
  VOICEOVER.md   — voices used, the clip matrix, how to regenerate narration

Key facts so you don't rediscover them the slow way:

- The deliverable is scorm-quiz/ — a plain static folder, no build step, all relative
  paths. It doubles as a SCORM 1.2 package.
- js/quiz-data.js is the ONLY authoritative question bank: 91 questions, qno 1-28,
  30-35, 37-70, 71-93. NEVER regenerate it from all_questions_en.json — that file is
  stale by three rounds of client feedback. Append with a script instead.
- qno is stable and never renumbered. The UI numbers by display position, so the
  client's "Q59" is a position, not a qno. Resolve it by grepping a distinctive phrase
  out of a dump of the live data, never by arithmetic.
- Narration: edge-tts, en-IN-NeerjaNeural / ta-IN-PallaviNeural / hi-IN-SwaraNeural,
  rate -6%, 6 clips per question per language, filenames keyed off qno.
  vo_script.json is generated from the bank so text and audio can't drift.
- Deploy = replace one directory on EC2 kuvira-web-01 (i-070627ad4cbaa832c) at
  /opt/kuvira-web/sites/LNT-heavy-civil-safety-quiz, served by the shared front Caddy.
  SSH to that box does NOT work from outside the VPC — use AWS SSM with the
  claude-admin profile. Run: bash SOURCE/deploy_kuvira.sh
  Vercel is blocked/abandoned for this project; ignore scorm-quiz/.vercel.
- For screenshots use SOURCE/capture_env.py, which drives its OWN headless Chrome over
  CDP. Never drive my real browser.

Set up the toolchain on this machine and confirm each one works before starting:
  pip install edge-tts pillow websocket-client
  ffmpeg -version
  node --version
  aws --version                      (needs the claude-admin profile in ~/.aws)
  gh auth status
  Chrome installed (capture_env.py expects the standard install path — update CHROME
  at the top of that file if this machine differs)

Things I will need copied across manually, they are NOT in the repo:
  - ~/.aws/credentials with the claude-admin profile (ssm:SendCommand + S3 write on
    account 752368819535) — without it you cannot deploy
  - SOURCE/gemini_key.txt (gitignored) if any image regeneration is needed

My standing preferences for this project:
  - Verify with real tool output, never claim something works off a "Success" message.
    After a deploy, curl the live URL and sample the audio with curl -sI.
  - Out-of-scope bugs found mid-task go to a TESTING.md backlog, not fixed inline.
  - Each client review round gets a before/after HTML document with an overlay wipe
    slider; capture the BEFORE screenshots before touching any code.
  - Don't renumber questions, don't drop a client instruction silently — apply the
    closest defensible reading and flag it for confirmation.

Confirm the toolchain and tell me the current question count from js/quiz-data.js, then
wait for my task.
```

---

## Day-to-day: keeping the repo in sync

Work on `master`; there are no feature branches on this project.

```bash
git pull origin master          # ALWAYS before starting — the other machine may be ahead
# ... do the work ...
git add -A
git commit -m "..."             # see the style note below
git push origin master
```

Rules that keep this repo clean:

- **Commit the generated audio and the question bank.** They are the deliverable, not build
  output — `scorm-quiz/` must be clonable and immediately deployable.
- **Do not commit zips or review folders.** `.gitignore` already covers
  `LT_Quiz_*.zip`, `LT_Quiz_BeforeAfter_*/`, `Feedback_v3_Pending_Images*`, `scorm-quiz/.vercel/`
  and `SOURCE/gemini_key.txt`. Add new build artefacts there rather than committing them.
- **Never commit credentials.** `SOURCE/gemini_key.txt` is gitignored; AWS keys live only in
  `~/.aws/credentials`. `SOURCE/test_key.py` reads the key from the gitignored file by design —
  don't inline it.
- **Deploy and commit are separate steps.** `deploy_kuvira.sh` uploads the working tree as a zip,
  so it does not care what is committed. Commit first, then deploy, or you lose the ability to tell
  what is live.
- Commit messages: a one-line summary, then a body explaining *why* — grouped by area
  (question bank / narration / layout / tooling / docs) and ending with what was verified live.
  Match the existing log.

After anything that changes the shipped folder, the round is only finished when:
`git push` succeeded, `bash SOURCE/deploy_kuvira.sh` reported Success, **and** the live URL was
curl-verified (see `DEPLOYMENT.md`).

## Quick reference for whoever reads this directly

| Need | Command |
|---|---|
| Serve locally | `python -m http.server 8731` inside `scorm-quiz/` |
| Question count | `node -e "eval(require('fs').readFileSync('scorm-quiz/js/quiz-data.js','utf8'));console.log(QUIZ_QUESTIONS.length)"` |
| Add questions | edit a JSON spec in `SOURCE/`, then an appender like `add_environment_questions.py` |
| Generate narration | `python SOURCE/gen_vo_edge.py <lo_qno> <hi_qno>` |
| Screenshot sweep | `python SOURCE/capture_env.py <outdir> --url <url>` |
| Deploy | `bash SOURCE/deploy_kuvira.sh` |
| Rollback | rename `…​.bak-<ts>` back over the live dir via SSM |

## What is NOT in git

- `SOURCE/gemini_key.txt` — Gemini API key
- `*.zip` build artifacts (`LT_Quiz_SCORM_v*.zip`, `LT_Quiz_v5_Environment_SITE.zip`) — regenerable
- Before/after report folders and `D:\LMS_FEEDBACK\` screenshot captures
- `scorm-quiz/.env.local` (a dead Vercel OIDC token) and `scorm-quiz/.vercel/`
- AWS credentials — they live in `~/.aws/credentials`, never in the repo
