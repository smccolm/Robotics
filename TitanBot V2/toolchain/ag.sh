#!/bin/sh
set -eu
for v in S L; do
  name=AG$v
  src=electronics/ag/$v/$name
  dir=exports/cam/$name
  mkdir -p "$dir"
  python3 toolchain/fill_window.py "$src.kicad_pcb"
  kicad-cli sch export netlist --format kicadxml -o "results/$name.xml" "$src.kicad_sch"
  kicad-cli sch export pdf -o "exports/$name.pdf" "$src.kicad_sch"
  kicad-cli sch erc --exit-code-violations -o "results/$name-erc.txt" "$src.kicad_sch"
  kicad-cli pcb drc --schematic-parity --exit-code-violations -o "results/$name-drc.txt" "$src.kicad_pcb"
  kicad-cli pcb export gerbers --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,Edge.Cuts,F.Silkscreen --no-x2 -o "$dir/" "$src.kicad_pcb"
  kicad-cli pcb export drill --format excellon --drill-origin absolute -o "$dir/" "$src.kicad_pcb"
  kicad-cli pcb export pos --format csv --units mm --side front --smd-only -o "$dir/placement.csv" "$src.kicad_pcb"
done
