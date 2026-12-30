#!/bin/sh
set -eu
mkdir -p exports/cam/thermal
ngspice -b electronics/thermal/input.cir
P=electronics/thermal/Thermal
python3 - <<'PY'
import pcbnew
file = "electronics/thermal/Thermal.kicad_pcb"
pcb = pcbnew.LoadBoard(file)
pcbnew.ZONE_FILLER(pcb).Fill(pcb.Zones())
# Retain the original deterministic footprints, only import the filled polygons.
from pathlib import Path
import tempfile
with tempfile.TemporaryDirectory() as d:
    target = Path(d) / "filled.kicad_pcb"
    pcbnew.SaveBoard(str(target), pcb)
    generated = target.read_text()
    original = Path(file).read_text()
    def end(text, start):
        level=0
        for i in range(start,len(text)):
            level+=(text[i]=="(")-(text[i]==")")
            if level==0:
                return i+1
        raise ValueError("incomplete board")
    def zone(text):
        a=text.index("(zone(") if "(zone(" in text else text.index("(zone\n")
        return text[a:end(text,a)]
    raw=zone(original)
    updated=zone(generated)
    start=updated.index("(filled_polygon")
    replacement=raw.split("(filled_polygon")[0].rstrip()
    if "(filled_polygon" not in raw:
        replacement=replacement[:-1]
    Path(file).write_text(original.replace(raw,replacement+"\n"+updated[start:]))

PY
kicad-cli pcb drc --exit-code-violations -o results/thermal-drc.txt "$P.kicad_pcb"
kicad-cli sch erc --exit-code-violations -o results/thermal-erc.txt "$P.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o results/Thermal.xml "$P.kicad_sch"
kicad-cli sch export pdf -o exports/Thermal.pdf "$P.kicad_sch"
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,Edge.Cuts,F.Silkscreen --no-x2 -o exports/cam/thermal/ "$P.kicad_pcb"
kicad-cli pcb export drill --format excellon --drill-origin absolute -o exports/cam/thermal/ "$P.kicad_pcb"
kicad-cli pcb export svg --layers F.Cu,B.Cu,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet -o results/thermal-copper.svg "$P.kicad_pcb"
sed -i 's/[[:space:]]*$//' results/thermal-copper.svg
