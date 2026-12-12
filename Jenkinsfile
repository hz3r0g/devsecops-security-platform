def scanAndArchive(String scanner) {
    catchError(buildResult: 'FAILURE', stageResult: 'FAILURE', catchInterruptions: false) {
        sh "bash infra/jenkins/scan.sh ${scanner}"
        archiveArtifacts artifacts: "reports/${scanner}-${env.BUILD_NUMBER}.json", fingerprint: true
    }
}

pipeline {
    agent any
    environment {
        API_IMAGE = "devsecops-findings-api:${env.BUILD_NUMBER}"
    }
    options {
        timeout(time: 35, unit: 'MINUTES')
        disableConcurrentBuilds()
    }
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
            steps { scanAndArchive('semgrep') }
        }
        stage('Trivy SCA') {
            steps { scanAndArchive('trivy') }
        }
        stage('Gitleaks') {
            steps { scanAndArchive('gitleaks') }
        }
        stage('Build and check API image') {
            steps {
                sh 'bash infra/jenkins/build-image.sh'
            }
        }
        stage('Trivy image') {
            steps { scanAndArchive('trivy-image') }
        }
        stage('CycloneDX SBOM') {
            steps { scanAndArchive('sbom') }
        }
        stage('OWASP ZAP passive DAST') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE', catchInterruptions: false) {
                    sh 'bash infra/jenkins/zap.sh'
                    archiveArtifacts artifacts: "reports/zap-${env.BUILD_NUMBER}.json", fingerprint: true
                }
            }
        }
        stage('Security Gate') {
            steps {
                sh 'python3 -B infra/jenkins/security_gate.py "$BUILD_NUMBER"'
            }
            post {
                always {
                    archiveArtifacts artifacts: "reports/security-gate-${env.BUILD_NUMBER}.json", fingerprint: true
                }
            }
        }
    }
    post {
        always {
            script {
                def rows = []
                def run = currentBuild
                while (run != null && rows.size() < 50) {
                    rows.add("${run.number} ${run.currentResult} ${run.startTimeInMillis} ${run.duration}".toString())
                    run = run.previousBuild
                }
                writeFile file: 'reports/history.txt', text: rows.join('\n')
                sh 'python3 -B dashboard/dashboard.py'
                archiveArtifacts artifacts: "reports/dashboard-${env.BUILD_NUMBER}.*", fingerprint: true
                sh 'python3 -B dashboard/publish.py'
            }
        }
    }
}
