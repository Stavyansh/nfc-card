#!/bin/bash
# Export the factory files from nfc-card.kicad_pcb into fab/rev-a: one zip per board maker (same data; LionCircuits wants .GTL/.GKO/.DRD names, Zbotic gets KiCad's own names).
set -e; cd "$(dirname "$0")/.."; T=$(mktemp -d); O=../fab/rev-a; mkdir -p $O
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts --precision 6 --no-netlist -o $T/ nfc-card.kicad_pcb >/dev/null 2>&1
kicad-cli pcb export drill --format excellon --excellon-units mm --drill-origin absolute -o $T/ nfc-card.kicad_pcb >/dev/null 2>&1
cd $T; mkdir z; for f in nfc-card-*.g[tbm]*; do case $f in *.gbrjob) ;; *) cp $f z/;; esac; done; cp nfc-card.drl z/nfc-card-PTH.drl
for p in F_Cu.gtl:GTL B_Cu.gbl:GBL F_Mask.gts:GTS B_Mask.gbs:GBS F_Silkscreen.gto:GTO B_Silkscreen.gbo:GBO Edge_Cuts.gm1:GKO; do mv nfc-card-${p%%:*} nfc-card.${p##*:}; done
G="nfc-card.GTL nfc-card.GBL nfc-card.GTS nfc-card.GBS nfc-card.GTO nfc-card.GBO nfc-card.GKO"; cd - >/dev/null; O=$(realpath $O); rm -f $O/nfc-card-rev-a-*.zip; cd $T
(cd z; zip -qX $O/nfc-card-rev-a-zbotic-v2.zip *); mv nfc-card.drl nfc-card.DRD; zip -qX $O/nfc-card-rev-a-lioncircuits.zip $G nfc-card.DRD; rm -r $T; ls -l $O
