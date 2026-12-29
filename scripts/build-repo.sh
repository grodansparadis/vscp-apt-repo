#!/usr/bin/env bash
# (Re)create one aptly local repo per distribution from lists/<dist>.list
# and take a dated snapshot of each. Does not sign or publish.
set -euo pipefail
# shellcheck source=scripts/common.sh
source "$(dirname "$0")/common.sh"
STAMP="${STAMP:-$(date +%Y%m%d-%H%M%S)}"
# Package names of each distribution, for the dependency check (a failed
# download keeps the old list or skips the check: classify.py says so)
python3 "$ROOT/scripts/fetch-indexes.py" || true
python3 "$ROOT/scripts/classify.py"
for list in "$ROOT"/lists/*.list; do
  d="$(basename "$list" .list)"; repo="vscp-$d"
  if "${A[@]}" repo show "$repo" >/dev/null 2>&1; then
    # empty it so packages removed from the list really go away
    mapfile -t pk < <("${A[@]}" repo search "$repo" 2>/dev/null || true)
    ((${#pk[@]})) && "${A[@]}" repo remove "$repo" "${pk[@]}" >/dev/null
  else
    "${A[@]}" repo create -distribution="$d" -component=main \
      -comment="VSCP packages for $d" "$repo" >/dev/null
  fi
  [[ -s "$list" ]] && xargs -a "$list" -d '\n' "${A[@]}" repo add -remove-files=false "$repo" >/dev/null
  "${A[@]}" snapshot create "$repo-$STAMP" from repo "$repo" >/dev/null
  echo "$repo: $("${A[@]}" repo show "$repo" | sed -n 's/^Number of packages: //p') packages -> snapshot $repo-$STAMP"
done
echo "$STAMP" > "$ROOT/aptly/LAST_SNAPSHOT"
"${A[@]}" db cleanup >/dev/null
