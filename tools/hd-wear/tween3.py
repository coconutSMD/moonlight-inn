"""받은 동작 그림 사이를 잇는 장면을 만든다. 새로 그리지 않고, 앞뒤 두 장의 팔·다리·몸통 조각을 관절을 따라 같은 자세로 옮겨 잇는다.

관절 자리(JOINT)는 받은 몸 그림(한 칸 512px)에서 잰 값이다. 옷도 같은 관절로 옮기므로 새 옷을 받아도 고칠 것이 없다.
frames(pose)가 게임 시트의 장면 목록이고, body(pose)와 wear(pose, 옷)이 장면마다의 몸 번호 판과 옷 그림을 돌려준다.
"""
import numpy as np
from functools import lru_cache
from PIL import Image
from scipy.ndimage import binary_closing,binary_dilation,binary_erosion,binary_fill_holes,binary_opening,distance_transform_edt as E,gaussian_filter,grey_closing,label,map_coordinates,watershed_ift
import body3,wear3
from sheets3 import ROOT,G,FOOT,MID,mannequin
BASE=ROOT/'art/player/base3';SIZE=512
SHEET={'walk':'front-right','sweep':'front-right','dance':'front','jump-archery':'front-and-right'}
# 몸통(목 가운데, 배 끝), 왼쪽(가까운) 팔(어깨, 팔꿈치, 손), 오른쪽(먼) 팔, 왼쪽 다리(엉덩이, 무릎, 발목, 발끝), 오른쪽 다리
def pose(t,n,f,l,r):return dict(t=t,n=n,f=f,l=l,r=r)
STILL=dict(l=[(170,330),(165,390),(160,450),(225,458)],r=[(270,330),(272,390),(275,450),(355,458)]);AIM=dict(l=[(165,330),(160,390),(155,450),(215,460)],r=[(270,330),(275,390),(278,450),(355,460)])
JOINT={
 ('stand',0):pose([(256,65),(256,335)],[(160,130),(130,215),(118,300)],[(352,130),(382,215),(394,300)],[(198,325),(195,375),(198,430),(160,455)],[(314,325),(317,375),(314,430),(352,455)]),
 ('stand',1):pose([(240,65),(238,345)],[(162,128),(126,206),(103,300)],[(303,122),(338,196),(367,284)],**STILL),                     # 비스듬히 선 모습. 한 장으로 동작을 만들 때(rig3.py)의 본
 ('walk',0):pose([(240,60),(238,340)],[(160,135),(125,205),(85,283)],[(320,150),(355,205),(388,260)],[(225,335),(238,390),(252,447),(330,457)],[(210,330),(165,370),(142,402),(195,460)]),
 ('walk',1):pose([(240,60),(238,340)],[(160,135),(145,210),(122,285)],[(320,150),(345,225),(358,285)],[(180,330),(182,390),(180,450),(250,460)],[(300,325),(308,365),(300,402),(365,407)]),
 ('walk',2):pose([(240,60),(238,345)],[(160,135),(170,215),(228,270)],[(320,150),(325,215),(312,280)],[(180,330),(155,390),(125,452),(205,462)],[(290,330),(325,385),(355,435),(415,425)]),
 ('walk',3):pose([(240,60),(238,345)],[(165,145),(190,215),(262,264)],[(320,150),(230,215),(130,272)],[(185,330),(145,375),(108,405),(163,455)],[(280,330),(285,390),(290,447),(368,460)]),
 ('walk',4):pose([(240,60),(238,340)],[(160,135),(145,210),(122,285)],[(320,150),(345,225),(358,283)],[(210,325),(182,365),(143,388),(160,445)],[(265,330),(262,390),(260,449),(335,462)]),
 ('walk',5):pose([(240,60),(238,340)],[(160,135),(125,205),(85,282)],[(320,150),(355,205),(388,260)],[(230,330),(262,390),(292,447),(362,458)],[(200,330),(175,390),(150,450),(225,463)]),
 **{('sweep',i):pose([(240,60),(238,345)],[(163,135),e,h],[(325,135),p,q],**STILL) for i,(e,h,p,q) in enumerate([((125,215),(185,293),(345,200),(268,240)),((135,225),(215,285),(350,195),(295,228)),((143,220),(240,285),(350,195),(302,215)),((147,220),(265,275),(355,185),(322,200)),((165,215),(313,266),(345,160),(347,180)),((195,215),(355,257),(345,155),(357,174))])},
 ('dance',0):pose([(256,65),(256,335)],[(175,135),(135,160),(92,180)],[(340,130),(372,215),(394,295)],[(198,318),(178,372),(160,425),(118,437)],[(315,325),(318,375),(317,430),(352,455)]),
 ('dance',1):pose([(268,66),(253,335)],[(182,145),(132,160),(153,110)],[(340,140),(380,200),(427,225)],[(178,300),(140,330),(103,360),(66,302)],[(280,325),(278,375),(277,430),(310,455)]),
 ('dance',2):pose([(253,65),(253,335)],[(172,130),(142,215),(119,296)],[(335,130),(372,195),(283,190)],[(200,320),(196,375),(195,430),(158,455)],[(315,318),(335,372),(352,425),(395,440)]),
 ('dance',3):pose([(241,66),(256,335)],[(170,145),(125,180),(80,212)],[(325,130),(357,180),(282,175)],[(215,320),(210,375),(205,430),(170,455)],[(332,300),(370,330),(407,360),(438,305)]),
 ('dance',4):pose([(256,65),(256,335)],[(175,140),(130,155),(75,162)],[(337,140),(382,155),(437,162)],[(203,322),(198,375),(196,430),(158,455)],[(312,322),(318,375),(320,430),(355,455)]),
 ('dance',5):pose([(253,65),(253,345)],[(168,165),(115,150),(129,95)],[(340,165),(393,150),(379,95)],[(190,330),(150,372),(170,422),(135,452)],[(320,330),(360,372),(340,422),(375,452)]),
 ('jump-archery',0):pose([(250,110),(250,370)],[(165,180),(130,250),(95,315)],[(337,180),(372,250),(407,315)],[(185,350),(152,385),(170,428),(132,455)],[(317,350),(350,385),(332,428),(370,455)]),
 ('jump-archery',1):pose([(253,50),(253,318)],[(165,145),(125,115),(85,98)],[(343,145),(383,115),(423,98)],[(190,300),(155,345),(130,395),(82,372)],[(318,300),(353,345),(378,395),(426,372)]),
 ('jump-archery',2):pose([(253,95),(253,355)],[(172,168),(130,180),(85,183)],[(336,168),(380,180),(425,183)],[(187,335),(150,375),(172,422),(132,450)],[(321,335),(358,375),(336,422),(376,450)]),
 ('jump-archery',3):pose([(240,65),(232,340)],[(170,140),(153,213),(250,213)],[(325,150),(352,190),(337,210)],**AIM),
 ('jump-archery',4):pose([(240,65),(232,340)],[(180,135),(140,210),(225,195)],[(330,160),(355,168),(382,167)],**AIM),
 ('jump-archery',5):pose([(228,65),(228,340)],[(165,135),(103,188),(200,180)],[(325,170),(380,170),(437,168)],**AIM)}
BONES=dict(t=[0],n=[0,1],f=[0,1],l=[0,1,2],r=[0,1,2])
# 게임 시트의 장면: (앞 그림, 뒤 그림, 그 사이 어디쯤). 0이면 앞 그림 그대로다
def line(keys,n):return [(a,b,i/n) for a,b in zip(keys,keys[1:]) for i in range(1,n+1)]
@lru_cache(None)
def frames(pose):
    J=lambda i:('jump-archery',i);S=('stand',0)
    if pose=='walk':return [(('walk',i),('walk',(i+1)%6),k/4) for i in range(6) for k in range(4)]
    if pose=='sweep':return [(('sweep',i),('sweep',i+1),k/4) for i in range(5) for k in range(4)]+[(('sweep',4),('sweep',5),1)]
    if pose=='dance':return [f for a in(0,2,4) for f in line([S,('dance',a),('dance',a+1)],4)]+line([S,J(0)],3)+line([J(0),J(1)],4)+line([J(1),J(2)],4)
    return [(J(3),J(4),0)]+line([J(3),J(4),J(5)],10)
def ring(k):
    """걷기는 끝과 처음이 이어지고, 나머지는 끝에서 멈춘다"""
    act,i=k
    if act=='walk':return ('walk',(i-1)%6),('walk',(i+1)%6)
    return None,None
def turn(a,b,u):return a+(((b-a+np.pi)%(2*np.pi))-np.pi)*u
@lru_cache(None)
def joints(a,b,u):
    """두 자세 사이의 관절. 뿌리는 곧게 옮기고 그다음 마디는 각도와 길이로 이어서, 팔이 도는 동안 짧아지지 않는다"""
    A,B=JOINT[a],JOINT[b];P=N_=None
    if a[0]==b[0]=='walk':P,N_=JOINT[ring(a)[0]],JOINT[ring(b)[1]]
    def mix(p,q,o=None,z=None):
        if o is None:return p+(q-p)*u
        return .5*(2*p+(q-o)*u+(2*o-5*p+4*q-z)*u*u+(3*p-o-3*q+z)*u**3)
    out={}
    for k in A:
        p,q=np.array(A[k],float),np.array(B[k],float);o,z=(np.array(P[k],float),np.array(N_[k],float)) if P else (None,None);r=[mix(p[0],q[0],*((o[0],z[0]) if P else ()))]
        for i in range(1,len(p)):
            d=[np.array(v[i])-v[i-1] for v in(p,q)];l=[np.hypot(*v) for v in d];w=[np.arctan2(v[1],v[0]) for v in d]
            if P:
                e=[np.array(v[i])-v[i-1] for v in(o,z)];w0=w[0];w1=turn(w0,w[1],1);wo=turn(w0,np.arctan2(e[0][1],e[0][0]),1);wz=turn(w1,np.arctan2(e[1][1],e[1][0]),1);ang=mix(w0,w1,wo,wz)
            else:ang=turn(w[0],w[1],u)
            r.append(r[-1]+(l[0]+(l[1]-l[0])*u)*np.array([np.cos(ang),np.sin(ang)]))
        r=np.array(r)
        if k in 'lr' and r[3,1]>462:                                                      # 발끝이 땅 밑으로 내려가지 않게 발을 편다
            L=np.hypot(*(r[3]-r[2]));r[2,1]=min(r[2,1],453);d=462-r[2,1];r[3]=[r[2,0]+np.copysign(np.sqrt(max(L*L-d*d,1)),r[3,0]-r[2,0]),462]
        if k in 'nf':                                                                      # 옆으로 뻗은 손이 그림판 밖으로 나가지 않게 팔을 조금 굽힌다
            x=np.clip(r[2,0],76,438)-r[2,0];r[2,0]+=x;r[1,0]+=x/2
        out[k]=r
    return out
YY,XX=np.mgrid[:SIZE,:SIZE].astype(float)
def far(p,q):
    d=q-p;t=np.clip(((XX-p[0])*d[0]+(YY-p[1])*d[1])/max(d@d,1e-6),0,1);return np.hypot(XX-p[0]-t*d[0],YY-p[1]-t*d[1])
def near(a,f):
    y,x=(np.round(v).astype(int) for v in f);ok=(x>=0)&(x<SIZE)&(y>=0)&(y<SIZE);o=np.zeros(ok.shape,a.dtype);o[ok]=a[y[ok],x[ok]];return o
def fine(c,f):return np.stack([map_coordinates(c[...,k].astype(float),f,order=1,mode='nearest') for k in range(3)],-1)
def grow(m,r):return E(~m)<=r+.3 if m.any() else m
def opened(m,r):return grow(E(m)>r+.3,r)
def closed(m,r):
    p=np.pad(m,r+2);return (E(grow(p,r))>r+.3)[r+2:-r-2,r+2:-r-2]
KEYS=np.array([[0,96,0],[0,236,0],[160,255,0],[0,176,80],[255,0,255]])
@lru_cache(None)
def picture(act,name=None):
    if act=='stand':
        if name is None:return [np.asarray(mannequin('front',dict(ink=(0,96,0),t=[(0,236,0)]*4)).convert('RGB'))]
        return [wear3.cells(name)[n] for n in('front','front-right')]
    f=BASE/act/(f'{SHEET[act]}.png' if name is None else f'wear/{name}-{SHEET[act]}.png');a=np.asarray(Image.open(f).convert('RGB'));return [a[i//3*512:i//3*512+512,i%3*512:i%3*512+512] for i in range(6)]
@lru_cache(None)
def codes(key):
    """몸 번호 판: 0 외곽선 1 몸통 2 왼쪽(가까운) 팔다리 3 오른쪽(먼) 팔다리 4 바깥"""
    act,i=key
    if act!='stand':
        import motion3;l=motion3.man(picture(act)[i]);keep=np.zeros(l.shape,bool)                 # 선과 몸통 사이의 섞인 색은 팔다리로 잘못 읽힌다. 덩어리만 남긴다
        for k in range(1,5):m=l==k;core=binary_opening(m,np.ones((7,7)));keep|=m&(E(~core)<=3)
        q=E(~(keep|(l==0)),return_distances=False,return_indices=True);return l[q[0],q[1]]
    if i==1:return leaning()
    m=mannequin('front',dict(ink=(0,96,0),t=[(0,236,0)]*4));a=np.asarray(m);l=np.where(a[...,3]==0,4,np.where(a[...,1]>200,1,0));p=body3.Page(G,512,256,FOOT-29*G,7);flip=lambda q:[(-x,y) for x,y in q]
    for k,s in((2,1),(3,0)):
        for q in(body3.F_ARM,body3.F_LEG):
            z=p.area(flip(q) if s else q);z&=~((q is body3.F_LEG)&(p.y<17.6));l[(l==1)&z]=k
    return l
def leaning():
    """비스듬히 선 몸의 번호 판. 팔은 몸 밑그림에서, 다리는 같은 자세로 서서 비질하는 그림에서 읽는다"""
    a=np.asarray(mannequin('front-right',dict(ink=(0,96,0),t=[(0,236,0)]*4)));l=np.where(a[...,3]==0,4,np.where(a[...,1]>200,1,0));p=body3.Page(G,512,256-MID['front-left']*G,FOOT-29*G,7);s=codes(('sweep',0))
    for k,q in((3,body3.FAR),(2,body3.NEAR)):z=p.area(q)[:,::-1];l[(l==1)&z&((k==2)|~p.area(body3.TORSO)[:,::-1])]=k
    low=(YY>350)&(l!=4)&(l!=0);i=E(~((s==2)|(s==3))|(YY<350),return_distances=False,return_indices=True);l[low]=s[i[0],i[1]][low];return l
@lru_cache(None)
def limbs(key):
    """팔다리 조각마다의 자리. 같은 색인 팔과 다리는 관절이 지나는 덩어리로 가른다"""
    l=codes(key);J={k:np.array(v,float) for k,v in JOINT[key].items()};out={}
    for c,(arm,leg) in((2,'nl'),(3,'fr')):
        m=l==c;d={k:np.min([far(J[k][i],J[k][i+1]) for i in BONES[k]],0) for k in(arm,leg)};z,n=label(m);a=np.zeros(m.shape,bool)
        for q in range(1,n+1):
            s=z==q
            if d[arm][s].min()<14 and d[leg][s].min()<14:                                   # 손과 다리가 맞닿은 장면: 얇은 목을 끊어 덩어리로 가른다
                b,k=label((E(s)>6.3));w=np.array([0]+[d[arm][b==h].mean()<d[leg][b==h].mean() for h in range(1,k+1)]);i=E(b==0,return_distances=False,return_indices=True);s=s&w[b[i[0],i[1]]].astype(bool)
            elif d[arm][s].mean()>=d[leg][s].mean():continue
            a|=s
        out[arm]=a;out[leg]=m&~a
    ink=l==0
    for k in 'nflr':out[k]=out[k]|(ink&(E(~out[k])<=9)) if out[k].any() else out[k]
    return out
GROUP=lambda act:[('walk',i) for i in range(6)]+[('sweep',i) for i in range(6)]+[('jump-archery',i) for i in(3,4,5)] if act!='front' else [('stand',0)]+[('dance',i) for i in range(6)]+[('jump-archery',i) for i in range(3)]
view=lambda key:'side' if key==('stand',1) else 'front' if key[0] in('stand','dance') or key[0]=='jump-archery' and key[1]<3 else 'side'
@lru_cache(None)
def seen(key):
    """팔다리가 얼마나 드러났는지(0에서 1)"""
    big={k:max(limbs(q)[k].sum() for q in GROUP(view(key))) for k in 'nflr'};return {k:limbs(key)[k].sum()/big[k] for k in 'nflr'}
def source(a,b,u,k):
    """이 조각을 앞뒤 어느 그림에서 가져올지. 가까운 쪽, 그리고 많이 드러난 쪽"""
    if u<=0:return a
    if u>=1:return b
    if k=='t':return b if a in(('stand',0),('jump-archery',0)) else a if u<.5 else b        # 차렷과 웅크린 자세의 몸통은 두 팔에 가려 있다
    return a if seen(a)[k]*(1-u)>=seen(b)[k]*u else b
def rolled(a,dx,dy,fill):
    o=np.empty_like(a);o[:]=fill;h,w=a.shape[:2];o[max(-dy,0):h-max(dy,0),max(-dx,0):w-max(dx,0)]=a[max(dy,0):h-max(-dy,0),max(dx,0):w-max(-dx,0)];return o
@lru_cache(None)
def garment(name,act):
    """한 동작의 옷 그림들. 마네킹이 밀린 만큼 되돌린다. 여섯 장면을 같은 만큼 옮겨야 허리와 글자가 떨리지 않는다"""
    cs=picture(act,name)
    if act=='stand':return cs
    import motion3 as M
    slot=kind_of(name)['slot'];fit=[M.offset(c,r,slot in('top','outer','onepiece','gloves')) for c,r in zip(cs,picture(act))];dx,dy=(int(np.median([f[k] for f in fit])) for k in(1,2));return [rolled(c,dx,dy,(255,0,255)) for c in cs]
def clean(m):
    """마네킹 외곽선에 묻은 실금은 옷이 아니다"""
    core=binary_opening(m,np.ones((4,4)));return m&(E(~core)<=3)
@lru_cache(None)
def cloth(name,key):
    import motion3 as M
    c=garment(name,key[0])[key[1]];shape=kind_of(name).get('dye')                       # 사진으로 물들인 옷의 모양은 옷본과 같다
    return c,cloth(shape,key)[1] if shape else clean(M.split(c) if key[0]!='stand' else wear3.split(c))
def JOINT_(key):return {k:np.array(v,float) for k,v in JOINT[key].items()}
# 부위마다 움직이는 조각
kind_of=lambda name:wear3.KIND[name.removesuffix('-full')]                                 # -full은 윗선을 자르기 전의 그림(off3.py)
skirt=lambda name:bool(name) and kind_of(name).get('skirt',False)                    # 두 다리를 한 자락으로 덮는 치마. 허리만 따라간다
MOVING={'top':'nf','outer':'nf','onepiece':'nf','gloves':'nf','bottom':'lr','shoes':'lr'}
@lru_cache(None)
def pieces(name,key):
    """옷을 몸통 t, 가까운 소매 n, 먼 소매 f, 다리 l과 r로 가른다. 옷의 외곽선을 경계로 삼는다. name이 없으면 몸이다"""
    p=limbs(key);code=codes(key)
    if name and 'dye' in kind_of(name):return pieces(kind_of(name)['dye'],key)
    if name is None:o=dict(p);o['t']=((code==1)|(code==0))&~(p['n']|p['f']|p['l']|p['r']);return o
    if skirt(name):o={k:np.zeros((SIZE,SIZE),bool) for k in 'tnflr'};o['t']=cloth(name,key)[1];return o
    c,m=cloth(name,key);move=MOVING[kind_of(name)['slot']];J=JOINT_(key);out={k:np.zeros(m.shape,bool) for k in 'tnflr'}
    if kind_of(name)['slot']=='gloves' or kind_of(name)['slot']=='shoes':
        a,b=(np.min([far(J[k][i],J[k][i+1]) for i in BONES[k]],0) for k in move);out[move[0]]=m&(a<=b);out[move[1]]=m&(a>b);return out
    lum=c.astype(float).sum(-1)/3;lum=(lum*200/np.median(lum[m])).clip(0,255) if kind_of(name).get('dark') else lum;lum[~m]=255;wall=np.clip((grey_closing(lum,size=(17,17))-lum)*.9,0,255).astype('uint8');wall[~m]=255;mark=np.zeros(m.shape,'int16');names='tnflr';limb=np.zeros(m.shape,bool)
    for k in move:
        limb|=p[k];deep=E(p[k])
        for r in(13,8,4):                                                                  # 몸 뒤로 조금만 보이는 소매는 얕은 자리까지 본다
            core=(deep>r)&m
            if k in 'nf' and view(key)=='front':core&=far(*J['t'])>70
            if core.sum()>60:mark[core]=names.index(k)+1;break
    core=m&(E(~limb)>22) if limb.any() else m
    if move=='lr':core&=YY<J['t'][1][1]-48
    else:core&=(code==1)|(YY>J['t'][1][1]-25)                                              # 팔 바깥으로 부푼 소매는 몸통이 아니다
    mark[core&(mark==0)]=1;mark[~m]=99;z=watershed_ift(wall,mark,structure=np.ones((3,3)));z[~m]=0;good=np.zeros(m.shape,bool)
    for i in range(1,6):
        q,n=label(z==i,np.ones((3,3)));s=np.bincount(q.ravel());s[0]=0
        if n:good|=s[q]>max(300,s.max()*.12)
    low=YY>J['t'][1][1]+8
    if move=='lr' and (good&(z>3)&low).any():                                               # 바짓단까지 내려온 허리 번호는 선을 넘지 않고 닿는 다리로
        q=np.where(good&(z>3)&low,z,0).astype('int16');q[~m]=99;q[~low]=99;q=watershed_ift(wall,q,structure=np.ones((3,3)));z=np.where(low&m,q,z);good=np.where(low&m,q!=99,good)
    for i,k in enumerate(names):
        if k in 'nf':                                                                      # 몸통 옆선을 따라 내려온 가는 줄과 그 끝은 소매가 아니다
            s=(z==i+1)&good;big,n=label(opened(s,5))
            if n:q=np.bincount(big.ravel());q[0]=0;z[s&(E(q[big]<q.max()*.25)>4)]=1
    if move=='lr':
        s=(z==4)|(z==1);z[s&good&low&(E(~opened(s&good,6))>4)&(E(z!=5)<9)]=5      # 먼 다리의 옆선
    i=E(~good,return_distances=False,return_indices=True);z=z[i[0],i[1]]                                    # 바깥에서 밀려 들어온 번호와 부스러기는 옆 조각에 붙인다
    for i,k in enumerate(names):
        if k in move and k in 'nf' and (z==i+1).any():s=(z==i+1)&m;z[grow(s,10)&(z==1)&(lum<np.median(lum[s])*.72)]=i+1;s=(z==i+1)&m;z[grow(s,2)&(z==1)]=i+1                # 소매와 몸통 사이의 선은 소매를 따라간다
    for i,k in enumerate(names):out[k]=(z==i+1)&m
    return out
def layers(key,kind):
    """아래부터 그리는 차례. 비스듬한 모습에서 걸을 때만 먼 팔이 몸 뒤로 지나간다"""
    if kind=='bottom':return 'rt' if view(key)=='side' else 't'
    if kind=='skirt':return 't'
    if kind=='shoes':return 'rl'
    if view(key)=='front':return 'lrtnf' if kind=='body' else 'tnf'
    legs='rl' if kind=='body' else '';return ('f'+legs+'tn') if key[0]=='walk' else ('f'+legs+'tfn')
def bones(k,kind,side=False):
    if kind=='bottom' and k=='t' and side:return {'t':1,'l':1}
    if kind in('bottom','onepiece') and k=='t':return {'t':1,'l':1,'r':1}
    if kind=='bottom':return {'t':1,k:1}
    if kind=='body' or k=='t':return {k:1}
    return {'t':.25,k:1}
def curve(p,n=6):
    """관절을 지나는 부드러운 가운데 선"""
    if len(p)<3:s=np.linspace(0,1,2*n)[:,None];return p[0]+(p[-1]-p[0])*s
    q=np.concatenate([[2*p[0]-p[1]],p,[2*p[-1]-p[-2]]]);o=[]
    for k in range(1,len(q)-2):s=np.linspace(0,1,n,endpoint=k==len(q)-3)[:,None];a,b,c,d=q[k-1:k+3];o.append(.5*(2*b+(c-a)*s+(2*a-5*b+4*c-d)*s*s+(3*b-a-3*c+d)*s**3))
    return np.concatenate(o)
RING=np.array([(np.cos(v),np.sin(v)) for v in np.arange(6)*np.pi/3])
def warp(src,dst,use,pin=None):
    """목적지 점마다 원본의 어느 점인지. 가운데 선을 따라 조각을 돌려 옮기되 굵기는 지킨다(움직이는 최소제곱의 회전만 쓴다)"""
    P=np.concatenate([curve(src[k]) for k in use]);Q=np.concatenate([curve(dst[k]) for k in use]);H=np.concatenate([np.full(len(curve(src[k])),h,float) for k,h in use.items()])
    if pin:                                                                               # 어깨 둘레는 몸통과 함께 움직인다
        a=lambda J:np.arctan2(*(J['t'][1]-J['t'][0])[::-1])-np.pi/2;o=lambda J:J[pin][0]+27*RING@np.array([[np.cos(a(J)),np.sin(a(J))],[-np.sin(a(J)),np.cos(a(J))]]);P=np.concatenate([P,o(src)]);Q=np.concatenate([Q,o(dst)]);H=np.concatenate([H,np.full(6,.8)])
    P,Q=(v[:,0]+1j*v[:,1] for v in(P,Q))
    s=np.arange(0,SIZE+4,4);v=(s[None,:]+1j*s[:,None])[...,None];w=H/(abs(v-Q)**2+60)**2;w/=w.sum(-1,keepdims=True);q=(w*Q).sum(-1,keepdims=True);p=(w*P).sum(-1,keepdims=True);M=(w*np.conj(Q-q)*(P-p)).sum(-1);M/=np.maximum(abs(M),1e-9)
    f=p[...,0]+M*(v-q)[...,0];g=np.stack([YY,XX])/4;return tuple(map_coordinates(a,g,order=1) for a in(f.imag,f.real))
def spread(c,m):
    """조각 밖을 가장 가까운 안쪽 색으로 채운다. 옮길 때 배경이 섞이지 않는다"""
    core=binary_erosion(m) if m.sum()>400 else m;i=E(~core,return_distances=False,return_indices=True);return c[i[0],i[1]]
@lru_cache(None)
def whole(name,key):
    """팔에 가렸던 자리까지 채운 몸통. 같은 쪽을 보는 다른 그림의 몸통을 옮겨 오고, 그래도 빈 곳은 옆의 색으로 채운다"""
    p=pieces(name,key);c=codes(key) if name is None else cloth(name,key)[0];m=p['t'].copy();o=spread(c,m);b=limbs(key);back=key[0]=='walk';hide=b['n']|p['n'] if back else b['n']|b['f']|p['n']|p['f'];seam=grow(hide,9);hide=grow(hide,5);dst=JOINT_(key);todo=hide&~m
    if name is not None:m&=E(~opened(m,4))<=4;todo|=hide&~m;lum=c.astype(int).sum(-1);near_=seam&m;todo|=near_&(lum<np.median(lum[m])*.85)                    # 소매와 닿던 선은 소매가 떠난 자리에 남기지 않는다
    if name is not None and kind_of(name)['slot'] in('bottom','shoes','gloves'):return o,m
    for q in sorted(GROUP(view(key)),key=lambda q:(q[0]!=key[0],abs(q[1]-key[1]))):
        if q==key or name is not None and q[0]!='stand' and not (BASE/q[0]/f'wear/{name}-{SHEET[q[0]]}.png').exists():continue
        f=warp(JOINT_(q),dst,{'t':1});s=pieces(name,q)['t'];own=near(binary_erosion(s,iterations=1),f)&todo
        if name is not None and q[0]!=key[0]:own&=grow(whole(None,key)[1],6)              # 다른 동작의 몸통은 몸 둘레까지만 빌린다
        v=near(codes(q),f) if name is None else fine(spread(cloth(name,q)[0],s),f)
        if name is not None:own&=~(near_&(v.sum(-1)<np.median(lum[m])*.6))                    # 이미 보이는 글자 옆에 옆 그림의 글자가 겹쳐 찍히지 않게 한다
        if own.any():o[own]=v[own];m|=own;todo&=~own
    hole=binary_fill_holes(m)&~m
    if name is not None:hole&=whole(None,key)[1]
    if name is not None and hole.any():lum=o.astype(int).sum(-1);s=spread(o,m&(lum>=np.median(lum[m])*.85));o=np.where(hole[...,None],s,o)
    return o,m|hole
def compose(name,a,b,u):
    """장면 하나. 어깨가 드러난 옷은 덮인 그림을 옮긴 뒤 윗선을 자른다"""
    if name and wear3.drawn(name):import importlib;return importlib.import_module(kind_of(name)['draw']).between(name,a,b,u)
    if not name or not kind_of(name).get('off') or u<=0 or u>=1:return blend(name,a,b,u)
    import off3,tee3
    tag=np.zeros((SIZE,SIZE),int);c,m=blend(name+'-full',a,b,u,tag);P,Q=((np.eye(2),np.zeros(2)) if k[0]=='stand' else tee3.matrix(*k) for k in(a,b));ink=wear3.stand(name)[1];ink=ink[ink.astype(float).sum(-1).argmin()].astype(float)
    c,m=off3.cut(c,m,np.isin(tag,(2,3)),P[0]+(Q[0]-P[0])*u,P[1]+(Q[1]-P[1])*u,joints(a,b,u),ink);return c.clip(0,255).astype('uint8'),clean(m)
def blend(name,a,b,u,tag=None):
    """장면 하나. 몸이면 번호 판, 옷이면 (그림, 옷인 곳)"""
    kind='body' if name is None else 'skirt' if skirt(name) else kind_of(name)['slot'];plain=name is None
    if u<=0 or u>=1:key=a if u<=0 else b;return codes(key) if plain else cloth(name,key)
    dst=joints(a,b,u);turned=layers(b if a[0]=='stand' else a,kind);out=np.full((SIZE,SIZE),4) if plain else np.zeros((SIZE,SIZE,3));none=np.zeros((SIZE,SIZE),bool);on=none.copy();loose=none.copy();torso=none.copy();done=set()
    if not plain:body=limbs_at(a,b,u)
    behind='f' not in turned[1:] and turned[0]=='f'                                          # 먼 팔이 몸 뒤로 지나가는 걷기
    for n,k in enumerate(turned):
        key=source(a,b,u,k);J=JOINT_(key);f=warp(J,dst,bones(k,kind,'r' in turned),k if k in 'nf' and not plain else None);p=pieces(name,key);c=codes(key) if plain else cloth(name,key)[0];wide=none
        if k=='t':
            if kind=='bottom':m=p['t']|p['l']|(none if 'r' in turned else p['r']);c=spread(c,m)
            else:c,m=whole(name,key)
        else:
            m=p[k]
            if not m.any():continue
            c=spread(c,m);over=np.any([none]+[p[h] for h in turned[n+1:] if h!=k],0)|(p['l'] if kind=='bottom' else none)     # 위에 그릴 조각 아래로 조금 넓혀 틈이 보이지 않게 한다
            if k not in done and over.any():
                inner=m&(E(~over)>10);wide=grow(m,26 if k=='r' else 12)&over
                if inner.sum()>200:s=spread(c,inner);c=np.where(wide if plain else wide[...,None],s,c)
            if k in 'nf' and not plain and k not in done and p['t'].any():                    # 팔이 돌 때 어깨에서 벌어지는 자리: 소매의 어깨를 몸통과 함께 한 겹 깔아 둔다
                r=J[k][0];g=warp(J,dst,{'t':1});q=near(m&(np.hypot(XX-r[0],YY-r[1])<(52 if k=='n' or view(key)=='front' else 36)),g)&~on;out[q]=fine(c,g)[q];on|=q;loose|=q
        done.add(k);g=lambda m:map_coordinates(gaussian_filter(m.astype(float),.7),f,order=1)>.5
        raw=g(m);w=opened(binary_fill_holes(closed(raw,6)),6 if k in 'nf' and not plain else 3) if k!='t' else raw;v=near(c,f) if plain else fine(c,f);new=w&~raw
        if new.any():i=E(~(raw&(E(raw)>3)),return_distances=False,return_indices=True);v[new]=v[i[0],i[1]][new]                    # 접힌 자리에 생긴 작은 구멍
        if wide.any():x=g(m|wide)&~w&~raw;out[x]=v[x];on|=x;loose|=x
        if k=='t' and kind in('top','outer','onepiece'):                                    # 몸통 앞에 놓인 맨팔과 손 자리는 비운다
            for h in 'n' if behind else 'nf':r=dst[h][0];bare=body[h]&((np.hypot(XX-r[0],YY-r[1])>(34 if h=='f' and view(key)=='side' else 60)) if pieces(name,source(a,b,u,h))[h].any() else True);w=w&~bare;on&=~bare
        out[w]=v[w];on|=w;loose&=~w
        if tag is not None:tag[w]=1 if k=='t' else 2 if k=='n' else 3
        torso=w if k=='t' else torso&~w
    solid=on&~loose;drop=loose&~binary_fill_holes(closed(solid,5));on&=~drop;on&=opened(on,3)|solid&~loose
    if not plain:return out.clip(0,255).astype('uint8'),clean(on)
    out[~on]=4
    if view(a)=='front':out[torso&(out==0)&(E(on)>5.5)&(YY<dst['t'][1][1]-40)]=1              # 팔에 가렸던 어깨선
    return tidy(out)
def tidy(l):
    """조각이 만난 자리에서 바깥으로 드러난 살에 외곽선을 두른다"""
    m=l!=4;z,_=label(m);q=np.bincount(z.ravel());q[0]=0;l[q[z]<400]=4;m=l!=4;l[m&(E(m)<=5.5)]=0;return l
@lru_cache(64)
def limbs_at(a,b,u):
    """옮긴 팔다리의 자리(외곽선까지)"""
    dst=joints(a,b,u);o={}
    for k in 'nf':key=source(a,b,u,k);o[k]=near(limbs(key)[k],warp(JOINT_(key),dst,{k:1}))
    return o
