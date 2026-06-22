#!/usr/bin/env bash
# Redeploy from an existing image (pull + migrate). For full build from source use full-deploy.sh.
#
#   bash docker/scripts/deploy-production.sh
#
# See docs/production-deployment.md
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

if [ -f "$REPO_ROOT/docker/.env.production" ]; then
    # shellcheck source=/dev/null
    source "$REPO_ROOT/docker/.env.production"
fi

SITE="${SITE_NAME:-tickets.cortexcraft.com}"
IMAGE="${IMAGE:-cortexcraft/tickets:latest}"

echo "=== Pulling image: $IMAGE ==="
docker pull "$IMAGE"

echo "=== Running full deploy (skip build) ==="
SKIP_BUILD=1 bash "$SCRIPT_DIR/full-deploy.sh"
