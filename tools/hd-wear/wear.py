"""고화질 몸(256px)에 맞춘 옷 재단 엔진. 옷만 담긴 투명한 층을 동작마다 그린다."""
import json,sys,numpy as np
from pathlib import Path
from PIL import Image
ART=Path(__file__).resolve().parents[2]/'art/player'
D=ART/'hd/rig'
J=json.load(open(D/'rig.json'))
Y,X=np.mgrid[0:256,0:256].astype(float)
OUT,DK,MID,LT,HI,XD=range(6)
hx=lambda s:np.array([[int(h[i:i+2],16) for i in(0,2,4)] for h in s.split()],np.uint8)
sm=lambda x:(lambda k:k*k*(3-2*k))(np.clip(x,0,1))
def sh(m,dx,dy):
  o=np.zeros_like(m);o[max(dy,0):256+min(dy,0),max(dx,0):256+min(dx,0)]=m[max(-dy,0):256+min(-dy,0),max(-dx,0):256+min(-dx,0)];return o
def dil(m,r):
  o=m.copy()
  for a in range(-r,r+1):
    for b in range(-r,r+1):
      if a*a+b*b<=r*r+.5:o|=sh(m,a,b)
  return o
def edge(m):return m&~(sh(m,1,0)&sh(m,-1,0)&sh(m,0,1)&sh(m,0,-1))
def A2(p):return np.array(p[:2],float)
def ax(a,b):
  n=np.hypot(*(b-a)) or 1;u=(b-a)/n;return (X-a[0])*u[0]+(Y-a[1])*u[1],n
def sd(a,b):
  d=b-a;l=(d@d) or 1;k=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1])/l,0,1);return np.hypot(X-a[0]-k*d[0],Y-a[1]-k*d[1])
class Ctx:
  def __init__(c,L,f,view,stand=False):
    c.stand=stand;c.view=view;c.L=L;c.order=f['order'];c.j=f['joints'];c.M={k:v[...,3]>0 for k,v in L.items()}
    for k in('broom',):c.M.setdefault(k,np.zeros((256,256),bool))
    c.nk,c.hp=A2(c.j['neck']),A2(c.j['hip']);c.t,c.n=ax(c.nk,c.hp);c.ut=(c.hp-c.nk)/c.n;c.uu=np.array([c.ut[1],-c.ut[0]])
    c.U=(X-c.hp[0])*c.uu[0]+(Y-c.hp[1])*c.uu[1]
    b=c.U[c.M['body']&(c.t>c.n-22)&(c.t<c.n)];c.lo,c.hi=b.min(),b.max();c.mid=(c.lo+c.hi)/2;c.hw=(c.hi-c.lo)/2
    c.side=view in(2,6);c.back=view in(3,4,5);c.front=view in(0,1,7)
    c.cx={0:0,1:7,7:-7,4:0,3:7,5:-7,2:c.hi,6:c.lo}[view]
    c.o=np.zeros((256,256,4));c.arm={}
    for s in('near','far'):
      q={k:A2(v) for k,v in c.j[s].items() if isinstance(v,list)};w,wn=ax(q['elbow'],q['wrist']);p,pn=ax(q['shoulder'],q['elbow'])
      fd=(q['wrist']-q['elbow'])/wn;ud=(q['elbow']-q['shoulder'])/pn
      df,du=sd(q['elbow'],q['wrist']),sd(q['shoulder'],q['elbow']);fore=(df<du)
      v=np.where(fore,(X-q['elbow'][0])*-fd[1]+(Y-q['elbow'][1])*fd[0],(X-q['shoulder'][0])*-ud[1]+(Y-q['shoulder'][1])*ud[0])
      c.arm[s]=dict(q=q,w=w,wn=wn,p=p,pn=pn,df=df,du=du,fore=fore,v=v,s=np.where(fore,pn+np.maximum(w,0),np.minimum(p,pn)),
        rw=np.hypot(X-q['wrist'][0],Y-q['wrist'][1]),rs=np.hypot(X-q['shoulder'][0],Y-q['shoulder'][1]),fold=np.hypot(*(q['shoulder']-q['wrist']))<15,ud=ud,fd=fd)
  def paint(c,m,lev,part,s,v):
    c.o[...,0][m]=lev+1;c.o[...,1][m]=part;c.o[...,2][m]=np.broadcast_to(s,m.shape)[m];c.o[...,3][m]=np.broadcast_to(v,m.shape)[m]
  def lev(c,m,l):c.o[...,0][m]=l+1
  def cut(c,m):c.o[m]=0
  @property
  def on(c):return c.o[...,0]>0
  @property
  def inn(c):return c.o[...,0]>1
  def P(c,x,t):return c.nk+c.ut*t+c.uu*x
def shade(c,m,where,d=(4,3),l=(3,2)):
  c.lev(m&where,MID);c.lev(m&~sh(m,*l)&where,LT);c.lev(m&~sh(m,-d[0],-d[1])&where,DK)
# ------------------------------------------------------------------ 상의
def top(c,sp):
  t,U,n=c.t,c.U,c.n;wide=abs(c.j['near']['shoulder'][0]-c.j['far']['shoulder'][0])>12 and not c.side
  neck=sp.get('neck','crew');e=sp.get('ease',2);slv=sp.get('sleeve','long')
  hem=n+sp.get('hem',1.5)+np.zeros_like(t)
  if sp.get('curve'):hem=hem+sp['curve']*(1-np.clip((U-c.mid)/c.hw,-1,1)**2)
  flip=-1 if c.back or c.view==6 else 1
  if sp.get('asym'):hem=hem-sp['asym']*np.clip(flip*(U-c.mid)/c.hw,-1,1)
  t0=np.full_like(t,-4.)
  if neck=='off':t0=t0*0+sp.get('drop',10)
  if neck=='slant':t0=(t0*0+4 if c.side else 1.5+10.5*sm((flip*U+12)/28))
  B=dil(c.M['body'],e)|(dil(c.M['nearLeg'],1)|dil(c.M['farLeg'],1))&(t>n-16)&(U>c.lo-e)&(U<c.hi+e)
  fl=e+sp.get('flare',0)*np.clip((t-(n-26))/26,0,1);B|=(t>n-24)&(U>c.lo-fl)&(U<c.hi+fl)
  if sp.get('waist'):B&=~((np.abs(U-c.mid)>c.hw+e-sp['waist']*np.exp(-((t-(n-15))/7)**2))&~c.M['body']&(t>12))
  B&=(t>t0)&(t<hem)
  if sp.get('rib'):B&=~((t>hem-5)&((U<c.lo-1.5)|(U>c.hi+1.5)))
  bare={}
  Am={}
  for s,a in c.arm.items():
    arm=c.M[s+'Arm'];tot=a['pn']+a['wn'];m=dil(arm,e)
    if slv=='long' or slv=='puff':
      if not a['fold']:
        half=np.where(a['w']>a['wn']-3.5,7.4,10.4-1.4*np.clip(a['w']/a['wn'],0,1)**2)
        f=a['fore']&(a['rs']>7);m&=~(f&(a['w']>a['wn']+1.6));m&=~(f&(a['p']>a['pn']-7)&(np.abs(a['v'])>half));m|=arm&(a['w']<a['wn'])&a['fore']
        if slv=='puff':
          k=np.clip(a['s']/tot,0,1);r=7.5+sp.get('puff',5)*np.sin(np.pi*np.clip((k-.12)/.84,0,1))**.8;m|=(np.minimum(a['df'],a['du'])<r)&(a['w']<a['wn']-1.5)&(a['p']>0)
    else:
      L=a['pn']*sp.get('len',.92);m=dil(arm,e+1)&~a['fore']&(a['p']<L)
    if neck=='off':m&=(a['p']>-3)|((t>t0)&(a['rs']<14));m&=(a['p']>sp.get('sdrop',1))|(t>t0+1);m|=arm&B&(a['p']<a['pn']*.7) if not c.side else False
    if neck=='slant' and not c.side:
      ps=a['q']['shoulder'];low=flip*((ps-c.hp)@c.uu)>0
      if low:m=(m&(a['p']>2.5))|(arm&B&(a['p']<a['pn']*.7))
    Am[s]=m
  Un=B|Am['near']|Am['far'];AR={}
  for k in c.order:
    m=c.M[k]
    if k.endswith('Hand') and slv in('long','puff'):
      s=k[:-4];im,am=AR[s];a=c.arm[s];c.cut(m)
      if a['fold']:
        ys,xs=np.where(m);d=np.array([xs.mean(),ys.mean()])-a['q']['elbow'];d/=np.hypot(*d) or 1
        g=(X-a['q']['elbow'][0])*d[0]+(Y-a['q']['elbow'][1])*d[1];w=(X-a['q']['elbow'][0])*-d[1]+(Y-a['q']['elbow'][1])*d[0]
        g0=g[m].min();b=w[m&(g<g0+5)];z=(g>g0-2)&(g<g0+4)&(w>b.min()-2)&(w<b.max()+2)
        c.paint(z,MID,3,a['s'],w);c.lev(z&(np.round(w)%3==0),DK);c.lev(edge(z),OUT)
      else:
        z=am&m;c.o[z]=im[z]
      continue
    c.cut(m)
    if k=='body':
      c.paint(B,MID,1,t,U);shade(c,B,B)
      if neck not in('off','slant'):c.lev(B&(t<6+1.5*np.cos(U/7)),DK)
      if sp.get('rib'):
        c.lev(B&(t>hem-7)&(t<hem-5),DK);r=B&(t>hem-5);c.paint(r,MID,4,t,U);c.lev(r&(np.round(U-c.lo)%3==0),DK);c.lev(B&(np.abs(t-hem+5)<.6),XD)
      elif sp.get('stitch',1):c.lev(B&(np.abs(t-hem+3.4)<.55),DK)
      for x0,x1,h in((c.lo+3,c.lo+7,9),(c.hi-3,c.hi-8,10),(c.hi-6,c.hi-9,15)):
        c.lev((sd(c.P(x0,n-h+1.5),c.P(x1,n-h-2.5))<.75)&B&(t<hem-6),DK)
      c.lev(edge(B),OUT)
      if wide:
        for s in('near','far'):
          if s in AR:
            z=edge(B)&Am[s]&~edge(Am[s])&(c.arm[s]['p']<9)&(t>2.6);z|=(sh(z,1,0)|sh(z,-1,0))&B&~edge(B);c.lev(z,MID)
    if k.endswith('Arm'):
      s=k[:-3];m=Am[s];a=c.arm[s];w,wn,p,v=a['w'],a['wn'],a['p'],a['v'];behind=c.order.index(k)<c.order.index('body')
      cap=(p<4)&(a['rs']<30)&((w<4)|(a['rw']>13)|(a['rs']<6))&(not behind)&B
      if neck in('off','slant'):cap&=(t>t0+2)
      if not behind:c.lev((sh(m&~cap,1,2)|sh(m&~cap,0,3))&B&~m&~edge(B)&(t<hem-4)&c.inn,DK)
      keep=c.o.copy();c.paint(m,MID,2 if s=='near' else 5,a['s'],v)
      c.o[...,1][cap&m]=1;c.o[...,2][cap&m]=t[cap&m];c.o[...,3][cap&m]=U[cap&m]
      shade(c,m,m&~cap)
      if behind and c.side:c.lev(m,DK);c.lev(m&~sh(m,3,3),MID)
      bend=np.degrees(np.arccos(np.clip(a['ud']@a['fd'],-1,1)))
      if bend>38 and not a['fold'] and slv!='short':
        ins=a['fd']-a['ud'];ins/=np.hypot(*ins) or 1;q=a['q']['elbow'];g=0
        while g<16 and m[tuple(np.clip(np.round((q+ins*g)[::-1]).astype(int),0,255))]:g+=.5
        tip=q+ins*(g-1);c.lev((sd(tip,tip-ins*5-a['ud']*1.5)<.7)&m&(w<wn-4),XD)
      if slv in('long','puff') and not a['fold']:
        cz=(a['rw']<14)&~cap&(np.abs(v)<12)&(w>wn-sp.get('cuff',3))&m&a['fore'];c.o[...,1][cz]=3;c.lev(cz,MID)
        if sp.get('ribcuff',1):c.lev(cz&(np.round(v)%3==0),DK)
        c.lev(m&~cap&a['fore']&(np.abs(w-wn+sp.get('cuff',3))<.6)&(a['rw']<14),XD)
        if slv=='puff':c.lev(m&a['fore']&(w>wn-7)&(w<wn-3)&(np.round(v)%4==0),DK)
      if slv=='short':
        L=a['pn']*sp.get('len',.92);c.lev(m&~cap&(np.abs(p-L+2.6)<.55),DK)
      c.lev(edge(m)&~cap,OUT);c.lev(edge(m)&cap&(~B|edge(Un)),OUT)
      AR[s]=(c.o.copy(),m)
  # 목둘레: 보이는 몸판 위에만
  vis=c.on&((c.o[...,1]==1)|(c.o[...,1]==4))
  if neck=='crew':
    cu=t-((1.4+2.8*(1-np.clip(np.abs(U-c.cx*.4)/11,0,1)**2)) if wide else 1.4);z=vis&((np.abs(U)<11.5) if wide else True)&(cu<3.6)
    c.lev(z&(cu>0),DK);r=z&(cu<=0);c.o[...,1][r]=6;c.lev(r,LT);c.lev(r&(np.round(U)%3==0),MID);c.lev(z&(np.abs(cu)<.6),XD);c.lev(vis&edge(Un)&z,OUT)
  if neck in('off','slant'):
    cu=t-t0;c.lev(vis&(cu>2.2)&(cu<3.4)&c.inn,DK);c.lev(vis&(cu<=2.2)&c.inn,LT)
  if neck=='collar' and wide and not c.back:
    x=U-c.cx*.75
    for g in(-1,1):
      z=vis&(g*x>.6)&(g*x<9.5)&(t<3+.95*(g*x))&(t<11.5-.55*g*x+2);c.o[...,1][z]=6;c.lev(z,LT);c.lev(edge(z)&(t>1),XD)
    c.cut(vis&(np.abs(x)<2.6-.5*t)&(t<4)&~c.M['head']&False)
  if neck=='collar' and (c.back or c.side):
    z=vis&(t<4.5);c.o[...,1][z]=6;c.lev(z,LT);c.lev(vis&(np.abs(t-4.5)<.6),XD)
  c.hem=hem;c.t0=t0
def button(c,xy,r=1.3,p=9):
  z=(np.hypot(X-xy[0],Y-xy[1])<r)&c.inn&(c.o[...,1]==1);c.o[...,1][z]=p;c.lev(z,LT);y=(np.hypot(X-xy[0]-.6,Y-xy[1]-.8)<.7)&z;c.lev(y,DK)
def placket(c,gap=6.2,n0=9):
  if not c.front:return
  b=c.inn&(c.o[...,1]==1)
  x=c.U-c.cx*.75;c.lev(b&(c.t>7)&(np.abs(x-2.6)<.55),DK);c.lev(b&(c.t>7)&(np.abs(x+2.6)<.55),DK)
  for t in np.arange(n0,c.n-1,gap):button(c,np.round(c.P(c.cx*.75,t)))
def glyph(c,rows,x,t,pal,part=1,s=1):
  x+=c.cx*.75
  gx=np.floor((c.U-x)/s).astype(int);gy=np.floor((c.t-t)/s).astype(int)
  for y,r in enumerate(rows):
    for i,ch in enumerate(r):
      if ch!='.':
        z=(gx==i)&(gy==y)&c.inn&(c.o[...,1]==part);c.o[...,1][z]=pal;c.lev(z,int(ch) if ch.isdigit() else MID)
# ------------------------------------------------------------------ 하의
def legs(c,sp):
  t,U,n=c.t,c.U,c.n;wt=n-sp.get('rise',12)
  c.leg={}
  stand=c.stand
  for s in('near','far'):
    q=c.j[s];h,k,a=A2(q['hip']),A2(q['knee']),A2(q['ankle'])
    oth=A2(c.j['far' if s=='near' else 'near']['hip']);out=0 if c.side else np.sign((h-oth)@c.uu) or 1
    if c.side:h=h+c.uu*(c.mid-(h-c.hp)@c.uu)*.75
    if stand:
      hu,ku,au=[(p-c.hp)@c.uu for p in(h,k,a)];ht,kt,at=[(p-c.nk)@c.ut for p in(h,k,a)]
      if out:au=np.clip(au*out,9.5,16)*out if c.view in(0,4) else np.clip(au*out,7.5,14)*out;ku=(hu+au)/2
      S=t-ht;T=at-ht;v=U-np.interp(t,[ht,kt,at],[hu,ku,au]);SE=S
    else:
      d1=(k-h)/(np.hypot(*(k-h)) or 1);d2=(a-k)/(np.hypot(*(a-k)) or 1);dm=d2*.62+c.ut*.38;dm/=np.hypot(*dm)
      p1,l1=ax(h,k);p2,l2=ax(k,a);D1,D2=sd(h,k),sd(k,a);low=D2<D1;S=np.where(low,l1+p2,p1);T=l1+l2
      v=np.where(low,(X-k[0])*d2[1]-(Y-k[1])*d2[0],(X-h[0])*d1[1]-(Y-h[1])*d1[0])
      gap=(p1>l1)&(p2<0);v=np.where(gap,np.sign(v)*np.hypot(X-k[0],Y-k[1]),v)
      SE=np.where(low|gap,T+(X-a[0])*dm[0]+(Y-a[1])*dm[1],S)
    end=T*sp['len']+(sp.get('extra',0));f=np.clip(S/end,0,1)
    wo=np.interp(f,*sp['w'])
    if c.side:
      tp=c.hw+1.4;g=sm((f-.22)/.7);wo=tp*(1-g)+wo*sp.get('sidew',.94)*g;wi=wo
    else:wi=np.minimum(wo,sp.get('inner',9.6) if c.view in(0,4) else 8.6)
    m=np.where((v*out if out else v)>0,np.abs(v)<wo,np.abs(v)<wi)&(S>-6)
    m|=dil(c.M[s+'Leg'],1)&(S>-6);m&=(S<end+3)&(SE<end+(sp.get('sag',0)*(1-np.clip(v/9,-1,1)**2)))
    if not c.side and out:m&=~((U*out<.2)&(S<T*.75)&(np.abs(U)<14))
    c.leg[s]=dict(m=m,S=np.minimum(S,end-.01) if False else np.where(SE>end-9,SE,S),v=v*(out or 1),f=f,end=end,out=out)
  fl=1.6;pan=((dil(c.M['body'],1)|((U>c.lo-fl)&(U<c.hi+fl)))&(t>wt)&(t<n+3)&(U>c.lo-fl)&(U<c.hi+fl))|(c.M['body']&(t>wt))
  Un=pan|c.leg['near']['m']|c.leg['far']['m']
  for k in c.order:
    lf=c.o.copy();c.cut(c.M[k])
    if k.endswith('Leg'):
      s=k[:-3];g=c.leg[s];m=g['m'];c.paint(m,MID,2 if s=='near' else 5,g['S'],g['v']);shade(c,m,m,(4,2),(3,1))
      if c.side and s=='far':c.lev(m,DK);c.lev(m&~sh(m,3,1)&(g['S']>4),MID)
      hz=m&(g['S']>g['end']-sp.get('cuff',3));c.o[...,1][hz]=3
      c.lev(m&(np.abs(g['S']-g['end']+sp.get('cuff',3))<.6),XD if sp.get('roll') else DK)
      for a,b,x0,x1 in((.45,.52,2,8),(.8,.74,-7,-1),(.62,.7,-6,-2)):
        c.lev(m&(np.abs(g['f']-(a+(b-a)*(g['v']-x0)/(x1-x0)))<.022)&(g['v']>x0)&(g['v']<x1),DK)
      c.lev(edge(m),OUT)
    if k=='body':
      c.paint(pan,MID,1,t,U)
      shade(c,Un,pan&Un,(4,1),(3,1))
      # 바지 위판과 다리가 이어지게: 다리 좌표는 엉덩이 아래부터
      b=pan&(t<wt+4);c.o[...,1][b]=4;c.lev(b,MID);c.lev(b&(t<wt+2),LT);c.lev(pan&(np.abs(t-wt-4)<.6),XD)
      if not c.side:
        cx=c.cx*.6;c.lev(pan&(t>wt+4)&(np.abs(U-cx)<.6),DK if c.back else XD)
        if not c.back:c.lev(pan&(t>wt+4)&(t<n)&(np.abs(U-cx-2.6-.0*t)<.5)&(t<n-2),DK)
        for x in(-.62,-.22,.42,.72):
          z=pan&(np.abs(U-c.mid-x*c.hw)<1.1)&(t<wt+5);c.lev(z,LT);c.lev(z&(np.abs(U-c.mid-x*c.hw-.9)<.5),DK)
      else:c.lev(pan&(t>wt+4)&(np.abs(U-c.mid)<.55),DK)
      c.lev(edge(Un)&pan,OUT);z=pan&edge(pan)&(t<wt+1.2);c.lev(z,OUT)
      z=pan&(t>n+1.5)&edge(pan)
      if not c.side:z2=z&(lf[...,0]>0);c.o[z2]=lf[z2];c.lev(z&~z2&~edge(Un),MID)
  c.wt=wt;c.Un=Un
def pocket(c):
  wt=c.wt;b=c.inn&(c.o[...,1]==1)
  if c.front:
    for g in(-1,1):
      r=np.hypot((c.U-c.mid-g*c.hw)/1.0,(c.t-wt-3)/.85);c.o[...,1][b&(np.abs(r-7.5)<.6)]=8;c.lev(b&(np.abs(r-8.6)<.5),DK)
  if c.back:
    for g in(-1,1):
      x=np.abs(c.U-c.mid-g*c.hw*.52);y=c.t-wt-6;a=c.on&(c.o[...,0]>1);z=(x<5)&(y>0)&(y<8-.35*x);e=edge(z)&a&(c.o[...,1]!=4);c.o[...,1][e]=8;c.lev(e,MID);c.lev(z&(np.abs(y-2)<.5)&a,DK)
def rivet(c,x,t,p=9,r=1.4,part=(1,4)):
  q=np.round(c.P(x,t));z=(np.hypot(X-q[0],Y-q[1])<r)&c.inn&np.isin(c.o[...,1],part);c.o[...,1][z]=p;c.lev(z,HI)
  c.lev(z&(X>q[0])&(Y>q[1]),DK)
def skirt(c,sp):
  t,U,n=c.t,c.U,c.n;wt=n-13;cx=c.mid
  feet=[A2(c.j[s]['ankle']) for s in('near','far')];fu=[(p-c.hp)@c.uu for p in feet];ft=[(p-c.nk)@c.ut for p in feet]
  end=max(n+13,min(max(ft)-3,n+19));k=np.clip((t-wt)/(end-wt),0,1)
  L=c.lo-1.5+(min(c.lo-9,min(fu)-6)-c.lo)*sm(k*.9+.05)**.8*1.0;R=c.hi+1.5+(max(c.hi+9,max(fu)+6)-c.hi)*sm(k*.9+.05)**.8
  x=(U-L)/np.maximum(R-L,1)*2-1;ph=x*6.5*np.pi/2+(c.cx*.12);wv=np.cos(ph*2)
  m=(x>-1)&(x<1)&(t>wt)&(t<end+1.3*wv-2.5*x*x)|(c.M['body']&(t>wt)&(t<n+4))
  for K in c.order:
    c.cut(c.M[K])
    if K=='body':
      c.paint(m,MID,1,t,x);w2=np.sin(ph*2)
      c.lev(m&(w2*k>.18),LT);c.lev(m&(w2*k>.62),HI);c.lev(m&(w2*k<-.25),DK);c.lev(m&(np.abs(w2+1)<.06)&(k>.2),XD);c.lev(m&(x>.78),DK)
      c.lev(m&(np.abs(t-(end+1.3*wv-2.5*x*x)+3)<.55),DK)
      b=m&(t<wt+5);c.o[...,1][b]=4;c.lev(b,MID);c.lev(b&(np.round(U)%4==0),DK);c.lev(b&(np.round(U)%4==2),LT);c.lev(m&(np.abs(t-wt-5)<.6),XD);c.lev(m&(t<wt+2.2)&(np.round(U)%3==0),DK)
      c.lev(edge(m),OUT)
  # 팔 둘레 2px는 소매 자리
  arm=dil(c.M['nearArm']|c.M['farArm']|c.M['nearHand']|c.M['farHand'],2)
  if not c.side:c.cut(arm&c.M['body']&c.on)
  b=c.inn
  if c.front:
    x0=c.cx*.75
    for i,h in enumerate(np.arange(wt+10,end-3,5.4)):
      q=np.round(c.P(x0,h));z=(np.hypot(X-q[0],Y-q[1])<1.5)&b;c.o[...,1][z]=9;c.lev(z,LT);c.lev(z&(X>=q[0])&(Y>q[1]),DK)
    u,v=U-x0,t-wt-3.5
    for g in(-1,1):
      z=(np.hypot((g*u-4.4)/4.2,(v+.2*g*u-.3)/2.9)<1)&c.on;c.lev(z,LT);c.lev(z&(np.hypot((g*u-5)/2,(v-.2)/1)<1),DK);c.lev(edge(z),XD)
      z=(np.abs(g*u-1.4-.42*v)<1.6)&(v>1)&(v<11)&c.on;c.lev(z,LT);c.lev(edge(z),XD)
    z=(np.hypot(u,v)<1.9)&c.on;c.lev(z,HI);c.lev(z&(np.hypot(u-.5,v-.5)>1.5),XD)
# ------------------------------------------------------------------ 가방
def bag(c,sp):
  t,U,n=c.t,c.U,c.n;arms=(dil(c.M['nearArm'],2)&((c.arm['near']['p']>5)|(np.abs(U)>16)))|(dil(c.M['farArm'],2)&((c.arm['far']['p']>5)|(np.abs(U)>16)));hands=c.M['nearHand']|c.M['farHand']
  bod=dil(c.M['body'],2);kind=sp['kind'];w,h=sp['w'],sp['h'];T0=sp.get('top',5)
  def fill(m,s,v,part=1):c.paint(m,MID,part,s,v);shade(c,m,m,(5,4),(4,2))
  def strap(z,hide):
    z=z&~hide;c.paint(z,MID,7,t,U)
    if kind=='fur':
      q=np.floor((t+U*.5)/2)%2==0;c.lev(z&q,HI);c.lev(z&~q,DK)
    else:c.lev(z&~sh(z,2,0),HI)
    c.lev(edge(z),OUT)
  if c.side:
    f=1 if c.view==2 else -1;x=-f*(U)+(c.lo if f>0 else -c.hi);dx=x        # 등에서 바깥으로
    W=sp['d'];y=(t-T0)/h;r=np.where(y<.3,(1-((.3-y)/.3).clip(0,1)**2)**.5,1-.18*((y-.8)/.2).clip(0,1)**2)
    if kind in('string','fur'):r=r*(.55+.45*sm(y*1.6))
    m=(x>-5)&(x<W*r)&(y>0)&(y<1);z=m.copy();hide=c.M['body']|c.M['nearArm']|c.M['nearHand']|c.M['head']|c.M['broom']|dil(c.M['nearLeg'],1)&(t>n+2)
    fill(m,t-T0,x);c.lev(m&(np.abs(x-W*.45)<.55)&(y>.12),DK);c.sidebag=(m,x,y)
    p=m&(np.hypot((x-W*.3)/(W*.42),(y-.74)/.2)<1);c.o[...,1][p]=2;shade(c,p,p,(3,2),(2,1));c.lev(edge(p),XD)
    hnd=(np.abs(np.hypot((x-W*.35)/5,(t-T0-.5)/4.5)-1)<.24)&(t<T0+1);c.paint(hnd,DK,7,t,U)
    c.sil=m;c.lev(edge(m),OUT)
    sp['deco'](c,sp,'side',x,t-T0,W,h);c.cut(hide)
    a=c.arm['near'];pth=(np.abs(np.hypot((U-(c.lo+c.hi)/2-f*0)/ (c.hw+.3),(t-15)/11)-1)<.17)&(t<27)&(f*(U-c.mid)>-2)
    strap(pth&bod,(c.M['nearArm']&(a['p']>4))|hands|c.M['head']|c.M['broom']);return
  if c.back:
    cx={4:0,3:-5,5:5}[c.view];x=U-cx;y=(t-T0)/h;hw=w/2*(1 if c.view==4 else .93)
    r=np.where(y<.32,np.sqrt(np.clip(1-((.32-y)/.36).clip(0,1)**2,0,1)),1-.10*((y-.8)/.2).clip(0,1)**2)
    if kind=='string':r=.52+.48*sm(y*1.9);r=r-.12*((y-.88)/.12).clip(0,1)**2
    if kind=='fur':r=(.5+.5*sm(y*2.1))*(1-.2*((y-.8)/.2).clip(0,1)**2)+.035*np.sin(t*2.1)
    m=(np.abs(x)<hw*r)&(y>0)&(y<1+(.03*np.sin(x*1.9) if kind=='fur' else 0))
    if c.view!=4:   # 옆두께
      g=np.sign(cx);sd_=(g*x>0)&(g*x<hw*r+5)&(y>.12)&(y<.97)&~m;fill(sd_,t-T0,x,2);c.lev(sd_&c.inn,DK);c.lev(edge(sd_|m)&sd_,OUT)
    hd=(np.abs(np.hypot(x/6.5,(t-T0-1)/6)-1)<.22)&(t<T0+1);c.paint(hd,DK,7,t,U)
    fill(m,t-T0,x);c.lev(edge(m),OUT);c.sil=m;sp['deco'](c,sp,'back',x,t-T0,hw,h)
    for g in(-1,1):
      z=(np.abs(g*U-13.5-.12*(t-4))<2)&(t>1)&(t<9)&~m;strap(z&dil(c.M['body']|c.M['nearArm']|c.M['farArm'],1),np.zeros_like(m))
    c.cut(c.M['head']|(arms&~bod&(np.abs(x)>hw*.8)&False));return
  # 앞: 어깨끈과 옆으로 비치는 가방
  if c.view!=0:
    g=-1 if c.view==1 else 1;x=g*U-(-c.lo if g<0 else c.hi);y=(t-T0)/h;m=(x>-8)&(x<15*np.sqrt(np.clip(1-(2*y-1)**4,0,1)))&(y>0)&(y<1)
    fill(m,t-T0,x);c.lev(edge(m),OUT);c.sil=m;sp['deco'](c,sp,'peek',x,t-T0,15,h);c.cut(c.M['body']|c.M['nearArm']|c.M['farArm']|hands|dil(c.M['nearLeg']|c.M['farLeg'],1))
  for g in(-1,1):
    if c.view and g==(1 if c.view==1 else -1):x0=11
    else:x0=13.2
    z=(np.abs(g*(U-c.cx*.25)-x0+1.5*np.sin(np.clip((t-3)/22,0,1)*np.pi))<2.1)&(t>.5)&(t<27);strap(z,arms|hands|c.M['head']|~bod)
    if kind!='fur':
      z=(np.abs(g*(U-c.cx*.25)-x0+1.4)<3)&(np.abs(t-19)<1.7)&c.on;c.o[...,1][z]=9;c.lev(z,DK);c.lev(z&(np.abs(t-18.3)<.6),HI)
# ------------------------------------------------------------------ 머리카락
def hair(c,sp):
  hd,nk=A2(c.j['head']),c.nk;d=(nk-hd)/np.hypot(*(nk-hd));u=np.array([d[1],-d[0]])
  x=(X-hd[0])*u[0]+(Y-hd[1])*u[1];y=(X-hd[0])*d[0]+(Y-hd[1])*d[1]
  H=c.M['head'];hx_=x[H];x=x-(hx_.min()+hx_.max())/2;rx=(hx_.max()-hx_.min())/2;top_,bot=y[H].min(),y[H].max();Hh=bot-top_
  k=(y-top_)/Hh;xn=x/rx;rng=np.random.default_rng(7);bob=sp['bob']
  f={0:0,1:.32,2:.95,3:9,4:9,5:9,6:-.95,7:-.32}[c.view];gd={0:4,1:4,2:4}.get(c.view,4)
  # 두상 바깥 윤곽
  cap=np.sqrt(np.clip(1-((.46-k)/.505).clip(0,1)**2.15,0,1));wd=1.075*cap
  if bob:wd=np.where(k>.46,1.075+.05*sm((k-.46)/.3)-.16*sm((k-.86)/.2),wd);end=1.03+.018*np.sin(xn*23)+.012*np.sin(xn*41+1)
  else:wd=np.where(k>.46,1.075-.22*sm((k-.46)/.35),wd);end=(.80 if c.back else .66)+.045*np.abs(((xn*6.3)%1)*2-1)-.02
  if not bob:
    if c.back:end=end+.12*(1-xn**2)
    if c.side:end=end+.16*np.exp(-((xn+f*.35)/.35)**2)
  m=(np.abs(xn)<wd)&(k>-.045)&(k<end)
  part=(0 if c.front or c.back else 0)
  if f<5:                                             # 얼굴이 보이는 쪽
    fx=(xn-f*.62)/(.66 if bob else .80)
    if c.side:fx=(xn-np.sign(f)*.95)/(.98 if bob else .92)
    saw=np.abs(((fx*(5.6 if bob else 6.6)+.21*np.sin(fx*9))%1)*2-1)
    brow=(.40 if bob else .47)+.10*np.abs(fx)**1.5+(.075*saw if bob else .10*saw)-(.03*np.cos(fx*13))
    if bob:face=(np.hypot(fx/1.02,(k-.70)/.40)<1)&(k>brow)|(np.abs(fx)<.62)&(k>.95)
    else:face=(np.abs(fx)<1)&(k>brow)
    if c.side and not bob:face=(np.sign(f)*(xn-np.sign(f)*.02+np.sign(f)*0)>.0)&(k>brow)|(np.sign(f)*xn>.02)&(k>.62)
    m&=~face
    if bob:                                           # 비치는 앞머리 가닥
      for i,q in enumerate((-.42,-.25,-.1,.04,.2,.36)):
        L=.52+.055*((i*37)%3);m|=(np.abs(fx-q-.05*(k-.4))<.052*np.clip((L-k)/.12,0,1)**.7)&(k>.36)&(k<L)&(np.abs(fx)<.8)&(np.abs(xn)<np.minimum(wd,.99))
  if not bob:                                         # 뻗친 잔머리
    for q,a,l in((-.99,2.75,11),(.99,.25,13),(.9,-.35,12),(.25,-.6,8)):
      s0=hd+d*(top_+Hh*(.46-.47*np.sqrt(max(0,1-min(1,abs(q))**2))))+u*(q*rx*1.0+(hx_.min()+hx_.max())/2)
      e0=s0+np.array([np.cos(a),np.sin(a)])@np.array([u,d])*l;D0=e0-s0;kk=np.clip(((X-s0[0])*D0[0]+(Y-s0[1])*D0[1])/(D0@D0),0,1);m|=np.hypot(X-s0[0]-kk*D0[0],Y-s0[1]-kk*D0[1])<2.2*(1-kk)+.45
  c.paint(m,MID,1,y,x)
  # 결: 가르마에서 부채꼴로 퍼지는 가닥
  px=(f*.35 if f<5 else 0)
  ang=(xn-px)/np.maximum(.16+np.clip(k,0,1)**.62,.16);ln=ang*(8.5 if bob else 10)+.5*np.sin(k*7+ang*3)
  cell=np.floor(ln).astype(int);fr=ln-cell;rr=rng.random(400);R=rr[np.clip(cell+200,0,399)];R2=rr[np.clip(cell+77,0,399)]
  c.lev(m&(R>.55),LT);c.lev(m&(R<.28),DK);c.lev(m&(fr<.13)&(k>.05+.2*R2),XD)
  sh_=np.exp(-((k-.22-.05*np.cos(xn*3)-.05*R)/.075)**2);c.lev(m&(sh_>.5)&(fr>.3)&(fr<.75)&(R2>.35)&(np.abs(xn)<.86),HI)
  if bob:c.lev(m&(np.exp(-((k-.80-.05*R)/.05)**2)>.55)&(fr>.35)&(fr<.7)&(R>.45),HI)
  c.lev(m&(k>end-.07-.04*R)&(fr>.2),DK);c.lev(m&(np.abs(xn)>wd-.07),DK)
  c.lev(edge(m),OUT)
  c.cut(dil((c.M['nearArm']|c.M['farArm']),2)&(c.order.index('nearArm')>c.order.index('head'))|(c.M['nearHand']|c.M['farHand'])&(c.order.index('nearHand')>c.order.index('head')))
def band(c,sp):
  hd,nk=A2(c.j['head']),c.nk;d=(nk-hd)/np.hypot(*(nk-hd));u=np.array([d[1],-d[0]])
  x=(X-hd[0])*u[0]+(Y-hd[1])*u[1];y=(X-hd[0])*d[0]+(Y-hd[1])*d[1];H=c.M['head'];x=x-(x[H].min()+x[H].max())/2;top_=y[H].min()
  k=y-top_-30-9*(1-(x/70)**2);b=dil(H,2)&(np.abs(k)<6.6);kx,ky=-66,top_+36
  for a,l in((2.55,30),(1.95,30)):
    e=np.array([np.cos(a),np.sin(a)])*l;v0=(x-kx)*e[0]+(y-ky)*e[1];q=np.clip(v0/l**2,0,1);b|=(np.hypot(x-kx-q*e[0]-2*np.sin(q*5),y-ky-q*e[1])<3.4+q*1.6)&~H
  c.paint(b,MID,1,y,x);c.lev(b&(k<-2.4)&H,LT);c.lev(b&(k>3)&H,DK);c.lev(b&(np.abs(k+4)<.6)&(np.abs(x+22)<20)&H,HI);c.lev(b&~sh(b,2,2)&~H,LT);c.lev(edge(b),OUT)
  z=(np.abs(x)+np.abs(k)<8.6)&H;c.paint(z,MID,9,y,x);c.lev(z&(x+k<-2),LT);c.lev(z&(np.abs(x+2)+np.abs(k+2)<2),HI);c.lev(z&(x+k>4),DK);c.lev(edge(z),OUT)
  c.cut((dil(c.M['nearArm']|c.M['farArm'],2)|c.M['nearHand']|c.M['farHand'])&(c.order.index('nearArm')>c.order.index('head')))
# ------------------------------------------------------------------ 손에 든 책
def book(c,sp):
  art=sp['art'];h,w=art.shape[:2];mir=c.back or c.view==6
  side='near' if not c.back else 'near'
  if c.side and not c.stand:                          # 두 손으로 빗자루를 잡는 동안에는 허리 뒤에 낀다
    ce=c.P(c.lo-7,33);an=-.12;back=True
  else:
    a=c.arm[side];ce=a['q']['hand']+np.array([0,sp['drop']]);o=np.sign((a['q']['hand']-c.hp)@c.uu) or 1
    ce=ce+np.array([0 if c.side else o*7,0]);an=(np.arctan2(c.ut[0],c.ut[1])*-1)+(.10 if not c.side else 0)*o;back=False
  co,si=np.cos(an),np.sin(an);dx,dy=X-ce[0],Y-ce[1];u=co*dx+si*dy;v=-si*dx+co*dy
  if mir:u=-u
  k=.78 if c.view in(2,6) and c.stand else 1
  i=np.round(u/k+w/2-.5).astype(int);j=np.round(v+h/2-.5).astype(int);z=(i>=0)&(i<w)&(j>=0)&(j<h);z[z]=art[j[z],i[z],3]>0
  c.rgb=np.zeros((256,256,4),np.uint8);c.rgb[z]=art[j[z],i[z]];c.paint(z,MID,1,v,u)
  hid=c.M['head']|c.M['broom']|c.M['nearHand']|c.M['farHand']
  if back:hid|=c.M['body']|c.M['nearArm']|c.M['farArm']|c.M['nearLeg']|c.M['farLeg']
  else:hid|=c.M['nearArm']|c.M['farArm']
  c.cut(hid);c.rgb[~c.on]=0
# ------------------------------------------------------------------ 옷 목록
def rgb(c,pals,pat=None):
  if hasattr(c,'rgb'):return Image.fromarray(c.rgb)
  o=c.o;lev=o[...,0].astype(int)-1;part=o[...,1].astype(int);P=np.zeros((256,256),int)
  for k,v in pals.items():
    if k!='base':P[part==k]=k
  out=np.zeros((256,256,4),np.uint8);on=lev>=0
  if pat:q=pat(c,part,o[...,2],o[...,3]);ok=(q>0)&(lev>=1);P[ok]=q[ok]
  for k in np.unique(P[on]):
    m=on&(P==k);out[m,:3]=pals.get(k,pals['base'])[lev[m]]
  out[...,3]=on*255
  # 외톨이 점 정리
  nb=sum(sh(on,a,b).astype(int) for a in(-1,0,1) for b in(-1,0,1) if a or b);out[on&(nb<2)]=0
  return Image.fromarray(out)
