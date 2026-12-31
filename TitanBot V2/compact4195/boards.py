"""Generate only the changed Compact 4195 boards. Keep the reference CAM immutable."""
from pathlib import Path
import sys, json, re, shutil
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
DEST = HERE/"boards"

def put(p, data):
    p.parent.mkdir(exist_ok=True, parents=True)
    p.write_text(data, encoding="utf-8", newline="\n")

def mounts(data):
    # Board origin at (180,115), Y up in installed coordinates.
    ref=next(l for l in data.splitlines() if l.startswith('(footprint "AF:M38"'))
    holes=[]
    for i,(x,y) in enumerate(BANK_HOLES,71):
        hole=ref.replace('"H1"',f'"H{i}"').replace("3.8","3.4").replace("M38","M34")
        holes.append(re.sub(r'\(at [^()]+\)',f'(at {180+x} {115-y})',hole,count=1))
    return data.replace(ref,ref+"\n"+"\n".join(holes))

BANK_HOLES=[(x,y) for x in (-18.5,18.5) for y in (-34.5,34.5)]

def derive():
    for key, source, core, replacement in (
            ("Deck","deck/Deck", "0.95","1.02"),
            ("AG01","ag/L/AGL","1.0048","1.0748"),
            ("Monitor","monitor/Monitor","1.44","1.51")):
        orig = ROOT/"electronics"/source
        for ext in ("pcb","sch","pro"):
            data = orig.with_suffix(".kicad_"+ext).read_text(encoding="utf8")
            if ext=="pcb":
                assert data.count("(thickness 0.07)")==2 and f"(thickness {core})" in data
                data = data.replace("(thickness 0.07)","(thickness 0.035)").replace(
                    f"(thickness {core})",f"(thickness {replacement})")
            if key=="Deck":
                if ext=="pcb":data=mounts(data)
                data = data.replace("Pololu 2849","Pololu 2850").replace("Encoder F","Axle F").replace("Encoder R","Axle R")
            if key=="AG01":
                data = data.replace("AGL  5V02","L[ ] S[ ]").replace("MCS04020D4022BE000","R1_SELECT").replace("MCS04020D1002BE100","R2_SELECT").replace("R2 10k","R2 L 10000 / S 9760")
                data = data.replace("AG01-L","AG01").replace("Logic 5.02 V","Mark fitted L or S").replace(
                    "R1 40200 ohm","R1 L 40200 / S 42200 ohm").replace("AGL","AG01")
            if key=="Monitor":
                data = data.replace("70 um finished","35 um finished")
                # Continuous masked pours between the three equipotential feet.
                # Keep each paste/mask aperture independent and the VBUS tap separate.
                if ext=="pcb":
                    for y,net,end in [(107,7,105.45),(97,4,98.55)]:
                        old=f"(segment(start 124.000 {y}.000)(end 125.800 {y}.000)(width 2.0)"
                        assert old in data
                        data=data.replace(old,f"(segment(start 124.76 {y})(end 124.76 {end})(width 2.96)")
                if ext=="pcb":
                    data=data.replace("exclude_from_bom exclude_from_pos_files)","exclude_from_bom exclude_from_pos_files board_only)")
                    def name(match):
                        net=match[2]
                        label={"ALERT":"unconnected-(U1-ALERT-Pad7)","NC":"unconnected-(U1-NC-Pad13)"}.get(net,"/"+net)
                        return f'(net {match[1]} "{label}")'
                    data=re.sub(r'\(net (\d+) "([^"]+)"\)',name,data)
            put(DEST/key/(key+".kicad_"+ext),data)
    for v in "LS":
        parts=(ROOT/f"electronics/ag/{v}/parts.csv").read_text()
        if v=="S":
            parts=parts.replace("MCS04020D1002BE100,DigiKey,https://www.digikey.com/en/products/detail/vishay/MCS04020D1002BE100/7347903",
                "ERA-2AEB9761X,DigiKey,https://www.digikey.ca/en/products/detail/panasonic-industry/ERA-2AEB9761X/2026143")
        put(DEST/f"AG01/{v}.csv",parts)

def narrow_return():
    # Retain the pillar and header datum. The old east edge (installed X=98)
    # catches the jaw servo ears during extraction. Leave X=94.5 maximum.
    source=ROOT/"electronics/return"
    dest=DEST/"Return"
    stack=(DEST/"Monitor/Monitor.kicad_pcb").read_text(encoding="utf8").splitlines()[:3]
    for ext in ("pcb","sch","pro"):
        f="Return.kicad_"+ext
        data=(source/f).read_text(encoding="utf8")
        if ext=="pcb":
            assert data.count("129.200")==7
            data=data.replace("129.200","127.100").replace("131.500 119.000","128.000 119.000")
            assert data.splitlines()[2].startswith("(setup")
            data="\n".join(stack+data.splitlines()[3:])+"\n"
        put(dest/f,data)

def generate():
    import sensors, pcb
    derive()
    narrow_return()
    for key in ["Axle","Hub"]:
        sensors.board(key)
    for key in ["Deck","Monitor","AG01","Axle","Hub","Return"]:
        for ext in ["sch","pcb"]:
            f=DEST/key/(key+".kicad_"+ext)
            put(f,f.read_text(encoding="utf8").replace('"AF:', '"TB:'))
        pcb.libraries(DEST/key,key)
        if key=="AG01":
            # Remove the instance angle from U1's library pads.
            path=DEST/key/"TB.pretty/U1.kicad_mod"
            put(path,re.sub(r'(\(at [-0-9.]+ [-0-9.]+) 180\)',r'\1)',path.read_text()))

if __name__=="__main__":
    generate()
