#!/usr/bin/env bash
# Publish (first time) or switch (later) every distribution to the latest
# snapshots, signed with the VSCP key. gpg asks for the key's passphrase.
set -euo pipefail
# shellcheck source=scripts/common.sh
source "$(dirname "$0")/common.sh"
KEY="${GPG_KEY:-02214E89B409D326E4BF26ABD3B090B98833728C}"
STAMP="${STAMP:-$(cat "$ROOT/aptly/LAST_SNAPSHOT")}"
PUB="$ROOT/aptly/public"
# Unlock the key once up front (graphical pinentry; no tty needed).
echo test | gpg --batch --pinentry-mode ask -u "$KEY" --clearsign >/dev/null
for list in "$ROOT"/lists/*.list; do
  d="$(basename "$list" .list)"; snap="vscp-$d-$STAMP"
  if "${A[@]}" publish show "$d" >/dev/null 2>&1; then
    "${A[@]}" publish switch -batch -gpg-key="$KEY" "$d" "$snap"
  else
    "${A[@]}" publish snapshot -batch -gpg-key="$KEY" -distribution="$d" \
      -origin=VSCP -label=VSCP "$snap"
  fi
done
mkdir -p "$PUB"
gpg --export "$KEY" > "$PUB/vscp-archive-keyring.gpg"
gpg --armor --export "$KEY" > "$PUB/vscp-archive-keyring.asc"
cp "$ROOT/client/vscp.sources.example" "$PUB/" 2>/dev/null || true
echo "Published to $PUB"
