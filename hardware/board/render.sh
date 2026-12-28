#!/bin/bash
# Best-looking pictures of the card, front and back, made with KiCad's own raytracer.
#   board/render.sh [mask colour] [print colour] [output folder] [width]
#   blue + white (final, default):  board/render.sh
#   other colours, for example black: board/render.sh 0C0C0E DCDCDC
# Uses its own settings in render-config/, so the 3D viewer's settings are never touched. The board file is only read.
# Colours look lighter once lit, so give them a little darker than you want them.
set -e
here=$(cd "$(dirname "$0")" && pwd); mask=${1:-05173C}; silk=${2:-DCDCDC}; out=${3:-$here/../../images}; w=${4:-2400}
mkdir -p "$out"; t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; cp -r "$here/render-config" "$t/cfg"
python3 - "$here/../nfc-card.kicad_pcb" "$t/card.kicad_pcb" "$mask" "$silk" 2>/dev/null <<'P'
import pcbnew as K,re,sys
src,dst,mask,silk=sys.argv[1:]; b=K.LoadBoard(src)
for f in b.GetFootprints():
    if f.GetReference()=='C3': f.Models().clear()      # C3 stays empty on the real card
K.SaveBoard(dst,b,True); s=open(dst).read()
for kind,col in(('Solder Mask','#'+mask+'D8'),('Silk Screen','#'+silk+'FF')):
    s,n=re.subn(r'(\(type "(?:Top|Bottom) '+kind+r'"\)\s*\(color ")[^"]*"',r'\g<1>'+col+'"',s); assert n==2,kind
open(dst,'w').write(s)
P
shot(){ KICAD_CONFIG_HOME="$t/cfg" kicad-cli pcb render --use-board-stackup-colors --background opaque --perspective --quality user --side $1 --rotate "$2" --zoom 1.15 \
  --light-side 0.7 --light-side-elevation 22 --light-top 0.12 --light-bottom 0.12 --light-camera 0.12 -w $w -h $((w*11/16)) -o "$out/$3.png" "$t/card.kicad_pcb" >"$t/$3.log" 2>&1 || { cat "$t/$3.log"; exit 1; }; }
shot top -28,0,10 front & a=$!; shot bottom -28,0,-10 back & b=$!; wait $a; wait $b
echo "$out/front.png  $out/back.png"
