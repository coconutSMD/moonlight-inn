"""옷을 머리(strand3.py)와 같은 굵은 도트로 찍는 바탕 도구. 이 도구를 쓰는 것: cape3.py(039·044·045), gown3.py(040)

곱게 그린 뒤 줄이면 선이 뭉개지고 명암이 번진다. 그래서 처음부터 도트판(한 도트 = 512칸 그림의 3칸)에 찍는다.
옷의 자리와 명암은 도트의 가운데에서 한 번만 재고, 밝기는 색 대여섯 개 가운데 하나로 뚝 떨어지게 고른다. 둘레 선은 한 도트다. 리본·단추 같은 작은 장식은 글자 그림(stamp)으로 도트를 하나씩 놓는다.
자리는 옷 그림의 픽셀(한 칸 14px, 턱끝 y=78, 발바닥 y=484)로 적는다. 옷 앞에 있는 맨팔과 머리만 원래의 고운 윤곽으로 오려 낸다. 살과 옷이 만나는 선은 몸의 외곽선이 맡는다.
서 있는 여섯 방향, 동작 24칸, 그 사이 장면이 모두 같은 함수에서 나온다.
"""
import json
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as E,label
import body3,tee3,tween3 as T
from sheets3 import ROOT,ORDER,G,FOOT,MID
from strand3 import DOT
BASE=ROOT/'art/player/base3';BOOK=BASE/'wear.json';K,N=body3.K,512
fy,fx=np.mgrid[:512,:512].astype(float)
_cell=lambda o,c:np.floor(((np.arange(512)+.5-o)/G*K+c)/DOT).astype(int)
BX,BY=_cell(256,N/2),_cell(FOOT,N*15/16);X0,Y0=BX[0],BY[0];BX,BY=BX-X0,BY-Y0;W,H=BX[-1]+1,BY[-1]+1;U=DOT*G/K                      # U: 도트 하나가 옷 그림에서 몇 픽셀인지
yy,xx=np.meshgrid(((np.arange(H)+Y0+.5)*DOT-N*15/16)/K*G+FOOT,((np.arange(W)+X0+.5)*DOT-N/2)/K*G+256,indexing='ij')                    # 도트 가운데의 자리
_ID=(BY[:,None]*W+BX[None]).ravel();_NUM=np.bincount(_ID,minlength=W*H);_IX,_IY=xx[0].round().astype(int).clip(0,511),yy[:,0].round().astype(int).clip(0,511)
def rough(m,k=.5):
    """고운 판을 도트판으로. k 넘게 찬 도트만 켠다"""
    return (np.bincount(_ID,m.ravel().astype(float),W*H)/_NUM).reshape(H,W)>=k
pick=lambda a:a[_IY][:,_IX]
spread=lambda a:a[BY][:,BX]
ease=lambda v:(lambda k:k*k*(3-2*k))(np.clip(v,0,1))
def grow(m,n=1):return E(~m)<=n+.3 if m.any() else m
def shrink(m,n=1):p=np.pad(m,2,mode='edge');return (E(p)>n+.3)[2:-2,2:-2]
def closed(m,n):p=np.pad(m,n+2);return (E(grow(p,n))>n+.3)[n+2:-n-2,n+2:-n-2]
def edge(m):
    """둘레 한 줄(네 방향으로 바깥과 닿은 도트)"""
    p=np.pad(m,1,mode='edge');return m&~(p[:-2,1:-1]&p[2:,1:-1]&p[1:-1,:-2]&p[1:-1,2:])
def tidy(m,least=14):
    """홀로 떨어진 조각과 한 도트짜리 뿔, 한 도트짜리 구멍을 없앤다"""
    for _ in range(2):
        p=np.pad(m,1,mode='edge');n=p[:-2,1:-1]*1+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:];m=(m&(n>1))|(n>3)
    z,_=label(m);q=np.bincount(z.ravel());q[0]=0;return q[z]>least
# ── 장면 하나의 몸 ─────────────────────────────────────────────
ARM={'front':dict(n=[(160,130),(130,215),(118,300)],f=[(352,130),(382,215),(394,300)]),'side':dict(n=[(162,128),(126,206),(103,300)],f=[(303,122),(338,196),(367,284)]),'right':dict(n=[(214,132),(217,216),(228,300)])}
class Scene:
    """n·f 팔, trunk 몸통, hand 몸 앞에 놓인 손(모두 도트판), J 관절, lx·ly 서 있을 때의 좌표, view 보는 방향, front 옷 앞에 있는 팔, ref 마네킹 그림, bare 오려 낼 맨살(고운 판)"""
    def settle(s):
        s.bare=np.any([getattr(s,k) for k in s.front]+list(s.hand.values())+[np.zeros((512,512),bool)],0);s.bare=E(s.bare)>2.6 if s.bare.any() else s.bare;s.fine=dict(n=s.n,f=s.f);s.n,s.f,s.trunk=rough(s.n),rough(s.f),rough(s.trunk);s.hand={k:rough(v) for k,v in s.hand.items()};s.lx,s.ly=pick(s.lx),pick(s.ly);return s
@lru_cache(None)
def _head(view):
    """서 있는 그림에서 머리가 차지한 자리. 옷이 턱 위로 올라오지 않게 한다"""
    a=np.asarray(Image.open(BASE/f'dots/light/stand-{view}.webp').convert('RGBA'))[...,3]>0;x=np.floor((fx+.5-256)/G*K+N/2).astype(int);y=np.floor((fy+.5-FOOT)/G*K+N*15/16).astype(int);return a[y.clip(0,N-1),x.clip(0,N-1)]&(y<body3.OY+1.5)
def standing(view):
    """서 있는 여섯 방향. 뒤집힌 방향은 관절도 뒤집는다"""
    s=Scene();s.view=view;flip='right' in view;n=view.replace('right','left');p=body3.Page(G,512,256-MID[n]*G,FOOT-29*G,7);un=lambda m:m[:,::-1] if flip else m;area=lambda q:un(p.area(q));mir=lambda q:[(-x,y) for x,y in q]
    base=np.asarray(Image.open(ROOT/'art/player/template/base/wear-green.png').convert('RGB'));i=ORDER.index(view);s.ref=base[i//3*512:i//3*512+512,i%3*512:i%3*512+512]
    if view in('front','back'):L,R,trunk=area(mir(body3.F_ARM)),area(body3.F_ARM),area(body3.F_TORSO);J=ARM['front']
    elif view=='right':L,R,trunk=area(body3.S_ARM),np.zeros((512,512),bool),area(body3.S_TORSO);J=ARM['right']
    else:L,R,trunk=area(body3.NEAR),area(body3.FAR),area(body3.TORSO);J=ARM['side'] if view!='front-left' else {k:[(512-x,y) for x,y in v] for k,v in ARM['side'].items()}
    s.n,s.f=L,R;s.J={k:np.array(v,float) for k,v in J.items()};s.front=[k for k in 'nf' if k in J and (view in('front','back','right') or k==('f' if view=='back-right' else 'n'))];s.trunk=trunk;s.lx,s.ly=fx,fy;s.back='back' in view;s.hand={};s.whole=view in('front','back');s.head=_head(view);return s.settle()
def moving(a,b,u):
    """동작의 장면. a에서 b로 u만큼 간 자세"""
    s=Scene();l=T.compose(None,a,b,u);J=T.joints(a,b,u);side=T.view(a)=='side';s.view='front-right' if side else 'front';s.ref=T.KEYS[l].astype('uint8');m=T.limbs_at(a,b,u) if 0<u<1 else T.limbs(a if u<=0 else b);s.n,s.f=m['n'],m['f'];s.J={k:J[k] for k in 'nf'};s.back=False;s.whole=not side;s.hand={};s.head=np.zeros((512,512),bool)
    P,Q=((np.eye(2),np.zeros(2)) if k[0]=='stand' else tee3.matrix(*k) for k in(a,b));A=P[0]+(Q[0]-P[0])*u;mv=P[1]+(Q[1]-P[1])*u;I=np.linalg.inv(A);s.lx,s.ly=(I[k,0]*(fx-mv[0])+I[k,1]*(fy-mv[1]) for k in(0,1));s.front=['n','f'] if s.whole else ['n']
    if side and a[0]!='walk':h=[tee3.HAND.get(k,{}).get(1,(0,0,46))[2] for k in(a,b)];s.hand['f']=s.f&(np.hypot(fx-J['f'][2][0],fy-J['f'][2][1])<=h[0]+(h[1]-h[0])*u)
    z,_=label(l==1);q=np.bincount(z.ravel());q[0]=0;s.trunk=(q>120)[z]&(fx>90)&(fx<400);s.at=(a,b,u);s.joints=J;return s.settle()
def path(p):
    """꺾인 선까지의 거리, 선을 따라간 길이, 옆으로 벗어난 만큼"""
    d=np.full(xx.shape,1e9);S=np.zeros(xx.shape);V=np.zeros(xx.shape);run=0
    for i,(a,b) in enumerate(zip(p,p[1:])):
        e=b-a;n=np.hypot(*e);e=e/n;t=(xx-a[0])*e[0]+(yy-a[1])*e[1];c=np.clip(t,0,n);r=np.hypot(xx-a[0]-c*e[0],yy-a[1]-c*e[1]);m=r<d;d[m]=r[m];S[m]=(run+(np.minimum(t,n) if i==0 else np.where(i==len(p)-2,np.maximum(t,0),c)))[m];V[m]=((xx-a[0])*e[1]-(yy-a[1])*e[0])[m];run+=n
    return d,S,V
# ── 도트판 ────────────────────────────────────────────────
class Board:
    """옷 한 장. on은 옷인 도트, over는 맨팔 앞에 오는 도트(소매)"""
    def __init__(s,scene):s.s=scene;s.c=np.zeros((H,W,3));s.on=np.zeros((H,W),bool);s.over=np.zeros((H,W),bool)
    def put(s,m,ramp,t=None):
        """ramp가 색 하나면 그 색, 색표면 t(0 어두움~1 밝음)에 맞는 색 하나"""
        if t is None:s.c[m]=ramp
        else:P=np.array(ramp,float);s.c[m]=P[np.floor(np.clip(np.broadcast_to(t,m.shape),0,.999)*len(P)).astype(int)][m]
        s.on|=m
    def step(s,m,k):
        """이미 찍은 색을 곱으로 조금 어둡게(k<1) 하거나 흰색 쪽으로 밝게(k>1) 한다"""
        s.c[m]=s.c[m]*k if k<1 else 255-(255-s.c[m])*(2-k)
    def stamp(s,rows,at,ink,where=None,flip=False):
        """글자 그림을 at(옷 그림의 자리)이 가운데가 되도록 찍는다. '.'은 빈칸, ink는 글자마다의 색"""
        x=int(np.argmin(abs(xx[0]-at[0])))-len(rows[0])//2;y=int(np.argmin(abs(yy[:,0]-at[1])))-len(rows)//2
        for j,r in enumerate(rows):
            for i,k in enumerate(r[::-1] if flip else r):
                if k!='.' and 0<=y+j<H and 0<=x+i<W and (where is None or where[y+j,x+i]):s.c[y+j,x+i]=ink[k];s.on[y+j,x+i]=True
    def done(s):
        """(그림, 옷인 곳). 맨팔과 머리는 고운 윤곽으로 오려 낸다"""
        q=s.s;on=spread(s.on);on&=~(q.bare&~spread(s.over))&~q.head;o=q.ref.copy();o[on]=spread(s.c).clip(0,255).round().astype('uint8')[on];return o,on
def grain(k,run,amount=1.,seed=0,odds=(.14,.2,.34,.2,.12)):
    """한 도트 너비의 결. k는 결의 번호, run은 결을 따라간 길이(도트). 줄마다 다른 길이의 토막으로 끊긴다"""
    r=np.random.default_rng(seed);k=np.floor(k).astype(int)%97;a=r.uniform(3.5,10,97);b=r.uniform(0,10,97);j=(np.abs(run+b[k])/a[k]).astype(int)%60;return amount*r.choice((-1.,-.5,0,.5,1.),(97,60),p=odds)[k,j]
# ── 저장 ─────────────────────────────────────────────────
def sheet(cs):return Image.fromarray(np.concatenate([np.concatenate(cs[k:k+3],1) for k in(0,3)]).clip(0,255).round().astype('uint8'))
KEYS=[*ORDER,*((act,i) for act in tee3.ACTS for i in range(6))]
def scene(key):return standing(key) if isinstance(key,str) else moving(key,key,0)
def _one(job):import importlib;mod,name,key=job;return importlib.import_module(mod).DRAW[name](scene(key))
def drawn(mod,name,keys=KEYS):
    with ProcessPoolExecutor(4) as pool:return dict(zip(keys,pool.map(_one,[(mod,name,k) for k in keys],chunksize=2)))
def main(mod,make,names,icon):
    """시트와 서 있는 도트를 저장하고 게임 그림까지 만든다. make는 이름 → wear.json의 한 줄, icon은 이름 → 옷장 아이콘"""
    import wear3,export3
    names=names or list(make);book=json.loads(BOOK.read_text(encoding='utf-8'));book.update({n:make[n] for n in names});BOOK.write_text(json.dumps(dict(sorted(book.items())),ensure_ascii=False,indent=1)+'\n',encoding='utf-8');wear3.KIND.update({n:make[n] for n in names});export3.WEAR.update({n:make[n]['slot'] for n in names})
    for n in names:
        g={k:v[0] for k,v in drawn(mod,n).items()};sheet([g[v] for v in ORDER]).save(BASE/f'wear/{n}.png',optimize=True)
        for act,f in tee3.ACTS.items():sheet([g[act,i] for i in range(6)]).save(BASE/act/f'wear/{n}-{f}.png',optimize=True)
        S,P=wear3.stand(n);d=BASE/f'dots/{n}';d.mkdir(parents=True,exist_ok=True);out={v:wear3.snap(*q,P) for v,q in S.items()}
        for v in('right','back-right'):out.setdefault(v.replace('right','left'),out[v][:,::-1].copy())
        for v,a in out.items():Image.fromarray(np.ascontiguousarray(a)).save(d/f'stand-{v}.webp',lossless=True,exact=True)
    print(export3.main(*names))
    for n in names:export3.save((export3.OUT/n/'icon.webp',icon(n)))
    export3.listing()
def crop(o,on,name):
    """그림 한 장을 게임 도트로 바꿔 여백을 잘라 낸다(아이콘)"""
    import wear3
    a=wear3.snap(*wear3.mosaic(*wear3.soften(o,on)),wear3.stand(name)[1]);y,x=np.nonzero(a[...,3]);return np.ascontiguousarray(a[y.min():y.max()+1,x.min():x.max()+1])
def look(mod,path_,names):
    """미리보기: 서 있는 여섯 방향을 창백한 몸 위에 겹친다"""
    import wear3
    rows=[]
    for v in ORDER:
        t=Image.new('RGBA',(N,N),(206,218,202,255));t.alpha_composite(Image.open(BASE/f'dots/pale/stand-{v}.webp').convert('RGBA'));G_=[DR(n,v,mod) for n in names]
        for g in G_:t.alpha_composite(Image.fromarray(g))
        rows.append(t.crop((106,270,406,500)))
    o=Image.new('RGB',(900*2,230*2*2),'white')
    for i,t in enumerate(rows):o.paste(t.convert('RGB').resize((600,460),0),(i%3*600,i//3*460))
    o.save(path_)
def DR(name,v,mod=None):
    """옷 하나를 저장하지 않고 그려 본다(RGBA)"""
    import importlib,wear3
    m=importlib.import_module(mod or wear3.KIND[name]['draw']);o,on=m.DRAW[name](standing(v));c,a=wear3.mosaic(*wear3.soften(o,on));q=np.zeros((N,N,4),'uint8');q[a,:3]=c[a].round();q[a,3]=255;return q
