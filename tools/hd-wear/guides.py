"""코스튬 종류마다 한 장씩 두는 공용 밑그림. 같은 종류의 새 옷은 이 한 장에 디자인만 바꿔 그린다.

python tools/hd-wear/guides.py [종류…] → art/player/template/type-<종류>-<green|blue>.png
한 장은 1536×1024px, 3칸×2줄, 한 칸 512px.
위: 정면, 비스듬한 앞, 옆 / 아래: 비스듬한 뒤, 뒤, 빈칸(완성 그림에서는 아이콘)
머리카락은 겹을 나눈다. 위: 앞머리와 옆머리의 정면, 비스듬한 앞, 옆 / 아래: 뒷머리의 옆, 비스듬한 뒤, 뒤
정면과 비스듬한 앞에서 목 뒤로 보이는 뒷머리는 뒤, 비스듬한 뒤 그림을 어둡게 해서 쓴다(정면은 좌우로 뒤집는다).
마네킹은 초록과 파랑 두 가지. 초록 옷은 파란 마네킹에, 나머지는 초록 마네킹에 그린다.
"""
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import bottoms
import poses as M
from poses import ART, V

VIEWS=('front','front-right','right','back-right','back')
N=1024                                                                    # 한 칸을 두 배로 그린 뒤 줄인다
LINE=(48,24,28)
# 종류: (한 칸에서 몸 좌표 1의 크기, 왼쪽 위 좌표)
SPEC={'hair-bob':(3,(43,14)),'skirt-long':(6,(85.3,158)),'backpack':(5,(76.8,137))}
# 어떤 색으로도 바꿔 그리기 쉬운 밝은 회색
PLAIN=[V(134,130,142),V(196,192,202),V(222,219,227),V(246,244,250)]

def spline(pts,n=14):
    """점을 모두 지나는 부드러운 곡선"""
    p=np.array(pts,float);p=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]);t=np.linspace(0,1,n,endpoint=False)[:,None];o=[]
    for a,b,c,d in zip(p,p[1:],p[2:],p[3:]):o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.vstack(o+[p[-2:-1]])
def soft(e0,e1,x):q=np.clip((x-e0)/(e1-e0),0,1);return q*q*(3-2*q)
def mix(a,b,m):return a+(np.asarray(b,float)-a)*np.clip(m,0,1)[...,None]

class Cell:
    def __init__(s,name,skin,bare=False):
        s.s,s.o=SPEC[name];s.skin=skin;s.bare=bare  # bare: 마네킹 없이 옷만
        s.k=2*s.s;s.im=Image.new('RGBA',(N,N))
        y,x=np.mgrid[0:N,0:N];s.x=(x+.5)/s.k+s.o[0];s.y=(y+.5)/s.k+s.o[1]
    def at(s,p):return [((a-s.o[0])*s.k,(b-s.o[1])*s.k) for a,b in p]
    def body(s,p,head=False,arms=False,low=None):
        if s.bare:return
        """마네킹을 겹친다. low보다 위는 비운다."""
        M.K=8;M.A.__defaults__=(8/1.4,);c=M.C();legs=[(p[n],o,n=='far') for n,o in(('far',3.5),('near',-3.5))]
        for q,o,far in legs:M.leg(c,q['hip'],bottoms.bow(q,o),q['foot'],far,False,q['a'],M.TOE[p['view']])
        hw,w,_,_=M.VIEW[p['view']];side=p['view']=='right';arm=lambda n,b:M.arm(c,p[n]['sh'],p[n]['el'],p[n]['ha'],False,False,b,False)
        if arms and side:arm('far',None)
        stub=not arms and not low
        if stub and not side:
            for n in('far','near'):M.ell(c,p[n]['sh']*.78+V(128,171)*.22+V(0,2),9,9.5)
        b=M.torso(c,p['hip'],p['neck'],p['bend'],V(0,0),False,w,0,None,False,side)
        for q,o,_ in legs:                                                 # 허리 선 없이 다리로 이어진다
            e=q['foot']+V((M.TOE[p['view']]-2.5 if M.TOE[p['view']] else 0),-5);t=M.tube(M.curve((q['hip'],bottoms.bow(q,o)*2-(q['hip']+e)/2,e)),M.seg((9.6,8.8,7.6),(0,.5,1)))
            c.put(t['box'],M.A(np.maximum(t['sd'],(t['t']-.8)*30)),M.soft(t,M.SKIN))
        if stub:
            if not side:
                for n in('far','near'):M.ell(c,p[n]['sh']*.78+V(128,171)*.22+V(0,2),9,9.5,col=(M.SKIN[1],)*3,line=0)
            c.a[:158*8]=0
        if arms:
            for n in(('near',) if side else ('far','near')):arm(n,b)
        if head:M.ell(c,p['head'],hw,62,0,ex=2.35,line=1.4,head=True)
        a=c.a.copy();a[...,3]*=255
        if s.skin=='blue':a=a[...,[0,2,1,3]]
        if low:a[:int(low*8)]=0
        im=Image.fromarray(a.clip(0,255).astype('uint8'),'RGBA');q=N/s.k
        s.im.alpha_composite(im.resize((N,N),Image.LANCZOS,(s.o[0]*8,s.o[1]*8,(s.o[0]+q)*8,(s.o[1]+q)*8)))
    def paint(s,mask,rgb,line=1.1,ink=LINE,clip=None):
        """마스크 모양에 색을 칠하고 바깥에 외곽선을 두른다. clip에서 잘린 가장자리에는 선이 없다."""
        cut=lambda m:m if clip is None else Image.fromarray((np.asarray(m)*np.clip(clip*s.k/2+.5,0,1)).astype('uint8'))
        m=Image.fromarray((mask*255).astype('uint8'));r=max(1,round(line*s.k));big=m
        while r>0:q=min(r,7);big=big.filter(ImageFilter.MaxFilter(2*q+1));r-=q
        big=big.filter(ImageFilter.GaussianBlur(2)).point(lambda v:max(0,min(255,(v-128)*3+128)))
        if line:s.im.paste(Image.new('RGBA',(N,N),(*ink,255)),(0,0),cut(big))
        s.im.paste(Image.fromarray(np.broadcast_to(rgb,(N,N,3)).clip(0,255).astype('uint8')).convert('RGBA'),(0,0),cut(m))
    def poly(s,pts,col,line=0,ink=LINE):
        d=ImageDraw.Draw(s.im);q=s.at(pts)
        if line:d.line(q+q[:2],ink,round(2*line*s.k),'curve')
        d.polygon(q,col)
    def lock(s,pts,w,col,line=0,ink=LINE):
        """뿌리는 굵고 끝은 뾰족한 가닥"""
        P=spline(pts,8);d=np.gradient(P,axis=0);d/=np.hypot(*d.T)[:,None]+1e-9;n=np.c_[-d[:,1],d[:,0]];t=np.linspace(0,1,len(P))
        r=(w*np.minimum(1,.55+t*1.6)*(1-t**2.2))[:,None];s.poly(np.vstack([P+n*r,(P-n*r)[::-1]]),col,line,ink)

# ---- 단발 ----
def bob(c,p,layer):
    v=p['view'];cx,cy=p['head'];hw=M.VIEW[v][0];x,y=c.x-cx,c.y;back='back' in v;top=27.5
    k=(y-top)/138;w=(hw+6.5)*np.clip(1-np.clip(1-(y-top)/66,0,1)**2.5,0,1)**(1/2.5)+3*soft(96,132,y)-7*soft(146,168,y)
    part={'front':0,'front-right':10,'right':16,'back-right':-6,'back':0}[v]      # 가르마
    u=x/np.maximum(w,1)
    hem=163+1.6*np.cos(u*3)-3.4*abs((u*5.5+.3*np.sin(u*7)+.5)%1*2-1)**1.5
    lane=(x-part*np.clip(1-k*1.6,0,1))/(np.maximum(w,1)*(.16+.84*np.clip(k*1.25,0,1)**.5))   # 정수리에서 퍼지는 결
    wave=lambda f,ph:np.sin(lane*f+ph+1.1*k)
    h=(.5*wave(17,0)+.35*wave(29,1.3)+.4*wave(7,2))*soft(.02,.24,k)
    def tone(h,light=1):
        a=np.broadcast_to(PLAIN[1],(N,N,3)).astype(float);a=mix(a,PLAIN[0],(-.22-h)*5);a=mix(a,PLAIN[2],(h-.45)*5*light)
        a=mix(a,PLAIN[0],soft(.62,1,u)*.55+soft(.80,1,k)*.35)
        ring=.27+.05*np.cos(lane*1.7)+.022*np.sin(lane*37);r=np.clip(1-abs(k-ring)/(.035+.022*np.sin(lane*23+1)),0,1)
        a=mix(a,PLAIN[2],r*3*(abs(u)<.86)*light);return mix(a,PLAIN[3],(r-.45)*4*(abs(u)<.72)*(h>.0)*light)
    whole=(abs(x)<w)&(y>top)&(y<hem)
    if layer=='back':
        c.body(p,True,True)
        # 옆모습은 앞머리 아래로 조금 들어가 이음매가 벌어지지 않는다
        c.paint(whole,tone(h),clip=np.interp(y,[top,60,100,150,168],[24,20,10,4,4])-x if v=='right' else None);return
    seam=x-np.interp(y,[top,50,80,125,150,168],[10,4,-5,-9,-8,-5])-1.5*np.sin(y*.09) if v=='right' else None
    xl,xr={'front':(-45,45),'front-right':(-27,52),'right':(13,99)}[v];mid=(xl+xr)/2;half=(xr-xl)/2
    if v=='right':mid,half=62,50
    face=y>66+58*np.clip(abs((x-mid)/half),0,1.2)**4.5                    # 얼굴이 보이는 구멍
    curl=11*soft(134,164,y);face&=(x-mid<half-3*soft(84,118,y)-curl)&(mid-x<half-3*soft(84,118,y)-curl*(1 if v!='right' else -.5))
    c.body(p,True,True)
    c.paint(whole&~face,tone(h),clip=seam)
    # 이마가 비치는 앞머리
    G=[(-.98,30,4.2),(-.82,21,3.4),(-.68,29,3.8),(-.50,17,2.6),(-.36,26,3.4),(-.20,34,3.0),(-.05,20,2.4),(.10,31,3.6),(.24,16,2.2),(.38,27,3.2),(.54,33,3.0),(.68,19,3.0),(.83,28,3.8),(.98,31,4.2)]
    a,b={'front':(-41,41),'front-right':(-24,49),'right':(17,62)}[v];n=len(G)
    if v=='right':G=[(q*2-1 if q>=0 else -1,L,w) for q,L,w in G[6:]]
    shade=lambda q:tuple(int(z) for z in q);edge=np.interp(80,c.y[:,0],w[:,0])
    for z in(0,1):
        for i,(q,L,wd) in enumerate(G):
            if i%2==z:continue
            X=(a+b)/2+(b-a)/2*q;X=min(X,edge);X0=part+(X-part)*(.80 if v!='right' else .93);tip=X+(1.2+L*.06)*(1 if q>.1 else -1)*(v!='right')
            c.lock([(cx+X0*.9,54),(cx+X0+(X-X0)*.6,74),(cx+tip,70+L)],wd,shade(PLAIN[1] if z else PLAIN[0]*.45+PLAIN[1]*.55),.7,shade(PLAIN[0]*.6))
            c.lock([(cx+X0*.9-1,54),(cx+X0+(X-X0)*.55-wd*.25,72),(cx+tip-.6,62+L*.8)],.8,shade(PLAIN[2]))
    m=whole&(y<61+3*np.sin(lane*14))&(seam>1 if v=='right' else True)&~((x>w-1));rgb=tone(h);blend=np.clip((61+3*np.sin(lane*14)-y)/6,0,1)*m   # 앞머리 뿌리를 정수리와 잇는다
    base=np.asarray(c.im).astype(float);base[...,:3]=mix(base[...,:3],0,np.zeros((N,N)))+(rgb-base[...,:3])*blend[...,None];c.im=Image.fromarray(base.clip(0,255).astype('uint8'),'RGBA')

# ---- 롱 스커트 ----
def skirt(c,p):
    v=p['view'];wide=M.VIEW[v][1];cx=p['hip'][0];x,y=c.x-cx,c.y;c.body(p,low=180)
    a=17.6*wide+.4;b={'front':34.5,'back':34.5,'right':28.5}.get(v,31.5);T,B=195.5,226.5;k=(y-T)/(B-T)
    w=a+(b-a)*np.clip(k,0,1.1)**.85;u=x/w;seed={'front':0,'front-right':1.1,'right':2.4,'back-right':3.3,'back':4.2}[v]
    ang=np.arcsin(np.clip(u,-1,1));f=ang*9+seed+.5*np.sin(ang*4+seed);fold=np.cos(f)
    hem=B+1.5*fold-2.2*u*u
    m=(abs(u)<1)&(k>-.02)&(y<hem);h=fold*(.35+.65*np.clip(k*1.4,0,1))
    a3=np.broadcast_to(PLAIN[1],(N,N,3)).astype(float);a3=mix(a3,PLAIN[2],(h-.38)*4);a3=mix(a3,PLAIN[3],(h-.86)*7*(u<.45)*soft(.1,.5,k)*(k<.93));a3=mix(a3,PLAIN[0],(-.42-h)*4)
    a3=mix(a3,PLAIN[0],soft(.55,1.05,u)*.55);a3=mix(a3,PLAIN[0],(.55-abs(y-(hem-2.4))*3.2)*1.2)
    c.paint(m,a3)
    fr=ang*15+seed;t2=190.6+1.1*np.cos(fr)*np.clip((1-abs(u))*6,0,1);aw=a+1.3-.9*np.clip(1-abs(y-196)/3,0,1)        # 허리 주름과 밴드
    m=(abs(x)<aw)&(y>t2)&(y<199.2);r=np.cos(fr+.6)
    a3=np.broadcast_to(PLAIN[1],(N,N,3)).astype(float);a3=mix(a3,PLAIN[2],(r-.3)*3);a3=mix(a3,PLAIN[0],(-.45-r)*4);a3=mix(a3,PLAIN[0],(.55-abs(y-194.8)*2.6)*1.5);a3=mix(a3,PLAIN[0],soft(.6,1.05,x/aw)*.5)
    c.paint(m,a3,.8)
def ell(x,y,a,b,n=20):t=np.linspace(0,2*np.pi,n,endpoint=False);return np.c_[x+a*np.cos(t),y+b*np.sin(t)]

# ---- 백팩 ----
def band(c,pts,r=1.9):
    """어깨끈. 폭이 일정한 띠"""
    P=spline(pts,10);d=ImageDraw.Draw(c.im);q=c.at(P)
    for w,col in((2*r+2.2,LINE),(2*r,tuple(int(z) for z in PLAIN[1])),(r*.5,tuple(int(z) for z in PLAIN[3]))):d.line(q,col,round(w*c.k),'curve')
def pouch(c,cx,sq,view):
    """아래가 조금 넓은 가방. 옆모습은 등에 닿는 오른쪽이 곧다."""
    side=view=='right';x,y=c.x-cx,c.y;top,low=166,208.5;h=(y-top)/(low-top)
    w=(14.5+7*soft(0,.75,h))*sq;w=np.where((x>0)&side,w*.66,w);ex=3.2
    q=(abs(x/w)**ex+abs(np.clip(h*2-1,-2,2))**ex)**(1/ex);u=x/w
    a=np.broadcast_to(PLAIN[1],(N,N,3)).astype(float);a=mix(a,PLAIN[2],(.62-np.hypot(u+.35,h-.34))*4);a=mix(a,PLAIN[0],(np.hypot(u+.25,(h-.40)*1.5)-1.02)*4)
    c.paint(q<1,a)
def backpack(c,p):
    v=p['view'];X=128
    if v in('front','front-right'):
        if v=='front':pouch(c,X,.98,v)
        else:
            band(c,[(X-12,171),(X-13,163),(X-7,165)]);pouch(c,X-13,.86,v)
        c.body(p)
        S=[[(X-12,162),(X-14.4,172),(X-15.6,181),(X-20.5,190.5)],[(X+12,162),(X+14.4,172),(X+15.6,181),(X+20.5,190.5)]] if v=='front' else [[(X-8,162),(X-8.6,172),(X-10.5,182),(X-16,190.5)],[(X+11,162),(X+13.2,172),(X+13.6,181),(X+16.4,189)]]
        for s in S:band(c,s)
    elif v=='right':
        c.body(p);band(c,[(X-17,170),(X-20,161.5),(X-25,163),(X-24,170)]);band(c,[(X-15,171),(X-8,162.5),(X+1,162),(X+9.5,169),(X+11,180),(X+3,191),(X-13,198)]);pouch(c,X-24.5,.62,v)
    else:
        c.body(p);o=0 if v=='back' else -7;f=1 if v=='back' else .92
        for q in(-1,1):band(c,[(X+q*12*f,162),(X+o*.6+q*10*f,166),(X+o+q*8*f,171)]);band(c,[(X+q*20*f,189),(X+o*.5+q*20*f,194),(X+o+q*17*f,199)])
        band(c,[(X+o-5,170),(X+o-3.5,163.4),(X+o+3.5,163.4),(X+o+5,170)]);pouch(c,X+o,.98*(1 if v=='back' else .95),v)

DRAW={'hair-bob':bob,'skirt-long':skirt,'backpack':backpack}
# 칸마다 그리는 (방향 번호, 겹). 겹을 나누지 않는 종류는 다섯 방향이다.
CELLS={'hair-bob':[(0,'front'),(1,'front'),(2,'front'),(2,'back'),(3,'back'),(4,'back')]}
def garment(name,skin,i,*layer,bare=False):
    c=Cell(name,skin,bare);DRAW[name](c,M.rigged('standing',i),*layer);return c.im
def cell(job):
    name,skin,i=job;out=Image.new('RGBA',(N,N),(255,0,255,255));q=CELLS.get(name,[(n,) for n in range(5)])
    if i<len(q):out.alpha_composite(garment(name,skin,*q[i]))
    return out.convert('RGB').resize((512,512),Image.LANCZOS)

if __name__=='__main__':
    pages=[(n,k) for n in sys.argv[1:] or DRAW for k in('green','blue')]
    with Pool(4) as pool:cells=pool.map(cell,[(n,k,i) for n,k in pages for i in range(6)],1)
    for j,(n,k) in enumerate(pages):
        page=Image.new('RGB',(1536,1024))
        for i,im in enumerate(cells[j*6:j*6+6]):page.paste(im,(i%3*512,i//3*512))
        page.save(ART/f'template/type-{n}-{k}.png',optimize=True)
