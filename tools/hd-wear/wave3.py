"""긴 물결 머리(042)를 만든다: python tools/hd-wear/wave3.py     미리보기만: wave3.py --look 그림.png

정수리와 앞머리는 단발(024)의 도트를 크림빛 흰색으로 물들여 쓰고, 턱 아래로 내려오는 물결 가닥만 하나씩 그려 겹친다.
단위는 body3와 같은 '칸'이고 머리 가운데가 x=0, 턱끝이 y=0이다. 앞의 세 방향에서 긴 가닥은 몸 뒤(behind)에, 뒤의 세 방향에서는 옷 위(wear)에 놓인다.
오른쪽을 보는 방향만 그리고 왼쪽은 뒤집는다. 동작에서는 다른 머리처럼 서 있는 그림을 머리를 따라 옮긴다.
"""
import json,sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.ndimage import binary_closing,distance_transform_edt as E,gaussian_filter,label
from scipy.spatial import cKDTree
import hair3
from body3 import BASE,K,N,OY
from icon3 import spline
NAME='042-long-waves';SRC='024-black-bob';Q=3;KIND=dict(part='긴머리',slot='hair',id='costume-042',draw='wave3')
INK=(116,90,116);RAMP=[(0,(156,130,160)),(.2,(188,166,190)),(.4,(217,199,213)),(.6,(241,227,230)),(.8,(254,246,241)),(1,(255,254,247))]      # 연보랏빛 그늘에서 크림빛 흰색까지
def tone(t):k=[a for a,_ in RAMP];return np.stack([np.interp(t,k,[c[i] for _,c in RAMP]) for i in range(3)],-1)
# 단발의 옆머리를 자르는 선(그림 10px이 한 칸, 머리 가운데 256, 턱끝 448). 600은 자르지 않는다
HEM={'front':[(0,470),(40,462),(74,440),(104,400),(126,372),(127,600),(384,600),(386,372),(408,400),(438,440),(472,462),(512,470)],
 'front-right':[(0,470),(40,466),(92,448),(134,430),(170,404),(192,372),(193,600),(432,600),(434,330),(452,348),(480,366),(512,370)],
 'right':[(0,470),(228,470),(262,456),(302,428),(303,600),(512,600)],
 'back-right':[(0,470),(512,470)],'back':[(0,470),(512,470)]}
def mirror(L):return [([(-x,y) for x,y in p],w,s,-d) for p,w,s,d in L]
# 가닥: (지나는 점들, 굵기, 밝기, 바깥쪽 방향). 앞의 것부터 그려 뒤의 것이 덮는다
SIDE=[([(9,-12),(11,-3),(10,5),(12.6,12),(11.6,18.5),(13.4,24.4)],3.6,.62,1),([(12,-14),(14,-5),(12.6,2.4),(15.8,9.6),(17.2,15.4),(14.8,20.8),(16.6,26.4)],3.4,.80,1),
 ([(14.6,-27),(18.4,-16),(20.4,-8),(19.4,-.6),(23.2,6.8),(25.4,12.4),(22.4,18.4),(24.6,24.2)],3.7,.97,1),([(12,-27),(15.8,-16),(17.4,-7),(16.4,.2),(19.6,8),(21.6,13.8),(18.4,19.8),(20.6,26.2)],3.9,1.,1),
 ([(20,-9),(20.8,.6),(24.4,7),(27.2,11.6),(25.2,16.6),(27.4,21)],1.9,.95,1)]
CORE=[([(-7,-10),(-7.6,0),(-6.2,8),(-8.6,15),(-7.2,23.6)],4.6,.42,-1),([(7,-10),(7.6,0),(6.2,8),(8.6,15),(7.2,23.2)],4.6,.42,1),([(0,-10),(.6,2),(-.6,12),(.8,22.6)],4.8,.34,1)]
BACK=[([(-3,-20),(-3.6,-6),(-2,4),(-4.4,12),(-2.8,18),(-4.6,26)],4.0,.93,-1),([(4,-20),(4.6,-6),(3,4),(5.6,12),(3.8,18),(5.4,25.4)],4.0,.95,1),([(-9,-20),(-10.4,-6),(-8.6,2),(-11.6,10),(-9.6,17),(-11.8,25.4)],3.9,.98,-1),([(9.6,-20),(11,-6),(9.2,2),(12.2,10),(10.2,17),(12.4,26.2)],3.9,.97,1),([(.4,-24),(.8,-8),(2,4),(-.8,11),(1.4,18),(-.2,25.2)],3.0,1.,1)]
RIGHT=[([(-2,-10),(-1.4,0),(-3,8),(-1.2,15),(-2.8,23.4)],4.2,.50,-1),([(-6,-12),(-6.4,-2),(-4.8,5),(-7.6,12),(-5.6,18.4),(-7.6,25.6)],4.2,.76,-1),([(-10,-18),(-12.4,-6),(-10.4,2),(-13.8,9.6),(-11.6,17),(-14,26)],4.2,.92,-1),
 ([(-14.6,-27),(-18.6,-16),(-20.6,-8),(-19.4,0),(-22.6,7.4),(-24.2,13),(-21,18.8),(-23,24.6)],3.7,.97,-1),([(-11,-27),(-14.8,-16),(-16.4,-6.6),(-15.4,1),(-18.4,8.4),(-20,14.2),(-16.8,20),(-18.8,26.4)],4.0,1.,-1),([(-20,-9),(-20.4,.6),(-23.6,7),(-26,11.8),(-24,16.6),(-25.8,21)],1.8,.95,-1),([(-.6,-21),(-2.6,-10),(-3.4,-1),(-2.2,5.4),(-5,12.4),(-3.2,18.4),(-5.4,24.8)],3.3,.92,-1)]
NEAR=[([(-10.6,-20),(-12.2,-9),(-12.8,-1),(-11.0,5.6),(-13.8,12.4),(-12.0,18.4),(-14.2,24.6)],3.0,.93,-1)]                    # 비스듬한 앞모습에서 가까운 볼 뒤로 내려오는 가닥
def turned(L,near,far):
    """비스듬히 돌아선 머리: 가까운 쪽은 넓게, 먼 쪽은 좁게"""
    f=lambda x:x*(near if x<0 else far);return [([(f(x),y) for x,y in p],w*(near if p[2][0]<0 else far)**.5,s,d) for p,w,s,d in L]
LOCKS={'front':CORE+SIDE+mirror(SIDE),'front-right':turned(CORE+SIDE+mirror(SIDE),1.06,.97)+NEAR,'right':RIGHT,'back-right':turned(CORE+SIDE+mirror(SIDE)+BACK,.92,1.06),'back':CORE+SIDE+mirror(SIDE)+BACK}
class Pad:
    def __init__(s,at):s.at=at;s.c=np.zeros((N,N,3));s.on=np.zeros((N,N),bool)
    def lay(s,c,m):s.c[m]=c[m];s.on|=m
    def lock(s,pts,wide,shade,out,seed,fade=0,free=None):
        """물결 가닥 하나. 바깥으로 나가는 자리는 빛을 받고 안으로 들어오는 자리는 그늘이다. fade만큼은 이미 그린 머릿결에서 서서히 갈라져 나오고, free 밖에는 그리지 않는다"""
        q=np.array(pts,float);t=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))];u=np.linspace(0,1,420);p=CubicSpline(t,q)(u*t[-1]);w=wide*np.interp(u,[0,.2,.45,.78,.92,1],[.5,.86,1.04,.82,.44,.04])*K
        P=np.c_[p[:,0]*K+s.at,p[:,1]*K+OY];x0,y0=np.floor(P.min(0)-w.max()-4).astype(int).clip(0,N-2);x1,y1=np.ceil(P.max(0)+w.max()+4).astype(int).clip(2,N);yy,xx=np.mgrid[y0*Q:y1*Q,x0*Q:x1*Q]/Q+.5/Q
        d,i=cKDTree(P).query(np.c_[xx.ravel(),yy.ravel()],workers=1);d,i=d.reshape(xx.shape),i.reshape(xx.shape);g=np.gradient(P,axis=0);g/=np.hypot(*g.T)[:,None];v=((xx-P[i,0])*g[i,1]-(yy-P[i,1])*g[i,0])/np.maximum(w[i],.3);m=d<w[i];L=u[i]*t[-1]
        rng=np.random.default_rng(seed);lean=gaussian_filter(g[:,0],14)*out;T=.72+.42*lean[i]-.18*abs(v)**3-.10*(v*out>.45)
        for _ in range(7):                                                                 # 머릿결
            a,b,c,h=rng.uniform(-.85,.85),rng.uniform(-.25,.25),rng.uniform(0,t[-1]),rng.uniform(4,10);e=np.exp(-((L-c)/h)**4);T-=rng.uniform(.10,.24)*e*np.exp(-((v-a-b*np.sin(L*.35+c))/.075)**2)
        for _ in range(3):a,c,h=rng.uniform(-.6,.6),rng.uniform(0,t[-1]),rng.uniform(3,6);T+=.16*np.exp(-((L-c)/h)**4)*np.exp(-((v-a)/.11)**2)
        rim=(w[i]-d);T=np.where(rim<1.7,np.minimum(T-.28,.46),T);T=T*shade-(1-shade)*.12;f=lambda a:a.reshape(y1-y0,Q,x1-x0,Q,-1).sum((1,3));n=f(m*1.)[...,0];C=np.zeros((N,N,3));O=np.zeros((N,N),bool);C[y0:y1,x0:x1]=f(tone(T.clip(0,1))*m[...,None])/np.maximum(n,1)[...,None];O[y0:y1,x0:x1]=n>=Q*Q/2
        if free is not None:O&=free
        if fade:k=np.zeros((N,N));k[y0:y1,x0:x1]=f(np.where(m,((L-1)/fade).clip(0,1),0))[...,0]/np.maximum(n,1)[...];k=np.where(s.on,k*k*(3-2*k),1);O&=(k>0);C=s.c*(1-k[...,None])+C*k[...,None]
        s.lay(C,O)
def cap(v):
    """단발에서 정수리, 앞머리, 옆머리를 남겨 물들인다. 자른 끝은 앞머리의 뾰족한 끝 모양을 따른다"""
    plate=np.asarray(Image.open(BASE/f'wear/{SRC}.png').convert('RGB'))[:512,:512];m=hair3.split(plate);edge=np.array([np.nonzero(~m[200:330,x])[0][0]+200 if (~m[200:330,x]).any() else 300 for x in range(132,378)],float)-300;tooth=np.r_[edge,edge[::-1]]
    a=np.array(Image.open(BASE/f'dots/{SRC}/hair-{v}.webp').convert('RGBA'));j=np.arange(N)+.5;X,Y=np.meshgrid((j-hair3.AT[v])/K*10+256,(j-OY)/K*10+448);H=spline(HEM[v])(X);cut=H+np.where(H>500,0,np.interp((X*1.25)%len(tooth),np.arange(len(tooth)),tooth)*.8+10);on=a[...,3]>0;keep=on&(Y<cut)
    z,_=label(keep);n=np.bincount(z.ravel());n[0]=0;keep=n[z]>200;lum=a[...,:3].astype(float)@[.3,.59,.11];lum=np.where(E(on)<4.5,np.maximum(lum,34),lum);t=np.interp(lum,(12,22,32,44,62,95,170),(.10,.34,.56,.74,.86,.95,1));return tone(t),keep
def draw(v):
    """(옷과 얼굴 위의 겹, 몸 뒤의 겹)"""
    at=hair3.AT[v];front=v.startswith('front') or v=='right';p=Pad(at);head=np.asarray(Image.open(BASE/f'dots/light/stand-{v}.webp').convert('RGBA'))[...,3]>0;y=(np.arange(N)[:,None]+.5-OY)/K
    for k,(q,wide,shade,out) in enumerate(LOCKS[v]):p.lock(q,wide,shade,out,k*7+3)
    c,keep=cap(v);p.lay(c,keep);face=head&~keep&(y<2)&front;z,_=label(face);n=np.bincount(z.ravel());n[0]=0;face=n[z]>1500;ear=face&((np.arange(N)+.5-at)/K<4.7)&(y<-1) if v=='right' else face&False;face&=~ear      # 옆모습은 앞머리 끝에서 뒤로는 살이 보이지 않는다
    for k,(q,wide,shade,out) in enumerate(LOCKS[v]):
        if shade>.7 and (q[0][1]<-15 or q[0][1]>-10):p.lock(q,wide,shade,out,k*7+3,11 if q[0][1]<-15 else 5,~face)      # 단발의 끝선을 덮으며 내려오는 가닥
    hole=binary_closing(np.pad(p.on|face,9),np.hypot(*np.mgrid[-6:7,-6:7])<6.4)[9:-9,9:-9]&~p.on&~face;hole|=ear&~p.on
    if hole.any():i=E(~p.on,return_distances=False,return_indices=True);p.c[hole]=p.c[i[0],i[1]][hole];p.on|=hole      # 가닥 사이의 바늘구멍
    p.on&=~face;out_=E(p.on|face);p.c[p.on&(out_<=2.6)]=INK
    if not front:return p,None
    w=Pad(at);w.c=p.c.copy();w.on=p.on&(y<2.4)&~(head&(y>-1))&(keep|(E(~keep)<14*K/6.3)|(abs(np.arange(N)+.5-at)/K>12));z,_=label(w.on);n=np.bincount(z.ravel());n[0]=0;w.on=n[z]>200;rim=w.on&(E(~face)<=2.3) if face.any() else w.on&False;w.c[rim]=INK;return w,p
def table(c,n=48):
    q=Image.fromarray(c.round().clip(0,255).astype('uint8')[None]).quantize(n,Image.Quantize.MEDIANCUT,kmeans=4);return np.unique(np.array(q.getpalette()[:n*3],float).reshape(-1,3),axis=0)
def render():
    """겹 이름 → 512칸 그림"""
    with ProcessPoolExecutor(4) as pool:D=dict(zip(HEM,pool.map(draw,HEM)))
    D={v:[p for p in q if p] for v,q in D.items()};P=table(np.concatenate([p.c[p.on] for q in D.values() for p in q]));out={}
    for v,q in D.items():
        for part,p in zip(('wear','behind'),q):
            a=np.zeros((N,N,4),'uint8');a[p.on,:3]=P[((p.c[p.on][:,None]-P)**2).sum(-1).argmin(-1)];a[p.on,3]=255;out[f'{part}-{v}']=a
            if 'right' in v:out[f"{part}-{v.replace('right','left')}"]=np.ascontiguousarray(a[:,::-1])
    return out
def look(path,skin='pale'):
    L=render();o=Image.new('RGB',(5*330,N),(150,176,146))
    for i,v in enumerate(HEM):
        t=Image.new('RGBA',(N,N))
        for g in(L.get(f'behind-{v}'),Image.open(BASE/f'dots/{skin}/stand-{v}.webp').convert('RGBA'),L[f'wear-{v}']):
            if g is not None:t.alpha_composite(g if isinstance(g,Image.Image) else Image.fromarray(g))
        t=t.crop((91,0,421,N));o.paste(t,(i*330,0),t)
    o.save(path)
def icon(L):
    """옷장 아이콘. 긴 가닥은 몸 뒤의 겹에 있으므로 두 겹을 합친다"""
    a=L['behind-front-right'].copy();b=L['wear-front-right'];m=b[...,3]>0;a[m]=b[m];y,x=np.nonzero(a[...,3]);return a[y.min():y.max()+1,x.min():x.max()+1]
def main():
    book=json.loads(BASE.joinpath('wear.json').read_text(encoding='utf-8'));book[NAME]=KIND;BASE.joinpath('wear.json').write_text(json.dumps(dict(sorted(book.items())),ensure_ascii=False,indent=1)+'\n',encoding='utf-8');d=BASE/f'dots/{NAME}';d.mkdir(parents=True,exist_ok=True)
    for f in d.glob('*.webp'):f.unlink()
    L=render()
    for n,a in L.items():Image.fromarray(a).save(d/f'{n}.webp',lossless=True,exact=True)
    import wear3,export3;wear3.KIND[NAME]=KIND;export3.WEAR[NAME]=KIND['slot'];print(export3.main(NAME));export3.save((export3.OUT/NAME/'icon.webp',icon(L)));export3.listing()
if __name__=='__main__':look(sys.argv[2]) if sys.argv[1:2]==['--look'] else main()
