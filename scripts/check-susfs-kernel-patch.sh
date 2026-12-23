#!/usr/bin/env bash
set -euo pipefail

MODE="${1:---check}"
KERNEL_ROOT="${2:-kernel}"
PATCH_NAME="${3:-50_add_susfs_in_gki-android14-6.1.patch}"
ACK_TREE="$KERNEL_ROOT/common/ack"
PATCH_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/patches/susfs/upstream"
PATCH_FILE="$PATCH_ROOT/$PATCH_NAME"

case "$MODE" in
  --check|--apply) ;;
  *) echo "Usage: $0 [--check|--apply] [kernel-root] [patch-name]" >&2; exit 2 ;;
esac

test -d "$ACK_TREE" || {
  echo "Missing GrapheneOS ACK tree: $ACK_TREE" >&2
  exit 1
}
test -f "$PATCH_FILE" || {
  echo "Missing pinned SUSFS patch: $PATCH_FILE" >&2
  exit 1
}
for f in \
  "$PATCH_ROOT/fs/susfs.c" \
  "$PATCH_ROOT/include/linux/susfs.h" \
  "$PATCH_ROOT/include/linux/susfs_def.h"; do
  test -s "$f" || { echo "Missing SUSFS source file: $f" >&2; exit 1; }
done

echo "GrapheneOS kernel repository: $(git -C "$KERNEL_ROOT" rev-parse HEAD)"
echo "ACK source revision: $(git -C "$ACK_TREE" rev-parse HEAD)"
echo "SUSFS baseline: Trijal08/susfs4ksu @ 2a2b4bb2cd3ca6af8244cb281ea179255d3899b0"
echo "SUSFS version: v2.4.0"

# Never overwrite a pre-existing implementation without an explicit review.
for target in fs/susfs.c include/linux/susfs.h include/linux/susfs_def.h; do
  if test -e "$ACK_TREE/$target"; then
    echo "Refusing to overwrite existing $ACK_TREE/$target" >&2
    exit 1
  fi
done

# Check patch applicability against the exact checked-out GrapheneOS ACK tree.
git -C "$ACK_TREE" apply --check "$PATCH_FILE"

if [[ "$MODE" == "--check" ]]; then
  echo "PASS: SUSFS kernel patch applies cleanly (dry run only)."
  exit 0
fi

install -D -m 0644 "$PATCH_ROOT/fs/susfs.c" "$ACK_TREE/fs/susfs.c"
install -D -m 0644 "$PATCH_ROOT/include/linux/susfs.h" "$ACK_TREE/include/linux/susfs.h"
install -D -m 0644 "$PATCH_ROOT/include/linux/susfs_def.h" "$ACK_TREE/include/linux/susfs_def.h"
git -C "$ACK_TREE" apply "$PATCH_FILE"

echo "Applied the pinned SUSFS kernel patch to $ACK_TREE."
echo "Review git diff, GrapheneOS security changes, and Kconfig before building."
