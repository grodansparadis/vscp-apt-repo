#!/usr/bin/env bash
# Serve the published repository over HTTP (default port 8080) for testing.
set -euo pipefail
# shellcheck source=scripts/common.sh
source "$(dirname "$0")/common.sh"
exec python3 -m http.server "${PORT:-8080}" --directory "$ROOT/aptly/public"
