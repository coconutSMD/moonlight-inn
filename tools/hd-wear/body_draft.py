"""새 체형 시안(메이플처럼 넓고 낮은 얼굴, 작고 통통한 몸): python tools/hd-wear/body_draft.py <저장할 그림>

몸·얼굴은 256칸에 도트로 바로 그린다. 옷과 머리는 지금 큰 그림을 새 비율로 옮겨 입힌 시험용이다. 아직 게임에는 연결하지 않았다.
"""
import sys
from pathlib import Path
import numpy as np,pixel as px
from PIL import Image
FONT=next(iter(Path('/usr/share/fonts').rglob('wqy-zenhei.ttc')),None)
ROOT=Path(__file__).resolve().parents[2];R=str(ROOT/'art/player/hd2/render')+'/';N=256
op=lambda p:Image.open(R+p+'.webp').convert('RGBA')
Y,X=np.mgrid[:N,:N]+.5
PAL={n:px.palette(n) for n in px.KIND}
CH=dict(ink=(38,28,38),t=[(52,46,56),(66,60,70),(80,74,84),(100,93,104)],blush=[(120,74,88),(150,84,98)],lash=(20,14,24),lid=(120,80,96),mouth=(196,110,116))
PO=dict(ink=(92,52,62),t=[(226,184,186),(246,214,210),(255,236,230),(255,250,246)],blush=[(255,206,202),(252,176,178)],lash=(48,30,40),lid=(238,176,180),mouth=(212,96,104))
def blank():return np.zeros((N,N,4),'uint8')
def put(a,m,c):a[m]=(*[int(v) for v in c],255)
def over(a,b):
    m=b[...,3]>0;a[m]=b[m]
def head(o,sk,ear=True):
    a=blank();cx,cy,rx,ry=o['h']
    def sd(x,y,g=0):
        u=(x-cx)/rx;v=(y-cy)/ry;u=u/np.where(v>0,1-.10*v**2,1-.05*v**2);p=np.where(v>0,2.5,2.25)   # 아래 볼은 통통하고 턱은 낮고 둥글게
        return ((abs(u)**p+abs(v)**p)**(1/p)-1)*min(rx,ry)
    for s in(-1,1) if ear else ():
        ex,ey=cx+s*rx*.97,cy+ry*.30;e=np.hypot((X-ex)/9,(Y-ey)/11);put(a,e<1.1,sk['ink']);put(a,e<.98,sk['t'][2]);put(a,np.hypot((X-ex+s)/4.5,(Y-ey)/6)<1,sk['t'][0])
    d=sd(X,Y);put(a,d<0,sk['ink']);f=d<-1.35
    put(a,f,sk['t'][2]);put(a,f&(sd(X+3,Y+4)>-3.5),sk['t'][1]);put(a,f&(sd(X+3.5,Y+5.5)>-1),sk['t'][0]);put(a,f&(sd(X-3.5,Y-5)>-2.2)&(Y<cy)&(X<cx),sk['t'][3]);return a
IR=[(58,60,104),(84,96,150),(118,142,196),(168,196,232)]
def face(o,sk,iris=IR):
    a=blank();cx,cy,rx,ry=o['h'];ey=round(cy+ry*.30);c=cx+rx*.10
    for s,w in((-1,.94),(1,.90)):
        ex=c+s*rx*.40;W,H=rx*.175*w,ry*.235
        b=np.hypot((X-ex-s*3)/(W*1.35),(Y-ey-H*1.32)/(H*.62));put(a,b<1,sk['blush'][0]);put(a,b<.62,sk['blush'][1])
        u=(X-ex)/W;v=(Y-ey)/H;q=(abs(u)**2.4+abs(v)**2.4)
        put(a,(abs(u)**2.2+abs(v+.12)**2.2<1.42)&(v<-.35),sk['lid'])                    # 눈두덩
        white=(q<1);put(a,white,(250,248,252));put(a,white&(v<-.45),(206,204,224))
        i=((u-.06)/.74)**2+((v-.02)/.98)**2<1
        for k,(lo,hi) in enumerate(((-1.2,-.28),(-.28,.16),(.16,.56),(.56,1.2))):put(a,white&i&(v>=lo)&(v<hi),iris[k])
        put(a,white&(((u-.06)/.32)**2+((v+.05)/.40)**2<1),tuple(int(t*.45) for t in iris[0]))
        lash=(v<-.50+.30*abs(u)**2)&(abs(u)**2.2+abs(v+.10)**2.2<1.30)&((abs(u)/1.02)**2.4+(abs(v-.30)/1.02)**2.4>1.0);put(a,lash,sk['lash'])
        for dx,dy in((0,0),(1,-1),(2,-2),(0,-1),(1,0)):                                    # 바깥 속눈썹
            x,y=int(ex+s*(W+dx)),int(ey-H*.42+dy);a[y,x]=(*sk['lash'],255)
        put(a,white&(np.hypot((u+.26)/.26,(v+.36)/.27)<1),(255,255,255));put(a,white&(np.hypot((u-.40)/.14,(v-.46)/.15)<1),(255,255,255))
        lo=(q>=1)&(q<1.28)&(v>.55)&(abs(u)<.62);put(a,lo,sk['lid'])
    m=(abs(X-c)<2.6)&(abs(Y-(cy+ry*.72))<1.1);put(a,m,sk['mouth']);return a
def warp(im,src,dst):
    """원본의 상자 src(x0,y0,x1,y1)를 dst로 옮긴다(256칸 좌표)"""
    k=im.width/N;M=1024;q=M/N;sx=(src[2]-src[0])/(dst[2]-dst[0]);sy=(src[3]-src[1])/(dst[3]-dst[1])
    return im.transform((M,M),Image.AFFINE,(sx*k/q,0,(src[0]-dst[0]*sx)*k,0,sy*k/q,(src[1]-dst[1]*sy)*k),Image.BICUBIC)
OLD=(128,97,64,62)                                                                     # 지금 머리 중심과 반지름
def cap(p,q,r0,r1):
    d=np.array(q,float)-p;t=np.clip(((X-p[0])*d[0]+(Y-p[1])*d[1])/(d@d),0,1);return np.hypot(X-p[0]-t*d[0],Y-p[1]-t*d[1])-(r0+(r1-r0)*t)
def elli(x,y,a,b):return (np.hypot((X-x)/a,(Y-y)/b)-1)*min(a,b)
def body(o,sk):
    a=blank();cx,cy,rx,ry=o['h'];cx=128;by=o['b'][1];f=lambda y:240-(240-y)*by          # 옛 몸의 높이를 새 몸 높이로
    kx=o['b'][0]/1.25;sh=f(166);hip=f(204);wr=f(201)
    leg=[];foot=[]
    for s in(-1,1):
        leg.append(cap((cx+s*9.5*kx,hip),(cx+s*11*kx,231),10.5*kx,7.6*kx));foot.append(np.where(Y>238.5,9,elli(cx+s*13*kx,234.5,12.5*kx,7.2)))
    k=np.clip((Y-sh)/(hip-sh),-.3,1);w=(17.5+1.5*np.sin(k*3.1)*-1+4.5*k**2)*kx
    tor=np.maximum(abs(X-cx)-w,np.maximum(sh-16*by-Y,Y-hip-5));tor=np.minimum(tor,elli(cx,hip-1,22*kx,11))
    arm=[np.minimum(cap((cx+s*17*kx,sh+1),(cx+s*36*kx,wr-6),8.5*kx,7*kx),elli(cx+s*38*kx,wr-1,9*kx,9)) for s in(-1,1)]
    base=[np.minimum(l,t) for l,t in zip(leg,foot)]
    for s,d in zip((-1,1),base):
        put(a,d<0,sk['ink']);m=d<-1.3;put(a,m,sk['t'][2]);x=(X-cx)*s
        put(a,m&(d>-4.2)&(X>cx+s*11*kx),sk['t'][1]);put(a,m&(Y>237),sk['t'][1]);put(a,m&(Y<hip+13),sk['t'][1])
    put(a,(tor<0),sk['ink']);m=tor<-1.3;put(a,m|((np.minimum(*leg)<-1.3)&(tor<0)&(Y>hip-2)),sk['t'][2]);put(a,m&(tor>-5)&(X>cx),sk['t'][1]);put(a,m&(Y<sh+3),sk['t'][1])
    crotch=(abs(X-cx)<1)&(Y>hip+5)&(Y<hip+13);put(a,crotch,sk['ink'])
    for s,d in zip((-1,1),arm):
        line=(d<0)&(d>=-1.3)&((tor>-.5)|((Y>sh+15)&((X-cx)*s<30*kx)));put(a,line,sk['ink']);m=d<-1.3
        put(a,(d<0)&~line,sk['t'][2]);put(a,m,sk['t'][2]);put(a,m&(d>-4)&(X>cx+s*32*kx)&(Y>sh+6),sk['t'][1]);put(a,m&(Y>wr+5),sk['t'][1])
        th=np.hypot(X-(cx+s*34*kx),Y-(wr-4));put(a,(abs(th-3.4)<.55)&((X-cx)*s>34*kx-1)&(Y>wr-3),sk['t'][0])
    return a
DYE=dict(ash=[(112,84,96),(142,114,118),(172,146,140),(200,176,162),(222,202,184),(240,226,208),(255,248,234)],pink=[(118,66,92),(158,96,122),(196,132,154),(222,164,180),(240,192,202),(250,216,220),(255,240,240)])
def figure(o,sk,wear=True,eyes=True,hair=None,v='front',iris=IR):
    r=blank();cx,cy,rx,ry=o['h'];bx,by=o['b'];neck=240-84*by;box=(64,156,192,240);to=(128-64*bx,neck,128+64*bx,240)
    hs=(OLD[0]-OLD[2],OLD[1]-OLD[3],OLD[0]+OLD[2],OLD[1]+OLD[3]);ht=(cx-rx*1.03,cy-ry*1.02,cx+rx*1.03,cy+ry*1.02);n='s-024-black-bob'
    def H(f):
        px.KIND[n]['ink']=(16,14,30);a=np.asarray(px.dots(warp(op(f),hs,ht),n,PAL[n]))
        if hair=='black':return a
        out=blank();put(out,a[...,3]>0,tuple(int(c*.62) for c in DYE[hair][0]))
        for p,c in zip(PAL[n].astype(int),DYE[hair]):put(out,(abs(a[...,:3].astype(int)-p).sum(-1)<3)&(a[...,3]>0),c)
        return out
    if hair:over(r,H(n+'/behind-'+v))
    over(r,body(o,sk))
    if wear:
        for g in('s-012-wide-denim','s-025-plum-knit'):
            c=px.dots(warp(op(g+'/stand-'+v),box,to),g,PAL[g])
            if 'knit' in g:
                q=np.asarray(c).copy();x,y=round(128+8*bx),round(240-59*by);q[y-6:y+7,x-13:x-6]=q[y+7:y+20,x-13:x-6];c=Image.fromarray(q)
                c=px.letter(c,round(128+8*bx),round(240-59*by),PAL[g])
            over(r,np.asarray(c))
    over(r,head(o,sk,not hair))
    if eyes:over(r,face({**o,'h':(cx-rx*.10,cy,rx,ry)},sk,iris))
    if hair:over(r,H(n+'/stand-'+v))
    return Image.fromarray(r)
OPT=dict(A=dict(h=(128,95,74,58),b=(1.20,1.06)),B=dict(h=(128,89,69,53),b=(1.25,1.18)),C=dict(h=(128,82,62,48),b=(1.24,1.33)))
BR=[(92,54,48),(140,88,66),(184,128,92),(226,184,140)]
if __name__=='__main__':
    from PIL import ImageDraw,ImageFont
    BG=(236,230,220,255);F=lambda s:ImageFont.truetype(str(FONT),s) if FONT else ImageFont.load_default(s);o=Image.new('RGBA',(5*440+170,4*500+20),BG);g=ImageDraw.Draw(o)
    def old(ns,eyes=0):
        a=Image.new('RGBA',(N,N))
        for n in ns:a.alpha_composite(Image.open(ROOT/f'dev/img/keeper-hd/{n}.webp').convert('RGBA'))
        return a
    H='s-024-black-bob/';now=[old(['s-body/stand-front']),None,old([H+'behind-front','s-body/stand-front','s-012-wide-denim/stand-front','s-025-plum-knit/stand-front',H+'stand-front'])]
    rows=[('지금',now)]+[(k,[figure(OPT[k],sk,w,e,h,iris=i) for sk,w,e,h,i in((CH,0,0,None,IR),(PO,0,1,None,IR),(CH,1,1,'black',IR),(PO,1,1,'black',IR),(PO,1,1,'ash',BR))]) for k in 'ABC']
    for y,(k,ims) in enumerate(rows):
        g.text((85,y*500+270),k,font=F(64),fill=(90,60,50),anchor='mm')
        for x,im in enumerate(ims):
            if im:o.alpha_composite(im.resize((512,512),0).crop((36,0,476,500)),(170+x*440,y*500+10))
    o.convert('RGB').save(sys.argv[1])
