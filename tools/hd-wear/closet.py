import sys,numpy as np
from wear import *
import wear
# 순서: 윤곽 어둠 중간 밝음 반짝 선
W=hx('5b5566 c9c4cf e6e2e6 f6f3f2 ffffff aaa3b4');SKY=hx('33405f 8fabd0 b4cdea d3e4f6 f0f8ff 6d88b4');SKW=hx('33405f b9c9e2 dce8f6 f2f8ff ffffff 8ba3c6')
BUR=hx('2c0a16 4d1022 701a31 8f2b43 ab4358 380a18');BRN=hx('26150f 463024 654838 806048 9f7f61 33211a');BR2=hx('26150f 30201a 46322a 5a4337 7c6250 281a15');TAN=hx('26150f 94785c b89c7a d3ba98 ead7b8 6e553e')
COC=hx('22120f 40231c 583329 6e4537 8a5c4a 2f1914');BLU=hx('22303f 5e8fb8 83b6dc a7d2ee cbe9fb 456f96');CRM=hx('523a30 d9bd9c f0dbbd fbecd4 fff8e9 b7926f');CAT=hx('523a30 6b4a3c 6b4a3c 8a6552 8a6552 523a30')
GOLD=hx('3d2412 9a6426 c98f3a edc266 fff0a8 6d421a');SIL=hx('2b2a38 7d8094 b2b7c6 dfe3ec ffffff 55576a');BTN=hx('8c8494 b4acbc e2dde6 ffffff ffffff 8c8494')
DEN=hx('10162b 1e2a4c 2b3c68 3d5386 5f79a8 171f3a');DTH=hx('141a33 b07a45 c98f55 dba468 e8bb80 8a5c33');BRG=hx('27050f 520d20 7a1730 9d2743 bd4760 3b0817');BTH=hx('27050f b04a62 c8627a d87c90 e698a8 8a3248')
WAS=hx('2d3e58 6a8caf 8fb0cd b3cde0 e6eadc 4d6c90');WTH=hx('2d3e58 c5a878 d9bf90 e6d0a8 f0dfc0 a08658');WLT=hx('2d3e58 a9c2d4 cddbdc ece9d8 fbf6e6 7f9cb8')
ICE=hx('34487a 8fadd8 b5cdec d5e4f7 f4faff 6d8cc0');IWH=hx('34487a dfe8f4 ffffff ffffff ffffff b0c2de');BLK=hx('08080e 15151e 24242f 363645 55556a 0d0d14');BST=hx('08080e 4a4a5c 5a5a6e 6c6c82 8a8aa0 34343f')
CAM=hx('3d1f0e 8a4f21 b4712f d2924a ecb873 67380f');CLT=hx('3d1f0e b4712f d2924a e6ae68 f5cb91 8a4f21');CTH=hx('3d1f0e 6e3f18 7d4a1e 8a5524 9a6430 5c3312')
RUP=hx('16204a 2f4c94 4469b8 5f87d2 88abe8 223a78');RCF=hx('16204a 7ea0dc a2c0ee c3d8f8 e4f0ff 5a7cc0');PNK=hx('16204a c97a9c eb9dbb f7bdd2 ffd8e6 a05a7c');WHT=hx('16204a d5e0f4 ffffff ffffff ffffff aebfe0')
OLV=hx('24301c 45603a 5f7f4c 7c9c62 9dba7e 324627');OBT=hx('24301c 5a3820 8a5c34 b48350 d8ab78 3e2614')
PUR=hx('0b0a12 1a1824 292634 3d394c 625d78 12111a');PU2=hx('0b0a12 14131c 201e29 302d3b 6d6884 0e0d14');FUR=hx('4a2814 a56c3a cf9a62 e8bf8a f9e0b8 7a4a24')
NAV=hx('0b0c16 171a28 242839 363c52 59617e 0f111b');HR1=hx('0a090f 17151e 24212d 34303f 625c75 0f0d14');HR2=hx('0a0c14 161a26 222838 323a4e 607090 0e111a');MNT=hx('0b0a12 c0c4d4 e8ecf4 ffffff ffffff 9094a8');RED=hx('0b0a12 7c2a34 b04048 d86a6a f09a90 501a22');BLB=hx('0b0a12 2f4f86 4a74b4 7aa4dc a8c8f0 1f345a')
nz=lambda a,b:(np.sin(a*12.9898+b*78.233)*43758.5453)%1
def nz2(a,b,s=5):
  i,j=np.floor(a/s),np.floor(b/s);u,v=sm(a/s-i),sm(b/s-j);return (nz(i,j)*(1-u)+nz(i+1,j)*u)*(1-v)+(nz(i,j+1)*(1-u)+nz(i+1,j+1)*u)*v
cl=lambda p:np.isin(p,(1,2,5))
def item(kind,sp,pals,pat=None,post=None):return dict(kind=kind,sp=sp,pals=pals,pat=pat,post=post)
I={}
I['001-white-tee']=item(top,dict(sleeve='short',hem=0,flare=1.5),{'base':W})
def p5(c,p,s,v):return np.where(cl(p)&(np.round(v-(c.cx*.75 if True else 0))%5==0),11,0)
I['005-sky-stripe-shirt']=item(top,dict(neck='collar',hem=3,curve=2.4,flare=1.2,cuff=4.4,ribcuff=0),{'base':SKW,11:SKY,3:SKW,6:SKW,9:SIL},p5,lambda c:placket(c))
I['006-white-puff-blouse']=item(top,dict(neck='collar',sleeve='puff',puff=5.5,hem=2.5,curve=1.5,waist=2.4,flare=1,cuff=3.6,ribcuff=0),{'base':W,9:BTN},None,lambda c:placket(c,5.4))
def dr7(c):
  b=c.inn&(c.o[...,1]==1);x=c.U-c.mid;f=-1 if c.back or c.view==6 else 1
  for i,h in enumerate((13,18.5,23.5,28.5,34)):
    y=c.t-h-3.2*np.sin((f*x+c.hw)/(2*c.hw)*1.9)+.16*f*x;c.lev(b&(np.abs(y)<.65)&(f*x>-c.hw+2*i)&(c.t<c.hem-4),XD if i%2 else DK);c.lev(b&(np.abs(y+1.5)<.6)&(f*x>-c.hw+3+2*i)&(c.t<c.hem-5),LT)
I['007-burgundy-asymmetric-top']=item(top,dict(neck='slant',hem=1,asym=4.5,flare=.5,cuff=4,ribcuff=0),{'base':BUR},None,dr7)
def p8(c,p,s,v):
  a,b=np.round(s)%9,np.round(v)%9;q=np.where((a<3)|(b<3),12,0);q=np.where((a<3)&(b<3),13,q);q=np.where((a==1)|(b==1),14,q);q=np.where(((a==5)|(b==5)),13,q);return np.where(cl(p)|(p==3),q,0)
def d8(c):
  z=c.on&(c.o[...,1]==1)&(c.t>c.hem-10);i=z&c.inn;c.o[...,1][z]=8;c.lev(i,MID);c.lev(i&(np.round(c.U)%3==0),DK);c.lev(z&(np.abs(c.t-c.hem+10)<.6),XD)
  z=c.inn&(c.o[...,1]==1)&(np.abs(c.t-c.t0-7.5)<.7);c.lev(z,XD);c.lev(c.inn&(c.o[...,1]==1)&(np.abs(c.t-c.t0-9)<.8),DK)
I['008-brown-plaid-off-shoulder']=item(top,dict(neck='off',drop=9.5,sdrop=1,hem=-2,ease=3,cuff=6,ribcuff=0,stitch=0),{'base':BRN,12:BR2,13:hx('26150f 35241c 4b362b 604839 80674f 281a15'),14:TAN,8:hx('26150f 4a3227 5f4335 735444 8a6a58 33211a')},p8,d8)
def p9(c,p,s,v):
  q=(s+(1.3*np.cos(v/9) if True else 0)+1)%11;return np.where((cl(p)&(q<4.4))|np.isin(p,(3,4,6)),11,0)
I['009-cocoa-sky-stripe-knit']=item(top,dict(ease=3,rib=1,hem=2.5,cuff=4),{'base':COC,11:BLU,3:BLU,4:BLU,6:BLU},p9)
CATG=['2.....2','22...22','2.222.2','2.....2','2.2.2.2','2..2..2','.22222.']
def d11(c):
  if c.front:glyph(c,CATG,{0:3,1:0,7:4}[c.view],13,11)
I['011-cream-cat-sweatshirt']=item(top,dict(ease=2,rib=1,hem=2),{'base':CRM,11:CAT},None,d11)
# 하의
WIDE=dict(len=1,extra=2,w=((0,.3,.7,1),(12,12.6,13.4,14)),sag=1,sidew=.86);CURVE=dict(len=1,extra=0,w=((0,.25,.6,.85,1),(12.2,14.2,15.6,13.4,10.4)),sag=.5,sidew=.86)
def jean(wash=None,extra=None,rv=9):
  def d(c):
    pocket(c)
    if c.front:rivet(c,c.cx*.6,c.wt+2)
    if extra:extra(c)
  return d
def wash(c,p,s,v,a=.18,b=.85,k=11):
  q=np.zeros_like(p)
  for g in c.leg.values():
    P=2 if g is c.leg['near'] else 5;z=(p==P)&(np.hypot((g['v']-1.5)/5.2,(g['f']-.42)/.42)+.55*(nz2(c.t*1.7,c.U,3)-.5)<.8);q[z]=k
  return q
def ln(c,m,pal,l=None):
  m=m&c.inn;c.o[...,1][m]=pal
  if l is not None:c.lev(m,l)
def outer(c,g):return g['v']*(1 if g['out'] else (0))
def legz(c,s):return c.inn&(c.o[...,1]==(2 if s=='near' else 5))
def seam(c,pal,off=7.5):
  for s,g in c.leg.items():
    if g['out']:ln(c,legz(c,s)&(np.abs(g['v']-off-1.5*np.sin(g['f']*3))<.55),pal)
I['012-wide-denim']=item(legs,dict(WIDE),{'base':DEN,8:DTH,9:SIL,11:hx('10162b 2b3c68 3f5689 5a76a8 8099c4 1e2a4c'),4:DEN},wash,jean())
I['013-burgundy-curved']=item(legs,dict(CURVE),{'base':BRG,8:BTH,9:SIL,11:hx('27050f 7a1730 96243f b03c56 cc5c72 520d20')},wash,jean())
def d14(c):
  if c.back:
    for g in(-1,1):
      x=c.U-c.mid-g*c.hw*.52;y=c.t-c.wt-9;z=(np.abs(np.abs(x)-np.clip(2-y,0,9)*.9)<.6)&(y>-.5)&(y<4);ln(c,z&(c.o[...,1]!=4),12,HI)
I['014-washed-denim']=item(legs,dict(CURVE),{'base':WAS,8:WTH,9:GOLD,11:WLT,12:WLT},wash,jean(extra=d14))
def d15(c):
  for s,g in c.leg.items():
    z=c.inn&np.isin(c.o[...,1],(2 if s=='near' else 5,3))
    wo=np.interp(g['f'],*CURVE['w'])
    for d in(2.4,4.6,6.8):
      e=np.abs(g['v']-(wo-d))<.62 if g['out'] else np.abs(g['v']-(d-4.6))<.62
      ln(c,z&e&(s=='near' or not c.side),12,LT)
    b=c.inn&(c.o[...,1]==1)
I['015-ice-stripe']=item(legs,dict(CURVE),{'base':ICE,8:hx('34487a 8fadd8 9cb8e0 b5cdec d5e4f7 6d8cc0'),9:SIL,11:hx('34487a b5cdec d8e6f8 f0f7ff ffffff 8fadd8'),12:IWH},wash,jean(extra=d15))
def flap(c,g,z,f0,f1,x0,x1,pal,lid=.33):
  b=z&(g['f']>f0)&(g['f']<f1)&(g['v']>x0)&(g['v']<x1);c.o[...,1][b]=pal;c.lev(b&c.inn,MID);c.lev(b&~sh(b,1,1),LT);c.lev(b&~sh(b,-2,-1),DK);k=(g['f']-f0)/(f1-f0);c.lev(b&(np.abs(k-lid)<.07),OUT);c.lev(edge(b),OUT)
def d16(c):
  for s,g in c.leg.items():
    if c.side and s=='far':continue
    z=c.on&(c.o[...,1]==(2 if s=='near' else 5));x=(3.5,14.5) if g['out'] else (-5.5,5.5)
    flap(c,g,z,.3,.66,*x,10);ln(c,z&(np.abs(g['f']-.76)<.022),8)
    k=np.hypot(g['v']-(x[0]+x[1])/2,(g['f']-.40)*30)<1.1;ln(c,k,9,HI)
  if c.front:rivet(c,c.cx*.6,c.wt+6.2,r=1.1)
I['016-black-cargo']=item(legs,dict(WIDE,w=((0,.3,.7,1),(12.4,13.6,14.2,14.6))),{'base':BLK,8:BST,9:SIL,10:hx('08080e 1c1c27 2d2d3a 424254 606078 0d0d14')},None,jean(extra=d16))
def d17(c):
  for s,g in c.leg.items():
    z=legz(c,s);ln(c,z&(np.abs(g['f']-(.5+.18*np.sin((g['v']+3)/6)))<.022)&(g['v']>-9),8);
    if g['out']:ln(c,z&(np.abs(g['v']+1-3*g['f'])<.55)&(g['f']>.55),8)
    if (s=='near' and not c.back) or (c.back and s=='far'):
      x=(5,14) if g['out'] else (-4,5);flap(c,g,c.on&(c.o[...,1]==(2 if s=='near' else 5)),.2,.5,*x,10,.2)
  if c.back:
    z=c.on&(np.abs(c.U-c.mid-c.hw*.52)<3.2)&(np.abs(c.t-c.wt-11)<1.8);c.o[...,1][z]=13;c.lev(z,LT);c.lev(edge(z),DK)
I['017-camel-work']=item(legs,dict(WIDE,w=((0,.3,.7,1),(12,12.6,12.8,12.8))),{'base':CAM,8:CTH,9:GOLD,10:CAM,11:CLT,13:CRM},lambda c,p,s,v:np.where((cl(p))&(nz2(s+v*.4,v,6)>.6),11,0),jean(extra=d17))
def d18(c):
  for s,g in c.leg.items():
    z=c.on&np.isin(c.o[...,1],(3,));own=g['m']
    if c.side and s=='far':continue
    for i in range(3):
      x=9.2 if g['out'] else 0;k=np.hypot(g['v']-x,g['S']-g['end']+1.8+2.9*i)<1.15;ln(c,k&z&own,9,HI)
    b=legz(c,s);ln(c,b&(np.abs(g['v']-(1 if g['out'] else 5)-2*g['f'])<.55),8)
    if (s=='near' and c.back) or (s=='near' and c.side) or(s=='near' and c.view==1):
      x=(4,13) if g['out'] else (-6,3);flap(c,g,c.on&(c.o[...,1]==2),.18,.52,*x,10,.18)
      cx=(x[0]+x[1])/2;r=np.hypot(g['v']-cx,(g['f']-.38)*26);th=np.arctan2(g['f']-.38,g['v']-cx);ln(c,(np.abs(r-1.6-1.2*np.sin(th*2.5))<.6)&(c.o[...,1]==10),12,LT)
  for x in(-.62,.42) if not c.side else(0,):
    z=c.on&(np.abs(c.U-c.mid-x*c.hw)<1.3)&(c.t<c.wt+6)&(c.t>c.wt+.5);c.o[...,1][z]=13;c.lev(z,LT)
I['018-button-rollup']=item(legs,dict(WIDE,w=((0,.3,.6,.74,.75,1),(12.2,13.6,14.2,13.6,14.8,14.8)),cuff=8.5,roll=1),{'base':RUP,3:RCF,8:hx('16204a 5f87d2 6f95dc 88abe8 a2c0ee 4469b8'),9:GOLD,10:RUP,12:WHT,13:PNK},None,jean(extra=d18))
SHORT=dict(len=.6,extra=2,w=((0,.5,1),(12,13.4,14)),cuff=2.6,sidew=.9)
def d2(c):
  if c.front:
    x=c.U-c.cx*.6;y=c.t-c.wt-5
    for g in(-1,1):
      ln(c,(np.abs(np.hypot((g*x-2.4)/2.4,(y)/1.7)-1)<.32),9,LT);ln(c,(np.abs(g*x-1-.35*y)<.7)&(y>0)&(y<6),9,LT)
  b=c.inn&(c.o[...,1]==4);c.lev(b&(np.round(c.U)%3==0),DK)
I['002-black-shorts']=item(legs,SHORT,{'base':hx('0a0a10 1d1d26 2c2c38 3e3e4d 5a5a6c 121219'),9:BST},None,d2)
I['003-olive-skirt']=item(skirt,{},{'base':OLV,9:OBT})
# 가방
def zipl(c,z,pal=9):
  c.o[...,1][z&c.inn]=pal;c.lev(z&c.inn,MID)
STAR=[(0,0),(1,0),(2,0),(-1,0),(-2,0),(0,1),(0,2),(0,-1),(0,-2),(3,0),(-3,0),(0,3),(0,-3)]
def px(c,x,y,pts,pal,l=LT):
  a,b=np.round(x),np.round(y)
  for i,j in pts:
    z=(a==i)&(b==j)&c.inn;c.o[...,1][z]=pal;c.lev(z,l)
def b19(c,sp,w,x,y,W,h):
  if w!='back':c.lev(c.inn&(np.abs(y-h*.55)<.6)&(c.o[...,1]==1),XD);zipl(c,(np.abs(x-W*.62)<.6)&(y>5)&(y<h*.5)) if w=='side' else 0;return
  b=c.inn&(c.o[...,1]==1);c.lev(b&(np.abs(y-9-3.2*np.abs(x)/W*1.6)<.6),XD);c.lev(b&(np.abs(y-h*.72+.0*x)<.6),XD)
  z=b&(y>h*.74);c.o[...,1][z]=2;c.lev(b&(np.abs(np.abs(x)-W*.86)<.6)&(y>12),XD)
  for g in(-1,1):z=(np.abs(np.hypot((x-g*2.2)/1.7,(y-5)/2.4)-1)<.38);c.o[...,1][z&c.inn]=9;c.lev(z&c.inn,MID)
  px(c,x,y-18,STAR,9,HI)
def pk(c,x,y,cx,cy,rx,ry,pal=2):
  z=(np.abs((x-cx)/rx)**3+np.abs((y-cy)/ry)**3<1)&c.on;c.o[...,1][z]=pal;c.lev(z,MID);c.lev(z&~sh(z,1,1),LT);c.lev(z&~sh(z,-2,-2),DK);c.lev(edge(z),OUT);return z
def b20(c,sp,w,x,y,W,h):
  b=c.inn&(c.o[...,1]==1);g=np.sin(x/np.maximum(.35+y/h,.3)*1.15);c.lev(b&(y<h*.55)&(g>.72),LT);c.lev(b&(y<h*.55)&(g<-.72),DK)
  c.lev(b&(np.abs(y-4.5)<.7),XD);c.lev(b&(np.abs(y-3)<.7),HI)
  if w=='back':
    for s in(-1,1):
      z=pk(c,x,y,s*W*.47,h*.74,W*.42,h*.2);net=z&c.inn&((np.round(x)+np.round(y))%3==0);c.lev(net,XD);c.lev(z&(np.abs(y-h*.6)<1),LT)
      q=z&c.inn&(np.hypot((x-s*W*.47)/4.4,(y-h*.77)/1.9)<1);c.o[...,1][q]=12;c.lev(q,MID);q&=np.abs(x-s*W*.47)<1.5;c.o[...,1][q]=13
    q=(np.hypot(x,y-14)<4)&(np.hypot(x-2,y-13.2)>3.1)&c.inn;c.o[...,1][q]=9;c.lev(q,LT)
    for s in(-1,1):c.lev((np.abs(s*x-1.2-.22*(y-4))<.6)&(y>4)&(y<11)&b,HI)
  elif w=='side':
    z=pk(c,x,y,W*.55,h*.74,W*.4,h*.2);c.lev(z&c.inn&((np.round(x)+np.round(y))%3==0),XD)
def b21(c,sp,w,x,y,W,h):
  b=c.inn&(c.o[...,1]==1)
  if w=='back':
    c.lev(b&(np.abs(y-10)<.6),XD);z=pk(c,x,y,0,h*.62,W*.72,h*.3,3)
    for a in(0,1):
      y0=h*.4+a*8.5
      for s in(-1,1):q=(np.abs((y-y0)-(s*x/ (W*.58)*.5+.5)*8.5)<.75)&(np.abs(x)<W*.6)&(y>=y0-.5)&(y<=y0+9)&c.inn;c.o[...,1][q]=8;c.lev(q,LT)
    px(c,x,y-6,[(-4,1),(-3,0),(-2,-1),(-1,0),(0,1),(1,0),(2,-1),(3,-2),(4,-1),(5,0),(6,1),(-3,1),(-2,0),(-2,1),(-1,1),(1,1),(2,0),(2,1),(3,-1),(3,0),(3,1),(4,0),(4,1),(5,1)],9,HI)
    z=(np.abs(np.hypot(x/1.9,(y-h-2.4)/2.8)-1)<.4);c.paint(z&~c.on,LT,9,y,x)
  elif w=='side':
    for a in(0,1):
      y0=h*.38+a*8;q=(np.abs((y-y0)-x/W*8)<.7)&b&(y>y0)&(y<y0+8);c.o[...,1][q]=8;c.lev(q,LT);q=(np.abs((y-y0)-(1-x/W)*8)<.7)&b&(y>y0)&(y<y0+8);c.o[...,1][q]=8;c.lev(q,LT)
def b22(c,sp,w,x,y,W,h):
  b=c.inn&np.isin(c.o[...,1],(1,2));c.o[...,1][c.on&(c.o[...,1]==2)]=1
  n=nz2(x*1.0+2*np.sin(y*.5),y*.42,2.0)*.6+nz2(x*.8+y*.18,y*.3,1.6)*.4;c.lev(b,MID);c.lev(b&(n>.56),LT);c.lev(b&(n>.72),HI);c.lev(b&(n<.42),DK);c.lev(b&(n<.27),XD)
  c.lev(b&(x>W*.72)&(n<.6),DK)
  if w=='back':
    px(c,x,y-9,[(0,i) for i in range(-4,1)],9,DK);px(c,x-0,y-13,[(-2,j) for j in range(-3,4)]+[(-1,-3),(0,-3),(-1,0),(0,0),(-1,3),(0,3),(1,-2),(1,-1),(1,1),(1,2)],9,HI)
bg=dict(PURS=PUR)
I['019-black-trek']=item(bag,dict(kind='trek',w=38,h=41,d=17,top=4,deco=b19),{'base':PUR,2:PU2,7:PU2,9:SIL})
I['020-black-string']=item(bag,dict(kind='string',w=42,h=40,d=18,top=5,deco=b20),{'base':PUR,2:PU2,7:PU2,9:GOLD,12:BLB,13:RED})
I['021-black-bungee']=item(bag,dict(kind='bungee',w=37,h=39,d=17,top=5,deco=b21),{'base':NAV,2:PU2,3:PU2,7:PU2,8:hx('0b0c16 4d5570 656e8c 7f89a8 a4adca 2a3044'),9:MNT})
I['022-beige-fur']=item(bag,dict(kind='fur',w=42,h=36,d=19,top=7,deco=b22),{'base':FUR,7:GOLD,9:GOLD})
_b=Image.open(ART/'costumes/010-apple-book/icon.png').convert('RGBA');_b=_b.crop(_b.getbbox());_b=_b.resize((_b.width//2,_b.height//2),0)
_h=45;_w=round(_b.width*_h/_b.height);_a=np.array(_b.resize((_w,_h),Image.LANCZOS));_q=np.array(Image.fromarray(_a[...,:3]).quantize(28,dither=0).convert('RGB'));_k=_a[...,3]>120
_p=np.zeros((_h+2,_w+2),bool);_p[1:-1,1:-1]=_k;_c=np.zeros((_h+2,_w+2,4),np.uint8);_c[1:-1,1:-1,:3][_k]=_q[_k];_c[...,3]=_p*255
_e=_p&~(np.roll(_p,1,0)&np.roll(_p,-1,0)&np.roll(_p,1,1)&np.roll(_p,-1,1));_c[_e,:3]=(58,16,18)
I['010-apple-book']=item(book,dict(art=_c,drop=8),{'base':W})
I['023-black-fringe']=item(hair,dict(bob=0),{'base':HR1});I['024-black-bob']=item(hair,dict(bob=1),{'base':HR2})
I['coach-band']=item(band,{},{'base':hx('3a1220 8f2434 c23a3c e2604a ff9a6a 6a1a2a'),9:GOLD})
# ------------------------------------------------------------------ 실행
CL={}
def clip(n):
  if n not in CL:
    c=J['clips'][n];S={k:Image.open(D/v).convert('RGBA') for k,v in c['layers'].items()};Z=Image.open(D/c['sheet']).convert('RGBA');CL[n]=[]
    for i,f in enumerate(c['frames']):
      x,y,w,h=f['rect'];b=(x,y,x+w,y+h);CL[n].append(({k:np.array(v.crop(b)) for k,v in S.items()},f,i if n=='standing' else 2 if n in('walk','sweep-start') else 0,Z.crop(b)))
  return CL[n]
def draw(name,n,i):
  L,f,view,_=clip(n)[i];it=I[name];c=Ctx(L,f,view,n=='standing');it['kind'](c,it['sp'])
  if it['post']:it['post'](c)
  return rgb(c,it['pals'],it['pat'])
TEST=[('standing',i) for i in range(8)]+[('walk',0),('walk',9),('sweep-start',12),('sweep-start',23),('dance1',11),('dance2',11),('dance3',11),('dance4',6)]
def contact(names,out,k=2,fr=TEST,box=(40,20,216,246),cols=8):
  w,h=box[2]-box[0],box[3]-box[1];rows=-(-len(fr)//cols);o=Image.new('RGBA',(w*cols,h*rows*len(names)),(207,216,192,255))
  for a,ns in enumerate(names):
    for i,(n,q) in enumerate(fr):
      im=clip(n)[q][3].copy()
      for nm in(ns if isinstance(ns,(list,tuple)) else [ns]):im.alpha_composite(draw(nm,n,q))
      o.alpha_composite(im.crop(box),(i%cols*w,(a*rows+i//cols)*h))
  o.resize((int(o.width*k),int(o.height*k)),0).convert('RGB').save(out)
if __name__=='__main__':
  full=[k for k in I if any(k.startswith(a) for a in sys.argv[2:])]
  contact(full,sys.argv[1],2,box=(62,142,194,244) if '023' not in sys.argv and '024' not in sys.argv else (30,14,226,246))
