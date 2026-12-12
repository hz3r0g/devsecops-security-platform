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

Choose **Build Now**. Jenkins checks out a commit, runs the API tests with `npm test`, and scans `app/src` with the Semgrep Node.js and JavaScript rulesets. Each completed scan produces `reports/semgrep-<build number>.json` under that build's artifacts. API test failures mark the build failed and still allow scanning. Findings are recorded in the report.

Stop the lab from the project directory with `sudo docker compose down`. Named volumes retain Jenkins settings, certificates and lab images.
