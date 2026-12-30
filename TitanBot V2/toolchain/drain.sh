#!/bin/sh
# Run inside the same pinned KiCad container used for U01.
set -eu
P=electronics/drain/Drain
kicad-cli sch erc --exit-code-violations -o results/drain-erc.txt "$P.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o results/Drain.xml "$P.kicad_sch"
kicad-cli sch export pdf -o exports/Drain.pdf "$P.kicad_sch"
python3 toolchain/fill_window.py "$P.kicad_pcb"
kicad-cli pcb drc --schematic-parity --exit-code-violations -o results/drain-drc.txt "$P.kicad_pcb"
D=exports/cam/drain
mkdir -p "$D"
kicad-cli pcb export gerbers --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,Edge.Cuts,F.Silkscreen --no-x2 -o "$D/" "$P.kicad_pcb"
kicad-cli pcb export drill --format excellon --drill-origin absolute -o "$D/" "$P.kicad_pcb"
kicad-cli pcb export svg --layers F.Cu,B.Cu,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet -o results/drain-copper.svg "$P.kicad_pcb"
sed -i 's/[[:space:]]*$//' results/drain-copper.svg
