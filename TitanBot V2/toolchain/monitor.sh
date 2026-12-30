#!/bin/sh
set -eu
mkdir -p exports/cam/monitor
P=electronics/monitor/Monitor
kicad-cli pcb drc --exit-code-violations -o results/monitor-drc.txt "$P.kicad_pcb"
kicad-cli sch erc --exit-code-violations -o results/monitor-erc.txt "$P.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o results/Monitor.xml "$P.kicad_sch"
kicad-cli sch export pdf -o exports/Monitor.pdf "$P.kicad_sch"
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,Edge.Cuts,F.Silkscreen --no-x2 -o exports/cam/monitor/ "$P.kicad_pcb"
kicad-cli pcb export drill --format excellon --drill-origin absolute -o exports/cam/monitor/ "$P.kicad_pcb"
kicad-cli pcb export svg --layers F.Cu,B.Cu,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet -o results/monitor-copper.svg "$P.kicad_pcb"
