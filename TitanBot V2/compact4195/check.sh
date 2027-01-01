#!/bin/sh
set -eu
cd compact4195
if [ "$#" -eq 0 ]; then set -- Axle Hub Monitor AG01 Deck Return Edge Paired; fi
for name in "$@" ; do
    prefix=boards/$name/$name
    dir=cam/$name
    mkdir -p "$dir" checks
    if [ "$name" = Deck ] || [ "$name" = Paired ]; then
        python3 ../toolchain/fill_window.py "$prefix.kicad_pcb"
    fi
    kicad-cli sch erc --exit-code-violations -o "checks/$name-erc.txt" "$prefix.kicad_sch"
    kicad-cli pcb drc --exit-code-violations --schematic-parity -o "checks/$name-drc.txt" "$prefix.kicad_pcb"
    layers=F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,Edge.Cuts,F.Silkscreen
    case $name in Deck|AG01|Edge) layers=$layers,In1.Cu,In2.Cu,B.Silkscreen ;; esac
    kicad-cli pcb export gerbers --layers "$layers" --no-x2 -o "$dir/" "$prefix.kicad_pcb"
    kicad-cli pcb export drill --format excellon --drill-origin absolute -o "$dir/" "$prefix.kicad_pcb"
    kicad-cli pcb export pos --format csv --units mm --side front --smd-only -o "boards/$name/placement.csv" "$prefix.kicad_pcb"
done
