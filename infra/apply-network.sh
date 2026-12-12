#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose config -q
sudo docker image inspect docker:29-dind devsecops-security-platform-jenkins >/dev/null
sudo docker compose down --timeout 60
sudo docker compose up -d --no-build --pull never --wait --wait-timeout 180
systemctl --user restart devsecops-lab-git devsecops-dashboard
for service in jenkins docker; do
    id=$(sudo docker compose ps -q "$service")
    ip=$(sudo docker inspect --format '{{range .NetworkSettings.Networks}}{{.IPAMConfig.IPv4Address}}{{end}}' "$id")
    if [[ $service == jenkins ]]; then
        test "$ip" = 172.18.0.2
    else
        test "$ip" = 172.18.0.3
    fi
    echo "Verified static IP: $service $ip"
done
