# Updating and publishing

## After a release

```bash
./scripts/update.sh
```

This runs the three steps below in order.

| Script | Does |
|---|---|
| `scripts/fetch-debs.sh` | Lists all repositories of the owner (`OWNER=`, default `grodansparadis`) and downloads every `.deb` of every non-draft release to `incoming/<repo>/<tag>/`. Files already there are skipped. The list is written to `incoming/assets.tsv`. |
| `scripts/build-repo.sh` | Runs `fetch-indexes.py` (the package names of each distribution, for the dependency check) and `classify.py`, fills one aptly local repository per distribution (`vscp-<dist>`) from `lists/<dist>.list`, and takes a snapshot of each, named `vscp-<dist>-YYYYMMDD-HHMMSS`. |
| `scripts/publish.sh` | Publishes the newest snapshots (the first time) or switches the published distributions to them, signed. Exports the public key next to them. |
| `scripts/serve.sh` | Serves `aptly/public/` over HTTP for testing. |

## Going back to an older state

Every build keeps its snapshots, so an earlier state can be published
again:

```bash
aptly -config=aptly.conf snapshot list
STAMP=20261218-140717 ./scripts/publish.sh
```

Old snapshots can be removed with `aptly -config=aptly.conf snapshot drop
<name>` followed by `aptly -config=aptly.conf db cleanup`.

## Checking the result

```bash
aptly -config=aptly.conf publish list
gpg --verify aptly/public/dists/bookworm/InRelease
```

[filename](./bottom-copyright.md ':include')
