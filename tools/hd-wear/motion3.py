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
        l,on=wear3.vote(place(i,len(P),dx,dy),P,kd.get('thin',1),kd.get('trim',1));z,_=label(on,np.ones((3,3)));q=np.bincount(z.ravel());on&=q[z]>40;o=np.zeros((N,N,4),'uint8');o[on,:3]=P[l[on]];o[on,3]=255;out.append(o)
    return out,info
