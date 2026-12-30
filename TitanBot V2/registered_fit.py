"""Jacket clearance at the N or O assembly datum, using the three actual viewer meshes."""

import hashlib
import json
from design import OUT, ROOT, save, table
from registered_bom import retained, groups
from surface_check import index_mesh, collisions
from wire_grid import meshes
from harness_check import SOURCE

FILES = [
    "exports/assembly.bin",
    "fabrication/preload/spring.bin",
    "fabrication/registered/integration.bin",
]


def surfaces(files=FILES, rolling=False):
    for i, filename in enumerate(files):
        for name, points, part in meshes(ROOT / filename):
            if rolling and i == 1 and name.startswith("Axle cup "):
                continue
            if i or retained(name, rolling):
                yield name, points, part


def check(rolling=False):
    files = [*FILES[:2], "fabrication/integrated/integration.bin"] if rolling else FILES
    stem = "o" if rolling else "keyed"
    data = json.loads(SOURCE.read_bytes())
    index = index_mesh(source=lambda: surfaces(files, rolling))
    assert len(index[1]) == sum(groups(rolling).values())
    rows = collisions(data, index)
    table(
        OUT / (stem + "-jackets.csv"),
        "wire start end obstacle distance_mm x_mm y_mm z_mm".split(),
        rows,
    )
    bad = [row for row in rows if row[4] < 0.41255]
    closest = min(rows, key=lambda row: row[4])
    report = dict(
        sha256={
            file: hashlib.sha256((ROOT / file).read_bytes()).hexdigest()
            for file in [*files, "results/harness.json"]
        },
        parts=len(index[1]),
        wires=len(data["wires"]),
        closest=closest,
        lower_mm=round(closest[4] - 0.01255, 5),
        exceptions=bad,
        step_mm=0.025,
    )
    save(stem + "-wire-fit.json", report)
    print(report)
    assert not bad


if __name__ == "__main__":
    import sys

    check("--rolling" in sys.argv)
