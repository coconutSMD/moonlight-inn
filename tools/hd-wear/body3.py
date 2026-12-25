"""메이플 비율로 다시 그린 기본 캐릭터 시안(비스듬히 왼쪽을 보고 선 자세): python tools/hd-wear/body3.py <저장할 그림>

단위는 '칸'이다. 턱끝이 y=0, 발바닥이 y=29, 앞볼이 x=0. 사용자가 보낸 메이플 그림 세 장에서 잰 비율만 따르고 도트는 새로 그린다.
기본 캐릭터에는 이목구비가 없다. 눈·입·볼터치는 표정 코스튬(face)이다. 아직 게임에는 연결하지 않았다.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt as E,label
N=512;R=N//256;K=3.15*R;OX,OY=80*R,148.6*R                                                # 한 장은 512도트. 한 칸이 도트 몇 개인지, 앞볼과 턱의 자리
BASE=Path(__file__).resolve().parents[2]/'art/player/base3'
LIGHT=dict(ink=(47,24,21),t=[(255,208,166),(248,181,141),(228,139,101),(205,112,80)])     # 살구색 페인트(costume-004) 아이콘과 같은 색
PALE=dict(ink=(44,24,34),t=[(255,248,243),(255,233,226),(247,208,204),(226,172,176)])      # 우윳빛 페인트(costume-026). 새 몸을 처음 그렸을 때의 피부색(개발판 p1.8.6 v2.0~v2.2)
CHAR=dict(ink=(22,17,26),t=[(108,101,114),(84,78,90),(66,60,72),(50,44,56)])
SKINS={'charcoal':CHAR,'light':LIGHT,'pale':PALE}
class Page:
    """k: 한 칸의 도트 수. line: 외곽선 굵기(도트)"""
    def __init__(s,k=K,n=N,ox=OX,oy=OY,line=2*R):s.k,s.n,s.ox,s.oy,s.line=k,n,ox,oy,line;s.a=np.zeros((n,n,4),'uint8');y,x=np.mgrid[:n,:n]+.5;s.x=(x-ox)/k;s.y=(y-oy)/k
    def put(s,m,c):s.a[m]=(*[int(v) for v in c],255)
    def area(s,pts,smooth=True,dx=0,dy=0):
        p=np.array(pts,float)+(dx,dy);p=spline(p) if smooth else p;Q=6;im=Image.new('L',(s.n*Q,s.n*Q));ImageDraw.Draw(im).polygon([(float(x*s.k+s.ox)*Q,float(y*s.k+s.oy)*Q) for x,y in p],fill=255)
        return np.asarray(im.resize((s.n,s.n),Image.BOX))>127
    def rim(s,m,w=None):
        q=m
        for i in range(w or s.line):q=erode(q,i%2==1)
        return m&~q
    def shape(s,m,c,ink=None,open_=None):
        """면을 칠하고 테두리를 두른다. open_인 곳은 테두리를 비운다."""
        s.put(m,c);e=s.rim(m)
        if open_ is not None:e&=~open_
        if ink is not None:s.put(e,ink)
        return m&~e
    def image(s):return Image.fromarray(s.a)
def erode(m,diag=False):
    p=np.pad(m,1);r=p[1:-1,1:-1]&p[:-2,1:-1]&p[2:,1:-1]&p[1:-1,:-2]&p[1:-1,2:]
    return r&p[:-2,:-2]&p[2:,2:]&p[:-2,2:]&p[2:,:-2] if diag else r
def spline(p,n=10):
    a,b,c,d=np.roll(p,1,0),p,np.roll(p,-1,0),np.roll(p,-2,0);t=np.linspace(0,1,n,endpoint=False)[None,:,None];a,b,c,d=(q[:,None] for q in(a,b,c,d))
    return (.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)).reshape(-1,2)
def oval(c,a,b):return lambda pg:np.hypot((pg.x-c[0])/a,(pg.y-c[1])/b)<1
HEAD=[(0,-13),(0,-9),(.5,-6),(1.8,-3.7),(4.2,-1.6),(7.2,-.3),(10.2,0),(16.8,0),(20.4,-.7),(23.6,-2.4),(26.6,-4.2),(29.8,-5.4),(33.6,-6.8),(36.4,-10.6),(37.6,-16),(37.4,-22),(35.4,-27.8),(31.6,-32),(26,-34.9),(19.4,-35.9),(12.4,-35),(6.6,-31.9),(2.4,-27.2),(.1,-21.6),(-.3,-17)]
EAR=[(28.6,-13.6),(30.4,-15.4),(32.8,-15.4),(34.5,-13.4),(34.6,-10.2),(33.3,-7.2),(31.2,-5.5),(28.8,-5.6),(27.8,-9.6)]
TORSO=[(11.4,-1.5),(11.2,1),(9.2,2.4),(8.3,4.6),(8.6,8),(8.8,12),(8.9,16),(10.6,18.6),(16,19.2),(21.6,18.6),(23.2,16),(22.8,12),(22,8),(22.4,4.6),(21.2,2.4),(18.9,1),(18.6,-1.5)]
LEG1=[(10.2,14),(10.5,19),(10.7,23),(10.2,25),(7,25.2),(5,25.7),(4.3,27.3),(4.7,28.7),(6,29),(13.8,29),(14.7,28.6),(14.9,25),(15.3,20),(15.6,14)]
LEG2=[(16.5,14),(17.3,19),(17.6,23),(17.2,25),(15.8,25.2),(14.7,25.8),(14.5,27.4),(14.7,28.7),(15.6,29),(22.4,29),(23.5,28.5),(23.8,26.8),(23.2,23),(22.7,19),(22.6,14)]
FAR=[(9.6,2.8),(11.4,4.4),(10.3,8.4),(9.5,12),(9.5,15),(8.2,17.4),(5.8,18),(3.5,16.8),(3,14.4),(4.3,12.2),(5.9,9),(7.3,5)]
NEAR=[(18.8,3.4),(21,2.5),(23,4.2),(24.7,8.2),(26.4,11.6),(28.5,14),(29.1,16.5),(27.7,18.8),(24.9,19.6),(22.1,18.8),(20.7,16.4),(21.2,13.6),(21,10.8),(19.7,7)]
def body(pg,sk,near=True):
    t,ink=sk['t'],sk['ink'];y,x=pg.y,pg.x
    m=pg.shape(pg.area(FAR),t[1],ink);pg.put(m&(x>7.6)&(y>4),t[2]);pg.put(m&(y>16.2),t[2])
    for l in(LEG2,LEG1):
        a=pg.area(l)&(y<29);m=pg.shape(a,t[1],ink);r=pg.area(l,dx=-1.3);pg.put(m&~r,t[2]);pg.put(m&(y<20.6),t[2]);pg.put(m&(y>27.6),t[2])
        pg.put(m&(y>22)&(y<27)&pg.area(l,dx=1.6)&~pg.area(l,dx=3.1)&(y<25),t[0])
    a=pg.area(TORSO);legs=(pg.area(LEG1)|pg.area(LEG2))&(y>15);m=pg.shape(a,t[1],ink,open_=legs&(abs(x-16)>1.2)|(y<1.4)&(x>11.6)&(x<18.4))
    pg.put(m&~pg.area(TORSO,dx=-1.6)&(y>3),t[2]);pg.put(m&(y<1.9),t[2]);pg.put(m&(y<.8),t[3]);pg.put(m&pg.area(TORSO,dx=1.5)&~pg.area(TORSO,dx=3.4)&(y>4)&(y<15),t[0])
    if near:near_arm(pg,sk)
def near_arm(pg,sk,hand=False):
    t,ink=sk['t'],sk['ink'];x,y=pg.x,pg.y;a=pg.area(NEAR)&((y>12.6) if hand else True)
    m=pg.shape(a,t[1],ink,open_=None if hand else (y<4.6)&(x<22.2)|(y<6)&(x<20.6));pg.put(m&~pg.area(NEAR,dx=-1.6,dy=-1.2)&(y>6),t[2])
    pg.put(m&(abs(np.hypot((x-21.2)/2.6,(y-16.2)/2.4)-1)<.12)&(x>22.6),t[2])                                   # 엄지
def head(pg,sk,ear=True):
    t,ink=sk['t'],sk['ink'];a=pg.area(HEAD);m=pg.shape(a,t[1],ink)
    pg.put(m&~pg.area(HEAD,dx=-1.5,dy=-1.4),t[2]);pg.put(m&pg.area(HEAD,dx=1.4,dy=1.5)&~pg.area(HEAD,dx=3.2,dy=3.4)&(pg.y<-15),t[0])
    if ear:
        e=pg.area(EAR);q=pg.shape(e,t[1],ink,open_=(pg.x<29.6)&(pg.y<-6.2));pg.put(q&(np.hypot((pg.x-31.7)/1.6,(pg.y+10.8)/2.8)<1),t[2]);pg.put(q&(np.hypot((pg.x-31.9)/.8,(pg.y+11.6)/1.6)<1),t[3])
EYE=[(46,44,96),(74,88,160),(108,146,212),(172,214,244)]
def face(pg,sk,iris=EYE,lash=(34,20,32)):
    """표정 코스튬 한 가지"""
    x,y=pg.x,pg.y;dark=sk is CHAR;b=[(122,72,88),(150,84,100)] if dark else [(255,214,212),(254,178,184)]
    skin=pg.area(HEAD)&~pg.rim(pg.area(HEAD))
    for cx,w in((3.6,3.2),(19.2,4.3)):
        r=np.hypot((x-cx)/(w*1.05),(y+4.9)/2.3);pg.put(skin&(r<1),b[0]);pg.put(skin&(r<.62),b[1])
        lid=np.hypot((x-cx)/(w*1.12),(y+11.2)/3.6);pg.put(skin&(lid<1)&(y<-11),b[0])
    for cx,w,s in((4.1,3.0,-1),(18.9,4.2,1)):
        h=3.5;cy=-9.9;u=(x-cx)/w;v=(y-cy)/h;q=abs(u)**2.5+abs(v)**2.5;W=(q<1)&skin;pg.put(W,(255,255,255));pg.put(W&(v<-.35),(214,208,228))
        i=W&(((x-cx+s*.25)/(w*.70 if s>0 else w*.80))**2+((v-.04)/.96)**2<1)
        for k,(lo,hi) in enumerate(((-2,-.30),(-.30,.18),(.18,.58),(.58,2))):pg.put(i&(v>=lo)&(v<hi),iris[k])
        pg.put(i&(((x-cx+s*.25)/(w*.30))**2+((v-.02)/.36)**2<1),tuple(int(c*.45) for c in iris[0]))
        l=skin&(v<-.34+.42*np.clip(abs(u),0,1.3)**2.2)&(abs(u/1.16)**2.3+abs((v+.08)/1.10)**2.3<1)&~((abs(u)/.94)**2.3+abs((v-.42)/1.0)**2.3<1);pg.put(l,lash)
        tail=(s*u>.86)&(s*u<1.34)&(abs(v+.36-.30*(s*u-1))<.17)&skin;pg.put(tail,lash)
        pg.put(W&(np.hypot((u+.30)/.24,(v+.28)/.25)<1),(255,255,255));pg.put(W&(np.hypot((u-.30)/.14,(v-.48)/.15)<1),(255,255,255))
    pg.put((abs(x-10.4)<1.05)&(abs(y+3.0)<.42),(206,84,100));pg.put((abs(x-10.4)<.5)&(abs(y+2.45)<.36),(232,130,138))
# 나머지 네 방향. 앞·뒤는 x=0이 한가운데, 옆·뒤비스듬히는 앞볼이 x=0이다.
def both(h):return h+[(-x,y) for x,y in h[::-1] if abs(x)>.01]
F_HEAD=both([(0,-35.9),(6,-35.3),(11.6,-32.8),(15.7,-28.2),(17.8,-22),(18.2,-16),(17.9,-10.5),(16.8,-6.4),(14.6,-3.2),(11.4,-1),(7.8,0),(0,0)])
F_TORSO=both([(0,-1.5),(3.6,-1.5),(3.7,1),(6.2,2.3),(7.6,4.6),(7.3,8),(7.4,12),(7.6,16),(6.2,18.6),(0,19.2)])
F_ARM=[(5.2,3),(7.4,2.7),(9,4.8),(10.1,8.4),(11.4,11.6),(13,14.2),(13.3,16.6),(11.9,18.9),(9.4,19.4),(7.1,18.4),(6.2,16),(6.7,13.2),(6.5,10.4),(5.8,7)]
F_LEG=[(.9,14),(1.1,19),(1.1,23),(.7,25.6),(.6,27.6),(1.2,28.8),(2.4,29),(7.8,29),(9.2,28.3),(9.4,26.6),(8.4,24.8),(7.7,22.4),(7.3,19),(7.1,14)]
B_LEG=[(.9,14),(1.1,19),(1.1,23),(.8,26),(.8,28.2),(1.8,29),(7,29),(8.3,28.4),(8.4,26.6),(7.9,24.6),(7.6,22.4),(7.3,19),(7.1,14)]
S_HEAD=[(0,-13),(-.1,-9),(.5,-5.6),(2.5,-2.5),(5.8,-.6),(9.6,0),(15.4,-.2),(20,-1.8),(24.6,-3.6),(29.4,-5),(33.4,-7.6),(36.2,-12),(37.2,-17.6),(36.6,-23.6),(33.6,-29.4),(28.2,-33.8),(20.6,-35.9),(12.8,-35),(6.8,-31.9),(2.5,-27.2),(.1,-21.6),(-.3,-17)]
S_EAR=[(18.9,-14),(21,-15.6),(23.4,-15),(24.9,-12.6),(24.7,-9.4),(23,-6.6),(20.8,-5.6),(18.8,-7),(18.2,-10.4)]
S_TORSO=[(12,-1.5),(11.9,1),(10.7,3),(10.4,7),(10.5,12),(10.9,16),(12,18.8),(16,19.4),(20.2,18.8),(21.9,16),(21.9,12),(21.3,7),(20.7,3),(19,1),(18.8,-1.5)]
S_ARM=[(14.4,4),(16.4,2.7),(18.4,4),(18.9,7.6),(18.7,11.4),(19.4,14.4),(18.9,17.4),(16.4,19.3),(13.4,18.9),(11.6,16.8),(12,14),(13.2,11.6),(13.7,7.8)]
S_LEG=[(12.6,14),(12.8,19),(12.9,23),(12.4,25),(9.4,25.2),(7.4,25.8),(6.7,27.4),(7.2,28.7),(8.4,29),(18.8,29),(20,28.5),(20.3,26.6),(20,23),(20.2,19),(20.4,14)]
def part(pg,p,sk,open_=None,light=0,**k):
    t=sk['t'];a=pg.area(p,**k)&(pg.y<29);m=pg.shape(a,t[1],sk['ink'],open_=open_);k={**dict(dx=0,dy=0),**k}
    pg.put(m&~pg.area(p,dx=k['dx']-1.5,dy=k['dy']-1.2),t[2])
    if light:pg.put(m&pg.area(p,dx=k['dx']+1.4,dy=k['dy']+1.5)&~pg.area(p,dx=k['dx']+3.2,dy=k['dy']+3.4)&(pg.y<-15),t[0])
    return m
def view(pg,sk,name,top=True,arms=True):
    """top이 거짓이면 머리 없는 마네킹, arms가 거짓이면 팔도 없는 바지용 마네킹"""
    x,y=pg.x,pg.y;t=sk['t'];flip=lambda p:[(-a,b) for a,b in p]
    if name in('front','back'):
        for s in(1,-1) if top else ():
            ear=oval((s*18,-10.2),2.5,4.6)(pg);m=pg.shape(ear,t[1],sk['ink'])
            if name=='front':pg.put(m&oval((s*18.6,-10.2),1.2,2.7)(pg),t[2])
        L=F_LEG if name=='front' else B_LEG;legs=(pg.area(L)|pg.area(flip(L)))&(y>15)
        for l in(L,flip(L)):part(pg,l,sk)
        part(pg,F_TORSO,sk,open_=legs&(abs(x)>1.4)|(y<1.4)&(abs(x)<3.2))
        for a in(F_ARM,flip(F_ARM)) if arms else ():part(pg,a,sk,open_=(y<5)&(abs(x)<8.2)|(y<6.4)&(abs(x)<6.6))
        pg.put((y<1.8)&(y>-1)&(abs(x)<3),t[2]);top and part(pg,F_HEAD,sk,light=1)
    elif name=='side':
        part(pg,[(a+(2.6 if b<18 else 1.2 if b<20 else 0),b) for a,b in S_LEG],sk,dx=-2.6);part(pg,S_LEG,sk);part(pg,S_TORSO,sk,open_=(pg.area(S_LEG))&(y>15)|(y<1.4)&(x>12.4)&(x<18.4));pg.put((y<1.8)&(y>-1)&(x>12.4)&(x<18.2),t[2])
        if arms:part(pg,S_ARM,sk,open_=(y<5.4))
        if not top:return
        part(pg,S_HEAD,sk,light=1);m=part(pg,S_EAR,sk);pg.put(m&oval((21.4,-10.6),1.6,3)(pg),t[2])
    else:                                                                                 # 뒤비스듬히: 윤곽은 앞비스듬히와 같고 앞뒤 순서만 바뀐다
        if arms:part(pg,NEAR,sk)
        for l in(LEG1,LEG2):part(pg,l,sk)
        legs=(pg.area(LEG1)|pg.area(LEG2))&(y>15);part(pg,TORSO,sk,open_=legs&(abs(x-16)>1.2)|(y<1.4)&(x>11.6)&(x<18.4));pg.put((y<1.8)&(y>-1)&(x>11.8)&(x<18.2),t[2])
        if arms:part(pg,FAR,sk,open_=(y<5)&(x>8.6))
        if not top:return
        part(pg,HEAD,sk,light=1);m=part(pg,[(6.2,-14.4),(8.2,-15),(9.6,-13),(9.7,-9.8),(8.6,-6.8),(6.6,-5.8),(4.9,-7.2),(4.3,-10.2),(4.8,-12.8)],sk)
GRAY=dict(ink=(30,26,34),t=[(186,184,192),(172,170,178),(148,146,156),(126,124,134)])
VIEWS=(('front',0),('side',18.6),('back-side',18.6),('back',0))
def sheet(path):
    """네 방향 밑그림. 1536x1024, 한 칸 384px, 발바닥 y=880. 순서는 앞, 옆, 뒤비스듬히, 뒤."""
    k=8.7;n=1536;o=Image.new('RGBA',(n,1024),(255,0,255,255))
    for i,(v,c) in enumerate(VIEWS):
        p=Page(k,1024,192-c*k,880-29*k,7);view(p,GRAY,v);o.alpha_composite(p.image().crop((0,0,384,1024)),(i*384,0))
    o.convert('RGB').save(path)
def guide(path):
    """챗지피티에 넣는 밑그림. 1024x1536, 배경 #FF00FF, 발바닥 y=1440, 글자는 넣지 않는다."""
    n=1536;k=20.4;p=Page(k,n,512-18.6*k,1440-29*k,14);g=dict(ink=(30,26,34),t=[(186,184,192),(172,170,178),(148,146,156),(126,124,134)])
    body(p,g);head(p,g);b=Image.new('RGBA',(1024,n),(255,0,255,255));b.alpha_composite(p.image().crop((0,0,1024,n)));b.convert('RGB').save(path)
PAINT=np.array([[122,106,122],[90,76,90],[64,53,66],[16,11,18]])                             # 받은 그림의 밝은 면·기본·그림자·외곽선
CUTS={'front-left':('01-비스듬히',20.4,512-18.6*20.4,1440-29*20.4,84),'front':('02-네방향',8.7,192,880-29*8.7,128),'left':('02-네방향',8.7,576-18.6*8.7,880-29*8.7,85),'back-left':('02-네방향',8.7,960-18.6*8.7,880-29*8.7,84),'back':('02-네방향',8.7,1344,880-29*8.7,128)}
def grow(m,r):return E(~m)<=r+.3 if m.any() else m
def shades(n,sk,line=.5):
    """색 번호마다의 몫(밝은 면, 기본, 그림자, 외곽선)을 도트 색으로. 선은 또렷하게, 면과 면 사이만 한 단계 섞는다"""
    face=n[...,:3]/np.maximum(n[...,:3].sum(-1,keepdims=True),1e-6);face=np.round(face*2)/2;face/=np.maximum(face.sum(-1,keepdims=True),1e-6);o=np.zeros(n.shape[:2]+(4,),'uint8');o[...,:3]=(face@np.array(sk['t'][:3],float)).round()
    total=n.sum(-1);on=total>0;ink=n[...,3]>total*line;o[ink,:3]=sk['ink'];o[~on]=0;o[on,3]=255;return o
def cut(name,sk):
    """받은 그림 한 방향을 도트로 찍는다. 발 가운데가 x=256, 발바닥이 y=480이다."""
    src,g,gx,gy,ox=CUTS[name];ox*=R;a=np.asarray(Image.open(BASE/(src+'.webp')).convert('RGB')).astype(int);h,w=a.shape[:2]
    if src!='01-비스듬히':a=a[:,int(gx//384*384):int(gx//384*384)+384];gx-=gx//384*384;w=384
    lab=((a[...,None,:]-PAINT)**2).sum(-1).argmin(-1);lab[(a[...,0]-a[...,1]>90)&(a[...,2]-a[...,1]>90)]=4
    Q=4;j=(np.arange(N*Q)+.5)/Q;sx=np.floor((j-ox)/K*g+gx).astype(int);sy=np.floor((j-OY)/K*g+gy).astype(int);u=(sx>=0)&(sx<w);v=(sy>=0)&(sy<h)
    big=np.full((N*Q,N*Q),4);big[np.ix_(v,u)]=lab[np.ix_(sy[v],sx[u])];n=np.stack([(big==k).reshape(N,Q,N,Q).sum((1,3)) for k in range(5)],-1).astype(float)
    on=n[...,4]<Q*Q/2;z,_=label(on);s=np.bincount(z.ravel());s[0]=0;on&=s[z]>400;on&=grow(E(on)>2.3,2)                 # 외곽선 밖에 묻은 점
    if name=='left':                                                                      # 뒤쪽 다리 윗모서리를 비스듬히 깎는다
        yy,xx=(v/R for v in np.mgrid[:N,:N]);on&=~((yy>204)&(yy<216)&(xx<118.6+(212-yy)*.45)&(xx>110));e=on&(E(on)<=3);n[e&(yy>204)&(yy<216)&(xx<125),3]=99
    n[~on]=0;n[on&(E(on)<=(2.3 if g>20 else 3.3)),3]+=Q*Q                                  # 두 장의 외곽선 굵기를 맞춘다
    return shades(n[...,:4],sk,.45 if g>20 else .6)
def arms(name,both=False):
    """하의보다 앞에 오는 팔의 자리(도트). 하의를 입힌 뒤 이 자리의 몸을 다시 얹는다. both면 뒤쪽 팔까지"""
    n=name.replace('right','left');c={'front':0,'back':0,'front-left':14,'back-left':14,'left':13.6}[n];p=Page(K,N,128*R-c*K,OY,2*R);flip=lambda q:[(-a,b) for a,b in q]
    m=np.zeros((N,N),bool)
    for q in {'front':(F_ARM,flip(F_ARM)),'back':(F_ARM,flip(F_ARM)),'front-left':(NEAR,FAR) if both else (NEAR,),'back-left':(FAR,NEAR) if both else (FAR,),'left':(S_ARM,)}[n]:m|=p.area(q)
    m=grow(m,3);return m[:,::-1] if 'right' in name else m
def inside(a,m,sk):
    """팔 자리에서 외곽선 안쪽과 그 외곽선만 남긴다"""
    line=(a[...,:3]==sk['ink']).all(-1)&(a[...,3]>0);fill=m&~line&(a[...,3]>0);fill&=grow(E(fill)>2.3,4)               # 선 밖의 얇은 살점은 뺀다
    z,_=label(fill);core=(E(fill)>2.3)&(E(m)>6.3);s=np.bincount(z[core],minlength=z.max()+1);s[0]=0;g=s[z]>60;return g|(grow(g,6)&line)
def dots(folder):
    """여덟 방향 그림을 모두 만든다. 오른쪽은 왼쪽을 뒤집는다."""
    for skin,sk in SKINS.items():
        d=Path(folder)/skin;d.mkdir(parents=True,exist_ok=True)
        for n in CUTS:
            a=cut(n,sk);b=a.copy();b[~inside(a,arms(n),sk)]=0
            for kind,v in(('stand',a),('arms',b)):
                Image.fromarray(v).save(d/f'{kind}-{n}.webp',lossless=True,exact=True)
                if 'left' in n:Image.fromarray(v[:,::-1]).save(d/f"{kind}-{n.replace('left','right')}.webp",lossless=True,exact=True)
if __name__=='__main__':
    if sys.argv[1] in('guide','sheet','dots'):globals()[sys.argv[1]](sys.argv[2]);sys.exit()
    o=Image.new('RGBA',(4*640,700),(236,230,220,255))
    for i,(sk,f) in enumerate(((CHAR,0),(LIGHT,0),(LIGHT,1))):
        p=Page();body(p,sk);head(p,sk);f and face(p,sk);o.alpha_composite(p.image().resize((768,768),1).crop((64,60,704,760)),(i*640,0))
    p=Page(1,82,26,47.4,1);body(p,LIGHT);head(p,LIGHT);face(p,LIGHT);o.alpha_composite(p.image().resize((82*9,82*9),0).crop((49,20,689,720)),(3*640,0))
    o.convert('RGB').save(sys.argv[1])
