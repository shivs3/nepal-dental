#!/bin/bash
# Builds both images in a separate builder with memory and CPU limits, then removes it.
set -euo pipefail
cd "$(dirname "$0")/.."
B=nepaldental-builder
docker buildx inspect $B >/dev/null 2>&1 || docker buildx create --name $B --driver docker-container \
  --driver-opt memory=1400m,memory-swap=1400m,cpu-quota=200000,cpu-period=100000 >/dev/null
trap 'docker buildx rm $B >/dev/null' EXIT
docker buildx build --builder $B --load -t nepaldental-backend:latest backend
docker buildx build --builder $B --load -t nepaldental-frontend:latest \
  --build-arg NEXT_PUBLIC_API_URL=https://api.nepaldental.com \
  --build-arg NEXT_PUBLIC_WS_URL=wss://api.nepaldental.com \
  --build-arg NEXT_PUBLIC_SITE_URL=https://nepaldental.com frontend
