#!/usr/bin/env python3
"""Decide which apt distribution(s) each downloaded .deb belongs in.

Rules, in order:
  1. overrides.txt  ("<path-glob> <dist>[,<dist>...]" or "<path-glob> skip")
  2. a distro tag in the file name: bookworm, trixie, ubuntu22/jammy,
     ubuntu24/noble/ubuntu_latest/latest
  3. untagged files go to every distribution whose glibc satisfies the
     package's libc6 dependency, then:
       - depends on a "...t64" library      -> trixie/noble only
       - depends on libssl1.1                -> bullseye only
       - depends on libssl3                  -> not bullseye
       - armhf/i386 depending on the old name of a t64-renamed library
         (libssl3, libcurl4, ...): not trixie/noble, where on 32-bit
         architectures the new package does not provide the old name
Per distribution, a (package, version, arch) triple is taken once, a
file with an explicit distro tag winning over an untagged one.
Writes lists/<dist>.list with one absolute path per line.
"""
import fnmatch, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INCOMING = os.path.join(ROOT, "incoming")
LISTS = os.path.join(ROOT, "lists")
GLIBC = {"bullseye": (2, 31), "bookworm": (2, 36), "trixie": (2, 41),
         "jammy": (2, 35), "noble": (2, 39)}
T64_DISTS = ("trixie", "noble")
_t64 = {}

def renamed_t64(lib):
    """True if lib was renamed to <lib>t64 (asked of this host's apt cache)."""
    if lib not in _t64:
        r = subprocess.run(["apt-cache", "show", lib + "t64"],
                           capture_output=True, text=True)
        _t64[lib] = r.returncode == 0 and "Package:" in r.stdout
    return _t64[lib]
DISTS = list(GLIBC)
TAGS = [("bookworm", "bookworm"), ("trixie", "trixie"), ("ubuntu22", "jammy"),
        ("jammy", "jammy"), ("ubuntu24", "noble"), ("noble", "noble"),
        ("ubuntu_latest", "noble"), ("latest", "noble")]

def overrides():
    p = os.path.join(ROOT, "overrides.txt")
    out = []
    if os.path.exists(p):
        for line in open(p):
            line = line.split("#", 1)[0].split()
            if len(line) == 2:
                out.append((line[0], line[1].split(",")))
    return out

def fields(path):
    out = subprocess.run(["dpkg-deb", "-f", path, "Package", "Version",
                          "Architecture", "Depends"], capture_output=True,
                         text=True, check=True).stdout
    d = {}
    for line in out.splitlines():
        if ": " in line:
            k, v = line.split(": ", 1)
            d[k] = v
    return d

def main():
    ovr = overrides()
    chosen = {d: {} for d in DISTS}       # dist -> key -> (tagged, path)
    report = []
    for dp, _, files in os.walk(INCOMING):
        for fn in sorted(files):
            if not fn.endswith(".deb"):
                continue
            path = os.path.join(dp, fn)
            rel = os.path.relpath(path, INCOMING)
            f = fields(path)
            key = (f["Package"], f["Version"], f["Architecture"])
            dists, tagged = None, True
            for glob, ds in ovr:
                if fnmatch.fnmatch(rel, glob):
                    dists = [] if ds == ["skip"] else ds
                    break
            if dists is None:
                low = fn.lower()
                for tag, dist in TAGS:
                    if re.search(r"(^|[_\-.])" + tag + r"([_\-.]|$)", low):
                        dists = [dist]
                        break
            if dists is None:
                tagged = False
                dep = f.get("Depends", "")
                m = re.search(r"libc6 \(>= (\d+)\.(\d+)", dep)
                need = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
                dists = [d for d in DISTS if GLIBC[d] >= need]
                names = re.findall(r"(?:^|[,|]) *([a-z0-9][a-z0-9.+-]*)", dep)
                if any(n.endswith("t64") for n in names):
                    dists = [d for d in dists if d in T64_DISTS]
                if "libssl1.1" in names:
                    dists = [d for d in dists if d == "bullseye"]
                if "libssl3" in names:
                    dists = [d for d in dists if d != "bullseye"]
                if f["Architecture"] in ("armhf", "i386") and any(
                        n.startswith("lib") and renamed_t64(n) for n in names):
                    dists = [d for d in dists if d not in T64_DISTS]
            report.append(f"{rel}\t{','.join(dists) or '-'}")
            for d in dists:
                old = chosen[d].get(key)
                if old is None or (tagged and not old[0]):
                    chosen[d][key] = (tagged, path)
    os.makedirs(LISTS, exist_ok=True)
    for d in DISTS:
        with open(os.path.join(LISTS, d + ".list"), "w") as fh:
            for _, p in sorted(chosen[d].values(), key=lambda x: x[1]):
                fh.write(p + "\n")
        print(f"{d:9s} {len(chosen[d]):4d} packages")
    with open(os.path.join(LISTS, "classification.tsv"), "w") as fh:
        fh.write("\n".join(sorted(report)) + "\n")

if __name__ == "__main__":
    sys.exit(main())
