#!/usr/bin/env bash
# Download every .deb attached to a (non-draft) GitHub release of any
# grodansparadis repository into incoming/<repo>/<tag>/.
# Files already present with the right size are skipped.
set -euo pipefail
# shellcheck source=scripts/common.sh
source "$(dirname "$0")/common.sh"
OWNER="${OWNER:-grodansparadis}"
INCOMING="$ROOT/incoming"
LIST="$ROOT/incoming/assets.tsv"
mkdir -p "$INCOMING"

echo "Listing repositories of $OWNER ..."
mapfile -t REPOS < <(gh repo list "$OWNER" --limit 1000 --json name -q '.[].name' | sort)

: > "$LIST.tmp"
for r in "${REPOS[@]}"; do
  gh api --paginate "repos/$OWNER/$r/releases?per_page=100" \
    -q '.[] | select(.draft|not) | . as $rel | .assets[] | select(.name|endswith(".deb"))
        | ["'"$r"'", $rel.tag_name, .name, (.size|tostring), .browser_download_url] | @tsv' \
    2>/dev/null >> "$LIST.tmp" || true
done
mv "$LIST.tmp" "$LIST"
echo "$(wc -l < "$LIST") .deb assets found"

while IFS=$'\t' read -r repo tag name size url; do
  dir="$INCOMING/$repo/$tag"; f="$dir/$name"
  if [[ -f "$f" && "$(stat -c %s "$f")" == "$size" ]]; then continue; fi
  mkdir -p "$dir"
  echo "  get $repo/$tag/$name"
  curl -fsSL --retry 3 -o "$f.part" "$url" && mv "$f.part" "$f"
done < "$LIST"
echo "Done."
