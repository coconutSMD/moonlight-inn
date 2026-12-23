"""옷을 덧그릴 자세 밑그림. 모든 옷이 같은 24자세를 쓴다.

python tools/hd-wear/poses.py [bare|plum] → art/player/template/poses-<이름>-1~4.png
한 장은 1536×1024px, 3칸×2줄, 한 칸 512px. 발밑 중심은 칸 안 (256, 474), 배경은 #FF00FF.
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ART=Path(__file__).resolve().parents[2]/'art/player'
RIG=json.loads((ART/'hd/rig/rig.json').read_text())['clips']
K=4;W,H=256,256
V=lambda *a:np.array(a,float)
LINE=V(48,24,28);BODY=V(0,112,0)
# 몸은 옷에 없는 초록으로 칠해, 받은 그림에서 옷만 떼어 낸다
SKIN=(V(96,255,96),V(0,236,0),V(0,196,0));CREAM=(V(255,250,240),V(238,229,220),V(203,190,192));PLUM=(V(176,108,128),V(146,82,103),V(108,55,78))
class C:
    def __init__(s):s.a=np.zeros((H*K,W*K,4))
    def put(s,box,al,col):
        y0,y1,x0,x1=box;d=s.a[y0:y1,x0:x1];al=np.clip(al,0,1)[...,None]
        d[...,:3]=col*al+d[...,:3]*(1-al);d[...,3:]=al+d[...,3:]*(1-al)
def grid(lo,hi):
    x0,y0=np.maximum(0,np.floor(lo*K)).astype(int);x1=min(W*K,int(hi[0]*K)+1);y1=min(H*K,int(hi[1]*K)+1)
    y,x=np.mgrid[y0:y1,x0:x1];return (y0,y1,x0,x1),(x+.5)/K,(y+.5)/K
def curve(pts,n=26):
    t=np.linspace(0,1,n)[:,None];p=[np.array(q,float) for q in pts]
    if len(p)==2:return p[0]*(1-t)+p[1]*t
    if len(p)==3:return p[0]*(1-t)**2+2*p[1]*t*(1-t)+p[2]*t*t
    return p[0]*(1-t)**3+3*p[1]*t*(1-t)**2+3*p[2]*t*t*(1-t)+p[3]*t**3
def tube(P,R,flat0=False,flat1=False):
    """곡선 P를 따라 폭 R인 관. sd, t(0~1), u(-1~1), 법선 방향"""
    m=R.max()+3;box,x,y=grid(P.min(0)-m,P.max(0)+m)
    best=np.full(x.shape,1e9);T=np.zeros(x.shape);S=np.zeros(x.shape);n=len(P)
    for i in range(n-1):
        a,b=P[i],P[i+1];d=b-a;L=d@d+1e-9
        q=((x-a[0])*d[0]+(y-a[1])*d[1])/L;qc=np.clip(q,0,1)
        dx=x-a[0]-qc*d[0];dy=y-a[1]-qc*d[1];D=np.hypot(dx,dy);k=D<best
        best=np.where(k,D,best);T=np.where(k,(i+qc)/(n-1),T);S=np.where(k,np.sign(d[0]*dy-d[1]*dx),S)
    r=np.interp(T,np.linspace(0,1,n),R);sd=best-r
    if flat0:
        d=P[1]-P[0];d/=np.hypot(*d);sd=np.maximum(sd,-((x-P[0][0])*d[0]+(y-P[0][1])*d[1]))
    if flat1:
        d=P[-1]-P[-2];d/=np.hypot(*d);sd=np.maximum(sd,(x-P[-1][0])*d[0]+(y-P[-1][1])*d[1])
    i=np.clip((T*(n-1)).astype(int),0,n-2);d=(P[1:]-P[:-1]);d/=np.hypot(d[:,0],d[:,1])[:,None]+1e-9
    u=S*best/np.maximum(r,.1);light=(-d[i,1]*u)*-.55+(d[i,0]*u)*-.83
    return dict(box=box,sd=sd,t=T,u=u,l=light)
A=lambda sd,s=K/1.4:np.clip(.5-sd*s,0,1)
def tone(l,c,lo=-.42,hi=.5):
    a=np.clip((l-hi)*9+.5,0,1)[...,None];b=np.clip((lo-l)*9+.5,0,1)[...,None]
    return c[1]*(1-a)*(1-b)+c[0]*a+c[2]*b
def mix(a,b,m):m=np.clip(m,0,1)[...,None];return a*(1-m)+b*m
def ell(c,center,rx,ry,ang=0,col=SKIN,ex=2,line=1.15,head=False):
    m=max(rx,ry)*1.15+3;box,x,y=grid(center-m,center+m);ca,sa=np.cos(ang),np.sin(ang)
    X=((x-center[0])*ca+(y-center[1])*sa)/rx;Y=(-(x-center[0])*sa+(y-center[1])*ca)/ry
    q=(abs(X)**ex+abs(Y)**ex+1e-9)**(1/ex);sd=(q-1)*min(rx,ry)
    c.put(box,A(sd-line),BODY)
    if head:
        dark=((X+.13)**2+(Y+.12)**2)**.5;lt=((X-.12)**2+(Y-.13)**2)**.5
        col2=mix(np.broadcast_to(SKIN[1],x.shape+(3,)),SKIN[2],(dark-.90)*14);col2=mix(col2,V(0,170,0),(dark-1.0)*14)
        col2=mix(col2,V(70,250,70),(lt-.93)*14);g=np.hypot((X+.52)*.75+(Y+.71)*.62,((Y+.71)*.75-(X+.52)*-.45*-1)*3.2)
        s=np.maximum(abs((X+.5)*.88-(Y+.72)*.47)-.11,0)**2+((X+.5)*.47+(Y+.72)*.88)**2*1.0
        col2=mix(col2,V(110,255,110),(.022-s**.5)*70);c.put(box,A(sd),col2)
    else:c.put(box,A(sd),tone(-.55*X-.83*Y,col))
def seg(R,ps):return np.interp(np.linspace(0,1,26),ps,R)
def soft(t,col):
    """다리 명암. 굽은 안쪽에 모서리가 생기지 않게 가장자리만 어둡게 한다."""
    return mix(np.broadcast_to(col[1],t['sd'].shape+(3,)),col[2],(t['sd']+3.4)/3*(t['l']<0))
def leg(c,hip,knee,foot,far,rigid,ang=0,toe=1.5):
    col=SKIN if not far else (SKIN[1],V(0,214,0),V(0,180,0))
    an=foot+V(toe-2.5 if toe else 0,-5)
    if rigid:
        for a,b in((hip,knee),(knee,an)):
            t=tube(curve((a,b)),seg((8.6,8.6),(0,1)));c.put(t['box'],A(t['sd']-1.15),BODY);c.put(t['box'],A(t['sd']),soft(t,col))
    else:
        t=tube(curve((hip,knee*2-(hip+an)/2,an)),seg((9.6,8.8,7.6),(0,.5,1)));c.put(t['box'],A(t['sd']-1.15),BODY)
        c.put(t['box'],A(t['sd']),soft(t,col))
    ell(c,foot+V(toe,0),12,6.3,ang,col)
def sleeve_col(t,rib=True):
    T,u=t['t'],t['u'];b=tone(t['l'],PLUM)
    b=mix(b,PLUM[2],(.055-abs(((T*5.2+.10*u*u)%1)-.5))*14*(T<.72)*(T>.25)*.45)   # 뜨개 결
    b=mix(b,PLUM[2],(.035-abs(T-.75))*60*.9)
    cuff=T>.75;b=mix(b,PLUM[2],cuff*(np.sin(u*17)>.45)*.75);return b
def arm(c,sh,el,ha,far,rigid,body=None,wear=True):
    d=ha-el;d=d/(np.hypot(*d)+1e-6)
    if rigid:
        m=el
        for a,b,f in((sh,m,0),(m,ha-d*2.5,1)):
            t=tube(curve((a,b)),seg((7.8,7.8),(0,1)));c.put(t['box'],A(t['sd']-1.15),LINE)
            t['t']=t['t']*.5+.5*f;c.put(t['box'],A(t['sd']),sleeve_col(t))
        ell(c,ha+d*3,6.8,6.8);return
    o=el-(sh+ha)/2;o*=min(1,5/(np.hypot(*o)+1e-6))                      # 많이 굽혀도 접힌 곳이 뾰족해지지 않게
    P=curve((sh,(sh+ha)/2+o*2,ha))
    ell(c,ha+d*2.6,6.9,6.9)
    if not wear:
        t=tube(P,seg((7.4,7.4,6.6),(0,.5,1)));keep=1
        if body is not None:keep=np.maximum(np.clip((t['t']-.4)*5,0,1),1-body(t['box']))        # 어깨에는 선을 긋지 않는다
        c.put(t['box'],A(t['sd']-1.15)*keep,BODY);c.put(t['box'],A(t['sd']),tone(t['l'],SKIN) if body is None else mix(np.broadcast_to(SKIN[1],t['sd'].shape+(3,)),tone(t['l'],SKIN),(t['t']-.25)*4))
        ell(c,ha+d*2.6,6.9,6.9,line=0);return
    t=tube(P,seg((9.0,9.0,8.4,8.8,8.0,8.2),(0,.3,.55,.72,.78,1)),flat1=True)
    keep=1 if far or body is None else np.clip((t['t']-.26)*6,0,1)        # 어깨 쪽 외곽선은 몸통과 이어진다
    if body is not None and not far:
        # 몸통 바깥에서는 외곽선을 그대로, 몸통 위에서는 솔기로
        by=body(t['box']);keep=np.maximum(keep,1-by)
    c.put(t['box'],A(t['sd']-1.15)*keep,LINE);c.put(t['box'],A(t['sd']),sleeve_col(t))
GL=["....###.####","......#.#...","......#.#...","......#.#...","..#...#.#...","...###..####"]
def torso(c,hip,neck,bend,hem,rigid,sq,slope=.09,mark=.12,wear=True,side=False):
    mid=(hip+neck)/2+bend;P=curve((hip+V(0,6),mid*2-(hip+neck)/2,neck))
    if rigid:P=curve((hip+V(0,6),neck))
    s=1 if rigid else sq
    R=seg((17.2,16.8,15.6,15.6,10.5,9.4),(0,.15,.5,.74,.86,1))*s
    if not wear:R=seg((17.2,16.8,15.0,14.2,12.8,10.6,9.4,9.4) if side else (17.2,16.8,15.6,16.4,18.4,14.6,10,9.4),(0,.15,.5,.68,.77,.86,.93,1))*s   # 드러난 어깨가 목으로 이어진다
    S=P[4:] if wear else P[9:];t=tube(S,R[-len(S):],flat0=wear);keep=1
    if not wear:                                                          # 먼저 그린 먼 팔의 어깨 위에는 선을 긋지 않는다
        y0,y1,x0,x1=t['box'];under=c.a[y0:y1,x0:x1];keep=1-(under[...,1]>150)*(under[...,3]>.9)*(t['t']>.55)
    c.put(t['box'],A(t['sd']-1.15)*keep,BODY);c.put(t['box'],A(t['sd']),tone(t['l'],SKIN,-.6,.65))
    if not wear:
        full=np.zeros((H*K,W*K));y0,y1,x0,x1=t['box'];full[y0:y1,x0:x1]=A(t['sd']+.4)
        return lambda q:full[q[0]:q[1],q[2]:q[3]]
    G=P.copy();G[0]=G[0]+V(0,2.5)
    if not rigid:G+=hem*(np.clip(1-np.linspace(0,1,26)/.55,0,1)**1.6)[:,None]
    g=tube(G,(seg((20.6,19.6,17.9,17.2,12.6,10.2),(0,.14,.5,.74,.86,1)))*s,flat0=True)
    T,u=g['t'],g['u'];top=.80-slope*u;sd=np.maximum(g['sd'],(T-top)*48)
    c.put(g['box'],A(sd-1.15),LINE)
    b=tone(g['l'],CREAM,-.62,.7);w=np.arcsin(np.clip(u,-1,1))
    b=mix(b,CREAM[2],(.10-abs(((w*4.6)%1)-.5))*7*.55)
    b=mix(b,CREAM[2],(.012-abs(T-.115))*140);b=mix(b,CREAM[2],(T<.11)*(np.sin(w*30)>.5)*.6)
    if not rigid:                                                         # 휘는 쪽에 생기는 큰 주름
        k=(neck[0]-hip[0])/14+bend[0]/7
        for q,a in((.30,.10),(.46,.08)):
            b=mix(b,CREAM[2],(.016-abs(T-q-a*np.sign(k)*u))*90*np.clip(abs(k)-.15,0,1)*np.clip((u*np.sign(k)-.05)*3,0,1))
    b=mix(b,PLUM[1],(T-(top-.055))*70)
    gx=((w-(9 if mark is None else mark))/.62*12).astype(int);gy=((.655-T)/.13*6);ok=(mark is not None)&(gx>=0)&(gx<12)&(w>(mark or 0))&(gy>=0)&(gy<6)
    G2=np.array([[ch=='#' for ch in r] for r in GL]);b=mix(b,PLUM[2],np.where(ok,G2[np.clip(gy.astype(int),0,5),np.clip(gx,0,11)],0))
    c.put(g['box'],A(sd),b)
    full=np.zeros((H*K,W*K));y0,y1,x0,x1=g['box'];full[y0:y1,x0:x1]=A(sd+.4)
    return lambda q:full[q[0]:q[1],q[2]:q[3]]
KEYS=['hx','hy','nx','ny','bx','hdx','hdy','hda','hsq','sq','nhx','nhy','nex','ney','fhx','fhy','fex','fey','nfx','nfy','ffx','ffy','nfa','ffa']
REST=dict(hx=128,hy=205,nx=128,ny=160,bx=0,hdx=130,hdy=96,hda=0,hsq=1,sq=1,nhx=104,nhy=194,nex=106,ney=183,fhx=151,fhy=194,fex=149,fey=183,nfx=116,nfy=231,ffx=140,ffy=231,nfa=0,ffa=0)
def P(**k):return {**REST,**k}
crouch=P(hy=213,ny=174,hdy=113,hsq=.94,sq=1.07,nhx=97,nhy=203,nex=98,ney=192,fhx=158,fhy=203,fex=157,fey=192)
CL={
 'idle':(2.4,[(0,P()),(.5,P(hy=206.2,ny=162.6,hdy=99,hda=.012,hsq=.985,sq=1.03,nhx=102,nhy=196,fhx=153,fhy=196,nex=103.5,fex=151.5)),(1,P())]),
 'attack':(1.35,[(0,P()),
   (.26,P(hx=121,hy=208,nx=116,ny=166,bx=-2,hdx=115,hdy=103,hda=-.10,hsq=.97,sq=1.04,nhx=85,nhy=188,nex=92,ney=184,fhx=148,fhy=181,fex=147,fey=188,nfx=109,ffx=143,ffy=231)),
   (.34,P(hx=120,hy=209,nx=114,ny=167,bx=-2,hdx=113,hdy=104,hda=-.12,hsq=.96,sq=1.05,nhx=82,nhy=187,nex=90,ney=184,fhx=149,fhy=180,fex=147,fey=188,nfx=109,ffx=143)),
   (.42,P(hx=138,hy=208,nx=147,ny=168,bx=2.5,hdx=152,hdy=106,hda=.13,hsq=1.03,sq=.97,nhx=184,nhy=179,nex=162,ney=180,fhx=134,fhy=190,fex=146,fey=191,nfx=110,ffx=158,ffa=0,nfa=.25,nfy=229)),
   (.56,P(hx=137,hy=208,nx=145,ny=167,bx=2,hdx=149,hdy=104,hda=.09,hsq=1,sq=.98,nhx=180,nhy=180,nex=159,ney=181,fhx=135,fhy=191,fex=146,fey=191,nfx=110,ffx=158,nfa=.2,nfy=229.5)),
   (.80,P(hx=127,hy=206,nx=126,ny=162,hdx=127,hdy=98,hda=-.02,nhx=103,nhy=193,nfx=115,ffx=141)),(1,P())]),
 'jump':(1.5,[(0,P()),(.20,crouch),(.27,crouch),
   (.36,P(hy=189,ny=140,hdy=73,hsq=1.05,sq=.94,nhx=101,nhy=172,nex=103,ney=161,fhx=156,fhy=172,fex=154,fey=161,nfy=222,ffy=222,nfa=.5,ffa=.5)),
   (.50,P(hy=178,ny=134,hdy=70,hda=.03,hsq=1.0,nhx=88,nhy=143,nex=97,ney=151,fhx=170,fhy=143,fex=160,fey=151,nfx=112,nfy=203,ffx=146,ffy=200,nfa=.1,ffa=-.1)),
   (.64,P(hy=187,ny=142,hdy=76,hsq=1.02,sq=.97,nhx=86,nhy=147,nex=96,ney=153,fhx=172,fhy=147,fex=161,fey=153,nfy=218,ffy=218,nfa=.15,ffa=.1)),
   (.70,P(hy=203,ny=159,hdy=94,hsq=1.01,nhx=90,nhy=168,nex=97,ney=172,fhx=167,fhy=168,fex=160,fey=172)),
   (.77,P(hy=214,ny=176,hdy=116,hsq=.92,sq=1.09,nhx=95,nhy=203,nex=96,ney=191,fhx=160,fhy=203,fex=159,fey=191,nfx=113,ffx=143)),
   (.90,P(hy=203.5,ny=158,hdy=93.5,hsq=1.01)),(1,P())])}
def sample(clip,x,lin=False):
    ks=clip[1];ts=np.array([k[0] for k in ks]);x=x%1;o={}
    i=max(0,min(len(ts)-2,int(np.searchsorted(ts,x,'right')-1)));h=ts[i+1]-ts[i];q=(x-ts[i])/h
    for k in KEYS:
        v=[a[1][k] for a in ks]
        if lin:o[k]=v[i]+(v[i+1]-v[i])*q;continue
        def slope(j):                                                      # 넘침 없는 부드러운 보간
            if j in(0,len(ts)-1):return 0
            a=(v[j]-v[j-1])/(ts[j]-ts[j-1]);b=(v[j+1]-v[j])/(ts[j+1]-ts[j]);return 0 if a*b<=0 else 2*a*b/(a+b)
        m0,m1=slope(i)*h,slope(i+1)*h
        o[k]=(2*q**3-3*q*q+1)*v[i]+(q**3-2*q*q+q)*m0+(-2*q**3+3*q*q)*v[i+1]+(q**3-q*q)*m1
    return o

# 방향별: 머리 반폭, 몸 폭, 비스듬한 목둘레의 기울기, 가슴 글자 위치
VIEW={'front':(67.5,1.22,.09,-.02),'front-right':(61.5,1,.09,.12),'right':(57,.96,.03,None),
      'back-right':(61.5,1,-.06,None),'back':(67.5,1.22,-.09,None)}
HIT=P(hx=125,hy=208,nx=116,ny=167,bx=3,hdx=108,hdy=105,hda=-.2,hsq=.98,nhx=84,nhy=180,nex=93,ney=184,fhx=149,fhy=178,fex=143,fey=187,nfx=116,ffx=146,ffy=228,ffa=-.35)
MID=P(hx=130,hy=209,nx=132,ny=168,hdx=135,hdy=106,hda=.02,nhx=146,nhy=186,nex=128,ney=187,fhx=146,fhy=187,fex=152,fey=186,nfx=109,ffx=152,ffy=228,ffa=-.2)
TOE={'front':0,'front-right':1.5,'right':1.5,'back-right':0,'back':0}
# 이름, (동작, 프레임) 또는 자세
POSES=[
 ('서기 정면',('standing',0)),('서기 옆',('standing',2)),('서기 비스듬한 뒤',('standing',3)),
 ('서기 뒤',('standing',4)),('공격 중간',MID),('피격',HIT),
 ('서기 비스듬한 앞',('idle',0)),('공격 준비',('attack',.34)),('공격',('attack',.43)),
 ('움츠림',('jump',.23)),('뛰어오름',('jump',.37)),('공중',('jump',.52)),
 ('걷기 1',('walk',0)),('걷기 2',('walk',6)),('걷기 3',('walk',12)),
 ('걷기 4',('walk',18)),('쓸기 시작',('sweep-start',10)),('쓸기 중간',('sweep-start',16)),
 ('쓸기 끝',('sweep-start',23)),('춤 1',('dance1',11)),('춤 2',('dance2',11)),
 ('춤 3',('dance3',11)),('만세 뛰기',('dance4',5)),('만세',('dance4',11))]

def limbs(p):
    """비스듬한 앞모습 자세를 관절로 바꾼다."""
    hip,neck=V(p['hx'],p['hy']),V(p['nx'],p['ny']);ax=neck-hip;ax/=np.hypot(*ax);n=V(-ax[1],ax[0]);b=neck-ax*11.5
    side=lambda k,s:dict(sh=b+n*14.2*s,el=V(p[k+'ex'],p[k+'ey']),ha=V(p[k+'hx'],p[k+'hy']),hip=hip+V(8.4*s,0),foot=V(p[k+'fx'],p[k+'fy']),a=p[k+'fa'],kn=None)
    return dict(view='front-right',hip=hip,neck=neck,bend=V(p['bx'],0),head=V(p['hdx'],p['hdy']),ha=p['hda'],q=p['hsq'],sq=p['sq'],near=side('n',-1),far=side('f',1))

def archer(t):
    """활을 들어(0) 턱 밑까지 시위를 당기는(1) 옆모습. 손의 자리는 dev/index.html의 archerJoints와 같은 식이다."""
    ease=lambda v:(lambda k:k*k*(3-2*k))(min(1,max(0,v)));mix=lambda a,b,k:a+(b-a)*k;p=rigged('standing',2);up,pull=ease(t/.35),ease((t-.35)/.65)
    grip=mix(mix(V(156,192),V(159,172),up),V(173,171),pull);nock=mix(grip-V(18,0),V(105,171),pull);nock[1]=grip[1]
    chest=V(mix(0,1.5,pull),mix(1.5,-.5,up));p['neck']=p['neck']+chest;p['head']=p['head']+V(mix(1.5*up,-1,pull),mix(2.5,0,up)-.8*pull)     # 활을 들 때 고개를 들고 가슴을 편다
    for s,sh,el,ha in(('near',V(125+4*pull,171),mix(mix(V(117,189),V(121,186),up),V(117,176),pull)+V(0,4)*np.sin(np.pi*pull),nock),('far',V(133+2*pull,170),mix(mix(V(150,188),V(151,184),up),V(158,176),pull),grip)):
        d=ha-el;p[s].update(sh=sh+chest,el=el,ha=ha-d/np.hypot(*d)*2.6);r=np.hypot(*(p[s]['ha']-p[s]['sh']))
        p[s]['z']=(20,20+max(4,np.sqrt(max(0,25**2-r*r)))) if s=='near' else (22,17)      # 굽힌 만큼 손이 화면 앞으로 나온다
    p['near']['foot']=p['near']['foot']-V(7,0);p['far']['foot']=p['far']['foot']+V(8,0);p['order']=['farLeg','farArm','nearLeg','body','broom','head','nearArm','farHand','nearHand'];return p
def rigged(clip,i):
    """뼈대 자료(rig.json)의 한 장면을 관절로 바꾼다. 활쏘기는 24장짜리 식으로 만든다."""
    if clip=='archer':return archer(i/23)
    f=RIG[clip]['frames'][i];j=f['joints'];view=f['direction']
    def side(k):
        s=j[k];foot=V(*s['foot']);an=V(*s['ankle']);d=foot-an
        return dict(sh=V(*s['shoulder']),el=V(*s['elbow']),ha=V(*s['wrist']),hip=V(*s['hip']),foot=foot+V(0 if view!='right' else 1,-1),a=float(np.clip(-np.arctan2(d[0],max(d[1],.1)),-.5,.5)) if view=='right' else 0,kn=None if clip=='standing' else V(*s['knee']))
    neck,hip=V(*j['neck']),V(*j['hip'])
    return dict(view=view,hip=hip-(hip-neck)/np.hypot(*(hip-neck))*4,neck=neck,bend=V(0,0),head=V(*j['head']),ha=0,q=1,sq=1,near=side('near'),far=side('far'),order=f['order'])

def charcoal(a):
    """초록 마네킹을 게임에 쓰는 차콜 몸(투명 배경)으로 바꾼다."""
    key=a[...,1]+a[...,0]*.5
    at=[112,170,196,236,303,310];to=np.array([LINE,(41,35,46),(53,48,59),(71,69,76),(98,93,103),(178,164,162)],float)
    rgb=np.dstack([np.interp(key,at,to[:,i]) for i in range(3)]);al=np.clip(a[...,3:],0,1)
    q=np.dstack([rgb*al,al*255]).reshape(512,2,512,2,4).mean((1,3))
    q[...,:3]/=np.maximum(q[...,3:]/255,1e-3)
    return Image.fromarray(q.clip(0,255).round().astype('uint8'),'RGBA')

def draw(job):
    pose,wear,*clear=job
    if isinstance(pose,dict):p=pose if 'near' in pose else limbs(pose)
    elif pose[0] in CL:p=limbs(sample(CL[pose[0]],pose[1]))
    else:p=rigged(*pose)
    hw,w,slope,mark=VIEW[p['view']];c=C();n,f=p['near'],p['far'];body=[None]
    bow=lambda s,o:(s['kn']*.45+(s['hip']+s['foot'])*.275) if s['kn'] is not None else (s['hip']+s['foot'])/2+V(o*np.clip((26-(s['foot'][1]-s['hip'][1]))/9,0,1.3),0)
    leg_=lambda s,o,far:leg(c,s['hip'],bow(s,o),s['foot'],far,False,s['a'],TOE[p['view']])
    def trunk():
        body[0]=torso(c,p['hip'],p['neck'],p['bend'],V(0,0),False,p['sq']*w,slope,mark,wear,p['view']=='right')
        if wear:return
        for s,o,col in((f,3.5,(SKIN[1],V(0,214,0),V(0,180,0))),(n,-3.5,SKIN)):      # 맨몸은 허리 선 없이 다리로 이어진다
            an=s['foot']+V((TOE[p['view']]-2.5 if TOE[p['view']] else 0),-5);k=bow(s,o);t=tube(curve((s['hip'],k*2-(s['hip']+an)/2,an)),seg((9.6,8.8,7.6),(0,.5,1)))
            c.put(t['box'],A(np.maximum(t['sd'],(t['t']-.8)*30)),soft(t,col))
    act={'farLeg':lambda:leg_(f,3.5,True),'nearLeg':lambda:leg_(n,-3.5,False),'body':trunk,
         'farArm':lambda:arm(c,f['sh'],f['el'],f['ha'],p['view'] in('front-right','right','back-right','back'),False,body[0],wear),
         'nearArm':lambda:arm(c,n['sh'],n['el'],n['ha'],p['view']=='back',False,body[0],wear),
         'head':lambda:ell(c,p['head'],hw/p['q']**.6,62*p['q'],p['ha'],ex=2.35,line=1.4,head=True)}
    order=p.get('order') or (['farArm','farLeg','nearLeg','body']+(['head','nearArm'] if pose[:1]==('jump',) else ['nearArm','head']) if not isinstance(pose,dict) else ['farArm','farLeg','nearLeg','body','nearArm','head'])
    for k in order:
        if k in act:act[k]()
    if clear:return charcoal(c.a)
    bg=np.empty((H*K,W*K,3));bg[:]=V(255,0,255);al=np.clip(c.a[...,3:],0,1)
    return Image.fromarray((c.a[...,:3]*al+bg*(1-al)).clip(0,255).round().astype('uint8')).resize((512,512),Image.LANCZOS)

def clear(path):
    """받은 그림 한 장에서 분홍 배경과 초록 몸을 지우고 옷만 남긴다."""
    a=np.asarray(Image.open(path).convert('RGB').resize((1536,1024),Image.LANCZOS)).astype(float)
    r,g,b=a[...,0],a[...,1],a[...,2]
    keep=1-np.maximum(np.clip((np.minimum(r,b)-g-75)/140,0,1),np.clip((g-np.maximum(r,b)-40)/45,0,1))
    # 분홍과 초록이 맞닿아 생긴 실선을 지운다: 밝은 보랏빛이면서 옷에서 떨어진 점
    keep=keep*(1-np.clip((np.minimum(r,b)-g-18)/22,0,1)*np.clip((b-r*.84)/14,0,1)*np.clip((np.maximum(r,b)-58)/30,0,1))
    blur=lambda m,f:np.asarray(m.filter(ImageFilter.GaussianBlur(f))).astype(float)/255
    solid=Image.fromarray((np.where(keep>.6,255,0)).astype('uint8')).filter(ImageFilter.MinFilter(7)).filter(ImageFilter.MaxFilter(9))
    keep=keep*np.clip((blur(solid,1.5)-.25)*3,0,1)
    near=keep
    for _ in range(3):
        q=np.pad(near,1,mode='edge');near=np.minimum.reduce([q[1:-1,1:-1],q[:-2,1:-1],q[2:,1:-1],q[1:-1,:-2],q[1:-1,2:]])
    edge=near<.95;out=a.copy()                                              # 가장자리에 번진 배경색과 초록을 뺀다
    m=np.clip(np.minimum(r,b)-g-10,0,None)*edge;out[...,0]-=m;out[...,2]-=m
    out[...,1]-=np.clip(g-np.maximum(r,b)-4,0,None)*edge
    return np.dstack([out,keep*255]).clip(0,255).astype('uint8')
def tidy(page):
    """옷 둘레에 남은 마네킹의 어두운 초록 외곽선과 가는 실선을 지운다. 0~1 RGBA"""
    def f(m,*fs):
        im=Image.fromarray((m*255).astype('uint8'))
        for q in fs:im=im.filter(q)
        return np.asarray(im).astype(float)/255
    page=page.copy();r,g,b,al=(page[...,i] for i in range(4))
    al=al*(1-np.clip((g-np.maximum(r,b)-.02)/.05,0,1)*f(al<.5,ImageFilter.MaxFilter(13)))
    page[...,3]=np.minimum(al,f(al>.5,ImageFilter.MinFilter(9),ImageFilter.MaxFilter(11),ImageFilter.GaussianBlur(.8)));return page
def cut(path):
    """상의 그림 한 장을 투명 512px 여섯 칸으로 나눈다."""
    page=clear(path)
    return [Image.fromarray(page[y:y+512,x:x+512],'RGBA') for y in(0,512) for x in(0,512,1024)]

if __name__=='__main__':
    names=sys.argv[1:] or ['bare','plum'];(ART/'template').mkdir(exist_ok=True)
    with Pool(4) as pool:
        for name in names:
            cells=pool.map(draw,[(q[1],name!='bare') for q in POSES],1)
            for s in range(4):
                page=Image.new('RGB',(1536,1024))
                for i,cell in enumerate(cells[s*6:s*6+6]):page.paste(cell,(i%3*512,i//3*512))
                page.save(ART/f'template/poses-{name}-{s+1}.png',optimize=True)
