# VSCP apt repository

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Check](https://github.com/grodansparadis/vscp-apt-repo/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/grodansparadis/vscp-apt-repo/actions/workflows/check.yml?query=branch%3Amain)
[![PDF manual](https://github.com/grodansparadis/vscp-apt-repo/actions/workflows/docs-pdf.yml/badge.svg?branch=main)](https://github.com/grodansparadis/vscp-apt-repo/actions/workflows/docs-pdf.yml?query=branch%3Amain)

<img src="./docs/images/logo_100.png" width="100">

**Documentation:** <https://grodansparadis.github.io/vscp-apt-repo/>

An [aptly](https://www.aptly.info/) apt repository that serves every `.deb`
attached to a GitHub release of a `grodansparadis` repository.

## Layout

| Path | What |
|---|---|
| `aptly.conf` | aptly configuration, written on first run (root dir `./aptly`) |
| `incoming/<repo>/<tag>/` | downloaded release packages (not in git) |
| `overrides.txt` | manual distribution assignments |
| `lists/<dist>.list` | files chosen for each distribution (generated) |
| `aptly/public/` | the published repository: serve this directory |
| `client/vscp.sources.example` | apt source for client machines |

## Distributions

`bullseye`, `bookworm`, `trixie` (Debian, Raspberry Pi OS) and `jammy`,
`noble` (Ubuntu), each with component `main` and architectures amd64,
arm64, armhf and i386.

`scripts/classify.py` decides where each package goes:

1. a match in `overrides.txt`;
2. a distro tag in the file name (`bookworm`, `trixie`, `ubuntu22` = jammy,
   `ubuntu24`/`latest` = noble);
3. untagged packages go to every distribution whose glibc and libstdc++
   meet the package (its `libc6` dependency and the `GLIBC_`/`GLIBCXX_`
   versions its binaries use), except that packages needing `...t64`
   libraries go only to trixie/noble, `libssl1.1` packages only to
   bullseye, and 32-bit packages that need the old name of a t64-renamed
   library (`libssl3`, `libcurl4`, ...) are kept out of trixie/noble.

Packages are then kept out of distributions where a dependency does not
exist in a version that meets it (checked against the official package lists, which
`scripts/fetch-indexes.py` caches in `cache/indexes/`).
`lists/classification.tsv` shows the result for every file.

## Update after a release

```bash
./scripts/update.sh        # = fetch-debs.sh + build-repo.sh + publish.sh
```

`publish.sh` signs with the VSCP key
(`02214E89B409D326E4BF26ABD3B090B98833728C`, override with `GPG_KEY=`) and
asks for its passphrase. Each build makes dated snapshots
(`vscp-<dist>-YYYYMMDD-HHMMSS`); publishing switches to them, so an older
snapshot can be published again with `STAMP=<stamp> ./scripts/publish.sh`.

## Serve

```bash
./scripts/serve.sh         # http://<host>:8080/ (PORT=... to change)
```

or point any web server (nginx, Apache) at `aptly/public/`.

## Use on a client

```bash
curl -fsSL https://apt.vscp.org/vscp-archive-keyring.gpg \
  | sudo tee /usr/share/keyrings/vscp-archive-keyring.gpg >/dev/null
curl -fsSL https://apt.vscp.org/vscp.sources.example \
  | sed "s/bookworm/$(. /etc/os-release; echo $VERSION_CODENAME)/" \
  | sudo tee /etc/apt/sources.list.d/vscp.sources
sudo apt update
sudo apt install vscp-tcpip-daemon vscpl2drv-mqtt
```

## Manual

<https://grodansparadis.github.io/vscp-apt-repo/>
([PDF](https://github.com/grodansparadis/vscp-apt-repo/releases/download/docs-latest/vscp-apt-repo.pdf))
