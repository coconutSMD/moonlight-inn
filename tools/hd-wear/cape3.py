"""분홍 리본 케이프(044)와 하얀 민소매 원피스(045)를 만든다: python tools/hd-wear/cape3.py [이름…]     미리보기만: cape3.py --look 폴더 [이름…]

두 벌 모두 받은 그림 없이 도형으로 그린다. 서 있는 여섯 칸, 동작 24칸, 그 사이 장면이 모두 같은 함수에서 나오므로 어디에서도 옷이 뜯기거나 모양이 튀지 않는다.
케이프는 몸통과 두 팔을 한 장으로 덮는 천이다. 목에서 0, 밑단에서 1이 되는 높이(φ)를 몸통과 팔에서 따로 재어 섞고, 흰 털 깃·분홍 천·흰 털 밑단을 그 높이로 나눈다. 팔을 들면 천도 팔을 따라 들린다.
원피스는 팔이 놓이지 않은 몸통과 짧은 치맛자락이다. 자리는 서 있는 그림의 픽셀(한 단위 14px, 턱끝 y=78)로 적는다.
"""
import json,sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation,distance_transform_edt as E,gaussian_filter,label
import motion3 as M
import body3,tee3,tween3 as T
from sheets3 import ROOT,ORDER,G,FOOT,MID
BASE=ROOT/'art/player/base3';BOOK=BASE/'wear.json';CAPE,DRESS='044-ribbon-cape','045-white-dress';LINE=7;INK=np.array((50,28,40),float)
yy,xx=np.mgrid[:512,:512].astype(float)
FUR=[(0,(204,186,210)),(.35,(234,221,233)),(.65,(251,246,248)),(1,(255,255,255))];PINK=[(0,(204,116,142)),(.3,(236,156,176)),(.55,(255,188,200)),(.8,(255,211,218)),(1,(255,233,236))]
CORAL=[(0,(168,58,62)),(.35,(222,98,96)),(.7,(243,136,126)),(1,(255,196,184))];WHITE=[(0,(188,172,198)),(.3,(222,211,226)),(.6,(246,240,246)),(.85,(254,252,253)),(1,(255,255,255))]
def tone(ramp,t):t=np.clip(t,0,1);k=[a for a,_ in ramp];return np.stack([np.interp(t,k,[c[i] for _,c in ramp]) for i in range(3)],-1)
ease=lambda v:(lambda k:k*k*(3-2*k))(np.clip(v,0,1))
# ── 장면 하나의 몸: 번호 판 l, 팔 자리 n·f, 관절 J, 서 있을 때의 좌표 lx·ly, 보는 방향 ──────────────
ARM={'front':dict(n=[(160,130),(130,215),(118,300)],f=[(352,130),(382,215),(394,300)]),'side':dict(n=[(162,128),(126,206),(103,300)],f=[(303,122),(338,196),(367,284)]),'right':dict(n=[(214,132),(217,216),(228,300)])}
class Scene:pass
def standing(view):
    """서 있는 여섯 방향. 뒤집힌 방향은 관절도 뒤집는다"""
    s=Scene();s.view=view;flip='right' in view;n=view.replace('right','left');p=body3.Page(G,512,256-MID[n]*G,FOOT-29*G,7);un=lambda m:m[:,::-1] if flip else m;area=lambda q:un(p.area(q));mir=lambda q:[(-x,y) for x,y in q]
    base=np.asarray(Image.open(ROOT/'art/player/template/base/wear-green.png').convert('RGB'));i=ORDER.index(view);s.ref=base[i//3*512:i//3*512+512,i%3*512:i%3*512+512].astype(float)
    if view in('front','back'):L,R,trunk=area(mir(body3.F_ARM)),area(body3.F_ARM),area(body3.F_TORSO);J=ARM['front']
    elif view=='right':L,R,trunk=area(body3.S_ARM),np.zeros((512,512),bool),area(body3.S_TORSO);J=ARM['right']
    else:L,R,trunk=area(body3.NEAR),area(body3.FAR),area(body3.TORSO);J=ARM['side'] if view!='front-left' else {k:[(512-x,y) for x,y in v] for k,v in ARM['side'].items()}
    s.n,s.f=L,R;s.J={k:np.array(v,float) for k,v in J.items()};s.front=[k for k in 'nf' if k in J and (view in('front','back','right') or k==('f' if view=='back-right' else 'n'))];s.trunk=trunk;s.lx,s.ly=xx.copy(),yy.copy();s.back='back' in view;s.hand={};s.whole=view in('front','back');return s
def moving(a,b,u):
    s=Scene();l=T.compose(None,a,b,u);J=T.joints(a,b,u);side=T.view(a)=='side';s.view='front-right' if side else 'front';s.ref=T.KEYS[l].astype(float);m=T.limbs_at(a,b,u) if 0<u<1 else T.limbs(a if u<=0 else b);s.n,s.f=m['n'],m['f'];s.J={k:J[k] for k in 'nf'};s.back=False;s.whole=not side;s.hand={}
    P,Q=((np.eye(2),np.zeros(2)) if k[0]=='stand' else tee3.matrix(*k) for k in(a,b));A=P[0]+(Q[0]-P[0])*u;mv=P[1]+(Q[1]-P[1])*u;I=np.linalg.inv(A);s.lx,s.ly=(I[k,0]*(xx-mv[0])+I[k,1]*(yy-mv[1]) for k in(0,1));s.front=['n','f'] if s.whole else ['n']
    if side and a[0]!='walk':h=[tee3.HAND.get(k,{}).get(1,(0,0,46))[2] for k in(a,b)];s.hand['f']=np.hypot(xx-J['f'][2][0],yy-J['f'][2][1])<=h[0]+(h[1]-h[0])*u
    z,_=label(l==1);q=np.bincount(z.ravel());q[0]=0;s.trunk=(q>120)[z]&(xx>90)&(xx<400);return s
def path(p):
    """꺾인 선까지의 거리, 선을 따라간 길이, 옆으로 벗어난 만큼"""
    d=np.full(xx.shape,1e9);S=np.zeros(xx.shape);V=np.zeros(xx.shape);run=0
    for i,(a,b) in enumerate(zip(p,p[1:])):
        e=b-a;n=np.hypot(*e);e=e/n;t=(xx-a[0])*e[0]+(yy-a[1])*e[1];c=np.clip(t,0,n);r=np.hypot(xx-a[0]-c*e[0],yy-a[1]-c*e[1]);m=r<d;d[m]=r[m];S[m]=(run+(np.minimum(t,n) if i==0 else np.where(i==len(p)-2,np.maximum(t,0),c)))[m];V[m]=((xx-a[0])*e[1]-(yy-a[1])*e[0])[m];run+=n
    return d,S,V
# ── 케이프 ────────────────────────────────────────────────
NECK,HEM=88,240;REACH=112;SHOULDER=.28                                                  # 목과 밑단의 높이, 팔을 따라 덮는 길이, 어깨의 φ
CENTER={'front':(256,1,0),'back':(256,1,None),'front-right':(245,.96,.25),'back-right':(234,.96,None),'front-left':(267,.96,-.25),'right':(222,.74,None)}      # 몸통 가운데, 너비 비율, 앞 가운데가 돌아간 정도
FLAP=lambda s:np.interp(s,(-30,0,60,130),(28,33,39,45))
def drape(s,arms):
    """몸통과 arms의 팔을 덮은 천의 자리, φ, 밑단을 따라가는 가로 좌표"""
    cx,k,_=CENTER[s.view];half=np.interp(s.ly,(76,92,106,122,146,HEM+30),(26,36,60,88,100,112))*k;hull=(abs(s.lx-cx)<half)&(s.ly>76)|T.grow(s.trunk,8)&(s.ly>96)&(s.ly<HEM+20)&(s.whole|('n' in arms));ph=(s.ly-NECK)/(HEM-NECK);d=np.maximum(abs(s.lx-cx)-half*.45,0);W=1/(d**2+120);F=W*ph;A=W*(s.lx-cx)
    for a in arms:
        r,q,v=path(s.J[a]);hull|=(r<FLAP(q))|T.grow(s.n if a=='n' else s.f,8)&(q<REACH+24);w=1/(r**2+120);F=F+w*(SHOULDER+(1-SHOULDER)*q/REACH);A=A+w*(v*(1 if s.J[a][0][0]<cx else -1)*(-1 if s.J[a][0][0]<cx else 1)+(s.J[a][0][0]-cx));W=W+w
    return T.closed(hull,26),F/W,A/W
bump_=lambda a:bump(a,21)
def bump(a,n):return np.abs(np.sin(a*np.pi/n))
def cape(s):
    """(그림, 옷인 곳)"""
    o=s.ref.copy();main,ph,a=drape(s,'nf' if s.whole else [k for k in s.J if k in s.front]);far=np.zeros(main.shape,bool);cx,k,turn=CENTER[s.view];edge=lambda ph,a:ph<.97+.075*bump_(a)
    on=main&edge(ph,a)
    if not s.whole and len(s.J)>1:                                                         # 비스듬한 모습의 먼 팔은 몸통 뒤에서 나온다
        b=next(k for k in s.J if k not in s.front);h,p2,a2=drape(s,[b]);far=h&edge(p2,a2)&~on;ph=np.where(far,p2,ph);a=np.where(far,a2,a);on|=far
    bare=np.zeros(on.shape,bool)
    for k_ in s.front:                                                                     # 밑단 밖으로 나온 팔은 케이프 앞에 있다
        r,q,_=path(s.J[k_]);m=(s.n if k_=='n' else s.f);bare|=m&(q>REACH-5+8*bump(_,21))
    for m in s.hand.values():bare|=(s.f&m)
    bare=T.opened(bare,5);on&=~bare;mid=cx+(turn or 0)*88+0*s.ly;gap=np.zeros(on.shape,bool);u=s.lx-mid
    if turn is not None:open_=(s.ly-140)*.40;gap=(abs(u)<open_)&(s.ly>140)&on&~far;on&=~gap
    z,_=label(on);n=np.bincount(z.ravel());n[0]=0;on=n[z]>500;on=T.opened(on,7);e,near=E(on,return_indices=True)
    t=.60+.20*np.cos(a*2*np.pi/58+.6)-.16*ease((ph-.36)/.4)-.12*far;o[on]=tone(PINK,t)[on];j=.026*bump(a,17);collar=ph<.37+j;hem=ph>.75-j;trim=np.zeros(on.shape,bool)
    if turn is not None:trim=on&~far&(abs(u)<(s.ly-140)*.40+17)&(s.ly>132)
    fur=on&(collar|hem|trim);q=np.where(collar,ph/.37,np.where(hem,(ph-.75)/.27,.4)).clip(0,1);tuft=np.clip(np.cos(a*2*np.pi/15+q*2.6),0,1)**6;ft=.90-.34*q**2.2-.20*tuft*(q>.35)-.14*far-.10*ease((a*.004-.1)/.4);o[fur]=tone(FUR,ft)[fur];rim=on&~fur&(E(~fur)<=4.2);o[rim]=tone(PINK,t-.42)[rim]
    seam=on&~far&(E(~far)<=5) if far.any() else np.zeros(on.shape,bool);ink=on&(e<=LINE);dark=s.ref.sum(-1)<150;ink&=~(bare&dark)[near[0],near[1]];ink|=seam;o[ink]=INK;own=on.copy()
    if turn is not None:ribbon(o,s,u*(1 if s.view=='front' else 1.08),own,bare)
    if s.view=='right':ribbon(o,s,(s.lx-cx-62)*1.7,own,bare)
    return o,own
def ribbon(o,s,u,on,bare):
    """목 앞의 산호색 리본. 고리 두 개와 짧은 꼬리 두 개"""
    x,y=u,s.ly-119;k=abs(x);free=~bare
    def part(m,t):
        m&=free;e=E(m)<=4.6;o[m]=tone(CORAL,t)[m];o[m&e]=(112,34,44);on[m]=True
    c=20+k*.62;part((k>4)&(k<37)&(y>c-13-(k-4)*.10)&(y<c+9-(k-22)*.55*(k>22)),.62-.012*(y-18)+.1*np.cos(k*.3))                                            # 꼬리
    r=np.hypot((k-25)/25,(y+1)/np.interp(k,(0,12,34,50),(6,13,20,17)));part((r<1)&(k>3),.72-.30*np.exp(-((k-9)/7)**2)+.22*np.exp(-(((k-30)/9)**2+((y+6)/6)**2))-.010*y)
    part(np.hypot(x/11,y/12)**2.6+0*x<1,.80-.02*y)
# ── 원피스 ────────────────────────────────────────────────
WAIST,LOW=214,356
FLARE={'front':(256,94,130,0),'front-right':(243,92,125,.25),'right':(219,66,94,None),'back-right':(235,92,125,None),'back':(256,94,130,None),'front-left':(269,92,125,-.25)}
def dress(s,flare=None):
    o=s.ref.copy();lx,ly=s.lx,s.ly;cx,w0,w1,turn=flare or FLARE[s.view];side=s.view=='right';h=(ly-WAIST)/(LOW-WAIST);half=w0+(w1-w0)*h.clip(0,1.05)**1.1;u=(lx-cx)/half;lace=.022*bump(u,.115)-.03*u*u;arm=np.zeros(u.shape,bool)
    for k in s.front:arm|=s.n if k=='n' else s.f
    for m in s.hand.values():arm|=s.f&m
    body=T.grow(s.trunk,8)&(ly>84);skirt=(abs(u)<1)&(h>=0)&(h<.985+lace);skirt|=body&(h>=0)&(ly<LOW-16);skirt=gaussian_filter(skirt.astype(float),2.2)>.5
    mid=cx+(turn or 0)*92;v=abs(lx-(mid if turn is not None else cx));k=.72 if side else 1;scoop=np.interp(v,np.array((0,24,44,58,70))*k,(146,142,126,104,60)) if turn is not None else np.interp(v,np.array((0,30,50,64))*k,(126,120,104,60));hole=np.interp(ly,(60,120,160,184),np.array((70,76,82,200))*k);top=body&(h<.02)&(ly>scoop)&(abs(lx-cx-(turn or 0)*22)<hole)
    if side:top=body&(h<.02)&(ly>104+30*abs((lx-cx)/70)**3)                                                     # 옆모습의 어깨는 팔이 가린다
    on=(top|skirt)&~arm;on&=T.opened(on,8)|(ly>170)|T.grow(arm,10);z,_=label(on);n=np.bincount(z.ravel());n[0]=0;on=n[z]>300;e=E(on)
    f=np.cos((u*3.4+.18)*np.pi)*.6+np.cos((u*5.9-.4)*np.pi)*.4;t=np.where(skirt,.72+.24*f*ease(h*1.8)-.16*ease((abs(u)-.7)/.3)-.22*np.exp(-((h-.03)/.05)**2),.86-.30*ease((abs(lx-cx)/half-.62)/.4)-.12*ease((ly-150)/60)*ease((lx-cx)/60));t-=.10*ease(((lx-cx)/half-.2)/.8);o[on]=tone(WHITE,t)[on]
    trim=on&top&~skirt&(E(~(body&(ly<=scoop)))<=11);o[trim]=tone(PINK,.62);w=on&(abs(ly-WAIST-3*np.cos((lx-cx)/110*1.5))<5.2);o[w]=tone(PINK,.60-.1*np.cos(lx*.16))[w];line=on&(abs(ly-WAIST-3*np.cos((lx-cx)/110*1.5))>5.2)&(abs(ly-WAIST-3*np.cos((lx-cx)/110*1.5))<7);o[line]=tone(PINK,.12)
    b=on&skirt&(h>.90+lace);o[b]=tone(PINK,.70+.2*f)[b];b=on&skirt&(abs(h-.90-lace)<.011);o[b]=tone(PINK,.22)
    for i in range(-4,5):                                                                  # 치맛단 위의 하트와 황금빛 점
        c=i*.245+.02;X=(u-c)*half;Y=ly-(WAIST+.76*(LOW-WAIST));H=(np.hypot(abs(X)-4.2,Y+1.8)<5.4)|((abs(X)<9.2-(Y+.2)*.98)&(Y>-.2)&(Y<9.6));o[on&skirt&H&(e>LINE)]=(243,146,164);X=(u-c-.1225)*half;o[on&skirt&(np.hypot(X,Y-1)<3.2)&(e>LINE)]=(222,178,132)
    touch=binary_dilation(arm,iterations=LINE+2)&(E(on|arm)>LINE)&((ly>158)|side);o[on&(e<=LINE)&~touch]=INK;return o,on
DRAW={CAPE:cape,DRESS:dress}
def between(name,a,b,u):
    """동작 사이의 장면"""
    o,on=DRAW[name](moving(a,b,u));return o.clip(0,255).round().astype('uint8'),T.opened(on,2)
def one(job):
    name,key=job;s=standing(key) if isinstance(key,str) else moving(key,key,0);return DRAW[name](s)[0]
def drawn(name):
    keys=[*ORDER,*((act,i) for act in tee3.ACTS for i in range(6))]
    with ProcessPoolExecutor(4) as pool:got=dict(zip(keys,pool.map(one,[(name,k) for k in keys],chunksize=2)))
    return got
MAKE={CAPE:dict(part='외투',slot='outer',id='costume-044',draw='cape3'),DRESS:dict(part='원피스',slot='onepiece',id='costume-045',draw='cape3')}
def look(folder,*names):
    for n in names or MAKE:
        g=drawn(n);rows=[np.concatenate([g[v] for v in ORDER],1)]+[np.concatenate([g[act,i] for i in range(6)],1) for act in tee3.ACTS];Image.fromarray(np.concatenate(rows).clip(0,255).astype('uint8')).resize((1920,1600),Image.LANCZOS).save(f'{folder}/{n}.png')
def stands(name):
    """서 있는 여덟 방향의 도트. 선까지 이미 그려져 있어 wear3.main처럼 맨팔 옆에 선을 덧그리지 않는다. 원피스와 팔 사이의 실틈만 옆의 천으로 메운다"""
    import wear3
    from body3 import grow
    S_,P=wear3.stand(name);d=BASE/f'dots/{name}';d.mkdir(parents=True,exist_ok=True);out={n:wear3.snap(*v,P) for n,v in S_.items()}
    for v in('right','back-right'):out.setdefault(v.replace('right','left'),out[v][:,::-1].copy())
    for v,a in out.items():
        if name==DRESS:on=a[...,3]>0;arm=np.asarray(Image.open(BASE/f'dots/light/arms-{v}.webp').convert('RGBA'))[...,3]>0;gap=~on&~arm&T.closed(on|arm,3)&grow(on,3)&grow(arm,3);gap[:np.nonzero(on.any(1))[0][0]+30]=False;near=E(~(on&(E(on)>5)),return_distances=False,return_indices=True);a[gap]=a[near[0][gap],near[1][gap]]
        Image.fromarray(np.ascontiguousarray(a)).save(d/f'stand-{v}.webp',lossless=True,exact=True)
def dress_icon():
    """옷장 아이콘: 서 있는 그림에는 팔 자리가 비어 있어, 팔이 없는 앞모습을 따로 그린다"""
    import wear3
    s=standing('front');s.front=[];s.trunk=(s.ly>84)&(s.ly<330)&(abs(s.lx-256)<np.interp(s.ly,(84,118,136,158,214,330),(50,52,56,72,66,60)));o,on=dress(s,(256,78,134,0));o,on=wear3.soften(o.clip(0,255).round().astype('uint8'),on);a=wear3.snap(o,wear3.whole(on),wear3.stand(DRESS)[1]);y,x=np.nonzero(a[...,3]);return np.ascontiguousarray(a[y.min():y.max()+1,x.min():x.max()+1])
def main(*names):
    from gown3 import sheet
    names=names or list(MAKE);book=json.loads(BOOK.read_text(encoding='utf-8'));book.update({n:MAKE[n] for n in names});BOOK.write_text(json.dumps(dict(sorted(book.items())),ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    for n in names:
        g=drawn(n);sheet([g[v] for v in ORDER]).save(BASE/f'wear/{n}.png',optimize=True)
        for act,f in tee3.ACTS.items():sheet([g[act,i] for i in range(6)]).save(BASE/act/f'wear/{n}-{f}.png',optimize=True)
    import wear3,export3
    wear3.KIND.update({n:MAKE[n] for n in names});export3.WEAR.update({n:MAKE[n]['slot'] for n in names})
    for n in names:stands(n)
    print(export3.main(*names))
    if DRESS in names:export3.save((export3.OUT/DRESS/'icon.webp',dress_icon()))
    export3.listing()
if __name__=='__main__':
    look(sys.argv[2],*sys.argv[3:]) if sys.argv[1:2]==['--look'] else main(*sys.argv[1:])
