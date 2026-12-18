# Setting up the server

## What is needed

- Debian or Ubuntu (any machine; the repository is static files)
- `aptly`, `gpg`, `python3`, `curl`, `dpkg-deb` and the GitHub CLI `gh`,
  logged in (`gh auth login`)

```bash
sudo apt install aptly gnupg python3 curl dpkg gh
git clone https://github.com/grodansparadis/vscp-apt-repo.git
cd vscp-apt-repo
```

`aptly.conf` is written the first time a script runs. Its `rootDir` is the
`aptly/` folder inside the clone, so the aptly database, package pool and
published tree all stay there.

## The signing key

The repository is signed with a GPG key. The scripts use the VSCP key
`02214E89B409D326E4BF26ABD3B090B98833728C` by default; give another with
`GPG_KEY=<fingerprint>`. To make a new one:

```bash
gpg --quick-generate-key "VSCP apt repository <you@example.com>" rsa4096 sign 5y
```

Publishing exports the public key to `aptly/public/vscp-archive-keyring.gpg`
(binary) and `.asc` (armored), where clients download it.

If the key has a passphrase, `publish.sh` unlocks it once with the desktop
pinentry and then signs without asking again. On a headless machine, run it
in a terminal or set up `gpg-agent` with a cached passphrase.

## First build

```bash
./scripts/update.sh
```

This downloads everything (about 320 MB), builds the repositories and
publishes them. The published tree is `aptly/public/`:

```
aptly/public/
├── dists/{bullseye,bookworm,trixie,jammy,noble}/
├── pool/main/...
├── vscp-archive-keyring.gpg
├── vscp-archive-keyring.asc
└── vscp.sources.example
```

## Serving it

For a quick test:

```bash
./scripts/serve.sh         # PORT=... to change from 8080
```

For real use, let a web server serve `aptly/public/`, for example nginx:

```nginx
server {
    listen 80;
    server_name apt.example.org;
    root /path/to/vscp-apt-repo/aptly/public;
    autoindex on;
}
```

The tree can also be copied to any static host (`rsync -a --delete
aptly/public/ host:/var/www/apt/`).

[filename](./bottom-copyright.md ':include')
