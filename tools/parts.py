"""Read pinned engineering files and reproduce the STL measurements. Python 3.10+."""
import argparse
import csv
import hashlib
import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".research" / "files"


def table(name):
    with (ROOT / "catalog" / name).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


SOURCES = {s["repository"]: s for s in table("sources.csv")}
FILES = table("files.csv")


def find(project, filename):
    """Resolve one file by its unique basename in a project."""
    row, = [f for f in FILES if f["repository"].split("/")[1] == project
            and Path(f["path"]).name == filename]
    return row


def pinned_file(row, fetch=False):
    """Only fetch on explicit request. Refuse to replace local edits."""
    repo, path = row["repository"], row["path"]
    rev = SOURCES[repo]["commit"]
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not re.fullmatch(r"[0-9a-f]{40}", rev):
        raise ValueError(repo)
    dest = (CACHE / repo.split("/")[1] / path).resolve()
    if not dest.is_relative_to(CACHE.resolve()):
        raise ValueError(path)
    new = not dest.is_file()
    if new and fetch:
        url = f"https://raw.githubusercontent.com/{repo}/{rev}/{quote(path)}"
        with urlopen(url, timeout=60) as src:
            data = src.read()
    elif new:
        raise FileNotFoundError(f"No cached {path}. Run tools/parts.py fetch {repo.split('/')[1]}")
    else:
        data = dest.read_bytes()
    # Match the blob ID reported by git ls-tree, including the object header.
    blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    if blob != row["git_blob"]:
        raise ValueError(f"Blob mismatch for {dest}. Local file left unchanged.")
    if new:
        dest.parent.mkdir(exist_ok=True, parents=True)
        with dest.open("xb") as out:
            out.write(data)
    return dest


def measure(row):
    """Binary STL, native axes. Compare exact stored coordinate triples without welding."""
    data = pinned_file(row).read_bytes()
    triangles, = struct.unpack_from("<I", data, 80)
    if not triangles or len(data) != 84 + triangles * 50:
        raise ValueError(f"Unexpected binary STL layout in {row['path']}")
    edges = Counter()
    for coords in struct.iter_unpack("<12x9f2x", data[84:]):
        if not all(map(math.isfinite, coords)):
            raise ValueError("Invalid coordinate")
        a, b, c = coords[:3], coords[3:6], coords[6:]
        for u, v in [(a, b), (b, c), (c, a)]:
            edges[min(u, v), max(u, v)] += 1
    points = {v for edge in edges for v in edge}
    spans = [f"{max(ax) - min(ax):.3f}" for ax in zip(*points)]
    return dict(repository=row["repository"], path=row["path"], x=spans[0], y=spans[1],
                z=spans[2], triangles=str(triangles),
                edges_once=str(sum(n == 1 for n in edges.values())),
                edges_over_twice=str(sum(n > 2 for n in edges.values())))


def meshes():
    return [measure(f) for f in FILES if f["path"].lower().endswith(".stl")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ["list", "fetch", "verify"]:
        p = sub.add_parser(command)
        p.add_argument("project", choices=["all"] + sorted(k.split("/")[1] for k in SOURCES))
        p.add_argument("--group", choices=["models", "electronics", "code", "reference", "stl"])
    sub.add_parser("measure", help="Write measurements for all cached STL entries to stdout")
    args = parser.parse_args()
    if args.command == "measure":
        rows = meshes()
        writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        return
    selected = [f for f in FILES if args.project in ("all", f["repository"].split("/")[1])
                and (not args.group or args.group == f["group"]
                     or (args.group == "stl" and f["path"].lower().endswith(".stl")))]
    if not selected:
        parser.error("No matching files")
    for row in selected:
        if args.command == "list":
            print(row["repository"], row["group"], row["path"], sep="\t")
        else:
            print(pinned_file(row, fetch=args.command == "fetch").relative_to(ROOT))
    print(f"{len(selected)} files", file=sys.stderr)


if __name__ == "__main__":
    main()
