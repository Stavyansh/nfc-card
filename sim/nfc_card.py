"""Full circuit of rev A in ngspice: phone field -> NT3H2111 VOUT -> C1+C2 -> STM32L011 -> R1..R4 -> D1..D7.
Source: NXP AN11578 Table 1 (measured, small antenna). LED: diode model fitted to the 20 mA rating. MCU: constant 180 uA (ST maximum at 1 MHz) above 1.65 V.
The real 0.3 s start delay is shortened to 20 ms so the run stays short; every LED is on 5 ms per step."""
import subprocess,re,sys,tempfile,numpy as np
from concurrent.futures import ThreadPoolExecutor
TMP=tempfile.mkdtemp()
Hm=[1.2,1.9,2.7,3.5,4.3,5.0,5.7]; Im=[1,2,3,4,5,6,7]; V0,RS=2.9,190.0
imax=lambda H: float(np.interp(H,Hm,Im)); VT=.02585
isat=lambda vf:.02/np.exp((vf-.02*6)/(2*VT))
LED=[('A','B'),('B','A'),('B','C'),('C','B'),('C','D'),('D','C'),('A','D')]      # D1..D7: anode line, cathode line
def deck(H,vf,R,cap,rpin,tag,delay=20e-3,step=5e-3):
    on=lambda k:(delay+k*step,delay+(k+1)*step); pw={}
    for ln in 'ABCD':
        for side,idx in(('h',0),('l',1)):
            pts=[(0,0)]
            for k,l in enumerate(LED):
                if l[idx]==ln: a,b=on(k); pts+= [(a+1e-6,0),(a+2e-6,1),(b-2e-6,1),(b-1e-6,0)]
            pw[ln+side]=' '.join(f'{t:.7g} {v}' for t,v in pts)
    n=f"""nfc card rev A
Bs 0 vout I = min(max((({V0})-V(vout))/{RS},0),{imax(H)}m)*min(1,time/1m)
C1 vout 0 {cap/2}
C2 vout 0 {cap/2}
Bm vout 0 I = 180u*(V(vout)>1.65 ? 1 : V(vout)/1.65*0.5)
.model red D(IS={isat(vf):.4e} N=2 RS=6 CJO=15p)
.model sw SW(VT=0.5 VH=0.1 RON={rpin} ROFF=50Meg)
"""
    for i,ln in enumerate('ABCD'): n+=f'V{ln}h g{ln}h 0 PWL({pw[ln+"h"]})\nV{ln}l g{ln}l 0 PWL({pw[ln+"l"]})\nS{ln}h vout p{ln} g{ln}h 0 sw\nS{ln}l p{ln} 0 g{ln}l 0 sw\nR{i+1} p{ln} {ln} {R}\n'
    for i,(a,k) in enumerate(LED): n+=f'Vd{i+1} {a} x{i+1} 0\nD{i+1} x{i+1} {k} red\n'
    end=delay+7*step; n+=f'.tran 20u {end} 0 20u\n.control\nrun\nmeas tran trise WHEN v(vout)=1.8 RISE=1\nmeas tran vmin MIN v(vout) from=5m to={end-1e-4}\n'
    for k in range(7):
        a,b=on(k); a+=1e-3; b-=1e-4
        for j in range(7): n+=f'meas tran i{k+1}{j+1} AVG i(vd{j+1}) from={a} to={b}\n'
    f=f'{TMP}/{tag}.cir'; open(f,'w').write(n+'.endc\n.end\n'); o=subprocess.run(['ngspice','-b',f],capture_output=True,text=True,timeout=50).stdout
    g=lambda k:float(re.search(rf'^{k}\s*=\s*([-\d.e+]+)',o,re.M).group(1))
    I=np.array([[g(f'i{k+1}{j+1}')*1e3 for j in range(7)] for k in range(7)]); return g('trise')*1e3,g('vmin'),I
cases=[(H,vf,1000,c,rp) for H in(1.2,1.5,5.0) for vf,rp in((1.8,1),(2.1,60),(2.3,113)) for c in(180e-9,220e-9)]
with ThreadPoolExecutor(6) as ex: res=list(ex.map(lambda q:deck(*q[1],f'nfc{q[0]}'),enumerate(cases)))
bad=0; print('field | LED Vf | pin ohm | C nF | up in ms | lowest V | LED mA (min..max of 7) | wrong LED mA | total of available | spare')
for (H,vf,R,c,rp),(tr,vm,I) in zip(cases,res):
    on=np.diag(I); off=np.abs(I-np.diag(on)).max(); tot=on.max()+.18; sp=100*(imax(H)-tot)/imax(H); ok=vm>1.8 and off<.01 and sp>=19.5 and on.min()>.2; bad+=not ok
    print(f' {H:3.1f}  | {vf}  | {rp:4d}  | {c*1e9:3.0f}  | {tr:5.2f}  | {vm:5.2f}  | {on.min():.2f}..{on.max():.2f} | {off:.4f} | {tot:.2f} of {imax(H):.2f} | {sp:3.0f}%  {"PASS" if ok else "FAIL"}')
def bypass(H,vf,load,tag):
    """0 ohm R5 and R6 fitted on the back, pattern not running: VOUT - R1 - D1 (lantern) - R2 - ground. load: amps drawn by a fitted but idle U2, 0 if not fitted"""
    n=f"""bypass
Bs 0 vout I = min(max((({V0})-V(vout))/{RS},0),{imax(H)}m)*min(1,time/1m)
C1 vout 0 200n
Bm vout 0 I = {load}*(V(vout)>1.65 ? 1 : V(vout)/1.65*0.5)
R1 vout A 1000
R2 0 B 1000
R3 C pc 1000
R4 D pd 1000
Rlc pc 0 50Meg
Rld pd 0 50Meg
.model red D(IS={isat(vf):.4e} N=2 RS=6 CJO=15p)
"""
    for i,(a,k) in enumerate(LED): n+=f'Vd{i+1} {a} x{i+1} 0\nD{i+1} x{i+1} {k} red\n'
    n+='.tran 20u 40m 0 20u\n.control\nrun\nmeas tran v AVG v(vout) from=20m to=40m\n'+''.join(f'meas tran i{j+1} AVG i(vd{j+1}) from=20m to=40m\n' for j in range(7))
    f=f'{TMP}/{tag}.cir'; open(f,'w').write(n+'.endc\n.end\n'); o=subprocess.run(['ngspice','-b',f],capture_output=True,text=True,timeout=50).stdout
    g=lambda k:float(re.search(rf'^{k}\s*=\s*([-\d.e+]+)',o,re.M).group(1)); return g('v'),[g(f'i{j+1}')*1e3 for j in range(7)]
print('\nBYPASS, 0 ohm R5 and R6 fitted\nfield | LED Vf | U2 | supply V | lantern mA | other LEDs mA | total of available')
for H in(1.2,1.5,5.0):
    for vf in(1.8,2.3):
        for nm,load in(('not fitted',0),('fitted, 0.18 mA',180e-6)):
            v,I=bypass(H,vf,load,'byp'); oth=max(abs(x) for x in I[1:]); tot=I[0]+load*1e3; ok=I[0]>.2 and oth<.01 and tot<imax(H); bad+=not ok
            print(f' {H:3.1f}  | {vf}  | {nm:15s} | {v:.2f} | {I[0]:.2f} | {oth:.4f} | {tot:.2f} of {imax(H):.2f} {"PASS" if ok else "FAIL"}')
print('RESULT:','all pass' if not bad else f'{bad} FAIL'); sys.exit(bool(bad))
