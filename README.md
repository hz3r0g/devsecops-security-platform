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
| `reports/zap-<number>.json` | OWASP ZAP passive analysis of GET /health and GET /api/findings on an isolated temporary instance. No crawling or active attacks. |
| `reports/security-gate-<number>.json` | Overall decision, per-report status, counts by severity and number of blocking findings. |

The multi-stage build uses npm to install production dependencies. The Alpine runtime contains the Node binary and application dependencies. Jenkins verifies that the runtime user is unprivileged, npm and npx are absent, and the API responds to its health check.

**Security Gate** reads five JSON reports for the current build. It blocks on Semgrep ERROR, HIGH or CRITICAL, any Gitleaks finding, HIGH or CRITICAL in either Trivy scan (including unfixed issues), or ZAP MEDIUM or HIGH. Other findings remain visible for review. A missing report, invalid structure or unrecognized severity fails the gate. Jenkins archives the decision even on failure. The SBOM remains an inventory. Test failures and scanner errors independently fail the build.

Run `python3 -B infra/jenkins/test_security_gate.py` from the repository root to test the policy using synthetic reports.

For a standalone run on Kali, build with `sudo docker build -t devsecops-findings-api:local app` from the repository root. Run `sudo docker run --rm -p 127.0.0.1:3001:3000 devsecops-findings-api:local` and open http://127.0.0.1:3001/health on Kali.

### Kali startup

After initial setup, run `bash infra/enable-autostart.sh` as the Kali user. It checks Docker and SSH, enables the two user services before login and applies Compose's always-restart policy to the existing lab containers in place. Type the sudo password only in the Kali terminal. Docker can start both containers concurrently on boot. Wait for the Docker health check and Jenkins initialization before running builds.

To keep the containers stopped across reboots, use `sudo docker compose down`. Named volumes retain Jenkins settings, certificates and lab images. Restore with `sudo docker compose up -d`.

## Security dashboard

Download `reports/dashboard-<number>.html` from Jenkins Build Artifacts and open it locally. Each pipeline run exports a standalone snapshot and an aggregate JSON file, even when a scanner fails. The Jenkins artifact preview may restrict scripts. Links use the lab tunnel at http://127.0.0.1:18080 and require your Jenkins login.

The exporter reads up to 50 runs of devsecops-test using Jenkins build metadata and the controller's local artifact store. The newest status and elapsed time reflect the start of the dashboard export. Older rows use final Jenkins results. PASS rate counts SUCCESS out of SUCCESS plus FAILURE. Missing reports are excluded from chart lines. The gate column uses recorded multi-tool decisions only. Findings are report entries and may overlap across scanners. CSV follows the range and history filter.

Run `python3 -B dashboard/test_dashboard.py` from the project root to check aggregation and redaction.

### Live view

On Kali, run `systemctl --user enable --now "$PWD/dashboard/devsecops-dashboard.service"` from the repository root. The user service needs the Docker bridge and an active Kali user manager. The receiver accepts only aggregate JSON from the lab Jenkins address 172.18.0.2 on 172.18.0.1 port 18763. Compose pins Docker-in-Docker to 172.18.0.3. Run bash infra/apply-network.sh once between builds when migrating from dynamic addresses. This briefly stops Jenkins and preserves named volumes. The latest snapshot is stored at ~/.local/state/devsecops-dashboard/latest.json. A failed sync logs a warning. A subsequent successful sync also includes recent history.

On Windows, keep `ssh -NT -o ExitOnForwardFailure=yes -L 127.0.0.1:18762:127.0.0.1:18762 kali@VM_IP` running and open http://127.0.0.1:18762/ . The live view polls every 10 seconds. Selecting an older build keeps it selected while it remains in range. Downloaded HTML remains offline. Run `python3 -B dashboard/test_live.py` to check snapshot validation.
