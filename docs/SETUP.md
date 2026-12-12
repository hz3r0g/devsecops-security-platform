# Run the Jenkins lab

[Overview](../README.md) · [Security policy](../SECURITY.md)

## 1. Prepare the VM

Use a dedicated Kali Linux VM with systemd, Git, Python 3, Docker Engine and Compose v2. The VM needs network access for images, packages, rules and vulnerability data. The lab uses Docker-in-Docker in privileged mode.

Clone the full repository into `~/projects/devsecops-security-platform` on the `main` branch. The systemd units expect this location and Gitleaks needs the full history. Run the following from the repository root as the regular lab user.

```bash
sudo apt update
sudo apt install --no-remove git python3 docker.io docker-compose
sudo systemctl enable --now docker
sudo docker compose config -q
sudo docker compose up -d --build
sudo docker compose ps
```

Check for a healthy Docker service and a running Jenkins container. The [Compose file](../compose.yaml) reserves `172.18.0.0/16`. Use a VM where this subnet is available.

| Component | Address in the lab | Purpose |
| --- | --- | --- |
| Bridge gateway | `172.18.0.1` | Read-only Git on 9418 and dashboard receiver on 18763 |
| Jenkins | `172.18.0.2` | Only accepted publisher IP for the dashboard |
| Docker-in-Docker | `172.18.0.3` | Docker API via `tcp://docker:2376` with client TLS |
| VM loopback | `127.0.0.1` | Jenkins on 8080 and live dashboard on 18762 |

## 2. Start the bridge services

```bash
systemctl --user enable --now "$PWD/infra/jenkins/devsecops-lab-git.service"
systemctl --user enable --now "$PWD/dashboard/devsecops-dashboard.service"
systemctl --user is-active devsecops-lab-git devsecops-dashboard
git ls-remote git://172.18.0.1/devsecops-security-platform/.git HEAD
```

For startup before desktop login, install the SSH server if needed and run `bash infra/enable-autostart.sh` as the regular user. It enables SSH, Docker and user lingering, then verifies the restart policy on both containers. Enter sudo credentials only on the VM.

## 3. Connect and configure Jenkins

On Kali, open [Jenkins](http://127.0.0.1:8080/). For Windows access, replace `VM_IP` and the example username with your own values. Verify the SSH host key and keep this command running while using the lab.

```powershell
ssh -NT -o ExitOnForwardFailure=yes -L 127.0.0.1:18080:127.0.0.1:8080 -L 127.0.0.1:18762:127.0.0.1:18762 kali@VM_IP
```

On Windows, open [Jenkins through SSH](http://127.0.0.1:18080/). During first-time setup, read the unlock password privately on Kali with `sudo docker compose exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword`. Complete the wizard and create an administrator account.

Create a **Pipeline** job with these settings. The dashboard exporter uses the exact job name to look up previous reports on the controller.

| Setting | Value |
| --- | --- |
| Job name | `devsecops-test` |
| Definition | Pipeline script from SCM |
| SCM | Git |
| Repository URL | `git://172.18.0.1/devsecops-security-platform/.git` |
| Branch | `*/main` |
| Script path | `Jenkinsfile` |

Save and choose **Build Now**. Only committed changes on the VM are visible to Jenkins. Check **Console Output** for the gate decision and the dashboard publication message. A new lab starts its own build history.

## 4. Verify the results

Open the [live dashboard](http://127.0.0.1:18762/) after the first successful publication. The interface uses Vietnamese labels. **Tổng quan** shows the overview, **Lịch sử build** shows history and **Xuất CSV** downloads the filtered table. Report links use the Windows tunnel on port 18080.

Jenkins stores the following artifacts under `reports/`, with the build number in place of `N`.

| Files | Contents |
| --- | --- |
| `semgrep-N.json`, `gitleaks-N.json` | Source findings and redacted secret locations |
| `trivy-N.json`, `trivy-image-N.json` | Dependency and image inventories with vulnerabilities |
| `sbom-N.json`, `zap-N.json` | CycloneDX inventory and passive alerts |
| `security-gate-N.json` | Per-tool counts and overall decision |
| `dashboard-N.json`, `dashboard-N.html` | Aggregate history and standalone offline view |

Download the HTML and open it locally if the Jenkins preview blocks scripts. The live page polls every 10 seconds. The latest row reflects status and elapsed time at export. The next export includes the final Jenkins result. PASS rate is SUCCESS divided by SUCCESS plus FAILURE. Older builds without a recorded gate display a dash.

## 5. Run the tests independently

Use Node.js 22 and npm for the API. The Python tests use the standard library. Start in the repository root so Semgrep coverage checks can find `app/src`.

```bash
(cd app && npm ci --ignore-scripts --no-fund --no-audit && npm test)
python3 -B infra/jenkins/test_security_gate.py
python3 -B dashboard/test_dashboard.py
python3 -B dashboard/test_live.py
```

To try the container separately, run the following and open [the health endpoint](http://127.0.0.1:3001/health) on Kali.

```bash
sudo docker build -t devsecops-findings-api:local app
sudo docker run --rm -p 127.0.0.1:3001:3000 devsecops-findings-api:local
```

## Operations

- **Dashboard behind Jenkins.** Check the console for a publication warning and run `journalctl --user -u devsecops-dashboard -n 30`. A failed upload leaves the archived snapshot intact. The next successful update includes recent history.
- **Older lab with dynamic container IPs.** Between builds, run `bash infra/apply-network.sh`. This briefly stops the stack, recreates the bridge and checks both static addresses. It expects the existing local images and retains named volumes.
- **Checkout failure.** Check the Git service and the repository location from step 2. Confirm the branch is committed and the clone is complete.
- **Shutdown.** Run `sudo docker compose down` to stop and remove the containers while keeping named volumes. Stop the two user services separately if the bridge will remain offline. To resume, repeat steps 1 and 2.
