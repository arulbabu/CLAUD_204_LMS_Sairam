# Feedback v4: install client-supplied images.
# Client numbers are DISPLAY POSITIONS; qno29/qno36 were removed, so
# client Qp -> qno p (p<=28), p+1 (29-34), p+2 (>=35). Verified by vision
# anchors (Q33 overloaded scaffold->q34, Q59 optA lepto water->q61-A, etc.)
import os, shutil
from PIL import Image

SRC = r"C:\Users\ABDON\AppData\Local\Temp\fb_v4\beta verison feedbacks"
QUIZ = r"D:\OneDrive - kuvira Cybernetics\KUVIRA_2_New\CLAUD_204_LMS_Sairam\scorm-quiz"
BK = r"D:\OneDrive - kuvira Cybernetics\KUVIRA_2_New\CLAUD_204_LMS_Sairam\LT_Quiz_BeforeAfter_v4\before"
os.makedirs(BK, exist_ok=True)

# (source png, target rel path, kind)  kind: main=1100x614 16:9, opt=480x358 4:3
JOBS = [
    ("Q4_ Main image.png",        "assets/images/q4.jpg",  "main"),
    ("Q12_ main image.png",       "assets/images/q12.jpg", "main"),
    ("Q14_ main image.png",       "assets/images/q14.jpg", "main"),
    ("Q24_ main image.png",       "assets/images/q24.jpg", "main"),
    ("Q26_ main image.png",       "assets/images/q26.jpg", "main"),
    ("Q33_ main image.png",       "assets/images/q34.jpg", "main"),
    ("Q35_ main image.png",       "assets/images/q37.jpg", "main"),
    ("Q37_ main image.png",       "assets/images/q39.jpg", "main"),
    ("Q39_ main image.png",       "assets/images/q41.jpg", "main"),
    ("Q40_ main image.png",       "assets/images/q42.jpg", "main"),
    ("Q46_ main image.png",       "assets/images/q48.jpg", "main"),
    ("Q48_ main image.png",       "assets/images/q50.jpg", "main"),
    ("Q52_ main image.png",       "assets/images/q54.jpg", "main"),
    ("Q59_ main image.png",       "assets/images/q61.jpg", "main"),
    ("Q66_ main image.png",       "assets/images/q68.jpg", "main"),
    ("Q67_ main image.png",       "assets/images/q69.jpg", "main"),
    ("Q68_ main image.png",       "assets/images/q70.jpg", "main"),
    # option images: target = file wired to that LETTER in quiz-data.js
    ("Q4_ option D image.png",    "assets/images/options/q4-B.jpg",  "opt"),  # qno4  D -> q4-B
    ("Q2_option D.png",           "assets/images/options/q2-D.jpg",  "opt"),  # qno2  D -> q2-D
    ("Q9_option D.png",           "assets/images/options/q9-B.jpg",  "opt"),  # qno9  D -> q9-B (doc says 'Q2_option D' but zip ships Q9_option D)
    ("Q59_ option A image.png",   "assets/images/options/q61-B.jpg", "opt"),  # qno61 A -> q61-B
]

def crop_to(im, ratio):
    w, h = im.size
    if w / h > ratio:  # too wide
        nw = int(h * ratio); x = (w - nw) // 2; return im.crop((x, 0, x + nw, h))
    nh = int(w / ratio); y = (h - nh) // 2; return im.crop((0, y, 0 + w, y + nh))

for src, rel, kind in JOBS:
    sp = os.path.join(SRC, src)
    tp = os.path.join(QUIZ, rel.replace("/", os.sep))
    assert os.path.isfile(sp), "missing source: " + src
    assert os.path.isfile(tp), "missing target: " + rel
    # backup once
    bp = os.path.join(BK, rel.replace("/", "__"))
    if not os.path.exists(bp):
        shutil.copy2(tp, bp)
    im = Image.open(sp).convert("RGB")
    if kind == "main":
        im = crop_to(im, 1100 / 614).resize((1100, 614), Image.LANCZOS)
        im.save(tp, "JPEG", quality=85, optimize=True)
    else:
        im = crop_to(im, 480 / 358).resize((480, 358), Image.LANCZOS)
        im.save(tp, "JPEG", quality=80, optimize=True)
    print("OK", src, "->", rel, os.path.getsize(tp) // 1024, "KB")

print("\nAll", len(JOBS), "images installed; backups in", BK)
