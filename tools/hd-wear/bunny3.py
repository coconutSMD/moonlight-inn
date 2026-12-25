"""토끼 귀 리본 머리띠(041)를 그린다: python tools/hd-wear/bunny3.py     미리보기만: bunny3.py --look 그림.png

머리 장식(ornament) 자리의 겹 그림이라 어느 머리카락 위에도 얹는다. 단위는 body3와 같은 '칸'이고 머리 가운데가 x=0, 턱끝이 y=0이다.
머리(strand3.py), 옷(cloth3.py)과 같은 굵은 도트(3칸)에 바로 찍는다. 밝기는 여섯 단계이고 둘레 선은 한 도트다.
캐릭터의 오른쪽 귀는 접히고 왼쪽 귀는 선다. 뒤집으면 귀가 바뀌므로 여덟 방향을 따로 그린다. 그림판 위로 넘치지 않게 귀 끝은 -46.2칸에서 멈춘다(동작에서 머리가 3도트 더 올라간다).
"""
import json,sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt as E,label
import hair3
from body3 import BASE,K,N,OY,spline
from strand3 import DOT
from cloth3 import edge
NAME='041-bunny-ribbon';KIND=dict(part='머리장식',slot='ornament',id='costume-041',draw='bunny3');M=-(-N//DOT);H=200//DOT;Q=8;HALF=.55*DOT/K                       # M: 도트판의 한 변, HALF: 한 도트짜리 선의 반너비(칸)
INK=(62,38,46);ROSE=(166,84,104);FOLD=(228,206,220);FUR=[(0,(208,192,216)),(.3,(236,226,240)),(.6,(253,249,251)),(1,(255,255,255))];PINK=[(0,(228,152,174)),(.4,(248,188,203)),(.75,(254,212,222)),(1,(255,234,239))];BOW=[(0,(208,106,128)),(.25,(239,146,162)),(.5,(250,178,192)),(.75,(254,208,219)),(1,(255,240,244))]
def tone(ramp,t):t=(np.floor(np.clip(t,0,.999)*6)+.4)/5.8;k=[a for a,_ in ramp];return np.stack([np.interp(t,k,[c[i] for _,c in ramp]) for i in range(3)],-1)
class Pad:
    def __init__(s,at):s.at=at;y,x=np.mgrid[:H,:M]+.5;s.x=(x*DOT-at)/K;s.y=(y*DOT-OY)/K;s.c=np.zeros((H,M,3));s.on=np.zeros((H,M),bool)
    def area(s,pts,smooth=True):
        p=np.array(pts,float);p=spline(p) if smooth else p;im=Image.new('1',(M*Q,H*Q));ImageDraw.Draw(im).polygon([((x*K+s.at)*Q/DOT,(y*K+OY)*Q/DOT) for x,y in p],fill=1);return np.array(im).reshape(H,Q,M,Q).mean((1,3))>=.5
    def deep(s,m):return E(m)*DOT/K                                                        # 가장자리에서 안쪽으로 몇 칸
    def fill(s,m,c,ink=INK,soft=None):
        """자리 m을 칠하고 둘레에 선을 두른다. soft를 주면 이미 그린 것과 겹치는 안쪽 선은 그 옅은 색이다"""
        e=edge(m);old=s.on&~edge(s.on);s.c[m]=c[m];s.c[e]=ink;s.on|=m
        if soft:s.c[e&old]=soft
        return m&~e
    def put(s,m,c):s.c[m]=c if np.ndim(c)==1 else c[m]
    def dots(s):
        f=lambda a:np.repeat(np.repeat(a,DOT,0),DOT,1)[:,:N];c=np.zeros((N,N,3));on=np.zeros((N,N),bool);a=f(s.c);c[:len(a)]=a;on[:len(a)]=f(s.on);z,_=label(on);q=np.bincount(z.ravel());q[0]=0;return c,q[z]>60
# 귀는 밑동의 가운데가 (0,0)이고 위가 음수다. 선 귀와 접힌 귀(왼쪽으로 접힘)의 윤곽과 분홍 안쪽
UP=[(-3.0,1),(-3.9,-4),(-4.2,-8.2),(-3.3,-11.9),(-.3,-14.7),(3.2,-13.9),(4.9,-10.6),(4.7,-6),(3.3,-1.6),(2.7,1)];UP_IN=[(-1.0,.6),(-1.5,-4),(-1.5,-8),(-.5,-10.9),(1.0,-11.5),(2.1,-9.2),(2.0,-5.4),(1.3,-1.4),(1.0,.6)]
STEM=[(-2.6,1),(-4.6,-3.4),(-6.6,-6.8),(-4.6,-9.8),(-1.6,-8.4),(1.2,-4.4),(2.4,1)];STEM_IN=[(-1.3,.8),(-3.2,-2.4),(-5.4,-5.4),(-4.6,-8.0),(-2.2,-7.2),(.0,-3.4),(1.0,.8)]
LOBE=[(-2.2,-9.0),(-4.8,-11.6),(-8.6,-12.8),(-12.4,-11.6),(-15.0,-8.2),(-15.4,-4.2),(-13.4,-1.6),(-10.0,-1.3),(-7.4,-2.6),(-6.0,-5.0),(-5.0,-7.4)]
def at(p,x,y,sx=1.,sy=1.):return [(x+a*sx,y+b*sy) for a,b in p]
def fur(s,m,x0,x1,y0,y1):
    """흰 털: 왼쪽 위가 밝고 오른쪽 아래가 연보랏빛이다"""
    u=(s.x-x0)/(x1-x0);v=(s.y-y0)/(y1-y0);d=s.deep(m);return tone(FUR,(1.02-.30*u-.34*v+.25*np.clip(d/2.6-1,-.6,0)).clip(0,1))
def standing(s,x,y,sx=1.,sy=1.,back=False):
    m=s.area(at(UP,x,y,sx,sy));q=s.fill(m,fur(s,m,x-4*abs(sx),x+4*abs(sx),y-15*sy,y))
    if not back:i=s.area(at(UP_IN,x,y,sx,sy))&q;d=s.deep(i);v=(s.y-y)/(-12*sy);s.put(i,tone(PINK,(.30+.55*v+.18*np.clip(d/.9-1,-1,0)).clip(0,1)))
def folded(s,x,y,sx=1.,sy=1.,back=False):
    m=s.area(at(STEM,x,y,sx,sy));q=s.fill(m,fur(s,m,x-6*abs(sx),x+3*abs(sx),y-10*sy,y))
    if not back:i=s.area(at(STEM_IN,x,y,sx,sy))&q;s.put(i,tone(PINK,(.22+.5*(s.y-y)/(-8*sy)).clip(0,1)))
    m=s.area(at(LOBE,x,y,sx,sy));s.fill(m,fur(s,m,x-(16 if sx>0 else -4)*abs(sx),x-(4 if sx>0 else -16)*abs(sx),y-13*sy,y-1*sy),soft=FOLD)
def hang(s,x,y,sx=1.,sy=1.):
    """옆에서 본 접힌 귀: 보는 쪽으로 넘어와 아래로 늘어진다"""
    m=s.area(at([(-2.4,1),(-3.4,-4),(-2.6,-8.4),(.4,-9.8),(3.2,-8.0),(3.8,-3.6),(2.4,1)],x,y,sx,sy));s.fill(m,fur(s,m,x-3,x+4,y-10,y));p=[(-3.2,-7.4),(-.2,-9.6),(3.0,-8.0),(4.8,-3.4),(5.2,1.6),(3.6,5.8),(.6,7.2),(-2.6,5.6),(-4.4,1.2),(-4.4,-3.6)];m=s.area(at(p,x,y,sx,sy));q=s.fill(m,fur(s,m,x-4.4*abs(sx),x+5.2*abs(sx),y-10,y+7));s.put(q&(abs(s.y-y+6.4)<HALF)&(abs(s.x-x)<2.2),FOLD)
def band(s,pts,wide=1.05):
    """머리띠: 점들을 지나는 띠"""
    from scipy.interpolate import CubicSpline
    from scipy.spatial import cKDTree
    p=np.array(pts,float);t=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];c=CubicSpline(t,p)(np.linspace(0,t[-1],260));u=np.linspace(-1,1,260);w=wide*(1-.45*abs(u)**4);b=(s.y<c[:,1].max()+2)&(s.y>c[:,1].min()-2);d,i=cKDTree(c).query(np.c_[s.x[b],s.y[b]]);m=np.zeros(b.shape,bool);m[b]=d<w[i];v=np.zeros(b.shape);v[b]=s.y[b]-c[i,1];s.fill(m,tone(FUR,(.70-.42*v/wide).clip(0,1)))
ease=lambda v:(lambda k:k*k*(3-2*k))(np.clip(v,0,1))
def bow(s,x,y,sx=1.,sy=1.,tilt=0.):
    """동그란 고리 둘과 매듭. 위가 밝고 아래로 갈수록 산호빛이다. tilt는 오른쪽 고리가 내려앉은 칸 수"""
    sx,sy=sx*1.12,sy*1.14
    for k in(-1,1):
        X,Y=(s.x-x)/sx,(s.y-y-tilt*k)/sy;m=s.area(at([(k*.9,-1.5),(k*2.3,-3.6),(k*4.5,-4.3),(k*6.6,-3.1),(k*7.2,-.3),(k*6.4,2.6),(k*4.3,3.6),(k*2.1,2.8),(k*.9,1.3)],x,y+tilt*k,sx,sy));r=np.hypot((X*k-4.4)/2.6,(Y+1.4)/2.3)
        q=s.fill(m,tone(BOW,(.62+.34*np.exp(-(r/.70)**2)-.36*ease((Y-.2)/2.8)-.24*np.exp(-((X*k-1.3)/.9)**2)).clip(0,1)),ROSE);s.put(q&(abs(Y+.3+.18*(X*k-1.4))<HALF)&(X*k<3.2),(238,150,168))
    m=s.area(at([(-1.4,-1.9),(1.4,-1.9),(1.7,0),(1.4,2.1),(-1.4,2.1),(-1.7,0)],x,y,sx,sy));s.fill(m,tone(BOW,(.80-.17*(s.y-y)/sy).clip(0,1)),ROSE)
def draw(v):
    s=Pad(hair3.AT.get(v) or N-hair3.AT[v.replace('left','right')])
    if v=='front':band(s,[(-13.8,-26.4),(-8.4,-29.6),(0,-31.2),(8.4,-29.6),(13.8,-26.4)]);folded(s,-5.6,-31.4);standing(s,6.0,-31.5);bow(s,.3,-30.6)
    elif v=='front-left':band(s,[(-16.4,-26.0),(-11,-29.2),(-2.6,-31.0),(5.2,-29.4),(9.6,-26.2)]);folded(s,-8.0,-30.9,.88);standing(s,4.8,-31.5);bow(s,-2.4,-30.4,.96,tilt=.45)
    elif v=='front-right':band(s,[(16.4,-26.0),(11,-29.2),(2.6,-31.0),(-5.2,-29.4),(-9.6,-26.2)]);standing(s,8.6,-31.3,.90);folded(s,-3.4,-31.6);bow(s,2.4,-30.4,.96,tilt=-.45)
    elif v=='right':standing(s,6.4,-32.6,.72,.92);band(s,[(12.6,-33.0),(8.6,-34.6),(4.6,-31.6),(2.0,-27.6),(.6,-23.8)]);bow(s,12.4,-32.2,.62,.94);hang(s,3.0,-33.6,.86)
    elif v=='left':folded(s,-6.0,-33.0,-.62,.92);band(s,[(-12.6,-33.0),(-8.6,-34.6),(-4.6,-31.6),(-2.0,-27.6),(-.6,-23.8)]);bow(s,-12.4,-32.2,.62,.94);standing(s,-3.4,-32.0,.92)
    else:
        k={'back':0,'back-right':1.8,'back-left':-1.8}[v];standing(s,k-6.4,-36.4,.95,.66,True);folded(s,k+6.0,-36.4,-.95,.76,True);band(s,[(k*.4-15.0,-30.6),(k-8.8,-34.8),(k,-36.6),(k+8.8,-34.8),(k*.4+15.0,-30.6)],.95)
    return s
def made(v):return draw(v).dots()
VIEWS=('front','front-right','right','back-right','back','back-left','left','front-left')
def table(c,n=40):
    q=Image.fromarray(c.round().clip(0,255).astype('uint8')[None]).quantize(n,Image.Quantize.MEDIANCUT,kmeans=4);return np.unique(np.array(q.getpalette()[:n*3],float).reshape(-1,3),axis=0)
def render():
    with ProcessPoolExecutor(4) as pool:D=dict(zip(VIEWS,pool.map(made,VIEWS)))
    P=table(np.concatenate([c[on] for c,on in D.values()]));out={}
    for v,(c,on) in D.items():a=np.zeros((N,N,4),'uint8');a[on,:3]=P[((c[on][:,None]-P)**2).sum(-1).argmin(-1)];a[on,3]=255;out[f'wear-{v}']=a
    return out
def look(path,hair='042-long-waves',face='043-tongue',skin='pale'):
    """이미 저장한 머리(hair) 위에 얹어 여덟 방향을 한 장으로 본다"""
    import face3
    L=render();F=face3.render(face);hair={f.stem:Image.open(f).convert('RGBA') for f in (BASE/f'dots/{hair}').glob('*.webp')}
    o=Image.new('RGB',(4*430,2*N),(150,176,146))
    for i,v in enumerate(VIEWS):
        t=Image.new('RGBA',(N,N))
        for g in(hair.get(f'behind-{v}'),Image.open(BASE/f'dots/{skin}/stand-{v}.webp').convert('RGBA'),F.get(v),hair[f'wear-{v}'],L[f'wear-{v}']):
            if g is not None:t.alpha_composite(g if isinstance(g,Image.Image) else Image.fromarray(np.ascontiguousarray(g)))
        t=t.crop((41,0,471,N));o.paste(t,(i%4*430,i//4*N),t)
    o.save(path)
def main():
    book=json.loads(BASE.joinpath('wear.json').read_text(encoding='utf-8'));book[NAME]=KIND;BASE.joinpath('wear.json').write_text(json.dumps(dict(sorted(book.items())),ensure_ascii=False,indent=1)+'\n',encoding='utf-8');d=BASE/f'dots/{NAME}';d.mkdir(parents=True,exist_ok=True)
    for f in d.glob('*.webp'):f.unlink()
    for n,a in render().items():Image.fromarray(a).save(d/f'{n}.webp',lossless=True,exact=True)
    import wear3,export3;wear3.KIND[NAME]=KIND;export3.WEAR[NAME]=KIND['slot'];print(export3.main(NAME));export3.listing()
if __name__=='__main__':look(sys.argv[2]) if sys.argv[1:2]==['--look'] else main()
