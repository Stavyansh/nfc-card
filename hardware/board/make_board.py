"""Stage 1: outline, hole, keep-outs, parts, antenna feed, silkscreen. Stage 2 (after routing): python3 board/make_board.py texture IN OUT"""
import pcbnew as K, json, math, subprocess, re, sys, pathlib, random
R=pathlib.Path(__file__).resolve().parent; HW=R.parent; ART=json.load(open(R/'art.json')); OX,OY=60,60
mm=K.FromMM; V=lambda x,y:K.VECTOR2I(mm(OX+x),mm(OY+y))
W,H=85.6,54.0; HX=HY=5.5; HR=2.0; RC=3.2
STARS=[tuple(p) for p in ART['stars']]; LINKS=ART['links']; DR=2.7
S1=(46.2,30.8,7.0,12.2); S2=(56.6,35.2,10.0,13.2)
PLACE=dict(AE1=(0,0,0),U1=(46.2,29.2,90),U2=(56.6,34.2,90),C1=(46.2,34.9,180),C2=(56.6,29.5,0),C3=(41.6,40,270),C4=(53.9,39.9,180),R1=(44.6,40,90),R2=(46.4,40,90),R3=(48.2,40,90),R4=(50.0,40,90),J1=(18.86,45.2,0),R5=(44.5,45.2,90),R6=(47.1,45.2,90)); BACK=('J1','R5','R6')
for i,(x,y) in enumerate(STARS): PLACE[f'D{i+1}']=(x,y,0 if i<2 else 180)
def sx(s):
    st=[[]]
    for t in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',s):
        if t=='(': st.append([])
        elif t==')': q=st.pop(); st[-1].append(q)
        else: st[-1].append(t[1:-1] if t[0]=='"' else t)
    return st[0][0]
g=lambda n,k:next((q for q in n if isinstance(q,list) and q[0]==k),None)
al=lambda n,k:[q for q in n if isinstance(q,list) and q[0]==k]
def shape(b,l,kind,w=0,fill=False,**k):
    s=K.PCB_SHAPE(b,kind); s.SetLayer(l); s.SetWidth(mm(w)); s.SetFilled(fill)
    if 'c' in k: s.SetCenter(V(*k['c'])); s.SetEnd(V(k['c'][0]+k['r'],k['c'][1]))
    if 'p' in k: s.SetStart(V(*k['p'])); s.SetEnd(V(*k['q']))
    if 'm' in k: s.SetArcGeometry(V(*k['p']),V(*k['m']),V(*k['q']))
    b.Add(s); return s
def pset(pts):
    s=K.SHAPE_POLY_SET(); s.NewOutline()
    for p in pts: v=V(*p); s.Append(v.x,v.y)
    return s
def addpoly(b,l,ps,net=None):
    ps.Fracture()
    for i in range(ps.OutlineCount()):
        o=K.SHAPE_POLY_SET(); o.AddOutline(ps.Outline(i)); s=K.PCB_SHAPE(b,K.SHAPE_T_POLY); s.SetLayer(l); s.SetWidth(0); s.SetFilled(True); s.SetPolyShape(o); b.Add(s)
    return ps.OutlineCount()
def track(b,net,l,w,*pts):
    for p,q in zip(pts,pts[1:]):
        t=K.PCB_TRACK(b); t.SetStart(V(*p)); t.SetEnd(V(*q)); t.SetLayer(l); t.SetWidth(mm(w)); t.SetNet(net); b.Add(t)
def seg(p,q,w):
    d=math.dist(p,q); n=(-(q[1]-p[1])/d*w/2,(q[0]-p[0])/d*w/2); e=((q[0]-p[0])/d*w/2,(q[1]-p[1])/d*w/2)
    return pset([(p[0]-e[0]+n[0],p[1]-e[1]+n[1]),(q[0]+e[0]+n[0],q[1]+e[1]+n[1]),(q[0]+e[0]-n[0],q[1]+e[1]-n[1]),(p[0]-e[0]-n[0],p[1]-e[1]-n[1])])
dia=lambda x,y,r:pset([(x,y-r),(x+r,y),(x,y+r),(x-r,y)])
def trail():
    for u,v in LINKS:
        a,b_=STARS[u],STARS[v]; L=math.dist(a,b_); gap=3.5; f=L-2*gap; n=max(0,round(f/1.7)); T=[L/2] if n==0 else [gap+f*i/n for i in range(n+1)]
        for t in T: yield a[0]+(b_[0]-a[0])*t/L,a[1]+(b_[1]-a[1])*t/L
def glint(x,y,q): e=.16*q; return [(x,y-q),(x+e,y-e),(x+q,y),(x+e,y+e),(x,y+q),(x-e,y+e),(x-q,y),(x-e,y-e)]
METAL=[glint(52.0,9.6,1.6),glint(78.8,15.2,1.0),glint(9.8,21.2,1.3),glint(59.0,6.2,.9),[(61.2,10.6),(54.0,14.3),(60.8,11.1)]]
def key_ring(b):
    """bare-metal ring round the key-ring hole with ten small plated holes. The 0.6 mm gap keeps it from being a closed loop next to the antenna."""
    f=K.FootprintLoad(str(HW/'nfc-card.pretty'),'KeyRing_Hole'); f.SetFPID(K.LIB_ID('nfc-card','KeyRing_Hole')); f.SetReference('H1'); f.SetPosition(V(HX,HY)); b.Add(f)
    for x in f.GetFields(): x.SetVisible(False)
def metal(P):
    """bare-metal star with its points kept at least 0.16 mm wide, so no thin slivers of copper"""
    s=pset(P); s.Inflate(-mm(.08),K.CORNER_STRATEGY_CHAMFER_ALL_CORNERS,mm(.01)); s.Inflate(mm(.08),K.CORNER_STRATEGY_CHAMFER_ALL_CORNERS,mm(.01))
    if len(P)==8: c=(P[0][0],P[2][1]); ends=[(P[i],c) for i in(0,2,4,6)]
    else: ends=[(P[1],((P[0][0]+P[2][0])/2,(P[0][1]+P[2][1])/2))]
    for (x,y),(u,v) in ends: d=math.dist((x,y),(u,v)); s.BooleanAdd(seg((x+(u-x)*.08/d,y+(v-y)*.08/d),(u,v),.16))
    s.Simplify(); return s
def slab(c): x,y,w,h=c; s=1.2; a,b_,t,u=x-w/2,x+w/2,y-h/2,y+h/2; return [(a,t),(b_,t-1),(b_+s,t),(b_+s,u-.8),(b_,u+.6),(a,u-.2)]
def silk(b):
    n=ART['cell']; S=K.SHAPE_POLY_SET()
    for r,row in enumerate(ART['bits']):
        if 39<=r<=41: row=row[:138]+'000'+row[141:]   # plus sign in the sky, removed by the user in KiCad 2026-12-28
        for m in re.finditer('1+',row): S.BooleanAdd(pset([(m.start()*n,r*n),(m.end()*n,r*n),(m.end()*n,(r+1)*n),(m.start()*n,(r+1)*n)])) if False else S.Append(pset([(m.start()*n,r*n),(m.end()*n,r*n),(m.end()*n,(r+1)*n),(m.start()*n,(r+1)*n)]))
    S.Simplify(); lit=lambda x,y: ART['bits'][int(y/n)][int(x/n)]=='1'
    moon=lambda x,y: math.hypot(x-74*n,y-64*n)<(41-1)*n and x<44
    dark,light=K.SHAPE_POLY_SET(),K.SHAPE_POLY_SET()
    for c in(S1,S2):
        P=slab(c); dark.Append(pset(P))
        for p,q in zip(P,P[1:]+P[:1]): light.Append(seg(p,q,.3))
        light.Append(seg(P[1],P[4],.3))
    dark.Append(pset([(40.4,37.8),(51.5,37.8),(51.5,42.2),(40.4,42.2)]))
    dark.Simplify(); S.BooleanSubtract(dark); light.Simplify(); S.BooleanAdd(light)
    d2,l2=K.SHAPE_POLY_SET(),K.SHAPE_POLY_SET()
    for x,y in trail(): (d2 if moon(x,y) else l2).Append(dia(x,y,.5 if moon(x,y) else .45))
    for x,y in STARS: d2.Append(dia(x,y,DR+.35)); q=dia(x,y,DR+.12); q.BooleanSubtract(dia(x,y,DR-.23)); l2.Append(q)
    d2.Simplify(); l2.Simplify(); S.BooleanSubtract(d2); S.BooleanAdd(l2)
    for cs in ART['letters']:
        for c in cs: pass
        cs=sorted(cs,key=lambda c:-abs(sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(c,c[1:]+c[:1])))); big=sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(cs[0],cs[0][1:]+cs[0][:1])); L=K.SHAPE_POLY_SET()
        for c in cs:
            a=sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(c,c[1:]+c[:1])); (L.BooleanAdd if a*big>0 else L.BooleanSubtract)(pset(c))
        S.BooleanAdd(L)
    cut=K.SHAPE_POLY_SET()
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(K.F_Mask): p.TransformShapeToPolygon(cut,K.F_Cu,mm(.16),mm(.01),K.ERROR_OUTSIDE)
    for P in METAL: q=metal(P); q.Inflate(mm(.16),K.CORNER_STRATEGY_CHAMFER_ALL_CORNERS,mm(.01)); cut.Append(q)
    cut.Simplify(); S.BooleanSubtract(cut)
    S.Inflate(-mm(.075),K.CORNER_STRATEGY_CHAMFER_ALL_CORNERS,mm(.01)); S.Inflate(mm(.075),K.CORNER_STRATEGY_CHAMFER_ALL_CORNERS,mm(.01)); S.Simplify()
    return addpoly(b,K.F_SilkS,S)
def marks(b):
    """solder guides printed under the parts, hidden once fitted: one line = resistor, two = capacitor, arrow = LED (points at the cathode, pad 1), chips = name + arrow at pin 1. C3 gets none: it stays empty"""
    at=lambda p:(K.ToMM(p.GetPosition().x)-OX,K.ToMM(p.GetPosition().y)-OY); n=0
    for f in b.GetFootprints():
        ref=f.GetReference(); l=K.B_SilkS if f.IsFlipped() else K.F_SilkS; o=[]
        if ref in('AE1','J1','C3','H1'): continue
        x1,y1=at(f.FindPadByNumber('1'))
        if ref[0]=='U':
            cx,cy=PLACE[ref][:2]; pad=f.FindPadByNumber('1'); h=K.ToMM(pad.GetBoundingBox().GetHeight())/2; d=1 if y1>cy else -1; tip=y1-d*(h+.16); w=.45 if ref=='U1' else .3
            o.append([(x1,tip),(x1-w,tip-d*.6),(x1+w,tip-d*.6)])
            s=K.PCB_TEXT(b); s.SetText({'U1':'NT3H','U2':'STM32'}[ref]); s.SetLayer(l); s.SetTextSize(K.VECTOR2I(mm(1.1),mm(1.1))); s.SetTextThickness(mm(.18)); s.SetPosition(V(cx,cy-d*.35)); b.Add(s)
        else:
            x2,y2=at(f.FindPadByNumber('2')); L=math.dist((x1,y1),(x2,y2)); c,s=(x2-x1)/L,(y2-y1)/L; mx,my=(x1+x2)/2,(y1+y2)/2
            box=lambda u0,u1,v0,v1:[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
            loc=dict(R=[box(-.26,.26,-.1,.1)],C=[box(-.165,.165,v-.09,v+.09) for v in(-.22,.22)],D=[box(-.29,-.13,-.45,.45),[(-.15,-.06),(.29,-.45),(.29,.45),(-.15,.06)]])[ref[0]]
            o=[[(mx+u*c-v*s,my+u*s+v*c) for u,v in q] for q in loc]
        for q in o: addpoly(b,l,pset(q))
        n+=1
    return n
def route(b,nets):
    F,B=K.F_Cu,K.B_Cu; sg=[]
    def T(n,l,w,*p): track(b,nets[n],l,w,*p)
    def via(n,x,y):
        v=K.PCB_VIA(b); v.SetPosition(V(x,y)); v.SetWidth(mm(.65)); v.SetDrill(mm(.3)); v.SetNet(nets[n]); b.Add(v)
    vo,gn='/VOUT','GND'
    T(vo,F,.35,(45.565,26.625),(45.565,28.0),(47.065,29.5),(48.3,29.5)); T(vo,F,.25,(47.47,29.5),(47.47,34.9)); via(vo,48.3,29.5); via(vo,51.7,29.5); T(vo,B,.35,(48.3,29.5),(51.7,29.5)); T(vo,F,.35,(51.7,29.5),(55.74,29.5)); T(vo,F,.3,(55.74,29.5),(55.74,29.965),(56.275,30.5),(56.275,31.34)); T(vo,F,.25,(56.275,31.34),(56.275,37.06))
    T(vo,F,.35,(47.06,34.9),(48.35,34.9)); via(vo,48.35,34.9); T(vo,B,.35,(48.35,34.9),(48.35,36.05),(39.2,45.2),(18.86,45.2))
    T(gn,F,.35,(45.565,31.775),(45.565,34.9)); T(gn,F,.35,(45.34,34.9),(44.3,34.9)); via(gn,44.3,34.9); T(gn,F,.3,(57.46,29.5),(56.925,30.035),(56.925,31.34)); T(gn,F,.25,(56.925,31.34),(56.925,33.2),(57.6,33.875),(57.6,34.2)); via(gn,57.6,34.2)
    T(gn,B,.35,(57.6,34.2),(56.9,33.5),(52.3,33.5),(45.7,33.5),(44.3,34.9),(37.7,41.5),(15.98,41.5),(13.78,43.7),(13.78,45.2)); T(gn,B,.35,(52.3,33.5),(52.3,38.7)); via(gn,52.3,38.7); T(gn,F,.35,(52.3,38.7),(53.04,39.44),(53.04,39.9)); T(gn,F,.25,(53.675,37.06),(53.675,38.805),(53.04,39.44))
    T('/NRST',F,.2,(55.625,37.06),(55.625,38.6),(54.76,39.465),(54.76,39.9))
    T('/SWCLK',F,.2,(53.675,31.34),(53.675,32.0),(53.375,32.3),(51.4,32.3)); via('/SWCLK',51.4,32.3); T('/SWCLK',B,.2,(51.4,32.3),(45.5,32.3),(37.0,40.8),(13.5,40.8),(11.24,43.06),(11.24,45.2))
    T('/SWDIO',F,.2,(54.325,31.34),(54.325,33.875),(53.8,34.4),(51.4,34.4)); via('/SWDIO',51.4,34.4); T('/SWDIO',B,.2,(51.4,34.4),(51.13,34.13),(47.47,34.13),(38.4,43.2),(18.32,43.2),(16.32,45.2))
    for n,x,y,r in(('D',56.925,41.9,50.0),('C',57.575,42.3,48.2),('B',58.225,42.7,46.4),('A',58.875,43.1,44.6)): T('/DRV_'+n,F,.2,(x,37.06),(x,y-.4),(x-.4,y),(r+.4,y),(r,y-.4),(r,40.86))
    T('/LED_A',F,.2,(44.6,39.14),(44.6,37.3),(45.0,36.9),(48.6,36.9),(49.0,36.5),(49.0,24.6),(47.0,22.6),(44.1,22.6),(43.015,21.515),(43.015,17.785),(44.5,16.3),(66.5,16.3),(69.6,13.2),(71.775,13.2)); T('/LED_A',F,.2,(43.015,21.515),(39.93,24.6),(36.225,24.6))
    T('/LED_B',F,.2,(46.4,39.14),(46.4,37.8),(46.8,37.4),(49.1,37.4),(49.5,37.0),(49.5,19.87),(49.5,18.6),(50.1,18.0),(58.9,18.0),(59.815,18.915),(59.815,20.08)); T('/LED_B',F,.2,(49.5,19.87),(45.785,19.87),(45.065,19.15)); T('/LED_B',F,.2,(45.065,19.15),(45.065,21.0)); via('/LED_B',45.065,21.0); T('/LED_B',B,.2,(45.065,21.0),(39.665,26.4),(34.175,26.4)); via('/LED_B',34.175,26.4); T('/LED_B',F,.2,(34.175,26.4),(34.175,24.6))
    T('/LED_C',F,.2,(48.2,39.14),(48.2,38.3),(48.6,37.9),(49.6,37.9),(50.0,37.5),(50.0,23.0),(51.665,21.335),(51.665,19.87),(57.555,19.87),(57.765,20.08),(57.765,21.57),(61.785,25.59),(61.785,24.2),(66.385,19.6),(74.1,19.6),(75.125,20.625),(75.125,21.33))
    T('/LED_D',F,.2,(50.0,39.14),(50.5,38.64),(50.5,28.2),(51.5,27.2),(62.225,27.2),(63.835,25.59),(68.095,21.33),(73.075,21.33),(73.075,22.2),(73.575,22.7),(76.2,22.7),(76.9,22.0),(76.9,16.275),(73.825,13.2))
    # bypass spots on the back, left empty: R5 = VOUT to DRV_A, R6 = GND to DRV_B, 0 ohm each
    via('/DRV_A',45.9,43.65); T('/DRV_A',F,.2,(45.9,43.1),(45.9,43.65)); T('/DRV_A',B,.2,(45.9,43.65),(45.2625,44.2875),(44.5,44.2875))
    T('/DRV_B',F,.2,(46.4,41.9),(45.6,41.9)); via('/DRV_B',45.6,41.9); T('/DRV_B',B,.2,(45.6,41.9),(47.1,43.4),(47.1,44.2875))
    T(vo,B,.35,(39.2,45.2),(43.5875,45.2),(44.5,46.1125)); T(gn,B,.35,(52.3,38.7),(52.3,45.1125),(51.3,46.1125),(47.1,46.1125))
def stage1():
    net=HW/'board/nfc-card.net'; subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadsexpr','-o',str(net),str(HW/'nfc-card.kicad_sch')],check=True,capture_output=True); N=sx(net.read_text())
    F=HW/'nfc-card.kicad_pcb'; b=K.CreateEmptyBoard(); b.SetFileName(str(F)); nets={}; pin={}
    for q in al(g(N,'nets'),'net'):
        nm=g(q,'name')[1]; ni=K.NETINFO_ITEM(b,nm); b.Add(ni); nets[nm]=ni
        for o in al(q,'node'): pin[g(o,'ref')[1],g(o,'pin')[1]]=nm
    for c in al(g(N,'components'),'comp'):
        ref=g(c,'ref')[1]; lib,fn=g(c,'footprint')[1].split(':'); x,y,a=PLACE[ref]
        f=K.FootprintLoad(str(HW/'nfc-card.pretty') if lib=='nfc-card' else f'/usr/share/kicad/footprints/{lib}.pretty',fn); assert f,(lib,fn)
        f.SetFPIDAsString(f'{lib}:{fn}'); f.SetReference(ref); f.SetValue(g(c,'value')[1]); f.SetPath(K.KIID_PATH('/'+g(c,'tstamps')[1])); f.SetSheetname('/'); f.SetSheetfile('nfc-card.kicad_sch')
        for fd in al(g(c,'fields') or [],'field'):
            nm=g(fd,'name')[1]; v=[t for t in fd[1:] if isinstance(t,str)]
            if nm not in('Footprint','Datasheet','Description') and v: f.SetField(nm,v[0])
        b.Add(f); f.SetPosition(V(x,y)); f.SetOrientationDegrees(a)
        f.SetExcludedFromBOM(False)
        if ref in BACK: f.Flip(V(x,y),K.FLIP_DIRECTION_LEFT_RIGHT)
        if ref in('R5','R6'): f.Models().clear()   # normally empty, so the 3D view shows bare pads
        for it in list(f.GraphicalItems()):
            if it.GetLayer()==K.F_SilkS: it.SetLayer(K.F_Fab)
            elif it.GetLayer()==K.B_SilkS: it.SetLayer(K.B_Fab)
        for fd in f.GetFields(): fd.SetVisible(False); fd.SetLayer(K.B_Fab if ref in BACK else K.F_Fab)
        for p in f.Pads(): p.SetNet(nets[pin[ref,p.GetNumber()]])
    E=K.Edge_Cuts; s=RC*(1-math.sqrt(.5))
    for p,q in(((RC,0),(W-RC,0)),((W,RC),(W,H-RC)),((W-RC,H),(RC,H)),((0,H-RC),(0,RC))): shape(b,E,K.SHAPE_T_SEGMENT,.05,p=p,q=q)
    for p,m,q in(((0,RC),(s,s),(RC,0)),((W-RC,0),(W-s,s),(W,RC)),((W,H-RC),(W-s,H-s),(W-RC,H)),((RC,H),(s,H-s),(0,H-RC))): shape(b,E,K.SHAPE_T_ARC,.05,p=p,m=m,q=q)
    shape(b,E,K.SHAPE_T_CIRCLE,.05,c=(HX,HY),r=HR)
    key_ring(b)
    for P in METAL: addpoly(b,K.F_Cu,metal(P)); addpoly(b,K.F_Mask,metal(P))
    for nm,P in dict(top=[(0,0),(W,0),(W,5.05),(0,5.05)],bottom=[(0,49.0),(40.6,49.0),(40.6,H),(0,H)],bottom2=[(46.4,49.0),(W,49.0),(W,H),(46.4,H)],left=[(0,0),(5.05,0),(5.05,H),(0,H)],right=[(80.55,0),(W,0),(W,H),(80.55,H)],corner=[(0,0),(24.4,0),(0,24.4)]).items():
        z=K.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName('antenna '+nm); z.SetLayerSet(K.LSET.AllCuMask(2)); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.Outline().NewOutline()
        for p in P: v=V(*p); z.Outline().Append(v.x,v.y)
        b.Add(z)
    A,B=nets['/ANT_A'],nets['/ANT_B']; u=b.FindFootprintByReference('U1'); c3=b.FindFootprintByReference('C3')
    at=lambda f,n:(lambda p:(K.ToMM(p.x)-OX,K.ToMM(p.y)-OY))(f.FindPadByNumber(n).GetPosition())
    a1,a8=at(u,'1'),at(u,'8'); cA,cB=at(c3,'1'),at(c3,'2'); print('U1.1',a1,'U1.8',a8,'C3 A',cA,'C3 B',cB)
    assert cA[1]<cB[1]
    track(b,A,K.F_Cu,.4,(44.75,48.55),(44.75,44.35),(42.8,42.4),(42.8,a1[1]+a1[0]-42.8),a1); track(b,A,K.F_Cu,.4,cA,(42.8,cA[1]))
    track(b,B,K.F_Cu,.4,(43.15,48.55),(43.15,44.2),(cB[0],44.2-(43.15-cB[0])),cB,(40.3,cB[1]-(cB[0]-40.3)),(40.3,a8[1]+1.2),(41.5,a8[1]),a8)
    track(b,B,K.B_Cu,.7,(41.3,53.1),(43.15,51.25),(43.15,48.55))
    route(b,nets); print('silk polygons',silk(b),'| solder guides',marks(b)); K.SaveBoard(str(F),b,True)
def ring(b,l,x,y):
    """looks like a small via (0.7 mm outside, 0.3 mm centre) but is only drawn, no hole"""
    shape(b,l,K.SHAPE_T_CIRCLE,.2,c=(x,y),r=.25)
def back(b):
    """back artwork: white print, four bare-metal bullets, decorative traces round the real wiring"""
    A=json.load(open(R/'art_back.json')); S=K.SHAPE_POLY_SET()
    for rings in A['silk']:
        q=pset(rings[0])
        for h in rings[1:]: q.BooleanSubtract(pset(h))
        S.Append(q)
    S.Simplify(); print('back silk polygons',addpoly(b,K.B_SilkS,S))
    for m in A['metal']:
        for rings in m: addpoly(b,K.B_Cu,pset(rings[0])); addpoly(b,K.B_Mask,pset(rings[0]))
    for q in A['glints']: addpoly(b,K.B_Cu,metal(glint(*q))); addpoly(b,K.B_Mask,metal(glint(*q)))      # Cassiopeia
    obs=[t.GetEffectiveShape() for t in b.GetTracks() if t.IsOnLayer(K.B_Cu)]+[p.GetEffectiveShape(K.B_Cu) for f in b.GetFootprints() for p in f.Pads() if p.IsOnLayer(K.B_Cu) or p.HasHole()]+[d.GetEffectiveShape() for d in b.GetDrawings() if d.GetLayer()==K.B_Cu]
    kept=dots=0
    for tr in A['traces']:
        ends=[p for p in(tr[0],tr[-1]) if any(math.dist(p,v)<.05 for v in A['dots'])]
        segs=[K.SHAPE_SEGMENT(V(*p),V(*q),mm(.25)) for p,q in zip(tr,tr[1:])]+[K.SHAPE_CIRCLE(V(*p),mm(.35)) for p in ends]
        if any(o.Collide(s,mm(.25)) for s in segs for o in obs): continue
        for p,q in zip(tr,tr[1:]):
            t=K.PCB_TRACK(b); t.SetStart(V(*p)); t.SetEnd(V(*q)); t.SetLayer(K.B_Cu); t.SetWidth(mm(.25)); t.SetLocked(True); b.Add(t)
        for p in ends: ring(b,K.B_Cu,*p); dots+=1
        kept+=1
    print(f'back texture: kept {kept} of {len(A["traces"])} traces, {dots} drawn dots')
def texture(src,dst):
    b=K.LoadBoard(src); obs=[]; TW,CL=.25,.25
    for t in b.GetTracks(): obs.append((t.GetEffectiveShape(),t.GetNetname()))
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(K.F_Cu) or p.HasHole(): obs.append((p.GetEffectiveShape(K.F_Cu),'')) 
            else: obs.append((p.GetEffectiveShape(K.B_Cu),''))
        for it in f.GraphicalItems():
            if it.GetLayer() in(K.F_Cu,K.B_Cu): obs.append((it.GetEffectiveShape(),''))
    for d in b.GetDrawings():
        if d.GetLayer()==K.F_Cu: obs.append((d.GetEffectiveShape(),''))
    boxes=[(S1[0]-3.7,24,S1[0]+5,38),(S2[0]-5.3,27.3,S2[0]+6.5,42.6),(40,37.5,52,42.6)]
    vs=[tuple(v) for v in ART['vias']]; nt=nr=0; skipped=0
    back(b)
    for tr in ART['traces']:
        ends=[p for p in(tr[0],tr[-1]) if any(math.dist(p,v)<.05 for v in vs)]
        bad=any(x0<x<x1 and y0<y<y1 for x,y in tr for x0,y0,x1,y1 in boxes) or any(math.dist(p,s)<3.4 for p in tr for s in STARS)
        segs=[K.SHAPE_SEGMENT(V(*p),V(*q),mm(TW)) for p,q in zip(tr,tr[1:])]+[K.SHAPE_CIRCLE(V(*p),mm(.35)) for p in ends]
        if bad or any(o.Collide(s,mm(CL)) for s in segs for o,_ in obs): skipped+=1; continue
        for p,q in zip(tr,tr[1:]):
            t=K.PCB_TRACK(b); t.SetStart(V(*p)); t.SetEnd(V(*q)); t.SetLayer(K.F_Cu); t.SetWidth(mm(TW)); t.SetLocked(True); b.Add(t); nt+=1
        for p in ends:
            ring(b,K.F_Cu,*p); nr+=1   # drawn, so nothing shows through the back artwork
    print(f'texture: kept {len(ART["traces"])-skipped} of {len(ART["traces"])} traces, {nr} drawn dots'); K.SaveBoard(dst,b,True)
def finish(p):
    """black mask, white legend, plain solder finish"""
    t=open(p).read(); i=t.index('(setup')+6; assert '(stackup' not in t
    st='''
		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Mask" (type "Top Solder Mask") (color "Blue") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "Blue") (thickness 0.01))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "HAL lead-free")
			(dielectric_constraints no)
		)'''
    open(p,'w').write(t[:i]+st+t[i:])
if __name__=='__main__':
    if sys.argv[1:2]==['texture']: texture(sys.argv[2],sys.argv[3]); finish(sys.argv[3])
    else: stage1()
