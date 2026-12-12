#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DIST_DIR="$REPO_ROOT/packaging/dist"
mkdir -p "$DIST_DIR"

python3 "$REPO_ROOT/tools/version_code.py" --check
python3 "$REPO_ROOT/packaging/scripts/render_version.py" --check

VERSION="$(tr -d '[:space:]' <"$REPO_ROOT/version.txt")"

if command -v makepkg >/dev/null 2>&1; then
  ARCH_DIR="$REPO_ROOT/packaging/arch"
  TARBALL="$ARCH_DIR/ctfd-dabadaba-scrawl-${VERSION}.tar.gz"
  git -C "$REPO_ROOT" archive --format=tar --prefix="ctfd-dabadaba-scrawl-${VERSION}/" HEAD | gzip -n >"$TARBALL"
  sha256sum "$TARBALL" | awk '{print $1 "  ctfd-dabadaba-scrawl-'"${VERSION}"'.tar.gz"}' >"${TARBALL}.sha256"

  (cd "$ARCH_DIR" && makepkg -fc)
  cp -f "$ARCH_DIR"/ctfd-dabadaba-scrawl-"${VERSION}"-*.pkg.tar.zst "$DIST_DIR/"
  if command -v namcap >/dev/null 2>&1; then
    namcap "$ARCH_DIR/PKGBUILD"
    namcap "$DIST_DIR"/ctfd-dabadaba-scrawl-"${VERSION}"-*.pkg.tar.zst
  else
    echo "NOTE: namcap not installed; skipped Arch recipe/package lint."
  fi
else
  echo "SKIP: makepkg not available on this host."
fi

if command -v nfpm >/dev/null 2>&1 && [[ -d "$REPO_ROOT/packaging/linux/stage/ctfd-dabadaba-scrawl" ]]; then
  nfpm package -f "$REPO_ROOT/packaging/linux/nfpm.yaml" -p deb -t "$DIST_DIR/ctfd-dabadaba-scrawl-${VERSION}-linux-amd64.deb"
  nfpm package -f "$REPO_ROOT/packaging/linux/nfpm.yaml" -p rpm -t "$DIST_DIR/ctfd-dabadaba-scrawl-${VERSION}-linux-x86_64.rpm"
else
  echo "SKIP: nfpm or PyInstaller stage (packaging/linux/stage/ctfd-dabadaba-scrawl) absent; build .deb/.rpm on LTS CI/container."
fi

(
  cd "$DIST_DIR"
  artifacts=()
  for asset in ./*; do
    [[ -f "$asset" && "$asset" != ./SHA256SUMS ]] || continue
    artifacts+=("$asset")
  done
  if ((${#artifacts[@]})); then
    sha256sum -- "${artifacts[@]}" >SHA256SUMS
  fi
)
echo "Linux build script complete. Outputs in $DIST_DIR:"
ls -lh "$DIST_DIR"
