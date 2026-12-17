# CLAUD_204 — L&T Heavy Civil Construction Safety Quiz

Multilingual (English / தமிழ் / हिंदी) safety-awareness assessment built for **L&T Construction,
Heavy Civil Infrastructure**. Plain static HTML/CSS/JS — no framework, no build step — that doubles
as a SCORM 1.2 package from the same folder.

**Live:** https://kuvira.in/LNT-heavy-civil-safety-quiz/

91 questions · 3 languages · 1647 narration clips · 168 photos · 30 s per question (configurable)

## Start here

| Document | What's in it |
|---|---|
| **[PROJECT.md](PROJECT.md)** | Repo layout, question data model, the numbering rules, client decisions you must not revert, round history, known gaps |
| **[DEPLOYMENT.md](DEPLOYMENT.md)** | Where it's hosted, the AWS SSM deploy route, verification, rollback |
| **[VOICEOVER.md](VOICEOVER.md)** | Voices used, clip matrix, regeneration commands, pitfalls |
| **[MASTER_PROMPT.md](MASTER_PROMPT.md)** | Handoff prompt for picking this up on another machine |

## Run it locally

```bash
cd scorm-quiz && python -m http.server 8731
# http://localhost:8731/index.html
```

## Deploy

```bash
bash SOURCE/deploy_kuvira.sh      # needs the claude-admin AWS profile
```

The deliverable is the `scorm-quiz/` folder; `SOURCE/` holds the generators (question-bank
appenders, edge-tts narration, Nano Banana Pro imagery, headless-Chrome QA capture) and is not
shipped to the client.
