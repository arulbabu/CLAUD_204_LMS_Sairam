#!/usr/bin/env bash
# Deploy the quiz build to kuvira.in/LNT-heavy-civil-safety-quiz/ (kuvira-web-01).
#
# The site is a plain static folder bind-mounted read-only into the shared front Caddy
# (/opt/kuvira-web/sites -> /srv/sites), so a deploy is just: swap the directory.
# No container restart is needed — file_server reads from disk on every request.
#
# Route: zip -> S3 deploy bucket -> presigned URL -> SSM RunShellScript on the box.
# SSH to this instance is not reachable from outside the VPC; SSM is the supported path.
# Requires the claude-admin AWS profile (ssm:SendCommand + s3 write).
set -euo pipefail

INSTANCE=i-070627ad4cbaa832c
REGION=ap-south-1
BUCKET=kuvira-web01-deploy-752368819535
KEY=ci/lt-quiz/v5-environment.zip
SITE=/opt/kuvira-web/sites/LNT-heavy-civil-safety-quiz
export AWS_PROFILE=claude-admin AWS_REGION=$REGION

URL=$(aws s3 presign "s3://$BUCKET/$KEY" --expires-in 3600 --region $REGION)

# Written to a file on the box and run with bash, so quoting survives the SSM JSON hop.
read -r -d '' SCRIPT <<REMOTE || true
set -euo pipefail
SITE=$SITE
STAGE=\$SITE.stage-\$\$
TS=\$(date +%Y%m%d-%H%M%S)

cd /tmp
rm -f lt-quiz.zip
curl -fsS -o lt-quiz.zip "$URL"
echo "downloaded \$(stat -c%s lt-quiz.zip) bytes"

rm -rf "\$STAGE"; mkdir -p "\$STAGE"
if command -v unzip >/dev/null; then
  unzip -q lt-quiz.zip -d "\$STAGE"
else
  python3 -c "import zipfile,sys;zipfile.ZipFile('lt-quiz.zip').extractall(sys.argv[1])" "\$STAGE"
fi

# Verify the staged build BEFORE touching the live directory.
test -f "\$STAGE/index.html"
test -f "\$STAGE/js/quiz-data.js"
grep -q "qno: 93" "\$STAGE/js/quiz-data.js"
NEW=\$(find "\$STAGE" -type f | wc -l)
AUD=\$(find "\$STAGE/assets/audio" -name "q9[0-3]-*.mp3" | wc -l)
echo "staged files=\$NEW env-audio(q90-93)=\$AUD"
test "\$NEW" -gt 1700
test "\$AUD" -gt 50

chown -R root:root "\$STAGE"
find "\$STAGE" -type d -exec chmod 755 {} +
find "\$STAGE" -type f -exec chmod 644 {} +

# Keep exactly one rollback copy: drop the previous .bak, demote the live dir, promote staging.
ls -d \$SITE.bak-* 2>/dev/null | while read -r d; do echo "removing old backup \$d"; rm -rf "\$d"; done
mv "\$SITE" "\$SITE.bak-\$TS"
mv "\$STAGE" "\$SITE"
rm -f /tmp/lt-quiz.zip

echo "--- live now:"
ls -la "\$SITE" | head -8
echo "live files=\$(find "\$SITE" -type f | wc -l)  backup=\$SITE.bak-\$TS"
grep -o "qno: [0-9]*" "\$SITE/js/quiz-data.js" | tail -2
df -h / | tail -1
REMOTE

# python here is the native Windows interpreter: it cannot open an MSYS /tmp path,
# so hand it a real Windows path for the scratch file.
SCRATCH="$LOCALAPPDATA/Temp/lt_deploy_remote.sh"
printf '%s' "$SCRIPT" > "$SCRATCH"
PAYLOAD=$(SCRATCH_WIN="$(cygpath -m "$SCRATCH")" C:/Python313/python.exe - <<'PY'
import json, os
body = open(os.environ["SCRATCH_WIN"], encoding="utf-8").read()
print(json.dumps({"commands": [
    "cat > /tmp/lt_deploy.sh <<'EOF_LT'\n" + body + "\nEOF_LT",
    "bash /tmp/lt_deploy.sh",
]}))
PY
)

CID=$(aws ssm send-command --instance-ids $INSTANCE --document-name AWS-RunShellScript \
        --comment "LNT quiz v5 Environment section" --timeout-seconds 900 \
        --cli-input-json "{\"Parameters\": $PAYLOAD}" \
        --query Command.CommandId --output text)
echo "SSM command $CID"

for i in $(seq 1 60); do
  sleep 10
  S=$(aws ssm get-command-invocation --command-id "$CID" --instance-id $INSTANCE --query Status --output text 2>/dev/null || echo Pending)
  echo "  status: $S"
  case "$S" in Success|Failed|Cancelled|TimedOut) break;; esac
done
echo "===== STDOUT"
aws ssm get-command-invocation --command-id "$CID" --instance-id $INSTANCE --query StandardOutputContent --output text
echo "===== STDERR"
aws ssm get-command-invocation --command-id "$CID" --instance-id $INSTANCE --query StandardErrorContent --output text | tail -20
[ "$S" = Success ]
