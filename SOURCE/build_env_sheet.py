"""Build a single self-contained HTML sheet of the 23 new Environment questions.

Each card shows the question screenshot and the Show-Answer screenshot side by side,
with the question text, the four options and the marked correct answer underneath.
Screenshots are inlined as base64 JPEGs so the file emails as one attachment.
"""
import base64, io, json, os, sys

from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = sys.argv[1] if len(sys.argv) > 1 else r"D:\LMS_FEEDBACK\env_shots"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(BASE, "LT_Quiz_Environment_Section.html")
SRC = os.path.join(BASE, "SOURCE", "environment_questions.json")
WIDTH = 900
QUALITY = 80


def b64(path):
    im = Image.open(path).convert("RGB")
    if im.width > WIDTH:
        im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=QUALITY, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def main():
    src = json.load(open(SRC, encoding="utf-8"))["questions"]
    log = {e["qno"]: e for e in json.load(
        open(os.path.join(SHOTS, "_log.json"), encoding="utf-8"))}

    cards = []
    for q in src:
        qno = q["qno"]
        a = os.path.join(SHOTS, "q%d_question.png" % qno)
        b = os.path.join(SHOTS, "q%d_answer.png" % qno)
        opts = "".join(
            '<li class="%s"><b>%s.</b> %s</li>' % (
                "ok" if L == q["correct"] else "", L, esc(q["o"][L]["en"]))
            for L in ("A", "B", "C", "D"))
        cards.append(f"""
<section class="card" id="q{qno}">
  <h2>Q{qno} <span class="src">client doc no. {q['srcNo']}</span>
      <span class="slot">{esc(log.get(qno, {}).get('meta', ''))}</span></h2>
  <p class="qtext">{esc(q['q']['en'])}</p>
  <div class="tr"><span class="lbl">தமிழ்</span>{esc(q['q']['ta'])}</div>
  <div class="tr"><span class="lbl">हिंदी</span>{esc(q['q']['hi'])}</div>
  <ul class="opts">{opts}</ul>
  <div class="shots">
    <figure><img src="{b64(a)}" alt="Q{qno} question"><figcaption>Question</figcaption></figure>
    <figure><img src="{b64(b)}" alt="Q{qno} answer"><figcaption>Answer revealed — correct option {q['correct']}</figcaption></figure>
  </div>
</section>""")

    nav = " ".join('<a href="#q%d">Q%d</a>' % (q["qno"], q["qno"]) for q in src)
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<title>L&amp;T Quiz — Environment section (23 new questions)</title>
<style>
 body{{font:15px/1.5 "Segoe UI",Arial,sans-serif;margin:0;background:#f4f7fb;color:#15243a}}
 header{{background:#004F8A;color:#fff;padding:22px 28px}}
 header h1{{margin:0 0 4px;font-size:22px}} header p{{margin:0;opacity:.85;font-size:14px}}
 nav{{position:sticky;top:0;background:#fff;border-bottom:1px solid #d9e2ee;padding:8px 28px;
      font-size:12px;z-index:5}}
 nav a{{display:inline-block;margin:2px 6px 2px 0;color:#004F8A;text-decoration:none}}
 .wrap{{padding:20px 28px 60px;max-width:1900px}}
 .card{{background:#fff;border:1px solid #dfe7f1;border-radius:10px;padding:18px 20px;margin:0 0 20px}}
 .card h2{{margin:0 0 6px;font-size:17px;color:#004F8A}}
 .src,.slot{{font-weight:400;font-size:12px;color:#6b7b90;margin-left:10px}}
 .qtext{{margin:0 0 8px;font-size:16px;font-weight:600}}
 .tr{{font-size:14px;color:#3b4a5e;margin:2px 0}}
 .lbl{{display:inline-block;width:56px;color:#8794a6;font-size:12px}}
 .opts{{list-style:none;padding:0;margin:10px 0 14px;display:grid;
        grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:4px 16px}}
 .opts li{{padding:5px 9px;border-radius:5px;background:#f2f5f9}}
 .opts li.ok{{background:#e3f7e8;border:1px solid #57b86c;font-weight:600}}
 .shots{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
 figure{{margin:0}} figure img{{width:100%;border:1px solid #dfe7f1;border-radius:6px;display:block}}
 figcaption{{font-size:12px;color:#6b7b90;padding-top:5px}}
 @media(max-width:1100px){{.shots{{grid-template-columns:1fr}}}}
</style>
<header>
  <h1>Environment section — 23 new questions</h1>
  <p>Added to the L&amp;T Heavy Civil safety quiz as questions 69–91 of 91 (internal nos. 71–93).
     English / Tamil / Hindi text and voice-over; no scene images.</p>
</header>
<nav>{nav}</nav>
<div class="wrap">{''.join(cards)}</div>
</html>"""
    open(OUT, "w", encoding="utf-8").write(html)
    print("wrote", OUT, round(os.path.getsize(OUT) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
