"""Cut actual nominal B-reps. Create an intermediate mesh for the studio,
a planar cut for the drawing, and signed contact tests for the axial stops.
"""

import hashlib
import json
import cadquery as cq
from retainer import prove, GAP, PITCH, END, NUT_FACE, NUT, HEAD, SHAFT_IN, METAL
from design import ROOT, table, OUT, save


def geometry(parts, path='section.json'):
    cells = {}
    clip = cq.Solid.makeBox(38, 68, 90, (0, -34, -1))
    from design import MOTOR_Y
    from mecanum import positions
    from mecanum_cad import screw, receiver
    # Section the actual fasteners as installed, including the split M2 pair.
    # Keep these off the separate axial-stop displacement fixtures.
    assembled = parts.copy()
    def placed(make):
        return [make().val().translate((x, y, MOTOR_Y)) for x, y in positions()]

    assembled["Wheel screws"] = cq.Compound.makeCompound(placed(screw))
    # The manufacture STEP contains integral posts. Fuse before the section
    # and remove coplanar edges so the renderer cannot bevel a fictitious join.
    rim = assembled["Rim"].fuse(*placed(receiver))
    assert rim.isValid() and len(rim.Solids()) == 1
    assembled["Rim"] = rim
    for name, obj in assembled.items():
        cut = obj if name in ("Axle drawbar","Axle long drawbar","Axle spring") else obj.intersect(clip)
        if name == "Rim":
            cut = cut.clean()
        assert cut.isValid() and cut.Volume() > 0, name
        points, tri = cut.tessellate(0.008, 0.085)
        cells[name] = {
            "v": [[round(z, 6), round(x, 6), round(y, 6)] for x, y, z in points],
            "f": tri,
        }
    buf = json.dumps(cells, separators=(",", ":")).encode()
    (ROOT / ".cache").mkdir(exist_ok=True)
    (ROOT / ".cache" / path).write_bytes(buf)
    return hashlib.sha256(buf).hexdigest()


def check(parts):
    axis = (0, 0, 1)
    rows = []

    def test(i, j, dz, expected, description, twist=0):
        obj = parts[i].rotate((0, 0, 0), axis, twist).translate((0, 0, dz))
        common = obj.intersect(parts[j]).Volume()
        assert (common > 1e-6) == expected, (i, j, dz, twist, common)
        rows.append([i, j, dz, twist, round(common, 8), int(expected), description])

    for i, j, sign in [
        ("Axle drawbar", "Shaft", 1),
        ("Axle sleeve", "Shaft", -1),
        ("Hub", "Axle sleeve", -1),
        ("Axle cap", "Face", -1),
    ]:
        test(i, j, -sign * 0.025, False, "open")
        test(i, j, sign * 0.025, True, "stop")
    for gap in [0.0, GAP / 2, GAP]:
        test("Axle cap", "Axle locknut", gap, False, "nominal float")
        test("Hub", "Axle sleeve", gap, False, "sliding hex")
        test("Axle sleeve", "Shaft", gap, False, "sliding double D")
    test("Axle cap", "Axle locknut", GAP + 0.025, True, "outward stop")
    for name in ("Axle locknut", "Axle lock ring"):
        for turn in (-0.25, 0, 0.25, 1):
            test(name, "Axle drawbar", turn * PITCH, False, "helical advance", turn * 360)
        test(name, "Axle drawbar", 0.5 * PITCH, True, "wrong phase")
    # A rigid tool envelope for assembly on the bench. Slide the cap and
    # nut on from outboard, hold the accessible head before installing the
    # opposite motor. A socket with an axial recess must clear the tip.
    tool = cq.Solid.makeCylinder(2.50, 16, (0, 0, NUT_FACE - 0.10), axis).cut(
        cq.Solid.makeCylinder(1.65, 5, (0, 0, NUT_FACE - 0.12), axis)
    )
    for tag, obj in parts.items():
        assert tool.intersect(obj).Volume() < 1e-6, tag
    # Continuous straight insertion of the drawbar, prior to fitting B70.
    mandrel = cq.Solid.makeCylinder(0.80, END - SHAFT_IN, (0, 0, SHAFT_IN), axis)
    for tag, obj in parts.items():
        if tag in ("Axle locknut", "Axle lock ring", "Axle drawbar"):
            continue
        assert mandrel.intersect(obj).Volume() < 1e-6, tag
    table(
        OUT / "axle-stops.csv",
        ["moving", "fixed", "dz_mm", "turn_deg", "common_mm3", "contact_expected", "state"],
        rows,
    )
    return dict(
        contacts=len(rows),
        head_spacing_mm=round(2 * (SHAFT_IN - HEAD), 3),
        tip_projection_mm=round(END - NUT_FACE - NUT, 4),
        nominal_metal_turns=METAL / PITCH,
        socket_OD_mm=5.0,
        mandrel_mm=1.6,
        nominal_gap_mm=GAP,
    )


def run():
    parts = prove()
    result = check(parts)
    result["section_sha256"] = geometry(parts)
    save("axle-stops.json", result)
    print(result)


if __name__ == "__main__":
    run()
