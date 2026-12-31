"""TB-N01 monitor, concept STEP at robot coordinates. Headerless solder tails."""

import json
import cadquery as cq
from monitor_board import COPPER_UM, DRILL, parts, MOUNTS
from thread import thread, screw
from design import ROOT, table
from harness_check import SOURCE
from monitor_copper import artwork

DEST = ROOT / "fabrication/monitor"


def xy(p):
    x, y = p
    return x - 75, 32 - y


def block(w, d, h, x, y, z):
    return (
        cq.Workplane("XY")
        .box(w, d, h, centered=(True, True, False))
        .translate((*xy((x, y)), z))
    )


def post(r, h, x, y, z):
    return cq.Workplane("XY").circle(r).extrude(h).translate((*xy((x, y)), z))


def foil(region, z):
    def loop(ring):
        return cq.Wire.makePolygon(
            [cq.Vector(*xy(p), z) for p in ring.coords[:-1]], close=True
        )

    polys = [region] if region.geom_type == "Polygon" else region.geoms
    shapes = [
        cq.Solid.extrudeLinear(
            loop(p.exterior), [loop(i) for i in p.interiors], cq.Vector(0, 0, COPPER_UM / 1000)
        )
        for p in polys
    ]
    return cq.Workplane("XY").add(cq.Compound.makeCompound(shapes))


def mount(install=None):
    DEST.mkdir(parents=True, exist_ok=True)
    data = json.loads(SOURCE.read_text())
    housing = block(20, 20, 6.10, 10, 10, 46.2).edges("|Z").fillet(0.65)
    pocket = block(18, 18, 3.50, 10, 10, 49.3).edges("|Z").fillet(0.75)
    for x, y in MOUNTS:
        pocket = pocket.cut(post(2.6, 5, x, y, 49))
    housing = housing.cut(pocket)
    pcb = block(20, 20, 1.60, 10, 10, 52.3)
    a = cq.Assembly(name="N01_monitor")

    def add(name, p, c):
        from mechanics import C

        assert p.val().isValid(), name
        if install is not None:
            install.add("Monitor " + name, p, (0, 0, 0), c, "power")
        else:
            a.add(p.val(), name=name, color=cq.Color(C[c]))

    for i, (x, y) in enumerate(MOUNTS):
        pcb = pcb.cut(post(1.20, 2, x, y, 52.2))
        housing = housing.cut(
            thread(4.8, True, 2, 0.4).translate((*xy((x, y)), 47.7)), clean=False
        )
        bolt = screw(5, 2).translate((*xy((x, y)), 48.9))
        assert bolt.val().intersect(housing.val()).Volume() < 1e-5
        add(f"CB2-5_{i + 1}", bolt, "alloy")
    add("Bond", block(18, 18, 0.20, 10, 10, 46), "ceramic")
    copper, holes, _ = artwork()
    for j, ((x, y), (r, net)) in enumerate(holes.items()):
        pcb = pcb.cut(post(r + 0.025, 2, x, y, 52.2))
        wall = post(r + 0.025, 1.6, x, y, 52.3).cut(post(r, 2, x, y, 52.2))
        add(f"Barrel_{net}_{j + 1}", wall, "stud")
    for (net, side), region in copper.items():
        z = 53.90 if side == "F" else 53.90 - 1.6 - COPPER_UM / 1000
        metal = foil(region, z)
        for (x, y), (r, track) in holes.items():
            if net == track:
                metal = metal.cut(post(r, 0.30, x, y, z - 0.1))
        add(f"Copper_{side}_{net}", metal, "gold")
    rows = []
    for header in DRILL:
        for i, (net, x, y) in enumerate(parts[header][1], 1):
            key = "INA." + dict(SW="IN", RAW="OUT").get(net, net)
            t = data["terminals"][key]
            (wire,) = [w for w in data["wires"] if key in (w["start"], w["end"])]
            assert wire["net"] == net == t["net"]
            target = [*xy((x, y)), 56]
            end = wire["points"][0 if key == wire["start"] else -1]
            assert all(
                abs(a - b) < 1e-6 and abs(b - c) < 1.0e-6
                for a, b, c in zip(target, t["point"], end, strict=True)
            )
            hole = DRILL[header] / 2
            radius = wire["core"]
            assert holes[x, y] == (hole, net)
            lead = post(radius, 4.5, x, y, 51.5)
            assert lead.val().distance(housing.val()) > 1 and hole - radius > 0.10
            add(key, lead, "stud")
            add(
                "Fill_" + key,
                post(hole, 1.74, x, y, 52.23).cut(post(radius, 2, x, y, 52.15)),
                "alloy",
            )
            rows.append(
                [
                    wire["name"],
                    key,
                    header + "." + str(i),
                    *target,
                    wire["awg"],
                    round(hole - radius, 4),
                ]
            )
    add("PEEK_support", housing, "peek")
    add("PCB", pcb, "reg")
    body = block(5.1, 4.5, 1.06, 7, 12, 54.12).faces(">Z").edges().chamfer(0.10)
    add("U1", body.cut(post(0.24, 0.2, 5.15, 13.52, 55.09)), "oem")
    for i, (_, x, y) in enumerate(parts["U1"][1]):
        side = 1 if y < 12 else -1
        path = [
            (2.25, 54.54),
            (2.43, 54.54),
            (2.65, 54.09),
            (3.18, 54.09),
            (3.18, 53.97),
            (2.57, 53.97),
            (2.35, 54.42),
            (2.25, 54.42),
        ]
        lead = (
            cq.Workplane("YZ", origin=(x - 75 - 0.15, 32 - 12, 0))
            .polyline([(side * d, z) for d, z in path])
            .close()
            .extrude(0.3)
        )
        add(f"U1_lead_{i + 1}", lead, "alloy")
    add("C1", block(1, 0.8, 0.8, 8.30, 6.25, 53.97), "ceramic")
    for i, x in enumerate((7.65, 8.95)):
        add(f"C1_end_{i + 1}", block(0.3, 0.8, 0.8, x, 6.25, 53.97), "alloy")
    assert len(housing.val().Solids()) == 1 and len(rows) == 6
    if install is not None:
        return
    path = DEST / "N01-support.step"
    cq.exporters.export(housing, str(path))
    assert cq.importers.importStep(str(path)).val().isValid()
    a.export(str(DEST / "N01-monitor.step"))
    table(
        DEST / "tails.csv",
        "wire terminal pad x_mm y_mm z_mm AWG radial_mm".split(),
        rows,
    )


if __name__ == "__main__":
    mount()
