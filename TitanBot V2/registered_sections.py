"""Local sections from the issued N STEP parts in millimetres."""

from hashlib import sha256
import json
import cadquery as cq
from design import ROOT, save
import mecanum as g
from wheel_register import FOLDER, INDEX
from mecanum_cad import O, Y, Z


def sections(rolling=False):
    files = {}

    def load(name):
        file = (ROOT/'fabrication/rolling' if rolling else FOLDER) / (name + '.step')
        files[file.name] = sha256(file.read_bytes()).hexdigest()
        return cq.importers.importStep(str(file)).val()

    hashes = {}

    def export(name, pieces):
        mesh = {}
        for label, (shape, datum, limits) in pieces.items():
            clip = cq.Solid.makeBox(*limits[:3], limits[3:])
            cut = shape.intersect(clip)
            assert cut.isValid() and cut.Volume() > 0.01, label
            vertices, faces = cut.tessellate(0.006, 0.075)
            mesh[label] = dict(
                v=[
                    [round(p.z, 6), round(p.x, 6), round(p.y - datum, 6)]
                    for p in vertices
                ],
                f=faces,
            )
        data = json.dumps(mesh, separators=(",", ":")).encode()
        (ROOT / ".cache").mkdir(exist_ok=True)
        (ROOT / ".cache" / (name + ".json")).write_bytes(data)
        hashes[name] = sha256(data).hexdigest()
        print(name, len(data), flush=True)

    if rolling:
        from rolling_cad import bearing,B
        parts={tag: load(tag+"-FL-RR").translate((0,-24.8,0)).rotate(O,Y,45) for tag in ("O01","O02")}
        parts.update({tag:load(tag) for tag in ("O03","O04","O05")})
        for i in (-1,1):
            parts["B74 "+str(i)]=bearing().val().translate((0,0,i*B))
        export("bearingO",{tag:(p,0,(5.8,10.65,36.4,0,-5.25,-18.2)) for tag,p in parts.items()})
        save("rolling-sections.json",dict(inputs=files,sections=hashes))
        return

    rims = {key: load(key + "-FL-RR") for key in ("N01", "N02")}
    # Tangential cut at radius 16.90 through the 3 mm key. A radial cut
    # along the key would hide its flanks and the indexing pocket.
    # The lower one bisects a screw and includes both bearing lands.
    a = {}
    for tag, rim in rims.items():
        a[tag + " key"] = (
            rim.rotate(O, Z, 90 - INDEX).translate((16.9, 0, 0)),
            -5.55,
            (1.4, 8.8, 26, 0, -4.4, -13),
        )
        a[tag + " screw"] = (rim, 21.5, (6, 9.2, 26, 0, 10.7, -13))
    a["L08 screw"] = (
        load("L08-screw").translate((0, g.POST, 0)),
        21.5,
        (6, 9.2, 26, 0, 10.7, -13),
    )
    export("registerN", a)
    # Undo the 45 degree tilt before cutting the journal on its axis.
    parts = {
        tag: rim.translate((0, -24.8, 0)).rotate(O, Y, 45) for tag, rim in rims.items()
    }
    parts.update(N03=load("N03-axle"), L07=load("L07-roller"))
    export(
        "journalN",
        {tag: (p, 0, (5.8, 10.65, 36.4, 0, -5.25, -18.2)) for tag, p in parts.items()},
    )
    save("keyed-sections.json", dict(inputs=files, sections=hashes))


if __name__ == "__main__":
    import sys
    sections('--rolling' in sys.argv)
