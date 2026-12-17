"""Append the 23 Environment induction questions (qno 71-93) to scorm-quiz/js/quiz-data.js.

Source of truth: SOURCE/environment_questions.json (client docx, EN + TA/HI translations).
No images are attached — the engine already handles image-less questions via the
`no-scene-image` layout class.

The existing quiz-data.js carries hand-applied client feedback (v2/v3/v4) that is NOT in
all_questions_en.json, so this script APPENDS to the live file instead of regenerating it.
Idempotent: refuses to run if qno 71 already exists.
"""
import json, os, re, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "scorm-quiz", "js", "quiz-data.js")
SRC = os.path.join(BASE, "SOURCE", "environment_questions.json")

CATEGORY = "Environment"


def jstr(s):
    return json.dumps(s, ensure_ascii=False)


def render(q):
    L = []
    L.append("  {")
    L.append("    qno: %d," % q["qno"])
    L.append("    category: %s," % jstr(CATEGORY))
    L.append("    question: {")
    L.append("      en: %s," % jstr(q["q"]["en"]))
    L.append("      ta: %s," % jstr(q["q"]["ta"]))
    L.append("      hi: %s" % jstr(q["q"]["hi"]))
    L.append("    },")
    L.append("    imageCaption: \"\",")
    L.append("    options: {")
    letters = ["A", "B", "C", "D"]
    for i, k in enumerate(letters):
        o = q["o"][k]
        L.append("      %s: {" % k)
        L.append("        en: %s," % jstr(o["en"]))
        L.append("        ta: %s," % jstr(o["ta"]))
        L.append("        hi: %s" % jstr(o["hi"]))
        L.append("      }" + ("," if i < len(letters) - 1 else ""))
    L.append("    },")
    L.append("    correct: %s" % jstr(q["correct"]))
    L.append("  }")
    return "\n".join(L)


def main():
    src = json.load(open(SRC, encoding="utf-8"))["questions"]
    txt = open(DATA, encoding="utf-8").read()

    if re.search(r"^\s*qno:\s*71\s*,", txt, re.M):
        print("qno 71 already present — nothing to do.")
        return 0

    m = re.search(r"\n\];\s*\n", txt)
    if not m:
        print("ERROR: could not find end of QUIZ_QUESTIONS array")
        return 1

    block = ",\n" + ",\n".join(render(q) for q in src)
    out = txt[: m.start()] + block + txt[m.start():]
    open(DATA, "w", encoding="utf-8").write(out)
    print("appended %d questions (qno %d-%d)" % (len(src), src[0]["qno"], src[-1]["qno"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
