# Deployment — kuvira.in/LNT-heavy-civil-safety-quiz/

The quiz is a **plain static folder**. No build step, no server-side code, all paths relative.
Deploying = replacing one directory on one EC2 box.

Live URL: **https://kuvira.in/LNT-heavy-civil-safety-quiz/**

## Where it actually lives

| Thing | Value |
|---|---|
| Host | AWS EC2 `kuvira-web-01`, instance `i-070627ad4cbaa832c`, `35.154.43.207`, ap-south-1, ARM64 |
| Site directory on the box | `/opt/kuvira-web/sites/LNT-heavy-civil-safety-quiz` |
| Served by | the **shared front Caddy** container `kuvira-web-caddy-1` (also fronts kinloop.in, xrdock.in, ThamizhChat, dereed) |
| Mount | `/opt/kuvira-web/sites` → `/srv/sites` (read-only bind) |
| Caddy route | `handle_path /LNT-heavy-civil-safety-quiz/*` → `root * /srv/sites/LNT-heavy-civil-safety-quiz`, in `/opt/kuvira-web/Caddyfile` |
| Deploy bucket | `s3://kuvira-web01-deploy-752368819535/ci/lt-quiz/` |

The kuvira.in **Angular site** is a different thing on the same box (container `kuvira-web-app-1`,
deployed by GitHub Actions from `Kuvira-Cybernetics/PRO_101_KuviraWebsite20`). The quiz is NOT in
that repo and is NOT touched by that pipeline. Do not try to deploy the quiz through it.

## Access — the part that wastes time if you get it wrong

- **SSH to the box does not work from outside the VPC.** Port 22 times out on `35.154.43.207`.
  Don't hunt for a .pem; the `D:\AWS\kuvirapem.pem` / `~/.ssh/config` keys are for unrelated servers.
- **Use AWS SSM.** Requires the `claude-admin` AWS CLI profile
  (`~/.aws/credentials`, IAM user `claude-code-admin`, account 752368819535).
  - `claude-admin` → has `ssm:SendCommand` + S3 write. **This is the one that works.**
  - `suresh` (default profile) → Route 53 only. Denies `ec2:DescribeInstances` and `ssm:*`.
  - `claude-readonly` (`CaludeAccess`) → EC2/S3 read. Denies SSM.
- **Vercel is dead for this project.** The old `lt-heavy-civil-safety-quiz-kuvira.vercel.app` returns
  `402 / DEPLOYMENT_DISABLED` and the team `arulbabu-s-projects` is blocked ("exceeded our fair use
  limits"). Only the team owner can clear it in billing. Ignore `scorm-quiz/.vercel/`.

## Deploy

One command, from the project root:

```bash
bash SOURCE/deploy_kuvira.sh
```

It does, in order:

1. Zips nothing — it expects `LT_Quiz_v5_Environment_SITE.zip` already uploaded to the bucket.
   (Rebuild + upload steps below if the content changed.)
2. Presigns the S3 object for 1 hour.
3. Sends an `AWS-RunShellScript` SSM command that, **on the box**:
   - downloads the zip to `/tmp`,
   - extracts into a staging dir `…​.stage-$$`,
   - **verifies before touching the live folder**: `index.html` exists, `js/quiz-data.js` exists and
     contains the highest expected `qno`, file count > 1700, Environment audio clips present,
   - normalises ownership (`root:root`, dirs 755, files 644),
   - deletes the previous `.bak-*`, renames live → `.bak-<timestamp>`, renames staging → live.
4. Polls the command to completion and prints stdout/stderr.

**No container restart is needed.** Caddy's `file_server` reads from disk per request.

### Rebuilding the zip first (after any content change)

```bash
# from the project root — excludes .vercel, .env.local, .gitignore
C:/Python313/python.exe - <<'PY'
import os, zipfile
src, out = 'scorm-quiz', 'LT_Quiz_v5_Environment_SITE.zip'
EXCL = {'.vercel', '.env.local', '.gitignore', '.vercel_team_blocked'}
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in EXCL]
        for f in files:
            if f in EXCL: continue
            p = os.path.join(root, f)
            z.write(p, os.path.relpath(p, src))
print(out, round(os.path.getsize(out) / 1e6, 1), 'MB')
PY

AWS_PROFILE=claude-admin AWS_REGION=ap-south-1 \
  aws s3 cp LT_Quiz_v5_Environment_SITE.zip \
  s3://kuvira-web01-deploy-752368819535/ci/lt-quiz/v5-environment.zip --only-show-errors
```

Then `bash SOURCE/deploy_kuvira.sh`.

If you add questions past `qno: 93`, bump the guard inside `deploy_kuvira.sh`
(`grep -q "qno: 93"`) to the new highest number, or the safety check passes vacuously.

## Verify after deploying — always do this, "the command said Success" is not verification

```bash
B=https://kuvira.in/LNT-heavy-civil-safety-quiz
curl -s -o /dev/null -w '%{http_code}\n' $B/                       # 200
curl -s $B/js/quiz-data.js | grep -c "qno:"                        # question count
curl -s $B/js/quiz-data.js | grep -c 'category: "Environment"'     # 23
curl -s $B/js/quiz-data.js | grep -o "qno: [0-9]*" | tail -2       # highest qno
```

Audio: sample ~60 clips enumerated from `vo_script.json` and count status codes.
Use `curl -sI` and read `Content-Length` — `curl -o /dev/null -w "%{size_download}"`
reports `0B` for files that are serving perfectly fine and looks like a broken deploy.

Full end-to-end (walks all 23 Environment questions in headless Chrome against production,
asserts every revealed answer against the key, writes 46 screenshots):

```bash
C:/Python313/python.exe SOURCE/capture_env.py D:/LMS_FEEDBACK/env_shots_live \
  --url https://kuvira.in/LNT-heavy-civil-safety-quiz/ --port 9355
```

## Rollback

One previous build is always kept beside the live one. On the box:

```bash
cd /opt/kuvira-web/sites
mv LNT-heavy-civil-safety-quiz LNT-heavy-civil-safety-quiz.failed
mv LNT-heavy-civil-safety-quiz.bak-<timestamp> LNT-heavy-civil-safety-quiz
```

Run it through SSM the same way `deploy_kuvira.sh` does.

## Disk

The box was at **84% (3.2 GB free)** after the Environment round. The deploy script keeps exactly
one backup for that reason. Before another media-heavy round, check `df -h /` and clean up first —
a staging dir + a backup + the zip is ~200 MB of transient usage.

## SCORM packaging (separate from the website deploy)

The same folder doubles as a SCORM 1.2 package — `imsmanifest.xml` sits at the zip root.
`zip` is not installed on the Windows dev box; use Python's `zipfile`/`shutil.make_archive`.

**Known gap, deliberately untouched:** `imsmanifest.xml` lists only 11 files — no audio, no
`quiz-audio.js`, no `quiz-engine.js` additions. It has been that way since v1 and the client's LMS
tolerates it. If a stricter LMS ever rejects the package, regenerate the `<file href>` list from a
directory walk.
