"""천 물리 시험: 2등신 몸 위에 니트와 바지를 걸치고 춤 동작을 시킨다. 좌표는 (x, 위로 z, 앞으로 d), 256칸 기준.
시험 도구이며 게임에는 연결되지 않았다. numba·scikit-image·scipy·pillow 필요.
python sim.py → python draw.py 70,80,90 <이름> (저장 폴더는 CLOTH_OUT)"""
import os,sys,time;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np,copy
from numba import njit
from skimage.measure import marching_cubes
from scipy.spatial import cKDTree
import motion as T
O=os.environ.get('CLOTH_OUT','/tmp/cloth')+'/';os.makedirs(O+'fr',exist_ok=True)
v3=lambda p,d=0:np.array([p[0],236-p[1],d],float)
# ── 몸 자세 → 관절
def joints(p,dep):
    j=dict(hip=v3(p['hip']),neck=v3(p['neck']),head=v3(p['head']))
    for s in('near','far'):
        q=p[s];e,h=dep[s];kn=q['kn'] if q['kn'] is not None else (q['hip']+q['foot'])/2
        up=max(0,(231-q['foot'][1]))*.0
        j[s]=dict(sh=v3(q['sh']),el=v3(q['el'],e),ha=v3(q['ha'],h),hp=v3(q['hip']),kn=v3(kn,2.5),ft=v3(q['foot'],3+up))
    return j
K=T.KEYS;D0={'near':(1,4),'far':(1,4)}
POSE={0:joints(K[0],D0),1:joints(K[19],{'near':(3,12),'far':(1,5)}),2:joints(K[20],{'near':(2,6),'far':(8,15)}),3:joints(K[21],{'near':(4,12),'far':(4,12)}),4:joints(K[22],{'near':(4,12),'far':(4,12)}),5:joints(K[23],{'near':(4,12),'far':(4,12)})}
REST=copy.deepcopy(POSE[0])
for s,g in(('near',-1),('far',1)):
    sh=REST[s]['sh'];REST[s]['el']=sh+np.array([g*12.0,-11.6,0]);REST[s]['ha']=sh+np.array([g*20.6,-19.8,0])
def down(j,m=4):
    j=copy.deepcopy(j);w=np.array([0,-m,0.])
    j['hip']=j['hip']+w*.35;j['neck']=j['neck']+w;j['head']=j['head']+w*1.1
    for s in('near','far'):
        for k,q in(('sh',1),('el',.95),('ha',.8),('hp',.35)):j[s][k]=j[s][k]+w*q
        j[s]['kn']=j[s]['kn']+np.array([0,-1,2.])
    return j
def polar(a,b,q):
    """팔은 어깨를 축으로 돈다"""
    ta,tb=np.arctan2(a[1],a[0]),np.arctan2(b[1],b[0]);dt=(tb-ta+np.pi)%(2*np.pi)-np.pi;ra,rb=np.hypot(*a[:2]),np.hypot(*b[:2])
    t=ta+dt*q;r=ra+(rb-ra)*q;return np.array([np.cos(t)*r,np.sin(t)*r,a[2]+(b[2]-a[2])*q])
def mix(a,b,q):
    o={k:a[k]*(1-q)+b[k]*q for k in('hip','neck','head')}
    for s in('near','far'):
        A,B=a[s],b[s];l=lambda k:A[k]*(1-q)+B[k]*q;sh=l('sh');el=sh+polar(A['el']-A['sh'],B['el']-B['sh'],q);ha=el+polar(A['ha']-A['el'],B['ha']-B['el'],q)
        o[s]=dict(sh=sh,el=el,ha=ha,hp=l('hp'),kn=l('kn'),ft=l('ft'))
    return o
def over(a,b,q):return mix(a,b,1+q)
def track(ms,n):
    out=[]
    for i in range(1,n+1):
        t=i/n;k=max(i for i,m in enumerate(ms) if m[0]<=t+1e-9);A=ms[k];B=ms[min(k+1,len(ms)-1)];q=(t-A[0])/max(B[0]-A[0],1e-6);q=min(1,q);out.append(mix(A[1],B[1],q*q*(3-2*q)))
    return out
N0=70;MOVE,HOLD,BACK,REST_N=20,46,20,34
def timeline():
    P=track([(0,REST),(.6,POSE[0]),(1,POSE[0])],N0);S=POSE[0];mark=[]
    for k in(1,2,3,5):
        mark.append(len(P))
        if k==5:go=[(0,S),(.16,down(S,5)),(.42,POSE[4]),(.55,POSE[4]),(.78,down(POSE[5],4)),(1,POSE[5])];n=30
        else:go=[(0,S),(.18,down(S,4)),(.72,over(S,POSE[k],.05)),(1,POSE[k])];n=MOVE
        P+=track(go,n)+[POSE[k]]*HOLD+track([(0,POSE[k]),(.65,down(S,3)),(1,S)],BACK)+[S]*REST_N
    return P,mark
# ── 몸을 이루는 공 사슬: 중심, 반지름, 깊이 비율
def seg(r,p,n):return np.interp(np.linspace(0,1,n),p,r)
def bez(a,m,b,n):t=np.linspace(0,1,n)[:,None];c=m*2-(a+b)/2;return a*(1-t)**2+2*c*t*(1-t)+b*t*t
NT,NA,NL=14,9,8
def body(j,short=False):
    """[n,5] = x,z,d,r,깊이비율, 부위"""
    o=[]
    a=j['hip']+(j['hip']-j['neck'])/np.linalg.norm(j['hip']-j['neck'])*(-13 if short else 4);t=np.linspace(0,1,NT)[:,None];c=a*(1-t)+j['neck']*t
    r=seg((20,20.4,19,19.6,20.6,16.5,11.5,11),(0,.15,.5,.68,.78,.88,.95,1),NT);o+=[(*c[i],r[i],.72,0) for i in range(NT)]
    for s,w in(('near',1),('far',2)):
        q=j[s];c=bez(q['sh'],q['el'],q['ha'],NA);r=seg((8.6,7.6,6.8),(0,.5,1),NA);o+=[(*c[i],r[i],1,w) for i in range(NA)]
        d=q['ha']-q['el'];d/=np.linalg.norm(d)+1e-6;o.append((*(q['ha']+d*3),7.1,1,w))
        c=bez(q['hp'],q['kn'],q['ft']+np.array([0,4,-3]),NL);r=seg((10.8,9.4,8),(0,.5,1),NL);o+=[(*c[i],r[i],1,w+2) for i in range(NL)]
    return np.array(o)
NARM=NA+1
IDX=dict(torso=(0,NT),near=(NT,NT+NARM),nleg=(NT+NARM,NT+NARM+NL),far=(NT+NARM+NL,NT+2*NARM+NL),fleg=(NT+2*NARM+NL,NT+2*NARM+2*NL))
# ── 옷본: 거리장을 그물로 바꾸고 목·소매·밑단을 자른다
def chain_sd(P,C,R,k=1.):
    """구 사슬(원뿔대) 거리"""
    best=np.full(len(P),1e9);sc=np.array([1,1,1/k]);P=P*sc;C=C*sc
    for i in range(len(C)-1):
        a,d=C[i],C[i+1]-C[i];q=np.clip((P-a)@d/(d@d+1e-9),0,1);best=np.minimum(best,np.linalg.norm(P-a-q[:,None]*d,axis=1)-(R[i]*(1-q)+R[i+1]*q))
    return best
def smin(a,b,k):h=np.clip(k-abs(a-b),0,None)/k;return np.minimum(a,b)-h*h*k/4
def shell(f,lo,hi,st,cuts):
    ax=[np.arange(l,h,st) for l,h in zip(lo,hi)];G=np.stack(np.meshgrid(*ax,indexing='ij'),-1);v=f(G.reshape(-1,3)).reshape(G.shape[:3])
    V,F,_,_=marching_cubes(v,0,spacing=(st,)*3);V=V+lo
    for _ in range(4):                                                                       # 고르게
        nb=np.zeros_like(V);c=np.zeros(len(V))
        for a,b in((0,1),(1,2),(2,0),(1,0),(2,1),(0,2)):np.add.at(nb,F[:,a],V[F[:,b]]);np.add.at(c,F[:,a],1)
        V=V*.4+nb/c[:,None]*.6
    for n,o,where in cuts:                                                                   # n·(v-o)>0 를 잘라 낸다
        d=n(V) if callable(n) else (V-o)@n;n=unit(.36,1,0) if callable(n) else n;w=where(V);out=(d>0)&w;F=F[~out[F].any(1)|(np.where(out[F],0,1).sum(1)>=2)&False|~(out[F].sum(1)>0)]
        e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1);u,c=np.unique(e,axis=0,return_counts=True);b=np.unique(u[c==1]);b=b[w[b]&(abs(d[b])<2.5*st)];V[b]-=np.outer(d[b],n)
    from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
    c=connected_components(coo_matrix((np.ones(len(F)*2),(F[:,[0,1]].ravel(),F[:,[1,2]].ravel())),(len(V),len(V))),False)[1];F=F[c[F[:,0]]==np.bincount(c[F].ravel()).argmax()]      # 잘려 나간 조각은 버린다
    u=np.unique(F);m=np.full(len(V),-1);m[u]=np.arange(len(u));return V[u],m[F]
def unit(*v):v=np.array(v,float);return v/np.linalg.norm(v)
def neckline(V):return np.minimum((V-np.array([136,71.5,0]))@unit(.36,1,0),V[...,1]-65.5)
def sweater():
    J=REST;hip,neck=J['hip'],J['neck'];zs=np.array([10,20,30,42,54,62,68,74,82.]);Rs=np.array([27,26.5,25.5,24.5,24,24,21,15,13.])
    C=np.array([[128,z,0] for z in zs],float)
    def f(P):
        d=chain_sd(P,C,Rs,.74)
        for s in('near','far'):
            q=J[s];e=q['ha']+(q['ha']-q['el'])*.9;d=smin(d,chain_sd(P,np.array([q['sh']-(q['el']-q['sh'])*.25,q['el'],q['ha'],e]),np.array([11.5,11.6,11,10.6])),5)
        return d
    # 비스듬한 목둘레: 왼쪽은 목 옆, 오른쪽은 어깨 아래
    n=unit(.36,1,0);cuts=[(unit(0,-1,0),np.array([128,21,0]),lambda V:abs(V[:,0]-128)<33),(neckline,None,lambda V:V[:,1]>40)]
    for s in('near','far'):
        q=J[s];a=unit(*(q['ha']-q['el']));cuts.append((a,q['ha']-a*1.2,lambda V,a=a,q=q:((V-q['ha'])@a>-6)&(np.linalg.norm(V-q['ha'],axis=1)<20)))
    V,F=shell(f,np.array([70,8,-34.]),np.array([186,90,34.]),1.7,cuts);return V,F,n,np.array([136,71.5,0])
def pants():
    J=REST
    def f(P):
        d=chain_sd(P,np.array([[128,52,0],[128,44,0],[128,34,0.]]),np.array([20.5,21.5,22.5]),.76);d=np.maximum(d,20-P[:,1])
        for s,g in(('near',-1),('far',1)):d=smin(d,chain_sd(P,np.array([[128+g*12.2,34,0],[128+g*13.4,22,1],[128+g*15.4,0,1.5]],float),np.array([11.4,10.9,11.3])),1.2)
        return d
    cuts=[(unit(0,1,0),np.array([128,42.,0]),lambda V:V[:,1]>30),(unit(0,-1,0),np.array([128,11.,0]),lambda V:V[:,1]<20)]
    return shell(f,np.array([92,-6,-32.]),np.array([164,64,32.]),1.7,cuts)
def cons(V,F):
    e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1);op=np.concatenate([F[:,2],F[:,0],F[:,1]]);o=np.lexsort((e[:,1],e[:,0]));e,op=e[o],op[o]
    E=np.unique(e,axis=0);same=(e[1:]==e[:-1]).all(1);B=np.stack([op[:-1][same],op[1:][same]],1);L=lambda q:np.linalg.norm(V[q[:,0]]-V[q[:,1]],axis=1);return E,L(E),B,L(B)
@njit(fastmath=True)
def solve(x,xp,vel,w,E,L,B,LB,ce,cb,prim0,prim1,parts,thick,pin,pt0,pt1,ps,steps,dt,g,fr,damp):
    n=len(x);p=prim0.copy();pold=prim0.copy()
    for s in range(steps):
        a=(s+1)/steps
        for i in range(len(p)):
            for k in range(6):pold[i,k]=p[i,k];p[i,k]=prim0[i,k]*(1-a)+prim1[i,k]*a
        for i in range(n):
            for k in range(3):vel[i,k]*=damp
            vel[i,1]-=g*dt
            for k in range(3):xp[i,k]=x[i,k];x[i,k]+=vel[i,k]*dt
        for C,LL,c in((E,L,ce),(B,LB,cb)):
            al=c/dt/dt
            for m in range(len(C)):
                i,j=C[m,0],C[m,1];dx=x[i,0]-x[j,0];dy=x[i,1]-x[j,1];dz=x[i,2]-x[j,2];l=(dx*dx+dy*dy+dz*dz)**.5+1e-9;q=-(l-LL[m])/(2+al)/l
                x[i,0]+=dx*q;x[i,1]+=dy*q;x[i,2]+=dz*q;x[j,0]-=dx*q;x[j,1]-=dy*q;x[j,2]-=dz*q
        for m in range(len(pin)):
            i=pin[m]
            for k in range(3):x[i,k]+=(pt0[m,k]*(1-a)+pt1[m,k]*a-x[i,k])*ps[m]
        for i in range(n):
            for c in range(len(parts)):
                s0,s1,th=parts[c,0],parts[c,1],thick[c];bd=1e9;bn0=bn1=bn2=bv0=bv1=bv2=0.
                for m in range(s0,s1-1):
                    ks=1/p[m,4];ax,ay,az=p[m,0],p[m,1],p[m,2]*ks;ex,ey,ez=p[m+1,0]-ax,p[m+1,1]-ay,p[m+1,2]*ks-az;px,py,pz=x[i,0]-ax,x[i,1]-ay,x[i,2]*ks-az
                    q=(px*ex+py*ey+pz*ez)/(ex*ex+ey*ey+ez*ez+1e-9);q=min(1.,max(0.,q));nx,ny,nz=px-q*ex,py-q*ey,pz-q*ez;l=(nx*nx+ny*ny+nz*nz)**.5+1e-9;d=l-(p[m,3]*(1-q)+p[m+1,3]*q)
                    if d<bd:
                        bd=d;bn0,bn1,bn2=nx/l,ny/l,nz/l*p[m,4]
                        bv0=(p[m,0]-pold[m,0])*(1-q)+(p[m+1,0]-pold[m+1,0])*q;bv1=(p[m,1]-pold[m,1])*(1-q)+(p[m+1,1]-pold[m+1,1])*q;bv2=(p[m,2]-pold[m,2])*(1-q)+(p[m+1,2]-pold[m+1,2])*q
                if bd<th:
                    h=th-bd;x[i,0]+=bn0*h;x[i,1]+=bn1*h;x[i,2]+=bn2*h
                    tx,ty,tz=x[i,0]-xp[i,0]-bv0,x[i,1]-xp[i,1]-bv1,x[i,2]-xp[i,2]-bv2;dn=tx*bn0+ty*bn1+tz*bn2
                    x[i,0]-=(tx-dn*bn0)*fr;x[i,1]-=(ty-dn*bn1)*fr;x[i,2]-=(tz-dn*bn2)*fr
        for i in range(n):
            for k in range(3):vel[i,k]=(x[i,k]-xp[i,k])/dt
def frame(j,leg=False):
    """몸통 좌표계"""
    y=j['neck']-j['hip'];y=y/np.linalg.norm(y);x=np.array([y[1],-y[0],0]);return np.stack([x,y,np.array([0,0,1.])]),j['neck']
def spin(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c+1e-3)
def pinned(V,j,sets):
    '''옷깃은 몸통을, 소매 끝은 손목을 따라간다'''
    o=[]
    for ix,s in sets:
        if s is None:o.append(place(V[ix],j))
        else:
            q,r=j[s],REST[s];o.append((V[ix]-r['ha'])@spin(r['ha']-r['el'],q['ha']-q['el']).T+q['ha'])
    return np.concatenate(o)
def place(V,j):A,o=frame(j);B,q=frame(REST);return (V-q)@B.T@A+o
def run(V,F,P,parts,thick,sets,ps,ce,cb,rest=lambda E,L,V:L,steps=14,g=2400,fr=.12,damp=.992,short=False):
    E,L,B,LB=cons(V,F);L=rest(E,L,V);r=np.random.default_rng(1).permutation(len(E));E,L=E[r],L[r];r=np.random.default_rng(2).permutation(len(B));B,LB=B[r],LB[r]
    x=V.copy();xp=x.copy();vel=np.zeros_like(x);out=[];b0=body(REST,short);pin=np.concatenate([a for a,_ in sets]);t0=pinned(V,REST,sets);dt=1/60/steps
    for j in P:
        b1=body(j,short);t1=pinned(V,j,sets);solve(x,xp,vel,np.ones(len(x)),E,L,B,LB,ce,cb,b0,b1,parts,thick,pin,t0,t1,ps,steps,dt,g,fr,damp);b0,t0=b1,t1;out.append(x.astype('f4').copy())
    return np.array(out)
if __name__=='__main__':
    P,mark=timeline();a=IDX;t=time.time()
    V,F,n,o=sweater();U,G=pants();print('니트',V.shape,F.shape,'바지',U.shape,G.shape,'장면',len(P),round(time.time()-t,1))
    al=np.array([a[k] for k in('torso','near','far','nleg','fleg')])
    wp=np.where(U[:,1]>39)[0];Y=run(U,G,P,al[[0,3,4]],np.array([1.2,1.6,1.6]),[(wp,None)],np.full(len(wp),.5),2e-7,2e-6,short=True);print('바지',round(time.time()-t,1))
    d=neckline(V);cp=np.where(d>-3)[0]
    sets=[(cp,None)];ps=[np.full(len(cp),.28)];hp=np.where((V[:,1]<27)&(abs(V[:,0]-128)<33))[0];sets.append((hp,None));ps.append(np.full(len(hp),.010))
    for s in('near','far'):
        q=REST[s];a=unit(*(q['ha']-q['el']));u=(V-q['ha'])@a;ix=np.where((u>-5)&(np.linalg.norm(V-q['ha'],axis=1)<17))[0];sets.append((ix,s));ps.append(np.full(len(ix),.25))
    def rib(E,L,V):
        m=(V[E[:,0]]+V[E[:,1]])/2;h=(m[:,1]<28)&(abs(m[:,0]-128)<33);flat=abs(V[E[:,0],1]-V[E[:,1],1])/L;return L*np.where(h,1-.10*(1-flat),1)      # 밑단 시보리는 조금 조인다
    X=run(V,F,P,al,np.array([3.2,1.8,1.8,4.6,4.6]),sets,np.concatenate(ps),2e-7,1.2e-6,rib);print('니트',round(time.time()-t,1),np.isnan(X).any(),np.isnan(Y).any())
    np.savez(O+'sim.npz',V=V,F=F,X=X,U=U,G=G,Y=Y,B=np.array([body(j) for j in P]),H=np.array([j['head'] for j in P]),FT=np.array([[j[s]['ft'] for s in('near','far')] for j in P]),mark=mark,n=n,o=o)
