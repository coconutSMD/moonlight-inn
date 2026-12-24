"""표정 코스튬(얼굴 부위)을 그린다: python tools/hd-wear/face3.py [번호-이름…]     미리보기만: face3.py --look 저장할그림.png

눈·눈썹·입·볼만 있는 겹 그림이라 어느 몸 색에도 얹는다. 단위는 body3와 같은 '칸'이고 턱끝이 y=0이다.
눈·입의 선과 면은 다른 그림처럼 반투명한 칸이 없다. 볼과 눈두덩의 붉은 기운만 몸 색이 비치도록 정해진 열 단계로 흐리다.
앞, 왼쪽 비스듬한 앞, 왼쪽 옆을 그리고 오른쪽은 뒤집는다. 짝눈(윙크)은 뒤집지 않고 캐릭터의 오른쪽 눈을 감긴다. 뒤쪽 세 방향에는 그림이 없다.
"""
import json,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from body3 import BASE,K,N,OY,R,spline
BOOK=BASE/'wear.json';Q=6;TOP,LEFT,H,W=170,130,150,250                                      # 한 도트를 Q×Q로 나눠 그린다. 그리는 자리(도트)
INK=(40,24,36);BROWN=(150,84,80);LIP=(176,84,82);BLUSH=(255,104,120);LID=(214,92,92);STEPS=10
IRIS=[(0,(46,42,78)),(.30,(88,98,150)),(.52,(150,150,176)),(.60,(214,150,70)),(.78,(250,192,72)),(1,(255,236,150))]          # 위는 푸른 밤빛, 아래는 등불빛
# 방향마다의 몸 자리(도트)와 이목구비: 눈은 (가운데 x, 반 너비, 바깥쪽 방향, 캐릭터의 어느 눈), 입 x, 입의 너비
VIEW={'front':(128*R,[(-7.0,4.5,-1,'R'),(7.0,4.5,1,'L')],0,1),'front-left':(84*R,[(5.2,3.4,-1,'R'),(18.7,4.6,1,'L')],11.2,.95),'left':(85*R,[(5.6,3.5,1,'L')],3.5,.68)}
class Pad:
    def __init__(s,name,turn=False):
        s.name=name;s.ox,s.eyes,s.mx,s.mw=VIEW[name];s.eyes=[(*e[:3],'RL'['RL'.index(e[3])^turn]) for e in s.eyes];y,x=np.mgrid[:H*Q,:W*Q]+.5;s.x=(x/Q+LEFT-s.ox)/K;s.y=(y/Q+TOP-OY)/K;s.c=np.zeros((H*Q,W*Q,3));s.on=np.zeros((H*Q,W*Q),bool);s.glow=np.zeros((H*Q,W*Q));s.tint=np.zeros((H*Q,W*Q,3))
        a=np.asarray(Image.open(BASE/f'dots/light/stand-{name}.webp').convert('RGBA')).astype(int)[TOP:TOP+H,LEFT:LEFT+W];s.skin=np.kron((a[...,3]>0)&(a[...,:3].sum(-1)>200),np.ones((Q,Q),bool))&(s.y<.2)
    def put(s,m,c):s.c[m]=c if np.ndim(c)==1 or isinstance(c,tuple) else c[m];s.on|=m
    def shade(s,m,stops,t):
        """t(0~1)를 따라 색이 이어지는 면"""
        k=[a for a,_ in stops];v=np.stack([np.interp(t,k,[c[i] for _,c in stops]) for i in range(3)],-1);s.put(m,v)
    def soft(s,cx,cy,a,b,c,top,edge=.45):
        """몸 색이 비치는 붉은 기운"""
        r=np.hypot((s.x-cx)/a,(s.y-cy)/b);g=top*np.clip((1-r)/edge,0,1)**.8;q=g>s.glow;s.glow[q]=g[q];s.tint[q]=c
    def line(s,pts,wide,c,keep=None):
        """굵기가 변하는 선. wide는 점마다의 굵기(칸)"""
        p=np.array(pts,float);n=len(p);t=np.linspace(0,n-1,160);q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]);i=np.minimum(t.astype(int),n-2);u=(t-i)[:,None];a,b,d,e=q[i],q[i+1],q[i+2],q[i+3]
        v=.5*(2*b+(d-a)*u+(2*a-5*b+4*d-e)*u*u+(3*b-a-3*d+e)*u**3);w=np.interp(t,np.linspace(0,n-1,len(wide)),wide)*K*Q/2;im=Image.new('1',(W*Q,H*Q));d=ImageDraw.Draw(im)
        for (x,y),r in zip(v,w):x,y=(x*K+s.ox-LEFT)*Q,(y*K+OY-TOP)*Q;d.ellipse((x-r,y-r,x+r,y+r),fill=1)
        m=np.asarray(im);s.put(m if keep is None else m&keep,c);return m
    def area(s,pts,smooth=True):
        p=np.array(pts,float);p=spline(p) if smooth else p;im=Image.new('1',(W*Q,H*Q));ImageDraw.Draw(im).polygon([((x*K+s.ox-LEFT)*Q,(y*K+OY-TOP)*Q) for x,y in p],fill=1);return np.asarray(im)
    def dots(s):
        """도트마다 색을 모은다"""
        f=lambda a:a.reshape(H,Q,W,Q,-1).sum((1,3));keep=s.on&s.skin;n=f(keep)[...,0];on=n>=Q*Q*.5;c=f(s.c*keep[...,None])/np.maximum(n,1)[...,None];g=f(s.glow*s.skin)[...,0]/Q/Q;k=np.ceil(g*STEPS-.35).clip(0)/STEPS;t=f(s.tint*(s.glow>0)[...,None])/np.maximum(f(s.glow>0),1)
        return c,on,np.where(on,0,k),t
CY=-9.5                                                                                 # 눈 가운데 높이
def open_eye(p,e,lid=0,tilt=0,small=0):
    """뜬 눈. lid만큼 윗눈꺼풀이 내려오고, tilt만큼 바깥쪽이 올라간다"""
    cx,w,d,_=e;u=(p.x-cx)*d/w;v=p.y-CY+tilt*u;au=abs(u);T=lambda t:-2.35*(1-np.clip(abs(t+.06)/1.06,0,1)**2.7)+.35+lid*(1-.25*t*t);B=lambda t:3.2*(1-np.clip(abs(t-.04)/1.04,0,1)**2.5)+.15-small
    at=lambda t,y:(cx+t*w*d,CY+y-tilt*t);eye=(v>T(u))&(v<B(u))&(au<1);p.shade(eye,[(0,(196,186,214)),(.34,(236,232,244)),(.6,(255,255,255)),(1,(250,246,252))],(v-T(u))/4.6)
    iu=.02;rx=.64*w+.35*(1-w/4.4);r=np.hypot((p.x-cx-iu*d*w)/rx,(v-.45)/2.95);iris=eye&(r<1);t=(v+2.2)/5.2;p.shade(iris,IRIS,t)
    p.put(iris&(r>.86),(58,44,74));p.shade(iris&(r>.86)&(v>.6),[(0,(58,44,74)),(.5,(150,84,50)),(1,(176,104,52))],(v-.6)/2.6)
    pu=np.hypot((p.x-cx-iu*d*w)/(rx*.40),(v+.05)/1.55);p.put(iris&(pu<1),(34,26,50))
    lo=np.hypot((p.x-cx-iu*d*w)/(rx*.62),(v-2.35)/.72);p.put(iris&(lo<1)&(r<.86),(255,244,186))
    p.put(eye&(np.hypot((p.x-cx+rx*.40)/(rx*.30),(v+.80-lid*.55)/.82)<1),(255,255,255));p.put(iris&(np.hypot((p.x-cx-rx*.42)/(rx*.15),(v-1.35)/.42)<1),(255,250,236))
    ts=np.linspace(.12,.98,6);p.line([at(t,B(t)) for t in ts],[.12,.30,.36,.34],BROWN)
    ts=np.linspace(-1.02,1,11);p.line([at(t,T(t)-.28) for t in ts],[.42,.75,1.0,1.08,1.12,1.16,1.1],INK)
    p.line([at(.82,T(.82)-.30),at(1.12,T(1)-.55),at(1.36,T(1)-1.35)],[1.0,.72,.14],INK);p.line([at(.92,T(.92)+.1),at(1.16,T(1)+.30),at(1.34,T(1)+.12)],[.7,.42,.12],INK)
    ts=np.linspace(-.72,.80,7);p.line([at(t,T(t)-1.62) for t in ts],[.12,.26,.30,.28,.12],(196,112,108));p.soft(*at(.1,T(0)-.9),w*1.08,2.1,LID,.42,.8)
def brow(p,e,y,tilt=0,bend=.5,c=(158,92,88),wide=.78):
    cx,w,d,_=e;p.line([(cx+t*w*d,CY+y-tilt*t+bend*(t*t-.4)) for t in np.linspace(-.82,.92,6)],[wide*.8,wide,wide*.9,wide*.6,.18],c)
def blush(p,e,top=.72):
    cx,w,d,_=e;p.soft(cx+d*w*(.62 if p.name=='left' else .12),-4.55,w*.98,2.15,BLUSH,top,.62)                       # 옆모습은 입과 겹치지 않게 뒤로 민다
def mouth(p,pts,wide=(.2,.5,.55,.5,.2),c=LIP):return p.line([(p.mx+x*p.mw,y) for x,y in pts],wide,c)
def shut_eye(p,e,up=1,deep=1.7,y=.2,tilt=0,wide=1.0,fold=True):
    """감은 눈. up이 1이면 웃는 눈(∩), -1이면 아래로 감은 눈(∪)"""
    cx,w,d,_=e;f=lambda t:y-up*deep*(1-abs(t)**2.1)-tilt*t+(.35*up if up>0 else -.1);at=lambda t,v:(cx+t*w*d*.94,CY+v)
    p.line([at(t,f(t)) for t in np.linspace(-1,1,9)],[.3,.7,.95*wide,1.05*wide,1.1*wide,1.1*wide,.9],INK)
    for t,a,b in((.98,.36,.10),(.80,.42,.75)) if up>0 else ((.96,.40,.35),(.70,.30,.95)):p.line([at(t,f(t)),at(t+a*.6,f(t)+b*.45),at(t+a,f(t)+b*(1 if up<0 else .9))],[.85,.5,.12],INK)
    if fold:p.line([at(t,f(t)-1.45) for t in np.linspace(-.7,.75,7)],[.12,.26,.30,.28,.12],(196,112,108))
    p.soft(*at(.05,f(0)-.7),w*1.08,2.1,LID,.42,.8)
def blank_eye(p,e,flat=0,tilt=0,deep=2.3):
    """눈동자 없는 흰 눈. flat만큼 윗선이 곧다"""
    cx,w,d,_=e;u=(p.x-cx)*d/w;v=p.y-CY+tilt*u;au=np.clip(abs(u),0,1);T=lambda t:-1.5*(1-flat)*(1-np.clip(abs(t),0,1)**2.4)-.35;B=lambda t:deep*(1-np.clip(abs(t-.05)/1.05,0,1)**2.6)-.1;at=lambda t,y:(cx+t*w*d,CY+y-tilt*t)
    eye=(v>T(u))&(v<B(u))&(abs(u)<1);p.shade(eye,[(0,(186,182,212)),(.42,(226,226,242)),(.62,(255,255,255)),(1,(255,255,255))],(v-T(u))/(deep+.4))
    p.line([at(t,B(t)) for t in np.linspace(-.9,.98,9)],[.14,.34,.42,.42,.34],INK);p.line([at(t,T(t)-.25) for t in np.linspace(-1.02,1.02,11)],[.5,.85,1.05,1.1,1.15,1.15,.9],INK)
    p.line([at(.95,T(.95)-.2),at(1.16,T(1)-.35),at(1.34,T(1)-.85)],[.95,.6,.14],INK);p.line([at(t,T(t)-1.6) for t in np.linspace(-.7,.8,7)],[.12,.26,.30,.28,.12],(196,112,108));p.soft(*at(.1,T(0)-.9),w*1.08,2.1,LID,.42,.8)
def calm(p):
    for e in p.eyes:blush(p,e);open_eye(p,e,.55);brow(p,e,-4.75,.1)
    mouth(p,[(-1.5,-2.35),(-.7,-2.95),(0,-3.1),(.7,-2.95),(1.5,-2.35)])
def angry(p):
    for e in p.eyes:blush(p,e,.62);blank_eye(p,e,.85,.95,2.35);brow(p,e,-3.7,1.0,.2,wide=1.0)
    w,a,b=3.3*p.mw,-6.0,-.75;x=p.mx;box=lambda i:[(x-w+i,a+.25+i),(x-w+.35+i,a+i),(x+w-.35-i,a+i),(x+w-i,a+.25+i),(x+w-.3-i,b-.7-i),(x+w-1-i,b-i),(x-w+1+i,b-i),(x-w+.3+i,b-.7-i)]
    p.put(p.area(box(0),False),INK);m=p.area(box(.42),False);p.shade(m,[(0,(92,14,30)),(1,(150,26,40))],(p.y-a)/(b-a));p.put(m&(np.hypot((p.x-x)/(w*.72),(p.y-b)/2.1)<1),(226,84,88));p.put(m&(np.hypot((p.x-x+.3)/(w*.34),(p.y-b+.55)/.75)<1),(244,130,126))
    p.put(m&(p.y<a+1.55),(255,255,255));p.put(m&(p.y>=a+1.3)&(p.y<a+1.55),(214,206,226))
def dazed(p):
    for e in p.eyes:
        cx,w,d,_=e;blush(p,e,.8);r=np.hypot(p.x-cx,p.y-CY-.5);p.put(r<1.75,INK);p.put(r<1.12,(255,255,255));brow(p,e,-3.75,-.55,.55,wide=.7)
    mouth(p,[(-1.7,-2.75),(-.9,-3.05),(0,-2.75),(.9,-3.0),(1.7,-2.7)],(.25,.48,.5,.48,.25))
def kiss(p):
    for e in p.eyes:blush(p,e,.82);shut_eye(p,e);brow(p,e,-4.95,.05,.75)
    s=1 if p.name=='front' else -1;x=p.mx-.2;mouth(p,[((s*-.95),-4.7),(s*.25,-5.05),(s*.95,-4.4),(s*.15,-3.75),(s*-.35,-3.6),(s*.3,-3.45),(s*1.05,-2.75),(s*.25,-2.05),(s*-.95,-2.35)],(.22,.5,.55,.5,.42,.5,.55,.5,.22))
def cry(p):
    for i,e in enumerate(p.eyes):
        cx,w,d,_=e;blush(p,e,.62);x=cx+d*w*.06;h=w*.46;L=lambda k:[(x-h*k,CY+.6),(x+h*k,CY+.6),(x+h*k*1.08,-5),(x+h*k*1.02,-2.2),(x+h*k*.55,-1.2),(x-h*k*.55,-1.2),(x-h*k*1.02,-2.2),(x-h*k*1.08,-5)]
        a=p.area(L(1));p.shade(a,[(0,(176,228,252)),(.45,(112,196,244)),(1,(84,170,232))],(p.y-CY)/8);p.put(a&~p.area(L(.80)),(64,142,208));p.put(a&(abs(p.x-x+h*.30)<h*.17)&(p.y<-2.6),(236,250,255));p.put(a&(abs(p.x-x-h*.42)<h*.09)&(p.y<-4.2),(206,240,255))
        shut_eye(p,e,1,1.25,.35,-.25);brow(p,e,-4.4,-.75,.35)
    w=1.95*p.mw;x=p.mx;o=[(x-w*.55,-5.05),(x+w*.55,-5.05),(x+w*.95,-3.6),(x+w,-2),(x+w*.55,-1.1),(x-w*.55,-1.1),(x-w,-2),(x-w*.95,-3.6)];c=lambda k:[(x+(a-x)*k,-3.05+(b+3.05)*k) for a,b in o]
    p.put(p.area(c(1)),(130,50,56));m=p.area(c(.78));p.put(m,(196,84,84));p.put(m&(np.hypot((p.x-x)/(w*.72),(p.y+1.35)/1.7)<1),(248,156,140))
def hurt(p):
    for e in p.eyes:blush(p,e,.62);open_eye(p,e,1.25,.62,.35);brow(p,e,-3.55,.95,.15,wide=1.0)
    mouth(p,[(-1.9,-2.45),(-1.1,-3.15),(-.35,-2.6),(.4,-3.15),(1.1,-2.65),(1.9,-3.0)],(.25,.5,.52,.52,.5,.25))
def smile(p):
    for e in p.eyes:blush(p,e,.82);shut_eye(p,e);brow(p,e,-4.95,.05,.75)
    mouth(p,[(-1.9,-3.4),(-1.0,-2.75),(0,-2.55),(1.0,-2.75),(1.9,-3.4)])
def asleep(p):
    for e in p.eyes:blush(p,e,.72);shut_eye(p,e,-1,1.15,.55);brow(p,e,-4.5,-.15,.45)
    mouth(p,[(-1.05,-2.35),(-.45,-2.9),(0,-3.1),(.45,-2.9),(1.05,-2.35)])
def fedup(p):
    for e in p.eyes:blush(p,e,.66);blank_eye(p,e,1,0,2.05);brow(p,e,-3.95,.15,.05,wide=.85)
    mouth(p,[(-1.0,-3.5),(-.6,-2.8),(.1,-2.55),(1.1,-2.75)],(.25,.5,.5,.22))
def wink(p):
    for e in p.eyes:
        blush(p,e,.8)
        if e[3]=='R':shut_eye(p,e);brow(p,e,-4.95,.05,.75)
        else:open_eye(p,e,.1);brow(p,e,-5.0,.1)
    mouth(p,[(-1.9,-3.4),(-1.0,-2.75),(0,-2.55),(1.0,-2.75),(1.9,-3.4)])
FACES={'027-calm':calm,'028-angry':angry,'029-dazed':dazed,'030-kiss':kiss,'031-cry':cry,'032-hurt':hurt,'033-smile':smile,'034-asleep':asleep,'035-fedup':fedup,'036-wink':wink}
def draw(name):
    """방향 → 그린 판. 오른쪽을 보는 두 장은 왼쪽 판에서 두 눈의 이름만 바꿔 그린 뒤 뒤집는다"""
    o={}
    for v in VIEW:
        for q,turn in((v,False),(v.replace('left','right'),True))[:1 if v=='front' else 2]:o[q]=Pad(v,turn);FACES[name](o[q])
    return o
def table(c,n=40):
    """그림에 쓴 색을 n가지로 모은다. 많이 쓴 넓은 면의 색부터 둔다"""
    q=Image.fromarray(c.round().clip(0,255).astype('uint8')[None]).quantize(n,Image.Quantize.MEDIANCUT,kmeans=4);return np.unique(np.array(q.getpalette()[:n*3],float).reshape(-1,3),axis=0)
def render(name):
    """방향 → 512칸 그림"""
    D={v:p.dots() for v,p in draw(name).items()};P=table(np.concatenate([c[on] for c,on,_,_ in D.values()]));out={}
    for v,(c,on,g,t) in D.items():
        a=np.zeros((N,N,4),'uint8');b=np.zeros((H,W,4),'uint8');b[on,:3]=P[((c[on][:,None]-P)**2).sum(-1).argmin(-1)];b[on,3]=255;q=g>0;b[q,:3]=t[q].round();b[q,3]=(g[q]*255).round();a[TOP:TOP+H,LEFT:LEFT+W]=b;out[v]=a[:,::-1] if 'right' in v else a
    return out
def look(path,names=None,skin='pale',hair='024-black-bob',view='front-right',cols=5,k=1.6,only=False):
    """표정을 한 장에 모아 본다"""
    G=BASE.parents[2]/'dev/img/innkeeper';op=lambda f:Image.open(G/f'{f}.webp').convert('RGBA');names=names or list(FACES);w,h=(int(200*k),int(180*k)) if only else (int(290*k),int(280*k));box=(156,160,356,340) if only else (111,66,401,346);o=Image.new('RGB',(w*cols,h*-(-len(names)//cols)),(206,218,202))
    with ProcessPoolExecutor(4) as pool:F=list(pool.map(render,names))
    for i,f in enumerate(F):
        t=Image.new('RGBA',(N,N))
        for g in(f'{hair}/behind-{view}',f'{skin}/body-{view}',None,f'{hair}/wear-{view}'):
            if g is None:t.alpha_composite(Image.fromarray(np.ascontiguousarray(f[view])))
            elif (G/f'{g}.webp').exists():t.alpha_composite(op(g))
        t=t.crop(box).resize((w,h),Image.LANCZOS);o.paste(t,(i%cols*w,i//cols*h),t)
    o.save(path)
def main(*names):
    """도트를 저장하고 게임 그림과 목록까지 만든다. 이어서 tools/prep-assets.py를 돌린다"""
    book=json.loads(BOOK.read_text(encoding='utf-8'));names=names or list(FACES);book.update({n:dict(part='얼굴',slot='face',id='costume-'+n[:3],draw='face3') for n in names});BOOK.write_text(json.dumps(dict(sorted(book.items())),ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    with ProcessPoolExecutor(4) as pool:
        for n,F in zip(names,pool.map(render,names)):
            d=BASE/'dots'/n;d.mkdir(parents=True,exist_ok=True)
            for f in d.glob('*.webp'):f.unlink()
            for v,a in F.items():Image.fromarray(np.ascontiguousarray(a)).save(d/f'wear-{v}.webp',lossless=True,exact=False)
    import export3;print(export3.main(*names));export3.listing()
if __name__=='__main__':
    look(sys.argv[2],sys.argv[3:]) if sys.argv[1:2]==['--look'] else main(*sys.argv[1:])
