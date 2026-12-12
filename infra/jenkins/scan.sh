#!/usr/bin/env bash
set -euo pipefail

scanner=$1
mkdir -p reports

scan_semgrep() {
    docker run --rm -i -v devsecops-semgrep-pip-cache:/root/.cache/pip python:3.13-slim sh -ec '
        pip install --disable-pip-version-check --quiet semgrep==1.189.0 >&2
        cd /tmp
        tar -xf -
        semgrep scan --metrics=off --disable-version-check --strict --jobs=1 \
            --config p/nodejs --config p/javascript --json app/src
    ' < app.tar
}

scan_trivy() {
    docker run --rm -i -v devsecops-trivy-cache:/cache --entrypoint sh aquasec/trivy:0.77.0 -ec '
        cd /tmp
        tar -xf -
        trivy fs --cache-dir /cache --no-progress --timeout 10m --scanners vuln \
            --pkg-types library --include-dev-deps --list-all-pkgs --format json app
    ' < app.tar
}

scan_gitleaks() {
    test "$(git rev-parse --is-shallow-repository)" = false
    git bundle create - HEAD | docker run --rm -i --network none --entrypoint sh \
        zricethezav/gitleaks:v8.30.1 -ec '
        cd /tmp
        cat > history.bundle
        git clone --quiet history.bundle repo
        cd repo
        gitleaks git --log-opts=HEAD --no-banner --redact=100 --exit-code 0 \
            --report-format json --report-path /tmp/findings.json . >&2
        cat /tmp/findings.json
    '
}

scan_image() {
    docker image save "$API_IMAGE" | docker run --rm -i -v devsecops-trivy-cache:/cache \
        --entrypoint sh aquasec/trivy:0.77.0 -ec '
        cat > /tmp/api.tar
        trivy image --input /tmp/api.tar --cache-dir /cache --no-progress --timeout 10m "$@"
    ' sh "$@"
}

case "$scanner" in
    semgrep|trivy|gitleaks) "scan_$scanner" ;;
    trivy-image) scan_image --scanners vuln --list-all-pkgs --format json ;;
    sbom) scan_image --format cyclonedx ;;
    *) exit 2 ;;
esac | python3 infra/jenkins/check_report.py "$scanner" > "reports/$scanner-${BUILD_NUMBER}.json"
