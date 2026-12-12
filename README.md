# DevSecOps Security Platform

Phase 1 runs Jenkins on a dedicated Kali VM. Jenkins reaches a separate Docker-in-Docker daemon using a TLS client certificate. The daemon runs privileged inside this VM. Only use this lab with trusted pipeline code. The Jenkins web port binds to the VM loopback address.

## Start on Kali

Install Docker Engine and Compose v2 from the Kali repository if needed. Enter the sudo password in your own terminal.

```bash
sudo apt update && sudo apt install --no-remove docker.io docker-compose
sudo systemctl start docker
cd ~/projects/devsecops-security-platform
sudo docker compose config -q && sudo docker compose up -d --build
sudo docker compose ps
```

Open http://127.0.0.1:8080 on Kali. To open Jenkins on Windows, keep an SSH tunnel running in PowerShell (`ssh -N -L 127.0.0.1:18080:127.0.0.1:8080 kali@VM_IP`) and open http://127.0.0.1:18080 there. Replace VM_IP with the guest address.

Read the initial password in your own Kali terminal and enter it in the setup wizard. Keep it out of screenshots, reports and chat.

```bash
sudo docker compose exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

Finish the setup wizard and create your admin account. From the repository root, run `systemctl --user enable --now "$PWD/infra/jenkins/devsecops-lab-git.service"` to serve committed revisions to Jenkins. This user service listens on the lab Docker bridge at `172.18.0.1:9418` and allows read-only access to this project. It runs while the Kali user service manager is active.

Configure the Pipeline job `devsecops-test` with **Pipeline script from SCM**, select **Git**, and enter `git://172.18.0.1/devsecops-security-platform/.git`. Set the branch to `*/main` and the script path to `Jenkinsfile`.

Choose **Build Now**. Jenkins runs `npm test`, scans the checked-out commit, then builds `devsecops-findings-api:<number>` inside the lab Docker daemon. Jenkins checks `/health` in a temporary container and uses the same image for the vulnerability report and SBOM. Each successful scan saves a fingerprinted JSON artifact under the build's **Build Artifacts**.

| Artifact | Coverage |
| --- | --- |
| `reports/semgrep-<number>.json` | Node.js and JavaScript rules for `app/src` |
| `reports/trivy-<number>.json` | npm inventory and known vulnerabilities in `app/package-lock.json`, including development dependencies |
| `reports/gitleaks-<number>.json` | Git history reachable from the build commit. Each finding retains the rule ID, file, line and commit. A clean scan produces `[]`. |
| `reports/trivy-image-<number>.json` | OS and application package inventory with known vulnerabilities in the built image |
| `reports/sbom-<number>.json` | CycloneDX JSON inventory of the same image |
| `reports/zap-<number>.json` | OWASP ZAP passive analysis of GET /health and GET /api/findings on an isolated temporary instance. Alerts are informational for the pipeline. No crawling or active attacks. |

The multi-stage build uses npm to install production dependencies. The Alpine runtime contains the Node binary and application dependencies. Jenkins verifies that the runtime user is unprivileged, npm and npx are absent, and the API responds to its health check.

After report archival, **Security Gate** fails the build for any HIGH or CRITICAL finding in the Trivy image report, including findings without fixes. A missing or invalid image report also fails the gate. Other findings remain available for review. Test failures and scanner errors fail the build while allowing subsequent scanners to run.

For a standalone run on Kali, build with `sudo docker build -t devsecops-findings-api:local app` from the repository root. Run `sudo docker run --rm -p 127.0.0.1:3001:3000 devsecops-findings-api:local` and open http://127.0.0.1:3001/health on Kali.

Stop the lab from the project directory with `sudo docker compose down`. Named volumes retain Jenkins settings, certificates and lab images.
