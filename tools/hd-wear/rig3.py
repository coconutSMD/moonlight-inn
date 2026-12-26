"""서 있는 그림 한 장(여섯 방향)만 받고 동작 24칸을 만든다. 팔이나 다리가 움직이는 모든 부위에 쓴다: 상의, 외투, 장갑, 하의, 원피스, 신발.

kit3.py add에 그림을 한 장만 주면 이 길로 간다. 따로 볼 때: python tools/hd-wear/rig3.py 이름 [그림.png]
새로 그리지 않는다. 받은 앞모습과 비스듬한 앞모습을 몸통·소매·다리 조각으로 갈라, 받은 몸 동작의 관절(tween3.JOINT)을 따라 옮긴다.
결과는 동작 판을 받은 것과 똑같은 자리에 둔다. 그 뒤의 도트 변환, 사이 장면, 겹 나누기는 다른 옷과 같다.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes,distance_transform_edt as E,gaussian_filter,grey_closing,label,map_coordinates,minimum_filter,watershed_ift
import tween3 as T,tee3
from tween3 import XX,YY,BASE,grow,opened,closed,fine,spread
PLATES=tee3.ACTS;KEYS=[(a,i) for a in PLATES for i in range(6)];NONE=np.zeros((512,512),bool)
STAND=lambda key:('stand',0 if T.view(key)=='front' else 1)
J=lambda key:{k:np.array(v,float) for k,v in T.JOINT[key].items()}
ease=lambda v:(lambda k:k*k*(3-2*k))(np.clip(v,0,1))
def torso(src,dst):
    """목적지 점이 서 있는 몸통의 어디인지(기울기와 높이만 따라간다)"""
    (a,b),(p,q)=src['t'],dst['t'];u,v=b-a,q-p;k=np.hypot(*u)/np.hypot(*v);w=np.arctan2(u[1],u[0])-np.arctan2(v[1],v[0]);c,s=np.cos(w),np.sin(w);x,y=XX-p[0],YY-p[1];e=v/np.hypot(*v);h=x*e[0]+y*e[1];g=-x*e[1]+y*e[0];d=u/np.hypot(*u);return a[1]+h*k*d[1]+g*d[0],a[0]+h*k*d[0]-g*d[1]
def tube(P,Q):
    """목적지 점이 서 있는 팔다리의 어디인지. 가운데 선을 따라간 자리와 옆으로 벗어난 만큼을 그대로 옮긴다. 뿌리에서 잰 길이와 옆으로 벗어난 거리도 준다"""
    P,Q=T.curve(P,14),T.curve(Q,14);keep=np.r_[True,np.hypot(*np.diff(Q,axis=0).T)>.01];P,Q=P[keep],Q[keep]
    d=np.diff(Q,axis=0);n=np.hypot(*d.T);d/=n[:,None];r=np.diff(P,axis=0);m=np.hypot(*r.T);r/=np.maximum(m,1e-6)[:,None];run=np.r_[0,np.cumsum(m)];best=np.full(XX.shape,1e9);I=np.zeros(XX.shape,int);U=np.zeros(XX.shape)
    for k in range(len(d)):
        t=((XX-Q[k,0])*d[k,0]+(YY-Q[k,1])*d[k,1])/n[k];lo,hi=(-9 if k==0 else 0),(9 if k==len(d)-1 else 1);t=t.clip(lo,hi);v=np.hypot(XX-Q[k,0]-t*n[k]*d[k,0],YY-Q[k,1]-t*n[k]*d[k,1])
        if k in(0,len(d)-1):v=np.where((t<0)|(t>1),np.hypot(XX-Q[k+(k>0),0],YY-Q[k+(k>0),1]),v)
        b=v<best;best[b]=v[b];I[b]=k;U[b]=t[b]
    # 마디가 꺾이는 곳의 방향을 부드럽게 잇는다
    A=lambda e:np.vstack([e[:1],(e[1:]+e[:-1])/2,e[-1:]]);dn,rn=A(d),A(r);c=U.clip(0,1)[...,None];e=dn[I]*(1-c)+dn[I+1]*c;f=rn[I]*(1-c)+rn[I+1]*c;f/=np.hypot(f[...,0],f[...,1])[...,None]
    qx,qy=Q[I,0]+U.clip(0,1)*n[I]*d[I,0],Q[I,1]+U.clip(0,1)*n[I]*d[I,1];ox,oy=XX-qx,YY-qy;e/=np.hypot(e[...,0],e[...,1])[...,None];h=ox*e[...,0]+oy*e[...,1];g=-ox*e[...,1]+oy*e[...,0]
    px,py=P[I,0]+U.clip(0,1)*m[I]*r[I,0],P[I,1]+U.clip(0,1)*m[I]*r[I,1];return (py+h*f[...,1]+g*f[...,0],px+h*f[...,0]-g*f[...,1]),run[I]+U*m[I],g
mix=lambda a,b,w:tuple(p*(1-w)+q*w for p,q in zip(a,b))
at=lambda m,f:map_coordinates(m.astype(float),f,order=1,mode='constant')
class Wear:
    """서 있는 옷 한 벌을 조각낸 것. p는 몸통 t, 소매 n f, 다리 l r"""
    def __init__(s,name,src):
        s.name,s.src=name,src;s.slot=T.kind_of(name)['slot'];s.c,s.m=T.cloth(name,src);s.J=J(src);s.body=T.limbs(src);s.code=T.codes(src);s.man=s.code!=4;s.front=T.view(src)=='front';lum=s.c.astype(float).sum(-1)/3;v=lum[s.m];s.ink=np.median(s.c[s.m][v<=np.percentile(v,4)],0);s.base=np.median(v);s.lum=lum
        s.p={k:NONE.copy() for k in 'tnflr'};s.trunk=((s.code==1)|(s.code==0))&~np.any([s.body[k] for k in 'nflr'],0);s.dark=(lum<s.base*.62) if s.base>60 else (lum<np.percentile(v,12))
        if s.slot in('shoes','gloves'):
            a,b=T.MOVING[s.slot];q=[np.min([T.far(s.J[k][i],s.J[k][i+1]) for i in T.BONES[k]],0) for k in(a,b)];s.p[a]=s.m&(q[0]<=q[1]);s.p[b]=s.m&(q[0]>q[1])
        elif s.slot=='bottom':s.legs(s.m)
        else:s.sleeves()
    def legs(s,m):
        """바지면 두 다리로 가른다. 치마는 한 자락이다"""
        low=m&(YY>s.J['l'][1][1]-8);gap=T.skirt(s.name) if s.name else False;s.skirt=gap
        mid=lambda y:np.interp(y,[s.J['l'][0][1],s.J['l'][2][1]],[(s.J['l'][0][0]+s.J['r'][0][0])/2,(s.J['l'][2][0]+s.J['r'][2][0])/2+(0 if s.front else 14)])
        if gap:s.p['t']=m.copy();return
        # 두 다리가 갈라지는 선: 가운데 근처에서 가장 어두운 길
        cut=mid(YY[:,0]);x=np.arange(-34,35);cost=np.stack([np.where(s.m[y,(cut[y]+x).round().astype(int).clip(0,511)],s.lum[y,(cut[y]+x).round().astype(int).clip(0,511)],0) for y in range(512)]);cost=gaussian_filter(cost,(3,1.5))/max(s.base,1)+abs(x)*.008;top=int(s.J['l'][0][1]);best=cost.copy();back=np.zeros(cost.shape,int)
        for y in range(top+1,512):
            q=np.stack([np.pad(best[y-1],1,constant_values=9e9)[k:k+len(x)] for k in range(3)]);j=q.argmin(0);best[y]=cost[y]+q.min(0);back[y]=j-1
        k=int(best[470].argmin());line=np.zeros(512);line[470:]=cut[470:]+x[k]
        for y in range(470,top,-1):line[y]=cut[y]+x[k];k=int(np.clip(k+back[y][k],0,len(x)-1))
        line[:top+1]=line[top+1];s.p['l']=m&(XX<=line[:,None]);s.p['r']=m&~s.p['l']
    def sleeves(s):
        """소매와 몸통을 가른다. 옷의 어두운 선을 경계로 삼는다. 팔을 덮지 않는 옷은 소매가 없다"""
        wall=np.clip((grey_closing(np.where(s.m,s.lum,255),size=(17,17))-np.where(s.m,s.lum,255))*.9*min(4,160/max(s.base,20)),0,255).astype('uint8');wall[~s.m]=255;mark=np.zeros(s.m.shape,'int16');limb=NONE.copy();s.has=[]
        for i,k in enumerate('nf'):
            b=s.body[k];_,a,_=tube(s.J[k],s.J[k]);up=b&(a>25)&(a<75)&(E(b)>5)
            if up.sum()<60 or (up&s.m).sum()<up.sum()*.45:continue
            limb|=b;s.has.append(k);mark[s.m&(E(b)>(9 if k=='n' or s.front else 5))&(a>18)]=i+2
        t=s.trunk|(s.body['f']&~s.body['f'] );far_=np.min([E(~s.body[k])  for k in s.has],0) if s.has else np.full(s.m.shape,99.);mark[s.m&(mark==0)&t&(far_>(26 if s.front else 24))]=1
        if not s.front:mark[s.m&(mark==0)&t&(E(~s.body['n'])>24)&(E(t|s.body['n'])>7)]=1
        mark[s.m&(mark==0)&(YY>s.J['t'][1][1]-12)&(far_>14)]=1;mark[~s.m]=99;z=watershed_ift(wall,mark,structure=np.ones((3,3))) if s.has else np.ones(s.m.shape,int);z[~s.m]=0
        for i,k in enumerate('nf'):
            q=(z==i+2);w,_=label(q,np.ones((3,3)));n=np.bincount(w.ravel());n[0]=0
            if q.any():s.p[k]=n[w]>max(200,n.max()*.2)
        s.p['t']=s.m&~s.p['n']&~s.p['f']
        for k in s.has:                                                                          # 어깨 바깥으로 넘어간 깃은 소매와 함께 움직인다
            x=XX<s.J[k][0][0] if k=='n' else XX>s.J[k][0][0];q=s.p['t']&x&~grow(s.trunk,5)&(YY<200);s.p[k]|=q;s.p['t']&=~q
        s.whole()
    def whole(s):
        """소매나 팔에 가렸던 몸통을 채운다"""
        m=s.p['t'].copy();c=s.c.astype(float).copy();arms=grow(s.p['n']|s.p['f']|s.body['n']|s.body['f'],8);rows=[np.nonzero(r)[0] for r in m];fill=NONE.copy();ys=[y for y in range(512) if len(rows[y])>20]
        low=minimum_filter(np.where(s.m,s.lum,255),7);mean=gaussian_filter(np.where(s.m,s.lum,0),12)/np.maximum(gaussian_filter(s.m*1.,12),.01);ink=low<mean*.72                 # 소매와 몸통 사이에 선이 그려진 옷인지(망토는 선이 없다). 번진 그림의 선도 알아보게 둘레보다 어두운지로 본다
        line=max((float(ink[e].mean()) for k in s.has for e in[grow(s.p[k],4)&grow(m,4)&s.m&(YY>135)] if e.any()),default=0);s.seam=dict.fromkeys('nf',line>.2)
        if ys:
            Y=np.array(ys);lo=np.array([rows[y][0] for y in ys],float);hi=np.array([rows[y][-1] for y in ys],float);trunk=grow(s.trunk,6);hid=NONE.copy()
            for v,sg in((lo,-1),(hi,1)):                                                         # 옆선: 팔에 가리지 않은 아랫단에서 겨드랑이까지 곧게 잇는다. 몸통보다 좁아지지는 않는다
                edge=np.array([(np.nonzero(trunk[y])[0][0 if sg<0 else -1] if trunk[y].any() else np.nan) for y in ys],float);edge=np.interp(Y,Y[~np.isnan(edge)],edge[~np.isnan(edge)]) if (~np.isnan(edge)).any() else v
                near_=np.array([arms[y,max(0,int(b)-3):int(b)+4].any() for y,b in zip(ys,v)]);k=len(ys)
                while k>0 and not near_[k-1]:k-=1
                k=min(k+3,len(ys)) if k<len(ys) else k;pit=130;end=(Y[k],np.median(v[k:k+6])) if k<len(ys) else (Y[-1],(max if sg>0 else min)(edge[-1],np.median(v[-8:])));x0=float(np.interp(pit,Y,edge));g=np.interp(Y,[pit,max(end[0],pit+1)],[x0,end[1]]);g=np.maximum(g,edge) if sg>0 else np.minimum(g,edge)
                turn=(np.arange(len(ys))<k)&(Y>=pit)&near_.any();v[turn]=gaussian_filter(np.where(turn,g,v),4)[turn]
                for y,q,b in zip(ys,turn,v):
                    if q:
                        if sg>0:m[y,int(b)+1:]=False
                        else:m[y,:int(b)]=False
            for y,a,b in zip(ys,lo,hi):fill[y,int(a):int(b)+1]=True
        new=fill&~m&arms;seam=m&(grow(s.p['n']|s.p['f'],10)|grow(s.body['n']&~s.p['n'],7)&s.dark)&(YY>125);new|=seam;core=m&~seam&(E(m)>8)&~grow(s.p['n']|s.p['f']|s.body['n'],9)&~s.dark
        lit=core&(s.lum>=.84*np.median(s.lum[core])) if core.any() else core;core=lit if lit.sum()>core.sum()*.4 else core                   # 소매 밑의 그늘을 넓게 번지게 하지 않는다
        if new.any() and core.any():i=E(~core,return_distances=False,return_indices=True);c[new]=s.c[i[0],i[1]][new]
        m=m|new;c[grow(new,3)&m&(E(m)<=6.5)&(YY>118)]=s.ink;s.tc,s.tm=c,m
def biggest(m):z,_=label(m);n=np.bincount(z.ravel());n[0]=0;return z==n.argmax() if n.any() else m
def lay(w,c,m,f,over,man=None,fit=None,rim=None):
    """조각 하나를 옮긴다. over는 이 조각이 덮어야 할 몸의 자리: 옮긴 몸과 받은 몸의 굵기가 조금 달라 옷 바깥으로 비치는 살을 옷으로 메운다.
    rim은 둘레에 외곽선을 새로 두를 자리다(돌아간 소매나 바지통의 선이 끊기지 않게)"""
    g=at(gaussian_filter(m.astype(float),.7),f)>.5;g=g if fit is None else g&fit
    if not g.any():return None
    v=fine(spread(c,m),f);q=opened(binary_fill_holes(closed(g,4)),2.5)|(g&grow(opened(g,2.5),2));q=q if rim is None else biggest(q);man=w.man if man is None else man;bare=man&~m;miss=over&~q&((at(E(~m),f)<at(E(~bare),f)+1)&((at(man,f)<.5)|(at(E(~m),f)<4))|(rim is not None)&(w.slot!='bottom')&(at(w.m,f)>.5))&((w.slot!='bottom')|(at(w.m&~m,f)<.5))&grow(q,34)
    if miss.any():q=opened(closed(q|miss,3),2)
    if rim is not None:q=gaussian_filter(q.astype(float),2.6)>.5
    n=q&~g
    if n.any():
        n|=g&(E(g)<=8)&(E(q)>6.5)&grow(n,9);deep=g&(E(g)>9)&(np.abs(v-w.ink).sum(-1)>60);i=E(~(deep if deep.any() else g),return_distances=False,return_indices=True);v[n]=v[i[0],i[1]][n];v[n&(E(q)<=6.5)&(True if rim is None else rim)]=w.ink
    if rim is not None:v[rim&q&(E(q)<=5.5)]=w.ink
    return v,q
def scene(w,key):
    """동작 한 칸: (그림, 옷인 곳)"""
    dst=J(key);front=T.view(key)=='front';ref=T.picture(key[0])[key[1]];limbs=T.limbs(key);code=T.codes(key);body=(code==1)|(code==0);out=np.zeros((512,512,3));on=NONE.copy();trunk=torso(w.J,dst)
    def put(a,keep=None):
        if a is None:return NONE
        v,m=a;m=m if keep is None else m&keep;out[m]=v[m];on[m]=True;return m
    twin={'f':'n','r':'l'}                                                                       # 비스듬한 모습에서 몸에 가려 잘 안 보이는 먼 쪽은 가까운 쪽의 그림을 쓴다
    if w.slot in('top','outer','onepiece'):
        def U():
            """몸통이 서 있는 그림의 어디인지. 원피스의 치마는 두 다리 가운데를 따라가고, 다리를 벌리면 조금 퍼진다"""
            if w.slot!='onepiece':return trunk
            m=lambda j,i:(j['l'][i]+j['r'][i])/2;f,a,_=tube(np.array([m(w.J,i) for i in range(3)]),np.array([m(dst,i) for i in range(3)]));wide=np.clip(abs(dst['r'][1][0]-dst['l'][1][0])/abs(w.J['r'][1][0]-w.J['l'][1][0]),1,1.5)-1;u=mix(trunk,f,ease(a/70)*.6);h=m(w.J,0)[0];return u[0],h+(u[1]-h)/(1+wide*ease(a/90))
        S={};edge=body&~limbs['l']&~limbs['r'];t=lay(w,w.tc,w.tm,U(),edge,man=w.trunk|w.body['l']|w.body['r'])
        for k in 'nf':
            q='n' if k=='f' and not front and 'n' in w.has else k
            if q in w.has:f,a,_=tube(w.J[q],dst[k]);S[k]=lay(w,w.c,w.p[q],f,limbs[k],rim=(a>30)&(~NONE if w.seam[q] or not t else ~grow(t[1],3)))
        bare={}
        for k in 'nf':                                                                           # 소매 밖으로 나온 맨팔과 손은 몸통 앞에 있다
            b=limbs[k]&~(S[k][1] if S.get(k) else NONE)
            if not front and k=='f':h=tee3.HAND.get(key,{}).get(1);b=limbs[k]&(np.hypot(XX-h[0],YY-h[1])<=h[2]+7) if h else NONE
            bare[k]=opened(b,3) if b.any() else b
        if not front and S.get('f'):                                                              # 몸 뒤로 간 먼 소매: 팔이 보이는 둘레만 남기고 선을 다시 두른다
            v,m=S['f'];m=m&grow(limbs['f'],14);v[m&(E(m|grow(t[1],2) if t else m)<=5.5)]=w.ink;put((v,m),~bare['f'])
        put(t,~bare['n']&~bare['f'])
        for k in ('f','n') if front else ('n',):
            if S.get(k):
                r=dst[k][0];pad=w.m&(np.hypot(XX-w.J[k][0][0],YY-w.J[k][0][1])<44);g=lay(w,w.c,pad,trunk,NONE)       # 팔이 돌 때 어깨에서 벌어지는 자리에 서 있을 때의 어깨를 한 겹 깔아 둔다
                if g:put(g,~on&~bare[k]&closed(on|S[k][1],16))
                put(S[k],~(bare['n' if k=='f' else 'f'] if front else NONE))
        if not front:on&=~(bare['f']&~(S['n'][1] if S.get('n') else NONE))
    elif w.slot=='bottom':
        if w.skirt:
            f,a,_=tube(np.array([(w.J['l'][k]+w.J['r'][k])/2 for k in range(3)]),np.array([(dst['l'][k]+dst['r'][k])/2 for k in range(3)]));h=(w.J['l'][0][0]+w.J['r'][0][0])/2;k=np.clip(abs(dst['r'][1][0]-dst['l'][1][0])/abs(w.J['r'][1][0]-w.J['l'][1][0]),1,1.25);u=mix(trunk,f,ease(a/70)*.4);u=(u[0],h+(u[1]-h)/(1+(k-1)*ease(a/90)));put(lay(w,w.c,w.m,u,body|limbs['l']|limbs['r']))
        else:
            for k in 'rl':
                f,a,side=tube(w.J[k][:3],dst[k][:3]);_,s,v=tube(w.J[k][:3],w.J[k][:3]);leg=w.p[k]&(s>30);hem=np.percentile(s[leg],96) if leg.any() else 60;lo,hi=(np.array([np.percentile(v[leg&(s>=q)&(s<q+12)],z) if (leg&(s>=q)&(s<q+12)).sum()>30 else np.nan for q in range(30,150,12)]) for z in(1,99));ok=~np.isnan(lo);q=np.arange(30,150,12)+6
                lo,hi=(np.interp(a,q[ok],b[ok]) if ok.any() else np.zeros_like(a) for b in(lo,hi));room=6+70*(1-ease(a/64));fit=(side>lo-room)&(side<hi+room);u=mix(trunk,f,ease((a+6)/52));g=lay(w,w.c,w.p[k],u,(limbs[k]|body)&(a<hem-5),fit=fit,rim=a>44)              # 다리가 엇갈릴 때 허리에서 늘어난 천이 다리 옆으로 번지지 않게 한다
                if not g:continue
                put(g,~limbs['l'] if k=='r' and not front else None)
            hole=closed(on,14)&~on&(YY<max(dst['l'][0][1],dst['r'][0][1])+34);i=E(~on,return_distances=False,return_indices=True);out[hole]=out[i[0],i[1]][hole];on|=hole
    else:
        for k in 'rl' if w.slot=='shoes' else 'fn':
            q=twin[k] if k in twin and not front and w.p[twin[k]].sum()>200 else k
            if not w.p[q].any():continue
            f,a,_=tube(w.J[q][1:] if w.slot=='shoes' else w.J[q],dst[k][1:] if w.slot=='shoes' else dst[k]);keep=~NONE
            if k in 'fr' and not front:keep=grow(limbs[k],12)&~(((code==1)&(E(code==1)>3))&~limbs[k])&~limbs['n' if k=='f' else 'l']                 # 몸통이나 앞다리 뒤로 간 쪽
            put(lay(w,w.c,w.p[q],f,limbs[k]),keep)
    on=opened(on,2.5);z,_=label(on);q=np.bincount(z.ravel());q[0]=0;on&=q[z]>200;o=ref.copy();o[on]=out[on].clip(0,255).round().astype('uint8');return o,on
_W={}
def job(a):
    name,key=a;src=STAND(key)
    if (name,src) not in _W:_W[name,src]=Wear(name,src)
    return scene(_W[name,src],key)[0]
def cells(name):
    with ProcessPoolExecutor(4) as pool:return dict(zip(KEYS,pool.map(job,[(name,k) for k in KEYS],chunksize=6)))
def main(name):
    got=cells(name)
    for act,f in PLATES.items():d=BASE/act/'wear';d.mkdir(parents=True,exist_ok=True);Image.fromarray(np.concatenate([np.concatenate([got[act,k+h] for h in range(3)],1) for k in(0,3)])).save(d/f'{name}-{f}.png',optimize=True)
    return 'rig'
def look(name,to):
    """받은 동작 판이 있으면 위아래로 견준다"""
    got=cells(name);rows=[]
    for r in range(4):
        ks=KEYS[r*6:r*6+6];rows.append(np.concatenate([got[k][::2,::2] for k in ks],1));p=BASE/ks[0][0]/f'wear/{name}-{PLATES[ks[0][0]]}.png'
        if p.exists():rows.append(np.concatenate([T.picture(k[0],name)[k[1]][::2,::2] for k in ks],1))
    Image.fromarray(np.concatenate(rows)).save(to)
if __name__=='__main__':look(sys.argv[1],sys.argv[2]) if len(sys.argv)>2 else print(main(sys.argv[1]))
