"""Write the two custom footprints. Antenna origin = card's top-left corner, millimetres."""
import math,pathlib,json
D=pathlib.Path(__file__).resolve().parent.parent/'nfc-card.pretty'; D.mkdir(exist_ok=True)
W,H=85.6,54.0; TW,P=.7,1.2; X0=41.3; IN=48.55
def ring(i):
    """polyline items of turn i, clockwise from the bottom gap: ('L',p,q) or ('A',p,mid,q)"""
    a=.9+P*i; x1,y1=W-a,H-a; r=max(2.6-.5*i,.6); k=17.4+P*math.sqrt(2)*i; xs=X0+.8*i; xe=xs+2.0; s=math.sqrt(.5)
    c=lambda cx,cy,t:(cx+r*math.cos(t),cy+r*math.sin(t))
    it=[('L',(xs,y1),(a+r,y1)),('A',(a+r,y1),c(a+r,y1-r,3*math.pi/4),(a,y1-r)),('L',(a,y1-r),(a,k-a)),('L',(a,k-a),(k-a,a)),('L',(k-a,a),(x1-r,a)),
        ('A',(x1-r,a),c(x1-r,a+r,-math.pi/4),(x1,a+r)),('L',(x1,a+r),(x1,y1-r)),('A',(x1,y1-r),c(x1-r,y1-r,math.pi/4),(x1-r,y1)),('L',(x1-r,y1),(xe,y1))]
    d=P if i<3 else y1-IN; it.append(('L',(xe,y1),(xe-d,y1-d))); return it
items=[q for i in range(4) for q in ring(i)]; end=items[-1][2]; start=(X0,H-.9); jin=(end[0]-1.6,IN)
def pts(n=8):
    o=[]
    for q in items:
        if q[0]=='L': o+= [q[1],q[2]]
        else:
            (x0,y0),(xm,ym),(x2,y2)=q[1:]; A=2*(x0*(ym-y2)+xm*(y2-y0)+x2*(y0-ym)); s0,s1,s2=x0*x0+y0*y0,xm*xm+ym*ym,x2*x2+y2*y2
            cx=(s0*(ym-y2)+s1*(y2-y0)+s2*(y0-ym))/A; cy=(s0*(x2-xm)+s1*(x0-x2)+s2*(xm-x0))/A; r=math.hypot(x0-cx,y0-cy); t0=math.atan2(y0-cy,x0-cx); t2=math.atan2(y2-cy,x2-cx); d=(t2-t0+math.pi)%(2*math.pi)-math.pi
            o+=[(cx+r*math.cos(t0+d*j/n),cy+r*math.sin(t0+d*j/n)) for j in range(n+1)]
    u=[o[0]]
    for p in o[1:]:
        if math.dist(p,u[-1])>1e-6: u.append(p)
    return u
f=lambda p:f'{p[0]:.4f} {p[1]:.4f}'
def head(n,desc,attr,ref,rl='F.SilkS'): return f'''(footprint "{n}"
	(version 20260206)
	(generator "make_footprints")
	(layer "F.Cu")
	(descr "{desc}")
	(property "Reference" "REF**" (at {ref} 0) (layer "{rl}") (hide yes) (effects (font (size 1 1) (thickness 0.15))))
	(property "Value" "{n}" (at {ref} 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))
	(attr {attr})
'''
def line(p,q,l,w=TW): return f'	(fp_line (start {f(p)}) (end {f(q)}) (stroke (width {w}) (type solid)) (layer "{l}"))\n'
if __name__=='__main__':
    o=head('NFC_Antenna_4T','13.56 MHz loop, 4 turns, 0.7 mm track, 0.5 mm gap, one corner cut for a key-ring hole. Pad 2 inner end. Pad 1 outer end; join its two holes with a track on the back.','smd exclude_from_pos_files','43 27','F.Fab')
    o+='	(net_tie_pad_groups "1, 2")\n'
    for q in items: o+=line(q[1],q[2],'F.Cu') if q[0]=='L' else f'	(fp_arc (start {f(q[1])}) (mid {f(q[2])}) (end {f(q[3])}) (stroke (width {TW}) (type solid)) (layer "F.Cu"))\n'
    for n,p in(('2',end),('1',start),('1',jin)): o+=f'	(pad "{n}" thru_hole circle (at {f(p)}) (size 0.8 0.8) (drill 0.4) (layers "*.Cu") (remove_unused_layers no))\n'
    (D/'NFC_Antenna_4T.kicad_mod').write_text(o+')\n')
    o=head('SWD_Pads_1x04_P2.54mm','Four bare pads for programming: VDD, SWDIO, GND, SWCLK','smd exclude_from_pos_files','3.81 -2')
    for i in range(4): o+=f'	(pad "{i+1}" smd circle (at {2.54*i:.2f} 0) (size 1.8 1.8) (layers "F.Cu" "F.Mask"))\n'
    o+='	(fp_rect (start -1.15 -1.15) (end 8.77 1.15) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))\n'
    (D/'SWD_Pads_1x04_P2.54mm.kicad_mod').write_text(o+')\n')
    import pcbnew as K   # STOCK KiCad footprints, with their outline marks moved from the visible legend to the assembly layer
    for lib,n in(('Package_SO','SO-8_3.9x4.9mm_P1.27mm'),('Package_SO','TSSOP-20_4.4x6.5mm_P0.65mm'),('LED_SMD','LED_0805_2012Metric_Pad1.15x1.40mm_HandSolder'),('Resistor_SMD','R_0603_1608Metric_Pad0.98x0.95mm_HandSolder'),('Capacitor_SMD','C_0603_1608Metric_Pad1.08x0.95mm_HandSolder')):
        fp=K.FootprintLoad(f'/usr/share/kicad/footprints/{lib}.pretty',n)
        for it in fp.GraphicalItems():
            if it.GetLayer()==K.F_SilkS: it.SetLayer(K.F_Fab)
        for fd in fp.GetFields(): fd.SetVisible(False); fd.SetLayer(K.F_Fab)
        K.FootprintSave(str(D),fp)
    p=pts(); L=sum(math.dist(a,b) for a,b in zip(p,p[1:])); json.dump(p,open(pathlib.Path(__file__).parent/'coil.json','w'))
    print('inner end',end,'outer end',start,'jumper lands',jin,'| track length %.0f mm, resistance %.2f ohm'%(L,1.72e-5*L/(TW*.035)))

# Key-ring hole: bare-metal ring 1 mm wide, 0.5 mm from the hole, with ten 0.5 mm plated holes.
# The 0.6 mm gap, in the same place on both sides, keeps the ring from being a closed loop next to the antenna.
def key_ring(ri=2.5,ro=3.5,gap=.6,n=10,dr=.5,m=72):
    g0=-.75*math.pi; rm=(ri+ro)/2; P=[]
    for r,rev in((ro,0),(ri,1)):
        h=math.asin(gap/2/r); a=[g0+h+(2*math.pi-2*h)*i/m for i in range(m+1)]; P+=[(r*math.cos(v),r*math.sin(v)) for v in(a[::-1] if rev else a)]
    ax,ay=rm*math.cos(g0+math.pi/n),rm*math.sin(g0+math.pi/n); poly=' '.join(f'(xy {x-ax:.4f} {y-ay:.4f})' for x,y in P)
    o='(footprint "KeyRing_Hole"\n\t(version 20260206)\n\t(generator "make_footprints")\n\t(layer "F.Cu")\n\t(descr "Bare-metal ring with small plated holes, for a 4 mm key-ring hole cut in the board outline")\n\t(attr exclude_from_pos_files exclude_from_bom board_only allow_soldermask_bridges)\n'
    o+='\t(property "Reference" "H" (at 0 -4.5 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))\n\t(property "Value" "KeyRing_Hole" (at 0 4.5 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))\n'
    for s in 'FB': o+=f'\t(pad "1" smd custom (at {ax:.4f} {ay:.4f}) (size 0.8 0.8) (layers "{s}.Cu" "{s}.Mask") (solder_mask_margin 0) (options (clearance outline) (anchor circle)) (primitives (gr_poly (pts {poly}) (width 0) (fill yes))))\n'
    for i in range(n): v=g0+math.pi/n+2*math.pi*i/n; o+=f'\t(pad "1" thru_hole circle (at {rm*math.cos(v):.4f} {rm*math.sin(v):.4f}) (size 0.9 0.9) (drill {dr}) (layers "*.Cu" "*.Mask") (remove_unused_layers no) (solder_mask_margin 0))\n'
    return o+')\n'
if __name__=='__main__': (D/'KeyRing_Hole.kicad_mod').write_text(key_ring())
