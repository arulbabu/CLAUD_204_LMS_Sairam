"""Capture screenshots of the newly added Environment questions (qno 71-93).

Drives its OWN headless Chrome over raw CDP — never touches the user's browser.
Two shots per question: the question as the learner sees it, and the same question
with Show Answer pressed (correct option revealed).

Usage: python capture_env.py <outdir> --url http://localhost:8731/index.html [--port 9344]
"""
import base64, json, os, shutil, subprocess, sys, time, urllib.parse, urllib.request

import websocket  # websocket-client

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PROFILE = os.path.join(os.environ.get("LOCALAPPDATA", r"C:\Temp"), "Temp", "env_cap_profile")
FIRST_QNO = 71


class CDP:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=60)
        self.i = 0

    def send(self, method, **params):
        self.i += 1
        self.ws.send(json.dumps({"id": self.i, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.i:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    def js(self, expr):
        r = self.send("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
        return r.get("result", {}).get("value")

    def shot(self, path):
        d = self.send("Page.captureScreenshot", format="png")
        with open(path, "wb") as f:
            f.write(base64.b64decode(d["data"]))

    def close(self):
        self.ws.close()


def launch(port, width, height):
    shutil.rmtree(PROFILE, ignore_errors=True)
    os.makedirs(PROFILE, exist_ok=True)
    proc = subprocess.Popen([
        CHROME, "--headless=new", f"--remote-debugging-port={port}",
        f"--user-data-dir={PROFILE}", f"--window-size={width},{height}",
        "--hide-scrollbars", "--mute-audio", "--no-first-run",
        "--no-default-browser-check", "--disable-gpu", "--disable-extensions",
        "--force-device-scale-factor=1", "about:blank",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(80):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=1) as r:
                json.load(r)
            return proc
        except Exception:
            time.sleep(0.25)
    raise RuntimeError("headless chrome did not come up")


def new_page(port, url):
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/json/new?{urllib.parse.quote(url, safe='')}", method="PUT")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)["webSocketDebuggerUrl"]


def main(outdir, url, port=9344, width=1600, height=900):
    os.makedirs(outdir, exist_ok=True)
    proc = launch(port, width, height)
    try:
        c = CDP(new_page(port, url))
        c.send("Page.enable")
        c.send("Runtime.enable")
        c.send("Emulation.setDeviceMetricsOverride", width=width, height=height,
               deviceScaleFactor=1, mobile=False)
        for _ in range(80):
            if c.js('!!document.getElementById("startBtn")'):
                break
            time.sleep(0.25)
        time.sleep(1.0)

        # Settings: voice-over off (silent capture), Show Answer button on, linear order.
        c.js('(()=>{document.getElementById("settingsBtn").click();'
             'const v=document.getElementById("voToggle"); if(v&&v.checked)v.click();'
             'const s=document.getElementById("showAnswerBtnToggle"); if(s&&!s.checked)s.click();'
             'const r=document.getElementById("randomToggle"); if(r&&r.checked)r.click();'
             'document.getElementById("settingsDone").click(); return 1;})()')
        time.sleep(0.5)
        c.js('document.getElementById("startBtn").click()')
        time.sleep(1.2)

        total = c.js("QUIZ_QUESTIONS.length")
        start_index = c.js(
            '(()=>{for(let i=0;i<QUIZ_QUESTIONS.length;i++)'
            f'if(QUIZ_QUESTIONS[i].qno==={FIRST_QNO}) return i; return -1;}})()')
        if start_index < 0:
            raise RuntimeError("qno %d not found in bank" % FIRST_QNO)
        print(f"bank={total} first Environment question at index {start_index}", flush=True)

        def cur_qno():
            return c.js('(()=>{const q=QUIZ_QUESTIONS[window.__idx!==undefined?window.__idx:0];'
                        'return document.getElementById("questionMeta").textContent;})()')

        def advance():
            c.js('(()=>{const n=document.getElementById("nextBtn");'
                 'n.disabled=false; n.click(); return 1;})()')

        # Walk forward to the first Environment question without answering.
        for _ in range(start_index):
            advance()
            time.sleep(0.12)
        time.sleep(0.8)

        log = []
        for n in range(23):
            qtext = c.js('document.getElementById("questionText").textContent')
            meta = c.js('document.getElementById("questionMeta").textContent')
            qno = FIRST_QNO + n
            time.sleep(0.45)
            c.shot(os.path.join(outdir, "q%d_question.png" % qno))
            # Reveal the correct answer.
            c.js('(()=>{const b=document.getElementById("showAnswerBtn");'
                 'if(b){b.disabled=false;b.style.display="";b.click();}return 1;})()')
            time.sleep(0.7)
            c.shot(os.path.join(outdir, "q%d_answer.png" % qno))
            correct = c.js('(()=>{const e=document.querySelector(".option-btn.correct,'
                           '.option-btn.is-correct,.option-btn[data-correct=\\"1\\"]");'
                           'return e?e.textContent.trim():"";})()')
            log.append({"qno": qno, "meta": meta, "question": qtext, "revealed": correct})
            print(f"  q{qno} {meta} | {qtext[:60]}", flush=True)
            if n < 22:
                advance()
                time.sleep(0.35)

        with open(os.path.join(outdir, "_log.json"), "w", encoding="utf-8") as f:
            json.dump(log, f, ensure_ascii=False, indent=1)
        c.close()
        print("captured", len(log) * 2, "shots ->", outdir)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    out = sys.argv[1]
    url, port = "http://localhost:8731/index.html", 9344
    for i, a in enumerate(sys.argv):
        if a == "--url":
            url = sys.argv[i + 1]
        if a == "--port":
            port = int(sys.argv[i + 1])
    main(out, url, port)
