#!/bin/bash
# Pack @cortexcraft/tenant-core for offline/vendor use (no path linking).
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LIB="${COMMON_LIB_ROOT:-$ROOT/../common-lib}"
OUT="$ROOT/vendor"
PKG="$LIB/packages/tenant-core"

if [ ! -d "$PKG" ]; then
  echo "common-lib not found at $LIB — set COMMON_LIB_ROOT"
  exit 1
fi

cd "$LIB"
npm run build --workspace=@cortexcraft/tenant-core 2>/dev/null || (cd "$PKG" && npm run build)

mkdir -p "$OUT"
VERSION=$(node -p "require('$PKG/package.json').version")
TARBALL="$OUT/cortexcraft-tenant-core-${VERSION}.tgz"
cd "$PKG"
npm pack --pack-destination "$OUT"
mv "$OUT/cortexcraft-tenant-core-"*.tgz "$TARBALL" 2>/dev/null || true
echo "Wrote $TARBALL"
