"""분홍 리본 케이프(044), 하얀 민소매 원피스(045), 검은 매듭단추 원피스(039)를 만든다: python tools/hd-wear/cape3.py [이름…]     미리보기만: cape3.py --look 폴더 [이름…]

받은 그림 없이 도형으로 그린다. 서 있는 여섯 칸, 동작 24칸, 그 사이 장면이 모두 같은 함수에서 나오므로 어디에서도 옷이 뜯기거나 모양이 튀지 않는다.
케이프는 몸통과 두 팔을 한 장으로 덮는 천이다. 목에서 0, 밑단에서 1이 되는 높이(φ)를 몸통과 팔에서 따로 재어 섞고, 흰 털 깃·분홍 천·흰 털 밑단을 그 높이로 나눈다. 팔을 들면 천도 팔을 따라 들린다.
원피스는 몸판, 접힌 주름이 있는 치마, 부푼 소매다. 옷마다 다른 것은 STYLE에 적는다. 자리는 서 있는 그림의 픽셀(한 단위 14px, 턱끝 y=78)이다.
"""
import json,sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation,distance_transform_edt as E,gaussian_filter,label
import motion3 as M
import body3,tee3,tween3 as T
from sheets3 import ROOT,ORDER,G,FOOT,MID
BASE=ROOT/'art/player/base3';BOOK=BASE/'wear.json';CAPE,DRESS,GOWN='044-ribbon-cape','045-white-dress','039-black-knot-dress';LINE=7;INK=np.array((50,28,40),float)
yy,xx=np.mgrid[:512,:512].astype(float)
FUR=[(0,(168,150,186)),(.25,(206,190,216)),(.5,(236,226,238)),(.75,(254,250,250)),(1,(255,255,255))];PINK=[(0,(184,78,96)),(.25,(222,116,126)),(.5,(246,158,162)),(.75,(255,196,194)),(1,(255,234,228))]
CORAL=[(0,(160,44,50)),(.35,(220,84,80)),(.65,(246,130,116)),(1,(255,212,196))];WHITE=[(0,(160,142,180)),(.25,(200,186,212)),(.5,(234,226,238)),(.75,(253,250,252)),(1,(255,255,255))]
CLOTH=[(0,(12,10,16)),(.25,(30,27,37)),(.5,(54,50,63)),(.75,(94,89,107)),(1,(158,152,172))];SILVER=[(0,(120,114,134)),(.45,(226,224,234)),(1,(255,255,255))];GOLD=[(0,(178,112,52)),(.6,(240,190,104)),(1,(255,238,186))]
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
FLAP=lambda s:np.interp(s,(-34,-14,6,24,40,62,84,102,130),(28,38,44,40,36,38,46,49,46))      # 털 깃과 털 밑단은 부풀고 가운데 천은 잘록하다
def drape(s,arms):
    """몸통과 arms의 팔을 덮은 천의 자리, φ, 밑단을 따라가는 가로 좌표"""
    cx,k,_=CENTER[s.view];half=np.interp(s.ly,(74,88,102,120,140,160,186,214,HEM+30),(30,42,68,98,102,100,104,118,120))*k;hull=(abs(s.lx-cx)<half)&(s.ly>76)|T.grow(s.trunk,8)&(s.ly>96)&(s.ly<HEM+20)&(s.whole|('n' in arms));ph=(s.ly-NECK)/(HEM-NECK);d=np.maximum(abs(s.lx-cx)-half*.45,0);W=1/(d**2+120);F=W*ph;A=W*(s.lx-cx)
    for a in arms:
        r,q,v=path(s.J[a]);hull|=(r<FLAP(q))|T.grow(s.n if a=='n' else s.f,8)&(q<REACH+24);w=1/(r**2+120);F=F+w*(SHOULDER+(1-SHOULDER)*q/REACH);A=A+w*(v*(1 if s.J[a][0][0]<cx else -1)*(-1 if s.J[a][0][0]<cx else 1)+(s.J[a][0][0]-cx));W=W+w
    return T.closed(hull,26),F/W,A/W
bump_=lambda a:bump(a,21)
def bump(a,n):return np.abs(np.sin(a*np.pi/n))
LOBE=29                                                                                  # 털 뭉치 하나의 너비
def fluff(a,q,n,seed=0.):
    """털 뭉치의 밝기. a는 가로, q는 0(위)~1(아래), n은 뭉치 줄 수. 둥근 뭉치마다 왼쪽 위가 밝고 오른쪽 아래에 그늘이 진다"""
    out=np.full(a.shape,.24)
    for k in range(n):
        w=LOBE;x=((a/w+k*.5+seed)%1-.5)*w;y=(q-(k+.55)/n)*n*34;d=np.hypot(x/(w*.56),y/24.);out=np.where(d<1,1.04-.62*d**2.6-.24*ease((x+y)/20),out)
    return out
def cape(s):
    """(그림, 옷인 곳)"""
    o=s.ref.copy();main,ph,a=drape(s,'nf' if s.whole else [k for k in s.J if k in s.front]);far=np.zeros(main.shape,bool);cx,k,turn=CENTER[s.view];edge=lambda ph,a:ph<.955+.095*bump(a,LOBE)**.7
    on=main&edge(ph,a)
    if not s.whole and len(s.J)>1:                                                         # 비스듬한 모습의 먼 팔은 몸통 뒤에서 나온다
        b=next(k for k in s.J if k not in s.front);h,p2,a2=drape(s,[b]);far=h&edge(p2,a2)&~on;ph=np.where(far,p2,ph);a=np.where(far,a2,a);on|=far
    bare=np.zeros(on.shape,bool)
    for k_ in s.front:                                                                     # 밑단 밖으로 나온 팔은 케이프 앞에 있다
        r,q,_=path(s.J[k_]);m=(s.n if k_=='n' else s.f);bare|=m&(q>REACH-2+9*bump(_,LOBE))
    for m in s.hand.values():bare|=(s.f&m)
    bare=T.opened(bare,5);on&=~bare;mid=cx+(turn or 0)*88+0*s.ly;gap=np.zeros(on.shape,bool);u=s.lx-mid
    if turn is not None:open_=(s.ly-140)*.46;gap=(abs(u)<open_)&(s.ly>140)&on&~far;on&=~gap
    z,_=label(on);n=np.bincount(z.ravel());n[0]=0;on=n[z]>500;on=T.opened(on,7);e,near=E(on,return_indices=True)
    pl=a*2*np.pi/46+.5;t=.52+.26*np.cos(pl)+.10*np.cos(pl*2.1+1.)-.34*ease((.44-ph)/.10)-.10*ease((ph-.56)/.2)-.14*far+.30*np.exp(-((np.cos(pl)-1)/.10)**2)*np.exp(-((ph-.56)/.09)**2);o[on]=tone(PINK,t)[on]      # 접힌 자리가 깊은 비단
    ca,cb=.35+.05*bump(a,LOBE)**.7,.72-.05*bump(a+LOBE/2,LOBE)**.7;collar=ph<ca;hem=ph>cb;trim=np.zeros(on.shape,bool)
    if turn is not None:trim=on&~far&(abs(u)<(s.ly-140)*.46+17+3*bump(s.ly,20))&(s.ly>132)
    fur=on&(collar|hem|trim);ft=np.where(collar,fluff(a,(ph/.38).clip(0,1),2),np.where(hem,fluff(a,((ph-.70)/.34).clip(0,1),1),fluff(s.ly*1.2,np.full(on.shape,.5),1)))-.14*far-.12*ease((a-30)/70);ft=np.where(trim&~collar&~hem,ft.clip(.55,1),ft);o[fur]=tone(FUR,ft)[fur];rim=on&~fur&(E(~fur)<=5);o[rim]=tone(PINK,t-.46)[rim]
    seam=on&~far&(E(~far)<=5) if far.any() else np.zeros(on.shape,bool);ink=on&(e<=LINE);dark=s.ref.sum(-1)<150;ink&=~(bare&dark)[near[0],near[1]];ink|=seam;o[ink]=INK;own=on.copy()
    if turn is not None:ribbon(o,s,u*(1 if s.view=='front' else 1.08),own,bare)
    if s.view=='right':ribbon(o,s,(s.lx-cx-62)*1.7,own,bare)
    return o,own
def ribbon(o,s,u,on,bare):
    """목 앞의 산호색 리본. 고리 두 개와 긴 꼬리 두 개"""
    x,y=u/1.28,(s.ly-122)/1.28;k=abs(x);free=~bare
    def part(m,t):
        m&=free;e=E(m)<=4.6;o[m]=tone(CORAL,t)[m];o[m&e]=(104,26,38);on[m]=True
    c=26+k*.95;part((k>3)&(k<31)&(y>c-15-(k-4)*.10)&(y<c+13-(k-18)*.75*(k>18)),.60-.014*(y-18)+.24*np.cos(k*.42))                                            # 꼬리
    r=np.hypot((k-25)/25,(y+1-.10*k)/np.interp(k,(0,12,34,50),(6,13,21,18)));part((r<1)&(k>3),.62-.44*np.exp(-((k-8)/6)**2)+.42*np.exp(-(((k-30)/9)**2+((y+7)/5)**2))-.018*y-.20*np.exp(-((y-4-(k-8)*.12)/2.4)**2)*(k<30))
    part(np.hypot(x/11,y/12)**2.6+0*x<1,.80-.03*y)
# ── 원피스 ────────────────────────────────────────────────
WAIST=212
CENTER2={'front':(256,1,0),'front-right':(243,.96,.25),'right':(219,.74,None),'back-right':(235,.96,None),'back':(256,1,None),'front-left':(269,.96,-.25)}      # 가운데, 너비 비율, 앞 가운데가 돌아간 정도
# 옷마다 다른 것: 색, 허리와 치맛단의 반너비, 치맛단 높이, 주름 수, 소매 길이(0이면 민소매), 목선(가운데, 어깨 쪽)
STYLE={DRESS:dict(ramp=WHITE,base=.80,deep=.46,wide=(88,146),low=346,folds=4.6,sleeve=0,neck=(146,142,126,104,60),ink=INK),
 GOWN:dict(ramp=CLOTH,base=.46,deep=.36,wide=(86,156),low=352,folds=4.2,sleeve=64,neck=(84,84,88,97,104),ink=np.array((12,9,15),float))}
def gown(s,name=DRESS,bare=False):
    """(그림, 옷인 곳). bare면 팔이 없는 모양을 그린다(아이콘)"""
    y=STYLE[name];o=s.ref.copy();lx,ly=s.lx,s.ly;cx,k,turn=CENTER2[s.view];side=s.view=='right';LOW=y['low'];w0,w1=(v*k for v in y['wide']);C=y['ramp'];ink=y['ink'];h=(ly-WAIST)/(LOW-WAIST);half=w0+(w1-w0)*h.clip(0,1.1)**1.25+7*ease((h-.80)/.2);u=(lx-cx)/half;a=np.arcsin(u.clip(-1,1))/(np.pi/2)
    arm=np.zeros(u.shape,bool)
    if not bare:
        for j in s.front:arm|=s.n if j=='n' else s.f
        for m in s.hand.values():arm|=s.f&m
    # 치마: 둥글게 접힌 주름. 접힌 골에서는 치맛단이 들려 안쪽이 보인다
    w=np.cos((a*y['folds']+.35)*np.pi);lift=.10*abs(u)**3;hem=1.0+.055*w-lift;back=(abs(u)<.985)&(h>=0)&(h<.985-lift)&(h>=hem);skirt=(abs(u)<1)&(h>=0)&(h<hem);body=T.grow(s.trunk,8)&(ly>80);skirt|=body&(h>=0)&(ly<LOW-26)
    v=abs(lx-(cx+turn*92 if turn is not None else cx));f=.72 if side else 1;n=y['neck'];scoop=np.interp(v,np.array((0,24,44,58,70))*f,n) if turn is not None else np.interp(v,np.array((0,30,50,64))*f,(n[1]-22 if not y['sleeve'] else n[0],n[2]-6 if not y['sleeve'] else n[1],n[3],n[4]));top=body&(h<.02)&(ly>scoop)
    if not y['sleeve']:top&=abs(lx-cx-(turn or 0)*22)<np.interp(ly,(60,120,160,184),np.array((70,76,82,200))*f)
    if side:top=body&(h<.02)&(ly>(104 if not y['sleeve'] else 96)+30*abs((lx-cx)/70)**3)
    skirt=gaussian_filter(skirt.astype(float),3.)>.5;on=(top|skirt|back)&~arm;on&=T.opened(on,8)|(ly>170)|T.grow(arm,10);z,_=label(on);q=np.bincount(z.ravel());q[0]=0;on=q[z]>300;back&=on&~skirt
    slope=-np.sin((a*y['folds']+.35)*np.pi);grow_=ease(h*1.5-.02);t=y['base']+y['deep']*grow_*(.62*w+.20*slope)-.55*y['deep']*np.exp(-((h-.03)/.06)**2)-.5*y['deep']*ease((abs(u)-.74)/.26)+.10*grow_*np.exp(-((w-1)/.06)**2)
    gx=(lx-cx)/(w0+6);tb=y['base']+.10-y['deep']*(.62*ease((abs(gx)-.52)/.5)+.34*ease((ly-168)/44)*(.5+.5*np.cos(gx*9)))+.12*np.exp(-((gx+.30)/.22)**2)*np.exp(-((ly-150)/26)**2)-.12*ease((gx-.1)/.8);o[on]=tone(C,np.where(h>=0,t,tb))[on];o[back]=tone(C,y['base']-1.05*y['deep']-.02*w)[back]
    fold=on&skirt&~back&(h>.30+.12*np.cos(a*17))&(abs(slope)<.16+.16*h)&(w<0)&(h<hem-.01);o[fold]=tone(C,y['base']-.98*y['deep'])                                              # 골을 따라 올라가는 접힌 선
    lip=on&back&(E(~(skirt&on))<=4.5);o[lip]=ink;edge=lambda m,d:on&m&(E(~m)<=d)
    if name==DRESS:
        lace=(h>hem-.150+.018*bump(a*100,5.2))&skirt&on&~back;o[lace]=tone(WHITE,(.96-.40*bump(a*100+2.6,5.2)**5-.30*ease((h-hem+.05)/.05)+.20*w))[lace];line=skirt&on&(abs(h-hem+.150-.018*bump(a*100,5.2))<.017);o[line]=tone(PINK,.34+.16*w)[line];b2=skirt&on&(abs(h-hem+.215)<.022);o[b2]=tone(PINK,.62+.22*w)[b2]
        trim=on&top&(E(~(body&(ly<=scoop)))<=13);o[trim]=tone(PINK,.62-.3*(bump(lx,9)>.9))[trim];sash=on&(abs(ly-WAIST-3*np.cos((lx-cx)/70))<9);o[sash]=tone(PINK,(.62+.26*np.cos(gx*5+.6)-.05*(ly-WAIST)))[sash];sl=on&(abs(abs(ly-WAIST-3*np.cos((lx-cx)/70))-10)<1.6);o[sl]=tone(PINK,.06)
        for c,g in((-.52,0),(.50,0),(0.02,1)):                                                 # 치맛단의 작은 리본과 금빛 장식
            X=(u-c)*half;Y=ly-(WAIST+.755*(LOW-WAIST));free=on&skirt&(E(on)>LINE-1)
            if g:m=(abs(X)/8+abs(Y)/11<1)&free;e=(abs(X)/11.5+abs(Y)/14.5<1)&free&~m;o[e]=GOLD[0][1];o[m]=tone(GOLD,.8-.05*(X+Y))[m]
            else:
                kx=abs(X);r=np.hypot((kx-12)/12,Y/np.interp(kx,(0,8,18,25),(3,7,11,9)));m=((r<1)|(np.hypot(X,Y)<6)|((kx>2)&(kx<13)&(Y>2)&(Y<15+kx*.3)))&free;e=T.grow(m,3)&free&~m;o[e]=tone(PINK,.0);o[m]=tone(CORAL,.74-.03*Y+.2*np.exp(-((kx-14)/4)**2)-.35*(kx<5)*(Y<8))[m]
    else:
        st=on&skirt&~back&(abs(h-hem+.075)<.010);o[st]=tone(C,.86)
        belt=on&(abs(ly-WAIST-3*np.cos((lx-cx)/70))<2.2);o[belt]=ink
        if turn is not None:col=on&top&(v<44*f)&(abs(ly-108+.0045*(lx-cx-turn*92)**2)<2.4);o[col]=ink
    sl=np.zeros(on.shape,bool)
    if y['sleeve']:                                                                        # 어깨에서 부풀었다가 끝단에서 오므라드는 소매
        near=s.front if not bare else list(s.J)
        for j in sorted(s.J,key=lambda j:j in near):
            r,q,vv=path(s.J[j]);e=y['sleeve'];m=(s.n if j=='n' else s.f);wide=np.interp(q,(-34,-12,14,36,e-12,e,e+7),(20,38,47,48,40,35,37));puff=((r<wide)&(q<e+6+2.5*np.cos(vv*.5))|m&(q<e))&(ly>92)&(q>-40)
            puff=gaussian_filter(puff.astype(float),2.)>.5
            if j not in near:puff&=~on&~arm
            for hm in s.hand.values():puff&=~(s.f&hm)
            if j in near:
                for i2 in near:
                    if i2!=j:puff&=~((s.n if i2=='n' else s.f)&(path(s.J[i2])[1]>e))
            if puff.sum()<200:continue
            x=vv/wide*(1 if s.J[j][0][0]<cx else -1);g=ease((q-e+34)/30);gt=ease((-q+10)/34);tt=y['base']+.16-y['deep']*(.95*abs(x)**2.4+.55*g*(.5+.5*np.cos(x*15+1))+.40*gt*(.5+.5*np.cos(x*12)))+.34*np.exp(-(((x+.28)/.26)**2+((q-20)/15)**2))-.10*(j not in near);cuff=q>e-8
            tt=np.where(cuff,y['base']+.12-.5*y['deep']*abs(x)**2,tt);o[puff]=tone(C,tt)[puff];ln=puff&(abs(q-e+9)<2.2);o[ln]=ink;ed=puff&(E(puff)<=(LINE if j in near else LINE));ed&=~(T.grow(m&(q>e-2),6)&(q>e+3)&False);o[ed]=ink;on|=puff;sl|=puff
        if turn is not None:                                                                # 은빛 매듭단추
            for yy_ in(120,160,196,242,290):
                w_=w0+(w1-w0)*np.clip((yy_-WAIST)/(LOW-WAIST),0,1)**1.25;knot(o,lx,ly,cx+turn*(w_ if yy_>WAIST else w0)*.95,yy_,1.18,1 if s.view=='front' else .92,on&~sl&(E(on)>LINE*.6))
            slit=on&skirt&~back&(abs(lx-(cx+turn*(half if s.view!='front' else 0)*.95))<(ly-(LOW-34))*.16)&(ly>LOW-34);on&=~slit;ed=on&(E(~slit)<=5) if slit.any() else slit;o[ed]=ink
    out=E(on|arm);touch=binary_dilation(arm,iterations=LINE+2)&(out>LINE)&((ly>158)|side)&~sl;e=E(on);o[on&(e<=LINE)&~touch]=ink
    return o,on
def knot(o,lx,ly,x,y,s,sx,keep):
    """은빛 매듭단추: 가운데 매듭과 양옆 고리, 끝의 작은 방울"""
    a=(lx-x)/(s*sx);b=(ly-y)/s;k=abs(a);d=np.minimum.reduce([np.hypot(a,b)-7.6,np.hypot((k-15)/1.3,b)-5.6,np.maximum(k-20,abs(b)-2.6),np.hypot(k-23,b)-3.6]);m=(d<0)&keep;e=(d<3.6)&keep&~m;o[e]=CLOTH[0][1];o[m]=tone(SILVER,.86-b/12-a/70-.7*(np.hypot((k-15)/1.3,b)<1.8))[m]
DRAW={CAPE:cape,DRESS:gown,GOWN:lambda s:gown(s,GOWN)}
def between(name,a,b,u):
    """동작 사이의 장면"""
    o,on=DRAW[name](moving(a,b,u));return o.clip(0,255).round().astype('uint8'),T.opened(on,2)
def one(job):
    name,key=job;s=standing(key) if isinstance(key,str) else moving(key,key,0);return DRAW[name](s)[0]
def drawn(name):
    keys=[*ORDER,*((act,i) for act in tee3.ACTS for i in range(6))]
    with ProcessPoolExecutor(4) as pool:got=dict(zip(keys,pool.map(one,[(name,k) for k in keys],chunksize=2)))
    return got
MAKE={CAPE:dict(part='외투',slot='outer',id='costume-044',draw='cape3'),DRESS:dict(part='원피스',slot='onepiece',id='costume-045',draw='cape3'),GOWN:dict(part='원피스',slot='onepiece',id='costume-039',draw='cape3',dark=True)}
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
        if name in STYLE:on=a[...,3]>0;arm=np.asarray(Image.open(BASE/f'dots/light/arms-{v}.webp').convert('RGBA'))[...,3]>0;gap=~on&~arm&T.closed(on|arm,3)&grow(on,3)&grow(arm,3);gap[:np.nonzero(on.any(1))[0][0]+30]=False;near=E(~(on&(E(on)>5)),return_distances=False,return_indices=True);a[gap]=a[near[0][gap],near[1][gap]]
        Image.fromarray(np.ascontiguousarray(a)).save(d/f'stand-{v}.webp',lossless=True,exact=True)
def dress_icon(name=DRESS):
    """옷장 아이콘: 서 있는 그림에는 팔 자리가 비어 있어, 팔이 없는 앞모습을 따로 그린다"""
    import wear3
    s=standing('front');s.front=[] if not STYLE[name]['sleeve'] else list(s.J);s.trunk=(s.ly>78)&(s.ly<310)&(abs(s.lx-256)<np.interp(s.ly,(84,118,136,158,214,310),(50,52,56,74,70,60) if not STYLE[name]['sleeve'] else (40,74,78,78,72,60)));o,on=gown(s,name,True);o,on=wear3.soften(o.clip(0,255).round().astype('uint8'),on);a=wear3.snap(o,wear3.whole(on),wear3.stand(name)[1]);y,x=np.nonzero(a[...,3]);return np.ascontiguousarray(a[y.min():y.max()+1,x.min():x.max()+1])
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
    for n in names:
        if n in STYLE:export3.save((export3.OUT/n/'icon.webp',dress_icon(n)))
    export3.listing()
if __name__=='__main__':
    look(sys.argv[2],*sys.argv[3:]) if sys.argv[1:2]==['--look'] else main(*sys.argv[1:])
