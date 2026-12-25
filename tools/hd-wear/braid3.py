"""땋은 고리 머리(037)를 만든다: python tools/hd-wear/braid3.py     미리보기만: braid3.py --look 그림.png

갈빛 검은 머리다(strand3.py). 반듯하게 자른 한 장의 앞머리와 그 사이로 비치는 밝은 틈, 정수리 아래의 끊어진 윤기, 양쪽에서 묶어 올린 고리 네 개, 가늘게 땋아 늘어뜨린 네 가닥이다.
"""
import sys
import numpy as np
import strand3
from strand3 import D,R,S
NAME='037-ring-braids';KIND=dict(part='긴머리',slot='hair',id='costume-037',draw='braid3')
INK=(12,7,12);RAMP=[(0,(18,11,17)),(.16,(38,28,34)),(.32,(57,45,50)),(.48,(78,64,68)),(.62,(103,87,89)),(.76,(148,126,125)),(.89,(212,186,181)),(1,(253,236,230))]      # 갈빛 검정에서 분홍빛 윤기까지
def braid(pts,w,n,tone,seed,**k):
    """가는 땋은 머리: 줄기를 따라 좌우로 엇갈리는 작은 마디"""
    p,_=strand3.path(pts,n*8+1);L=[]
    for j in range(n):
        i=j*8;e=min(i+15,n*8);a,b=p[i],p[e];d=(b-a)/max(np.linalg.norm(b-a),1e-6);o=np.array([d[1],-d[0],0.]);o/=max(np.linalg.norm(o),1e-6);s=1 if j%2 else -1;q=w*(1-.35*j/n)
        L.append(dict(pts=[a+o*s*q*.8,a*.45+b*.55+o*s*q*.5,b-o*s*q*.3],wide=(q*.7,q,q*.6),tone=tone+(.16 if s<0 else -.06),drop=.12,lane=0,rise=0,blunt=.9,**{**k,'up':k.get('up',0)+j*.0004}))
    return L
def loop(c,rx,ry,turn):
    """고리: 가운데 c에서 돌아가는 가는 가닥. 완전한 동그라미가 아니라 묶은 자리 쪽이 좁다"""
    a=np.radians(np.linspace(100,466,17));t=np.radians(turn);x,y=rx*np.cos(a)*(1-.16*np.sin(a)),ry*np.sin(a);return np.c_[c[0]+(x*np.cos(t)-y*np.sin(t)),c[1]+x*np.sin(t)+y*np.cos(t),np.full(17,c[2])]
def locks(view):
    L=[];rng=np.random.default_rng(37);add=lambda *p,**k:L.append(dict(pts=p,**k));front=view in('front','front-right','right');low=True if view in('front','front-right') else None      # low: 귀 뒤로 넘긴 머리는 몸 뒤의 겹이다
    for j,th in enumerate(np.arange(94,268,11.4)):                                            # 뒤통수에서 목덜미로. 끝은 가운데로 모인다
        m=180+(th-180)*.80;add(S(th,8,.90),S(th,50,.90),S(th,88,.88),D((th+m)/2,-8,R*.81),D(m,-1.+1.1*np.sin(j*2.1),R*.68),wide=(1.6,3.1,3.4,3.1,1.0),tone=.38+.04*(j%2),tip=-.14,blunt=.3,drop=.16,lane=.11,calm=7.,back=low)
    for th in np.arange(130,232,6.5):                                                         # 뒤통수의 끊어진 윤기
        q=rng.uniform(-6,6);l=rng.uniform(5,12);add(S(th,50+q-l,.97),S(th,50+q,.97),S(th,50+q+l,.97),wide=(.35,.55,.35),amp=rng.choice([.30,.20,.42]),fade=(.3,.3),up=.04,back=low)
    for s in(-1,1):                                                                          # 관자놀이에서 귀 위를 지나 묶은 자리로 쓸어 올린 옆머리
        add(S(s*36,10,.90),S(s*46,46,.90),S(s*52,76,.90),D(s*56,-13.6,R*.88),wide=(3,4.2,4.2,3.2),tone=.30,blunt=1.2,up=.02,drop=0,lane=.08)
        for a,e,y in((66,96,-14.4),(82,112,-12.8),(96,128,-11.4)):add(S(s*30,8,.90),S(s*(a-8),38,.90),S(s*a,72,.90),D(s*e,y,R*.84),wide=(3,4.6,4.8,3.2),tone=.35,blunt=.9,up=.05,drop=.05,lane=.08)
        for j,(a,b) in enumerate(((44,86),(50,78),(57,70),(65,62),(74,55))):add(S(s*a,b,.93),S(s*(a+18),b-6,.95),S(s*(a+36),b-17,.97),S(s*108,50,.98),wide=(1.6,2.5,2.2,1.0),tone=.42-.03*(j%2),up=.10+.004*j,drop=.18,lane=.13,calm=0.,rise=0,blunt=.6)
        for a,b in((56,64),(66,72),(78,58),(62,55)):add(S(s*a,b,1.0),S(s*(a+8),b-3,1.0),S(s*(a+17),b-8,1.0),wide=(.35,.6,.35),amp=rng.choice([.26,.36]),fade=(.3,.3),up=.13)
    n=11
    for j in np.argsort(-abs(np.arange(n)-n//2)):                                             # 반듯하게 자른 한 장의 앞머리
        th=-43+86*j/(n-1);e=-13.5+1.5*(abs(th)/42)**2.2;add(S(th*.75,8,.90),S(th*.80,40,.91),S(th*.98,70,.92),D(th,e-3,R*.94),D(th,e,R*.94),wide=(1.4,2.7,3.0,3.0,2.8),tone=.44+.03*(j%2),blunt=1.4,tip=-.05,up=.6+.001*j,drop=.12,lane=.13,calm=4.,rise=0)
    for th in (-37,-31,-26,-20,-7,-4,-1,2,5,17,21,25,30,35):                                  # 앞머리의 끊어진 윤기. 가운데와 양옆에 모인다
        b=58+5*np.cos(th*.13)+rng.uniform(-3,3);l=rng.uniform(5,11);add(S(th*.94,b-l,.99),S(th,b,.99),S(th,b+l,.99),wide=(.35,.55,.35),amp=rng.choice([.28,.40,.52]),fade=(.3,.35),up=.82)
    for th,l,w,sl in((-29,9.2,.62,3.6),(-24,5.0,.40,1.),(-10,10.0,.70,1.8),(5,10.6,.48,1.0),(12,5.8,.40,-.6),(27,8.4,.56,-1.6)):e=-12.4+1.5*(abs(th)/42)**2.2;add(D(th+sl,e-l,R*.985),D(th+sl*.6,e-l*.5,R*.99),D(th,e+.2,R*.985),wide=(.2,w*.8,w),amp=.56,fade=(.35,0),up=.83)      # 앞머리 사이로 비치는 밝은 틈
    for s in(-1,1):                                                                          # 귀 앞의 긴 잔머리
        add(S(s*42,54,.98),D(s*47,-14,R*1.0),D(s*49,-7,R*1.03),D(s*50,.6,R*1.02),D(s*48,6.6,R*1.0),wide=(.7,1.5,1.4,1.1,.3),tone=.40,up=.75,drop=.16,lane=.16,calm=0.)
        for th,ph,rr,rx,ry,turn in((94,62,1.17,3.8,3.4,-30),(98,33,1.13,3.4,4.4,28)):
            c=np.array(S(s*th,ph,rr));q=loop(c,rx,ry,s*turn);add(*q,wide=(1.35,1.2,1.35,1.2,1.35),tone=.36,blunt=2.,drop=.16,lane=.12,calm=-9.,rise=0,edge=3.,up=.3)
        k=np.array(S(s*98,49,1.03));add(k+[-1.0*s,-1.2,0],k,k+[1.0*s,1.2,0],wide=(1.6,2.0,1.6),tone=.38,blunt=1.,edge=3.,lane=0,up=.35);add(k+[-.6,-.9,.1],k+[.4,-.4,.1],wide=(.4,.7,.4),amp=.42,fade=(.3,.3),up=.36)      # 묶은 자리
        for a,(x1,y1),(x2,y2),(x3,y3),w,n_ in((116,(1.0,-2),(1.22,8.5),(1.42,18.6),1.05,13),(138,(.96,0),(1.12,11),(1.26,21.8),.95,15)):
            q=[D(s*a,-10,R*.86),D(s*(a-6),y1,R*x1),D(s*(a-12),y2,R*x2),D(s*(a-14),y3,R*x3)];u=-.5 if front else .5;L+=braid(q,w,n_,.34,int(a),up=u);e=np.array(q[-1]);d=e-np.array(q[-2]);d/=np.linalg.norm(d);add(e-d*1.0,e+d*1.2,e+d*3.2,wide=(w*.5,w*.8,.1),tone=.30,lane=0,up=u+.02)
    return L
def draw(v):return strand3.layers(v,locks(v),INK,RAMP,hush=0)
if __name__=='__main__':strand3.look(draw,sys.argv[2],face='038-silver-glasses',over=('039-black-knot-dress',)) if sys.argv[1:2]==['--look'] else strand3.main(NAME,KIND,draw,strand3.icon)
