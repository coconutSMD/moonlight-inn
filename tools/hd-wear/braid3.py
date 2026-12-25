"""땋은 고리 머리(037)를 만든다: python tools/hd-wear/braid3.py     미리보기만: braid3.py --look 그림.png

정수리와 앞머리는 단발(024)의 도트를 귀가 드러나게 자르고 갈빛 검정으로 물들여 쓴다. 땋은 고리 네 개, 길게 늘어뜨린 땋은 머리 네 가닥, 귀 앞의 잔머리만 도형으로 그린다.
단위는 body3와 같은 '칸'이고 머리 가운데가 x=0, 턱끝이 y=0이다. 앞의 세 방향에서 늘어뜨린 머리는 몸 뒤(behind)에, 뒤의 세 방향에서는 옷 위에 놓인다.
오른쪽을 보는 방향만 그리고 왼쪽은 뒤집는다. 동작에서는 다른 머리처럼 서 있는 그림을 머리를 따라 옮긴다.
"""
import json,sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as E,gaussian_filter,label
import hair3
from body3 import BASE,K,N,OY,spline as closed
from icon3 import spline
NAME='037-ring-braids';SRC='024-black-bob';Q=4;KIND=dict(part='긴머리',slot='hair',id='costume-037',draw='braid3')
INK=(15,10,13);RAMP=[(0,INK),(.18,(31,22,26)),(.42,(54,41,46)),(.62,(78,61,65)),(.82,(122,98,100)),(1,(196,168,164))]
def tone(t):k=[a for a,_ in RAMP];return np.stack([np.interp(t,k,[c[i] for _,c in RAMP]) for i in range(3)],-1)
# 단발을 자르는 선(그림 10px이 한 칸, 머리 가운데 256, 턱끝 448). 600은 자르지 않는 앞머리다
HEM={'front':[(0,262),(48,286),(62,296),(100,296),(112,316),(126,300),(127,600),(384,600),(386,300),(400,316),(412,296),(450,296),(464,286),(512,262)],
 'front-right':[(0,262),(28,306),(52,362),(80,386),(94,352),(102,296),(126,284),(150,296),(172,318),(192,312),(193,600),(432,600),(434,308),(449,336),(468,312),(492,262),(512,250)],
 'right':[(0,270),(40,322),(90,374),(140,402),(182,398),(194,340),(204,294),(228,284),(254,294),(270,318),(302,304),(303,600),(512,600)],
 'back-right':[(0,280),(40,322),(90,384),(150,416),(250,428),(318,412),(338,386),(346,312),(370,288),(398,296),(420,318),(470,290),(512,270)],
 'back':[(0,262),(48,286),(62,296),(92,300),(102,372),(150,410),(256,426),(362,410),(410,372),(420,300),(450,296),(464,286),(512,262)]}
HUG={'front':(44,466,46),'front-right':(26,494,46),'right':(20,520,60),'back-right':(26,490,46),'back':(44,466,46)}
SLITS={'front':(-7.6,-1.2,5.4),'front-right':(-2.6,3.6,10.2),'right':(8.6,13.0)}              # 앞머리 사이로 이마가 비치는 틈
# 고리: 가운데 x, y, 반지름 x, y, 기울기(도), 머리 뒤인지. 앞의 것부터 그린다
RINGS={'front':[(-21.2,-29.8,5.0,4.7,18,0),(-13.0,-37.8,4.9,5.4,-14,0),(21.2,-29.8,5.0,4.7,-18,0),(13.0,-37.8,4.9,5.4,14,0)],
 'front-right':[(18.0,-31.2,4.4,5.2,-24,1),(10.2,-38.4,5.6,4.2,20,1),(-21.4,-29.6,5.1,4.8,16,0),(-12.6,-37.6,5.1,5.5,-10,0)],
 'right':[(5.6,-38.6,4.9,4.1,12,1),(-11.2,-30.4,5.2,5.0,20,0),(-2.8,-38.2,5.2,5.3,-6,0)],
 'back-right':[(-18.0,-31.2,4.4,5.2,24,1),(-10.2,-38.4,5.6,4.2,-20,1),(21.0,-29.6,5.1,4.8,-16,0),(12.4,-37.6,5.1,5.5,10,0)]}
RINGS['back']=RINGS['front']
KNOT={'front':[(-16.3,-33.2),(16.3,-33.2)],'front-right':[(-16.4,-33.0)],'right':[(-6.6,-33.8)],'back-right':[(16.1,-33.0)],'back':[(-16.3,-33.2),(16.3,-33.2)]}
# 늘어뜨린 땋은 머리: 지나는 점들. 바깥 가닥이 굵고 안쪽 가닥이 가늘다. 시작은 머리나 머리카락 뒤에 숨긴다
LONG={'front':[[(-13.0,-9),(-18.4,-1),(-23.6,8.4),(-26.6,17.4)],[(-12.0,-8),(-16.6,1),(-19.6,10.6),(-21.0,20)],[(13.0,-9),(18.4,-1),(23.6,8.4),(26.6,17.4)],[(12.0,-8),(16.6,1),(19.6,10.6),(21.0,20)]],
 'front-right':[[(-12.0,-10),(-17.2,-1.4),(-22.4,8.2),(-25.6,17.2)],[(-11.0,-9),(-15.0,1),(-18.4,10.6),(-20.0,19.8)],[(4.0,-7),(10.6,1.2),(15.2,9.4),(17.8,17.8)],[(3.0,-6),(8.8,3),(12.2,11.6),(13.6,20)]],
 'right':[[(-7.0,-10),(-11.6,-1.4),(-15.2,8.2),(-17.4,17.2)],[(-6.0,-9),(-8.6,1),(-10.2,10.6),(-10.8,19.8)]],
 'back-right':[[(-8.0,-9),(-14.2,-1),(-19.4,8.4),(-22.4,17.8)],[(-7.0,-8),(-11.6,2),(-14.6,11.2),(-15.6,20)],[(7.6,-10),(13.0,-1.6),(18.4,8.2),(21.8,17.2)],[(6.6,-9),(11.0,1),(14.0,10.6),(15.0,19.8)]],
 'back':[[(-9.6,-9),(-15.6,-1),(-20.6,8.4),(-23.4,17.4)],[(-8.6,-8),(-12.6,2),(-15.4,11.2),(-16.4,20)],[(9.6,-9),(15.6,-1),(20.6,8.4),(23.4,17.4)],[(8.6,-8),(12.6,2),(15.4,11.2),(16.4,20)]]}
# 귀 앞의 잔머리: 지나는 점들과 굵기
WISPS={'front':[([(-15.0,-18),(-15.3,-11),(-15.2,-5),(-14.2,1.6)],(1.5,1.35,.95,.22)),([(15.0,-18),(15.3,-11),(15.2,-5),(14.2,1.6)],(1.5,1.35,.95,.22))],
 'front-right':[([(-8.6,-18),(-9.4,-11),(-9.4,-5),(-8.4,1.8)],(1.6,1.45,1.0,.22)),([(17.4,-17),(18.3,-10),(18.4,-3),(17.2,4.4)],(1.0,.85,.6,.2))],
 'right':[([(2.4,-18),(2.0,-11),(2.0,-5),(3.0,1.6)],(1.6,1.45,1.0,.22))],'back-right':[],'back':[]}
class Pad:
    """한 도트를 Q×Q로 나눠 그린 뒤 도트로 모은다"""
    def __init__(s,at):s.at=at;s.c=np.zeros((N,N,3));s.on=np.zeros((N,N),bool)
    def lay(s,c,m):s.c[m]=c[m];s.on|=m
    def tube(s,pts,wide,loop=False,braid=1.7,line=2.9,shade=1.,seed=0.,gloss=0.):
        """굵은 가닥 하나. braid는 땋은 마디의 길이(칸), 0이면 곧은 머릿결이다"""
        p=closed(np.array(pts,float),24) if loop else None
        if not loop:
            q=np.array(pts,float);t=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))];from scipy.interpolate import CubicSpline;p=CubicSpline(t,q)(np.linspace(0,t[-1],150))
        P=np.c_[p[:,0]*K+s.at,p[:,1]*K+OY];w=np.interp(np.linspace(0,1,len(P)),np.linspace(0,1,len(wide)),wide)*K;x0,y0=np.floor(P.min(0)-w.max()-9).astype(int).clip(0,N-2);x1,y1=np.ceil(P.max(0)+w.max()+9).astype(int).clip(2,N)
        yy,xx=np.mgrid[y0*Q:y1*Q,x0*Q:x1*Q]/Q+.5/Q;d=np.full(xx.shape,1e9);i=np.zeros(xx.shape,int)
        for k,(a,b) in enumerate(P):e=np.hypot(xx-a,yy-b)-w[k]*.35;m=e<d;d[m]=e[m];i[m]=k
        g=np.gradient(P,axis=0);g/=np.maximum(np.hypot(*g.T),1e-6)[:,None];r=(xx-P[i,0])*g[i,1]-(yy-P[i,1])*g[i,0];v=r/w[i];L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]/K
        if loop and braid:braid=(L[-1]+np.hypot(*(P[0]-P[-1]))/K)/round(L[-1]/braid)
        dist=np.hypot(xx-P[i,0],yy-P[i,1])/w[i]
        if braid:
            ph=(L[i]/braid+seed)%1;side=v>0;q=np.where(side,ph,(ph+.5)%1);f=(q+.55*abs(v))%1;bulge=.88+.16*np.sin(np.pi*q)**.8;m=dist<bulge;u=dist/bulge
            t=.44+.30*np.exp(-((f-.52)/.17)**2)*(1-.6*abs(v))-.30*np.exp(-(np.minimum(f,1-f)/.085)**2)-.24*u**4-.12*(v*(-1 if P[0][0]>P[-1][0] else 1)>.3);t=np.where(abs(v)<.07,t-.10,t)+gloss*np.exp(-((v+.25)/.34)**2)
        else:m=dist<1;u=dist;t=.40+.24*np.exp(-((v+.28)/.22)**2)-.22*u**4-.10*np.exp(-((v-.30)/.12)**2)
        inside=E(m)/Q;t=np.where(inside<line,0,t*shade);h,wd=(y1-y0),(x1-x0);f4=lambda a:a.reshape(h,Q,wd,Q,-1).sum((1,3));n=f4(m)[...,0];on=n>=Q*Q/2;c=f4(tone(t.clip(0,1))*m[...,None])/np.maximum(n,1)[...,None]
        C=np.zeros((N,N,3));O=np.zeros((N,N),bool);C[y0:y1,x0:x1]=c;O[y0:y1,x0:x1]=on;s.lay(C,O)
    def ring(s,cx,cy,rx,ry,turn,far):
        a=np.arange(16)*np.pi/8;t=np.radians(turn);x,y=rx*.80*np.cos(a),ry*.80*np.sin(a);s.tube(np.c_[cx+x*np.cos(t)-y*np.sin(t),cy+x*np.sin(t)+y*np.cos(t)],(1.36,1.36),True,2.7,2.7,.80 if far else 1.,0.,.15)
def cap(v):
    """단발에서 정수리와 앞머리를 남긴다. 자른 끝은 단발 앞머리의 뾰족한 끝 모양을 따른다"""
    plate=np.asarray(Image.open(BASE/f'wear/{SRC}.png').convert('RGB'))[:512,:512];m=hair3.split(plate);edge=np.array([np.nonzero(~m[200:330,x])[0][0]+200 if (~m[200:330,x]).any() else 300 for x in range(132,378)],float)-300;tooth=np.r_[edge,edge[::-1]]
    a=np.array(Image.open(BASE/f'dots/{SRC}/hair-{v}.webp').convert('RGBA'));j=np.arange(N)+.5;X,Y=np.meshgrid((j-hair3.AT[v])/K*10+256,(j-OY)/K*10+448);H=spline(HEM[v])(X);free=H>500;t=np.interp((X*1.25)%len(tooth),np.arange(len(tooth)),tooth);cut=H+np.where(free,0,t*.42+10)
    l,r,g=HUG[v];s=((Y-225)/185).clip(0,1.3)**1.7;keep=(Y<cut)&(X>l+g*s)&((X<r-g*s)|free);on=a[...,3]>0;keep&=on
    for x in SLITS.get(v,()):y=(Y-448)/10;u=(X-256)/10-x-.05*(y+20);keep&=~((abs(u)<.34*((y+22.5)/5.5).clip(0,1))&(y>-22.5)&(y<-12))
    z,_=label(keep);n=np.bincount(z.ravel());n[0]=0;keep=n[z]>200;gone=on&~keep&~free;near=E(~gone);lum=a[...,:3].astype(float)@[.3,.59,.11];t=np.interp(lum,(10,24,40,60,95,170,230),(0,.12,.32,.50,.70,.90,1))*np.interp(near,(2,16),(.55,1))
    c=tone(t);c[keep&(E(keep)<=2.6)&(near<=3.2)]=INK;return c,keep
def draw(v):
    """(옷과 얼굴 위의 겹, 몸 뒤의 겹)"""
    at=hair3.AT[v];w,b=Pad(at),Pad(at);front=v.startswith('front') or v=='right'
    for k,p in enumerate(LONG[v]):
        q=b if front else w;g=1.16-.30*(k%2);q.tube(p,(.9*g,1.05*g,g,.88*g,.64*g),False,1.75,2.4,.94 if front else 1.,k*.37,.10);e=np.array(p[-1]);d=e-p[-2];d/=np.hypot(*d);q.tube([e-d*.1,e+d*1.5,e+d*3.0],(.62*g,.86*g,.16),False,0,2.2);q.tube([e-d*.4,e+d*.3],(.72*g,.72*g),False,0,2.2,.5)
    for r in RINGS[v]:
        if r[5]:w.ring(*r)
    for p,wide in WISPS[v]:w.tube(p,wide,False,0,2.2)
    w.lay(*cap(v))
    for r in RINGS[v]:
        if not r[5]:w.ring(*r)
    for x,y in KNOT[v]:w.tube([(x-.5,y-.9),(x+.5,y+.9)],(1.6,1.6),False,0,2.6,1.,0.,.12)
    return w,b
def table(c,n=48):
    q=Image.fromarray(c.round().clip(0,255).astype('uint8')[None]).quantize(n,Image.Quantize.MEDIANCUT,kmeans=4);return np.unique(np.array(q.getpalette()[:n*3],float).reshape(-1,3),axis=0)
def render():
    """겹 이름 → 512칸 그림"""
    D={v:draw(v) for v in HEM};P=table(np.concatenate([p.c[p.on] for q in D.values() for p in q]));out={}
    for v,(w,b) in D.items():
        for part,p in(('wear',w),('behind',b)):
            if not p.on.any():continue
            a=np.zeros((N,N,4),'uint8');a[p.on,:3]=P[((p.c[p.on][:,None]-P)**2).sum(-1).argmin(-1)];a[p.on,3]=255;out[f'{part}-{v}']=a
            if 'right' in v:out[f"{part}-{v.replace('right','left')}"]=np.ascontiguousarray(a[:,::-1])
    return out
def look(path,skin='pale'):
    L=render();o=Image.new('RGB',(5*N,N),(206,218,202))
    for i,v in enumerate(HEM):
        for g in(L.get(f'behind-{v}'),Image.open(BASE/f'dots/{skin}/stand-{v}.webp').convert('RGBA'),L[f'wear-{v}']):
            if g is not None:g=g if isinstance(g,Image.Image) else Image.fromarray(g);o.paste(g,(i*N,0),g)
    o.save(path)
def main():
    book=json.loads(BASE.joinpath('wear.json').read_text(encoding='utf-8'));book[NAME]=KIND;BASE.joinpath('wear.json').write_text(json.dumps(dict(sorted(book.items())),ensure_ascii=False,indent=1)+'\n',encoding='utf-8');d=BASE/f'dots/{NAME}';d.mkdir(parents=True,exist_ok=True)
    for f in d.glob('*.webp'):f.unlink()
    for n,a in render().items():Image.fromarray(a).save(d/f'{n}.webp',lossless=True,exact=True)
    import export3;print(export3.main(NAME));export3.listing()
if __name__=='__main__':look(sys.argv[2]) if sys.argv[1:2]==['--look'] else main()
