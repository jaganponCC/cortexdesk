#!/usr/bin/env bash
# Build the Cortexcraft Tickets production Docker image.
# Run from the repository root:
#   bash docker/scripts/build-image.sh [tag]
set -euo pipefail

TAG="${1:-cortexcraft/tickets:latest}"
REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

echo "=== Building image: $TAG ==="
docker build \
    --file "$REPO_ROOT/docker/Containerfile" \
    --tag "$TAG" \
    "$REPO_ROOT"

echo ""
echo "Image built: $TAG"
echo "Push with:  docker push $TAG"
