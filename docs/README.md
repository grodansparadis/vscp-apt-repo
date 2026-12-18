# The VSCP apt repository

This repository holds the tools that build an apt repository with every
Debian package (`.deb`) that has been released for VSCP. With it, VSCP
software can be installed and kept up to date on Debian, Raspberry Pi OS and
Ubuntu with `apt`, like any other software.

The repository is made with [aptly](https://www.aptly.info/). The scripts:

1. download every `.deb` attached to a GitHub release of any
   [grodansparadis](https://github.com/grodansparadis) repository,
2. decide which distribution(s) each package belongs in,
3. build one aptly repository and a dated snapshot per distribution,
4. publish the snapshots, signed with the VSCP GPG key, as a static
   directory tree that any web server can serve.

The packages themselves are not kept in this git repository: they are
fetched from the releases each time.

## What is served

| Distribution | For |
|---|---|
| `bullseye` | Debian 11 / Raspberry Pi OS 11 (older VSCP 14.x packages) |
| `bookworm` | Debian 12 / Raspberry Pi OS 12 |
| `trixie` | Debian 13 / Raspberry Pi OS 13 |
| `jammy` | Ubuntu 22.04 |
| `noble` | Ubuntu 24.04 |

Each has the component `main` and the architectures `amd64`, `arm64`,
`armhf` and `i386`. Among the packages are the VSCP daemon (`vscpd`), the
VSCP tcp/ip daemon, the MQTT daemon, the helper library, `vscp-cli`,
VSCP Works and the level I and level II drivers.

## Quick start

```bash
./scripts/update.sh        # fetch, build and publish
./scripts/serve.sh         # serve on http://<host>:8080/
```

See [Setting up the server](install.md) for the first time, and
[Using the repository on a client](client.md) for the machines that install
from it.

[filename](./bottom-copyright.md ':include')
