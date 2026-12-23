"""옷을 실제 천처럼 움직인다. 게임 뼈대(rig.json)의 동작 위에 니트와 바지 그물을 걸치고 물리로 계산한다.

좌표는 화면 기준 (x 오른쪽, z 위, d 앞으로), 256칸. 옷본은 앞을 보는 몸에 맞춰 만들고 옆모습에서는 돌려 입힌다.
numba, scikit-image, scipy, pillow가 필요하다. 그림은 draw.py, 게임 시트는 sheets.py가 만든다.
"""
import copy
import os
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from numba import njit
from skimage.measure import marching_cubes
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import poses as M

OUT=Path(os.environ.get('CLOTH_OUT','/tmp/cloth'))
unit=lambda *v:np.array(v,float)/np.linalg.norm(v)
P3=lambda p,d=0:np.array([p[0],236-p[1],d],float)
WIDTH={'front':1.22,'right':.96}                                         # 몸통 폭. poses.VIEW와 같다
DEEP={'front':.78,'right':1.27}                                          # 화면 앞뒤 두께 / 화면 폭
TORSO=((17.2,16.8,15.6,16.4,18.4,14.6,10,9.4),(0,.15,.5,.68,.77,.86,.93,1))
TORSO_SIDE=((17.2,16.8,15.0,14.2,12.8,10.6,9.4,9.4),TORSO[1])
ARM=((7.4,7.4,6.6),(0,.5,1));LEG=((9.6,8.8,7.6),(0,.5,1))
NT,NA,NL=16,10,9
prof=lambda a,n:np.interp(np.linspace(0,1,n),a[1],a[0])
def bez(a,m,b,n):t=np.linspace(0,1,n)[:,None];return a*(1-t)**2+2*m*t*(1-t)+b*t*t
def turn(V):
    """앞을 보는 좌표를 오른쪽을 보는 좌표로"""
    return np.stack([128+V[...,2],V[...,1],128-V[...,0]],-1)

# ── 자세 → 입체 관절
def joints(p):
    view=p['view'];j=dict(view=view,hip=P3(p['hip']),neck=P3(p['neck']),head=P3(p['head']),sq=p['sq']);ax=j['hip']-j['neck'];L=ax@ax;W=WIDTH[view]*p['sq']
    def surf(q):
        """옷 입은 몸통 앞면의 깊이. 몸통 밖이면 0"""
        t=np.clip((q-j['neck'])@ax/L,0,1);r=(np.interp(1-t,TORSO[1],TORSO[0])+3.5)*W;c=np.linalg.norm((q-j['neck']-ax*t)[:2])/r
        return DEEP[view]*r*np.clip(1-c**4,0,1)
    for s,g in(('near',1),('far',-1)):
        q=p[s];hp=P3(q['hip']);ft=P3(q['foot']);sh,el,ha=(P3(q[k]) for k in('sh','el','ha'))
        toe=1.5 if view=='right' else 0;an=ft+np.array([toe-2.5 if toe else 0,5,0]);kn=P3(q['kn']) if q['kn'] is not None else None
        bow=kn*.45+(hp+ft)*.275 if kn is not None else (hp+ft)/2
        if view=='right':
            for v,d in((sh,20),(el,25 if g>0 else 21),(ha,28 if g>0 else 10),(hp,11.6),(bow,11.8),(an,12),(ft,12)):v[2]=g*d
            if 'z' in q:sh[2],ha[2]=g*q['z'][0],g*q['z'][1];el[2]=(sh[2]+ha[2])/2+g*3
        else:
            el[2]=np.sqrt(max(0,15**2-np.hypot(*(el-sh)[:2])**2)+1)-1;ha[2]=el[2]+np.sqrt(max(0,10.8**2-np.hypot(*(ha-el)[:2])**2)+1)-1
            f=surf(el);el[2]=max(el[2],f*.8);f=surf(ha);ha[2]=max(ha[2],f+8*min(1,f/6));bow[2]=2;ft[2]=2
        o=el-(sh+ha)/2;o[:2]*=min(1,5/(np.hypot(*o[:2])+1e-6))
        j[s]=dict(sh=sh,mid=(sh+ha)/2+o*2,el=el,ha=ha,hp=hp,bow=bow*2-(hp+an)/2,an=an,ft=ft+np.array([toe,0,0]))
    return j
def rest(view='front'):
    """옷본을 뜨는 자세: 팔을 비스듬히 내린 기본 자세"""
    p=copy.deepcopy(M.rigged('standing',0));j=joints(p)
    for s,g in(('near',-1),('far',1)):
        q=j[s];q['el']=q['sh']+np.array([g*12.,-11.6,0]);q['ha']=q['sh']+np.array([g*20.6,-19.8,0]);q['mid']=q['sh']*.5+q['ha']*.5
    if view=='right':
        for k in('hip','neck','head'):j[k]=turn(j[k])
        for s in('near','far'):j[s]={k:turn(v) for k,v in j[s].items()}
        j['view']='right'
    return j
def mix(a,b,q):
    if isinstance(a,dict):return {k:mix(a[k],b[k],q) for k in a}
    return a if isinstance(a,str) else a*(1-q)+b*q
def body(j,short=False):
    """몸을 이루는 공의 사슬 [x,z,d,반지름,두께 비율,부위]. 부위: 몸통 0, 팔 1·2, 다리 3·4"""
    v=j['view'];ax=unit(*(j['neck']-j['hip']));a=j['hip']+ax*(13 if short else -4);t=np.linspace(0,1,NT)[:,None];c=a*(1-t)+j['neck']*t
    f=np.clip(((c-j['hip'])@ax+4)/(np.linalg.norm(j['neck']-j['hip'])+4),0,1);R=np.interp(f,(TORSO if v=='front' else TORSO_SIDE)[1],(TORSO if v=='front' else TORSO_SIDE)[0])*WIDTH[v]*j['sq'];o=[(*c[i],R[i],DEEP[v],0) for i in range(NT)]
    for s,w in(('near',1),('far',2)):
        q=j[s];c=bez(q['sh'],q['mid'],q['ha'],NA);r=prof(ARM,NA);o+=[(*c[i],r[i],1,w) for i in range(NA)]
        o.append((*(q['ha']+unit(*(q['ha']-q['el']))*2.6),6.9,1,w));c=bez(q['hp'],q['bow'],q['an'],NL);r=prof(LEG,NL);o+=[(*c[i],r[i],1,w+2) for i in range(NL)]
    return np.array(o)
A=NA+1
PARTS=np.array([(0,NT),(NT,NT+A),(NT+A+NL,NT+2*A+NL),(NT+A,NT+A+NL),(NT+2*A+NL,NT+2*A+2*NL)])     # 몸통, 가까운 팔, 먼 팔, 가까운 다리, 먼 다리

# ── 옷본: 거리장을 그물로 바꾸고 목·소매·밑단을 자른다
def chain(P,C,R,k=1.):
    best=np.full(len(P),1e9);sc=np.array([1,1,1/k]);P=P*sc;C=np.array(C,float)*sc
    for i in range(len(C)-1):
        a,d=C[i],C[i+1]-C[i];q=np.clip((P-a)@d/(d@d+1e-9),0,1);best=np.minimum(best,np.linalg.norm(P-a-q[:,None]*d,axis=1)-(R[i]*(1-q)+R[i+1]*q))
    return best
def smin(a,b,k):h=np.clip(k-abs(a-b),0,None)/k;return np.minimum(a,b)-h*h*k/4
def edges(F):return np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1)
def shell(f,lo,hi,st,cuts):
    ax=[np.arange(l,h,st) for l,h in zip(lo,hi)];G=np.stack(np.meshgrid(*ax,indexing='ij'),-1);v=f(G.reshape(-1,3)).reshape(G.shape[:3])
    V,F,_,_=marching_cubes(v,0,spacing=(st,)*3);V=V+lo
    for _ in range(4):
        nb=np.zeros_like(V);c=np.zeros(len(V));e=edges(F)
        for a,b in((0,1),(1,0)):np.add.at(nb,e[:,a],V[e[:,b]]);np.add.at(c,e[:,a],1)
        V=V*.4+nb/c[:,None]*.6
    for dist,n,where in cuts:                                              # dist>0 인 쪽을 잘라 낸다
        d=dist(V);w=where(V);F=F[~((d>0)&w)[F].any(1)];u,c=np.unique(edges(F),axis=0,return_counts=True);b=np.unique(u[c==1]);b=b[w[b]&(abs(d[b])<2.5*st)];V[b]-=np.outer(d[b],n)
    c=connected_components(coo_matrix((np.ones(len(F)*2),(F[:,[0,1]].ravel(),F[:,[1,2]].ravel())),(len(V),)*2),False)[1];F=F[c[F[:,0]]==np.bincount(c[F].ravel()).argmax()]      # 잘려 나간 조각은 버린다
    u=np.unique(F);m=np.full(len(V),-1);m[u]=np.arange(len(u));V,F=V[u],m[F]
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);return V,F if (n*(V[F].mean(1)-V.mean(0))).sum()>0 else F[:,::-1]
def neckline(V):
    """비스듬한 목둘레까지의 거리. 왼쪽은 목 옆, 오른쪽은 어깨 아래"""
    return np.minimum((V-np.array([136,69,0]))@unit(.36,1,0),V[...,1]-65.5)
REST=rest()
def cuff(s):q=REST[s];return unit(*(q['ha']-q['el']))
def knit():
    zs=np.array([10,20,30,42,54,62,68,74,82.]);Rs=np.array([27,26.5,25.5,24.5,24,24,21,15,13.])
    def f(P):
        d=chain(P,[[128,z,0] for z in zs],Rs,.76)
        for s in('near','far'):
            q=REST[s];d=smin(d,chain(P,[q['sh']-(q['el']-q['sh'])*.25,q['el'],q['ha'],q['ha']+(q['ha']-q['el'])*.9],np.array([11.5,11.6,9.4,8.0])),5)
        return d
    cuts=[(lambda V:21-V[:,1],unit(0,-1,0),lambda V:abs(V[:,0]-128)<33),(neckline,unit(.36,1,0),lambda V:V[:,1]>40)]
    for s in('near','far'):
        q,a=REST[s],cuff(s);cuts.append((lambda V,a=a,q=q:(V-q['ha'])@a+1.2,a,lambda V,a=a,q=q:((V-q['ha'])@a>-6)&(np.linalg.norm(V-q['ha'],axis=1)<20)))
    return shell(f,np.array([70,8,-34.]),np.array([186,90,34.]),1.7,cuts)
def denim():
    def f(P):
        d=np.maximum(chain(P,[[128,52,0],[128,44,0],[128,34,0]],np.array([20.5,21.5,22.5]),.78),20-P[:,1])
        for g in(-1,1):d=smin(d,chain(P,[[128+g*12.2,34,0],[128+g*13.4,22,1],[128+g*15.4,0,1.5]],np.array([11.4,10.9,11.3])),1.2)
        return d
    return shell(f,np.array([92,-6,-32.]),np.array([164,64,32.]),1.7,[(lambda V:V[:,1]-42,unit(0,1,0),lambda V:V[:,1]>30),(lambda V:8.5-V[:,1],unit(0,-1,0),lambda V:V[:,1]<20)])

# ── 물리: 위치 기반 천 계산
@njit(fastmath=True,cache=True)
def solve(x,xp,vel,E,L,B,LB,S,LS,ce,cb,prim0,prim1,parts,thick,pin,pt0,pt1,ps,steps,dt,g,fr,damp):
    n=len(x);p=prim0.copy();old=prim0.copy()
    for s in range(steps):
        a=(s+1)/steps
        for i in range(len(p)):
            for k in range(6):old[i,k]=p[i,k];p[i,k]=prim0[i,k]*(1-a)+prim1[i,k]*a
        for i in range(n):
            for k in range(3):vel[i,k]*=damp
            vel[i,1]-=g*dt
            for k in range(3):xp[i,k]=x[i,k];x[i,k]+=vel[i,k]*dt
        for kind,C,LL,c in((0,E,L,ce),(0,B,LB,cb),(1,S,LS,0.)):
            al=c/dt/dt
            for m in range(len(C)):
                i,j=C[m,0],C[m,1];dx=x[i,0]-x[j,0];dy=x[i,1]-x[j,1];dz=x[i,2]-x[j,2];l=(dx*dx+dy*dy+dz*dz)**.5+1e-9
                if kind==1 and l>=LL[m]:continue
                q=-(l-LL[m])/(2+al)/l*(.6 if kind==1 else 1.)
                x[i,0]+=dx*q;x[i,1]+=dy*q;x[i,2]+=dz*q;x[j,0]-=dx*q;x[j,1]-=dy*q;x[j,2]-=dz*q
        for m in range(len(pin)):
            i=pin[m]
            for k in range(3):x[i,k]+=(pt0[m,k]*(1-a)+pt1[m,k]*a-x[i,k])*ps[m]
        for i in range(n):
            for c in range(len(parts)):
                s0,s1,th=parts[c,0],parts[c,1],thick[c];bd=1e9;b0=b1=b2=v0=v1=v2=0.
                for m in range(s0,s1-1):
                    ks=1/p[m,4];ax,ay,az=p[m,0],p[m,1],p[m,2]*ks;ex,ey,ez=p[m+1,0]-ax,p[m+1,1]-ay,p[m+1,2]*ks-az;px,py,pz=x[i,0]-ax,x[i,1]-ay,x[i,2]*ks-az
                    q=(px*ex+py*ey+pz*ez)/(ex*ex+ey*ey+ez*ez+1e-9);q=min(1.,max(0.,q));nx,ny,nz=px-q*ex,py-q*ey,pz-q*ez;l=(nx*nx+ny*ny+nz*nz)**.5+1e-9;d=l-(p[m,3]*(1-q)+p[m+1,3]*q)
                    if d<bd:
                        bd=d;b0,b1,b2=nx/l,ny/l,nz/l*p[m,4]
                        v0=(p[m,0]-old[m,0])*(1-q)+(p[m+1,0]-old[m+1,0])*q;v1=(p[m,1]-old[m,1])*(1-q)+(p[m+1,1]-old[m+1,1])*q;v2=(p[m,2]-old[m,2])*(1-q)+(p[m+1,2]-old[m+1,2])*q
                if bd<th:
                    h=th-bd;x[i,0]+=b0*h;x[i,1]+=b1*h;x[i,2]+=b2*h
                    tx,ty,tz=x[i,0]-xp[i,0]-v0,x[i,1]-xp[i,1]-v1,x[i,2]-xp[i,2]-v2;dn=tx*b0+ty*b1+tz*b2
                    x[i,0]-=(tx-dn*b0)*fr;x[i,1]-=(ty-dn*b1)*fr;x[i,2]-=(tz-dn*b2)*fr
        for i in range(n):
            for k in range(3):vel[i,k]=(x[i,k]-xp[i,k])/dt
def frame(j):y=unit(*(j['neck']-j['hip']));return np.stack([np.array([y[1],-y[0],0]),y,np.array([0,0,1.])]),j['neck']
def spin(a,b):a,b=unit(*a),unit(*b);v=np.cross(a,b);K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+a@b+1e-3)
def pinned(V,j,base,sets):
    """옷깃과 밑단은 몸통을, 소매 끝은 손목을 따라간다"""
    o=[]
    for ix,s in sets:
        if s is None:A0,a=frame(j);B0,b=frame(base);o.append((V[ix]-b)@B0.T@A0+a)
        elif s.endswith('leg'):q,r=j[s[:-3]],base[s[:-3]];o.append((V[ix]-r['an'])@spin(r['an']-r['bow'],q['an']-q['bow']).T+q['an'])
        else:q,r=j[s],base[s];o.append((V[ix]-r['ha'])@spin(r['ha']-r['el'],q['ha']-q['el']).T+q['ha'])
    return np.concatenate(o)
def stride(j):
    """벌린 다리만큼 바지가 늘고 굽힌 만큼 줄어드는 정도 [가까운 다리, 먼 다리]"""
    return np.array([np.clip((np.linalg.norm(j[s]['hp']-j[s]['an'])/25-1)/.4,-.6,1) for s in('near','far')])
def garment(name):
    """그물, 고정할 점과 세기, 몸과의 간격, 옷감 성질"""
    if name=='denim':
        V,F=denim();w=np.where(V[:,1]>39)[0];seat=np.where((V[:,1]>29)&(V[:,1]<=39))[0];h=[np.where((V[:,1]<11)&((V[:,0]-128)*g>0))[0] for g in(-1,1)];return dict(V=V,F=F,sets=[(w,None),(seat,None),(h[0],'nearleg'),(h[1],'farleg')],ps=np.r_[np.full(len(w),.5),np.full(len(seat),.06),np.full(len(h[0])+len(h[1]),.05)],thick=np.array([1.2,1.6,1.6]),parts=PARTS[[0,3,4]],short=True,ce=2e-7,cb=2e-6,hem=0)
    V,F=knit();c=np.where(neckline(V)>-3)[0];h=np.where((V[:,1]<27)&(abs(V[:,0]-128)<33))[0];sets=[(c,None),(h,None)];ps=[np.full(len(c),.28),np.full(len(h),.010)]
    for s in('near','far'):q=REST[s];ix=np.where(((V-q['ha'])@cuff(s)>-5)&(np.linalg.norm(V-q['ha'],axis=1)<17))[0];sets.append((ix,s));ps.append(np.full(len(ix),.25))
    return dict(V=V,F=F,sets=sets,ps=np.concatenate(ps),thick=np.array([3.2,1.8,1.8,4.6,4.6]),parts=PARTS,short=False,ce=2e-7,cb=6e-7,hem=.10)
def longer(name,V):
    """옆모습은 먼 팔을 앞으로 뻗어서 그만큼 먼 소매를 길게 뜬다. 바지는 보폭만큼 늘어날 수 있는 길이"""
    V=V.copy()
    if name=='denim':V[:,1]-=np.clip(31-V[:,1],0,None)*.4;return V
    q=REST['far'];t=(V-q['sh'])@cuff('far')-3;s=(V[:,0]-128)>17+(74-V[:,1])*.36;V+=np.outer(np.clip(t,0,None)*.32*s,cuff('far'));return V
SUB=1/840                                                                 # 한 걸음의 길이(초)
def run(name,clip):
    """clip: [(관절, 이 장면까지 걸리는 초)...]. 장면마다 그물의 점 위치를 돌려준다."""
    g=garment(name);V,F=g['V'],g['F'];view=clip[0][0]['view'];base=rest(view);e=edges(F);op=np.concatenate([F[:,2],F[:,0],F[:,1]]);o=np.lexsort((e[:,1],e[:,0]));e,op=e[o],op[o];same=(e[1:]==e[:-1]).all(1)
    E=np.unique(e,axis=0);B=np.stack([op[:-1][same],op[1:][same]],1);side=view=='right';G=longer(name,V) if side else V;size=lambda q:np.linalg.norm(G[q[:,0]]-G[q[:,1]],axis=1);L,LB=size(E),size(B)
    if g['hem']:                                                          # 밑단 시보리는 조금 조인다
        m=(V[E[:,0]]+V[E[:,1]])/2;L=L*np.where((m[:,1]<30)&(abs(m[:,0]-128)<33),1-g['hem']*(1-abs(V[E[:,0],1]-V[E[:,1],1])/L),1)
    # 버팀줄: 도톰한 천이 얇은 종이처럼 접혀 겹치지 않게, 가까워지는 것만 막는다
    r=np.random.default_rng(3);S=cKDTree(V).query_pairs(9.5,output_type='ndarray');l=size(S);S=S[l>6.5];n=np.zeros_like(V);fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    for k in range(3):np.add.at(n,F[:,k],fn)
    n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;S=S[(n[S[:,0]]*n[S[:,1]]).sum(1)>.55];S=S[r.permutation(len(S))[:len(V)*3]];LS=size(S)*.88
    p=r.permutation(len(E));E,L=E[p],L[p];p=r.permutation(len(B));B,LB=B[p],LB[p]
    x,V0=(turn(G),turn(V)) if view=='right' else (V.copy(),V.copy());xp=x.copy();vel=np.zeros_like(x);out=[];pin=np.concatenate([a for a,_ in g['sets']]);thick=g['thick']+(np.array([1.3,0,0,0,0]) if side and name=='knit' else 0);b0=body(base,g['short']);t0=pinned(V0,base,base,g['sets'])
    grow=None
    if side and name=='denim':                                            # 디딘 다리의 바짓단은 원래 길이, 뻗은 다리는 그만큼 길게
        short=lambda q:np.linalg.norm(V[q[:,0]]-V[q[:,1]],axis=1);leg=lambda q:(V[q].mean(1)[:,0]>128).astype(int);grow=[(a.copy(),short(q),leg(q)) for a,q in((L,E),(LB,B))]
    first=clip[0][0];lead=[(mix(base,first,min(1,i/40)**2*(3-2*min(1,i/40))),1/60) for i in range(1,76)]
    for i,(j,sec) in enumerate(lead+clip):
        n=max(1,round(sec/SUB));b1=body(j,g['short']);t1=pinned(V0,j,base,g['sets'])
        if grow:k=stride(j);L,LB=(a*k[w]+b*(1-k[w]) for a,b,w in grow)
        solve(x,xp,vel,E,L,B,LB,S,LS,g['ce'],g['cb'],b0,b1,g['parts'],thick,pin,t0,t1,g['ps'],n,SUB,2400.,.12,.992);b0,t0=b1,t1
        if i>=len(lead):out.append(x.astype('f4').copy())
    return V,F,np.array(out)

# ── 게임에서 쓰는 동작
MS=.280/12
def clips():
    """이름 → [(뼈대 동작, 장면, 초)...]. 몸은 같은 장면을 poses.rigged로 그린다."""
    out={};hold=lambda c,i,n,t:[(c,i,t)]*n
    for r in range(1,5):
        c='dance%d'%r;t=.360/12 if r==4 else MS;go=[(c,i,t) for i in range(12)]+hold(c,11,6,t*2)+hold(c,11,10,.05)
        back=[('recover',i,MS) for i in range(12)] if r==4 else [(c,i,MS) for i in range(10,-1,-1)]+[(c,0,MS)]
        out[c]=go+back+hold(back[-1][0],back[-1][1],6,MS*2)
    out['walk']=[('walk',i%24,1/24) for i in range(96)]
    out['archer']=hold('archer',0,12,1/24)+[('archer',i,1.9/24) for i in range(24)]
    out['sweep-start']=hold('sweep-start',0,8,1/24)+[('sweep-start',i,1/24) for i in range(24)]
    return out
if __name__=='__main__':
    from multiprocessing import Pool
    OUT.mkdir(parents=True,exist_ok=True);garment('denim');jobs=[(g,c) for c in clips() for g in('knit','denim')];jobs=[q for q in jobs if len(sys.argv)<2 or q[1] in sys.argv[1:]]
    def work(q):
        V,F,X=run(q[0],[(joints(M.rigged(c,i)),t) for c,i,t in clips()[q[1]]]);np.savez(OUT/f'{q[1]}-{q[0]}.npz',V=V,F=F,X=X);v=np.linalg.norm(np.diff(X,axis=0),axis=2).mean(1);return q,X.shape,bool(np.isnan(X).any()),v.max().round(2),v[-1].round(3)
    with Pool(4) as pool:
        for r in pool.imap_unordered(work,jobs):print(*r)
