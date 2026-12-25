"""토끼 귀 리본 머리띠(041)를 그린다: python tools/hd-wear/bunny3.py     미리보기만: bunny3.py --look 그림.png

머리 장식(ornament) 자리의 겹 그림이라 어느 머리카락 위에도 얹는다. 단위는 body3와 같은 '칸'이고 머리 가운데가 x=0, 턱끝이 y=0이다.
캐릭터의 오른쪽 귀는 접히고 왼쪽 귀는 선다. 뒤집으면 귀가 바뀌므로 여덟 방향을 따로 그린다. 그림판 위로 넘치지 않게 귀 끝은 -46.2칸에서 멈춘다(동작에서 머리가 3도트 더 올라간다).
"""
import json,sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt as E,label
import hair3
from body3 import BASE,K,N,OY,spline
NAME='041-bunny-ribbon';KIND=dict(part='머리장식',slot='ornament',id='costume-041',draw='bunny3');Q=4;H=200;W=300;LINE=2.9/K
INK=(64,32,44);ROSE=(150,48,84);FUR=[(0,(188,166,200)),(.3,(224,208,228)),(.6,(251,245,248)),(1,(255,255,255))];PINK=[(0,(212,98,134)),(.4,(246,152,178)),(.75,(255,196,210)),(1,(255,232,236))];BOW=[(0,(178,52,92)),(.25,(222,96,130)),(.5,(250,146,170)),(.75,(255,196,208)),(1,(255,246,247))]
def tone(ramp,t):k=[a for a,_ in ramp];return np.stack([np.interp(t,k,[c[i] for _,c in ramp]) for i in range(3)],-1)
class Pad:
    def __init__(s,at):s.left=int(at-W/2);s.at=at-s.left;y,x=np.mgrid[:H*Q,:W*Q]+.5;s.x=(x/Q-s.at)/K;s.y=(y/Q-OY)/K;s.c=np.zeros((H*Q,W*Q,3));s.on=np.zeros((H*Q,W*Q),bool)
    def area(s,pts,smooth=True):
        p=np.array(pts,float);p=spline(p) if smooth else p;im=Image.new('1',(W*Q,H*Q));ImageDraw.Draw(im).polygon([((x*K+s.at)*Q,(y*K+OY)*Q) for x,y in p],fill=1);return np.array(im)
    def deep(s,m):return E(m)/Q/K                                                          # 가장자리에서 안쪽으로 몇 칸
    def fill(s,m,c,ink=INK,line=LINE):
        e=m&(s.deep(m)<line);s.c[m]=c[m];s.c[e]=ink;s.on|=m;return m&~e
    def put(s,m,c):s.c[m]=c if np.ndim(c)==1 else c[m]
    def dots(s):
        f=lambda a:a.reshape(H,Q,W,Q,-1).sum((1,3));n=f(s.on*1.)[...,0];c=np.zeros((N,N,3));on=np.zeros((N,N),bool);b=np.s_[:H,s.left:s.left+W];c[b]=f(s.c*s.on[...,None])/np.maximum(n,1)[...,None];on[b]=n>=Q*Q/2;z,_=label(on);q=np.bincount(z.ravel());q[0]=0;return c,q[z]>60
# 귀는 밑동의 가운데가 (0,0)이고 위가 음수다. 선 귀와 접힌 귀(왼쪽으로 접힘)의 윤곽과 분홍 안쪽
UP=[(-2.5,1),(-3.3,-4),(-3.5,-8.4),(-2.5,-12.2),(.2,-14.7),(3.0,-13.8),(4.2,-10.4),(4.0,-6),(2.7,-1.6),(2.3,1)];UP_IN=[(-1.0,.6),(-1.5,-4),(-1.5,-8),(-.5,-11),(1.0,-11.7),(2.1,-9.4),(2.0,-5.4),(1.3,-1.4),(1.0,.6)]
STEM=[(-2.6,1),(-4.6,-3.4),(-6.6,-6.8),(-4.6,-9.8),(-1.6,-8.4),(1.2,-4.4),(2.4,1)];STEM_IN=[(-1.1,.8),(-2.8,-3),(-4.6,-6.4),(-3.4,-8.0),(-1.6,-6.4),(.2,-3),(1.0,.8)]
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
    m=s.area(at(LOBE,x,y,sx,sy));q=s.fill(m,fur(s,m,x-(16 if sx>0 else -4)*abs(sx),x-(4 if sx>0 else -16)*abs(sx),y-13*sy,y-1*sy));u=(s.x-x)/sx;v=(s.y-y)/sy;s.put(q&(abs(v+9.4+.35*(u+7))<.16)&(u>-7.6)&(u<-4.6),(224,206,222))
def hang(s,x,y,sx=1.,sy=1.):
    """옆에서 본 접힌 귀: 보는 쪽으로 넘어와 아래로 늘어진다"""
    m=s.area(at([(-2.4,1),(-3.4,-4),(-2.6,-8.4),(.4,-9.8),(3.2,-8.0),(3.8,-3.6),(2.4,1)],x,y,sx,sy));s.fill(m,fur(s,m,x-3,x+4,y-10,y));p=[(-3.2,-7.4),(-.2,-9.6),(3.0,-8.0),(4.8,-3.4),(5.2,1.6),(3.6,5.8),(.6,7.2),(-2.6,5.6),(-4.4,1.2),(-4.4,-3.6)];m=s.area(at(p,x,y,sx,sy));q=s.fill(m,fur(s,m,x-4.4*abs(sx),x+5.2*abs(sx),y-10,y+7));s.put(q&(abs(s.y-y+6.4)<.16)&(abs(s.x-x)<2.2),(224,206,222))
def band(s,pts,wide=1.05):
    """머리띠: 점들을 지나는 띠"""
    from scipy.interpolate import CubicSpline
    from scipy.spatial import cKDTree
    p=np.array(pts,float);t=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];c=CubicSpline(t,p)(np.linspace(0,t[-1],260));u=np.linspace(-1,1,260);w=wide*(1-.45*abs(u)**4);b=(s.y<c[:,1].max()+2)&(s.y>c[:,1].min()-2);d,i=cKDTree(c).query(np.c_[s.x[b],s.y[b]]);m=np.zeros(b.shape,bool);m[b]=d<w[i];v=np.zeros(b.shape);v[b]=s.y[b]-c[i,1];s.fill(m,tone(FUR,(.70-.42*v/wide).clip(0,1)))
ease=lambda v:(lambda k:k*k*(3-2*k))(np.clip(v,0,1))
def bow(s,x,y,sx=1.,sy=1.,both=(1,-1)):
    sx,sy=sx*1.14,sy*1.12;X,Y=(s.x-x)/sx,(s.y-y)/sy
    for k in both:
        tail=s.area(at([(k*.4,.4),(k*3.0,2.6),(k*5.2,5.6),(k*3.2,5.3),(k*2.2,6.3),(k*.6,3.2)],x,y,sx,sy));s.fill(tail,tone(BOW,(.62-.10*Y+.05*X*k).clip(0,1)),ROSE)
    for k in both:
        m=s.area(at([(k*.7,-1.0),(k*2.6,-3.6),(k*5.4,-4.2),(k*7.2,-2.4),(k*7.3,.8),(k*5.8,3.2),(k*3.0,2.8),(k*.7,1.2)],x,y,sx,sy));r=np.hypot((X*k-4.6)/3.0,(Y+1.3)/2.4);t=.56+.46*np.exp(-(r/.62)**2)-.30*ease((Y+.2)/3.0)-.44*np.exp(-((X*k-1.0)/1.3)**2)+.16*np.exp(-(((Y+3.0-.12*X*k)/.45)**2))*(X*k>3);q=s.fill(m,tone(BOW,t.clip(0,1)),ROSE)
        for a,b in((-.9,-.42),(.5,.10)):s.put(q&(abs(Y-a-b*(X*k-1.4)*.55)<.20*np.clip(1.7-(X*k-1)/2.4,0,1))&(X*k<4.4),(210,88,124))
    m=s.area(at([(-1.5,-1.9),(1.5,-1.9),(1.8,0),(1.5,2.0),(-1.5,2.0),(-1.8,0)],x,y,sx,sy));q=s.fill(m,tone(BOW,(.76-.24*Y-.16*X).clip(0,1)),ROSE)
def draw(v):
    s=Pad(hair3.AT.get(v) or N-hair3.AT[v.replace('left','right')])
    if v=='front':band(s,[(-17.6,-25.4),(-10,-30.2),(0,-31.8),(10,-30.2),(17.6,-25.4)]);folded(s,-5.6,-31.4);standing(s,6.0,-31.5);bow(s,.3,-30.6)
    elif v=='front-left':band(s,[(-18.6,-25.2),(-12,-29.6),(-2.6,-31.6),(8,-30.6),(15.6,-26.4),(18.4,-22.2)]);folded(s,-8.0,-30.9,.88);standing(s,4.8,-31.5);bow(s,-2.4,-30.4,.96)
    elif v=='front-right':band(s,[(18.6,-25.2),(12,-29.6),(2.6,-31.6),(-8,-30.6),(-15.6,-26.4),(-18.4,-22.2)]);standing(s,8.6,-31.3,.90);folded(s,-3.4,-31.6);bow(s,2.4,-30.4,.96)
    elif v=='right':standing(s,6.4,-32.6,.72,.92);band(s,[(12.6,-33.0),(8.6,-34.6),(4.6,-31.6),(1.6,-26.6),(-.2,-21.4)]);bow(s,12.4,-32.2,.62,.94);hang(s,3.0,-33.6,.86)
    elif v=='left':folded(s,-6.0,-33.0,-.62,.92);band(s,[(-12.6,-33.0),(-8.6,-34.6),(-4.6,-31.6),(-1.6,-26.6),(.2,-21.4)]);bow(s,-12.4,-32.2,.62,.94);standing(s,-3.4,-32.0,.92)
    else:
        k={'back':0,'back-right':1.8,'back-left':-1.8}[v];standing(s,k-6.4,-36.4,.95,.66,True);folded(s,k+6.0,-36.4,-.95,.76,True);band(s,[(k*.4-16.6,-29.4),(k-9.4,-34.6),(k,-36.6),(k+9.4,-34.6),(k*.4+16.6,-29.4)],.95)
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
def look(path,hair=None,face='043-tongue',skin='pale'):
    """hair는 wave3처럼 render()가 있는 도구의 겹이나 이미 저장한 머리 이름"""
    import face3
    L=render();F=face3.render(face)
    if hair is None:import wave3;hair=wave3.render()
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
