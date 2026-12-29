"""Make one review drawing/solid per unique custom part with explicit quantities.
Manufacturing files are in millimetres. A file passing these tests still needs DFM.
"""

from collections import Counter
from pathlib import Path
import csv
import struct
import math
import cadquery as cq
from design import ROOT, table, save
from mechanics import build, ring

FAB = ROOT / "fabrication"
PARTS = FAB / "parts"
RETAINERS = {
    "Axle sleeve": ("D055","6061-T6","Turn, mill hex, sinker EDM socket to matched shaft per retainer drawing"),
    "Axle drawbar": ("D056","17-4 PH H1150","Swiss turn and finish M1.6 x 0.35-6g. Inspect straightness and root"),
    "Axle cap": ("D057","6061-T6","Turn and inspect concentricity per retainer drawing"),
    "TT shaft": ("D058","B01 output rotor as supplied","Modify removed B01 only after internal inspection. Jig drill and ream through per retainer drawing"),
}
ROUTES = {
    "plate": ("6061-T6", "CNC plate, deburr", "Keel|Bridge|TT tie|Tool bridge"),
    "mill": ("6061-T6", "Mill profile, finish bearing surface", "Slide guide"),
    "turn": (
        "6061-T6",
        "Turn and tap M3x0.5-6H both ends",
        "ACM column|ACM column20|Logic pillar14|Permit pillar15|Pillar40|Saddle pillar24|Tool column",
    ),
    "peek": (
        "Unfilled PEEK",
        "CNC mill integral bosses and thread mill M1.6 x 0.35 per power drawing",
        "Converter carrier",
    ),
    "axle": (
        "Unfilled PEEK",
        "CNC per axle drawing, thread mill D009 after machining datums",
        "Fork support|Fork spacer",
    ),
    "pin": ("303 stainless", "Swiss turn with retaining groove", "Detent pin"),
    "spline": (
        "7075-T6",
        "Turn then sinker EDM socket, inspect spline coupon",
        "Horn left|Horn right|Pan hub",
    ),
    "print": (
        "PA12",
        "SLS or MJF, dye, finish bores after cooling",
        "ACM plate|BLE keeper|BLE rail|Camera mount|Compass riser|End stop|Finger left|Finger right|Fuse cradle|HM10 cassette|Outlet loft|PCA spacer|Quick keeper|Sled|Sonar base|Support shoe left|Support shoe right",
    ),
    "foam": (
        "closed cell silicone",
        "Knife cut to installed dimensions, qualify compression",
        "Foam|End cushion",
    ),
    "rubber": (
        "silicone rubber",
        "Die cut or cast to thickness, measure hardness",
        "Clamp pad 73|Clamp pad 96|Jaw grip left|Jaw grip right|Shim|Friction washer",
    ),
    "film": (
        "insulating adhesive laminate",
        "Kiss cut, confirm cured thickness",
        "Driver bond|Servo bond|Pan bond",
    ),
    "foil": (
        "301 stainless 0.10",
        "Etch 5.92 stock. Inside R0.12 outside R0.08. Trim floor end to depth + 0.32. Blacken. Verify NIR opacity",
        "Aperture foil",
    ),
    "tape": (
        "3M 467MP 0.05 B69",
        "Kiss cut in pairs on release liner per axle drawing",
        "Foil bond",
    ),
    "disk": (
        "IR opaque black acetal",
        "Turn shoulder and micro mill slots, broach trial AF per matched shaft, verify NIR contrast",
        "Encoder",
    ),
}
KINDS = {n: k for k, (_, _, names) in ROUTES.items() for n in names.split("|")}
PCB = {"Controller carrier": "Titan", "Permit PCB": "Permit", "Encoder board": "Encoder"}


def check_stl(path):
    data = Path(path).read_bytes()
    n = struct.unpack_from("<I", data, 80)[0]
    assert n > 0 and 84 + n * 50 == len(data), path
    edges = Counter()
    volume = 0.0
    for facet in struct.iter_unpack("<12fH", data[84:]):
        tri = [tuple(round(x, 5) for x in facet[k : k + 3]) for k in (3, 6, 9)]
        assert len(set(tri)) == 3, path
        for a, b in zip(tri, tri[1:] + tri[:1]):
            edges[(a, b)] += 1
        a, b, c = [cq.Vector(t) for t in tri]
        volume += a.dot(b.cross(c)) / 6
    assert volume > 0 and all(
        count == 1 and edges[(b, a)] == 1 for (a, b), count in edges.items()
    ), path
    return n, volume


def output():
    PARTS.mkdir(exist_ok=True, parents=True)
    assembly = build()
    rows = []
    index = Counter()
    manifest = {}

    def make(code, name, qty, shape, kind, material, method):
        b = shape.BoundingBox()
        dims = [round(x, 4) for x in (b.xlen, b.ylen, b.zlen)]
        assert len(shape.Solids()) == 1 and shape.isValid() and shape.Volume() > 0, name
        file = PARTS / (code + "_" + name.replace(" ", "_"))
        step = file.with_suffix(".step")
        cq.exporters.export(shape, str(step))
        check = cq.importers.importStep(str(step)).val()
        assert check.isValid() and math.isclose(check.Volume(), shape.Volume(), rel_tol=0.0001), (
            name
        )
        extras = []
        area = ""
        if kind == "print":
            stl = file.with_suffix(".stl")
            cq.exporters.export(shape, str(stl), tolerance=0.02, angularTolerance=0.12)
            triangles, vol = check_stl(stl)
            assert math.isclose(vol, shape.Volume(), rel_tol=0.01), name
            extras.append(stl.name)
            manifest[stl.name] = triangles
        if kind in ("foam", "film", "rubber", "disk", "backing", "foil", "tape") or name in (
            "Bridge",
            "Keel",
            "TT tie",
        ):
            # Constant thickness cross section, 1:1. Profile expressed in the
            # plane of the sheet, including when YZ is the natural face.
            thickness = min(dims)
            plane = ["YZ", "XZ", "XY"][dims.index(thickness)]
            center = b.center.toTuple()
            if kind == "disk":
                center = (0, 0, 0.60)  # shutter section only, hub extends behind
            dxf = file.with_suffix(".dxf")
            profile = cq.Workplane(plane, origin=center).add(shape).section()
            cq.exporters.exportDXF(profile, str(dxf))
            extras.append(dxf.name)
            area = "" if kind == "disk" else round(shape.Volume() / thickness, 4)
        rows.append(
            [
                code,
                name,
                qty,
                material,
                method,
                *dims,
                round(shape.Volume(), 4),
                area,
                step.name,
                " ".join(extras),
            ]
        )
        print(code, name, qty, flush=True)

    # Reserve retired D018 permanently. Stock NETW2 replaces the custom clip.
    # Preserve released numbers through D047. Append the power cassette in order.
    additions = {
        "Converter carrier": 1,
        "ACM column20": 2,
        "BLE keeper": 3,
        "Fork spacer": 4,
        "Aperture foil": 5,
        "Foil bond": 6,
    }
    for name, shape, loc, finish, layer, _ in sorted(
        assembly.items, key=lambda row: additions.get(row[0].rsplit(" ", 1)[0], 0)
    ):
        item = name.rsplit(" ", 1)[0]
        if item in RETAINERS or item not in KINDS:
            continue
        kind = KINDS[item]
        index[item] += 1
        separate = item in ("BLE rail", "Slide guide")
        if index[item] > 1 and not separate:
            continue
        material, method, _ = ROUTES[kind]
        if item == "ACM plate":
            # Guides are separate part records for inspection, co-printed
            # with the tray as a single solid. Keep D027's local origin.
            for key, guide, pos, *_ in assembly.items:
                if key.startswith("BLE rail "):
                    shape = shape.fuse(guide.moved(loc.inverse * pos)).clean()
            shape = shape.Solids()[0] if len(shape.Solids()) == 1 else shape
            method = (
                "SLS/MJF including D030 and D031. Finish bores and guides to +/-0.08 per acm.svg"
            )
        if item in ("Outlet loft", "HM10 cassette", "BLE keeper"):
            method = "PA12 near-net or CNC. Finish bores and fits to +/-0.08 per acm.svg"
        if item == "BLE rail":
            method = "Reference only. Integral to D027. Do not buy or print separately"
        if item == "Aperture foil":
            from axle_cad import foil
            from axle import MASK_STOCK

            shape = foil(MASK_STOCK).val()
        if item == "Encoder":
            from axle_cad import disk

            shape = disk(3.68).val()
        if item == "Friction washer":
            # The assembled STEP depicts 0.90 mm compressed height.
            shape = ring(5.8, 1.0, 3.7).val()
        make(
            "D%03d" % (len(rows) + 1 + (len(rows) >= 17)),
            name if separate else item,
            0 if item == "BLE rail" else 1 if separate else assembly.names[item],
            shape,
            kind,
            material,
            method,
        )
    assert index.keys() == KINDS.keys()
    from axle_cad import register

    make(
        "D054",
        "Axle gauge",
        1,
        register().val(),
        "tool",
        "Ground 303 stainless",
        "Shared assembly tool. Grind 2.45 and form two 0.32 recesses per gauge sheet. Remove before installing rotors.",
    )
    for tag,(code,material,method) in RETAINERS.items():
        shape=next(part for name,part,*_ in assembly.items if name==tag+" 1")
        assert assembly.names[tag]==4
        make(code,tag,assembly.names[tag],shape,"machined",material,method)
    for i in range(1, 8):
        make(
            f"DW{i}",
            "Washer backing " + str(i),
            2,
            ring(5.8, 0.025 * i, 3.7).val(),
            "backing",
            "stainless shim stock",
            "Alternative gauge, photochemical etch. Fit at most one per joint",
        )
    table(
        FAB / "make.csv",
        [
            "id",
            "item",
            "quantity",
            "material",
            "route",
            "x_mm",
            "y_mm",
            "z_mm",
            "volume_mm3",
            "flat_area_mm2",
            "solid",
            "additional",
        ],
        rows,
    )
    from drawings import drawings

    drawings()
    save("print-check.json", dict(watertight_oriented_triangles=manifest, step_reimports=len(rows)))
    print(len(rows), "distinct variants", len(manifest), "closed meshes")


def audit():
    def read(path):
        with path.open(encoding="utf-8") as f:
            return list(csv.DictReader(f))

    counts = {row["item"]: int(row["quantity"]) for row in read(ROOT / "exports/counts.csv")}
    make = read(FAB / "make.csv")
    buy = read(ROOT / "sourcing/buy.csv")
    coverage = {}
    for row in make:
        for attr in ("solid", "additional"):
            for n in row[attr].split():
                assert (PARTS / n).is_file(), n
        if row["id"].startswith("DW") or row["id"] == "D054":
            continue
        item = row["item"]
        if item not in KINDS and item not in RETAINERS:
            item = item.rsplit(" ", 1)[0]
        coverage.setdefault(item, []).append(row["id"])
    for item, design in PCB.items():
        coverage[item] = [design + ".kicad_pcb"]
    for pad in ["land", "pad J", "pad Q", "pad C", "pad R"]:
        coverage["Encoder " + pad] = ["Encoder.kicad_pcb"]
    assert len({r["id"] for r in buy}) == len(buy)
    for row in buy:
        assert row["supplier"] and row["part_no"] and row["url"].startswith("https://"), row
        for item in row["model_groups"].split("|"):
            if item:
                if item=="TT shaft" and row["id"]=="B01":
                    assert coverage[item]==["D058"]
                    coverage[item].append("B01")
                    continue
                assert item not in coverage, item
                coverage[item] = [row["id"]]
    assert counts.keys() == coverage.keys(), (
        counts.keys() - coverage.keys(),
        coverage.keys() - counts.keys(),
    )
    table(
        ROOT / "sourcing/coverage.csv",
        ["model_item", "instances", "decision", "references"],
        [
            [
                n,
                counts[n],
                "modify B01" if n=="TT shaft" else "integral to D027"
                if n == "BLE rail"
                else "make"
                if n in KINDS or n in RETAINERS or n in PCB or n.startswith(("Encoder pad", "Encoder land"))
                else "buy or included",
                " ".join(coverage[n]),
            ]
            for n in sorted(counts)
        ],
    )
    save(
        "coverage.json",
        dict(
            model_instances=sum(counts.values()),
            model_groups=len(counts),
            purchase_rows=len(buy),
            custom_variants=len(make),
            boards=len(PCB),
        ),
    )
    print(len(coverage), "groups accounted for")


if __name__ == "__main__":
    import sys

    if "--check" not in sys.argv:
        output()
    if "--make" not in sys.argv:
        audit()
