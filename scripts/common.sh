# shellcheck shell=bash disable=SC2034
# Sourced by the other scripts: repository root and aptly command.
# aptly.conf is written on first use, with rootDir = <this folder>/aptly.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONF="$ROOT/aptly.conf"
if [[ ! -f "$CONF" ]]; then
  cat > "$CONF" <<JSON
{
  "rootDir": "$ROOT/aptly",
  "architectures": ["amd64", "arm64", "armhf", "i386"],
  "dependencyFollowSuggests": false,
  "dependencyFollowRecommends": false,
  "gpgDisableSign": false,
  "gpgDisableVerify": false,
  "gpgProvider": "gpg",
  "downloadSourcePackages": false,
  "skipContentsPublishing": false,
  "FileSystemPublishEndpoints": {}
}
JSON
fi
A=(aptly -config="$CONF")
