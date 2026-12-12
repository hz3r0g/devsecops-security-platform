pipeline {
    agent any
    options { timeout(time: 25, unit: 'MINUTES') }
    stages {
        stage('Environment check') {
            steps {
                sh 'git --version && python3 --version && docker version'
            }
        }
        stage('Docker smoke test') {
            steps {
                sh 'docker run --rm hello-world'
            }
        }
        stage('API tests') {
            steps {
                sh 'git archive -o app.tar HEAD app'
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE', catchInterruptions: false) {
                    sh '''
                        docker run --rm -i node:22-bookworm-slim sh -ec '
                            cd /tmp
                            tar -xf -
                            cd app
                            npm ci --ignore-scripts --no-audit --no-fund
                            npm test
                        ' < app.tar
                    '''
                }
            }
        }
        stage('Semgrep') {
            steps {
                sh '''
                    mkdir -p reports
                    docker run --rm -i -v devsecops-semgrep-pip-cache:/root/.cache/pip python:3.13-slim sh -ec '
                        pip install --disable-pip-version-check --quiet semgrep==1.189.0 >&2
                        cd /tmp
                        tar -xf -
                        semgrep scan --metrics=off --disable-version-check --strict --jobs=1 \
                            --config p/nodejs --config p/javascript --json app/src
                    ' < app.tar > "reports/semgrep-${BUILD_NUMBER}.json"
                '''
                sh '''python3 - <<'PY'
import json
import os
from pathlib import Path

report = Path("reports") / ("semgrep-" + os.environ["BUILD_NUMBER"] + ".json")
data = json.loads(report.read_text())
expected = {str(path) for path in Path("app/src").rglob("*.js")}
scanned = set(data["paths"]["scanned"])
if not expected or not expected.issubset(scanned) or data["errors"]:
    raise SystemExit("Semgrep did not complete a clean scan of all JavaScript source files")
print(f"Semgrep scanned {len(scanned)} files, found {len(data['results'])} findings")
PY'''
                archiveArtifacts artifacts: "reports/semgrep-${env.BUILD_NUMBER}.json", fingerprint: true
            }
        }
    }
}
