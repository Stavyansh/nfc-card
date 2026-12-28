"""Compare every net in the schematic with the intended circuit. Exit 1 on any difference."""
import pathlib,subprocess,sys,tempfile,xml.etree.ElementTree as ET
W={'ANT_A':'AE1.2 C3.1 U1.1','ANT_B':'AE1.1 C3.2 U1.8','VOUT':'C1.1 C2.1 J1.1 R5.1 U1.7 U2.16 U2.5','GND':'C1.2 C2.2 C4.2 J1.3 R6.1 U1.2 U2.1 U2.15','NRST':'C4.1 U2.4',
'SWDIO':'J1.2 U2.19','SWCLK':'J1.4 U2.20','DRV_A':'R1.1 R5.2 U2.9','DRV_B':'R2.1 R6.2 U2.8','DRV_C':'R3.1 U2.7','DRV_D':'R4.1 U2.6',
'LED_A':'D1.2 D2.1 D7.2 R1.2','LED_B':'D1.1 D2.2 D3.2 D4.1 R2.2','LED_C':'D3.1 D4.2 D5.2 D6.1 R3.2','LED_D':'D5.1 D6.2 D7.1 R4.2'}
sch=pathlib.Path(sys.argv[1]) if sys.argv[1:] else pathlib.Path(__file__).resolve().parent/'nfc-card.kicad_sch'; got={}; loose=set()
with tempfile.TemporaryDirectory() as d:
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',d+'/n.xml',str(sch)],check=True,capture_output=True)
    for n in ET.parse(d+'/n.xml').getroot().iter('net'):
        p={f"{x.get('ref')}.{x.get('pin')}" for x in n.iter('node')}; nm=n.get('name').lstrip('/')
        if nm.startswith('unconnected-') and len(p)==1: loose|=p
        else: got[nm]=p
bad=[(n,sorted(got.get(n,set())),w) for n,w in W.items() if got.get(n)!=set(w.split())]+[(n,sorted(p),'should not exist') for n,p in got.items() if n not in W]
nc={'U1.3','U1.4','U1.5','U1.6'}|{f'U2.{i}' for i in(2,3,10,11,12,13,14,17,18)}
if loose!=nc: bad.append(('open pins',sorted(loose),sorted(nc)))
for b in bad: print('DIFF',b)
print(f'{len(W)} nets, {sum(len(v.split()) for v in W.values())} pins, {len(nc)} open pins:','ALL MATCH' if not bad else 'FAIL'); sys.exit(bool(bad))
