"""하의를 덧그릴 자세 밑그림. 다리가 크게 움직이므로 상의와 다른 24자세를 쓰고, 하체만 두 배로 담는다.

python tools/hd-wear/bottoms.py [bare|denim] → art/player/template/legs-<이름>-1~2.png
한 장은 1536×1024px, 4칸×3줄. 그림 4px이 몸 좌표 1칸이고(상의 밑그림의 두 배), 배경은 #FF00FF.
"""
import copy
import functools
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageFilter

import painted
import poses as M
from poses import A, ART, BODY, C, H, K, LINE, SKIN, V, W, curve, grid, mix, seg, tone, tube

CELL=(384,341)
# painted.py가 만드는 장면 가운데 다리 모양이 고르게 다른 24개
POSES=[(n,0) for n in('stand-front','stand-front-right','stand-right','stand-back-right','stand-back')]
POSES+=[('sweep-start',15)]+[('walk',i) for i in range(0,24,2)]
POSES+=[('dance',10),('dance',18),('dance',45),('dance',30),('battle',13),('battle',6)]
JOBS={(n,i):p for n,i,p,*_ in painted.jobs()}
KEYS=[JOBS[k] for k in POSES]
DENIM=(V(82,112,170),V(47,74,132),V(28,44,86));THREAD=V(222,160,92)

def bow(s,o):
    return (s['kn']*.45+(s['hip']+s['foot'])*.275) if s['kn'] is not None else (s['hip']+s['foot'])/2+V(o*np.clip((26-(s['foot'][1]-s['hip'][1]))/9,0,1.3),0)
def path(p,n):
    """바지통이 지나는 곡선. 몸의 다리와 같은 곡선이다."""
    s=p[n];toe=M.TOE[p['view']];an=s['foot']+V(toe-2.5 if toe else 0,-5);k=bow(s,-3.5 if n=='near' else 3.5)
    return curve((s['hip'],k*2-(s['hip']+an)/2,an))
def corner(p):
    """칸의 왼쪽 위에 오는 몸 좌표"""
    x=[p[n][j][0] for n in('near','far') for j in('hip','foot')];y=max(p[n]['foot'][1] for n in('near','far'))
    return V(round((min(x)+max(x))/2)-48,round(max(y,p['hip'][1]+24))+13-85)

Y0=150                                                                    # 하체가 있는 곳만 계산한다
YY,XX=np.mgrid[Y0*K:H*K,0:W*K];XX=(XX+.5)/K;YY=(YY+.5)/K;BOX=(Y0*K,H*K,0,W*K)
def field(P,R):
    """곡선 P를 따라 폭 R인 관까지의 거리. sd, t(0~1), u(-1~1)"""
    best=np.full(XX.shape,1e9);T=np.zeros(XX.shape);G=np.zeros(XX.shape);n=len(P)
    for i in range(n-1):
        a,d=P[i],P[i+1]-P[i];L=d@d+1e-9;q=np.clip(((XX-a[0])*d[0]+(YY-a[1])*d[1])/L,0,1);x=XX-a[0]-q*d[0];y=YY-a[1]-q*d[1];D=np.hypot(x,y);k=D<best
        best=np.where(k,D,best);T=np.where(k,(i+q)/(n-1),T);G=np.where(k,np.sign(d[0]*y-d[1]*x),G)
    r=np.interp(T,np.linspace(0,1,n),R);return best-r,T,G*best/r
def smin(a,b,k):h=np.clip(k-abs(a-b),0,None)/k;return np.minimum(a,b)-h*h*k/4
def denim(c,p):
    """진청 와이드 팬츠. 허리에서 두 다리까지 끊기지 않는 한 벌로 그린다."""
    v=p['view'];side=v=='right';back='back' in v;hip,neck=p['hip'],p['neck']
    ax=(neck-hip)/np.hypot(*(neck-hip));n=V(-ax[1],ax[0]);wide=M.VIEW[v][1]*p['sq']
    seat=(p['near']['hip']+p['far']['hip'])/2;top=hip+ax*8.5;base=seat-ax*3
    U=(XX-top[0])*n[0]+(YY-top[1])*n[1];Z=-((XX-top[0])*ax[0]+(YY-top[1])*ax[1])      # 허리에서 옆으로, 아래로
    half=17.4*wide;long=np.hypot(*(top-base))+3
    pelvis=np.maximum(abs(U)-half+np.clip(Z-5,0,14)*(.42 if side else .12),Z-long)
    leg={}
    for k in('far','near'):
        P=path(p,k);sd,T,u=field(P,seg((12.6,12.8,12.9,12.9),(0,.3,.7,1))*(1.06 if side else .97 if wide<1.1 else 1.02))
        d=P[-1]-P[-4];d=d/np.hypot(*d)+V(0,2.2);d/=np.hypot(*d);end=P[-1]+d*.8
        leg[k]=(np.maximum(sd,(XX-end[0])*d[0]+(YY-end[1])*d[1]),T,u,(XX-end[0])*d[0]+(YY-end[1])*d[1])
    turn={'front':0,'front-right':.26,'right':9,'back-right':-.24,'back':0}[v];mid=0 if side else turn
    waist=-Z                                                              # 허리선 위는 잘라 낸다
    def paint(k,col):
        sd,T,u,e=leg[k];sg=np.sign((path(p,k)[0]-seat)@n)
        mine=pelvis if side else np.maximum(pelvis,-sg*(U-mid*half)-.6)
        s=np.maximum(np.maximum(smin(sd,mine,14),waist),np.where(e>-6,e,-9))
        if not side:s=np.maximum(s,-sg*(U-mid*half)-.6-np.clip(Z-9,0,99)*.45)   # 가운데 솔기를 넘지 않게
        on=np.clip((pelvis-sd+3)/6,0,1)      # 1이면 다리, 0이면 엉덩이
        depth=np.clip(-s,0,8);b=np.broadcast_to(col[1],XX.shape+(3,))
        right=np.clip((np.roll(s,-10,1)-s)*.4+.0,-1,1)                     # 오른쪽 가장자리로 갈수록 +
        b=mix(b,col[2],np.clip((3.6-depth)/1.6,0,1)*np.clip(right*3,0,1));b=mix(b,col[0],np.clip((2.6-depth)/1.4,0,1)*np.clip(-right*3,0,1)*.7)
        b=mix(b,col[0],(.36-np.hypot((T-.46)*1.2,(u+.05)*.62))*7*.8*on)
        for z,a in((.70,.10),(.84,-.08)):b=mix(b,col[2],(.018-abs(T-z-a*u))*70*np.clip((abs(u)-.2)*3,0,1)*.75)
        b=mix(b,col[2],(.32-abs(e+3.2))*2.2)                                 # 밑단 박음질
        if side:b=mix(b,col[2],(.05-abs(u))*22*on*.8)
        return s,b
    shape={}
    dark=tuple(q*.80 for q in DENIM)
    for k,col in(('far',dark if side else DENIM),('near',DENIM)):
        s,b=paint(k,col);shape[k]=s;c.put(BOX,A(s-1.15),LINE);c.put(BOX,A(s),b)
    whole=np.minimum(np.minimum(shape['far'],shape['near']),np.maximum(np.maximum(pelvis,waist),Z-13))
    if not side:                                                          # 가랑이 위의 외곽선을 덮는다
        m=np.clip((13.5-Z)*.5,0,1)*A(np.maximum(whole,abs(U-mid*half)-5)+1.2);c.put(BOX,m*A(waist+.6),np.broadcast_to(DENIM[1],XX.shape+(3,)))
    inside=A(whole+.8);band=4.2
    line=lambda d,w,col,a=1:c.put(BOX,np.clip((w-abs(d))*K*.6+.5,0,1)*inside*a,np.broadcast_to(col,XX.shape+(3,)))
    line(Z-band,.45,DENIM[2]);under=np.clip((Z-band)*3,0,1)
    if not side:
        line(U-(mid if back else turn)*half,.5,DENIM[2],under*np.clip((11-Z)*2,0,1))        # 가운데 솔기
        if not back:
            d=np.where(Z<11,U-turn*half-2.9,np.hypot(U-turn*half,(Z-11))-2.9);line(d,.36,THREAD,under*(U>turn*half)*(Z<14))
            for q in(-1,1):line(np.hypot(U-q*half*(1.0)-turn*3,(Z-band))-8.2*(1-.35*(turn*q>0)),.36,THREAD,under*(abs(U)<half+.2))
            line(np.hypot(U-turn*half,Z-band/2),1.15,V(214,206,190))
        else:
            for q in((-.47,.47) if v=='back' else(-.62,.22)):
                x=abs(U-q*half);line(np.maximum(x-4.4,np.maximum(8.2-Z,Z-15.2+x*.22)),.36,THREAD)
    else:
        line(U-1,.45,DENIM[2],under*np.clip((11-Z),0,1))
        line(np.hypot(U-half,(Z-band))-9.5,.36,THREAD,under*(U<half));x=abs(U+half*.52);line(np.maximum(x-3.9,np.maximum(8.0-Z,Z-14.6+x*.22)),.36,THREAD)
    for q in((-.62,.62) if not side else(-.30,.55)):
        g=U-(q+turn*(not side)*.5)*half;c.put(BOX,np.clip((1.25-abs(g))*K*.6+.5,0,1)*inside*(Z<band+.6),np.broadcast_to(DENIM[2],XX.shape+(3,)));c.put(BOX,np.clip((.75-abs(g))*K*.6+.5,0,1)*inside*(Z<band+.2)*(Z>.4),np.broadcast_to(DENIM[0],XX.shape+(3,)))

def body(c,p):
    """머리와 팔이 없는 초록 하체"""
    for n in('far','near'):
        s=p[n];M.leg(c,s['hip'],bow(s,-3.5 if n=='near' else 3.5),s['foot'],n=='far',False,s['a'],M.TOE[p['view']])
    M.torso(c,p['hip'],p['neck'],p['bend'],V(0,0),False,p['sq']*M.VIEW[p['view']][1],0,None,False,p['view']=='right')
    c.a[:int((p['hip'][1]-26)*K)]=0                                        # 가슴 위는 비운다
WEAR={'bare':None,'denim':denim}
def draw(job):
    i,name,*clear=job;p=KEYS[i] if isinstance(i,int) else i;c=C()
    if not clear:body(c,p)
    if WEAR[name]:WEAR[name](c,p)
    if clear:                                                             # 옷만: 투명 512px
        al=np.clip(c.a[...,3:],0,1);q=np.dstack([c.a[...,:3]*al,al*255]).reshape(512,2,512,2,4).mean((1,3));q[...,:3]/=np.maximum(q[...,3:]/255,1e-3)
        return Image.fromarray(q.clip(0,255).round().astype('uint8'),'RGBA')
    bg=np.empty((H*K,W*K,3));bg[:]=V(255,0,255);al=np.clip(c.a[...,3:],0,1);page=Image.fromarray((c.a[...,:3]*al+bg*(1-al)).clip(0,255).round().astype('uint8'))
    x,y=(corner(p)*K).astype(int);out=Image.new('RGB',CELL,(255,0,255));out.paste(page.crop((x,y,x+CELL[0],y+CELL[1])));return out

def points(p):
    """휘어 이을 때 잡는 점. 허리와 두 다리의 가운데·양옆"""
    hip,neck=p['hip'],p['neck'];ax=(neck-hip)/np.hypot(*(neck-hip));n=V(-ax[1],ax[0]);w=M.VIEW[p['view']][1]*p['sq']
    top=hip+ax*8.5;o=[top,top+n*18*w,top-n*18*w,hip-ax*2]
    for k in('near','far'):
        P=path(p,k)
        for i in(9,17,25):
            d=P[min(25,i+1)]-P[i-1];d=d/np.hypot(*d);m=V(-d[1],d[0]);o+=[P[i],P[i]+m*12,P[i]-m*12]
    return np.array(o)*2
def nearest(p):
    """바지통의 자리와 방향이 가장 가까운 밑그림 번호"""
    a=points(p);a=a-a[:1];v=[]
    for q in KEYS:
        b=points(q);v.append(((a-b+b[:1])**2).sum() if q['view']==p['view'] else 1e12)
    return int(np.argmin(v))
def legs(p,q,c=3.0):
    """다리를 원본 자세에서 너무 멀리 끌지 않는다. 무릎과 발 모두 최대 c칸."""
    o=copy.deepcopy(p);h=lambda z:(z['near']['hip']+z['far']['hip'])/2;r=h(p)-h(q)
    lim=lambda a,b:b+r+(a-b-r)*(np.tanh(np.hypot(*(a-b-r))/c)*c/max(np.hypot(*(a-b-r)),1e-6))
    for k in('near','far'):
        g=-3.5 if k=='near' else 3.5;o[k]['hip']=lim(p[k]['hip'],q[k]['hip']);o[k]['foot']=lim(p[k]['foot'],q[k]['foot'])
        m=lim(bow(p[k],g),bow(q[k],g));o[k]['kn']=(m-(o[k]['hip']+o[k]['foot'])*.275)/.45
    return o

THIN={1:7}                                                               # 1번 장은 외곽선이 두꺼워 바깥을 3px 깎는다
TINT={2:(1,10,11)}                                                       # 2번 장의 청색을 1번 장에 맞춘다
def gather(folder):
    """받은 바지 그림을 상의와 같은 512px 칸에 옮긴다. 아직 받지 않은 자세는 None"""
    out=[None]*24
    for s in range(2):
        path=next(iter(sorted(folder.glob(f'source-{s+1}.*'))),None)
        if not path:continue
        page=M.clear(path).astype(float)/255
        if s+1 in TINT:page[...,:3]+=np.array(TINT[s+1])/255*(np.clip((page[...,2]-page[...,0]-.06)/.12,0,1)*np.clip(page[...,2]/.45,0,1.6))[...,None]
        page=M.tidy(page);al=page[...,3]
        f=lambda m,*fs:np.asarray(functools.reduce(lambda im,q:im.filter(q),fs,Image.fromarray((m*255).astype('uint8')))).astype(float)/255
        if s+1 in THIN:al=np.minimum(al,f(al>.5,ImageFilter.MinFilter(THIN[s+1]),ImageFilter.GaussianBlur(1)))
        page[...,3]=al;page[...,:3]*=al[...,None]
        for i in range(12):
            p=KEYS[s*12+i];x,y=(corner(p)*K).astype(int);big=np.zeros((1364+y,1024+384,4));y0,x0=i//4*341,i%4*384
            big[y:y+341,x:x+384]=page[y0:y0+341,x0:x0+384];out[s*12+i]=big[:1024,:1024].reshape(512,2,512,2,4).mean((1,3))
    return out

if __name__=='__main__':
    names=sys.argv[1:] or ['bare','denim']
    with Pool(4) as pool:
        for name in names:
            cells=pool.map(draw,[(i,name) for i in range(24)],1)
            for s in range(2):
                page=Image.new('RGB',(1536,1024),(255,0,255))
                for i,cell in enumerate(cells[s*12:s*12+12]):page.paste(cell,(i%4*CELL[0],i//4*CELL[1]))
                page.save(ART/f'template/legs-{name}-{s+1}.png',optimize=True)
