#!/usr/bin/env python3
"""Download the package names of each distribution, for classify.py.

For every distribution and architecture of this repository it reads the
official package index (Debian: main; Ubuntu: main and universe) and writes
the name and version of every package and of every name they provide, one
"<name> <version>" per line ("-" for a Provides without a version), to
cache/indexes/<dist>-<arch>.v2.txt. classify.py then keeps a package out of
a distribution where one of its dependencies does not exist in a version
that meets it.

An index younger than MAX_AGE_DAYS (default 7) is kept. When a download
fails the old file is kept, or, if there is none, the check is skipped for
that distribution and architecture (classify.py says so).
"""
import lzma, os, re, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache", "indexes")
MAX_AGE = float(os.environ.get("MAX_AGE_DAYS", "7")) * 86400
ARCHS = ("amd64", "arm64", "armhf", "i386")
DEBIAN = "https://deb.debian.org/debian"
UBUNTU = {"amd64": "http://archive.ubuntu.com/ubuntu",
          "i386": "http://archive.ubuntu.com/ubuntu",
          "arm64": "http://ports.ubuntu.com/ubuntu-ports",
          "armhf": "http://ports.ubuntu.com/ubuntu-ports"}
DISTS = {"bullseye": "debian", "bookworm": "debian", "trixie": "debian",
         "jammy": "ubuntu", "noble": "ubuntu"}
PROV = re.compile(r"^\s*([a-z0-9][a-z0-9.+-]*)(?::[a-z0-9-]+)?\s*(?:\(\s*=\s*([^)\s]+)\s*\))?")


def urls(dist, arch):
    if DISTS[dist] == "debian":
        return [f"{DEBIAN}/dists/{dist}/main/binary-{arch}/Packages.xz"]
    return [f"{UBUNTU[arch]}/dists/{dist}/{c}/binary-{arch}/Packages.xz"
            for c in ("main", "universe")]


def names(url):
    req = urllib.request.Request(url, headers={"User-Agent": "vscp-apt-repo"})
    with urllib.request.urlopen(req, timeout=120) as r:
        text = lzma.decompress(r.read()).decode("utf-8", "replace")
    out = set()
    for stanza in text.split("\n\n"):
        f = {}
        for line in stanza.splitlines():
            if line[:1] not in (" ", "\t") and ": " in line:
                k, v = line.split(": ", 1)
                f[k] = v.strip()
        if "Package" not in f or "Version" not in f:
            continue
        out.add(f"{f['Package']} {f['Version']}")
        for p in f.get("Provides", "").split(","):
            m = PROV.match(p) if p.strip() else None
            if m:
                out.add(f"{m.group(1)} {m.group(2) or '-'}")
    return out


def main():
    os.makedirs(CACHE, exist_ok=True)
    failed = 0
    for dist in DISTS:
        for arch in ARCHS:
            path = os.path.join(CACHE, f"{dist}-{arch}.v2.txt")
            if os.path.exists(path) and time.time() - os.path.getmtime(path) < MAX_AGE:
                continue
            try:
                found = set()
                for u in urls(dist, arch):
                    found |= names(u)
            except Exception as e:  # network, 404 (no such architecture)
                failed += 1
                keep = "keeping the old list" if os.path.exists(path) else "not checked"
                print(f"{dist}/{arch}: {e} ({keep})", file=sys.stderr)
                continue
            with open(path + ".tmp", "w") as fh:
                fh.write("\n".join(sorted(found)) + "\n")
            os.replace(path + ".tmp", path)
            print(f"{dist}/{arch}: {len(found)} names and versions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
