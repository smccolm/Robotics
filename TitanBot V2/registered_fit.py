"""Jacket clearance at the N assembly datum, using the three actual viewer meshes."""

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


def surfaces():
    for i, filename in enumerate(FILES):
        for name, points, part in meshes(ROOT / filename):
            if i or retained(name):
                yield name, points, part


def check():
    data = json.loads(SOURCE.read_bytes())
    index = index_mesh(source=surfaces)
    assert len(index[1]) == sum(groups().values())
    rows = collisions(data, index)
    table(
        OUT / "keyed-jackets.csv",
        "wire start end obstacle distance_mm x_mm y_mm z_mm".split(),
        rows,
    )
    bad = [row for row in rows if row[4] < 0.41255]
    closest = min(rows, key=lambda row: row[4])
    report = dict(
        sha256={
            file: hashlib.sha256((ROOT / file).read_bytes()).hexdigest()
            for file in [*FILES, "results/harness.json"]
        },
        parts=len(index[1]),
        wires=len(data["wires"]),
        closest=closest,
        lower_mm=round(closest[4] - 0.01255, 5),
        exceptions=bad,
        step_mm=0.025,
    )
    save("keyed-wire-fit.json", report)
    print(report)
    assert not bad


if __name__ == "__main__":
    check()
