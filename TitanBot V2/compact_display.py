"""Shared installed coordinates for the WebGL chassis and Cycles gallery."""
from hashlib import sha256
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
FAB = ROOT / "fabrication/compact"
DISPLAY = OUT / "compact-display.json"


def read(name):
    return json.loads((OUT / (name + ".json")).read_bytes())


def stamp(path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def wheel_pose(name):
    station, part = name.split("/")
    side = 1 if station[1] == "L" else -1
    front = 1 if station[0] == "F" else -1
    hand = -side * front
    tag, number = part.replace("_"+station+"_", "_").rsplit("_", 1)
    i = int(number)-1
    key = ("FL/" if hand < 0 else "FR/") + tag + ("" if tag.startswith("Axle_") else "_1")
    # Inverse of compact_wheel.parts(). The right wheel changes handedness
    # by rotation about chassis Z. The screws keep a common clock angle.
    x, y, z = front*60.4, side*62, 15.1 if hand < 0 else 15.2
    angle = 0
    if tag == "Wheel_screw":
        a = math.radians(-72*i)
        x -= side*13.6*math.sin(a)
        z -= 13.6*(math.cos(a)-1)
    elif not tag.startswith("Axle_"):
        angle = math.radians(40*side*i)
    c, s = math.cos(angle), math.sin(angle)
    return [key, [round(v,12) for v in (side*c,-side*s,0,x, 0,0,side,y, -s,-c,0,z)]]


def layout():
    model, wheel, pcb = (read(k) for k in ("af-model","compact-wheels","compact-pcb"))
    deck, = [p for p in model["parts"] if p[0] == "AF01"]
    low, step = deck[5:7]
    high = [lo + scale*65535 for lo,scale in zip(low,step)]
    envelope = [*low[:2], *high[:2]]
    thickness = sum(l["thickness"] for l in pcb["layers"])
    if max(abs(a-b) for a,b in zip(envelope,pcb["outline"])) > .0001 or abs(high[2]-low[2]-thickness) > .0001:
        raise ValueError("AF01 envelope mismatch")
    holes = {(x,y,d) for x,y,d,k in pcb["holes"] if k=="pad"}
    if holes != {(p[1],p[2],p[4]) for p in model["pads"].values()}:
        raise ValueError("AF01 contact schedule does not match the PCB")
    instances = {p[0]:wheel_pose(p[0]) for p in model["parts"] if p[1]=="drive" and
                 not p[0].split("/")[1].startswith(("TT_","Encoder_"))}
    if len(instances)!=244 or any(k not in wheel["geometry"] for k,m in instances.values()):
        raise ValueError("Incomplete wheel set")
    if wheel["model"] != model["sha256"]:
        raise ValueError("Wheel and assembly revisions differ")
    cards = read("compact-cards")
    if cards["model"]!=model["sha256"]:
        raise ValueError("Daughterboard and chassis revisions differ")
    return dict(model=model["sha256"], pcb=pcb["sha256"], wheels=wheel["sha256"],
                cards=cards["sha256"], cardManifest=stamp(OUT/"compact-cards.json"),
                pcbManifest=stamp(OUT/"compact-pcb.json"), wheelManifest=stamp(OUT/"compact-wheels.json"),
                deckZ=round((low[2]+high[2])/2,5), instances=instances)


def verify():
    display = read("compact-display")
    if display != layout():
        raise ValueError("Update the installed transforms with compact_display.py")
    return display


def studio_revision():
    return dict(display=stamp(DISPLAY), renderer=stamp(ROOT/"studio/compact.py"),
                cards=read("compact-cards")["sha256"],
                surfaces=stamp(ROOT/"studio/installed.py"))


if __name__ == "__main__":
    DISPLAY.write_text(json.dumps(layout(), sort_keys=True, separators=(",",":"))+"\n",
                       encoding="utf-8", newline="\n")
