"""Append vo_script.json entries for the Environment questions (qno 71-93).

Reads SOURCE/environment_questions.json so the spoken script cannot drift from the
on-screen text in quiz-data.js (both are rendered from the same source file).
Idempotent: skips questions already present.
"""
import json, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VO = os.path.join(BASE, "vo_script.json")
SRC = os.path.join(BASE, "SOURCE", "environment_questions.json")
LANGS = ("en", "ta", "hi")


def clean(s):
    return " ".join(str(s).split()).strip()


def main():
    vo = json.load(open(VO, encoding="utf-8"))
    src = json.load(open(SRC, encoding="utf-8"))["questions"]
    lead = vo["leadIn"]
    added = 0
    for q in src:
        key = str(q["qno"])
        if key in vo["questions"]:
            continue
        letter = q["correct"]
        entry = {
            "correctLetter": letter,
            "q": {L: clean(q["q"][L]) for L in LANGS},
            "correct": {L: clean(q["o"][letter][L]) for L in LANGS},
            "options": {
                k: {L: clean(v[L]) for L in LANGS} for k, v in q["o"].items()
            },
        }
        entry["wrong"] = {
            L: f"{lead[L]}, {entry['correct'][L]}" for L in LANGS
        }
        vo["questions"][key] = entry
        added += 1

    json.dump(vo, open(VO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("added %d vo entries; total %d" % (added, len(vo["questions"])))


if __name__ == "__main__":
    main()
