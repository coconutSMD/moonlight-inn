"""묶음을 겹쳐 메이플 도트 머리를 그리는 바탕 도구. 이 머리를 쓰는 것: wave3.py(042), braid3.py(037)

받은 도트 그림을 도트 하나하나 재어 정한 구조다. 머리 한 묶음은 5~7칸 너비이고, 앞 묶음과 붙은 쪽에 진한 한 줄이 있고 바깥으로 갈수록 밝아지다가 뚝 끊긴다. 그 위에 한 칸 너비의 결이 제각각의 길이로 섞인다.
흐리게 번지는 명암을 쓰지 않는다. 번지면 도트가 사라져 다른 그림체가 된다. 가닥마다 검은 선을 두르지도 않는다.
머리통을 달걀꼴로 두고 묶음과 붓질이 지나는 자리를 입체로 적는다. 한 번 적으면 다섯 방향으로 돌려 그리므로 방향마다 모양이 이어진다.
단위는 body3와 같은 '칸'이고 받은 그림의 도트 하나가 한 칸이다. 머리 가운데가 x=0, 턱끝이 y=0이고 z는 얼굴 쪽이 크다. θ는 얼굴이 0도, 정면에서 볼 때 오른쪽이 +다. φ는 정수리가 0도, 눈높이가 90도다.
"""
import json,os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.ndimage import distance_transform_edt as E,gaussian_filter,label
from scipy.spatial import cKDTree
import hair3
from body3 import BASE,K,N,OY
DOT=int(os.environ.get('DOT',3));LANE=1.;YC,R,H=-18.8,20.0,19.4                              # 도트 하나의 크기, 결 하나의 너비(칸), 머리통 가운데 높이, 가로 반지름, 세로 반지름
TURN={'front':0,'front-right':27,'right':60,'back-right':153,'back':180};VIEWS=tuple(TURN)
# 옆모습은 얼굴이 실제보다 앞으로 보이게 그려져 있다. 앞머리와 가까운 옆머리는 60도, 뒤와 먼 쪽은 90도 돌린다
_K=[(-180,-90),(-90,-15),(-50,10),(0,60),(41,101),(56,158),(90,186)];SIDE=tuple([v[k]+360*n for n in(-1,0,1) for v in _K] for k in(0,1))
ease=lambda v:(lambda k:k*k*(3-2*k))(np.clip(v,0,1))
def S(th,ph,r=1.):
    """머리통 위의 한 점"""
    a,b=np.radians(th),np.radians(ph);return (R*r*np.sin(b)*np.sin(a),YC-H*r*np.cos(b),R*r*np.sin(b)*np.cos(a))
def D(th,y,r=R):
    """머리통 아래로 늘어진 한 점: 높이 y, 가운데에서 r만큼"""
    a=np.radians(th);return (r*np.sin(a),y,r*np.cos(a))
def path(pts,n=260,hug=False):
    """점들을 부드럽게 잇는다. hug면 머리통 안으로 파고든 자리를 겉으로 밀어낸다"""
    q=np.array(pts,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];p=CubicSpline(t,q)(np.linspace(0,t[-1],n));rel=(p-[0,YC,0])/[R,H,R];d=np.linalg.norm(rel,axis=1);up=(p[:,1]<YC+3)&hug
    low=np.hypot(p[:,0],p[:,2]);k=np.where(up,1/np.maximum(np.minimum(d,1),1e-6),1);p=np.where(up[:,None]&(d<1)[:,None],[0,YC,0]+(p-[0,YC,0])*k[:,None],p);return p,t[-1]
class Pad:
    """밝기 그림판. t는 0(가장 어두움)~1(가장 밝음)"""
    def __init__(s,view):s.view=view;s.at=hair3.AT[view];s.t=np.zeros((N,N));s.on=np.zeros((N,N),bool);s.seam=np.zeros((N,N),bool)
    def see(s,p):
        r=np.hypot(p[:,0],p[:,2]);a=np.unwrap(np.arctan2(p[:,0],p[:,2]));a=np.interp(np.degrees(a),*SIDE) if s.view=='right' else np.degrees(a)+TURN[s.view];a=np.radians(a);return np.c_[r*np.sin(a)*K+s.at,p[:,1]*K+OY],r*np.cos(a)
    def near(s,P,w,pad):
        """선 P에서 가까운 자리: (판 위의 네모, 거리, 가장 가까운 점)"""
        x0,y0=np.floor(P.min(0)-w.max()-pad).astype(int).clip(0,N-2);x1,y1=np.ceil(P.max(0)+w.max()+pad).astype(int).clip(2,N)
        if x1<=x0 or y1<=y0:return None
        yy,xx=np.mgrid[y0:y1,x0:x1]+.5;d,i=cKDTree(P).query(np.c_[xx.ravel(),yy.ravel()],workers=1);return np.s_[y0:y1,x0:x1],d.reshape(xx.shape),i.reshape(xx.shape),xx,yy
    def side(s,P,i,xx,yy,w):
        """선의 왼쪽 -1, 오른쪽 +1 (화면 기준)"""
        g=np.gradient(P,axis=0);g/=np.maximum(np.hypot(*g.T),1e-6)[:,None];return ((xx-P[i,0])*g[i,1]-(yy-P[i,1])*g[i,0])/w[i]
    def mass(s,p,long,wide,tone,seed=0,blunt=0.,tip=0.,dim=0.,drop=.3,rise=.12,lane=.16,calm=8.,lit=1.,edge=0.):
        """머리 한 묶음. wide는 너비의 절반(칸)들, tone은 바탕 밝기, blunt는 끝이 뭉툭한 정도(2면 줄지 않음), tip은 끝에서 더하는 밝기, dim은 뿌리의 그늘,
        drop은 옆 묶음에 드리우는 그늘(붙은 한 줄이 가장 진하다), rise는 바깥으로 갈수록 밝아지는 정도, lane은 한 칸 너비 결의 세기, calm은 뿌리에서 결이 없는 길이, edge는 둘레의 어두운 선(도트)"""
        P,z=s.see(p);u=np.linspace(0,1,len(P));w=np.interp(u,np.linspace(0,1,len(wide)),wide)*K;end=np.maximum((1-u)*long*K,1e-6);w=w*np.where((end<w*2.4)&(blunt<2),(end/(w*2.4+1e-6))**(.72-.5*min(blunt,1.4)),1);w=np.maximum(w,.25);got=s.near(P,w,26)
        if got is None:return
        box,d,i,xx,yy=got;m=d<w[i]
        if not m.any():return
        v=s.side(P,i,xx,yy,w);nx=np.clip((P[:,0]-s.at)/(R*K),-1.2,1.2);ny=np.clip((p[:,1]-YC)/H,-1,1.6);nz=np.clip(z/R,-1,1);L=u[i]*long;v=v*np.sign(np.gradient(P[:,1])[i]+1e-9)
        T=tone+lit*(-.09*nx-.07*ny+.09*nz)[i]+rise*v*np.clip(nx[i]*3,-1,1)+tip*ease((u[i]-.45)/.5)-dim*(1-ease(L/8.))
        if lane:                                                                             # 한 칸 너비의 결: 줄마다 밝기가 다르고, 길이가 제각각인 토막으로 끊긴다
            rng=np.random.default_rng(seed);k=np.clip(np.floor(v*w[i]/K/LANE+30.5).astype(int),0,60);step=rng.uniform(4.5,13,61);off=rng.uniform(0,12,61);j=((L+off[k])/step[k]).astype(int)%40;T+=lane*rng.choice((-1.5,-.8,0,.35,.8),(61,40),p=(.16,.2,.26,.22,.16))[k,j]*ease((L-calm)/7.)
        if edge:T=np.where(w[i]-d<edge,-.05,T)
        if drop:q=E(~m);s.t[box]-=np.where(s.on[box]&~m,drop*(.62*(q<K*.95)+.55*np.exp(-q/(K*2.2))),0)
        s.t[box]=np.where(m,T,s.t[box]);s.on[box]|=m
    def stroke(s,p,long,wide,amp,fade=(.35,.35),hard=1.,seed=0):
        """붓질 하나. 이미 놓인 묶음의 밝기만 바꾼다. fade는 처음과 끝이 풀리는 길이의 비율, hard가 0이면 가장자리가 흐리다"""
        P,z=s.see(p);u=np.linspace(0,1,len(P));w=np.maximum(np.interp(u,np.linspace(0,1,len(wide)),wide)*K,.3);got=s.near(P,w,4)
        if got is None:return
        box,d,i,xx,yy=got;k=np.where(d<w[i],1.,0) if hard else np.clip(1-(d/(w[i]*1.5))**2,0,1)**2;k=k*ease(u[i]/max(fade[0],1e-6))*ease((1-u[i])/max(fade[1],1e-6));s.t[box]+=np.where(s.on[box],amp*k,0)
def paint(view,locks):
    """locks의 한 줄: dict(pts=입체 점들, ...). amp가 있으면 붓질이고 없으면 덩어리다. 뒤에 있는 것부터 그리고 얼굴 자리를 비운 다음 앞의 것을 얹는다"""
    pad=Pad(view);front=view in('front','front-right','right');head=np.asarray(Image.open(BASE/f'dots/light/stand-{view}.webp').convert('RGBA'))[...,3]>0;y=(np.arange(N)[:,None]+.5-OY)/K;L=[]
    for k,q in enumerate(locks):
        q=dict(q);pts=q.pop('pts');order=q.pop('up',0);hug=q.pop('hug',False);back=q.pop('back',None);q.setdefault('seed',k*13+5);p,long=path(pts,hug=hug);_,z=pad.see(p);j=z[int(len(z)*.2):];L.append(((back if back is not None else j.mean()<-1.5),order*100+j.mean(),p,long,q))
    L.sort(key=lambda r:r[1])
    for r in L:
        if r[0]:(pad.stroke if 'amp' in r[4] else pad.mass)(r[2],r[3],**r[4])
    hole=head&(y<1.6)
    if front:pad.on&=~hole
    for r in L:
        if not r[0]:(pad.stroke if 'amp' in r[4] else pad.mass)(r[2],r[3],**r[4])
    return pad,hole&~pad.on if front else hole&False,head,y
def grid(a,dot,on=None):
    """dot×dot 도트마다 평균을 낸다"""
    n=-(-N//dot);f=lambda q:np.pad(q*1.,((0,n*dot-N),)*2).reshape(n,dot,n,dot).sum((1,3));return f(a)/dot**2 if on is None else f(np.where(on,a,0))/np.maximum(f(on),1)
big=lambda a,dot:np.kron(a,np.ones((dot,dot),a.dtype))[:N,:N]
def layers(view,locks,ink,ramp,steps=12,line=1,hush=.35,over=2.2):
    """굵은 도트(DOT)로 모은 뒤 밝기를 steps단계의 색으로 나누고, 바깥에 한 도트 선을 두른 다음 두 겹으로 나눈다. hush는 밝은 자리에서 선이 옅어지는 정도, over는 턱 아래 몇 칸까지 어깨 앞에 놓을지"""
    p,face,head,y=paint(view,locks);z,_=label(p.on);n=np.bincount(z.ravel());n[0]=0;p.on=n[z]>60
    front=view in('front','front-right','right');z,_=label(face);n=np.bincount(z.ravel());n[0]=0;pin=face&(n[z]<140)
    if pin.any():i=E(~p.on,return_distances=False,return_indices=True);p.t[pin]=p.t[i[0],i[1]][pin];p.on|=pin;face&=~pin       # 덩어리 사이의 바늘구멍
    v=grid(p.t,DOT,p.on);on=grid(p.on,DOT)>=.5;body=grid(face|(head&(y>-1.2) if front else face),DOT)>=.5;out=on&(E(np.pad(on|body,1))[1:-1,1:-1]<=line)
    c=tone(ramp,(v.clip(0,1)*(steps-1)).round()/(steps-1));lum=np.clip((v-.35)/.5,0,1)[...,None];c[out]=(np.array(ink)*(1-hush*lum)+tone(ramp,v*.7)*hush*lum)[out]
    c=np.stack([big(c[...,k],DOT) for k in range(3)],-1);on=big(on,DOT)
    if not front:return dict(wear=(c,on))
    under=on|big(grid(p.on|head,DOT)>=.4,DOT)&(E(~on)<=2*DOT);i=E(~on,return_distances=False,return_indices=True)                         # 몸 뒤의 겹은 머리 밑으로 조금 더 넣어 이음매가 벌어지지 않게 한다
    wear=on&(y<over)&~(head&(y>-1.2)&~(E(~(on&(y<-1.2)))<6));z,_=label(wear);n=np.bincount(z.ravel());n[0]=0;return dict(wear=(c,n[z]>120),behind=(c[i[0],i[1]],under))
def tone(ramp,t):t=np.clip(t,0,1);k=[a for a,_ in ramp];return np.stack([np.interp(t,k,[c[i] for _,c in ramp]) for i in range(3)],-1)
def table(c,n):q=Image.fromarray(c.round().clip(0,255).astype('uint8')[None]).quantize(n,Image.Quantize.MEDIANCUT,kmeans=4);return np.unique(np.array(q.getpalette()[:n*3],float).reshape(-1,3),axis=0)
def render(draw,colors=60):
    """draw(view)가 돌려준 겹들을 같은 색표의 도트로 만든다. 왼쪽을 보는 방향은 뒤집는다"""
    with ProcessPoolExecutor(4) as pool:G=dict(zip(VIEWS,pool.map(draw,VIEWS)))
    P=table(np.concatenate([c[on] for g in G.values() for c,on in g.values()]),colors);out={}
    for v,g in G.items():
        for part,(c,on) in g.items():
            if not on.any():continue
            a=np.zeros((N,N,4),'uint8');a[on,:3]=P[cKDTree(P).query(c[on])[1]].round();a[on,3]=255;out[f'{part}-{v}']=a
            if 'right' in v:out[f"{part}-{v.replace('right','left')}"]=np.ascontiguousarray(a[:,::-1])
    return out
def look(draw,path,skin='pale',face='',over=()):
    """미리보기: 앞·비스듬한 앞·옆·비스듬한 뒤·뒤"""
    L=render(draw);o=Image.new('RGB',(5*400,N),(206,218,202));op=lambda f:Image.open(f).convert('RGBA')
    for i,v in enumerate(VIEWS):
        t=Image.new('RGBA',(N,N));P=[L.get(f'behind-{v}'),op(BASE/f'dots/{skin}/stand-{v}.webp')]
        for n in(face,*over):
            f=BASE.parents[2]/f'dev/img/innkeeper/{n}/wear-{v}.webp'
            if n and f.exists():P.append(op(f))
        for g in(*P,L.get(f'wear-{v}')):
            if g is not None:t.alpha_composite(g if isinstance(g,Image.Image) else Image.fromarray(g))
        t=t.crop((56,0,456,N));o.paste(t,(i*400,0),t)
    o.save(path)
def main(name,kind,draw,icon):
    import wear3,export3
    book=json.loads(BASE.joinpath('wear.json').read_text(encoding='utf-8'));book[name]=kind;BASE.joinpath('wear.json').write_text(json.dumps(dict(sorted(book.items())),ensure_ascii=False,indent=1)+'\n',encoding='utf-8');d=BASE/f'dots/{name}';d.mkdir(parents=True,exist_ok=True)
    for f in d.glob('*.webp'):f.unlink()
    L=render(draw)
    for n,a in L.items():Image.fromarray(a).save(d/f'{n}.webp',lossless=True,exact=True)
    wear3.KIND[name]=kind;export3.WEAR[name]=kind['slot'];print(export3.main(name));export3.save((export3.OUT/name/'icon.webp',icon(L)));export3.listing()
def icon(L):
    """옷장 아이콘. 긴 가닥은 몸 뒤의 겹에 있으므로 두 겹을 합친다"""
    b=L['wear-front-right'];a=L['behind-front-right'].copy() if 'behind-front-right' in L else b.copy();m=b[...,3]>0;a[m]=b[m];y,x=np.nonzero(a[...,3]);return np.ascontiguousarray(a[y.min():y.max()+1,x.min():x.max()+1])
