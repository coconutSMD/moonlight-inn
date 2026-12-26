"""서 있는 티셔츠 그림 한 장(1번 판)으로 움직이는 24칸을 만든다. 2번, 3번 판을 따로 받지 않아도 된다.

python tools/hd-wear/tee3.py 001-white-tee        → art/player/base3/<동작>/wear/001-white-tee-*.png

몸통은 받은 그림을 장면마다 옮겨 쓰고, 소매는 그 장면의 팔 모양을 어깨에서부터 따라가며 같은 색과 선으로 입힌다.
옷의 구역(1 몸판, 2 화면 왼쪽 소매, 3 오른쪽 소매, 4 목깃, 5 소매 끝단, 6 밑단)과 무늬가 놓일 좌표도 함께 적어, photo3.py가 이 옷을 옷본으로 쓴다.
"""
import sys,heapq
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import affine_transform,binary_closing,binary_dilation,binary_erosion,binary_opening,distance_transform_edt as E,gaussian_filter,label
import motion3 as M
import body3 as B
from sheets3 import ROOT,G,FOOT,ORDER
BASE=ROOT/'art/player/base3';ACTS={'walk':'front-right','sweep':'front-right','dance':'front','jump-archery':'front-and-right'};BG=(255,0,255)
VIEW=lambda act,i:'front' if act=='dance' or act=='jump-archery' and i<3 else 'front-right'
# 몸통이 서 있을 때에서 움직인 만큼: 기울기, 가로 가운데, 세로 가운데, 너비, 높이(플럼 니트의 같은 장면에서 잰 값)
TORSO={**{('dance',i):v for i,v in enumerate([(0,256,240,1,1),(.125,247,243,1,1),(0,255,241,1,1),(-.1,257,241,1,1),(0,256,240,1,1),(0,256,246,1,1)])},
 ('jump-archery',0):(0,256,272,1.03,1.01),('jump-archery',1):(0,256,216,.98,.98),('jump-archery',2):(0,256,254,.98,.95)}
# 손이 소매보다 앞에 오는 장면의 손 자리(가로, 세로, 반지름). 0은 화면 왼쪽 팔, 1은 오른쪽 팔
HAND={('dance',1):{0:(140,104,46)},('dance',5):{0:(130,84,46),1:(376,84,46)},('jump-archery',3):{0:(240,212,52),1:(338,212,46)},('jump-archery',4):{0:(212,198,50)},('jump-archery',5):{0:(208,184,46)},
 **{('sweep',i):{1:v} for i,v in enumerate([(270,240,48),(276,228,46),(300,216,46),(320,202,46),(350,180,44),(374,176,44)])}}
# 서 있는 그림의 몸통 테두리(소매를 뗀 모양)와 어깨 자리. 앞의 것이 화면 왼쪽 팔
SHAPE={'front':[(196,100),(207,93),(207,104),(256,111),(303,104),(303,93),(316,100),(338,108),(352,126),(352,180),(350,240),(355,290),(364,334),(330,342),(256,347),(182,342),(146,334),(155,290),(160,240),(158,180),(158,126),(172,108)],
 'front-right':[(180,101),(192,93),(210,101),(256,111),(290,104),(292,93),(306,102),(322,118),(330,150),(336,220),(342,280),(348,332),(320,342),(250,348),(180,344),(140,338),(146,290),(152,240),(150,180),(148,130),(160,112)]}
ROOTS={'front':((172,147),(340,147)),'front-right':((164,146),(318,152))}
BLANK={'front':[(150,165,64,82),(298,165,64,82)],'front-right':[(146,160,84,90)]}          # 팔을 내린 자세에만 맞는 겨드랑이 주름
# 구역. 소매를 나누는 선(위에서 아래로), 목깃의 가운데·반너비·높이·깊이, 소매 끝선
SEAM={'front':([(165,105),(176,165),(178,240)],[(347,105),(336,165),(334,240)]),'front-right':([(160,105),(186,165),(197,240)],[(318,112),(324,150),(332,240)]),
 'back-right':([(150,108),(152,150),(144,240)],[(312,105),(288,165),(290,240)]),'back':([(165,105),(173,150),(170,240)],[(347,105),(339,165),(343,240)]),'front-left':([(195,112),(189,150),(180,240)],[(352,105),(326,165),(315,240)])}
SIDE=[(175,140),(212,118),(250,140),(258,165),(270,220),(152,220),(162,170)]
COLLAR={'front':(256,66,105,29),'front-right':(245,69,104,30),'right':(225,60,110,16),'back-right':(234,67,104,20),'back':(256,66,104,20),'front-left':(267,69,104,30)}
CUFF={'front':(((104,190),(178,229)),((408,190),(334,229))),'front-right':(((98,193),(192,234)),((372,192),(334,222))),'right':(((155,214),(266,214)),)*2,
 'back-right':(((104,198),(146,222)),((372,190),(292,229))),'back':(((108,190),(168,225)),((404,190),(344,228))),'front-left':(((142,192),(182,222)),((414,190),(320,234)))}
# 무늬 좌표: 가슴이나 등 한가운데의 가로 자리와 보이는 너비. 한 칸은 256칸 그림의 도트 하나, 세로 0은 어깨 높이
FACE={'front':('front',256,1),'front-right':('front',264,.92),'front-left':('front',248,.92),'back':('back',256,1),'back-right':('back',236,.92),'right':('side',0,.35)};PX=G/3.15;VTOP=100
def zones(view,lx,ly,cloth=None,ends=None):
    """몸통 좌표(lx, ly)로 구역을 나눈다. cloth는 동작 장면에서 이미 아는 소매 번호"""
    z=np.ones(lx.shape,int)
    if cloth is None:
        if view=='right':z[poly(SIDE)]=2
        else:
            for k,(q,left) in enumerate(zip(SEAM[view],(True,False))):y=[p[1] for p in q];x=np.interp(ly,y,[p[0] for p in q]);z[(lx<x if left else lx>x)&(ly<240)]=2+k
        for (x0,y0),(x1,y1) in CUFF[view]:n=np.hypot(x1-x0,y1-y0);z[np.isin(z,(2,3))&(abs((lx-x0)*(y1-y0)-(ly-y0)*(x1-x0))/n<=20)&((lx-x0)*(x1-x0)+(ly-y0)*(y1-y0)>-20*n)&((lx-x0)*(x1-x0)+(ly-y0)*(y1-y0)<(n+20)*n)]=5
    else:
        z[cloth==3]=2;z[cloth==1]=3
        for k,e in ((3,ends[0]),(1,ends[1])):z[(cloth==k)&(e<=20)]=5
    cx,w,y0,dep=COLLAR[view];z[(z==1)&(ly<y0+dep*np.sqrt(np.clip(1-((lx-cx)/w)**2,0,1)))&(abs(lx-cx)<=w+8)]=4;z[(z==1)&(ly>327-8*((lx-250)/104)**2)]=6;return z
def lines(view,A,mv,roots,tips):
    """도트 자리(가로, 세로)를 무늬 좌표로 바꾸는 식: 가로 3수, 세로 3수, 두 소매의 줄무늬 높이 3수씩"""
    side,cx,f=FACE[view];I=np.linalg.inv(A);b=I@(np.array([(.5-128)*PX+256,(.5-240)*PX+FOOT])-mv);I=I*PX;u=[I[0,0]/PX/f,I[0,1]/PX/f,(b[0]-cx)/PX/f];v=[I[1,0]/PX,I[1,1]/PX,(b[1]-VTOP)/PX];o=dict(side=side,u=u,v=v,s=[])
    for p,q in zip(roots,tips):
        d=np.array(q,float)-p;d/=np.hypot(*d);s0=np.array([(.5-128)*PX+256,(.5-240)*PX+FOOT])-p;o['s'].append([d[0],d[1],float(d@s0)/PX+9])
    o['u'],o['v']=[[round(float(k),5) for k in o[n]] for n in 'uv'];o['s']=[[round(float(k),4) for k in q] for q in o['s']];return o
def stood(name):
    a=np.asarray(Image.open(BASE/f'wear/{name}.png').convert('RGB'));return {'front':a[:512,:512],'front-right':a[:512,512:1024]}
def tones(c):
    """옷 그림에서 선, 그늘, 바탕, 밝은 면의 색"""
    p=c[M.split(c)].astype(int);s=p.sum(1);q=lambda a,b:tuple(int(v) for v in np.median(p[(s>=np.percentile(s,a))&(s<=np.percentile(s,b))],0));base=q(40,60);lum=sum(base);dark=p[s<lum*.35];mid=p[(s>lum*.68)&(s<lum*.86)]
    return dict(line=tuple(int(v) for v in np.median(dark,0)),shade=tuple(int(v) for v in np.median(mid,0)) if len(mid)>50 else tuple(int(v*.82) for v in base),base=base,light=q(90,99))
def poly(pts):
    im=Image.new('L',(2048,2048));ImageDraw.Draw(im).polygon([(x*4,y*4) for x,y in pts],fill=255);return gaussian_filter(np.asarray(im.resize((512,512),Image.BOX)).astype(float),3)>127
def torso(c,view,t,free=False):
    """소매를 뗀 몸통 그림. 팔에 가렸던 자리와 겨드랑이 주름은 바탕색으로 채운다. free는 무늬가 있거나 깃이 달린 옷: 무늬를 지우지 않고 깃을 남긴다"""
    own=M.split(c);o=c.copy();lum=c.astype(int).sum(-1);o[~own]=t['base'];yy,xx=np.mgrid[:512,:512];m=poly(SHAPE[view])&(own|(yy>128))|free&own&(abs(xx-256)<58)&(yy<135)
    edge=binary_dilation(~own,iterations=9)&(lum<sum(t['base'])*.93)&(yy>112)&(yy<330);o[edge]=t['base']      # 팔과 닿던 선
    if free:o[(E(poly(SHAPE[view]))<15)&(yy>124)&(yy<326)&(lum<sum(t['base'])*.8)]=t['base'];o[(E(poly(SHAPE[view]))<34)&(yy>210)&(yy<334)&(lum<sum(t['base'])*.6)]=t['base']          # 소매와 닿던 옆구리 선
    for x,y,w,h in () if free else BLANK[view]:q=np.zeros(m.shape,bool);q[y:y+h,x:x+w]=True;o[q&(lum<sum(t['base'])*.97)]=t['base']
    return o,m
def matrix(act,i):
    a,cx,cy,sx,sy=TORSO.get((act,i),(0,256,240,1,1));c,s=np.cos(a),np.sin(a);A=np.array([[c*sx,-s*sy],[s*sx,c*sy]]);return A,np.array([cx,cy])-A@[256,240]
def move(a,A,t,order=1,cval=0):
    B=np.linalg.inv(A)[::-1,::-1];off=-B@t[::-1];f=lambda v:affine_transform(v.astype(float),B,off,order=order,cval=cval);return np.stack([f(a[...,k]) for k in range(3)],-1) if a.ndim==3 else f(a)
disk=lambda r:np.hypot(*np.mgrid[-r:r+1,-r:r+1])<=r+.3
def limb(l,k):
    """팔인 곳(다리는 뺀다)"""
    z,n=label(l==k);o=np.zeros(l.shape,bool)
    for c in range(1,n+1):
        q=z==c;y,x=np.nonzero(q)
        if len(y)>150 and y.min()<250:o|=q
    return o
STEP=[(y,x,(y*y+x*x)**.5*2) for y in range(-2,3) for x in range(-2,3) if (abs(y),abs(x)) in((0,1),(1,0),(1,1),(1,2),(2,1))]
def along(arm,p,limit):
    """어깨 p에서 팔을 따라 잰 거리. 접힌 팔도 팔 안쪽 길로 잰다"""
    a=arm[::2,::2];d=np.full(a.shape,9999.);yy,xx=np.nonzero(a)
    if not len(yy):return np.full(arm.shape,9999.)
    r=np.hypot(xx*2-p[0],yy*2-p[1]);k=r<max(30,r.min()+6);heap=[(v,y,x) for v,y,x in zip(r[k],yy[k],xx[k])]
    for v,y,x in heap:d[y,x]=v
    heapq.heapify(heap)
    while heap:
        v,y,x=heapq.heappop(heap)
        if v>d[y,x] or v>limit:continue
        for dy,dx,w in STEP:
            q,s=y+dy,x+dx
            if 0<=q<256 and 0<=s<256 and a[q,s] and a[y+dy//2,x+dx//2] and v+w<d[q,s]:d[q,s]=v+w;heapq.heappush(heap,(v+w,q,s))
    d=np.repeat(np.repeat(d,2,0),2,1);d[~arm]=9999;return d
def sleeve(arm,p,length,puff=11,cap=37):
    """소매: 어깨의 둥근 부분과 팔을 따라 length까지. 소매 끝은 팔에 직각이다"""
    yy,xx=np.mgrid[:512,:512];d=along(arm,p,length+40);core=d<=length;far=E(~core)
    puff=np.interp(np.hypot(xx-p[0],yy-p[1]),[30,75],[6,puff]);m=(far<=puff)|(np.hypot(xx-p[0],yy-p[1])<=cap)
    beyond=(d>length)&(d<9999);                                  # 소매 끝을 넘는 부푼 부분은 자른다
    cut=E(~beyond)<E(~core)+1.5;m&=~(cut&(np.hypot(xx-p[0],yy-p[1])>cap*.8));m=gaussian_filter(m.astype(float),4)>.5
    z,_=label(m);m=z==z[min(511,int(p[1])),min(511,int(p[0]))]
    return m,d,E(~beyond) if beyond.any() else np.full(m.shape,999.)
def scene(c,ref,view,act,i,t,length=84,line=7,free=False):
    A,mv=matrix(act,i);o,m=torso(c,view,t,free);art=move(o,A,mv,1,0);l=M.man(ref);out=ref.copy();yy,xx=np.mgrid[:512,:512];inv=np.linalg.inv(A);lx,ly=(inv[k,0]*(xx-mv[0])+inv[k,1]*(yy-mv[1]) for k in(0,1))
    body=move(gaussian_filter(m.astype(float),1),A,mv)>.5;z,_=label(binary_opening(l==1,disk(9)));n=np.bincount(z.ravel());n[0]=0;body|=binary_dilation(binary_closing(z==n.argmax(),iterations=6),iterations=7)&(ly>170)&(ly<336);body=gaussian_filter(body.astype(float),5)>.5
    own=move(gaussian_filter(m.astype(float),1),A,mv)>.5;fall=body&(ly>170);down=(A@[0,1])/np.hypot(*(A@[0,1]))
    for s in range(6,170,6):fall|=np.roll(body&(ly>170),tuple(int(round(v*s)) for v in down[::-1]),(0,1))                  # 배보다 아래는 곧게 떨어진다
    hem=334+13*np.clip(1-((lx-250)/104)**2,0,1);body=np.where(ly>130,(body|fall)&(ly<hem),own)
    arms=[limb(l,2),limb(l,3)];P=[A@np.array(p,float)+mv for p in ROOTS[view]];S=[];back=view=='front-right';hole=np.zeros(l.shape,bool)
    for k,a in enumerate(arms):
        hand=HAND.get((act,i),{}).get(k);sl,d,e=sleeve(a,P[k],length)
        if hand:
            q=np.hypot(xx-hand[0],yy-hand[1])<=hand[2];grab=a&q;grip=grab|binary_dilation(grab,iterations=line+1)&(l==0);sl&=~grip;e=np.minimum(e,E(~grip));z,_=label(sl);n=np.bincount(z.ravel());n[0]=0;sl=z==n.argmax()
        S.append((sl,d,e))
        if k==0 or view=='front':hole|=a|(binary_dilation(a,iterations=line+1)&(l==0))
        elif hand:hole|=grip
    near,farm=S[0][0],S[1][0];cloth=np.zeros(l.shape,int)                                                 # 1 먼 소매 2 몸통 3 가까운 소매
    if back:cloth[farm]=1;cloth[body]=2;cloth[hole]=0;cloth[near]=3
    else:cloth[body]=2;cloth[hole]=0;cloth[farm]=1;cloth[near]=3
    top=(ly<150)&(binary_closing(np.pad(cloth>0,40),disk(16))[40:-40,40:-40])&(cloth==0)&~(l==1)&~hole;cloth[top]=2        # 목깃과 소매 사이의 패인 곳을 어깨선으로 잇는다
    on=cloth>0;z,n=label(on);q=np.bincount(z.ravel());q[0]=0;on&=q[z]>260;cloth[~on]=0
    col=np.zeros(l.shape+(3,));col[:]=t['base'];b=cloth==2;col[b]=art[b]
    s=on&((cloth==1)|(cloth==3));col[s]=t['base'];wide=b&~(move(binary_erosion(m,iterations=9).astype(float),A,mv)>.5)&(ly>150);col[wide]=t['base'];col[wide&(ly>hem-20)&(ly<hem-14)]=t['shade']      # 넓힌 자리와 밑단 박음질
    # 그늘: 소매 아래 몸통, 소매의 안쪽, 소매 끝단의 박음질
    for k,(sl,d,e),p in ((3,S[0],P[0]),(1,S[1],P[1])):
        mine=cloth==k;shift=np.roll(sl,(10,5) if k==3 else (10,-5),(0,1))&(yy>p[1]);col[(cloth==2)&shift&~sl]=t['shade'] if not(back and k==1) else col[(cloth==2)&shift&~sl]
        inner=mine&~np.roll(sl,(-7,-5) if k==3 or back else (-7,5),(0,1))&(np.hypot(xx-p[0],yy-p[1])>30);col[inner]=t['shade'];col[mine&(e>13)&(e<=18)]=t['shade']
        if back and k==1:col[mine&(E(cloth!=2)<=20)]=t['shade']                                            # 몸에 가린 쪽의 그늘
    # 선: 겉 둘레 전체, 소매와 몸통이 겹치는 곳은 겨드랑이 쪽만
    edge=on&(E(on)<=line)&~((cloth==2)&binary_dilation(hole,iterations=line+1)&~(E(on|hole)<=line))      # 팔과 닿는 몸통은 팔의 선을 함께 쓴다
    for k,(sl,d,e),p in ((3,S[0],P[0]),(1,S[1],P[1])):
        side=(cloth==k)&(E(sl)<=line-1)&(binary_dilation(cloth==2,iterations=line+1));r=np.hypot(xx-p[0],yy-p[1]);edge|=side&((r>56) if not(back and k==1) else True)
    if back:edge|=(cloth==2)&(E(cloth!=1)<=line-1)&(E(cloth==2)<=line)
    col[edge]=t['line'];out[on]=col[on].clip(0,255)
    z=zones(view,lx,ly,cloth,(S[0][2],S[1][2]));z[~on]=0;tips=[]
    for k,q in ((3,0),(1,1)):                                                                             # 어깨의 둥근 부분은 서 있을 때의 재봉선까지만 소매다
        s=SEAM[view][q];x=np.interp(ly,[p[1] for p in s],[p[0] for p in s]);z[(cloth==k)&((lx>x) if q==0 else (lx<x))&(np.hypot(xx-P[q][0],yy-P[q][1])<=39)&~binary_dilation(arms[q],iterations=5)&(z!=5)]=1
    for k,q in ((3,0),(1,1)):e=(cloth==k)&(S[q][2]<=20);e=e if e.any() else cloth==k;tips.append((xx[e].mean(),yy[e].mean()) if e.any() else P[q]+[0,60])
    return out,z.astype('uint8'),lines(view,A,mv,P,tips)
def job(a):return scene(*a)
def main(name,length=84,free=False):
    """동작 24칸을 그리고, 서 있는 여섯 칸을 더한 30칸의 구역과 좌표를 돌려준다"""
    S=stood(name);T={v:tones(c) for v,c in S.items()};keys=[(act,i) for act in ACTS for i in range(6)];refs={act:M.cells(BASE/act/f'{f}.png') for act,f in ACTS.items()};jobs=[(S[VIEW(act,i)],refs[act][i],VIEW(act,i),act,i,T[VIEW(act,i)],length,7,free) for act,i in keys]
    with ProcessPoolExecutor(4) as pool:got=dict(zip(keys,pool.map(job,jobs)))
    for act,f in ACTS.items():d=BASE/act/'wear';d.mkdir(exist_ok=True);Image.fromarray(np.concatenate([np.concatenate([got[act,k+h][0] for h in range(3)],1) for k in(0,3)])).save(d/f'{name}-{f}.png')
    out={k:v[1:] for k,v in got.items()};a=np.asarray(Image.open(BASE/f'wear/{name}.png').convert('RGB'));yy,xx=np.mgrid[:512,:512]
    for i,v in enumerate(ORDER):
        c=a[i//3*512:i//3*512+512,i%3*512:i%3*512+512];z=zones(v,xx.astype(float),yy.astype(float));z[~M.split(c)]=0;tips=[np.mean(q,0) for q in CUFF[v]];roots=[np.array(p,float) for p in ROOTS.get(v,((165,140),(335,140)) if v!='right' else ((212,130),)*2)];out['stand',v]=(z.astype('uint8'),lines(v,np.eye(2),np.zeros(2),roots,tips))
    return out
if __name__=='__main__':main(sys.argv[1])
