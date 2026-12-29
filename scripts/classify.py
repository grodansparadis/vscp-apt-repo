#!/usr/bin/env python3
"""Decide which apt distribution(s) each downloaded .deb belongs in.

Rules, in order:
  1. overrides.txt  ("<path-glob> <dist>[,<dist>...]" or "<path-glob> skip")
  2. a distro tag in the file name: bookworm, trixie, ubuntu22/jammy,
     ubuntu24/noble/ubuntu_latest/latest
  3. untagged files go to every distribution whose glibc and libstdc++
     satisfy the package: its libc6 dependency, and the GLIBC_ and GLIBCXX_
     symbol versions its programs and libraries need (read from the files,
     as cross-built packages often have no or too low a libc6 dependency),
     then:
       - depends on a "...t64" library      -> trixie/noble only
       - depends on libssl1.1                -> bullseye only
       - depends on libssl3                  -> not bullseye
       - armhf/i386 depending on the old name of a t64-renamed library
         (libssl3, libcurl4, ...): not trixie/noble, where on 32-bit
         architectures the new package does not provide the old name
After that (but not for overrides), a package is kept out of every
distribution where one of its dependencies (Depends, Pre-Depends) is not
a package or provided name of that distribution and architecture, nor of
this repository, in a version that meets it (as dpkg compares versions). The names come from cache/indexes/, written by
fetch-indexes.py; without them that check is skipped.
Per distribution, a (package, version, arch) triple is taken once, a
file with an explicit distro tag winning over an untagged one.
Writes lists/<dist>.list with one absolute path per line, and
lists/classification.tsv with the distributions of every file (and, in a
third column, the distributions left out for a missing dependency).
"""
import fnmatch, os, re, subprocess, sys, tarfile, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INCOMING = os.path.join(ROOT, "incoming")
LISTS = os.path.join(ROOT, "lists")
INDEXES = os.path.join(ROOT, "cache", "indexes")
GLIBC = {"bullseye": (2, 31), "bookworm": (2, 36), "trixie": (2, 41),
         "jammy": (2, 35), "noble": (2, 39)}
# The newest GLIBCXX_ symbol version of each distribution's libstdc++6
GLIBCXX = {"bullseye": (3, 4, 28), "bookworm": (3, 4, 30), "trixie": (3, 4, 33),
           "jammy": (3, 4, 30), "noble": (3, 4, 33)}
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
                          "Architecture", "Depends", "Pre-Depends",
                          "Provides"], capture_output=True,
                         text=True, check=True).stdout
    d = {}
    for line in out.splitlines():
        if ": " in line:
            k, v = line.split(": ", 1)
            d[k] = v
    return d

def ver(s):
    return tuple(int(x) for x in s.split("."))

def needs(path):
    """The highest GLIBC_ and GLIBCXX_ versions the ELF files of a .deb use."""
    glibc, glibcxx = (0, 0), (0, 0, 0)
    with tempfile.TemporaryDirectory() as tmp:
        data = subprocess.run(["dpkg-deb", "--fsys-tarfile", path],
                              capture_output=True, check=True).stdout
        tar = os.path.join(tmp, "data.tar")
        with open(tar, "wb") as fh:
            fh.write(data)
        with tarfile.open(tar) as t:
            for m in t.getmembers():
                if not m.isfile() or m.size < 64:
                    continue
                fh = t.extractfile(m)
                if fh.read(4) != b"\x7fELF":
                    continue
                elf = os.path.join(tmp, "elf")
                with open(elf, "wb") as out:
                    out.write(b"\x7fELF" + fh.read())
                r = subprocess.run(["objdump", "-T", elf], capture_output=True,
                                   text=True)
                for v in re.findall(r"\bGLIBC_(\d+\.\d+(?:\.\d+)?)\b", r.stdout):
                    glibc = max(glibc, ver(v)[:2])
                for v in re.findall(r"\bGLIBCXX_(\d+\.\d+(?:\.\d+)?)\b", r.stdout):
                    glibcxx = max(glibcxx, (ver(v) + (0, 0))[:3])
    return glibc, glibcxx

NAME = re.compile(r"[a-z0-9][a-z0-9.+-]*")
# One dependency: name, optional :arch, optional (op version)
REL = re.compile(r"^\s*([a-z0-9][a-z0-9.+-]*)(?::[a-z0-9-]+)?\s*"
                 r"(?:\(\s*(<<|<=|=|>=|>>|<|>)\s*([^)\s]+)\s*\))?")
_archive = {}

def _order(c):
    if c == "~":
        return -1
    if c.isdigit():
        return 0
    if c.isalpha():
        return ord(c)
    return ord(c) + 256

def _cmp_part(a, b):
    """Compare upstream versions or revisions as dpkg does."""
    i = j = 0
    while i < len(a) or j < len(b):
        diff = 0
        while (i < len(a) and not a[i].isdigit()) or (j < len(b) and not b[j].isdigit()):
            ac = _order(a[i]) if i < len(a) and not a[i].isdigit() else 0
            bc = _order(b[j]) if j < len(b) and not b[j].isdigit() else 0
            if ac != bc:
                return ac - bc
            i += 1; j += 1
        while i < len(a) and a[i] == "0":
            i += 1
        while j < len(b) and b[j] == "0":
            j += 1
        while i < len(a) and a[i].isdigit() and j < len(b) and b[j].isdigit():
            if not diff:
                diff = ord(a[i]) - ord(b[j])
            i += 1; j += 1
        if i < len(a) and a[i].isdigit():
            return 1
        if j < len(b) and b[j].isdigit():
            return -1
        if diff:
            return diff
    return 0

def vcmp(a, b):
    """Compare two Debian versions: <0, 0 or >0."""
    def split(v):
        e, _, rest = v.rpartition(":") if ":" in v else ("0", "", v)
        u, _, r = rest.rpartition("-") if "-" in rest else (rest, "", "0")
        return int(e or 0), u, r
    ea, ua, ra = split(a)
    eb, ub, rb = split(b)
    if ea != eb:
        return ea - eb
    return _cmp_part(ua, ub) or _cmp_part(ra, rb)

def satisfies(versions, op, want):
    """True if one of the versions of a name meets (op want); an unversioned
    Provides (None) meets only an unversioned dependency."""
    if op is None:
        return True
    for v in versions:
        if v is None:
            continue
        c = vcmp(v, want)
        if {"<<": c < 0, "<": c <= 0, "<=": c <= 0, "=": c == 0,
            ">=": c >= 0, ">": c >= 0, ">>": c > 0}[op]:
            return True
    return False

def archive(dist, arch):
    """name -> versions in the distribution for arch (cache/indexes), None if
    unknown. A file has lines "<name> <version>", "-" for an unversioned
    Provides."""
    if (dist, arch) not in _archive:
        p = os.path.join(INDEXES, f"{dist}-{arch}.v2.txt")
        have = None
        if os.path.exists(p):
            have = {}
            for line in open(p):
                n, _, v = line.strip().partition(" ")
                if n:
                    have.setdefault(n, set()).add(None if v in ("", "-") else v)
        _archive[(dist, arch)] = have
    return _archive[(dist, arch)]

def provided(f):
    """name -> versions this package gives: itself and its Provides."""
    out = {f["Package"]: {f["Version"]}}
    for p in (x.strip() for x in f.get("Provides", "").split(",")):
        m = REL.match(p) if p else None
        if m:
            out.setdefault(m.group(1), set()).add(m.group(3) if m.group(2) == "=" else None)
    return out

def merge(into, more):
    for n, vs in more.items():
        into.setdefault(n, set()).update(vs)

def unmet(f, *haves):
    """The dependency groups of package f that nothing in haves satisfies."""
    dep = ",".join(x for x in (f.get("Pre-Depends", ""), f.get("Depends", "")) if x)
    out = []
    for group in (g.strip() for g in dep.split(",")):
        if not group:
            continue
        ok = False
        for alt in group.split("|"):
            m = REL.match(alt)
            if not m:
                continue
            vs = set()
            for h in haves:
                vs |= h.get(m.group(1), set())
            if vs and satisfies(vs, m.group(2), m.group(3)):
                ok = True
                break
        if not ok:
            out.append(re.sub(r"\s+", " ", group.split("|")[0].strip()))
    return out

def drop_unmet(entries):
    """Keep packages out of distributions where a dependency is missing."""
    unknown = set()
    while True:
        ours = {}
        for e in entries:
            for d in e["dists"]:
                merge(ours.setdefault((d, e["arch"]), {}), provided(e["f"]))
                if e["arch"] == "all":
                    for a in ("amd64", "arm64", "armhf", "i386"):
                        merge(ours.setdefault((d, a), {}), provided(e["f"]))
        changed = False
        for e in entries:
            if e["override"]:
                continue
            arch = "amd64" if e["arch"] == "all" else e["arch"]
            keep = []
            for d in e["dists"]:
                names = archive(d, arch)
                if names is None:
                    unknown.add(f"{d}/{arch}")
                    keep.append(d)
                    continue
                missing = unmet(e["f"], names, ours.get((d, e["arch"]), {}),
                                ours.get((d, arch), {}))
                if missing:
                    e["dropped"].append(f"{d} ({' '.join(missing)})")
                    changed = True
                else:
                    keep.append(d)
            e["dists"] = keep
        if not changed:
            break
    if unknown:
        print("dependencies not checked for " + ", ".join(sorted(unknown)) +
              " (no package names; run scripts/fetch-indexes.py)", file=sys.stderr)

def main():
    ovr = overrides()
    chosen = {d: {} for d in DISTS}       # dist -> key -> (tagged, path)
    entries = []
    for dp, _, files in os.walk(INCOMING):
        for fn in sorted(files):
            if not fn.endswith(".deb"):
                continue
            path = os.path.join(dp, fn)
            rel = os.path.relpath(path, INCOMING)
            f = fields(path)
            key = (f["Package"], f["Version"], f["Architecture"])
            dists, tagged, override = None, True, False
            for glob, ds in ovr:
                if fnmatch.fnmatch(rel, glob):
                    dists = [] if ds == ["skip"] else ds
                    override = True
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
                elf_glibc, elf_glibcxx = needs(path)
                need = max(need, elf_glibc)
                dists = [d for d in DISTS if GLIBC[d] >= need
                         and GLIBCXX[d] >= elf_glibcxx]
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
            entries.append({"rel": rel, "path": path, "f": f, "key": key,
                            "arch": f["Architecture"], "dists": dists,
                            "tagged": tagged, "override": override,
                            "dropped": []})
    drop_unmet(entries)
    report = []
    for e in entries:
        line = f"{e['rel']}\t{','.join(e['dists']) or '-'}"
        if e["dropped"]:
            line += "\tmissing dependency in " + ", ".join(e["dropped"])
        report.append(line)
        for d in e["dists"]:
            old = chosen[d].get(e["key"])
            if old is None or (e["tagged"] and not old[0]):
                chosen[d][e["key"]] = (e["tagged"], e["path"])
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
