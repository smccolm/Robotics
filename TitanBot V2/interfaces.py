"""Supplier drawing witness and fitted header geometry. Millimetres."""

import csv
import hashlib
import math
import sys
from pathlib import Path

from design import ROOT, save, table

SOURCE = "https://dl.espressif.com/dl/schematics/esp_idf/DXF_ESP32-S3-DevKitC-1_V1.1_20220429.dxf"
DIGEST = "02c88dea5acf89ef20c8073acd19f1c5fd1ac908fc57a5c0fd005cd021304983"
# Espressif TOOL_BOT hole rows. Rotate +90 degrees to place USB at robot +X.
WIDTH, LENGTH = 25.4, 62.865
ORIGIN = round((61.30 + 7.96) / 2, 2)
X_CENTRE = ORIGIN - LENGTH / 2
PITCH = 2.54
SOCKET, TAIL = 8.51, 3.20  # PPTC221LFBN-RC
STRIP, PIN, POST = 2.54, 5.84, 3.05  # PBC22SAAN, proxy for the DevKit's installed header
SQ = 0.635
BASE = 61.6
SOCKET_TOP = BASE + SOCKET
BOARD_Z = SOCKET_TOP + STRIP
BOARD_TOP = BOARD_Z + 1.6
PINS = tuple(round((i - 10.5) * PITCH, 5) for i in range(22))
ROWS = (("J1", -11.43), ("J3", 11.43))
USB_Y = (-6.7, 6.7)


def witness(path=None):
    """Re-read source if available. Retain the extracted 44-point witness for offline replay."""
    if path:
        import ezdxf

        assert hashlib.sha256(path.read_bytes()).hexdigest() == DIGEST
        m = ezdxf.readfile(path).modelspace()
        points = []
        for e in m.query('LWPOLYLINE[layer=="TOOL_BOT"]'):
            xs, ys = zip(*e.get_points("xy"))
            points.append(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(xs) - min(xs)))
        edges = [
            pt
            for e in m.query('LWPOLYLINE[layer=="BOARD_OUTLINE"]')
            if not e.closed
            for pt in e.get_points("xy")
        ]
        assert math.isclose(max(p[1] for p in edges), LENGTH)
        assert math.isclose(max(p[0] for p in edges), WIDTH)
        assert len(points) == 44
        xyz = sorted((round(x, 5), round(-y, 5), round(d, 5)) for x, y, d in points)
        table(
            ROOT / "sourcing/devkit-drill.csv",
            ["row", "pin", "dxf_x", "dxf_y", "hole_mm"],
            [[ROWS[i // 22][0], i % 22 + 1, x, -y, d] for i, (x, y, d) in enumerate(xyz)],
        )
    with (ROOT / "sourcing/devkit-drill.csv").open() as f:
        drill = list(csv.DictReader(f))
    with (ROOT / "electronics/population.csv").open() as f:
        carrier = [p for p in csv.DictReader(f) if p["part"] in dict(ROWS)]
    assert len(carrier) == len(drill) == 44
    errors = []
    for i, (a, b) in enumerate(zip(drill, carrier)):
        assert a["row"] == b["part"] and int(a["pin"]) == i % 22 + 1
        actual = (ORIGIN - float(a["dxf_y"]), float(a["dxf_x"]) - WIDTH / 2)
        board = (float(b["x_mm"]), float(b["y_mm"]))
        assert board == (PINS[i % 22], dict(ROWS)[a["row"]])
        assert float(a["hole_mm"]) == 1.016 and float(b["hole_mm"]) == 1
        errors.append(math.dist(actual, board))
    assert max(errors) < 1e-6
    return {
        "source": SOURCE,
        "sha256": DIGEST,
        "holes_compared": len(errors),
        "max_centre_error_mm": round(max(errors), 6),
        "board_x_min_mm": round(ORIGIN - LENGTH, 4),
        "board_x_max_mm": ORIGIN,
        "board_base_z_mm": round(BOARD_Z, 4),
        "board_top_z_mm": round(BOARD_TOP, 4),
        "header_stack_mm": round(STRIP + SOCKET, 4),
        "post_below_carrier_mm": round(TAIL - 1.6, 4),
        "devkit_nominal_radial_clearance_mm": round((1.016 - math.sqrt(2) * SQ) / 2, 4),
        "limits": "Nominal only. Check installed header, actual finish, tolerances and connector access.",
    }


def header_stack(a, slab):
    import cadquery as cq

    # Form the contact cavities before adding pins. Supplier spring and detent
    # internals are excluded. Socket tail section and cavity size are fit proxies.
    def pierced(h, size, depth=None):
        return (
            slab(55.88, 2.54, h)
            .faces(">Z")
            .workplane()
            .pushPoints([(x, 0) for x in PINS])
            .rect(size, size)
            .cutBlind(-(depth or h))
        )

    def contacts(size, height):
        pins = [slab(size, size, height).val().translate((x, 0, 0)) for x in PINS]
        return cq.Workplane("XY").add(cq.Compound.makeCompound(pins))

    socket = pierced(SOCKET, 1.02, 6.35)
    header = pierced(STRIP, 0.66)
    tails = contacts(0.48, TAIL)
    gold = contacts(SQ, PIN + STRIP + POST)
    for y in (-27, 27, -11.43, 11.43):
        plug = "Cable" if abs(y) == 27 else "DevKit"
        a.add("22 way", socket, (0, y, BASE), "nylon", "control")
        a.add("Socket tails", tails, (0, y, BASE - TAIL), "alloy", "control")
        a.add(plug + " strip", header, (0, y, SOCKET_TOP), "nylon", "control")
        a.add(plug + " pins", gold, (0, y, SOCKET_TOP - PIN), "gold", "control")
    holes = [(x - X_CENTRE, y) for _, y in ROWS for x in PINS]
    pcb = slab(LENGTH, WIDTH, 1.6, holes, dia=1.016, r=0.5)
    a.add("ESP32 S3 1U", pcb, (X_CENTRE, 0, BOARD_Z), "pcb", "control")
    a.add("WROOM shield", slab(19, 17, 3.4, r=0.35), (-18, 0, BOARD_TOP), "post", "control")
    for y in USB_Y:
        a.add("USB", slab(6.5, 8.2, 3, r=0.35), (32.2, y, BOARD_TOP), "post", "control")


if __name__ == "__main__":
    data = witness(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    save("devkit-fit.json", data)
    print(data)
