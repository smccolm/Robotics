#!/bin/sh
set -eu
mkdir -p exports/cam/permit
P=electronics/permit/Permit
kicad-cli pcb drc --exit-code-violations -o results/permit-drc.txt "$P.kicad_pcb"
kicad-cli sch erc --exit-code-violations -o results/permit-erc.txt "$P.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o results/Permit.xml "$P.kicad_sch"
kicad-cli sch export pdf -o exports/Permit.pdf "$P.kicad_sch"
kicad-cli pcb export gerbers --layers B.Cu,Edge.Cuts,F.Silkscreen --no-x2 -o exports/cam/permit/ "$P.kicad_pcb"
kicad-cli pcb export drill --format excellon --drill-origin absolute -o exports/cam/permit/ "$P.kicad_pcb"
kicad-cli pcb export svg --layers B.Cu,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet -o results/permit-copper.svg "$P.kicad_pcb"
