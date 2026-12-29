#!/bin/sh
set -eu
mkdir -p exports/cam/encoder
P=electronics/encoder/Encoder
kicad-cli pcb drc --exit-code-violations -o results/encoder-drc.txt "$P.kicad_pcb"
kicad-cli sch erc --exit-code-violations -o results/encoder-erc.txt "$P.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o results/Encoder.xml "$P.kicad_sch"
kicad-cli sch export pdf -o exports/Encoder.pdf "$P.kicad_sch"
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,Edge.Cuts,F.Silkscreen --no-x2 -o exports/cam/encoder/ "$P.kicad_pcb"
kicad-cli pcb export drill --format excellon --drill-origin absolute -o exports/cam/encoder/ "$P.kicad_pcb"
kicad-cli pcb export svg --layers F.Cu,B.Cu,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet -o results/encoder-copper.svg "$P.kicad_pcb"
