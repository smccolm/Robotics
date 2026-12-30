#!/bin/sh
# Run at the V2 root. No physical device or network access.
set -eu
mkdir -p exports/cam
kicad-cli version
kicad-cli pcb drc --exit-code-violations -o results/drc.txt electronics/Titan.kicad_pcb
kicad-cli sch erc --exit-code-violations -o results/erc.txt electronics/Titan.kicad_sch
kicad-cli sch export netlist --format kicadxml -o results/Titan.xml electronics/Titan.kicad_sch
kicad-cli sch export pdf -o exports/Carrier.pdf electronics/Titan.kicad_sch
kicad-cli pcb export gerbers --layers B.Cu,Edge.Cuts,F.Silkscreen --no-x2 -o exports/cam/ electronics/Titan.kicad_pcb
kicad-cli pcb export drill --format excellon --drill-origin absolute -o exports/cam/ electronics/Titan.kicad_pcb
kicad-cli pcb export svg --layers B.Cu,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet -o results/copper.svg electronics/Titan.kicad_pcb
sh toolchain/distribution.sh
sh toolchain/permit.sh
sh toolchain/encoder.sh
sh toolchain/monitor.sh
sh toolchain/window.sh
sh toolchain/bleed.sh
sh toolchain/drain.sh
sh toolchain/loop.sh
sh toolchain/edge.sh
ngspice -b electronics/edge/edge.cir
sh toolchain/return.sh
ngspice -b electronics/loop/loop.cir
ngspice -b electronics/drain/drain.cir
ngspice -b electronics/bleed/bleed.cir
sh toolchain/thermal.sh
sh toolchain/thermal.sh paired
ngspice -b electronics/response/pulse.cir
ngspice -b electronics/encoder/encoder.cir
ngspice -b electronics/unbuffered.cir
ngspice -b electronics/buffered.cir
for mode in pack fast slow low; do
    ngspice -b "electronics/vm-$mode.cir"
done
