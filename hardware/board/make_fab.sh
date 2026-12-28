#!/bin/bash
# Export the factory files from nfc-card.kicad_pcb into one zip: fab/zbotic-gerbers.zip
set -e; cd "$(dirname "$0")/.."; T=$(mktemp -d); mkdir -p ../fab; O=$(realpath ../fab)/zbotic-gerbers.zip
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts --precision 6 --no-netlist -o $T/ nfc-card.kicad_pcb >/dev/null 2>&1
kicad-cli pcb export drill --format excellon --excellon-units mm --drill-origin absolute -o $T/ nfc-card.kicad_pcb >/dev/null 2>&1
rm -f $T/*.gbrjob; mv $T/nfc-card.drl $T/nfc-card-PTH.drl; rm -f "$O"; (cd $T; zip -qX "$O" *); rm -r $T; ls -l "$O"
