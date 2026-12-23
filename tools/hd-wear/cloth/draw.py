"""천 계산 결과에 받은 그림(앞·옆·뒤)을 입혀 옷 층만 그린다. 몸은 그리지 않고, 몸에 가려지는 곳만 비운다."""
import sys

import numpy as np
from numba import njit
from PIL import Image
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import binary_dilation, binary_erosion, binary_opening, distance_transform_edt, gaussian_filter, grey_dilation, label, map_coordinates

import sim as S
import motion as T
import poses as M

ART=M.ART.parents[1]/'dev/img/keeper-hd'
SC=4.5;W=int(256*SC);CELL=384                                           # 384px 칸의 세 배로 그려 줄인다
INK=np.array([52,22,32.]);PLUM=np.array([82,26,54.]);NAVY=np.array([22,36,76.])
@njit(fastmath=True,cache=True)
def raster(P,F,A,zb,at,back,side,push):
    """삼각형을 깊이 순서로 칠한다. side: 천의 겉면/안쪽 면"""
    h,w=zb.shape;na=A.shape[1]
    for f in range(len(F)):
        a,b,c=F[f];x0,y0,x1,y1,x2,y2=P[a,0],P[a,1],P[b,0],P[b,1],P[c,0],P[c,1];ar=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(ar)<1e-6 or (ar<0)!=side:continue
        for y in range(max(0,int(min(y0,y1,y2))),min(h,int(max(y0,y1,y2))+2)):
            for x in range(max(0,int(min(x0,x1,x2))),min(w,int(max(x0,x1,x2))+2)):
                u=((x1-x)*(y2-y)-(x2-x)*(y1-y))/ar;v=((x2-x)*(y0-y)-(x0-x)*(y2-y))/ar;t=1-u-v
                if u<-1e-4 or v<-1e-4 or t<-1e-4:continue
                z=u*P[a,2]+v*P[b,2]+t*P[c,2]-push
                if z>zb[y,x]:
                    zb[y,x]=z;back[y,x]=not side
                    for k in range(na):at[y,x,k]=u*A[a,k]+v*A[b,k]+t*A[c,k]
@njit(fastmath=True,cache=True)
def balls(C,zb,sc,grow):
    h,w=zb.shape
    for m in range(len(C)):
        cx,cy,cz,r,k=C[m,0]*sc,(236-C[m,1])*sc,C[m,2]*sc,(C[m,3]+grow)*sc,C[m,4]
        for y in range(max(0,int(cy-r)),min(h,int(cy+r)+2)):
            for x in range(max(0,int(cx-r)),min(w,int(cx+r)+2)):
                q=r*r-(x-cx)**2-(y-cy)**2
                if q>=0:
                    z=cz+q**.5*k
                    if z>zb[y,x]:zb[y,x]=z
def dense(m,k=7):
    q=np.linspace(0,1,k)[:,None];return np.concatenate([m[j]*(1-q)+m[j+1]*q for j in range(len(m)-1)])[:,:5].copy()
def smooth(X,F,n=2):
    e=S.edges(F);e=np.unique(e,axis=0);c=np.bincount(e.ravel(),minlength=len(X))[:,None]
    for _ in range(n):
        s=np.zeros_like(X);np.add.at(s,e[:,0],X[e[:,1]]);np.add.at(s,e[:,1],X[e[:,0]]);X=X*.5+s/c*.5
    return X
def fine(F,n):
    """삼각형마다 넷으로 나눈 그물과, 새 점이 놓일 변"""
    e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1);u,k=np.unique(e,axis=0,return_inverse=True);k=k.ravel()+n;a,b,c=F.T;x,y,z=k.reshape(3,-1);return np.concatenate([np.stack(q,1) for q in((a,x,z),(x,b,y),(z,y,c),(x,y,z))]),u
def rim(X,F,n):
    """천의 가장자리(목둘레·소매 끝·밑단)만 따라 고르게 편다"""
    u,c=np.unique(S.edges(F),axis=0,return_counts=True);e=u[c==1];q=np.unique(e);k=np.bincount(e.ravel(),minlength=len(X))[:,None]
    for i in range(n*2):
        s=np.zeros_like(X);np.add.at(s,e[:,0],X[e[:,1]]);np.add.at(s,e[:,1],X[e[:,0]]);d=np.zeros_like(X);d[q]=s[q]/k[q]-X[q];X=X+d*(.5 if i%2==0 else -.53)
    return X
def normals(X,F):
    n=np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]]);N=np.zeros_like(X)
    for k in range(3):np.add.at(N,F[:,k],n)
    return N/(np.linalg.norm(N,axis=1)[:,None]+1e-9)

# ── 받은 그림을 옷본에 맞추는 자리 (옷본 x, z → 그림 512px)
def art(folder,file,k,hide=None):
    """옷 그림에서 외곽선을 벗기고 빈 곳을 가까운 색으로 메운다."""
    a=np.asarray(Image.open(ART/folder/(file+'.webp')).convert('RGBA')).astype(float);m=binary_erosion(a[...,3]>200,iterations=k)
    if hide is not None:m&=~hide
    ix=distance_transform_edt(~m,return_distances=False,return_indices=True);return a[ix[0],ix[1],:3]
rb=lambda q:RBFInterpolator(np.array(q,float)[:,:2],np.array(q,float)[:,2:],kernel='thin_plate_spline',smoothing=.5)
TEX={k:art(*v) for k,v in dict(kf=('s-025-plum-knit','stand-front',4),kb=('s-025-plum-knit','stand-back',4),kr=('s-025-plum-knit','stand-right',4),df=('s-012-wide-denim','stand-front',3),db=('s-012-wide-denim','stand-back',3),dr=('s-012-wide-denim','stand-right',3)).items()}
FRONT=rb([(101.5,21,200,425),(154.5,21,311,425),(128,21,256,426),(102,30,207,406),(154,30,303,406),(128,30,256,406.5),(103,42,213,384),(153,42,300,384),(102.4,50,221,360),(153.6,50,293,364),(111,73.5,238,336),(149.4,60.6,290,352),(128,67,262,344),(111,78,228,320),(128,71.9,258,333),(149.4,65.5,289,342)])
BACK=rb([(101.5,21,206,426),(154.5,21,305,426),(128,21,256,427),(102,30,211,407),(154,30,303,407),(128,30,256,407),(103,42,214,385),(153,42,300,385),(102.4,50,214,370),(153.6,50,292,362),(145,73.5,280,343),(106.6,60.6,218,363),(128,67,250,353),(145,78,288,322),(128,71.9,256,338),(106.6,65.5,217,354)])
LEFT=rb([(78.6,54,177,383),(94,37.3,207,392),(83.3,57.4,181,372),(98.5,41.6,209,383),(107,79.5,216,320),(99,73.3,196,332),(87,61.7,183,358),(102.4,50,219,362),(111,74,236,338),(101,42,212,386)])
RIGHT=rb([(177.4,54,333,381),(162,37.3,303,392),(172.7,57.4,329,371),(157.5,41.6,302,381),(165.1,65.5,318,341),(152,65.5,294,342),(153.6,50,296,364),(149.4,61.8,292,350),(155,42,300,384)])
JEAN=rb([(102.5,8.5,203,451),(124,8.5,250,452),(153.5,8.5,309,449),(132,8.5,262,452),(128,20,256,436),(107,42,207,394),(149,42,306,394),(128,42,256,394),(105,25,203,425),(151,25,307,425)])
JEAN_SIDE=rb([(116,8.5,226,451),(140.5,8.5,291,451),(128,8.5,254,452),(111,42,220,395),(145,42,293,395),(128,42,257,395),(112,27,222,425),(143,27,291,425)])
sleeve=lambda r:abs(r[...,0]-128)-(17+(74-r[...,1])*.36)                # 소매와 몸판을 나누는 비스듬한 솔기
pick=lambda k,uv:np.stack([map_coordinates(TEX[k][...,c],(uv[:,1],uv[:,0]),order=1,mode='nearest') for c in range(3)],1)
def color(name,view,r,facing):
    """옷본의 자리 r(x, z, d)에 있는 그림의 색"""
    o=np.zeros((len(r),3))
    if name=='denim':
        if view=='right':return pick('dr',JEAN_SIDE(np.stack([128+r[:,2],r[:,1]],1)))
        return pick('df',JEAN(r[:,:2]))
    x,z,d=r[:,0]-128,r[:,1],r[:,2];s=sleeve(r)>0;b=~s
    if view=='front':o[b]=pick('kf',FRONT(r[b,:2]))
    else:                                                                 # 앞판과 뒤판을 몸 둘레를 따라 펴서 입힌다
        a=np.arctan2(x,d/.76);R=np.hypot(x,d/.76)*.97;f=b&(d>=0);g=b&(d<0);u=R*a/(np.pi/2);o[f]=pick('kf',FRONT(np.stack([128+u,z],1)[f]))
        a=np.arctan2(-x,-d/.76);u=R*a/(np.pi/2);o[g]=pick('kb',BACK(np.stack([128+u,z],1)[g]))
    for m,k,fn in((s&(x<0),'near',LEFT),(s&(x>=0),'far',RIGHT)):
        if not m.any():continue
        if view=='front':o[m]=pick('kf',fn(r[m,:2]));continue
        q=S.REST[k];t=np.clip(((r[m]-q['sh'])@S.cuff(k)+11.7)/39.1,0,1);w=np.clip(d[m]/11.5,-1,1);c=np.stack([242+12*t,323+60*t],1);o[m]=pick('kr',c+np.stack([w*17.5,-7*t*w],1))
    return o
def layer(name,V,F,X,p,broom=None,cut=3):
    """옷 한 장면 (512칸 자세 p). 투명 배경 RGBA 384px"""
    view=p['view'];X=rim(smooth(X.astype(float),F),F,8);F,u=fine(F,len(X));X=smooth(np.concatenate([X,X[u].mean(1)]),F,1);V=np.concatenate([V,V[u].mean(1)]);N=normals(X,F);A=np.concatenate([N,V],1);P=np.stack([X[:,0]*SC,(236-X[:,1])*SC,X[:,2]*SC],1)
    if name=='knit':P[:,2]+=np.clip((S.neckline(V)+6)/2,0,1)*3*SC
    zb=np.full((W,W),-1e9);at=np.zeros((W,W,6));back=np.zeros((W,W),bool);raster(P,F,A,zb,at,back,True,0.);raster(P,F,A,zb,at,back,False,9*SC)
    on=zb>-1e8;N,r=at[...,:3],at[...,3:];b=S.body(S.joints(p));part=lambda k,g:(lambda z:(balls(dense(b[b[:,5]==k]),z,SC,g),z)[1])(np.full((W,W),-1e9))
    sl=(sleeve(r)>0)&(name=='knit')&on;side=np.where(r[...,0]<128,1,2);hide=np.zeros((W,W),bool)
    for k in(1,2):
        a=dense(b[b[:,5]==k]);m=int(len(a)*.45);up,z=np.full((W,W),-1e9),np.full((W,W),-1e9);balls(a[:m],up,SC,1.15);balls(a[m:],z,SC,1.15)
        own=sl&(side==k)&~back;hide|=(z>zb+np.where(own,9*SC,0))|(up>zb+np.where(back,0,9*SC))      # 위팔은 늘 소매 속에 있다
    inner=np.maximum(np.maximum(part(0,0),part(3,0)),part(4,0));hide|=back&(inner>-1e8)&(name=='denim')|back&(inner>zb)
    hw=M.VIEW[view][0]/p['q']**.6;yy,xx=np.mgrid[:W,:W]/SC;head=(abs((xx-p['head'][0])/(hw+1.4))**2.35+abs((yy-p['head'][1])/(62*p['q']+1.4))**2.35)<1;hide|=head&~sl
    if broom is not None:
        h=np.asarray(Image.fromarray((broom[...,0]*255).astype('uint8')).resize((W,W),Image.BILINEAR))/255.;soft=np.where(sl&(side==1)&~back,0,h)
    else:soft=0
    see=binary_opening(on&~hide,np.hypot(*np.mgrid[-5:6,-5:6])<=5.2);lab,_=label(see)      # 가시처럼 삐져나온 끝을 다듬는다
    see&=np.bincount(lab.ravel())[lab]>1200;out=np.zeros((W,W,3));L=S.unit(-.42,.62,.66);l=np.where(back,.45,(N@L)*.5+.5);q=np.clip((l-.36)/.44,0,1);q=(1-q*q*(3-2*q))[...,None];sh=1.05-q*np.array([.28,.41,.37])      # 그늘은 그림처럼 붉게
    m=see&~back;out[m]=np.clip(color(name,view,r[m],None)*sh[m],0,255);m=see&back;out[m]=PLUM if name=='knit' else NAVY
    # 천끼리 겹친 틈의 그늘
    z=np.where(on,zb,-1e9);zz=np.where(on,zb,zb[on].min() if on.any() else 0);oc=np.clip((gaussian_filter(zz,3*SC)-zz)/(12*SC),0,1);out*=(1-.35*oc)[...,None]
    e=np.zeros((W,W),bool);c=np.zeros((W,W))                             # 바깥 외곽선과, 깊이 차이만큼 진해지는 주름선
    for ax in(0,1):
        for s in(1,-1):
            n2=np.roll(see,s,ax);e|=see&~n2;d=np.where(see&n2,z-np.roll(z,s,ax),0)/SC;seam=sl&~np.roll(sl,s,ax);c=np.maximum(c,np.clip(np.where(seam,(d-.6)/2.4,(d-3)/9),0,1))
    c=gaussian_filter(grey_dilation(c,footprint=np.hypot(*np.mgrid[-3:4,-3:4])<=3),1.6);c=np.clip(c*1.15,0,.9)*see;out=out*(1-c[...,None])+INK*c[...,None]
    e=binary_dilation(e,iterations=5)&see;out[e]=out[e]*.10+INK*.90
    al=see*(1-soft)
    if name=='knit':                                                      # 바지에 드리우는 밑단 그늘
        d=np.zeros((W,W));n=int(2.6*SC)
        for i in range(1,n):d=np.maximum(d,np.roll(see&(r[...,1]<30)&~sl,i,0)*(1-i/n))
        legs=binary_erosion(np.maximum(part(3,0),part(4,0))>-1e8,iterations=4);d=d*legs*~see*~hide*.42*(1-(soft if broom is not None else 0));out=np.where(see[...,None],out,INK*.6);al=np.maximum(al,d)
    q=np.dstack([out*al[...,None],al*255]).reshape(W//cut,cut,W//cut,cut,4).mean((1,3));q[...,:3]/=np.maximum(q[...,3:]/255,1e-3)
    return Image.fromarray(q.clip(0,255).round().astype('uint8'),'RGBA')
def sweeper(clip,i,p):
    """빗자루가 있는 장면의 (빗자루 그림, 옷을 가리는 정도)"""
    if clip not in('walk','sweep-start'):return None,None
    b=T.pre(T.arr(T.broom(clip,i)));return b,b[...,3:]*(1-T.front(p))
def figure(clip,i):
    """몸 한 장면 512px. 뼈대 자세 그대로 그린다."""
    p=M.rigged(clip,i);a=T.pre(T.arr(M.draw((p,False,True))));b,_=sweeper(clip,i,p)
    if b is not None:m=T.front(p);a=T.over(a*m,T.over(b,a))
    return Image.fromarray((a*255).clip(0,255).round().astype('uint8'),'RGBa')
def scene(job):
    """몸과 옷을 모두 입힌 장면(확인용)"""
    clip,n=job;c,i,_=S.clips()[clip][n];p=M.rigged(c,i);o=figure(c,i).resize((CELL,CELL),Image.LANCZOS).convert('RGBA');_,h=sweeper(c,i,p)
    for g in('denim','knit'):d=np.load(S.OUT/f'{clip}-{g}.npz');o.alpha_composite(layer(g,d['V'],d['F'],d['X'][n],p,h))
    return o
if __name__=='__main__':
    from multiprocessing import Pool
    jobs=[(a.split(':')[0],int(n)) for a in sys.argv[2:] for n in a.split(':')[1].split(',')]
    with Pool(4) as pool:fs=pool.map(scene,jobs,1)
    c=6;box=(70,130,314,384);w,h=box[2]-box[0],box[3]-box[1];o=Image.new('RGBA',(c*w,-(-len(fs)//c)*h),(214,202,172,255))
    for k,f in enumerate(fs):o.alpha_composite(f.crop(box),(k%c*w,k//c*h))
    o.convert('RGB').resize((o.width*3//2,o.height*3//2),Image.LANCZOS).save(sys.argv[1])
