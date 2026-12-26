"""새 몸의 옷 그림(art/player/base3/wear/<이름>.png)에서 옷만 떼어 512칸 도트로 찍는다

python tools/hd-wear/wear3.py 025-plum-knit  → art/player/base3/dots/025-plum-knit/stand-<방향>.webp

마네킹 색과 마젠타를 빼고 남은 것이 옷이다. 그림 14px이 몸의 한 칸이라 몸 도트(발 가운데 x=256, 발바닥 y=480)에 그대로 겹친다.
도트 하나의 색은 그 자리 그림 색의 평균이다. 그래서 가는 줄과 음영이 끊기지 않고, 가장자리만 또렷하게 자른다(반투명 칸은 없다).
"""
import sys,json
from functools import lru_cache
import numpy as np
from PIL import Image
from scipy.cluster.vq import kmeans2
from scipy.ndimage import distance_transform_edt as E,label
from body3 import K as DOT,Path,arms
from sheets3 import ROOT,ORDER,G,FOOT
N=512;Q=4;COLORS=48                                                                        # 옷 한 벌의 색 수
# 입히는 순서: 몸 stand → 하의 → 몸 arms(하의 앞에 오는 팔) → 상의. 상의 밑단보다 위에서 옷 밖으로 나온 하의는 지운다(tuck)
# 옷마다의 값은 art/player/base3/wear.json에 있다. blue는 파란 밑그림: 초록과 파랑을 바꿔 계산하고 마지막에 되돌린다
KIND=json.loads((ROOT/'art/player/base3/wear.json').read_text(encoding='utf-8'))
def back(o,name):return o[...,[0,2,1,3]] if KIND[name].get('blue') else o
def split(a):
    """옷인 곳. 가장자리의 섞인 색은 바깥으로 본다"""
    r,g,b=(a[...,i].astype(int) for i in range(3));return ~((r-g>110)&(b-g>110))&~((g-r>25)&(g-b>25))
def master(name):
    """모양을 정하는 그림. 사진으로 물들인 옷은 옷본의 모양을 쓴다"""
    if 'dye' not in KIND[name]:return cells(name)
    o=cells(KIND[name]['dye']);return {**o,**{n.replace('right','left'):o[n][:,::-1] for n in('right','back-right')}}
def cells(name):
    a=np.asarray(Image.open(ROOT/f'art/player/base3/wear/{name}.png').convert('RGB'));return {n:a[i//3*512:i//3*512+512,i%3*512:i%3*512+512] for i,n in enumerate([*ORDER,'left','back-left']) if i//3*512<len(a)}
J=(np.arange(N*Q)+.5)/Q;X=np.floor((J-N/2)/DOT*G+256).astype(int);Y=np.floor((J-N*15/16)/DOT*G+FOOT).astype(int)
def soften(a,m,x=X,y=Y):
    """그림 a에서 m인 곳을 도트로 옮긴다. x, y는 도트를 Q로 나눈 점마다 그림의 어디인지. 배경이 섞인 가장자리 색은 되도록 쓰지 않는다"""
    h,w=m.shape;u=np.nonzero((x>=0)&(x<w))[0];v=np.nonzero((y>=0)&(y<h))[0];u=slice(u[0]//Q*Q,min(-(-(u[-1]+1)//Q)*Q,N*Q));v=slice(v[0]//Q*Q,min(-(-(v[-1]+1)//Q)*Q,N*Q));sx,sy=x[u].clip(0,w-1),y[v].clip(0,h-1);ok=(x[u]>=0)&(x[u]<w);ov=(y[v]>=0)&(y[v]<h)
    ix=np.ix_(sy,sx);M=(m[ix]&ok&ov[:,None]).astype(float);W=M*np.where(E(m)[ix]>2.5,1,.04);C=a[ix].astype(float)*W[...,None];f=lambda e:e.reshape(M.shape[0]//Q,Q,M.shape[1]//Q,Q,-1).sum((1,3));n=f(M)[...,0];s=f(W);c=f(C)/np.maximum(s,1e-6)
    col=np.zeros((N,N,3));on=np.zeros((N,N),bool);b=np.s_[v.start//Q:v.stop//Q,u.start//Q:u.stop//Q];col[b]=c;on[b]=n>Q*Q/2;return col,on
def palette(colors,n=COLORS):
    """옷의 색표. 서 있는 그림에서 만들어 모든 장면이 함께 쓴다. 멈췄다 걸을 때 옷 색이 바뀌지 않는다"""
    q=np.concatenate(colors);q=q[np.random.default_rng(1).permutation(len(q))[:24000]];c,_=kmeans2(q,n,seed=4,minit='++');P=c[np.argsort(c.sum(1))].clip(0,255).round()
    # 마네킹과 닿은 외곽선에 섞인 초록빛은 가장 가까운 어두운 옷 색으로 바꾼다(초록 물건은 파랑 밑그림을 쓴다)
    dark=P.sum(1)<P.sum(1).max()*.45;green=dark&(P[:,1]-P[:,[0,2]].max(1)>3);own=np.nonzero(dark&~green)[0]
    if len(own):
        for i in np.nonzero(green)[0]:P[i]=P[own[((P[own]-P[i])**2).sum(1).argmin()]]
    return P
def snap(col,on,P):
    """색표에서 가장 가까운 색으로"""
    o=np.zeros((N,N,4),'uint8');o[on,:3]=P[((col[on][:,None]-P)**2).sum(-1).argmin(-1)];o[on,3]=255;return o
def whole(on,least=30):
    """부스러기와 한 줄로 튀어나온 점을 뺀다"""
    z,_n=label(on,np.ones((3,3)));s=np.bincount(z.ravel());s[0]=0;on=on&(s[z]>least)
    for _ in range(2):p=np.pad(on,1);on=on&(p[:-2,1:-1]*1+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:]>1)
    return on
def mosaic(col,on,d=3):
    """도트판에 찍은 옷(cloth3.py)은 d칸짜리 도트마다 색이 하나다. 옮기면서 섞인 가장자리 줄을 도트의 가운뎃값으로 되돌린다"""
    n=-(-N//d);p=n*d-N;f=lambda a:np.pad(a,((0,p),(0,p),(0,0))).reshape(n,d,n,d,-1).transpose(0,2,1,3,4).reshape(n,n,d*d,-1);c,m=f(col),f(on[...,None])[...,0];y,x=np.nonzero(m.any(-1));q=np.where(m[y,x][...,None],c[y,x],np.nan);k=np.zeros((n,n,3));k[y,x]=np.nanmedian(q,1);return np.repeat(np.repeat(k,d,0),d,1)[:N,:N],on
def chunky(col,on,d=3):
    """고운 그림을 새 코스튬(037~045)과 같은 굵은 도트로 바꾼다. 도트 하나(d칸)의 색은 하나이고 반 넘게 찬 도트만 켠다. 둘레의 도트는 어두운 쪽을 골라 선이 끊기지 않는다"""
    n=-(-N//d);p=n*d-N;f=lambda a:np.pad(a,((0,p),(0,p),(0,0))).reshape(n,d,n,d,-1).transpose(0,2,1,3,4).reshape(n,n,d*d,-1);c,m=f(col),f(on[...,None])[...,0];full=m.sum(-1)*2>d*d;q=np.pad(full,1);rim=full&~(q[:-2,1:-1]&q[2:,1:-1]&q[1:-1,:-2]&q[1:-1,2:])
    y,x=np.nonzero(full);v=c[y,x];lum=np.where(m[y,x],v.sum(-1),1e9);o=np.argsort(lum,1);cnt=m[y,x].sum(1);k=np.zeros((n,n,3));at=np.where(rim[y,x],cnt//4,cnt//2);k[y,x]=v[np.arange(len(y)),o[np.arange(len(y)),at]];up=lambda a:np.repeat(np.repeat(a,d,0),d,1)[:N,:N];return up(k),up(full)
coarse=lambda name:KIND[name].get('coarse',False)
DRAWN=('cape3','gown3')                                                                      # 도트판에 그린 옷. 시트를 읽지 않고 그린 자리를 그대로 쓴다
drawn=lambda name:KIND[name].get('draw') in DRAWN
@lru_cache(None)
def stand(name):
    """서 있는 여섯 방향의 색과 자리, 그리고 색표"""
    if drawn(name):import cloth3,importlib;f=importlib.import_module(KIND[name]['draw']).DRAW[name];o={n:mosaic(*soften(*f(cloth3.standing(n)))) for n in ORDER};return o,palette([c[on] for c,on in o.values()])
    M=master(name);o={n:soften(c,split(M[n])) for n,c in cells(name).items()};o={n:(c,whole(on)) for n,(c,on) in o.items()};o={n:chunky(*q) for n,q in o.items()} if coarse(name) else o;return o,palette([c[on] for c,on in o.values()],*((24,) if coarse(name) else ()))
def dots(a,col,on,P,arm):
    m=split(a);e=~m&(a[...,1].astype(int)<205)&(a[...,0]<120);_,ink=soften(a,e)            # 옷과 손이 맞닿는 선: 몸 도트와 조금 어긋나도 끊기지 않게
    o=snap(col,on,P);line=arm&~on&ink&(E(~on)<=4.3);o[line]=(*P[0].astype('uint8'),255);return o
def tuck(bottom,top):
    """상의에 덮이는 높이에서 옆으로 삐져나온 하의를 지운다"""
    b=bottom.copy();on=top[...,3]>0;h=np.nonzero(on.any(1))[0][-1]-8;m=~on;m[h:]=False;b[m]=0;return b
def main(name):
    cs=master(name);S,P=stand(name);d=ROOT/f'art/player/base3/dots/{name}';d.mkdir(parents=True,exist_ok=True);out={n:dots(c,*S[n],P,arms(n,True)) for n,c in cs.items()}
    for n in('right','back-right'):out.setdefault(n.replace('right','left'),out[n][:,::-1].copy())      # 물들인 옷은 두 방향을 따로 칠해 등의 글자가 뒤집히지 않는다
    for n,a in out.items():                                                               # 옷과 손 외곽선 사이에 남은 살점 부스러기는 선으로
        b=np.asarray(Image.open(d.parent/f'charcoal/stand-{n}.webp').convert('RGBA'));s=(b[...,3]>0)&(b[...,:3].sum(-1)>90)&(a[...,3]==0);z,_n=label(s);c=np.bincount(z.ravel());c[0]=999;a[(c[z]<64)&arms(n,True)]=(*P[0].astype('uint8'),255)
    for n,a in out.items():Image.fromarray(back(a,name)).save(d/f'stand-{n}.webp',lossless=True,exact=True)
if __name__=='__main__':
    for n in sys.argv[1:] or [k for k,v in KIND.items() if v['slot'] in('top','outer','onepiece','bottom','shoes','gloves') and 'dye' not in v]:main(n)
