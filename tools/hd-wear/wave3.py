"""긴 물결 머리(042)를 만든다: python tools/hd-wear/wave3.py     미리보기만: wave3.py --look 그림.png

크림빛에서 분홍빛을 거쳐 연보라로 떨어지는 물결 묶음과 몸 뒤의 연보랏빛 속머리다(strand3.py). 앞머리는 위가 맑고 끝에만 한 칸 너비의 결이 촘촘하다.
"""
import sys
import numpy as np
import strand3
from strand3 import D,R,S
NAME='042-long-waves';KIND=dict(part='긴머리',slot='hair',id='costume-042',draw='wave3')
INK=(150,133,150);RAMP=[(0,(160,141,163)),(.14,(182,163,184)),(.30,(204,185,203)),(.46,(224,207,218)),(.62,(243,227,231)),(.78,(254,243,236)),(1,(255,253,243))]      # 연보랏빛 그늘에서 크림빛까지
Y=(-12,-7.5,-1.6,3.6,8.6,13.4,17.6,21.4);OUT=(.90,.92,.78,.94,1.18,.98,1.12,.98);SWAY=(0,.5,-1.,-.1,1.2,-.6,.8,-.5)      # 물결의 옆모습: 뺨에서 부풀고 턱에서 조이고 허리에서 가장 넓다. 끝은 안으로 말린다
def wave(th,k,a=0,b=8,dy=0.,r=1.,turn=0.):
    """물결을 따라가는 점들. k는 좌우로 굽이치는 각도, r은 바깥으로 나온 정도"""
    side=abs(np.sin(np.radians(th)));return [D(th+k*SWAY[i]+turn*i/7,Y[i]+dy,R*r*(.86+(OUT[i]-.86)*side)) for i in range(a,b)]
def locks():
    L=[];rng=np.random.default_rng(42);add=lambda *p,**k:L.append(dict(pts=p,**k));half=lambda th:th if th<=180 else th-360;sway=lambda th:5.*np.sign(half(th))*np.clip(abs(abs(half(th))-180)/40,.4,1)
    for j,th in enumerate(range(66,296,10)):add(S(th,30,.86),S(th,78,.84),D(th,-4,R*.72),D(th+2,8,R*.80),D(th-2,17,R*.84),D(th,22+1.2*np.sin(j*2.),R*.82),wide=(2,3.0,3.2,3.2,2.8,.8),tone=.34+.07*(j%2),lit=.3,drop=.10,lane=.13,rise=.05,calm=0.,up=-2,back=True)      # 몸 뒤에 비치는 속머리
    for j,th in enumerate(np.arange(80,281,8.7)):                                             # 겉의 물결 묶음. 굵기와 길이, 바깥으로 나온 정도가 제각각이다
        t0=half(th);s=np.sign(t0);k=sway(th);top=s*np.interp(abs(t0),(60,180),(26,160));e=(-.9,.6,1.4,-.2)[j%4];r=(1.,.95,1.05)[j%3];g=(1.,.82,1.12)[j%3]
        add(S(top,8,.88),S(t0*.94+top*.06,46,.88),S(t0,80,.88),*wave(t0,k,1,dy=e,r=r),wide=[q*g for q in(1.6,2.9,3.2,3.2,3.0,3.4,3.6,3.2,2.6,.5)],tone=.74+.05*(j%2),tip=-.16,drop=.24,lane=.16,calm=8.)
        q=(-2.4,2.2)[j%2];add(*wave(t0+q,k,3,dy=e,r=r*1.02),D(t0+q*2-k*.6+s*4,23.0+e*.5,R*(1.06+.05*(j%2))),wide=(.5,1.5,1.8,1.3,.3),tone=.70,tip=-.16,drop=.20,lane=.15,calm=0.,up=.02)      # 묶음에서 갈라진 가닥
    for s in(-1,1):                                                                          # 얼굴을 감싸며 내려오는 옆머리. 턱 아래에서 바깥으로 벌어져 속머리가 보인다
        add(S(s*34,8,.92),S(s*56,46,.94),S(s*65,80,1.05),D(s*71,-8,R*1.06),D(s*70,-1.6,R*1.01),D(s*73,4.2,R*1.08),D(s*78,9.4,R*1.25),D(s*70,14.2,R*1.09),D(s*76,20.4,R*1.22),wide=(1.4,2.8,3.0,2.9,2.6,3.0,3.2,2.6,.4),tone=.83,tip=-.14,up=.2,drop=.22,lane=.16,calm=9.)
        add(S(s*30,8,.92),S(s*49,46,.94),S(s*58,78,1.02),D(s*64,-9,R*1.02),D(s*64,-3.4,R*1.02),D(s*68,2.4,R*1.04),D(s*74,8.0,R*1.09),D(s*68,13,R*1.03),wide=(1.2,2.2,2.0,1.6,1.6,1.9,1.5,.3),tone=.88,tip=-.20,up=.25,drop=.22,lane=.15,calm=11.)
        add(S(s*42,40,.90),S(s*52,72,.92),D(s*54.5,-13.4,R*.95),D(s*57.5,-10.4,R*.96),D(s*61,-7.4,R*.97),wide=(1.6,2.7,2.9,2.7,1.4),tone=.80,tip=-.18,up=.15,drop=.10,lane=.15,calm=6.)   # 앞머리와 옆머리 사이의 관자놀이를 채운다
    n=11
    for j in np.argsort(-abs(np.arange(n)-n//2)):                                             # 앞머리는 한 장이고 끝에만 결이 촘촘하다
        th=-46+92*j/(n-1);e=-14.1+2.0*(abs(th)/42)**2.4+(.4,-.5,.1)[j%3];add(S(th*.7,8,.90),S(th*.76,40,.90),S(th*.98,70,.92),D(th,e-3,R*.94),D(th*1.01,e,R*.94),wide=(1.4,2.7,3.0,2.9,2.4),tone=.92,blunt=1.,tip=-.20,up=.6+.001*j,drop=.08,lane=.15,calm=13.+2*(j%2),rise=0)
    for j,th in enumerate(np.linspace(-41,41,22)):                                            # 앞머리 끝에서 길게 올라오는 한 줄
        e=-13.4+2.0*(abs(th)/42)**2.4;l=(8.,11.5,5.,9.5,6.5)[j%5];q=1.6*np.sign(th);add(D(th*.96-q*.6,max(e-l,-26),R*.97),D(th,e-l*.4,R*.98),D(th+q*.3,e+.6,R*.975),wide=(.26,.32,.36),amp=(-.24,-.32,-.18,-.28,-.22)[j%5],fade=(.4,0),up=.8)
    return L
def draw(v):return strand3.layers(v,locks(),INK,RAMP,hush=.25,over=.4)
if __name__=='__main__':strand3.look(draw,sys.argv[2],face='043-tongue',over=('045-white-dress','044-ribbon-cape')) if sys.argv[1:2]==['--look'] else strand3.main(NAME,KIND,draw,strand3.icon)
