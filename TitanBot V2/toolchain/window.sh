#!/bin/sh
set -eu
P=electronics/window/Window.kicad_sch
kicad-cli sch erc --exit-code-violations -o results/window-erc.txt "$P"
kicad-cli sch export netlist --format kicadxml -o results/Window.xml "$P"
kicad-cli sch export pdf -o exports/Window.pdf "$P"
ngspice -b electronics/window/window.cir
