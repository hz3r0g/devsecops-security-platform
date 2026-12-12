#!/usr/bin/env bash
set -euo pipefail

git archive HEAD:app | docker build --pull --label "org.opencontainers.image.revision=$(git rev-parse HEAD)" -t "$API_IMAGE" -
docker image inspect --format '{{.Id}} {{.Config.User}}' "$API_IMAGE"
container=$(docker run -d --network none "$API_IMAGE")
trap 'docker rm -f "$container" >/dev/null' EXIT
for attempt in {1..30}; do
    case "$(docker inspect --format '{{.State.Health.Status}}' "$container")" in
        healthy) echo 'API health check passed'; exit 0 ;;
        unhealthy) break ;;
    esac
    sleep 1
done
echo 'API health check failed' >&2
exit 1
