"""새 몸의 옷 그림(art/player/base3/wear/<이름>.png)에서 옷만 떼어 256칸 도트로 찍는다

python tools/hd-wear/wear3.py 025-plum-knit  → art/player/base3/dots/025-plum-knit/stand-<방향>.webp

마네킹 색과 마젠타를 빼고 남은 것이 옷이다. 그림 14px이 몸의 한 칸이라 몸 도트(발 가운데 x=128, 발바닥 y=240)에 그대로 겹친다.
"""
import sys,json
import numpy as np
from PIL import Image
from scipy.cluster.vq import kmeans2
from scipy.ndimage import label
from body3 import K as DOT,Path,arms
from sheets3 import ROOT,ORDER,G,FOOT
N=256;Q=8;W=np.array([.55,.9,.4])
# n 색 수, thin 밝은 바탕의 가는 무늬가 묻히지 않게 주는 무게, trim 바느질 선의 무게
# 입히는 순서: 몸 stand → 하의 → 몸 arms(하의 앞에 오는 팔) → 상의. 상의 밑단보다 위에서 옷 밖으로 나온 하의는 지운다(tuck)
# 옷마다의 값은 art/player/base3/wear.json에 있다. blue는 파란 밑그림: 초록과 파랑을 바꿔 계산하고 마지막에 되돌린다
KIND=json.loads((ROOT/'art/player/base3/wear.json').read_text(encoding='utf-8'))
def back(o,name):return o[...,[0,2,1,3]] if KIND[name].get('blue') else o
def split(a):
    """옷인 곳. 가장자리의 섞인 색은 바깥으로 본다"""
    r,g,b=(a[...,i].astype(int) for i in range(3));return ~((r-g>110)&(b-g>110))&~((g-r>25)&(g-b>25))
def cells(name):
    a=np.asarray(Image.open(ROOT/f'art/player/base3/wear/{name}.png').convert('RGB'));return {n:a[i//3*512:i//3*512+512,i%3*512:i%3*512+512] for i,n in enumerate(ORDER)}
def palette(cs,n):
    q=np.concatenate([c[split(c)] for c in cs.values()]).astype(float);q=q[np.random.default_rng(1).permutation(len(q))[:16000]]
    c,_=kmeans2(q*W,n,seed=4,minit='++');c=c/W;P=c[np.argsort(c.sum(1))].clip(0,255).round()
    # 마네킹과 닿은 외곽선에 섞인 초록빛은 가장 가까운 어두운 옷 색으로 바꾼다(초록 물건은 파랑 밑그림을 쓴다)
    dark=P.sum(1)<P.sum(1).max()*.45;green=dark&(P[:,1]-P[:,[0,2]].max(1)>3);own=np.nonzero(dark&~green)[0]
    if len(own):
        for i in np.nonzero(green)[0]:P[i]=P[own[((P[own]-P[i])**2).sum(1).argmin()]]
    return P
def vote(big,P,thin=1,trim=1):
    """촘촘한 색 번호 판에서 도트마다 가장 많은 색을 고른다"""
    k=len(P)
    n=np.stack([(big==c).reshape(N,Q,N,Q).sum((1,3)) for c in range(k+1)],-1).astype(float);on=n[...,:k].sum(-1)>Q*Q/2
    for c in range(k):n[...,c]*=1+(thin-1)*(P[c].sum()<P.sum(1).max()*.86)                 # 밝은 바탕 위 가는 줄
    for c in range(k):n[...,c]*=trim if P[c,0]>P[c,2]+30 and trim>1 else 1                # 남색 천 위의 갈색 바느질
    l=n[...,:k].argmax(-1)
    for _ in range(2):                                                                    # 홀로 떨어진 점은 둘레 색으로
        bad=np.zeros((N,N),bool)
        for c in range(k):z,_n=label((l==c)&on,np.ones((3,3)));s=np.bincount(z.ravel());s[0]=99;bad|=s[z]<3
        p=np.pad(np.where(on&~bad,l,-1),1,constant_values=-1);b=np.stack([p[1+i:N+1+i,1+h:N+1+h] for i in(-1,0,1) for h in(-1,0,1) if i or h],-1);c=np.stack([(b==t).sum(-1) for t in range(k)],-1);l=np.where(bad&(c.max(-1)>0),c.argmax(-1),l)
    return l,on
def dots(a,P,thin,trim,arm):
    m=split(a);idx=(((a[...,None,:]-P)*W)**2).sum(-1).argmin(-1);k=len(P);idx[~m]=k
    j=(np.arange(N*Q)+.5)/Q;x=np.floor((j-128)/DOT*G+256).astype(int);y=np.floor((j-240)/DOT*G+FOOT).astype(int);u=(x>=0)&(x<512);v=(y>=0)&(y<512)
    big=np.full((N*Q,N*Q),k);big[np.ix_(v,u)]=idx[np.ix_(y[v],x[u])];l,on=vote(big,P,thin,trim)
    z,_n=label(on,np.ones((3,3)));s=np.bincount(z.ravel());on&=s[z]>8
    e=~m&(a[...,1].astype(int)<205)&(a[...,0]<120);big=np.zeros((N*Q,N*Q),bool);big[np.ix_(v,u)]=e[np.ix_(y[v],x[u])]     # 옷과 손이 맞닿는 선: 몸 도트와 반 점 어긋나도 끊기지 않게
    near=np.pad(on,2);near=np.any([near[2+i:N+2+i,2+h:N+2+h] for i in range(-2,3) for h in range(-2,3) if abs(i)+abs(h)<3],0);line=arm&~on&near&(big.reshape(N,Q,N,Q).sum((1,3))>Q*Q*.33);on|=line;l[line]=0
    o=np.zeros((N,N,4),'uint8');o[on,:3]=P[l[on]];o[on,3]=255;return o
def tuck(bottom,top):
    """상의에 덮이는 높이에서 옆으로 삐져나온 하의를 지운다"""
    b=bottom.copy();on=top[...,3]>0;h=np.nonzero(on.any(1))[0][-1]-4;m=~on;m[h:]=False;b[m]=0;return b
def main(name):
    cs=cells(name);kd=KIND[name];P=palette(cs,kd['n']);d=ROOT/f'art/player/base3/dots/{name}';d.mkdir(parents=True,exist_ok=True)
    out={n:dots(c,P,kd.get('thin',1),kd.get('trim',1),arms(n,True)) for n,c in cs.items()}
    for n in('right','back-right'):out[n.replace('right','left')]=out[n][:,::-1].copy()
    for n,a in out.items():                                                               # 옷과 손 외곽선 사이에 남은 살점 부스러기는 선으로
        b=np.asarray(Image.open(d.parent/f'charcoal/stand-{n}.webp').convert('RGBA'));s=(b[...,3]>0)&(b[...,:3].sum(-1)>90)&(a[...,3]==0);z,_n=label(s);c=np.bincount(z.ravel());c[0]=99;a[(c[z]<16)&arms(n,True)]=(*P[0].astype('uint8'),255)
    for n,a in out.items():Image.fromarray(back(a,name)).save(d/f'stand-{n}.webp',lossless=True,exact=True)
if __name__=='__main__':
    for n in sys.argv[1:] or [k for k,v in KIND.items() if v['slot'] in('top','outer','onepiece','bottom','shoes','gloves') and 'dye' not in v]:main(n)
