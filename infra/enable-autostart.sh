#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose config -q
for unit in docker ssh; do
    systemctl is-enabled --quiet "$unit" || sudo systemctl enable "$unit"
    systemctl is-active --quiet "$unit" || sudo systemctl start "$unit"
done
loginctl enable-linger "$(id -un)"
systemctl --user enable --now "$PWD/dashboard/devsecops-dashboard.service" \
    "$PWD/infra/jenkins/devsecops-lab-git.service"
ids=()
for service in docker jenkins; do
    id=$(sudo docker compose ps -a -q "$service")
    if [[ ! $id =~ ^[a-f0-9]{12,64}$ ]]; then
        echo "Expected one existing lab container for $service" >&2
        exit 1
    fi
    ids+=("$id")
done
sudo docker update --restart=always "${ids[@]}" >/dev/null
for id in "${ids[@]}"; do
    policy=$(sudo docker inspect --format '{{.HostConfig.RestartPolicy.Name}}' "$id")
    test "$policy" = always
done
loginctl show-user "$(id -un)" -p Linger
systemctl --user is-enabled devsecops-dashboard devsecops-lab-git
echo 'Verified restart=always for Docker-in-Docker and Jenkins.'
