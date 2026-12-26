"""가방, 책, 긴 스커트를 아이콘 그림에서 옮겨 1번 판(여섯 방향)을 만들고, 단발을 짧게 잘라 숏컷을 만든다. 새로 그리지 않는다.

python tools/hd-wear/icon3.py                    → 아래의 모든 것
python tools/hd-wear/icon3.py 019-black-trek

가방 앞판은 등 쪽 방향에, 어깨끈은 아이콘의 끈을 길이대로 펴서 앞쪽 방향의 어깨에 두른다. 책은 입은 사람의 오른손에 든다.
스커트는 아이콘의 주름을 허리에서 치맛단까지 새 폭에 맞춰 펴고 리본과 단추를 따로 얹는다. 동작은 one3.py가 만든다.
댄스 조교의 머리띠(coach-band)도 예전 그림에서 옮긴다. 이것만 바로 dev/img/innkeeper에 둔다.
숏컷은 단발(024)의 도트를 자르고, 자른 끝은 단발 앞머리의 뾰족한 끝 모양을 따른다.
결과는 art/player/base3/wear/<이름>.png에 두고 도트까지 만든다. 외곽선은 다른 옷과 같은 굵기로 더한다. 그 뒤는 export3.py.
"""
import sys
from functools import lru_cache
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as E,gaussian_filter,label,map_coordinates,zoom
from sheets3 import ROOT,ORDER
import pants3
BASE=ROOT/'art/player/base3';MAN=ROOT/'art/player/template/base/wear-green.png';BG=(255,0,255)
# cut: 가방 몸만 남기는 자리. y마다 (왼쪽 끝, 오른쪽 끝). 그 밖의 끈과 고리는 뺀다. strap: 아이콘에서 끈 한가운데의 길과 반너비
BAGS={
 '019-black-trek':dict(cut=[(12,96,156),(36,90,158),(48,60,168),(60,40,174),(80,40,180),(100,40,184),(150,40,192),(160,40,220)],k=.95,top=38,mid=122,strap=[(182,41),(196,58),(200,90),(198,116),(195,130),(191,144)],half=8),
 '020-black-string':dict(cut=[(56,110,146),(62,90,158),(80,80,162),(100,70,166),(130,40,176),(140,40,220)],k=1.,top=58,mid=117,strap=[(160,30),(171,56),(176,90),(179,116),(181,130)],half=8),
 '021-black-bungee':dict(cut=[(12,92,166),(34,90,166),(46,60,176),(60,40,183),(80,40,187),(100,40,190),(130,40,190),(180,40,184),(222,40,180),(246,96,122)],k=.95,top=36,mid=124,strap=[(192,42),(203,66),(206,100),(203,134),(196,164),(190,186)],half=9),
 '022-beige-fur':dict(cut=[(56,112,158),(62,96,170),(72,66,180),(90,50,184),(100,40,192),(120,30,198),(150,20,204),(166,10,240)],k=.92,top=60,mid=124,strap=[(188,24),(200,52),(207,84),(210,112),(211,146)],half=5)}
VIEWS={'back':(257,1.),'back-right':(226,.94)}                                                # 가방 한가운데의 가로 자리와 좁아 보이는 정도
STRAPS={'front':[[(207,100),(199,128),(195,165),(188,200),(176,232)],[(307,100),(315,128),(319,165),(326,200),(338,232)]],
        'front-right':[[(190,100),(186,128),(184,165),(180,200),(172,232)],[(296,100),(303,126),(306,160),(309,192),(316,222)]],
        'right':[[(196,96),(238,104),(262,132),(266,170),(252,204)]],
        'back':[[(208,100),(204,116),(208,134)],[(306,100),(310,116),(306,134)]],'back-right':[[(190,100),(182,116),(180,136)],[(282,100),(286,116),(280,134)]]}
yy,xx=np.mgrid[:512,:512].astype(float)
@lru_cache(None)
def art(name):
    """아이콘은 두 픽셀이 한 점이다. 점 하나를 한 픽셀로 줄였다가 부드럽게 네 배로 키운다"""
    a=np.asarray(Image.open(ROOT/f'art/player/costumes/{name}/icon.png').convert('RGBA')).astype(float)[::2,::2];on=(a[...,3]>127).astype(float);w=np.maximum(gaussian_filter(on,.8),1e-3);near=E(on<.5,return_distances=False,return_indices=True);c=a[...,:3][near[0],near[1]]
    return np.stack([zoom(c[...,k],4,order=3,mode='nearest',grid_mode=True) for k in range(3)],-1).clip(0,255),zoom(gaussian_filter(on,.45),4,order=1,mode='grid-constant',grid_mode=True)
def still(name):
    """옷장 아이콘으로 쓸 그림. 아이콘을 매끈하게 두 배로 키운 것"""
    c,a=art(name);h=lambda v:(v[::2,::2]+v[1::2,::2]+v[::2,1::2]+v[1::2,1::2])/4;m=h(a)>.5;o=np.dstack([h(c).clip(0,255).round(),m*255]).astype('uint8');o[~m]=0;y,x=np.nonzero(m);return o[y.min():y.max()+1,x.min():x.max()+1]
def take(name,x,y):
    c,a=art(name);p=[y*2+.5,x*2+.5];return np.stack([map_coordinates(c[...,k],p,order=1,mode='nearest') for k in range(3)],-1),map_coordinates(a,p,order=1,mode='constant')
soft=lambda v:np.clip(v+.5,0,1)[...,None]
def ink(name):
    c,a=art(name);q=c[a>.9];return np.percentile(q,1,axis=0)*.8
def stick(o,c,on,line,wide=3.2):
    """모양 하나를 외곽선과 함께 얹는다"""
    z,n=label(on);b=np.bincount(z.ravel());b[0]=0;on=b[z]>150;d=E(~on);o[d<=wide]=line;o[on]=c[on];return d<=wide
def bag(name,cx,k,sx=1.,flip=False):
    B=BAGS[name];y=B['top']+(yy-112)/k;x=B['mid']+(xx-cx)/(k*sx)*(-1 if flip else 1);c,a=take(name,x,y);t=np.array(B['cut'],float);lo,hi=np.interp(y,t[:,0],t[:,1]),np.interp(y,t[:,0],t[:,2])
    return c,(a>.5)&(x>lo)&(x<hi)&(y>=t[0,0])
def ribbon(name,path,wide,flat=0):
    """아이콘의 끈을 길이대로 펴서 새 길에 두른다. wide는 새 반너비"""
    B=BAGS[name]
    def fine(p):p=np.array(p,float);s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];u=np.linspace(0,s[-1],120);from scipy.interpolate import CubicSpline;q=CubicSpline(s,p)(u);g=np.gradient(q,axis=0);g/=np.hypot(*g.T)[:,None];return q,g
    P,G=fine(path);Q,H=fine(B['strap']);d=np.hypot(xx[...,None]-P[:,0],yy[...,None]-P[:,1]);i=d.argmin(-1);r=(xx-P[i,0])*G[i,1]-(yy-P[i,1])*G[i,0];u=r/wide*B['half'];x=Q[i,0]+u*H[i,1];y=Q[i,1]-u*H[i,0];c,_=take(name,x,y);return c,(d.min(-1)<=wide)&(abs(r)<=wide)&(i>0)&(i<119)
def cells():
    a=np.asarray(Image.open(MAN).convert('RGB'));O={n:a[i//3*512:i//3*512+512,i%3*512:i%3*512+512].astype(float).copy() for i,n in enumerate(ORDER)}
    for o in O.values():o[man(o)]=(0,236,0)                                                  # 몸의 선은 지운다. 남기면 끈 옆의 선이 끈에 붙어 나온다
    return O
def man(c):return (c[...,1]>70)&(c[...,0]<200)&(c[...,2]<120)
def pack(name):
    B=BAGS[name];O=cells();line=ink(name);w=11 if B['half']>6 else 7
    for v in ORDER:
        o=O[v];body=man(o);base=o.copy();u='front-right' if v=='front-left' else v;lines=STRAPS[u]
        if v=='front-left':lines=[[(512-x,y) for x,y in p] for p in lines]
        if v in VIEWS:
            for p in lines:stick(o,*ribbon(name,p,w),line)
            cx,sx=VIEWS[v];stick(o,*bag(name,cx,B['k'],sx),line)
        else:
            if v!='front':                                                                 # 몸 뒤로 비어져 나온 가방
                c,on=bag(name,{'right':122,'front-right':176,'front-left':336}[v],B['k'],.62 if v=='right' else .8,flip=v=='front-left');stick(o,c,on,line);o[body]=base[body]
            for p in lines:
                c,on=ribbon(name,p,w);stick(o,c,on&binary(body),line)
                far=~binary(body,4);o[far&(E(~on)<8)]=np.where((abs(o-base).sum(-1)>0)[far&(E(~on)<8)][:,None],o[far&(E(~on)<8)],base[far&(E(~on)<8)])
    return O
def binary(m,r=0):return E(m)>r if r==0 else E(~m)<=r
HANDS={'front':(72,300,1.,0),'front-right':(58,300,.96,0),'right':(226,318,.72,0),'back-right':(404,292,.9,1),'back':(440,300,1.,1),'front-left':(112,294,.86,0)}
def book(name='010-apple-book'):
    """책은 손 뒤에 있다. 손이 책 위쪽 모서리를 쥔다"""
    O=cells();line=ink(name);k=.68
    for v in ORDER:
        o=O[v];base=o.copy();cx,top,sx,far=HANDS[v];x=128+(xx-cx)/(k*sx)*(-1 if far else 1);y=20+(yy-top)/k;c,a=take(name,x,y);hit=stick(o,c,a>.5,line);hold=man(base)&(yy<top+44);o[hold]=base[hold]
    return O
# ── 스커트 ────────────────────────────────────────────────
WAIST={'front':(254,100,150,0),'front-right':(238,96,140,.24),'right':(216,72,104,None),'back-right':(232,96,140,None),'back':(256,100,150,None),'front-left':(274,96,140,-.24)}   # 한가운데, 허리와 치맛단의 반너비, 앞 가운데가 돌아간 정도
BOW=[(106,26),(122,26),(127,29),(136,29),(141,26),(153,27),(153,44),(141,46),(157,62),(154,72),(148,76),(130,48),(126,48),(112,76),(99,66),(101,59),(116,46),(105,43)]
@lru_cache(None)
def pleats(name,rows=310,cols=480):
    """치마 주름만 네모나게 편 결. 리본 아래부터 치맛단까지이고, 단추는 위아래 천으로 덮는다"""
    a=np.asarray(Image.open(ROOT/f'art/player/costumes/{name}/icon.png').convert('RGBA'))[...,3]>127;Y=np.linspace(80,220,rows);e=np.array([(np.nonzero(q)[0][0],np.nonzero(q)[0][-1]) if q.any() else (128,128) for q in a],float);e=gaussian_filter(e,(4,0));lo,hi=np.interp(Y,np.arange(256),e[:,0])+5,np.interp(Y,np.arange(256),e[:,1])-5
    q=np.linspace(0,1,cols);x=lo[:,None]+q*(hi-lo)[:,None];y=np.repeat(Y[:,None],cols,1);c,_=take(name,x,y);z=np.zeros(x.shape,bool)
    for by in(73,93,116.5,140,164.5):z|=(abs(x-128.5)<7)&(abs(y-by)<8)
    for j in np.nonzero(z.any(0))[0]:k=~z[:,j];c[:,j]=np.stack([np.interp(np.arange(rows),np.nonzero(k)[0],c[k,j,i]) for i in range(3)],-1)
    return gaussian_filter(c,(5,1.6,0))
def skirt(name='003-olive-skirt',top=228,low=442):
    """초록 천이라 파란 밑그림처럼 초록과 파랑을 바꿔 둔다(wear.json의 blue)"""
    from long3 import inside
    legs=np.asarray(Image.open(ROOT/'art/player/template/base/legs-green.png').convert('RGB'));O={n:legs[i//3*512:i//3*512+512,i%3*512:i%3*512+512].astype(float).copy() for i,n in enumerate(ORDER)}
    swap=lambda c:c[...,[0,2,1]];line=swap(ink(name))
    for v in ORDER:
        o=O[v];cx,w0,w1,turn=WAIST[v];h=((yy-top)/(low-top));half=w0+(w1-w0)*h.clip(0,1)**.85;u=(xx-cx)/half;band=h<.12;q=u-(turn or 0)*(1-u*u) if turn is not None else u*.94+(.11 if v=='right' else 0)
        T=pleats(name);j=[(h-.12).clip(0,.88)/.88*(len(T)-1),((q.clip(-1,1)+1)/2*(T.shape[1]-1))];c=np.stack([map_coordinates(T[...,k],j,order=1,mode='nearest') for k in range(3)],-1);bc,_=take(name,95.5+abs((q*46)%22-11),18+h/.12*24);c=np.where(band[...,None],bc,c)
        wave=1-.032*(.5-.5*np.cos((q+.12)*np.pi*4.2))-.03*q*q;on=(abs(u)<1)&(h>=0)&(h<wave)                          # 치맛단은 아이콘처럼 주름마다 둥글게 물결친다
        c=np.where(((h>.12)&(h<.2))[...,None],c*(.72+.28*((h-.12)/.08).clip(0,1))[...,None],c);stick(o,swap(c),on,line,5);m=on&(abs(h-.12)<.009);o[m]=line
        if turn is not None:
            k=1.3;bx=cx+turn*half
            for by in(.36,.5,.64,.78):
                hh=top+by*(low-top);xc=cx+turn*(w0+(w1-w0)*by**.85);xi,yi=128.5+(xx-xc)/1.25,73+(yy-hh)/1.25;c,_=take(name,xi,yi);r=np.hypot(xi-128.5,yi-73);o[r<5.4]=line;o[r<3.9]=(swap(c)*1.12)[r<3.9]
            xi,yi=128+(xx-(cx+turn*w0))/(k*(1 if v=='front' else .93)),36+(yy-(top+26))/k;c,_=take(name,xi,yi);stick(o,swap(c)*1.06,inside(BOW,xi,yi)>.6,line,3.4)
    return O
# ── 숏컷 ─────────────────────────────────────────────────
def spline(p):p=np.array(p,float);return lambda v:np.interp(v,p[:,0],p[:,1])
HEM={'front':[(0,250),(48,262),(70,318),(98,376),(112,352),(126,292),(127,600),(384,600),(385,292),(400,352),(414,376),(442,318),(464,262),(512,250)],
 'front-right':[(0,270),(30,290),(62,334),(100,352),(135,322),(160,340),(180,378),(192,320),(193,600),(432,600),(434,318),(449,366),(468,318),(492,262),(512,250)],
 'right':[(0,280),(28,318),(60,392),(105,424),(160,414),(190,344),(222,316),(252,322),(272,350),(287,380),(302,300),(303,600),(512,600)],
 'back-right':[(0,280),(40,316),(90,392),(150,424),(250,434),(330,410),(390,352),(430,322),(470,290),(512,270)],
 'back':[(0,270),(48,300),(92,378),(150,420),(256,436),(362,420),(420,378),(464,300),(512,270)]}
HUG={'front':(44,466,52),'front-right':(28,494,52),'right':(22,520,70),'back-right':(28,490,58),'back':(44,466,58)}
def short(name='023-black-fringe',src='024-black-bob'):
    import hair3
    plate=np.asarray(Image.open(BASE/f'wear/{src}.png').convert('RGB'))[:512,:512];m=hair3.split(plate);edge=np.array([np.nonzero(~m[200:330,x])[0][0]+200 if (~m[200:330,x]).any() else 300 for x in range(132,378)],float)-300;tooth=np.r_[edge,edge[::-1]];d=BASE/f'dots/{name}';d.mkdir(parents=True,exist_ok=True)
    for f in d.glob('*.webp'):f.unlink()
    j=np.arange(hair3.N)+.5
    for v,hem in HEM.items():
        a=np.array(Image.open(BASE/f'dots/{src}/hair-{v}.webp').convert('RGBA'));px=(j-hair3.AT[v])/hair3.DOT*10+256;py=(j-hair3.OY)/hair3.DOT*448/448*10+448;X,Y=np.meshgrid(px,py);H=spline(hem)(X);free=H>500;t=np.interp((X*1.25)%len(tooth),np.arange(len(tooth)),tooth);cut=H+np.where(free,0,t*.62+18)
        l,r,g=HUG[v];s=((Y-225)/185).clip(0,1.3)**1.7;keep=(Y<cut)&(X>l+g*s)&((X<r-g*s)|free);on=a[...,3]>0;keep&=on;z,_=label(keep);n=np.bincount(z.ravel());n[0]=0;keep=n[z]>200;gone=on&~keep;near=E(~gone);P=np.unique(a[on][:,:3],axis=0).astype(float);P=P[P.sum(1).argsort()]
        shade=np.interp(near,(2,16),(.55,1));c=a[...,:3]*shade[...,None];o=np.zeros_like(a);q=c[keep];o[keep,:3]=P[((q[:,None]-P)**2).sum(-1).argmin(-1)];o[keep,3]=255;o[keep&(near<=2.6),:3]=P[0];Image.fromarray(o).save(d/f'wear-{v}.webp',lossless=True,exact=True)
        if 'right' in v:Image.fromarray(np.ascontiguousarray(o[:,::-1])).save(d/f"wear-{v.replace('right','left')}.webp",lossless=True,exact=True)
# ── 댄스 조교의 머리띠 ───────────────────────────────────────
def band(name='coach-band'):
    """예전 조교의 머리띠를 새 머리 폭에 맞춰 옮긴다. 옷이 아니라서 wear.json에 없고, 춤은 정면 한 장을 머리를 따라 옮긴다"""
    a=np.asarray(Image.open(ROOT/'dev/img/keeper-hd/coach-band/stand-front.webp').convert('RGBA')).astype(float);head=np.asarray(Image.open(ROOT/'dev/img/innkeeper/charcoal/head-front.webp').convert('RGBA'))[...,3]>127;old=np.asarray(Image.open(ROOT/'dev/img/keeper-hd/000-body/stand-front.webp').convert('RGBA'))[...,3]>127
    ends=lambda m,q:np.array([(np.nonzero(m[int(v)])[0][0],np.nonzero(m[int(v)])[0][-1]+1) for v in q],float);k=1.7;y=70+(yy-140)/k;L=ends(old,y[:,0].clip(40,150));N=gaussian_filter(ends(head,np.arange(512).clip(80,290)),(4,0));lo,hi=N[:,:1],N[:,1:];x=L[:,:1]+(xx-lo)/(hi-lo)*(L[:,1:]-L[:,:1]);x=np.where(xx<lo,L[:,:1]+(xx-lo)/k,x)
    on=a[...,3]>127;near=E(~on,return_distances=False,return_indices=True);c=np.stack([gaussian_filter(a[near[0],near[1],i],.7) for i in range(3)],-1);m=map_coordinates(gaussian_filter(on.astype(float),.7),[y,x],order=1)>.5;m&=(xx<=hi);o=np.zeros((512,512,4),'uint8');q=np.stack([map_coordinates(c[...,i],[y,x],order=1,mode='nearest') for i in range(3)],-1)
    rgb=np.asarray(Image.fromarray(q.clip(0,255).round().astype('uint8')).quantize(24,kmeans=3,dither=0).convert('RGB'));o[m,:3]=rgb[m];o[m,3]=255;line=m&(E(m)<=3);o[line,:3]=(48,14,20);d=ROOT/f'dev/img/innkeeper/{name}';d.mkdir(exist_ok=True);Image.fromarray(o).save(d/'wear-front.webp',lossless=True,exact=True)
def dust(name):
    """마네킹 가장자리에서 묻어 온 점을 뗀다"""
    for f in (BASE/f'dots/{name}').glob('*.webp'):
        a=np.array(Image.open(f).convert('RGBA'));z,_=label(a[...,3]>0,np.ones((3,3)));n=np.bincount(z.ravel());a[n[z]<60]=0
        if a[...,3].any():Image.fromarray(a).save(f,lossless=True,exact=True)
        else:f.unlink()
def main(names):
    import kit3,wear3
    for n in names:
        if n=='coach-band':band();print(n);continue
        if n=='023-black-fringe':short(n);print(n);continue
        O=pack(n) if n in BAGS else skirt(n) if 'skirt' in n else book(n);a=np.concatenate([np.concatenate([O[v] for v in ORDER[r:r+3]],1) for r in(0,3)]).clip(0,255).round().astype('uint8');(BASE/'wear').mkdir(exist_ok=True);Image.fromarray(pants3.flat(a)).save(BASE/f'wear/{n}.png',optimize=True)
        if 'skirt' in n:import one3;one3.main(n,'하의');wear3.main(n)
        else:kit3.rigid(a,n,'가방' if n in BAGS else '손')
        dust(n);print(n)
if __name__=='__main__':main(sys.argv[1:] or [*BAGS,'010-apple-book','003-olive-skirt','023-black-fringe','coach-band'])
