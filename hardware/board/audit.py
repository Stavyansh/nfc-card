"""Checks DRC does not make. usage: audit.py BOARD"""
import pcbnew as K, sys, collections
b=K.LoadBoard(sys.argv[1]); OX=OY=60; mm=K.ToMM; bad=0
P=lambda v:(round(mm(v.x)-OX,2),round(mm(v.y)-OY,2)); F=b.GetConnectivity()
nets=collections.defaultdict(list)
for t in b.GetTracks(): nets[t.GetNetname()].append(t)
pads=[(f.GetReference(),p) for f in b.GetFootprints() for p in f.Pads()]
# loops: every net must be a tree. Nodes = pads, vias and track ends (joined where they touch); edges = tracks
for n,ts in nets.items():
    if not n: continue
    par={}; 
    def find(x):
        par.setdefault(x,x)
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    np_=[(r,p) for r,p in pads if p.GetNetname()==n]; vias=[t for t in ts if t.Type()==K.PCB_VIA_T]; tr=[t for t in ts if t.Type()!=K.PCB_VIA_T]
    def node(v,l):
        for i,(r,p) in enumerate(np_):
            if p.IsOnLayer(l) and p.HitTest(v): return('pad',r if r=='AE1' and False else f'{r}.{p.GetNumber()}.{i}')
        for i,q in enumerate(vias):
            if (q.GetPosition()-v).EuclideanNorm()<K.FromMM(.05): return('via',i)
        return(l,round(v.x/2e4),round(v.y/2e4))
    pts=[(e,t.GetLayer()) for t in tr for e in(t.GetStart(),t.GetEnd())]; loops=0
    for t in tr:
        l=t.GetLayer(); s,e=t.GetStart(),t.GetEnd(); on=[(0,s),((e-s).EuclideanNorm(),e)]+[((q-s).EuclideanNorm(),q) for q,ql in pts if ql==l and q!=s and q!=e and t.HitTest(q) and K.SEG(s,e).Distance(q)<K.FromMM(.02)]
        on.sort(key=lambda z:z[0])
        for (_,u),(_,v) in zip(on,on[1:]):
            a,c=node(u,l),node(v,l)
            if a==c: continue
            a,c=find(a),find(c)
            if a==c: loops+=1; print(f'  LOOP on {n} near',P(u),P(v),K.LayerName(l))
            par[a]=c
    w=sorted({round(mm(t.GetWidth()),3) for t in tr}); L=sum(mm(t.GetLength()) for t in tr)
    if n in('/VOUT','GND','/ANT_A','/ANT_B') or loops: print(f'{n:8s} tracks {L:5.1f} mm, widths {w}, vias {len(vias)}, loops {loops}')
    bad+=loops
for t in b.GetTracks():
    if t.Type()==K.PCB_VIA_T:
        for r,p in pads:
            if r in('AE1',): continue
            l=K.F_Cu if p.IsOnLayer(K.F_Cu) else K.B_Cu
            if p.GetEffectiveShape(l).Collide(t.GetPosition(),t.GetDrill()//2+K.FromMM(.05)): print('  VIA IN PAD',r,p.GetNumber(),P(t.GetPosition()),t.GetNetname(),mm(t.GetWidth(K.F_Cu))); bad+=1
print('AUDIT','clean' if not bad else f'{bad} issue(s)'); sys.exit(bool(bad))
