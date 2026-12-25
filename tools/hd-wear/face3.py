"""표정 코스튬(얼굴 부위)을 그린다: python tools/hd-wear/face3.py [번호-이름…]     미리보기만: face3.py --look 저장할그림.png

눈·눈두덩·볼·입만 있는 겹 그림이라 어느 몸 색에도 얹는다. 단위는 body3와 같은 '칸'(메이플 도트 하나)이고 턱끝이 y=0이다.
메이플 얼굴처럼 보이게 하는 것: 눈 위의 굵고 납작한 검은 띠, 테두리 없이 아래가 빛나는 눈동자, 살구빛 눈두덩, 눈 바로 밑부터 턱까지 오는 큰 볼, 아주 작고 옅은 입.
가는 속눈썹이나 쌍꺼풀 선, 눈동자와 흰자의 테두리는 그리지 않는다. 넣으면 만화 얼굴이 된다. 안경 쓴 얼굴(038)만 받은 그림을 따라 짧은 속눈썹이 있는 큰 밤색 눈이다.
띠와 눈동자는 다른 그림처럼 반투명한 칸이 없고, 눈두덩과 볼은 몸 색이 비치도록 흐리다.
앞, 왼쪽 비스듬한 앞, 왼쪽 옆을 그리고 오른쪽은 뒤집는다. 짝눈(윙크)은 어느 쪽에서나 캐릭터의 오른쪽 눈을 감긴다. 뒤쪽 세 방향에는 그림이 없다.
"""
import json,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from body3 import BASE,K,N,OY,R,spline
BOOK=BASE/'wear.json';Q=6;TOP,LEFT,H,W=170,130,170,250                                      # 한 도트를 Q×Q로 나눠 그린다. 그리는 자리(도트)
INK=(22,15,26);SOOT=(78,66,82);LIP=(186,136,126);BLUSH=(250,130,158);HALO=(240,132,182);LID=(244,166,158);BROW=(214,130,122);STEPS=20
IRIS=[(0,(26,20,38)),(.24,(44,44,82)),(.36,(112,126,186)),(.48,(120,118,146)),(.55,(178,116,52)),(.68,(248,178,28)),(.84,(255,216,84)),(1,(255,246,190))]      # 위는 푸른 밤빛, 아래는 등불빛
CY=-9.7                                                                                 # 눈 가운데 높이
# 방향마다의 몸 자리(도트)와 이목구비: 눈은 (가운데 x, 반 너비, 바깥쪽 방향, 캐릭터의 어느 눈), 입 x, 입의 너비
VIEW={'front':(128*R,[(-7.6,5.0,-1,'R'),(7.6,5.0,1,'L')],0,1),'front-left':(84*R,[(5.0,3.7,-1,'R'),(19.4,5.3,1,'L')],11.4,.95),'left':(85*R,[(6.6,4.3,1,'L')],4.5,.7)}
class Pad:
    def __init__(s,name,turn=False):
        s.name=name;s.ox,s.eyes,s.mx,s.mw=VIEW[name];s.eyes=[(*e[:3],'RL'['RL'.index(e[3])^turn]) for e in s.eyes];y,x=np.mgrid[:H*Q,:W*Q]+.5;s.x=(x/Q+LEFT-s.ox)/K;s.y=(y/Q+TOP-OY)/K;s.c=np.zeros((H*Q,W*Q,3));s.on=np.zeros((H*Q,W*Q),bool);s.glow=np.zeros((H*Q,W*Q));s.tint=np.zeros((H*Q,W*Q,3));s.free=np.zeros((H*Q,W*Q),bool)
        a=np.asarray(Image.open(BASE/f'dots/light/stand-{name}.webp').convert('RGBA')).astype(int)[TOP:TOP+H,LEFT:LEFT+W];s.skin=np.kron((a[...,3]>0)&(a[...,:3].sum(-1)>200),np.ones((Q,Q),bool))&(s.y<.2)
    def put(s,m,c):s.c[m]=c if np.ndim(c)==1 else c[m];s.on|=m
    def shade(s,m,stops,t):
        """t(0~1)를 따라 색이 이어지는 면"""
        k=[a for a,_ in stops];v=np.stack([np.interp(t,k,[c[i] for _,c in stops]) for i in range(3)],-1);s.put(m,v)
    def mist(s,g,c):
        """몸 색이 비치는 색을 위에 얹는다. g는 진하기(0~1)"""
        s.tint=s.tint*(1-g[...,None])+np.array(c,float)*g[...,None];s.glow=s.glow+g-s.glow*g
    def blob(s,cx,cy,a,b,top,c,edge=.5,p=2.6):
        """모서리가 둥근 네모꼴의 흐린 면"""
        r=(abs((s.x-cx)/a)**p+abs((s.y-cy)/b)**p)**(1/p);q=np.clip((1-r)/edge,0,1);s.mist(top*q*q*(3-2*q),c)
    def line(s,pts,wide,c,keep=None):
        """굵기가 변하는 선. wide는 점마다의 굵기(칸)"""
        p=np.array(pts,float);n=len(p);t=np.linspace(0,n-1,160);q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]);i=np.minimum(t.astype(int),n-2);u=(t-i)[:,None];a,b,d,e=q[i],q[i+1],q[i+2],q[i+3]
        v=.5*(2*b+(d-a)*u+(2*a-5*b+4*d-e)*u*u+(3*b-a-3*d+e)*u**3);w=np.interp(t,np.linspace(0,n-1,len(wide)),wide)*K*Q/2;im=Image.new('1',(W*Q,H*Q));d=ImageDraw.Draw(im)
        for (x,y),r in zip(v,w):x,y=(x*K+s.ox-LEFT)*Q,(y*K+OY-TOP)*Q;d.ellipse((x-r,y-r,x+r,y+r),fill=1)
        m=np.array(im);s.put(m if keep is None else m&keep,c);return m
    def area(s,pts,smooth=True):
        p=np.array(pts,float);p=spline(p) if smooth else p;im=Image.new('1',(W*Q,H*Q));ImageDraw.Draw(im).polygon([((x*K+s.ox-LEFT)*Q,(y*K+OY-TOP)*Q) for x,y in p],fill=1);return np.asarray(im)
    def dots(s):
        """도트마다 색을 모은다"""
        f=lambda a:a.reshape(H,Q,W,Q,-1).sum((1,3));keep=s.on&(s.skin|s.free);n=f(keep)[...,0];on=n>=Q*Q*.5;c=f(s.c*keep[...,None])/np.maximum(n,1)[...,None];g=f(s.glow*s.skin)[...,0];t=f(s.tint*s.skin[...,None])/np.maximum(g,1e-6)[...,None];k=np.round(g/Q/Q*STEPS)/STEPS
        return c,on,np.where(on,0,k),t
def frame(p,e,tilt=0):cx,w,d,_=e;u=(p.x-cx)*d/w;return u,p.y-CY+tilt*u
def lid(p,e,y=0,tilt=0,top=.74,bend=.75):
    """살구빛 눈두덩과 그 위에 섞인 눈썹. 안쪽 위가 진하고 바깥쪽은 연보랏빛으로 풀린다"""
    cx,w,d,_=e;u,v=frame(p,e,tilt);ease=lambda q:(lambda k:k*k*(3-2*k))(np.clip(q,0,1));f=-4.0+y+bend*u*u
    p.mist(.22*ease((1.22-abs(u-.18))/.6)*ease((v-f+1.1)/1.2)*ease((f+4.0-v)/2.2),HALO);p.mist(top*ease((.98-abs(u+.10))/.62)*ease((v-f+1.0)/1.1)*ease((f+2.7-v)/2.0),LID)
    p.mist(.80*ease((.80-abs(u+.12))/.45)*ease(1.25-abs(v-f+.05)/.62),BROW)
def blush(p,e,top=.74):
    cx,w,d,_=e;x=cx+d*w*(.42 if p.name=='left' else .22);p.blob(x,-4.9,w*1.30,4.5,.34*top,HALO,.80);p.blob(x,-4.75,w*.90,3.1,top,BLUSH,.74)
def bar(p,e,T,B,tilt=0,ends=(-1,1.04),ash=.42):
    """눈 위의 굵은 검은 띠. T와 B는 윗선과 아랫선이고 안쪽 끝은 몸 색이 비치며 풀린다"""
    u,v=frame(p,e,tilt);z=.62*np.clip((u-.62)/(ends[1]-.62),0,1)**2;m=(u>ends[0])&(u<ends[1])&(v>T(u)+z*.35)&(v<B(u)-z);k=np.clip((u-ends[0])/max(ash,1e-6),0,1);h=np.clip((v-T(u))/np.maximum(B(u)-T(u),.1),0,1);p.mist(m*(k<.8)*(.28+.62*k),INK);p.put(m&(k>=.8),np.array(SOOT,float)+(np.array(INK,float)-SOOT)*np.clip(h*2.6+.25,0,1)[...,None])
def iris(p,e,top,tilt=0,low=0,look=0):
    """테두리 없이 아래가 빛나는 눈동자. top은 띠의 아랫선"""
    cx,w,d,_=e;rx=2.05+.17*w;x=p.x-cx-look*d;u,v=frame(p,e,tilt);v0=p.y-CY;b=3.55-low;r=(abs(x/rx)**2.7+abs((v0-.6)/(b-.6))**2.7)**(1/2.7);p.blob(cx+look*d,CY+b-.9,rx*1.35,2.0,.55,(255,206,92),.6,2.2)
    m=(r<1)&(v>top(u)-.3);t=(v0+1.4)/(b+1.4);p.shade(m,IRIS,t);side=m&(r>.80)&(t>.52)&(t<.86);p.put(side,(222,138,24))
    p.put(m&((abs(x/(rx*.40))**2.4+abs((v0-.25)/1.75)**2.4)<1),(28,20,34));p.put(m&(abs(x+.95*d*0+rx*.44)<rx*.24)&(abs(v0-.30)<.62),(255,255,255))
    p.put(m&(abs(x-rx*.36)<rx*.17)&(abs(v0-b+1.25)<.36),(255,252,226));p.put(m&(abs(x+rx*.18)<rx*.12)&(abs(v0-b+.75)<.28),(255,252,226))
def white(p,e,top,deep,tilt=0,tone=((186,180,206),(236,234,246),(255,255,255))):
    u,v=frame(p,e,tilt);B=deep*(1-np.clip(abs(u),0,1)**2.4);m=(abs(u)<.96)&(v>top(u)-.2)&(v<B);p.shade(m,[(0,tone[0]),(.4,tone[1]),(.75,tone[2])],(v-top(u))/np.maximum(deep-top(0),.2));return m
def open_eye(p,e,drop=0,tilt=0,low=0):
    """뜬 눈. drop만큼 띠가 내려오고 tilt만큼 바깥쪽이 올라간다"""
    inner=lambda u:np.where(u<0,1.15*u*u,0);T=lambda u:-2.62+drop+.60*abs(u)**2.2+inner(u);B=lambda u:-.88+drop+.35*u*u+inner(u)*.8
    lid(p,e,drop*.5,tilt*.8);white(p,e,B,2.0-low,tilt);iris(p,e,B,tilt,low);bar(p,e,T,B,tilt)
def shut_eye(p,e,up=1,y=.9,arch=1.35,tilt=0):
    """감은 눈. up이 1이면 웃는 눈(∩), -1이면 내리감은 눈"""
    c=lambda u:y-up*arch*(1-abs(u)**2.2)+(.55*arch if up>0 else -.2);T=lambda u:c(u)-.86*(1-.35*abs(u)**3);B=lambda u:c(u)+.74*(1-.35*abs(u)**3);lid(p,e,.55 if up>0 else 1.0,tilt);bar(p,e,T,B,tilt,(-.98,1.0),.34)
def blank_eye(p,e,drop=0,tilt=0,deep=2.7):
    """눈동자 없는 흰 눈. 아랫선은 가운데와 바깥쪽에만 있다"""
    T=lambda u:-2.30+drop+.25*u*u;B=lambda u:-.86+drop+.1*u*u;lid(p,e,drop*.5,tilt*.8);white(p,e,B,deep,tilt,((196,204,222),(214,240,246),(255,255,255)));u,v=frame(p,e,tilt);f=deep*(1-np.clip(abs(u),0,1)**2.4);p.put((u>-.62)&(u<.86)&(abs(v-f)<.44),INK);bar(p,e,T,B,tilt)
def mouth(p,pts,wide=(.45,.68,.68,.45),c=LIP,k=.74):
    """아주 작은 입"""
    m=np.mean([y for _,y in pts])-(.7 if p.name=='left' else 0);return p.line([(p.mx+x*p.mw*k,m+(y-np.mean([q for _,q in pts]))*k) for x,y in pts],wide,c)
def calm(p):
    for e in p.eyes:blush(p,e);open_eye(p,e)
    mouth(p,[(-1.9,-2.35),(-.8,-3.1),(.4,-3.1),(1.8,-2.45)])
def angry(p):
    for e in p.eyes:blush(p,e);blank_eye(p,e,.1,.42)
    s=p.mw;x=p.mx+.4;w,a,b=3.75*s,-6.1,2.3;box=lambda k:[(x-w+k,a+k),(x+w-k,a+k),(x+w-k,b-k),(x-w+k,b-k)];p.free|=p.area(box(-.1),False);p.put(p.area(box(0),False),INK);m=p.area(box(.95),False);g=.5+.5*np.cos((p.x-x)/w*np.pi*3.0);h=np.clip((p.y-a-2)/2.2,0,1)
    p.put(m,np.array((84,4,10),float)+(np.array((206,22,16),float)-(84,4,10))*(g*h)[...,None]);p.put(m&(p.y<a+2.0),(255,255,255))
def dazed(p):
    for e in p.eyes:
        cx,w,d,_=e;blush(p,e,.84);lid(p,e,.1,-.35,.34,.5);r=(abs(p.x-cx-.2*d)**2.4+abs(p.y-CY-.1)**2.4)**(1/2.4);p.put(r<1.95,INK);p.put(r<1.08,(255,255,255))
    mouth(p,[(-2.0,-3.0),(-.6,-3.05),(.7,-3.0),(2.0,-2.8)])
def kiss(p):
    for e in p.eyes:blush(p,e,.84);shut_eye(p,e)
    s=1 if p.name=='front' else -1;mouth(p,[(-s*1.0,-5.2),(s*.8,-5.1),(s*1.0,-4.2),(-s*.3,-3.55),(s*1.0,-2.9),(s*.8,-1.9),(-s*1.0,-1.8)],(.5,.66,.66,.6,.66,.66,.5),k=.88)
def cry(p):
    for e in p.eyes:
        cx,w,d,_=e;blush(p,e);x=cx+d*w*.14;h=w*.40;u=(p.x-x)/h;m=(abs(u)<1)&(p.y>CY+1)&(p.y<-1.1-.9*u*u);p.shade(m,[(0,(206,242,255)),(.3,(120,214,250)),(.75,(56,186,240)),(1,(36,140,186))],(p.y-CY-1)/7.4);p.put(m&(abs(u+.42)<.20)&(p.y<-3.4),(236,252,255));p.put(m&(u>.62),(98,200,244))
        shut_eye(p,e,1,.75,.7,-.12)
    w=2.2*p.mw;x=p.mx-(1.1 if p.name=='left' else 0);m=(abs(p.x-x)<w)&(p.y>-5.1)&(p.y<-.35);p.put(m,(176,128,116));q=(abs(p.x-x)<w-.75)&(p.y>-4.2)&(p.y<-.35);p.shade(q,[(0,(214,116,96)),(.5,(246,160,132)),(1,(252,184,158))],(p.y+4.2)/3.6)
def hurt(p):
    for e in p.eyes:blush(p,e);open_eye(p,e,.55,.72,.25)
    mouth(p,[(-2.2,-2.4),(-1.3,-3.1),(.2,-3.1),(1.3,-3.25),(1.9,-2.3)])
def smile(p):
    for e in p.eyes:blush(p,e,.84);shut_eye(p,e)
    mouth(p,[(-2.1,-3.45),(-1.0,-2.6),(.8,-2.6),(2.1,-3.45)])
def asleep(p):
    for e in p.eyes:blush(p,e);shut_eye(p,e,-1,.35,.6)
    mouth(p,[(-1.3,-2.2),(-.3,-3.3),(.3,-3.3),(1.3,-2.2)])
def fedup(p):
    for e in p.eyes:blush(p,e);blank_eye(p,e,.25,0,2.55)
    mouth(p,[(-1.3,-4.1),(-1.1,-3.1),(-.2,-2.5),(1.4,-2.55)])
def wink(p):
    for e in p.eyes:
        blush(p,e,.84);(shut_eye if e[3]=='R' else open_eye)(p,e)
    mouth(p,[(-2.1,-3.45),(-1.0,-2.6),(.8,-2.6),(2.1,-3.45)])
def doll_eye(p,e):
    """크고 짙은 밤색 눈. 띠의 바깥 끝이 올라가고 위에 짧은 속눈썹 두 개가 있다. 안경 쓴 얼굴에만 쓴다"""
    cx,w,d,_=e;u,v=frame(p,e);T=lambda u:-3.55+1.15*abs(u)**2+np.where(u<0,1.0*u*u,0);B=lambda u:-2.25+1.25*u*u+np.where(u<0,.75*u*u,0);p.blob(cx+d*w*.18,CY-2.9,w*1.05,2.2,.50,LID,.75);white(p,e,B,2.9,0);rx=min(.66*w,3.15);x=p.x-cx+.15*d;y=p.y-CY-.35;r=(abs(x/rx)**2.4+abs(y/3.55)**2.4)**(1/2.4);m=(r<1)&(v>B(u)-.4)
    p.shade(m,[(0,(20,12,16)),(.34,(46,27,32)),(.58,(78,46,48)),(.80,(128,82,76)),(1,(184,136,124))],(y+2.8)/6.2);p.put(m&(r>.86),(34,20,25));p.put(m&((abs(x/(rx*.48))**2.4+abs((y+.2)/1.75)**2.4)<1),(18,11,15));p.put(m&(abs(x-rx*.36)<rx*.27)&(abs(y+1.15)<.80),(255,255,255));p.put(m&(abs(x+rx*.42)<rx*.15)&(abs(y-1.95)<.38),(240,206,196))
    bar(p,e,T,B,0,(-1,1.04),.30);X=lambda k:cx+d*w*k;p.line([(X(.82),CY-1.75),(X(1.02),CY-1.75),(X(1.20),CY-2.5)],(1.5,1.15,.25),INK)
    for k in(.10,.50):p.line([(X(k),CY-2.9),(X(k+.03),CY-3.6),(X(k+.09),CY-4.45)],(.9,.62,.2),INK)
def lens(p,e):
    """가는 은테 안경의 한쪽 알과 다리"""
    cx,w,d,_=e;side=p.name=='left';a=(w*.80 if side else w*1.10+.25);x,y=p.x-cx+(.7 if side else 0),p.y-CY-.30;r=(abs(x/a)**2.4+abs(y/4.75)**2.4)**(1/2.4);k=np.hypot(x,y)/np.maximum(r,1e-6);g=(r-1)*k;p.mist((r<1)*.10,(255,255,255));p.mist((r<.95)*(abs(x*.8+y+1.9)<.62)*.55,(255,255,255));p.free|=abs(g)<.6;rim=abs(g)<.36;lit=np.clip(.5-(x*.5+y)/6,0,1);p.shade(rim,[(0,(142,136,156)),(.45,(188,184,202)),(1,(236,235,244))],lit);p.put(rim&(g>.08)&(lit<.75),(112,106,126))
    o=cx-(.7 if side else 0)+d*a;end={'front':o+d*2.6,'left':20.4}.get(p.name,o+d*(3.4 if d>0 else 1.0));p.line([(o,CY-.9),((o+end)/2,CY-1.25),(end,CY-1.5)],(.80,.70,.62),(118,112,132));p.line([(o,CY-1.05),((o+end)/2,CY-1.4),(end,CY-1.62)],(.34,.30,.24),(222,220,232))
def glasses(p):
    for e in p.eyes:
        blush(p,e,.62);doll_eye(p,e);cx,w,d,_=e
        for k in(-.42,-.05,.32):x=cx+d*w*.2+k*w*.62;p.line([(x+.38,-4.75),(x-.38,-3.65)],(.34,.30),(232,104,136))
    if p.name!='left':(a,b)=p.eyes;l,r=a[0]+a[1]*1.10+.25,b[0]-b[1]*1.10-.25;q=[(l,CY-.5),((l+r)/2,CY-1.25),(r,CY-.5)];p.line(q,(.72,.62,.72),(118,112,132));p.line([(x,y-.1) for x,y in q],(.3,.26,.3),(222,220,232))
    for e in p.eyes:lens(p,e)
    mouth(p,[(-1.0,-2.7),(0,-2.45),(1.0,-2.7)],(.4,.66,.4))
MIST=[(0,(30,30,38)),(.24,(58,72,80)),(.46,(88,112,118)),(.70,(146,172,172)),(1,(214,228,224))]      # 메롱 얼굴(043)의 물빛 도는 회색 눈동자
def misty_eye(p,e):
    """반쯤 뜬 회청색 눈. 띠가 두껍고 바깥 끝에 짧은 속눈썹 두 개가 옆으로 뻗는다. 메롱 얼굴에만 쓴다"""
    cx,w,d,_=e;u,v=frame(p,e);T=lambda u:-3.35+.95*abs(u)**2.2+np.where(u<0,.9*u*u,0);B=lambda u:-1.45+.75*u*u+np.where(u<0,.5*u*u,0);p.blob(cx+d*w*.30,CY-2.6,w*1.25,2.3,.52,(238,160,212),.8);white(p,e,B,2.75,0,((198,196,214),(240,240,248),(255,255,255)));rx=min(.62*w,3.0);x=p.x-cx+.10*d;y=p.y-CY-.35;r=(abs(x/rx)**2.6+abs(y/3.05)**2.6)**(1/2.6);m=(r<1)&(v>B(u)-.4)
    p.shade(m,MIST,(y+2.0)/4.9);p.put(m&(r>.84)&(y<1.6),(48,58,68));p.put(m&((abs(x/(rx*.42))**2.4+abs((y+.25)/1.35)**2.4)<1),(24,26,34));p.put(m&(abs(x+rx*.46)<rx*.24)&(abs(y+.72)<.62),(255,255,255));p.put(m&(abs(x-rx*.30)<rx*.30)&(abs(y-1.95)<.36),(240,248,246))
    bar(p,e,T,B,0,(-1,1.04),.26);X=lambda k:cx+d*w*k;q=(u>.10)&(u<.86)&(abs(v-2.75*(1-abs(u)**2.4)-.1)<.34);p.mist(q*.62,(92,82,104))
    for a,b,h in((.80,1.30,-1.05),(.84,1.20,.05)):p.line([(X(a),CY-1.45+(.3 if h>-1 else 0)),((X(a)+X(b))/2,CY-1.1+(h+1.05)*.35),(X(b),CY+h)],(1.25,.85,.22),INK)
def tongue(p):
    """한쪽 입꼬리로 혀를 살짝 내민 얼굴"""
    for e in p.eyes:cx,w,d,_=e;p.blob(cx+d*w*(.42 if p.name=='left' else .25),-4.7,w*1.25,3.9,.62,(250,146,214),.86);misty_eye(p,e)
    s=p.mw;x=p.mx+(1.5 if p.name=='left' else 0);dark=(96,34,48);a=(p.x-x-1.45*s)/(1.75*s);b=(p.y+3.35)/1.55;r=np.hypot(a,b);top=p.y<-2.35;p.put((r<1)&top,(150,44,66));m=(np.hypot(a*1.42,(p.y+3.2)/1.05)<1)&top;p.shade(m,[(0,(250,142,148)),(.6,(236,96,112)),(1,(206,66,88))],(p.y+4.3)/2.0)
    p.line([(x-2.7*s,-3.35),(x-2.0*s,-2.55),(x-.2*s,-2.3),(x+1.7*s,-2.35),(x+3.1*s,-2.95)],(.3,.62,.74,.70,.42),dark)
FACES={'027-calm':calm,'028-angry':angry,'029-dazed':dazed,'030-kiss':kiss,'031-cry':cry,'032-hurt':hurt,'033-smile':smile,'034-asleep':asleep,'035-fedup':fedup,'036-wink':wink,'038-silver-glasses':glasses,'043-tongue':tongue}
def draw(name):
    """방향 → 그린 판. 오른쪽을 보는 두 장은 왼쪽 판에서 두 눈의 이름만 바꿔 그린 뒤 뒤집는다"""
    o={}
    for v in VIEW:
        for q,turn in((v,False),(v.replace('left','right'),True))[:1 if v=='front' else 2]:o[q]=Pad(v,turn);FACES[name](o[q])
    return o
def table(c,n=48):
    """그림에 쓴 색을 n가지로 모은다. 많이 쓴 넓은 면의 색부터 둔다"""
    q=Image.fromarray(c.round().clip(0,255).astype('uint8')[None]).quantize(n,Image.Quantize.MEDIANCUT,kmeans=4);return np.unique(np.array(q.getpalette()[:n*3],float).reshape(-1,3),axis=0)
def render(name):
    """방향 → 512칸 그림"""
    D={v:p.dots() for v,p in draw(name).items()};P=table(np.concatenate([c[on] for c,on,_,_ in D.values()]));out={}
    for v,(c,on,g,t) in D.items():
        a=np.zeros((N,N,4),'uint8');b=np.zeros((H,W,4),'uint8');b[on,:3]=P[((c[on][:,None]-P)**2).sum(-1).argmin(-1)];b[on,3]=255;q=g>0;b[q,:3]=(t[q]/12).round().clip(0,21)*12;b[q,3]=(g[q]*255).round();a[TOP:TOP+H,LEFT:LEFT+W]=b;out[v]=a[:,::-1] if 'right' in v else a
    return out
def look(path,names=None,skin='pale',hair='024-black-bob',view='front-right',cols=5,k=1.6,only=False):
    """표정을 한 장에 모아 본다"""
    G=BASE.parents[2]/'dev/img/innkeeper';op=lambda f:Image.open(G/f'{f}.webp').convert('RGBA');names=names or list(FACES);w,h=(int(200*k),int(180*k)) if only else (int(290*k),int(280*k));box=(156,160,356,340) if only else (111,66,401,346);o=Image.new('RGB',(w*cols,h*-(-len(names)//cols)),(206,218,202))
    with ProcessPoolExecutor(4) as pool:F=list(pool.map(render,names))
    for i,f in enumerate(F):
        t=Image.new('RGBA',(N,N))
        for g in(f'{hair}/behind-{view}',f'{skin}/body-{view}',None,f'{hair}/wear-{view}'):
            if g is None:t.alpha_composite(Image.fromarray(np.ascontiguousarray(f[view])))
            elif (G/f'{g}.webp').exists():t.alpha_composite(op(g))
        t=t.crop(box).resize((w,h),Image.LANCZOS);o.paste(t,(i%cols*w,i//cols*h),t)
    o.save(path)
def main(*names):
    """도트를 저장하고 게임 그림과 목록까지 만든다. 이어서 tools/prep-assets.py를 돌린다"""
    book=json.loads(BOOK.read_text(encoding='utf-8'));names=names or list(FACES);book.update({n:dict(part='얼굴',slot='face',id='costume-'+n[:3],draw='face3') for n in names});BOOK.write_text(json.dumps(dict(sorted(book.items())),ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    with ProcessPoolExecutor(4) as pool:
        for n,F in zip(names,pool.map(render,names)):
            d=BASE/'dots'/n;d.mkdir(parents=True,exist_ok=True)
            for f in d.glob('*.webp'):f.unlink()
            for v,a in F.items():Image.fromarray(np.ascontiguousarray(a)).save(d/f'wear-{v}.webp',lossless=True,exact=False)
    import export3;print(export3.main(*names));export3.listing()
if __name__=='__main__':
    look(sys.argv[2],sys.argv[3:]) if sys.argv[1:2]==['--look'] else main(*sys.argv[1:])
