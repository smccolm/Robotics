#!/bin/sh
set -eu
for pcb in Power Logic Drive Sonar; do
    src="electronics/distribution/$pcb.kicad_pcb"
    kicad-cli pcb drc --exit-code-violations --severity-error -o "results/$pcb-drc.txt" "$src"
done
