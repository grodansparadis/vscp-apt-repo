# FAQ

**apt says a package cannot be installed because of a missing dependency.**
Some older release packages name dependencies that the distribution does
not have (for example `libvscp1` in two vscpl1drv-can232 releases). Install
a different version, or tell the package's maintainer.

**apt offers an older version than the newest release.**
The newest release may not have a package built for your distribution and
architecture. See `lists/classification.tsv` on the server for where each
file went.

**A package ended up in the wrong distribution.**
Add a line to `overrides.txt` and rebuild (see
[Distributions and packages](configure.md)).

**Publishing stops with `cannot open '/dev/tty'` or `we are in batchmode`.**
gpg could not ask for the key's passphrase. Run `publish.sh` from a desktop
session (it opens the password window) or from a terminal.

**Can the packages be removed from `incoming/` to save space?**
Not while they are in the repository: aptly keeps its own copy in
`aptly/pool`, but `fetch-debs.sh` will download them again next time.

[filename](./bottom-copyright.md ':include')
