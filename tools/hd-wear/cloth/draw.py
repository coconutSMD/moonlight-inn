"""천 물리 결과를 게임풍 그림으로 그린다. python draw.py <장면 번호들|all> <저장 이름>"""
import sys;import numpy as np
from numba import njit
from PIL import Image
from scipy.ndimage import gaussian_filter
from pathlib import Path
from sim import O
R=str(Path(__file__).resolve().parents[3]/'dev/img/keeper-hd')+'/'
SC=4.5;W=int(256*SC)                                                                          # 384px 칸의 3배로 그려 줄인다
@njit(fastmath=True)
def raster(P,F,A,zb,at,idb,ident,bias,side,push):
    h,w=zb.shape;na=A.shape[1]
    for f in range(len(F)):
        a,b,c=F[f];x0,y0,x1,y1,x2,y2=P[a,0],P[a,1],P[b,0],P[b,1],P[c,0],P[c,1];ar=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(ar)<1e-6 or (ar>0)!=side:continue
        for y in range(max(0,int(min(y0,y1,y2))),min(h,int(max(y0,y1,y2))+2)):
            for x in range(max(0,int(min(x0,x1,x2))),min(w,int(max(x0,x1,x2))+2)):
                u=((x1-x)*(y2-y)-(x2-x)*(y1-y))/ar;v=((x2-x)*(y0-y)-(x0-x)*(y2-y))/ar;t=1-u-v
                if u<-1e-4 or v<-1e-4 or t<-1e-4:continue
                z=u*P[a,2]+v*P[b,2]+t*P[c,2]-push
                if z>zb[y,x] or (bias>0 and idb[y,x]//2==10 and z+bias>zb[y,x]) or (ident==20 and (idb[y,x]==16 or idb[y,x]==17) and z+16*4.5>zb[y,x]):
                    zb[y,x]=z;idb[y,x]=ident if ar>0 else ident+1
                    for k in range(na):at[y,x,k]=u*A[a,k]+v*A[b,k]+t*A[c,k]
@njit(fastmath=True)
def balls(C,zb,at,idb,ident,sc):
    h,w=zb.shape
    for m in range(len(C)):
        cx,cy,cz,r,k=C[m,0]*sc,(236-C[m,1])*sc,C[m,2]*sc,C[m,3]*sc,C[m,4]
        for y in range(max(0,int(cy-r)),min(h,int(cy+r)+2)):
            for x in range(max(0,int(cx-r)),min(w,int(cx+r)+2)):
                q=r*r-(x-cx)**2-(y-cy)**2
                if q<0:continue
                q=q**.5;z=cz+q*k
                if z>zb[y,x]:zb[y,x]=z;idb[y,x]=ident;at[y,x,0]=(x-cx)/r;at[y,x,1]=(cy-y)/r;at[y,x,2]=q/r
def normals(X,F):
    n=np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]]);N=np.zeros_like(X)
    for k in range(3):np.add.at(N,F[:,k],n)
    return N/(np.linalg.norm(N,axis=1)[:,None]+1e-9)
def rows(sheet):return np.asarray(Image.open(R+sheet).convert('RGBA'))
HEAD=None
def head():
    global HEAD
    if HEAD is None:
        im=Image.open(R+'s-body/stand-front.webp').convert('RGBA');im=im.resize((W,W),Image.LANCZOS);a=np.asarray(im).astype(float).copy();y=int(161.*SC);a[y:]=0;HEAD=a
    return HEAD
D=dict(np.load(O+'sim.npz'))
V,F,X,U,G,Y,B,H,FT,n0,o0=(D[k] for k in('V','F','X','U','G','Y','B','H','FT','n','o'))
if np.einsum('i,i',np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]).sum(0)*0+1,np.ones(3))>0:
    c=V.mean(0);nn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);
    if (nn*(V[F].mean(1)-c)).sum()<0:F=F[:,::-1]
    c=U.mean(0);nn=np.cross(U[G[:,1]]-U[G[:,0]],U[G[:,2]]-U[G[:,0]])
    if (nn*(U[G].mean(1)-c)).sum()<0:G=G[:,::-1]
hx=lambda s:np.array([int(s[i:i+2],16) for i in(0,2,4)],float)
CR,CRS,CRD=hx('fdf1dc'),hx('ecd0bd'),hx('c99d97');PL,PLS,PLD=hx('b04a72'),hx('8c3159'),hx('5e1c40')
DN,DNS,DND=hx('3f6fb5'),hx('27488a'),hx('182c5c');BK,BKS,BKH=hx('45444a'),hx('302c36'),hx('5f5c66');INK=hx('3a1420')
def ramp(l,hi,mid,lo,a=.52,b=.2,s=.05):
    q=np.clip((l-a)/s*.5+.5,0,1)[...,None];r=np.clip((l-b)/s*.5+.5,0,1)[...,None];return lo*(1-r)+mid*r*(1-q)+hi*q*r
def sleeve(v):
    """래글런: 목에서 겨드랑이로 비스듬한 솔기"""
    x=abs(v[...,0]-128);return x-(17+(74-v[...,1])*.36)
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import distance_transform_edt,binary_erosion,map_coordinates
def art(n,k):
    a=np.asarray(Image.open(R+n+'/stand-front.webp').convert('RGBA')).astype(float);m=binary_erosion(a[...,3]>200,iterations=k)
    ix=distance_transform_edt(~m,return_distances=False,return_indices=True);return a[ix[0],ix[1],:3]
TX={'s':art('s-025-plum-knit',4),'p':art('s-012-wide-denim',3)}
import sim as _s;NK=np.clip((_s.neckline(V)+6)/2,0,1)*4*SC
rb=lambda q:RBFInterpolator(np.array(q,float)[:,:2],np.array(q,float)[:,2:],kernel='thin_plate_spline',smoothing=.5)
MB=rb([(101.5,21,200,425),(154.5,21,311,425),(128,21,256,426),(102,30,207,406),(154,30,303,406),(128,30,256,406.5),(103,42,213,384),(153,42,300,384),(102.4,50,221,360),(153.6,50,293,364),(111,76,238,336),(149.4,61.8,290,352),(128,69.5,262,344),(111,80.5,228,320),(128,74.4,258,333),(149.4,66.7,289,342)])
ML=rb([(78.6,54,177,383),(94,37.3,207,392),(83.3,57.4,181,372),(98.5,41.6,209,383),(107,82,216,320),(99,73.3,196,332),(87,61.7,183,358),(102.4,50,219,362),(111,74,236,338),(101,42,212,386)])
MR=rb([(177.4,54,333,381),(162,37.3,303,392),(172.7,57.4,329,371),(157.5,41.6,302,381),(165.1,65.5,318,341),(152,65.5,294,342),(153.6,50,296,364),(149.4,61.8,292,350),(155,42,300,384)])
MP=rb([(102.5,11,203,451),(124,11,250,452),(153.5,11,309,449),(132,11,262,452),(128,20,256,436),(107,42,207,394),(149,42,306,394),(128,42,256,394),(105,25,203,425),(151,25,307,425)])
def tex(k,r):
    if k=='p':uv=MP(r[:,:2])
    else:
        s=sleeve(r)>0;uv=MB(r[:,:2]);L=s&(r[:,0]<128);Q=s&(r[:,0]>=128)
        for q,M in((L,ML),(Q,MR)):
            if q.any():uv[q]=M(r[q,:2])
    return np.stack([map_coordinates(TX[k][...,c],(uv[:,1],uv[:,0]),order=1,mode='nearest') for c in range(3)],1)
def one(i):
    zb=np.full((W,W),-1e9);at=np.zeros((W,W,6));idb=np.zeros((W,W),int);b=B[i]
    def dense(m,k=7):
        q=np.linspace(0,1,k)[:,None];return np.concatenate([m[j]*(1-q)+m[j+1]*q for j in range(len(m)-1)])[:,:5].copy()
    for w in(0,1,2,3,4):balls(dense(b[b[:,5]==w][5 if w==0 else 0:]),zb,at,idb,10+w if w else 10,SC)
    for k in(0,1):
        f=FT[i,k];g=(-1,1)[k];bl=np.array([[f[0]+g*1.5,f[1]+3.2-.0,f[2]+4,1,1]]);yy,xx=np.mgrid[0:W,0:W];q=1-((xx/SC-bl[0,0])/12.6)**2-((236-yy/SC-bl[0,1])/7.6)**2;m=q>0;z=(bl[0,2]+np.sqrt(np.clip(q,0,1))*13)*SC;m&=z>zb;zb[m]=z[m];idb[m]=16+k;at[m,0]=((xx/SC-bl[0,0])/12.6)[m];at[m,1]=((236-yy/SC-bl[0,1])/7.6)[m];at[m,2]=np.sqrt(np.clip(q,0,1))[m]
    for Q,T,V0,idn in((Y[i],G,U,20),(X[i],F,V,30)):
        P=np.stack([Q[:,0]*SC,(236-Q[:,1])*SC,Q[:,2]*SC+(NK if idn==30 else 0)],1).astype(float);AA=np.concatenate([normals(Q.astype(float),T),V0],1).astype(float);TT=T[:,::-1].astype(np.int64);raster(P,TT,AA,zb,at,idb,idn,4*SC if idn==30 else 0,True,0.);raster(P,TT,AA,zb,at,idb,idn,0,False,9*SC)
    h=head();dx,dy=(H[i,0]-128)*SC,-(H[i,1]-140)*SC
    import scipy.ndimage as nd
    hd=np.stack([nd.shift(h[...,k],(dy,dx),order=1) for k in range(4)],-1);ha=hd[...,3]/255;hf=(ha>.5)&(zb<11.5*SC);idb[hf]=50;zb[hf]=11.5*SC
    N=at[...,:3];R0=at[...,3:];L=np.array([-.42,.62,.66]);L/=np.linalg.norm(L);l=(N@L)*.5+.5;out=np.zeros((W,W,3));al=(idb>0).astype(float)
    m=(idb>=10)&(idb<20);out[m]=ramp(l,BKH,BK,BKS,.93,.45,.12)[m]
    sh=np.clip((l-.42)/.42,0,1);sh=(.60+.46*sh*sh*(3-2*sh))[...,None]
    m=idb//2==10;out[m]=np.clip(tex('p',R0[m])*sh[m],0,255);out[idb==21]=DND*.8
    m=idb//2==15;out[m]=np.clip(tex('s',R0[m])*sh[m],0,255);out[idb==31]=PLD*.75
    hm=idb==50;out[hm]=hd[...,:3][hm]
    # 틈 그늘: 뒤에 있는 면이 앞의 천 가까이에서 어두워진다
    zz=np.where(zb<-1e8,-40*SC,zb);bl=gaussian_filter(zz,5*SC/1.5);oc=np.clip((bl-zz)/(12*SC),0,1)*al;mm=(idb!=50)&(idb>0);out[mm]*=(1-.42*oc[mm])[...,None]
    # 바깥선과 겹친 곳의 선
    e=np.zeros((W,W),bool);grp=np.where(idb==0,0,np.where(idb==50,5,np.where(idb>=30,3,np.where(idb>=20,2,1))))
    for ax in(0,1):
        for s in(1,-1):
            g2=np.roll(grp,s,ax);z2=np.roll(zz,s,ax);e|=(grp!=g2)&(zz>=z2)&(grp>0)|((grp>0)&(zz-z2>8*SC)&(grp!=5))
    from scipy.ndimage import binary_dilation
    e=binary_dilation(e,iterations=3)&(grp!=5);out[e]=out[e]*.12+INK*.88*.9
    im=np.dstack([out*al[...,None],al*255]);im=Image.fromarray(np.clip(im,0,255).astype('u1'),'RGBA');return im.resize((768,768),Image.BOX)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    ids=range(len(X)) if sys.argv[1]=='all' else range(int(sys.argv[3]),len(X),8) if sys.argv[1]=='part' else [int(i) for i in sys.argv[1].split(',')]
    if sys.argv[1]=='part':
        for i in ids:one(i).save(O+f'fr/{i:03}.png',compress_level=1)
    elif sys.argv[1]=='all':
        with ProcessPoolExecutor(4) as ex:fs=list(ex.map(one,ids,chunksize=8))
        import os;os.makedirs(O+sys.argv[2],exist_ok=True)
        for i,f in enumerate(fs):f.save(O+sys.argv[2]+f'/{i:03}.png',compress_level=1)
    else:
        fs=[one(i) for i in ids];c=6;o=Image.new('RGBA',(c*400,((len(fs)-1)//c+1)*460),(214,202,172,255))
        for k,f in enumerate(fs):o.alpha_composite(f.crop((184,290,584,750)),(k%c*400,k//c*460))
        o.convert('RGB').save(O+sys.argv[2]+'.png')
