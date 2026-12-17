# Voice-over — voices, pipeline, and how to regenerate

Every question is narrated in **English, Tamil and Hindi**. 1647 clips total
(549 per language) covering 91 questions.

## Voices used

Generated **free** with [`edge-tts`](https://pypi.org/project/edge-tts/) (Microsoft Edge neural
voices). All three are Indian-accent female, for a consistent trainer persona:

| Language | Voice | Notes |
|---|---|---|
| English | `en-IN-NeerjaNeural` | Indian English female |
| Tamil | `ta-IN-PallaviNeural` | |
| Hindi | `hi-IN-SwaraNeural` | |

Delivery settings in `SOURCE/gen_vo_edge.py`:

```python
RATE  = "-6%"     # slightly under default — instructional clarity, still natural
PITCH = "+0Hz"
CONCURRENCY = 4   # Edge tolerates 4-way fine; serial is ~2s/clip and far too slow
```

Post-process (ffmpeg, per clip): trim leading/trailing silence, then
`loudnorm=I=-16:TP=-1.5:LRA=11`, encode mp3 80 kbps / 24 kHz / mono. Without the loudness pass
clips audibly jump in volume between question and answer.

**Why not Gemini TTS:** `SOURCE/gen_vo.py` is the Gemini path and still works, but the prepaid
credits are depleted (HTTP 402). `gen_vo_edge.py` writes to identical paths and filenames, so the
two are drop-in interchangeable.

## Clip set — what plays when

Per language, per question: 1 question + 4 options + 1 answer = **6 clips**. Plus 3 shared
clips per language.

| File | Count | Plays when |
|---|---|---|
| `q<N>-q.mp3` | 91 × 3 | the question loads (or Next is pressed) |
| `q<N>-opt<A-D>.mp3` | 364 × 3 | learner hovers (desktop, 350 ms debounce) or taps (mobile, no delay) that option |
| `q<N>-ans.mp3` | 91 × 3 | after a pick, chained after the reaction |
| `react-right-<lang>.mp3` / `react-wrong-<lang>.mp3` | 2 × 3 | the instant the learner answers |
| `lead-<lang>.mp3` | 1 × 3 | before the answer, on a wrong pick only |

Runtime chains (`scorm-quiz/js/quiz-audio.js`):

- correct → `react-right` + `q<N>-ans`
- wrong → `react-wrong` + `lead` + `q<N>-ans`
- hover an option → `q<N>-opt<L>` alone
- **timeout → nothing.** Client rule: *"nothing should be played or reveal answer after time out."*

Spoken lines:

| | en | ta | hi |
|---|---|---|---|
| lead-in | The right answer is | சரியான விடை | सही उत्तर है |
| right | Correct answer! | சரியான விடை! | सही उत्तर! |
| wrong | That's not right. | அது சரியான விடை அல்ல. | यह सही उत्तर नहीं है. |

Paths: `scorm-quiz/assets/audio/<lang>/<name>.mp3`.

## Rules baked into the player

- **Hover audio never cuts off the question narration.** `playOption` returns early while a
  priority chain (question/correct/wrong) is playing; option clips are non-priority.
- **Filenames key off `qno`, never the array index.** The random-order toggle shuffles indices, so
  an index-derived path plays the wrong question's voice. The engine reads `currentQno()`.
- **Language switch mid-question re-speaks at the current state** (question / correct / wrong),
  tracked by `answeredCorrect` (`null` = unanswered). It must stay silent after a timeout.
- **Mute toggle lives in the header** and `QuizAudio.stop()` fires on finish and restart.

## Regenerating

The script source of truth is `vo_script.json` at the project root, built from the question bank
so on-screen text and audio cannot drift. **Never hand-type the spoken script.**

```bash
# 1. (re)build the script for new questions — reads SOURCE/environment_questions.json
C:/Python313/python.exe SOURCE/add_environment_vo.py      # appends qno 71-93, idempotent
#    for the original 1-70 set: SOURCE/build_vo_script.py

# 2. generate audio for a qno RANGE only
C:/Python313/python.exe SOURCE/gen_vo_edge.py 71 93       # 414 clips, ~4 min at CONCURRENCY=4
C:/Python313/python.exe SOURCE/gen_vo_edge.py             # everything (1-70 default)
```

The generator **skips any clip already > 2000 bytes**, so a re-run after an interruption resumes
instead of regenerating. Progress log: `SOURCE/gen_vo_edge_log.txt`.

### Verify before claiming it's done

```bash
C:/Python313/python.exe - <<'PY'
import json, os
vo = json.load(open('vo_script.json', encoding='utf-8'))
root = 'scorm-quiz/assets/audio'
miss = tiny = n = 0
for qno, e in vo['questions'].items():
    for L in ('en', 'ta', 'hi'):
        for nm in ['q%s-q' % qno, 'q%s-ans' % qno] + ['q%s-opt%s' % (qno, k) for k in e['options']]:
            p = os.path.join(root, L, nm + '.mp3'); n += 1
            if not os.path.exists(p): miss += 1
            elif os.path.getsize(p) < 2000: tiny += 1
print('expected', n, 'missing', miss, 'tiny', tiny)
PY
```

Then sample the live URLs with `curl -sI` after deploying (see `DEPLOYMENT.md`).

## Environment setup on a new machine

```bash
pip install edge-tts pillow websocket-client
```

ffmpeg must be on PATH (`ffmpeg -version`).

**Pitfalls that cost time:**

- On the old Windows box, **`C:\Python313\python.exe`** is the interpreter that has these packages.
  Bare `python3` lacks them and the Hermes venv path is a uv trampoline that fails to spawn.
  On a new machine, just make sure one interpreter has all three and use it consistently.
- **edge-tts opens its output path directly** — an MSYS/git-bash `/tmp/x.mp3` raises
  `FileNotFoundError`. Pass a native path.
- **`WSServerHandshakeError: 403`** on every clip = the upstream `Sec-MS-GEC` token scheme changed.
  Fix is `pip install -U edge-tts`, not a network/quota problem. Smoke-test one clip before
  relaunching a big batch:
  ```python
  import asyncio, edge_tts
  asyncio.run(edge_tts.Communicate('Safety test', 'en-IN-NeerjaNeural').save('t.mp3'))
  ```

## If text changes but words don't

Most "stale" clips after an answer rebalance are the same words moved to a different letter.
Index existing clips by `(lang, normalised spoken text)` from the old `vo_script.json` and copy
rather than re-synthesise. On the v3 round that turned 1224 required clips into 567 unchanged +
243 remapped + only 414 needing TTS. Stage into a scratch folder, assert every expected file
exists and is > 2000 bytes, and only then swap over the live folder.
