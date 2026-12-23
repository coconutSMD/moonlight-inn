"""받은 옷 그림(24자세)을 차콜 몸에 입혀 움직인다.

자세마다 그려진 그림을 쓰고, 다음 자세로 넘어가기 전 짧은 동안만 옷을 조금 휘게 한다.
몸은 장면마다 새로 그린다. 옷과 몸이 같은 관절을 쓰므로 서로 떨어지지 않는다.
"""
import copy
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import poses as M

HD=M.ART/'hd';V=M.V
KEYS=[]
def key(i):
    q=M.POSES[i][1]
    if isinstance(q,dict):return M.limbs(q)
    return M.limbs(M.sample(M.CL[q[0]],q[1])) if q[0] in M.CL else M.rigged(*q)
KEYS=[key(i) for i in range(24)]

def lerp(a,b,q):
    """두 자세 사이. 방향과 겹침 순서는 a를 따른다."""
    if isinstance(a,dict):return {k:lerp(a[k],b.get(k),q) for k in a}
    if a is None or b is None or isinstance(a,(str,list)):return a
    return a*(1-q)+b*q

CAP=4.5
HOLD={20:.8,4:.8,8:2.}                                                  # 손이 몸을 가로지르는 그림은 거의 휘지 않는다
def ease(p,k):
    """목표 자세 p를 그림 k가 상하지 않는 만큼만 따라가게 줄인다. 다리는 그대로."""
    o=copy.deepcopy(p);s=KEYS[k];r=p['neck']-s['neck']
    def cap(a,b):
        d=a-b-r;L=np.hypot(*d);c=HOLD.get(k,CAP);return b+r+d*(np.tanh(L/c)*c/max(L,1e-6))
    for n in('near','far'):
        for j in('sh','el','ha'):o[n][j]=cap(p[n][j],s[n][j])
    return o

def points(p):
    """옷을 휘게 하는 기준점"""
    hip,neck=p['hip'],p['neck'];ax=(neck-hip)/np.hypot(*(neck-hip));n=V(-ax[1],ax[0]);w=M.VIEW[p['view']][1]*p['sq'];o=[neck,(hip+neck)/2+p['bend']]
    for s in(-1,1):o+=[hip-ax*9+n*20*w*s,hip+ax*14+n*17*w*s,neck-ax*13+n*13*w*s]
    for a in(p['near'],p['far']):
        sh,el,ha=a['sh'],a['el'],a['ha'];b=el-(sh+ha)/2;b=b*min(1,5/(np.hypot(*b)+1e-6));mid=(sh+ha)/2+b;d=ha-sh;d=d/(np.hypot(*d)+1e-6);e=ha-mid;e=e/(np.hypot(*e)+1e-6)
        o+=[sh,mid,ha,mid+V(-d[1],d[0])*9,mid-V(-d[1],d[0])*9,ha+V(-e[1],e[0])*8.5,ha-V(-e[1],e[0])*8.5]
    return np.array(o)*2

def warp(img,src,dst):
    """매끈한 판 스플라인. 결과의 화소를 원래 그림에서 가져온다."""
    if abs(src-dst).max()<.05:return img
    g0=(dst-src)[0];far=np.array([(0,0),(511,0),(0,511),(511,511),(256,0),(256,511),(0,256),(511,256)],float)
    D=np.vstack([dst,far]);T=np.vstack([src,far-g0]);n=len(D);U=lambda r2:r2*np.log(r2+1e-6)
    Q=np.hstack([np.ones((n,1)),D]);A=U(((D[:,None]-D[None])**2).sum(-1))+np.eye(n)*150
    W=np.linalg.solve(np.block([[A,Q],[Q.T,np.zeros((3,3))]]),np.vstack([T-D,np.zeros((3,2))]))
    q=np.stack(np.meshgrid(np.arange(0,516,4),np.arange(0,516,4)),-1).reshape(-1,2).astype(float)
    f=(U(((q[:,None]-D[None])**2).sum(-1))@W[:n]+np.hstack([np.ones((len(q),1)),q])@W[n:]).reshape(129,129,2)
    big=[np.asarray(Image.fromarray(f[...,i].astype('float32')).resize((516,516),Image.BILINEAR))[2:514,2:514] for i in(0,1)]
    yy,xx=np.mgrid[:512,:512];x=np.clip(xx+big[0],0,510.99);y=np.clip(yy+big[1],0,510.99);x0,y0=x.astype(int),y.astype(int);u,v=(x-x0)[...,None],(y-y0)[...,None]
    return img[y0,x0]*(1-u)*(1-v)+img[y0,x0+1]*u*(1-v)+img[y0+1,x0]*(1-u)*v+img[y0+1,x0+1]*u*v

arr=lambda im:np.asarray(im).astype(float)/255
def pre(a):a=a.copy();a[...,:3]*=a[...,3:];return a
over=lambda a,b:a+b*(1-a[...,3:])
def gather(folder):
    """옷 한 벌의 24자세를 읽는다. 손 둘레의 가는 틈은 짙은 선으로 메운다."""
    out=[]
    for s in range(4):
        path=folder/f'source-{s+1}.png';cells=M.cut(path)
        page=np.asarray(Image.open(path).convert('RGB').resize((1536,1024),Image.LANCZOS)).astype(float)
        for i,c in enumerate(cells):
            k=s*6+i;a=M.tidy(np.asarray(c).astype(float)/255);y,x=i//3*512,i%3*512;q=page[y:y+512,x:x+512]
            if k==8:                                                      # 소매 밑으로 잘려 보이는 글자를 지운다
                a=a.copy();y0,y1,x0,x1=375,388,290,332;b=a[y0:y1,x0:x1];dark=np.clip((.80-b[...,1])/.12,0,1)*np.clip((np.arange(y0,y1)-376)/2,0,1)[:,None]
                dark=np.asarray(Image.fromarray((dark*255).astype('uint8')).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(.6)))[...,None]/255.
                dark=dark*np.clip((np.arange(y0,y1)-376)/2,0,1)[:,None,None];b[...,:3]=b[...,:3]*(1-dark)+a[y0+13:y1+13,x0:x1,:3]*dark
            green=np.clip((q[...,1]-np.maximum(q[...,0],q[...,2])-20)/60,0,1)
            body=arr(M.draw((KEYS[k],False,True)))[...,3]
            near=np.asarray(Image.fromarray((a[...,3]>.5).astype('uint8')*255).filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1.5)))/255.
            yy,xx=np.mgrid[:512,:512];hand=np.zeros((512,512))
            for n in('near','far'):
                h=KEYS[k][n];d=h['ha']-h['el'];d=d/(np.hypot(*d)+1e-6);c0=(h['ha']+d*2.6)*2;hand=np.maximum(hand,np.clip(19-np.hypot(xx-c0[0],yy-c0[1]),0,1))
            f=(green*(1-body)*near*hand)[...,None]
            f=np.minimum(f,np.asarray(Image.fromarray(((np.maximum(f[...,0],a[...,3])>.5)*255).astype('uint8')).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(.8)))[...,None]/255.)
            out.append(over(pre(a),np.concatenate([np.broadcast_to(np.array(M.LINE)/255,f.shape[:2]+(3,))*f,f],-1)))
    return out

def front(p):
    """빗자루보다 앞에 오는 곳: 가까운 팔과 두 손"""
    m=np.zeros((512,512));yy,xx=np.mgrid[:512,:512]
    a=p['near'];sh,el,ha=a['sh'],a['el'],a['ha'];b=el-(sh+ha)/2;b=b*min(1,5/(np.hypot(*b)+1e-6));P=M.curve((sh,(sh+ha)/2+b*2,ha))*2
    for q in P:m=np.maximum(m,np.clip(20.5-np.hypot(xx-q[0],yy-q[1]),0,1))
    for h,o in((p['near'],el),(p['far'],p['far']['el'])):
        d=h['ha']-o;d=d/(np.hypot(*d)+1e-6);q=(h['ha']+d*2.6)*2;m=np.maximum(m,np.clip(16-np.hypot(xx-q[0],yy-q[1]),0,1))
    hw=M.VIEW[p['view']][0]*2/p['q']**.6;X,Y=(xx-p['head'][0]*2)/hw,(yy-p['head'][1]*2)/(124*p['q'])
    m=np.maximum(m,np.clip((1.016-(abs(X)**2.35+abs(Y)**2.35)**(1/2.35))*120,0,1))   # 머리
    return m[...,None]

def figure(p,k,broom=None):
    """몸 한 장면. (맞춘 자세, 그림 번호, 몸과 빗자루, 손보다 뒤에 있는 빗자루의 알파)"""
    if isinstance(k,tuple):k=nearest(p,k)
    p=ease(p,k);body=pre(arr(M.draw((p,False,True))))
    if broom is None:return p,k,body,0
    b=pre(arr(broom));m=front(p);return p,k,over(body*m,over(b,body)),b[...,3:]*(1-m)
def drape(p,e):
    """밑단과 허리 둘레를 양옆으로 e칸 넓힌 기준점. 바지 허리가 상의 밖으로 나오지 않게 덮는다."""
    if p['view']=='right':e=e*.4                                         # 옆모습은 몸 폭이 좁아 조금만 넓힌다
    a=points(p);ax=(p['neck']-p['hip'])/np.hypot(*(p['neck']-p['hip']));n=V(-ax[1],ax[0])
    for i,m in((2,-.85),(3,-1),(5,.85),(6,1)):a[i]=a[i]+n*m*e*2
    return a
def parts(art,p,k,broom=None,wide=0):
    """한 장면을 몸(빗자루 포함)과 옷으로 나눠 돌려준다. 512px, 곱해진 알파"""
    p,k,body,hide=figure(p,k,broom);return body,warp(art[k],points(KEYS[k]),drape(p,wide))*(1-hide)
def scene(art,p,k,broom=None):
    body,wear=parts(art,p,k,broom);return over(wear,body)

# 동작: (이름, 되풀이, [(자세, 그림 번호, 빗자루 장면)...]) 초당 30장
def track(marks,n):
    """(시각, 자세) 사이를 부드럽게 잇는다."""
    out=[]
    for i in range(n):
        t=i/n;j=max(a for a,m in enumerate(marks) if m[0]<=t+1e-9);a=marks[j];b=marks[min(j+1,len(marks)-1)]
        q=(t-a[0])/max(b[0]-a[0],1e-6);q=q*q*(3-2*q);out.append(lerp(a[1],b[1],q))
    return out
def nearest(p,ks):
    f=lambda k:sum(np.hypot(*((p[s][j]-p['neck'])-(KEYS[k][s][j]-KEYS[k]['neck'])))**2 for s in('near','far') for j in('el','ha'))
    return min(ks,key=f)
def shift(p,dy=0,sq=0):
    """숨 쉬듯 살짝 눌렀다 펴기"""
    o=copy.deepcopy(p)
    for k,m in(('hip',.35),('neck',1),('head',1.1)):o[k]=o[k]+V(0,dy*m)
    for s in('near','far'):
        for j,m in(('sh',1),('el',.9),('ha',.7)):o[s][j]=o[s][j]+V(0,dy*m)
    o['sq']=o['sq']+sq;return o
def motions():
    rig=lambda c,i:M.rigged(c,i%len(M.RIG[c]['frames']));out={}
    cl=lambda n,N:[M.limbs(M.sample(M.CL[n],i/N)) for i in range(N)]
    out['서기']=[(p,6,None) for p in cl('idle',72)]
    fr=lambda c,t:lerp(rig(c,int(t)),rig(c,int(t)+1),t%1)
    out['걷기']=[(fr('walk',t),12+int((t+3)//6)%4,('walk',int(round(t))%24)) for t in np.arange(0,24,.8)]
    up=[10+13*(1-np.cos(np.pi*i/16))/2 for i in range(16)];dn=[23-13*(1-np.cos(np.pi*i/14))/2 for i in range(14)]
    out['쓸기']=[(fr('sweep-start',min(t,22.99)),16 if t<13 else 17 if t<19.5 else 18,('sweep-start',int(round(t)))) for t in up+dn]
    K=KEYS;S=K[0];d=lambda p:shift(p,4,.03);z=[]
    beat=[(19,0),(20,0),(21,0)]
    prev=S
    for k,_ in beat:
        ms=[(0,prev),(.22,d(lerp(K[k],prev,.45))),(.42,shift(K[k],-2,-.015)),(.6,K[k]),(.8,shift(K[k],2.2,.015)),(1,K[k])];pk=0 if prev is S else [a for a,b in beat][[a for a,b in beat].index(k)-1]
        z+=[(p,(pk,k),None) for i,p in enumerate(track(ms,18))];prev=K[k]
    ms=[(0,prev),(.10,d(S)),(.2,d(S)),(.34,K[22]),(.46,shift(K[22],-3)),(.58,K[22]),(.66,shift(K[23],5,.05)),(.76,shift(K[23],-1)),(.9,K[23]),(1,K[23])];n=42
    for i,p in enumerate(track(ms,n)):
        t=i/n;z.append((p,(21,0) if t<.2 else (0,22) if t<.6 else 23,None))
    z+=[(p,(23,0),None) for i,p in enumerate(track([(0,K[23]),(.6,d(S)),(1,S)],14))]
    out['춤']=z
    N=40;out['공격']=[(p,((6,7) if t<.34 else 4 if t<.385 else 8 if t<.56 else (8,6)),None) for t,p in((i/N,p) for i,p in enumerate(cl('attack',N)))]
    I=K[6];H=K[5]
    ms=[(0,I),(.07,shift(H,0)),(.16,lerp(H,I,-.14)),(.34,H),(.62,shift(I,3.5,.03)),(.82,shift(I,-.8)),(1,I)];ks=[5]
    n=28;out['피격']=[(p,(5,6),None) for i,p in enumerate(track(ms,n))]
    N=45;out['점프']=[(p,((6,9) if t<.31 else (10,11) if t<.6 else (11,9,6)),None) for t,p in((i/N,p) for i,p in enumerate(cl('jump',N)))]
    return out
def broom(clip,i):
    r=M.RIG[clip];im=Image.open(HD/'rig'/r['layers']['broom']).convert('RGBA');x,y,w,h=r['frames'][i]['rect']
    return im.crop((x,y,x+w,y+h)).resize((512,512),Image.LANCZOS)
