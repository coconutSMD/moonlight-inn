"""새 몸의 걷기(비스듬한 앞): python tools/hd-wear/walk3.py <저장할 폴더>

팔다리를 잘라 돌리지 않고, 어깨와 엉덩이에서 끝으로 갈수록 조금씩 더 휘게 한다. 옷은 받은 그림을 같은 휨으로 옮긴 뒤 장면마다 도트로 새로 찍는다.
좌표는 body3와 같은 '칸'이고 왼쪽을 보는 그림으로 계산한 뒤 뒤집는다. 아직 시험용이다.
"""
import sys
from multiprocessing import Pool
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
import body3 as B
import wear3
from sheets3 import ROOT,G,FOOT
K,N,OY=B.K,B.N,B.OY;OX=84;Q=8;T=12
STEP=3.3;LIFT=2.3;ARM=21;D=ROOT/'art/player/base3/dots'
sm=lambda v:(lambda c:c*c*(3-2*c))(np.clip(v,0,1))
J=(np.arange(N*Q)+.5)/Q;U,V=np.meshgrid((J-OX)/K,(J-OY)/K)
class Pose:
    """장면 하나의 휨. leg(0 앞다리, 1 뒷다리), arm(0 먼 팔, 1 가까운 팔)"""
    def __init__(s,i):s.p=2*np.pi*i/T;s.bob=-round(3*abs(np.sin(s.p))**1.2)/K
    def leg(s,n):
        p=s.p+n*np.pi;dx=STEP*np.cos(p);up=LIFT*max(0,np.sin(p))**1.3
        def f(x,y):w=sm((y-15)/8.5);return x+w*dx-1.1*up*w*(1-w)*2,y+(1-w)*s.bob-w*up
        return f
    def arm(s,n):
        # 팔은 같은 쪽 다리와 반대로 나간다. 손이 어깨보다 조금 늦게 따라온다
        p=s.p+(0 if n else np.pi);a=np.radians(ARM);cx,cy=((9,5),(20.8,3.6))[n]
        def f(x,y):
            w=sm((y-cy)/11);t=-a*(np.cos(p-.35*w)+(.12 if n else -.12))*w;c,q=np.cos(t),np.sin(t);return cx+(x-cx)*c-(y-cy)*q,cy+(x-cx)*q+(y-cy)*c+s.bob
        return f
    def hem(s,x,y):w=sm((y-11)/9);return x+.45*w*np.sin(s.p*2-.9),y+s.bob
def back(f,x=U,y=V):
    """휜 뒤의 자리에서 원래 자리를 거꾸로 찾는다"""
    a,b=x,y
    for _ in range(7):c,d=f(a,b);a,b=a+(x-c),b+(y-d)
    return a,b
def inside(poly):
    m=B.Page(G,512,256-14*G,FOOT-29*G).area(poly,False);return m
NEAR=[(21.6,1),(20.6,2.4),(17,4.6),(19.1,8.9),(19.5,10.7),(19.5,13.2),(20.5,14.8),(22.2,17),(31,15.5),(31,8),(27,2),(23.5,1)]
FAR=[(5.5,4),(9.5,4.9),(9.6,7.2),(9.2,9),(9.5,11),(9.6,12.7),(8.4,14.8),(8,17),(1,15),(1,9)]
KNIT=[(9.2,6.6),(8.6,9),(8.9,11),(8.9,12.6),(7.8,15),(7.7,16.4),(6.3,19.6),(10,21),(17,21),(24.4,19.8),(23.1,17.4),(22,15),(21.7,12),(22,7),(21.4,2.4),(17,4)]
def cloth(name):
    c=wear3.cells(name)
    if name=='025-plum-knit':P=wear3.palette(c,11)
    else:P=wear3.palette(c,10)
    a=c['front-right'][:,::-1];m=wear3.split(a);i=(((a[...,None,:]-P)*wear3.W)**2).sum(-1).argmin(-1);i[~m]=len(P);return i,m,P
def piece(i,m,part,fill=None):
    """그림에서 한 조각을 떼고, 다른 조각과 맞닿아 있던 가장자리에 외곽선을 두른다"""
    on=m&part;o=np.where(on,i,99)
    if fill is not None:o=np.where(part&~on,fill,o);on=part.copy()
    o[on&(distance_transform_edt(on)<=6.5)]=0;return o
def stamp(o,f,P,thin=1,trim=1,at=(G,256-14*G,FOOT-29*G)):
    x,y=back(f);g,gx,gy=at;x=np.floor(x*g+gx).astype(int);y=np.floor(y*g+gy).astype(int);ok=(x>=0)&(x<512)&(y>=0)&(y<500);k=len(P)
    big=np.full(x.shape,k);big[ok]=np.minimum(o[y[ok],x[ok]],k);l,on=wear3.vote(big,P,thin,trim);r=np.zeros((N,N,4),'uint8');r[on,:3]=P[l[on]];r[on,3]=255;return r
def parts():
    i,m,P=cloth('025-plum-knit');near,far=inside(NEAR),inside(FAR);cream=int(((P-(236,205,180))**2).sum(1).argmin());knit=inside(KNIT)&~(m&(near|far)&False)
    body=m&~near&~far;hull=knit|body;full=np.where(body,i,np.where(hull,cream,99));full[hull&~body&(distance_transform_edt(hull)<=6.5)]=0
    k=dict(P=P,knit=full,near=piece(i,m,near),far=piece(i,m,far))
    i,m,P=cloth('012-wide-denim');y,x=np.mgrid[:512,:512]+.5;u=(x-256)/G+14;v=(y-FOOT)/G+29;cut=14.4+.45*sm((v-18)/4);low=v>17.4
    d=dict(P=P);d['leg0']=np.where(low&(u>cut-.35)&(u<cut+.25)&m,0,np.where(m&((u<cut+.25)|~low),i,99));d['leg1']=np.where(low&(u>cut-.25)&(u<cut+.35)&m,0,np.where(m&((u>cut-.25)|~low),i,99));return k,d
def over(a,b):m=b[...,3]>0;a[m]=b[m]
CTX={}
def frame(i):
    if not CTX:CTX['c']=parts();CTX['h']={k:np.asarray(Image.open(D/f'024-black-bob/{k}-front-right.webp').convert('RGBA'))[:,::-1] for k in('hair','behind')}
    k,d=CTX['c'];p=Pose(i);out={}
    for skin,sk in(('light',B.LIGHT),('charcoal',B.CHAR)):
        pg=B.Page(K,N,OX,OY,2);bend=lambda q,f:[tuple(f(*np.array(c,float))) for c in q];lay=[]
        def limb(poly,f,**o):pg.a=np.zeros((N,N,4),'uint8');B.part(pg,bend(poly,f),sk,**o);return pg.a.copy()
        hairy=lambda a:shift(a,p)
        lay+=[('behind',hairy(CTX['h']['behind'])),('skin',limb(B.FAR,p.arm(0))),('far',stamp(k['far'],p.arm(0),k['P'],1.5)) ]
        for n,q in((1,B.LEG2),(0,B.LEG1)):lay+=[('skin',limb(q,p.leg(n))),('pants',stamp(d[f'leg{n}'],p.leg(n),d['P'],1,2.6))]
        lay+=[('body',limb(B.TORSO,lambda x,y:(x,y+p.bob),open_=(pg.y<1.4)&(pg.x>11.6)&(pg.x<18.4)))]
        # 허리 위쪽 바지와 니트
        lay+=[('hips',stamp(np.where(np.arange(512)[:,None]<(17.6-29)*G+FOOT,d['leg0'],99),lambda x,y:(x,y+p.bob),d['P'],1,2.6)),('knit',stamp(k['knit'],p.hem,k['P'],1.5))]
        knit=lay[-1][1][...,3]>0;body=next(a for k_,a in lay if k_=='body');low=((np.arange(N)-OY)/K>5.2+p.bob)[:,None];body[low&~knit]=0       # 옷에 덮인 몸의 외곽선이 소매 사이로 나오지 않게
        lay+=[('skin',limb(B.NEAR,p.arm(1))),('near',stamp(k['near'],p.arm(1),k['P'],1.5))]
        s=np.asarray(Image.open(D/f'{skin}/stand-front-left.webp').convert('RGBA')).copy();h=B.Page(K,N,OX,OY,2).area(B.HEAD);h=~B.erode(~h);s[~h]=0;pg.a=s
        if skin=='light':B.face(pg,sk)
        lay+=[('head',np.roll(pg.a,round(p.bob*K),0)),('hair',hairy(CTX['h']['hair']))]
        r=np.zeros((N,N,4),'uint8')
        for _,a in lay:over(r,a)
        out[skin]=r[:,::-1].copy()
    return out
def shift(a,p):
    """머리카락 도트를 줄마다 정수 칸으로만 밀어 흐려지지 않게 흔든다"""
    o=np.zeros_like(a);y=np.arange(N);v=(y+.5-OY)/K;w=sm((v+15)/17);dx=np.round(w*1.7*np.cos(p.p*2-.6)).astype(int);dy=round(p.bob*K)
    for r in range(N):
        if 0<=r+dy<N:o[r+dy]=np.roll(a[r],dx[r],0)
    return o
if __name__=='__main__':
    d=B.Path(sys.argv[1]);d.mkdir(parents=True,exist_ok=True)
    with Pool(4) as q:f=q.map(frame,range(T))
    for s in('light','charcoal'):
        o=Image.new('RGBA',(N*T,N))
        for i,a in enumerate(f):o.paste(Image.fromarray(a[s]),(i*N,0))
        o.save(d/f'walk-front-right-{s}.webp',lossless=True,exact=True)
