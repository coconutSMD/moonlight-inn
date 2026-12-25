"""분홍 리본 케이프(044), 하얀 민소매 원피스(045), 검은 매듭단추 원피스(039)를 만든다: python tools/hd-wear/cape3.py [이름…]     미리보기만: cape3.py --look 그림.png [이름…]

그리는 법은 cloth3.py에 있다. 모양과 색은 받은 도트 그림을 한 도트씩 재어 정했다.
케이프는 몸통과 두 팔을 한 장으로 덮는 천이다. 목에서 0, 밑단에서 1이 되는 높이(φ)를 몸통과 팔에서 따로 재어 섞고, 털 깃·분홍 천·털 밑단을 그 높이로 나눈다. 팔을 들면 천도 팔을 따라 들린다.
원피스는 가슴에서 치맛단까지 한 번에 퍼지는 천이다. 주름은 몸 둘레의 각도로 적으므로 방향이 바뀌어도 같은 자리에 있다.
"""
import sys
import numpy as np
from cloth3 import Board,U,xx,yy,E,closed,crop,ease,edge,grain,grow,look,main,moving,path,shrink,standing,tidy
CAPE,DRESS,GOWN='044-ribbon-cape','045-white-dress','039-black-knot-dress';INK=(50,28,40)
WHITE=[(180,162,194),(212,199,222),(236,228,241),(252,248,250),(255,255,255)];PINK=[(212,140,151),(233,172,180),(250,193,199),(255,211,212),(255,231,228)];CORAL=dict(K=(162,84,84),d=(200,112,108),m=(226,139,131),l=(243,172,163),h=(255,214,204));SOFT=dict(K=(214,122,126),d=(228,146,146),m=(243,172,166),l=(255,208,200),h=(255,234,226));GOLD=dict(g=(202,160,112),y=(244,214,162),h=(255,246,224))
BLACK=[(21,19,26),(32,30,38),(43,41,49),(52,50,58),(61,59,68),(75,72,84)];LINE=(13,10,16);PLUM=[(56,42,60),(74,58,78),(92,72,96)];SILVER=dict(W=(246,243,250),w=(190,186,200),m=(112,107,122),k=(22,19,27));BUTTON=['...W...','wWwWwWw','mwmWmwm','..kwk..']
# 가운데, 너비 비율, 앞 가운데가 돌아간 정도(보이지 않으면 None), 앞이 돌아간 각도
CENTER={'front':(256,1,0,0),'front-right':(243,.96,.25,14.5),'front-left':(269,.96,-.25,-14.5),'right':(219,.74,None,90),'back-right':(235,.96,None,165.5),'back':(256,1,None,180)}
bump=lambda a,n:np.abs(np.sin(a*np.pi/n))
# ── 케이프 ────────────────────────────────────────────────
NECK,HEM,REACH,SHOULDER,PUFF=84,240,112,.28,92                                           # 목과 밑단의 높이, 팔을 따라 덮는 길이, 어깨의 φ, 깃 털 뭉치 하나의 너비
CUFF=((-60,0,16,28,40,52,70,90,106,118,128),(56,58,57,49,38,40,49,57,55,45,24))                    # 팔을 따라간 길이마다의 두께. 털 깃과 털 밑단은 부풀고 그 사이가 잘록하다
BOW=['....KKK...KKK....','..KKhlmK.KmlhKK..','.KhhllmdKdmllhhK.','KlhllmdKmKdmllhlK','KllmmdKmhmKdmmllK','KlmmdK.KmK.KdmmlK','KlmdK.KlKlK.KdmlK','KmdK..KlKlK..KdmK','.KK..KlmKmlK..KK.','.....KmdKdmK.....','.....KK...KK.....']
SIDEBOW=['..KKKK..','KKlhhlK.','KllhhllK','KmllmmmK','KdmmmddK','.KdKKmK.','..KlmK..','..KlmK..','.KlmK...','.KmdK...','..KK....']
def drape(s,arms):
    """몸통과 arms의 팔을 덮은 천의 자리, φ, 밑단을 따라가는 가로 좌표. 팔의 가로 좌표는 몸통과 같은 방향이라야 한다(뒤집히면 털 뭉치와 물결이 사라지고 얼룩이 진다)"""
    cx,k,*_=CENTER[s.view];half=np.interp(s.ly,(72,80,92,108,128,146,172,206,HEM,HEM+30),(40,66,92,108,106,98,106,120,114,100))*k;half=np.interp(s.ly,(72,84,100,120,146,172,206,HEM,HEM+30),(34,50,72,85,84,96,110,106,90)) if s.view=='right' else half;hull=(abs(s.lx-cx)<half)&(s.ly>74)|grow(s.trunk,1)&(s.ly>92)&(s.ly<HEM+20)&(s.whole|('n' in arms));ph=(s.ly-NECK)/(HEM-NECK);d=np.maximum(abs(s.lx-cx)-half*.45,0);w=1/(d**2+120);F=w*ph;A=w*(s.lx-cx);sum_=w
    for a in arms:
        r,q,v=path(s.J[a]);hull|=(r<np.interp(q,*CUFF))|grow(s.n if a=='n' else s.f,1)&(q<REACH+20);w=1/(r**2+120);left=s.J[a][0][0]<cx;F=F+w*(SHOULDER+(1-SHOULDER)*q/REACH);A=A+w*(v+s.J[a][0][0]-cx);sum_=sum_+w
    return closed(hull,4),F/sum_,A/sum_
def fur(a,q,puff,tall,shift=0.):
    """털의 밝기(0~1). a는 가로, q는 0(위)~1(아래), tall은 털의 높이(px). 넓고 매끈한 흰 덩어리이고, 그늘은 둥근 아랫배와 뭉치 사이의 짧은 골에만 있다"""
    x=((a+shift)/puff%1-.5)*2;up=(1-q-.20*x*x)*tall/U;out=np.where(up<.9,.3,np.where(up<2.1,.5,.95));out=np.where(((1-abs(x))*puff/2<U*.55)&(q>.5),.3,out)
    dx,dy=(x-.44)*puff/2/U,(q-.34)*tall/U;out=np.where((abs(dx+dy*.7)<.6)&(dy>-.2)&(dy<2.2),.5,out)                                  # 짧은 털 결 한 줄
    return out
def cape(s):
    b=Board(s);cx,k,turn,_=CENTER[s.view];arms=[j for j in s.J if s.whole or j in s.front];hem=lambda ph,a:ph<.985+.075*bump(a+12,62)**.8
    main_,ph,a=drape(s,arms);on=main_&hem(ph,a);far=np.zeros(on.shape,bool)
    if not s.whole and len(s.J)>1:                                                         # 비스듬한 모습의 먼 팔. 몸통 쪽 천이 끊기지 않고 서서히 팔을 따라간다
        j=next(j for j in s.J if j not in s.front);h_,p2,_=drape(s,[j]);r,q,_=path(s.J[j]);ph=ph+(p2-ph)*ease(E(~on)/6.);far=tidy(h_&hem(ph,a)&~on&(q>-34+(r/46)**2*44),6);far=tidy(far|closed(on|far,9)&~on&grow(far,6),24);on|=far
    for j in s.front:                                                                      # 밑단 밖으로 나온 팔은 케이프 앞에 있다
        q=path(s.J[j])[1];on&=~((s.n if j=='n' else s.f)&(q>REACH+4))
    gap=np.zeros(on.shape,bool);u=s.lx-(cx+(turn or 0)*88)
    if turn is not None:gap=(abs(u)<(s.ly-150)*.44)&(s.ly>150)&on&~far
    on=tidy(on&~gap,30);b.over=on&~np.any([grow(s.n if j=='n' else s.f,2)&(path(s.J[j])[1]>REACH+14) for j in s.front]+[np.zeros(on.shape,bool)],0)
    for m in s.hand.values():b.over&=~m
    # 천: 바깥쪽이 발그레하고 앞섶으로 갈수록 옅어지는 분홍. 깃 바로 밑에만 그늘이 있다
    b.put(on,PINK,np.maximum(.50+.42*np.exp(-(abs(u)/54)**2)*(turn is not None)+.14*np.cos(a*2*np.pi/104+1.2),.42)-.2*(abs((a+20)%104-52)<U*.5*np.clip(abs(np.gradient(a,axis=1))/U,.0,1))*(ph>.52))
    ca=.36+.085*bump(a,PUFF)**.7;cb=.70-.035*bump(a+31,62)**.7;collar,low=on&(ph<ca),on&(ph>cb);trim=on&~far&(abs(u)<(s.ly-150)*.44+15)&(s.ly>140) if turn is not None else np.zeros(on.shape,bool)
    b.put(on&grow(collar,1)&~collar,PINK,.3);b.put(trim,WHITE,np.where((u>0)&(abs(u)<(s.ly-150)*.44+8),.5,.95));b.put(collar,WHITE,fur(a,ph/ca,PUFF,64));b.put(low,WHITE,fur(a,(ph-cb)/(.99+.07*bump(a+12,62)**.8-cb),62,46,12))
    fold=on&~far&grow(far,1)&(ph>.50);b.put(fold&~low,PINK,.3);b.put(fold&low,WHITE,.3)           # 먼 팔 쪽으로 넘어가는 접힌 골
    b.put(edge(on),INK)
    if turn is not None:b.put(on&grow(gap,1)&~far&(s.ly>172),(172,152,186))                    # 앞섶의 가장자리는 옅은 보랏빛 선
    y=128
    if turn is not None:i=np.unravel_index(np.argmin((s.lx-cx-turn*92)**2+(s.ly-y)**2),xx.shape);b.stamp(BOW,(xx[i],yy[i]),CORAL,~far|on)
    elif s.view=='right':b.stamp(SIDEBOW,(cx+66,y),CORAL)
    b.over|=b.on&~on
    return b.done()
# ── 원피스 ────────────────────────────────────────────────
def robe(s,b,ramp,wide,low,neck,folds,level,deep,seed=0,rough_=.9,more=0.):
    """목에서 치맛단까지의 천을 찍는다. wide는 (높이들, 반너비들), low는 치맛단, neck은 가운데에서 벌어진 만큼마다의 목선 높이, folds는 (각도, 시작 높이, 세기)들, rough_는 결의 세기, more는 밝기에 더할 값. 돌려주는 것: (자리, 가로 비율 u, 반너비, 치맛단에서 올라온 도트 수)"""
    lx,ly=s.lx,s.ly;cx,k,turn,az=CENTER[s.view];half=np.interp(ly,*wide)*k;u=(lx-cx)/half;ang=np.degrees(np.arcsin(u.clip(-1,1)))-az;hem=low-9*abs(u.clip(-1,1))**2.4+4.*np.cos(np.radians(ang*6))*(1-abs(u.clip(-1,1))**3);v=abs(lx-(cx+turn*26 if turn is not None else cx));on=(grow(s.trunk,1)&(ly<low-30)|(abs(u)<1))&(ly<hem)&(ly>np.interp(v,*neck))
    on=tidy(on|closed(on&(ly>104),6)&(ly>112)&(ly<low-12)&(abs(u)<1.25),30);flare=ease((ly-190)/90);t=level-1.5*ease((abs(u)-.5)/.5)+rough_*grain((np.arcsin(u.clip(-1,1))+2)*9,ly/U,1,seed)-.5*ease((u-.1)/.7)+more
    for f,y0,amp in folds:
        q=np.radians(f+az)
        if np.cos(q)<.12:continue
        d=(lx-cx-np.sin(q)*half)/U;g=ease((ly-y0)/34)*(ly>y0);t=np.where((d>.5)&(d<2.6),t-.9*g*amp,t);t=np.where((d<-.5)&(d>-3.2),t+1.1*g*amp*flare,t);t=np.where((abs(d)<=.5)&(ly>y0),level-deep*amp,t)
    b.put(on,ramp,(t.round()+.5)/len(ramp));return on,u,half,(hem-ly)/U,v
LOWS={GOWN:359,DRESS:353}
def gown(s,arms=None):
    """검은 매듭단추 원피스(039). 광택 없는 천, 턱 밑까지 올라온 깃, 어깨를 덮는 짧은 소매"""
    b=Board(s);cx,k,turn,az=CENTER[s.view];low=LOWS[GOWN];near=[j for j in s.J if j in s.front] if arms is None else list(arms);far=[j for j in s.J if j not in near];lx,ly=s.lx,s.ly;L=70
    def sleeve(j,behind=None):
        r,q,v=path(s.J[j]);wide=np.interp(q,(-60,0,26,L,L+10),(43,45,48,50,50));m=(r<wide)&(q<L+3.5*np.cos(v/8))|(s.n if j=='n' else s.f)&(q<L-6)&(q>-20);m=tidy(m,20)
        if behind is not None:m&=~behind
        for h_ in s.hand.values():m&=~h_
        for i in near:
            if i!=j:m&=~((s.n if i=='n' else s.f)&(path(s.J[i])[1]>L))
        if m.sum()<12:return
        x=v/wide*(1 if s.J[j][0][0]<cx else -1);t=2.7-1.5*ease((abs(x)-.45)/.55)-.7*ease((x-.1)/.6)+.45*grain(v/U+40,q/U,1,7)-.8*ease((-q+4)/26)
        for f,a_ in((-.42,1),(.12,1),(.55,.8)):d=(x-f)*wide/U;g=ease((q-L+38)/26);t=np.where(abs(d)<=.5,np.where(q>L-34,.4,t),t);t=t+np.where((d<-.5)&(d>-2.4),1.1*g,0)
        b.put(m,BLACK,(t.round()+.5)/6);rose=np.hypot((x+.22)/.60,(q-24)/30)+.12*grain(v/U+9,q/U,1,2);b.c[m&(rose<1)]+=(4,0,5);b.c[m&(rose<.62)]+=(5,1,5);hem_=m&(q>L-9);b.put(hem_,PLUM,.2+.3*(x<0));b.put(edge(m),LINE);b.over|=m
    for j in far:sleeve(j)
    on,u,half,up,v=robe(s,b,BLACK,((76,92,104,122,150,190,212,250,300,low),(50,56,70,82,84,86,92,112,142,172)),low,((0,50,58,68,78),(76,78,84,96,106)),((-60,200,.9),(-33,150,.9),(-14,268,.6),(20,272,.6),(42,170,.9),(68,214,.9),(100,190,1),(130,236,.8),(154,176,.9),(180,256,.6),(-154,176,.9),(-130,236,.8),(-100,190,1)),3.2,2.,seed=11,rough_=.45,more=-.7*np.exp(-((ly-206)/9)**2))
    b.over&=~on;b.put(on&(up<2.1),PLUM,.15+.4*(np.cos(np.radians((np.degrees(np.arcsin(u.clip(-1,1)))-az)*6))>.2))                                   # 치맛단 안쪽의 붉은 기
    if turn is not None:
        mid=cx+turn*half*.95;col=on&(abs(ly-101+.004*(lx-cx-turn*26)**2)<U*.5)&(v<54);b.put(col,LINE);slit=on&(abs(lx-mid)<(ly-(low-34))*.24+1)&(ly>low-32);on2=on&~slit;b.on&=~slit|b.over;on=on2
    b.put(edge(on),LINE)
    if turn is not None:b.on&=~slit|b.over
    for j in near:sleeve(j)
    if turn is not None:                                                                    # 은빛 매듭단추
        for y in(118,160,206,254,302):
            w=(abs(ly-y)+abs(lx-(cx+turn*half*.95)));i=np.unravel_index(w.argmin(),w.shape);b.stamp(BUTTON,(xx[i],yy[i]),SILVER,on&~b.over)
    return b.done()
def dress(s,arms=None):
    """하얀 민소매 원피스(045). 분홍 허리띠, 치맛단의 레이스와 작은 리본, 금빛 하트"""
    b=Board(s);cx,k,turn,az=CENTER[s.view];low=LOWS[DRESS];lx,ly=s.lx,s.ly;f=.72 if s.view=='right' else 1;front=turn is not None
    neck=((0,20,32,39,44,90),(142,138,126,108,88,88)) if getattr(s,'hung',False) else ((0,20,34,44,52,64,72,78),(136,133,122,104,92,92,112,150)) if front else ((0,24,38,48,64,72,78),(116,112,102,92,92,112,150)) if s.view!='right' else ((0,14,24,40,52,64),(92,92,100,124,146,150))
    wide=(72,72,70,68,76,102,124,140) if getattr(s,'hung',False) else (80,82,84,86,90,102,112,122) if s.view!='right' else (80,96,108,110,114,130,144,156)      # hung: 옷장 아이콘. 허리가 들어가고 치마가 퍼져야 원피스로 보인다
    on,u,half,up,v=robe(s,b,WHITE,((80,120,160,196,212,250,290,low),wide),low,neck,((-58,226,1),(-28,240,.8),(24,236,.8),(52,226,1),(78,232,.8),(108,230,1),(140,240,.8),(170,232,.9),(-164,240,.8),(-136,232,.9),(-106,230,1)),3.9,1.9,seed=5,rough_=.25)
    top=on&(ly<196);trim=top&~shrink(on|(ly>150),2)&(v<60);b.put(trim,PINK,.5)
    sash=on&(abs(ly-206-3*np.cos((lx-cx)/60))<11);b.put(sash,PINK,.75+.15*np.cos((lx-cx)/13.)-.2*(ly>209));b.put(on&(abs(ly-220-3*np.cos((lx-cx)/60))<U*.5),PINK[1])
    lane=np.floor((np.arcsin(u.clip(-1,1))+2)*13)%3;b.put(on&(up<3.1),WHITE,np.where(lane==0,.5,.95));b.put(on&(up>=3.1)&(up<4.1),PINK,.5+.2*(lane==1))
    b.put(edge(on),INK)
    for q_,kind in((-46,0),(0,1),(46,0),(92,1),(138,0),(-138,0),(180,1)):                        # 치맛단의 작은 리본과 금빛 하트
        q=np.radians(q_+az)
        if np.cos(q)<.34:continue
        w=abs(up-7.4)*U+abs(lx-cx-np.sin(q)*half);i=np.unravel_index(w.argmin(),w.shape);b.stamp(['.g.g.','gyhyg','.gyg.','..g..'] if kind else ['.KK.KK.','KlmKmlK','KmdhdmK','.KdKdK.'],(xx[i],yy[i]),GOLD if kind else SOFT,on&~edge(on))
    return b.done()
DRAW={CAPE:cape,DRESS:dress,GOWN:gown}
def between(name,a,b,u):return DRAW[name](moving(a,b,u))
MAKE={CAPE:dict(part='외투',slot='outer',id='costume-044',draw='cape3'),DRESS:dict(part='원피스',slot='onepiece',id='costume-045',draw='cape3'),GOWN:dict(part='원피스',slot='onepiece',id='costume-039',draw='cape3',dark=True)}
def icon(name):
    """옷장 아이콘: 팔에 가린 곳 없이 앞모습을 그린다"""
    s=standing('front');s.bare=np.zeros_like(s.bare);s.head=np.zeros_like(s.head)
    if name==CAPE:return crop(*cape(s),name)
    if name==DRESS:s.hung=True;s.trunk=np.zeros_like(s.trunk)
    return crop(*DRAW[name](s,'nf'),name)
if __name__=='__main__':
    look('cape3',sys.argv[2],sys.argv[3:]) if sys.argv[1:2]==['--look'] else main('cape3',MAKE,sys.argv[1:],icon)
