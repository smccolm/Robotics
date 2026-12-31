#!/bin/sh
set -eu
src=electronics/ak/AK
dir=exports/cam/AK
mkdir -p "$dir"
kicad-cli sch export netlist --format kicadxml -o results/AK.xml "$src.kicad_sch"
kicad-cli sch export pdf -o exports/AK.pdf "$src.kicad_sch"
kicad-cli sch erc --exit-code-violations -o results/AK-erc.txt "$src.kicad_sch"
kicad-cli pcb drc --schematic-parity --exit-code-violations -o results/AK-drc.txt "$src.kicad_pcb"
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,Edge.Cuts,F.Silkscreen,B.Silkscreen --no-x2 -o "$dir/" "$src.kicad_pcb"
kicad-cli pcb export drill --format excellon --drill-origin absolute -o "$dir/" "$src.kicad_pcb"
kicad-cli pcb export pos --format csv --units mm --side front --smd-only -o "$dir/placement.csv" "$src.kicad_pcb"
