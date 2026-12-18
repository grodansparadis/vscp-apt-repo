#!/usr/bin/env bash
# Fetch new releases, rebuild the repos and publish. Run after a release.
set -euo pipefail
D="$(dirname "$0")"
"$D/fetch-debs.sh"
"$D/build-repo.sh"
"$D/publish.sh"
