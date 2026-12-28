# 레전드 1 소환 장면의 배경음악과 효과음을 계산해서 만든다. 녹음이나 남의 음원을 쓰지 않아 출처를 적을 필요가 없다. numpy와 ffmpeg가 필요하다.
# python tools/legend-film/score.py → art/staff-info/dusk_score.m4a, dusk_sfx.m4a
# 시각은 등불이 터진 순간(영상의 첫 장면)이 0초다. shots.js의 CUTS와 staffShowTimes의 world 쪽을 바꾸면 여기도 맞춘다.
import numpy as np,wave,subprocess,tempfile,sys
from pathlib import Path
SR=48000;LEN=22.;N=int(LEN*SR);OUT=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'art/staff-info';TMP=Path(tempfile.mkdtemp())
KNOCK=(.22,.62);CREAK=.95;OPEN=1.47;WRAITH=2.75;HAND=4.40;WHIP=5.45;BOLT=5.82;DARK=6.45;EYE=6.67;FANG=7.31;SMILE=8.15;SHADE=9.75;GLARE=10.17;CUT=(11.0,11.14,11.28);CHARGE=11.42;HOLD=11.92;BLAST=12.04;LAND=13.35;CARD=15.35
rng=np.random.default_rng(11);TAU=2*np.pi
n_=lambda d:int(d*SR);T=lambda d:np.arange(n_(d))/SR
db=lambda v:10**(v/20)
def curve(d,pts):x,y=zip(*pts);return np.interp(T(d),x,y)
def filt(x,H):
    m=2**int(np.ceil(np.log2(len(x)*2)));f=np.maximum(np.fft.rfftfreq(m,1/SR),1.);return np.fft.irfft(np.fft.rfft(x,m)*H(f),m)[:len(x)]
lp=lambda c,o=2:lambda f:1/np.sqrt(1+(f/c)**(2*o))
hp=lambda c,o=2:lambda f:1/np.sqrt(1+(c/f)**(2*o))
bp=lambda c,w:lambda f:np.exp(-(np.log2(f/c)/w)**2)
noise=lambda d:rng.normal(size=n_(d))
def sweep(x,gain,W=1024,h=256): # 시간에 따라 바뀌는 거르개. gain(시각, 주파수)
    w=np.hanning(W+1)[:-1];p=np.pad(x,(W,W));k=(len(p)-W)//h+1;f=np.maximum(np.fft.rfftfreq(W,1/SR),20.);o=np.zeros(len(p));q=o.copy()
    for i in range(k):
        s=slice(i*h,i*h+W);o[s]+=np.fft.irfft(np.fft.rfft(p[s]*w)*gain((i*h-W/2)/SR,f),W)*w;q[s]+=w*w
    return (o/np.maximum(q,1e-3))[W:W+len(x)]
class Bus:
    def __init__(s):s.dry=np.zeros((N,2));s.wet=np.zeros((N,2))
    def add(s,x,t,g=1.,pan=0.,rev=.25):
        x=np.asarray(x);i=n_(t);x=x[:max(0,N-i)]
        if x.ndim==1:a=(pan+1)*np.pi/4;x=np.stack([x*np.cos(a),x*np.sin(a)],1)*1.2
        s.dry[i:i+len(x)]+=x*g;s.wet[i:i+len(x)]+=x*g*rev
    def mix(s,time,dark):
        t=T(time*1.3);o=s.dry.copy()
        for c in(0,1):
            r=np.random.default_rng(40+c);ir=np.zeros(len(t))
            for lo,k in((160,.95),(700,1.),(2600,.72),(7000,.42)):ir+=filt(r.normal(size=len(t)),bp(lo,1.1))*np.exp(-6.9*t/(time*k))
            ir=filt(ir,lp(dark,1));ir[:n_(.022)]*=np.linspace(0,1,n_(.022));ir/=np.sqrt((ir**2).sum());m=2**int(np.ceil(np.log2(N+len(ir))))
            o[:,c]+=np.fft.irfft(np.fft.rfft(s.wet[:,c],m)*np.fft.rfft(ir,m),m)[:N]
        return o
def wander(d,rate,seed): # 사람이 켜고 부르는 듯한 느린 흔들림
    r=np.random.default_rng(seed);k=int(d*rate)+3;return np.interp(T(d)*rate,np.arange(k),r.normal(size=k))
def tones(f,d,amps,cents=0.,vib=0.,seed=0,gl=0.):
    t=T(d);p=f*2**((cents+vib*np.sin(TAU*(4.9+.35*(seed%5))*t+seed)*np.clip(t/.7,0,1)+2.2*wander(d,3,seed)+gl)/1200);ph=np.cumsum(p)/SR*TAU+seed*1.7;o=np.zeros(len(t));r=np.random.default_rng(seed+99)
    for k,a in enumerate(amps,1):
        if f*k>11000 or a<1e-4:continue
        o+=a*np.sin(k*ph+r.uniform(0,TAU))
    return o
def strings(f,d,env,bright=2200,seed=1):
    o=np.zeros((n_(d),2));k=np.arange(1,min(46,int(10000/f))+1);body=1+.7*np.exp(-(np.log2(f*k/320)/.6)**2)+.5*np.exp(-(np.log2(f*k/1100)/.5)**2)
    for i,c in enumerate((-11,-5,1,6,12)):
        a=k**-1.05*lp(bright,1.2)(f*k)*body;x=tones(f,d,a,c,5,seed*7+i);p=(i-2)*.38+1;o+=np.stack([x*np.cos(p*np.pi/4),x*np.sin(p*np.pi/4)],1)
    return o*env[:,None]*.13
AH=((680,.35,1.),(1120,.28,.62),(2700,.22,.22));OO=((360,.40,1.),(760,.30,.30),(2400,.2,.05))
def choir(f,d,env,open_,seed=1,men=False):
    o=np.zeros((n_(d),2));k=np.arange(1,min(40,int(7000/f))+1)
    form=lambda F:sum(g*np.exp(-(np.log2(f*k/(c*(.88 if men else 1.)))/w)**2) for c,w,g in F)*k**-.35+.05/k
    A,O=form(AH),form(OO)
    for i in range(5):
        c=(-13,8,-4,15,2)[i];s=seed*11+i;x=tones(f,d,A,c,17,s)*open_+tones(f,d,O,c,17,s)*(1-open_);br=filt(np.random.default_rng(s).normal(size=n_(d)),lambda q:bp(1100,.7)(q)+.4*bp(3000,.6)(q))*.10
        x=(x+br)*(1+.10*wander(d,2.5,s+5));p=(i-2)*.42+1;o+=np.stack([x*np.cos(p*np.pi/4),x*np.sin(p*np.pi/4)],1)
    return o*env[:,None]*.17
def brass(f,d,env,seed=1):
    o=np.zeros(n_(d));k=np.arange(1,min(30,int(8000/f))+1);t=T(d)
    for i in range(3):
        for lo,hi,w in((0,.45,900),(.35,.8,1800),(.7,1.4,3800)):
            m=np.clip((env-lo)/(hi-lo),0,1)*np.clip((hi+.35-env)/.35,0,1);o+=tones(f,d,k**-.75*lp(w,1.6)(f*k),(-6,1,7)[i],3,seed*5+i,gl=-28*np.exp(-t*22))*m
    return np.tanh(o*env*.17)
def drum(f=52,d=1.8,hard=1.,seed=1):
    t=T(d);r=np.random.default_rng(seed);p=np.cumsum(f*(1+1.5*np.exp(-t*34)+.22*np.exp(-t*7)))/SR*TAU
    o=np.sin(p)*np.exp(-t*3.6)+.45*np.sin(p*1.59+1)*np.exp(-t*8)+.22*np.sin(p*2.31)*np.exp(-t*13)
    return np.tanh((o+hard*(.5*filt(r.normal(size=len(t)),bp(240,.9))*np.exp(-t*26)+.28*filt(r.normal(size=len(t)),bp(2300,1.))*np.exp(-t*60)))*1.25)*np.minimum(1,t/.0015)
def adsr(d,a,r,s=1.):t=T(d);return np.clip(t/a,0,1)**1.4*np.clip((d-t)/r,0,1)**1.6*s
note=lambda s:{'D':2,'Eb':3,'E':4,'F':5,'F#':6,'G':7,'Ab':8,'A':9,'Bb':10,'B':11,'C':0,'C#':1}[s[:-1]]+12*int(s[-1])+12
hz=lambda s:440*2**((note(s)-69)/12)

# ───────── 배경음악: 라단조. 문 → 속삭이는 합창 → 조여 오는 현 → 정적 → 눈 → 터짐 → 웅장한 끝
M=Bus()
d=12.0;M.add(tones(hz('D1'),d,(1,.5,.22,.1),0,2,3)*curve(d,[(0,0),(.9,.5),(1.45,1),(4.4,.75),(9.7,.8),(10.1,.35),(11.4,.8),(11.92,1),(11.96,0)]),0,.20,0,.1)
def pad(names,t,d,g,bright,a=.8,r=1.):
    for i,s in enumerate(names):M.add(strings(hz(s),d,adsr(d,a,r),bright,i+len(names)*3+int(t*9)),t,g,0,.5)
def sing(names,t,d,g,op,a=.7,r=1.1):
    for i,s in enumerate(names):M.add(choir(hz(s),d,adsr(d,a,r),op if np.ndim(op) else np.full(n_(d),float(op)),i*3+int(t*7),note(s)<57),t,g,0,.7)
pad(('D2','A2'),1.2,3.7,.34,700,1.0);sing(('D3','A3','F4'),1.5,3.4,.23,.05,.9)
pad(('Bb1','F2','D3'),4.3,2.5,.30,800,.5,.6);sing(('Bb3','D4','F4'),4.4,2.4,.18,.15,.5,.6)
pad(('G1','D2','Bb2'),6.4,1.2,.30,900,.25,.4);pad(('Ab1','D2','B2'),7.31,1.2,.42,1500,.03,.7);sing(('D4','F4','Ab4'),7.31,1.1,.22,.6,.03,.7)
pad(('A1','E2','Bb2'),8.1,2.0,.27,700,.4,.5);sing(('A3','Bb3'),8.2,1.75,.13,0.,.6,.5)
# 조여 오는 현의 짧은 활. 컷이 바뀌는 순간에 박자가 떨어지게 구간마다 나눈다
def pulse(a,b,k,names,g0,g1):
    for i in range(k):
        s=names[i%len(names)];t=a+(b-a)*i/k;e=np.minimum(1,T(.3)/.006)*np.exp(-T(.3)*13)*np.clip((.3-T(.3))/.05,0,1);u=g0+(g1-g0)*i/k
        M.add(strings(hz(s),.3,e,1500+1200*(i%4==0),i),t,u*(1.25 if i%4==0 else .85),0,.3)
pulse(HAND,FANG,12,('D3','D3','Eb3','D3','F3','D3','Eb3','C#3'),.30,.52);pulse(FANG,SHADE,10,('D3','Ab3','D3','F3','Eb3'),.50,.34)
for t,g,f in((OPEN,.50,46),(HAND,.24,55),(BOLT,.42,50),(FANG,.62,46),(GLARE,.72,43)):M.add(drum(f,1.8,.8,int(t*9)),t,g,0,.5)
# 어둠 속 심장
for t in(8.35,9.12,9.80):
    for k,(o_,g) in enumerate(((0,.42),(.19,.28))):M.add(filt(drum(44,.5,.2,k),lp(170)),t+o_,g,0,.12)
# 눈이 켜진다
sing(('D4','A4','D5','F5'),GLARE,1.0,.24,.9,.02,.5);pad(('D2','D3','Ab3'),GLARE,1.0,.42,2600,.02,.5)
for i,t in enumerate(CUT):
    M.add(drum(58+7*i,.7,1.,i),t,.52+.06*i,(-.25,.25,0)[i],.35)
    for s in('D2','D3',('Eb3','F3','Ab3')[i]):M.add(brass(hz(s),.32,adsr(.32,.012,.2),i),t,.42,0,.4)
d=HOLD-CHARGE;up=curve(d,[(0,.25),(d,1)])
for i,s in enumerate(('D3','Ab3','D4','F4')):M.add(strings(hz(s)*1.,d,up*np.minimum(1,(d-T(d))/.01),3400,i)*(.72+.28*np.sin(TAU*17*T(d)))[:,None],CHARGE,.42,0,.35)
# 하얗게 터지고, 그림이 내려앉으며 큰 합주가 열린다
M.add(drum(38,2.6,1.,5),BLAST,.8,0,.6);sing(('D4','F4','A4'),BLAST+.05,1.5,.16,.3,.5,.25)
d=LAND-BLAST-.08;M.add(filt(noise(d),bp(5200,.8))*np.linspace(0,1,n_(d))**4,BLAST+.08,.10,0,.3)
def grand(t,d,low,mid,top,g,r=.6):
    for s in low:M.add(strings(hz(s),d,adsr(d,.02,r),1500,note(s)),t,.36*g,0,.45);M.add(brass(hz(s)*2,d,adsr(d,.05,r)*(.62+.38*np.exp(-T(d)*1.8)),note(s)),t,.30*g,-.2,.5)
    for i,s in enumerate(mid):M.add(strings(hz(s),d,adsr(d,.03,r),2600,note(s)+1),t,.24*g,0,.5);M.add(brass(hz(s),d,adsr(d,.05,r)*(.55+.45*np.exp(-T(d)*1.6)),note(s)+2),t,.21*g,.25,.5)
    for s in top:M.add(choir(hz(s),d,adsr(d,.05,r),np.full(n_(d),.9),note(s)),t,.23*g,0,.75)
grand(LAND,1.98,('D1','D2'),('D3','A3','F3'),('D4','F4','A4','D5'),1.)
grand(CARD,1.72,('Bb1','Bb2'),('D3','F3','Bb3'),('D4','F4','Bb4','D5'),.86)
grand(CARD+1.62,1.0,('G1','G2'),('D3','G3','Bb3'),('D4','G4','Bb4'),.74,.4);grand(CARD+2.52,1.0,('A1','A2'),('E3','A3','C#4'),('E4','A4','C#5'),.78,.4)
grand(CARD+3.42,3.2,('D1','D2'),('D3','A3','D4'),('D4','A4','D5'),.80,2.8)
for t,g in((LAND,1.),(LAND+.93,.34),(LAND+1.40,.42),(CARD,.8),(CARD+1.62,.45),(CARD+2.52,.5),(CARD+2.97,.35),(CARD+3.42,.8)):M.add(drum(47,2.2,.9,int(t*13)),t,.62*g,0,.55)
music=M.mix(3.0,4200)
# 말이 나오는 동안은 뒤로 물러난다
music*=np.interp(np.arange(N)/SR,[0,1.2,1.5,9.6,10.0,10.15,HOLD,HOLD+.02,BLAST-.01,BLAST,CARD+1.6,19.4,21.9],[.9,.9,.44,.44,.55,.95,.95,.12,.12,1.,1.,.7,0.])[:,None]

# ───────── 효과음
F=Bus()
def wood(g,seed):
    r=np.random.default_rng(seed);t=T(1.);o=sum(a*np.sin(TAU*f*t*(1+.02*np.exp(-t*40))+i)*np.exp(-t*q) for i,(f,a,q) in enumerate(((68,1.,9),(121,.8,13),(187,.5,17),(263,.34,22),(402,.2,30),(655,.1,42))))
    o+=filt(r.normal(size=len(t)),bp(900,1.3))*np.exp(-t*70)*.8
    for k in range(4):q=.05+.05*k+r.uniform(0,.02);i=n_(q);x=T(.12);o[i:i+len(x)]+=(.10*np.sin(TAU*2150*x)+.08*np.sin(TAU*3420*x))*np.exp(-x*55)*(1-.2*k) # 쇠고리가 떨린다
    return np.tanh(o*1.2)*g
def whoosh(d,peak,lo,hi,w=.9,q=2.):
    t=T(d);u=np.where(t<peak,t/peak,1-(t-peak)/(d-peak));return sweep(noise(d),lambda s,f:bp(lo*(hi/lo)**np.clip(np.interp(s,[0,peak,d],[0,1,.35]),0,1),w)(f))*np.clip(u,0,1)**q
def sweeping(x,a,b):p=np.linspace(a,b,len(x));return np.stack([x*np.cos((p+1)*np.pi/4),x*np.sin((p+1)*np.pi/4)],1)*1.2
F.add(whoosh(.9,.06,1800,2600,1.4,1.6),0,.20,0,.5)
F.add(wood(.62,1),KNOCK[0],1,-.1,.5);F.add(wood(1.,2),KNOCK[1],1,.1,.55)
# 삐걱: 나무가 걸렸다 미끄러지는 짧은 소리의 줄
d=.95;o=np.zeros(n_(d));t=0.
while t<d-.02:
    i=n_(t);u=t/d;o[i:i+3]+=rng.uniform(.6,1.)*np.sin(np.pi*min(1,u*1.3+.1));t+=1/(34+70*u+16*np.sin(u*13))*rng.uniform(.9,1.1)
o=filt(o,lambda f:sum(g*bp(c,w)(f) for c,w,g in((310,.16,1.),(720,.12,1.),(1240,.10,.8),(2050,.1,.45),(3300,.12,.2))));F.add(o/np.abs(o).max(),CREAK,.26,.15,.6)
F.add(sweeping(whoosh(1.5,.28,170,520,1.2),-.4,.4),OPEN-.12,.62,0,.5);F.add(drum(40,1.5,.5,9),OPEN,.40,0,.4)
# 망령의 바람: 울음처럼 오르내리는 좁은 바람 세 줄기
for k,(t,d,c,p) in enumerate(((2.35,2.3,540,-.7),(2.8,2.1,830,.7),(3.3,1.7,1180,-.1))):
    x=sweep(noise(d),lambda s,f:bp(c*2**(.32*np.sin(s*2.7+k*2)),.10)(f)+.18*bp(c*2.02*2**(.32*np.sin(s*2.7+k*2)),.09)(f),2048,512);F.add(sweeping(x*np.sin(np.pi*T(d)/d)**1.5,p,-p*.4),t,.75,0,.9)
F.add(sweeping(whoosh(.55,.40,420,3600,.8,2.4),.5,-.6),WHIP-.02,.55,0,.3)
# 번개: 찢는 소리와 이어지는 지직거림
def crack(g,seed,d=1.3):
    r=np.random.default_rng(seed);t=T(d);e=np.exp(-t*10)
    for k in range(9):q=r.uniform(.02,.5);e+=(t>q)*np.exp(-np.maximum(t-q,0)*r.uniform(35,90))*r.uniform(.2,.7)*(1-q)
    return np.tanh(filt(r.normal(size=len(t))*e,lambda f:hp(500,1)(f)*lp(9500,1)(f))*1.5+filt(r.normal(size=len(t)),bp(110,1.))*np.exp(-t*4.5)*1.6)*g
def buzz(d,f0,f1,seed):
    r=np.random.default_rng(seed);p=np.cumsum(np.linspace(f0,f1,n_(d)))/SR;x=np.sign(np.sin(TAU*p))*(.5+.5*np.abs(wander(d,40,seed)))+r.normal(size=n_(d))*.5*(np.abs(wander(d,60,seed+1))>.9);return filt(x,lambda f:hp(700,1)(f)*lp(6500,1)(f))
F.add(crack(.85,3),BOLT,1,-.35,.55);F.add(buzz(.62,96,104,4)*curve(.62,[(0,1),(.5,.6),(.62,0)]),BOLT,.15,-.3,.3)
# 뱀: 눈이 켜지고, 물러나며 크게 쉭
def ring(fs,d,q):t=T(d);return sum(a*np.sin(TAU*f*t+i)*np.exp(-t*q*(1+i*.35)) for i,(f,a) in enumerate(fs))*np.minimum(1,t/.004)
F.add(ring(((587,.7),(1760,.5),(2637,.35),(4186,.2)),1.5,3.4),EYE,.13,.3,.9);F.add(whoosh(.5,.1,300,900,1.),EYE,.24,.2,.4)
d=.62;F.add(filt(noise(d),lambda f:bp(5600,.55)(f)+.4*bp(8200,.4)(f))*np.sin(np.pi*T(d)/d)**2*(.7+.3*np.sign(np.sin(TAU*31*T(d)))),6.72,.16,.35,.3)
F.add(whoosh(.45,.33,260,1500,1.,2.5),FANG-.31,.50,0,.3)
d=1.05;h=filt(noise(d),lambda f:bp(4300,.7)(f)+.55*bp(7600,.5)(f)+.35*bp(1500,.5)(f))*curve(d,[(0,0),(.03,1),(.2,.85),(.6,.4),(d,0)]);F.add(sweeping(h,.1,.5),FANG,.62,0,.45)
g=np.cumsum(np.interp(T(.8),[0,.12,.8],[88,122,58])*(1+.05*wander(.8,45,8)))/SR;gr=filt((2*(g%1)-1)*(.55+.45*np.sin(TAU*27*T(.8))),lambda f:bp(420,.7)(f)+.6*bp(1050,.5)(f)+.5*bp(130,.6)(f))*curve(.8,[(0,0),(.04,1),(.35,.7),(.8,0)]);F.add(np.tanh(gr*2.2),FANG+.02,.42,.2,.5)
F.add(drum(44,1.4,1.,21),FANG,.55,0,.4)
F.add(whoosh(.7,.12,240,700,1.),SMILE-.06,.26,-.2,.4)
# 눈: 얇은 쇳소리와 낮은 울림
F.add(whoosh(.36,.33,700,5200,.8,3.),GLARE-.33,.32,0,.3);F.add(ring(((1174,.8),(1760,.6),(2349,.6),(3520,.45),(5274,.3),(7040,.15)),1.9,2.6),GLARE,.17,0,.9);F.add(crack(.35,14,.6),GLARE,1,0,.4);F.add(drum(39,1.6,.9,22),GLARE,.62,0,.45)
for i,t in enumerate(CUT):F.add(sweeping(whoosh(.24,.05,2400,5200,1.,1.6),(-.7,.7,0)[i],(.5,-.5,0)[i]),t-.04,.62,0,.25);F.add(crack(.40,30+i,.35),t,1,(-.4,.4,0)[i],.2)
# 모으기 → 숨을 멈춘 틈 → 터짐
d=HOLD-CHARGE;F.add(buzz(d,90,340,6)*curve(d,[(0,.3),(d,1)]),CHARGE,.24,-.2,.2);F.add(whoosh(d,d-.004,300,6400,.9,1.6),CHARGE,.55,0,.15);F.add(crack(.5,41,.5),CHARGE,1,-.3,.2)
t=T(3.);boom=np.sin(TAU*np.cumsum(31+88*np.exp(-t*6))/SR)*np.exp(-t*1.7);F.add(np.tanh(boom*1.7),BLAST,.62,0,.15)
x=sweep(noise(2.4),lambda s,f:lp(9000*np.exp(-max(s,0)*2.6)+260,1.4)(f))*np.exp(-T(2.4)*2.1);F.add(np.stack([x,np.roll(sweep(noise(2.4),lambda s,f:lp(9000*np.exp(-max(s,0)*2.6)+260,1.4)(f))*np.exp(-T(2.4)*2.1),40)],1),BLAST,.62,0,.5);F.add(crack(.7,43),BLAST,1,.2,.5)
# 내려앉기 직전 빨려 들고, 쿵
F.add(whoosh(.72,.70,220,3000,1.,2.6),LAND-.70,.40,0,.2);F.add(drum(36,2.4,1.,50),LAND,.78,0,.45);F.add(crack(.55,51,1.),LAND,1,-.5,.5);F.add(whoosh(1.4,.03,900,1400,1.6,2.2),LAND,.35,0,.5)
# 떠오르는 빛과 이름표
r=np.random.default_rng(77);scale=[hz(s) for s in('D6','F6','A6','D7','F7','A7')]
for k in range(26):
    q=LAND+.25+5.2*(k/26)**1.35+r.uniform(0,.1);f=scale[r.integers(6)];F.add(ring(((f,1.),(f*2.76,.22)),1.1,6.),q,.035*(1-k/34),r.uniform(-.8,.8),1.)
F.add(drum(70,.9,1.,60),CARD,.34,-.3,.3);F.add(ring(((880,.7),(1318,.6),(2217,.5),(3520,.4),(5587,.25)),1.8,3.2),CARD,.13,-.3,.8);F.add(whoosh(.5,.06,3000,4200,1.),CARD,.16,-.3,.4)
effect=F.mix(1.9,6500);effect*=np.interp(np.arange(N)/SR,[0,1.7,2.1,FANG-.4,FANG,8.0,8.6,10.0,GLARE,HOLD,HOLD+.015,BLAST-.012,BLAST,20.,21.9],[1,.9,.55,.55,.72,.6,.6,.7,1,1,.10,.10,1,1,0])[:,None]

def save(x,name,peak,low):
    x=np.stack([filt(x[:,c],hp(low)) for c in(0,1)],1);x[:n_(.004)]*=np.linspace(0,1,n_(.004))[:,None]
    # 봉우리만 부드럽게 눌러 작은 스피커에서도 찢어지지 않게 한다
    e=np.abs(x).max(1);k=n_(.004);e=np.pad(e,(0,-len(e)%k)).reshape(-1,k).max(1);e=np.max([np.roll(e,s) for s in range(-2,3)],0);g=np.minimum(1,peak/np.maximum(e,1e-6))
    for i in range(1,len(g)):g[i]=min(g[i],g[i-1]+.012)
    x=x*np.interp(np.arange(len(x)),(np.arange(len(g))+.5)*k,g)[:,None];x=np.clip(x,-peak,peak);w=wave.open(str(TMP/(name+'.wav')),'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes());w.close()
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(TMP/(name+'.wav')),'-c:a','aac','-b:a','128k','-movflags','+faststart',str(OUT/f'dusk_{name}.m4a')],check=True)
    print(name,'눌린 정도',round(20*np.log10(g.min()),1),'dB');return x
save(music*db(-6.),'score',db(-6.5),45);save(effect*db(-5.5),'sfx',db(-6),42)
