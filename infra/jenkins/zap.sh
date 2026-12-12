#!/usr/bin/env bash
set -euo pipefail

mkdir -p reports
report="reports/zap-${BUILD_NUMBER}.json"
image=ghcr.io/zaproxy/zaproxy:stable
docker image inspect "$image" >/dev/null 2>&1 || docker pull "$image"
api=$(docker run -d --network none "$API_IMAGE")
cleanup() {
    if [[ -n ${zap:-} ]]; then docker rm -f "$zap" >/dev/null || true; fi
    docker rm -f "$api" >/dev/null
}
trap cleanup EXIT
for attempt in {1..30}; do
    status=$(docker inspect --format '{{.State.Health.Status}}' "$api")
    [[ $status == healthy ]] && break
    sleep 1
done
[[ $status == healthy ]] || { echo 'API unavailable for ZAP' >&2; exit 1; }

zap=$(docker create --network "container:$api" --memory 768m --user zap "$image" \
    zap.sh -Xmx384m -cmd -silent -autorun /tmp/plan.yaml)
docker cp infra/jenkins/zap.yaml "$zap:/tmp/plan.yaml"
docker start -a "$zap"
test "$(docker inspect --format '{{.State.ExitCode}}' "$zap")" = 0
docker cp "$zap:/tmp/zap.json" "$report"
python3 - "$report" <<'PY'
import json
import sys
from collections import Counter

with open(sys.argv[1]) as stream:
    data = json.load(stream)
sites = data["site"]
if not data.get("@version") or not isinstance(sites, list):
    raise ValueError("Invalid ZAP report")
counts = Counter()
for site in sites:
    if site["@name"] != "http://127.0.0.1:3000":
        raise ValueError("Unexpected ZAP target")
    counts.update(int(alert["riskcode"]) for alert in site["alerts"])
print(f"ZAP passive alerts: High={counts[3]} Medium={counts[2]} Low={counts[1]} Info={counts[0]}")
PY
