"""받은 동작 그림(몸, 옷)을 장면마다 256칸 도트로 바꾼다. 그림은 고치지 않고 자리만 몸 그림에 맞춘다.

몸 그림: 몸통 #00EC00, 가까운 팔다리 #A0FF00, 먼 팔다리 #00B050, 외곽선 #006000, 배경 #FF00FF. 여섯 칸.
입히는 순서: 뒤쪽 머리 → 먼 팔 → 몸 → 하의 → 가까운 팔 → 상의 → 머리와 표정 → 앞쪽 머리.
"""
import numpy as np
from PIL import Image
from scipy.ndimage import label
import body3 as B
import wear3
from sheets3 import ROOT,G,FOOT
N=256;Q=8;KEY=np.array([[0,96,0],[0,236,0],[160,255,0],[0,176,80],[255,0,255]])
SKIN={'light':[(43,24,32),(255,232,224),(255,232,224),(247,208,203)],'charcoal':[(23,18,25),(84,79,90),(84,79,90),(66,61,73)]}
j=(np.arange(N*Q)+.5)/Q;X=np.floor((j-128)/B.K*G+256).astype(int);Y=np.floor((j-240)/B.K*G+FOOT).astype(int)
def split(a):
    """옷인 곳. 마네킹의 어두운 초록 외곽선도 뺀다"""
    r,g,b=(a[...,i].astype(int) for i in range(3));return wear3.split(a)&~((g>r+8)&(g>b+8))
def cells(path):
    a=np.asarray(Image.open(path).convert('RGB'));return [a[i//3*512:i//3*512+512,i%3*512:i%3*512+512] for i in range(6)]
def place(l,out,dx=0,dy=0):
    """그림의 색 번호 판을 도트 좌표로 옮긴다. dx, dy는 그림이 몸 그림에서 밀린 픽셀"""
    x,y=X+dx,Y+dy;u=(x>=0)&(x<512);v=(y>=0)&(y<512);b=np.full((N*Q,N*Q),out);b[np.ix_(v,u)]=l[np.ix_(y[v],x[u])];return b
def man(c):
    """마네킹 색 번호: 0 외곽선 1 몸통 2 가까운 팔다리 3 먼 팔다리 4 그 밖"""
    a=c.astype(int);l=((a[...,None,:]-KEY)**2).sum(-1).argmin(-1);l[split(c)]=4;return l
def neck(l):
    """목 위쪽 높이와 가로 가운데. 머리와 머리카락을 여기에 얹는다. 팔이 몸통을 나눠도 가장 위의 큰 덩어리가 목이다"""
    m=l==1;z,_=label(m);q=np.bincount(z.ravel());q[0]=0;m=z==z[np.isin(z,np.nonzero(q>1500)[0])][0];t=np.nonzero(m.sum(1)>40)[0].min();r=np.nonzero(m[t+22])[0];return int(t),(r.min()+r.max())/2,int(r.max()-r.min())
def body(c):
    b=place(man(c),4);return np.stack([(b==k).reshape(N,Q,N,Q).sum((1,3)) for k in range(5)],-1).argmax(-1)
def offset(c,ref,top):
    """옷 그림의 마네킹이 몸 그림에서 얼마나 밀렸는지 찾는다. 상의는 목과 손, 하의는 발에 맞춘다"""
    q=np.s_[20:365] if top else np.s_[300:];part=(1,2,3) if top else (2,3)
    m,r,w=man(c)[q],man(ref)[q],split(c)[q];leg=np.isin(m,part)[20:-20,20:-20][::2,::2];w=w[20:-20,20:-20][::2,::2];R=np.isin(r,part);best=(-1,0,0)
    for dy in range(-16,17):
        for dx in range(-14,15):
            b=R[20-dy:R.shape[0]-20-dy,20-dx:R.shape[1]-20-dx][::2,::2]&~w;s=(leg&b).sum()/max((leg|b).sum(),1)      # 옷에 가린 자리는 견주지 않는다
            if s>best[0]:best=(s,dx,dy)
    return best
def cloth(cs,ref,name,top):
    """색은 서 있는 그림의 색표를 그대로 쓴다. 멈췄다 걸을 때 옷 색이 바뀌지 않는다"""
    kd=wear3.KIND[name];P=wear3.palette(wear3.cells(name),kd['n']);out=[];info=[]
    fit=[offset(c,r,top) for c,r in zip(cs,ref)];dx,dy=(int(np.median([f[k] for f in fit])) for k in (1,2))      # 여섯 장면을 같은 만큼 옮겨야 허리와 글자가 떨리지 않는다
    for c,(s,x,y) in zip(cs,fit):
        info.append((round(float(s),3),x-dx,y-dy));m=split(c);i=(((c[...,None,:]-P)*wear3.W)**2).sum(-1).argmin(-1);i[~m]=len(P)
        l,on=wear3.vote(place(i,len(P),dx,dy),P,kd.get('thin',1),kd.get('trim',1));z,_=label(on,np.ones((3,3)));q=np.bincount(z.ravel());on&=q[z]>40;o=np.zeros((N,N,4),'uint8');o[on,:3]=P[l[on]];o[on,3]=255;out.append(wear3.back(o,name))
    return out,info
# 소품: 그림에서의 자리(왼쪽, 오른쪽), 손에 쥐는 점
PROP={'broom':(0,512,(256,540)),'bow':(512,1024,(812,512)),'arrow':(1024,1536,(1280,690))}
def prop(name,hand,to,n=9,size=1):
    """소품을 손에 쥐인다. hand는 쥔 손, to는 소품의 위쪽이 가리키는 곳(둘 다 도트 자리). 큰 그림을 돌린 뒤 도트로 바꿔 깨지지 않는다"""
    x0,x1,(ax,ay)=PROP[name];a=np.asarray(Image.open(ROOT/'art/player/base3/props/broom-bow-arrow.png').convert('RGB'))[:,x0:x1];P=wear3.palette({0:a},n)
    m=wear3.split(a);i=(((a[...,None,:]-P)*wear3.W)**2).sum(-1).argmin(-1);i[~m]=n;u=np.array(to,float)-hand;u/=np.hypot(*u);v=np.array([-u[1],u[0]])
    yy,xx=np.meshgrid(j,j,indexing='ij');dx,dy=xx-hand[0],yy-hand[1];sx=np.floor((dx*v[0]+dy*v[1])/size/B.K*G+ax-x0).astype(int);sy=np.floor(-(dx*u[0]+dy*u[1])/size/B.K*G+ay).astype(int)
    ok=(sx>=0)&(sx<a.shape[1])&(sy>=0)&(sy<a.shape[0]);b=np.full(sx.shape,n);b[ok]=i[sy[ok],sx[ok]];l,on=wear3.vote(b,P,1,1);o=np.zeros((N,N,4),'uint8');o[on,:3]=P[l[on]];o[on,3]=255;return o
def arms(d,b,bottom=170):
    """옷 위에 다시 겹칠 팔과 손만 남긴다. d는 색 번호 도트, b는 색을 입힌 몸. 다리는 덩어리의 윗부분이 낮아 빠진다"""
    keep=np.zeros(d.shape,bool)
    for k in(2,3):
        z,m=label(d==k)
        for c in range(1,m+1):
            q=z==c
            if q.sum()>12 and np.nonzero(q.any(1))[0][0]<bottom:keep|=q
    e=keep.copy()
    for y in(-2,-1,0,1,2):
        for x in(-2,-1,0,1,2):e|=np.roll(keep,(y,x),(0,1))
    o=b.copy();o[~(keep|(e&(d==0)))]=0;return o
def slim(d,b,bottom):
    """하의 허리 옆으로 비치는 몸통을 지운다. 팔과 다리는 건드리지 않는다"""
    on=bottom[...,3]>0;ys=np.nonzero(on.any(1))[0];o=b.copy();limb=np.isin(d,(2,3));e=limb.copy()
    for y in(-2,-1,0,1,2):
        for x in(-2,-1,0,1,2):e|=np.roll(limb,(y,x),(0,1))
    xs=np.nonzero(on.any(0))[0];cx=np.clip(np.arange(N),xs[0],xs[-1]);waist=on.argmax(0)[cx];under=np.arange(N)[:,None]>waist[None]      # 기울어진 허리: 세로줄마다 허리선 아래만 지운다
    for y in range(ys[0]+1,min(ys[0]+30,N)):
        x=np.nonzero(on[y])[0]
        if len(x):m=np.ones(N,bool);m[x[0]:x[-1]+1]=False;o[y,m&~e[y]&under[y]]=0
    low=np.zeros(d.shape,bool);low[ys[0]+8:]=True;low&=under;belly=low&(d==1);g=belly.copy()      # 가랑이 밑으로 비치는 배도 지운다
    for y in(-2,-1,0,1,2):
        for x in(-2,-1,0,1,2):g|=np.roll(belly,(y,x),(0,1))
    o[belly|(g&low&(d==0)&~on)]=0;return o
def tuck(bottom,top,d,near=8,hip=170):
    """상의 옆으로 삐져나온 허리만 지운다. 들거나 굽힌 다리를 감싼 바지는 남긴다"""
    leg=np.zeros(d.shape,bool)
    for k in(2,3):
        z,m=label(d==k)
        for c in range(1,m+1):
            q=z==c
            if np.nonzero(q.any(1))[0][0]>=hip:leg|=q
    from scipy.ndimage import distance_transform_edt as E
    b=bottom.copy();b[(wear3.tuck(bottom,top)[...,3]==0)&~(E(~leg)<=near)]=0;return b
def seal(top,d,bottom=None,hip=162):
    """몸 그림과 옷 그림의 손 크기가 조금 달라 생긴 틈을 옆의 옷 색으로 메운다. 가슴 아래에서만, 손은 건드리지 않는다"""
    from scipy.ndimage import distance_transform_edt as E
    on=top[...,3]>0;b=np.zeros(d.shape+(4,),'uint8');b[...,3]=255;b[...,0]=1;hand=arms(d,b)[...,3]>0;o=top.copy();gap=np.zeros(d.shape,bool)
    for y in range(hip-12,np.nonzero(on.any(1))[0][-1]-2):
        x=np.nonzero(on[y])[0]
        if len(x):gap[y,x[0]:x[-1]+1]=~on[y,x[0]:x[-1]+1]&~hand[y,x[0]:x[-1]+1]
    z,m=label(gap)
    for c in range(1,m+1):
        if (z==c).sum()>60 or np.nonzero((z==c).any(1))[0][0]<hip:gap[z==c]=False      # 큰 빈 곳과 드러난 어깨는 틈이 아니다
    if bottom is not None:      # 상의 안쪽으로 비치는 하의는 언제나 틈이다
        for y in range(hip-12,np.nonzero(on.any(1))[0][-1]-6):
            x=np.nonzero(on[y])[0]
            if len(x):s=slice(x[0],x[-1]+1);gap[y,s]|=(bottom[y,s,3]>0)&~on[y,s]&~hand[y,s]
    ok=on&(top[...,:3].astype(int).sum(-1)>420);i=E(~ok,return_distances=False,return_indices=True);o[gap]=top[i[0][gap],i[1][gap]];return o

