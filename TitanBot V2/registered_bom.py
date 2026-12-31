"""Issued together with the N assembly, monitor and external K loom."""

import csv
from collections import Counter
import json
import struct
from design import ROOT, table
from monitor_board import ROUTE as MONITOR_ROUTE

FAB = ROOT / "fabrication"
DEST = FAB / "registered"
REMOVE = (
    "Hub ",
    "Rim ",
    "Wheel pin ",
    "Wheel screw ",
    "Inboard web ",
    "Outboard web ",
    "Wheel boss ",
    "INA226 ",
)


def rows(path):
    with (FAB / path).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def mesh(path):
    with path.open("rb") as f:
        return json.loads(f.read(struct.unpack("<I", f.read(4))[0]))


def retained(name,rolling=False):
    if rolling and name.startswith("Roller "):return False
    return not name.startswith(REMOVE + ("Axle drawbar ", "Axle lock", "Axle sleeve "))


def groups(rolling=False):
    folder=FAB/"integrated" if rolling else DEST
    base = [r for r in mesh(ROOT / "exports/assembly.bin") if retained(r["name"],rolling)]
    spring = mesh(FAB / "preload/spring.bin")
    if rolling:spring = [r for r in spring if not r["name"].startswith("Axle cup ")]
    full = base + spring + mesh(folder / "integration.bin")
    counts = Counter(p["name"].rsplit(" ", 1)[0] for p in full)
    assert len({p["name"] for p in full}) == len(full)
    return counts


def issue():
    import cadquery as cq

    counts = groups()
    buy = [
        p
        for p in rows("preload/buy.csv")
        if p["id"] not in ("B02", "B03", "B19", "B42", "B43", "B44", "B45")
    ]
    make = rows("preload/make.csv")
    changes = rows("harness/changes.csv")
    for q in buy:
        if q["id"] == "B55":
            q.update(
                item="Jaw and monitor screws",
                quantity=4,
                model_groups="M2x5|Monitor CB2-5_1|Monitor CB2-5_2",
            )
        if q["id"] == "B67":
            q.update(
                item="30 AWG signal wire",
                verification="Check routing, strip length and solder fit with electronics/circuit.csv",
            )
    for q in changes[:2]:
        buy.append(dict(q, evidence="harness", verification=q["disposition"]))
    for i, item, part, url in [
        (
            "B72",
            "U1 current monitor",
            "INA260AIPWR",
            "texas-instruments/INA260AIPWR/6590780",
        ),
        (
            "B73",
            "C1 bypass 100 nF X7R",
            "GRM188R71H104KA93D",
            "murata-electronics/GRM188R71H104KA93D/587854",
        ),
    ]:
        buy.append(
            dict(
                id=i,
                item=item,
                quantity=1,
                part_no=part,
                supplier="DigiKey",
                url="https://www.digikey.com/en/products/detail/" + url,
                evidence="data sheet",
                verification="TB-N01. Check land pattern and soldering per electronics/revision-n.md",
                model_groups="|".join(
                    k for k in counts if k.startswith("Monitor " + item[:2])
                ),
            )
        )
    for q in make:
        if q["id"] == "D062":
            q["route"] = (
                "Custom cut ring. Free 2.00. Screen 44 to 46 N/mm at service temperature and rate. Verify damping."
            )
    make.extend(
        p
        for p in rows("hub/make.csv")
        if p["id"] in ("K01-cap", "L07-roller", "L08-screw")
    )
    for q in rows("hub/registered-parts.csv") + [dict(file="N01-support.step", qty=1), dict(file="N04-mandrel.step", qty=1)]:
        filename = q["file"]
        if filename.startswith("Wheel-"):
            continue
        prefix = filename[:3]
        item, material, route = (
            ("Monitor mount", "PEEK", "Machine pocket and tap M2. Bond trials B49.")
            if "support" in filename
            else (
                "Screw axle",
                "17-4 PH H900",
                "Verify proof strength >=1170 MPa. Finish grind 1.795 to 1.800. Cut M2.5 and form 1.36 AF recess.",
            )
            if prefix == "N03"
            else ("Pair alignment gauge", "Gauge steel", "Grind and calibrate diameter 1.820 and reach 33.55. Bench tool.")
            if prefix == "N04"
            else (
                ("Inner" if prefix == "N01" else "Outer") + " rim " + filename[4:-5],
                "PA12",
                "Condition and finish as a clamped pair. Check register, clocking, N04 and thread fits. Keep matched.",
            )
        )
        shape = cq.importers.importStep(
            str(FAB / ("monitor" if "support" in filename else "hub") / filename)
        ).val()
        b = shape.BoundingBox()
        make.append(
            dict(
                id=filename[:-5],
                item=item,
                quantity=q["qty"],
                material=material,
                route=route,
                x_mm=round(b.xlen, 4),
                y_mm=round(b.ylen, 4),
                z_mm=round(b.zlen, 4),
                volume_mm3=round(shape.Volume(), 4),
                solid=filename,
            )
        )
    for i, title, name, w, h, n, route in [
        (
            "Titan",
            "Controller carrier",
            "Titan",
            94,
            72,
            1,
            "Check controller header pitches",
        ),
        (
            "Permit",
            "Actuator permit",
            "Permit",
            23,
            58,
            1,
            "Verify interlock before connection",
        ),
        ("Encoder", "Axle encoder", "Encoder", 27.8, 30, 2, "Fit D051 and D052"),
        (
            "TB-N01",
            "Current monitor",
            "Monitor",
            20,
            20,
            1,
            MONITOR_ROUTE,
        ),
        *[
            (
                q["id"],
                q["item"],
                q["disposition"].split()[1].split(".")[0],
                w,
                h,
                1,
                q["disposition"],
            )
            for q, (w, h) in zip(
                changes[2:6], [(32, 21), (24, 49), (22, 49), (25, 15)], strict=True
            )
        ],
    ]:
        make.append(
            dict(
                id=i,
                item=title,
                quantity=n,
                material="FR4",
                route=route,
                x_mm=w,
                y_mm=h,
                z_mm=1.6,
                solid=name + ".kicad_pcb",
                additional="" if i.startswith("J") else name + ".kicad_sch",
            )
        )
    mapping = {p["item"]: p["references"] for p in rows("preload/coverage.csv")}
    for item in counts:
        if item.startswith("Monitor "):
            part = item.split()[-1]
            mapping[item] = next(
                (
                    v
                    for k, v in [
                        ("U1", "B72"),
                        ("C1", "B73"),
                        ("CB2", "B55"),
                        ("Bond", "B49"),
                        ("PEEK", "N01-support"),
                        ("INA.IN", "J01"),
                        ("INA.OUT", "J01"),
                        ("INA.", "B67"),
                    ]
                    if part.startswith(k)
                ),
                "TB-N01",
            )
        elif mapping[item] in ("B02", "B03"):
            hand = "FL-RR" if item[-2:] in ("FL", "RR") else "FR-RL"
            mapping[item] = {
                "Hub": "N01-" + hand,
                "Rim": "N02-" + hand,
                "Wheel pin": "N03-axle",
                "Wheel screw": "L08-screw",
                "Roller": "L07-roller",
                "Spider": "K01-cap",
            }[item[:-3]]
    for name, data in (("buy", buy), ("make", make)):
        keys = list(data[0])
        assert len({r["id"] for r in data}) == len(data)
        table(
            DEST / (name + ".csv"), keys, [[d.get(k, "") for k in keys] for d in data]
        )
    table(
        DEST / "coverage.csv",
        ["item", "instances", "references"],
        [[k, v, mapping[k]] for k, v in sorted(counts.items())],
    )
    print(
        "N",
        len(buy),
        "purchased lines",
        len(make),
        "make lines",
        sum(counts.values()),
        "installed items",
    )


if __name__ == "__main__":
    issue()
