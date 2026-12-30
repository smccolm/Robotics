#!/bin/sh
set -eu
mkdir -p exports/cam/return
P=electronics/return/Return
kicad-cli pcb drc --schematic-parity --exit-code-violations -o results/return-drc.txt "$P.kicad_pcb"
kicad-cli sch erc --exit-code-violations -o results/return-erc.txt "$P.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o results/Return.xml "$P.kicad_sch"
kicad-cli sch export pdf -o exports/Return.pdf "$P.kicad_sch"
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,Edge.Cuts,F.Silkscreen --no-x2 -o exports/cam/return/ "$P.kicad_pcb"
kicad-cli pcb export drill --format excellon --drill-origin absolute -o exports/cam/return/ "$P.kicad_pcb"
kicad-cli pcb export svg --layers B.Cu,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet -o results/return-copper.svg "$P.kicad_pcb"
sed -i 's/[[:space:]]*$//' results/return-copper.svg
