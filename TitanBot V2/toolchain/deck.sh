#!/bin/sh
set -eu
D=electronics/deck/Deck
python3 toolchain/fill_window.py "$D.kicad_pcb"
kicad-cli sch export netlist --format kicadxml -o results/Deck.xml "$D.kicad_sch"
kicad-cli sch export pdf -o exports/Deck.pdf "$D.kicad_sch"
kicad-cli sch erc -o results/af-erc.txt "$D.kicad_sch"
kicad-cli pcb drc --schematic-parity --exit-code-violations -o results/af-drc.txt "$D.kicad_pcb"
kicad-cli sch erc --exit-code-violations -o results/af-erc.txt "$D.kicad_sch"
