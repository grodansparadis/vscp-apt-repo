# Distributions and packages

Most release files do not say which Debian or Ubuntu release they were
built for, so `scripts/classify.py` decides where each one goes. The result
for every file is written to `lists/classification.tsv`, and the chosen
files per distribution to `lists/<dist>.list`.

## The rules

The first that applies decides:

1. **`overrides.txt`**. Lines `<glob> <dist>[,<dist>...]` or `<glob> skip`,
   where the glob is the path below `incoming/`
   (`<repo>/<tag>/<file>`). The first matching line wins.
2. **A release name in the file name**: `bookworm`, `trixie`, `ubuntu22` or
   `jammy` (jammy), `ubuntu24`, `noble`, `ubuntu_latest` or `latest`
   (noble).
3. **Untagged files** go to every distribution whose C library meets the
   package's `libc6 (>= ...)` dependency, and then:
   - a package that needs a `...t64` library goes only to trixie and noble,
   - a package that needs `libssl1.1` goes only to bullseye,
   - a package that needs `libssl3` does not go to bullseye,
   - a 32-bit (`armhf`, `i386`) package that needs the old name of a
     library renamed in the 64-bit time transition (`libssl3`, `libcurl4`,
     ...) does not go to trixie or noble: there the new library does not
     provide the old name on 32-bit architectures.

Within one distribution, each package version and architecture is taken
once; a file with a release name in it wins over an untagged one.

## Examples

```
# overrides.txt
vscpworks/v13.2.0/*                     skip
vscp-cli/v261215/vscp-cli_*_armhf.deb   bookworm,trixie
```

After a change, run `./scripts/build-repo.sh` and `./scripts/publish.sh`.

## For package builders

The rules work best when the release file names carry the release they
were built on, as most newer VSCP releases do:

```
<package>_<version>_<arch>_<release>.deb      e.g. vscpl2drv-mqtt_26.12.3_arm64_trixie.deb
```

[filename](./bottom-copyright.md ':include')
