#!/bin/sh
set -eu
P=electronics/window/Window
python3 toolchain/fill_window.py
kicad-cli pcb drc --schematic-parity --exit-code-violations -o results/window-drc.txt "$P.kicad_pcb"
mkdir -p exports/cam/window
kicad-cli pcb export gerbers --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,Edge.Cuts,F.Silkscreen --no-x2 -o exports/cam/window/ "$P.kicad_pcb"
kicad-cli pcb export drill --format excellon --drill-origin absolute -o exports/cam/window/ "$P.kicad_pcb"
kicad-cli pcb export svg --layers F.Cu,B.Cu,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet -o results/window-copper.svg "$P.kicad_pcb"
sed -i 's/[[:space:]]*$//' results/window-copper.svg
