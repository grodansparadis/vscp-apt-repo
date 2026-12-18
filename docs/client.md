# Using the repository on a client

Replace `REPO-HOST` with where the repository is served.

## Add the key and the source

```bash
curl -fsSL http://REPO-HOST/vscp-archive-keyring.gpg \
  | sudo tee /usr/share/keyrings/vscp-archive-keyring.gpg >/dev/null

. /etc/os-release
sudo tee /etc/apt/sources.list.d/vscp.sources <<EOT
Types: deb
URIs: http://REPO-HOST/
Suites: $VERSION_CODENAME
Components: main
Signed-By: /usr/share/keyrings/vscp-archive-keyring.gpg
EOT

sudo apt update
```

`$VERSION_CODENAME` is `bookworm`, `trixie`, `jammy` and so on. On
Raspberry Pi OS it is the Debian release it is based on.

## Install

```bash
apt search vscp
sudo apt install vscp-tcpip-daemon vscpl2drv-mqtt
```

`apt upgrade` then brings new VSCP releases, after the repository has been
updated.

## Older one-line format

```
deb [signed-by=/usr/share/keyrings/vscp-archive-keyring.gpg] http://REPO-HOST/ bookworm main
```

in `/etc/apt/sources.list.d/vscp.list`.

[filename](./bottom-copyright.md ':include')
