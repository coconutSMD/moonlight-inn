"""동작 장면을 512칸 도트로 바꾸는 재료. 장면은 tween3.py가 받은 그림 사이를 이어 만든다.

몸 그림: 몸통 #00EC00, 가까운 팔다리 #A0FF00, 먼 팔다리 #00B050, 외곽선 #006000, 배경 #FF00FF. 여섯 칸.
입히는 순서: 뒤쪽 머리 → 먼 팔 → 몸 → 하의 → 가까운 팔 → 상의 → 머리와 표정 → 앞쪽 머리.
도트 판 d는 몸 번호(0 외곽선 1 몸통 2 가까운 팔다리 3 먼 팔다리 4 바깥), arm은 팔인 곳이다.
"""
import numpy as np
from functools import lru_cache
from PIL import Image
from scipy.ndimage import distance_transform_edt as E,label
import body3 as B
import wear3
from body3 import grow
from sheets3 import ROOT,G,FOOT
from wear3 import N,Q,J,X,Y
R=B.R;KEY=np.array([[0,96,0],[0,236,0],[160,255,0],[0,176,80],[255,0,255]])
SKIN={'light':B.LIGHT,'pale':B.PALE,'charcoal':dict(ink=(23,18,25),t=[(108,101,114),(84,79,90),(66,61,73)])}
def split(a):
    """옷인 곳. 마네킹의 어두운 초록 외곽선도 뺀다"""
    r,g,b=(a[...,i].astype(int) for i in range(3));return wear3.split(a)&~((g>r+8)&(g>b+8))
def cells(path):
    a=np.asarray(Image.open(path).convert('RGB'));return [a[i//3*512:i//3*512+512,i%3*512:i%3*512+512] for i in range(6)]
def man(c):
    """마네킹 색 번호: 0 외곽선 1 몸통 2 가까운 팔다리 3 먼 팔다리 4 그 밖"""
    a=c.astype(int);l=((a[...,None,:]-KEY)**2).sum(-1).argmin(-1);l[split(c)]=4;return l
def neck(l):
    """목 위쪽 높이와 가로 가운데. 머리와 머리카락을 여기에 얹는다. 팔이 몸통을 나눠도 가장 위의 큰 덩어리가 목이다"""
    m=l==1;z,_=label(m);q=np.bincount(z.ravel());q[0]=0;m=z==z[np.isin(z,np.nonzero(q>1500)[0])][0];t=np.nonzero(m.sum(1)>40)[0].min();r=np.nonzero(m[t+22])[0];return int(t),(r.min()+r.max())/2,int(r.max()-r.min())
def offset(c,ref,top):
    """옷 그림의 마네킹이 몸 그림에서 얼마나 밀렸는지 찾는다. 상의는 목과 손, 하의는 발에 맞춘다"""
    q=np.s_[20:365] if top else np.s_[300:];part=(1,2,3) if top else (2,3)
    m,r,w=man(c)[q],man(ref)[q],split(c)[q];leg=np.isin(m,part)[20:-20,20:-20][::2,::2];w=w[20:-20,20:-20][::2,::2];R=np.isin(r,part);best=(-1,0,0)
    for dy in range(-16,17):
        for dx in range(-14,15):
            b=R[20-dy:R.shape[0]-20-dy,20-dx:R.shape[1]-20-dx][::2,::2]&~w;s=(leg&b).sum()/max((leg|b).sum(),1)      # 옷에 가린 자리는 견주지 않는다
            if s>best[0]:best=(s,dx,dy)
    return best
def dots(l,out=4):
    """그림의 번호 판을 도트 판으로. 외곽선이 끊기지 않게 선에 조금 더 무게를 둔다"""
    u=(X>=0)&(X<512);v=(Y>=0)&(Y<512);b=np.full((N*Q,N*Q),out,'uint8');b[np.ix_(v,u)]=l[np.ix_(Y[v],X[u])];n=np.stack([(b==k).reshape(N,Q,N,Q).sum((1,3),dtype='int16') for k in range(5)],-1);on=n[...,4]<Q*Q/2;n[...,4]=0;n[...,0]=n[...,0]*1.25;return np.where(on,n.argmax(-1),4).astype('uint8')
def paint(d,skin,front):
    """번호 판에 살색을 입힌다. 빛은 왼쪽 위에서 온다. 비스듬한 모습의 먼 팔다리는 그늘 색이다"""
    s=SKIN[skin];C=np.array(s['t'],float);b=np.zeros((N,N,4),'uint8');b[d<4]=(*s['ink'],255)
    for k in(1,2,3):
        m=d==k
        if not m.any():continue
        r=d<4 if k==1 else grow(m,4)&(d<4)&(d!=5-k);lit=np.roll(r,(-4*R//2,-5*R//2),(0,1));shade=m&~lit;base=C[2] if k==3 and not front else C[1];dark=base*.9 if k==3 and not front else C[2];b[m,:3]=base.round();b[shade,:3]=dark.round()
    z,_=label(d<4);q=np.bincount(z.ravel());b[(q[z]<160)|(d==4)]=0;return b
# 소품: 그림에서의 자리(왼쪽, 오른쪽), 손에 쥐는 점
PROP={'broom':(0,512,(256,540)),'bow':(512,1024,(812,512)),'arrow':(1024,1536,(1280,690))}
@lru_cache(None)
def thing(name):
    x0,x1,_=PROP[name];a=np.asarray(Image.open(ROOT/'art/player/base3/props/broom-bow-arrow.png').convert('RGB'))[:,x0:x1];m=wear3.split(a);return a,m,E(m),wear3.palette([a[m].astype(float)],24)
def prop(name,hand,to,size=1):
    """소품을 손에 쥐인다. hand는 쥔 손, to는 소품의 위쪽이 가리키는 곳(둘 다 도트 자리). 큰 그림을 돌린 뒤 도트로 바꿔 깨지지 않는다"""
    x0,x1,(ax,ay)=PROP[name];a,m,deep,P=thing(name);u=np.array(to,float)-hand;u/=np.hypot(*u);v=np.array([-u[1],u[0]])
    yy,xx=np.meshgrid(J,J,indexing='ij');dx,dy=xx-hand[0],yy-hand[1];sx=np.floor((dx*v[0]+dy*v[1])/size/B.K*G+ax-x0).astype(int);sy=np.floor(-(dx*u[0]+dy*u[1])/size/B.K*G+ay).astype(int)
    ok=(sx>=0)&(sx<a.shape[1])&(sy>=0)&(sy<a.shape[0]);sx,sy=sx.clip(0,a.shape[1]-1),sy.clip(0,a.shape[0]-1);M=ok&m[sy,sx];W=M*np.where(deep[sy,sx]>2.5,1,.04);f=lambda e:e.reshape(N,Q,N,Q,-1).sum((1,3));s=f(W);return wear3.snap(f(a[sy,sx]*W[...,None])/np.maximum(s,1e-6),wear3.whole(f(M*1)[...,0]>Q*Q/2,12),P)
def arms(d,arm,b):
    """옷 위에 다시 겹칠 팔과 손만 남긴다"""
    keep=arm&np.isin(d,(2,3));o=b.copy();o[~(keep|(grow(keep,2*R)&(d==0)))]=0;return o
def slim(d,b,bottom):
    """하의 허리 옆으로 비치는 몸통을 지운다. 팔과 다리는 건드리지 않는다"""
    on=bottom[...,3]>0;ys=np.nonzero(on.any(1))[0];o=b.copy();e=grow(np.isin(d,(2,3)),2*R)
    xs=np.nonzero(on.any(0))[0];cx=np.clip(np.arange(N),xs[0],xs[-1]);waist=on.argmax(0)[cx];under=np.arange(N)[:,None]>waist[None]      # 기울어진 허리: 세로줄마다 허리선 아래만 지운다
    for y in range(ys[0]+1,min(ys[0]+30*R,N)):
        x=np.nonzero(on[y])[0]
        if len(x):m=np.ones(N,bool);m[x[0]:x[-1]+1]=False;o[y,m&~e[y]&under[y]]=0
    low=np.zeros(d.shape,bool);low[ys[0]+8*R:]=True;low&=under;belly=low&(d==1)               # 가랑이 밑으로 비치는 배도 지운다
    o[belly|(grow(belly,2*R)&low&(d==0)&~on)]=0;return o
def tuck(bottom,top,d,arm,near=8*R):
    """상의 옆으로 삐져나온 허리만 지운다. 들거나 굽힌 다리를 감싼 바지는 남긴다"""
    leg=np.isin(d,(2,3))&~arm;b=bottom.copy();b[(wear3.tuck(bottom,top)[...,3]==0)&~grow(leg,near)]=0;return b
def seal(top,d,arm,bottom=None,hip=162*R):
    """몸 그림과 옷 그림의 손 크기가 조금 달라 생긴 틈을 옆의 옷 색으로 메운다. 가슴 아래에서만, 손은 건드리지 않는다"""
    on=top[...,3]>0;b=np.zeros(d.shape+(4,),'uint8');b[...,3]=255;hand=arms(d,arm,b)[...,3]>0;o=top.copy();gap=np.zeros(d.shape,bool);last=np.nonzero(on.any(1))[0][-1]
    for y in range(hip-12*R,last-2*R):
        x=np.nonzero(on[y]|hand[y])[0]
        if on[y].any():gap[y,x[0]:x[-1]+1]=~on[y,x[0]:x[-1]+1]&~hand[y,x[0]:x[-1]+1]
    m=np.pad(on|hand,8*R);gap&=(E(E(~m)<=2.5*R)>2.5*R)[8*R:-8*R,8*R:-8*R]                       # 좁은 틈만 메운다. 팔과 몸통 사이의 벌어진 자리는 틈이 아니다
    core=E(gap)>1.5;gap&=E(~core)<=1.5 if core.any() else False                                                      # 손과 옷이 만나는 모서리의 실낱은 메우지 않는다
    z,m=label(gap);n=np.bincount(z.ravel());big=n>60*R*R;big[0]=False;gap&=~big[z]
    for c in np.unique(z[hip-12*R:hip]):gap[z==c]=False                                        # 큰 빈 곳과 드러난 어깨는 틈이 아니다
    if bottom is not None:      # 상의 안쪽으로 비치는 하의는 언제나 틈이다
        for y in range(hip-12*R,last-6*R):
            x=np.nonzero(on[y])[0]
            if len(x):s=slice(x[0],x[-1]+1);gap[y,s]|=(bottom[y,s,3]>0)&~on[y,s]&~hand[y,s]
    lum=top[...,:3].astype(int).sum(-1);ok=on&(lum>420)
    if ok.sum()<on.sum()*.3:v=lum[on];v=np.median(v[v>np.percentile(v,30)]);ok=on&(abs(lum-v)<v*.15)      # 어두운 옷은 밝은 무늬가 아니라 바탕색으로 메운다
    i=E(~ok if ok.any() else ~on,return_distances=False,return_indices=True);o[gap]=top[i[0][gap],i[1][gap]];return o
