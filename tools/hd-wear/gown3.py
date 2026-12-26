"""앵클 부츠(040)를 만든다: python tools/hd-wear/gown3.py     미리보기만: gown3.py --look 그림.png

그리는 법은 cloth3.py에 있다. 마네킹의 발과 종아리를 한 도트 부풀리고 앞코를 둥글게 덧대 두꺼운 굽의 가죽 부츠로 바꾼다. 동작의 발 자리는 tween3.py의 관절을 쓴다.
앞코와 뒤꿈치는 둥글게 부풀고 바닥의 양 끝은 두 단으로 들린다. 광택은 앞코와 뒤꿈치에 도트 몇 개로 딱 찍는다. 길게 번지는 광은 가죽이 아니라 쇠처럼 보인다.
"""
import sys
from functools import lru_cache
import numpy as np
from scipy.ndimage import binary_dilation,label
import motion3 as M,tee3,tween3 as T
from cloth3 import Board,ROOT,ORDER,U,crop,ease,edge,fy,grain,grow,look,main,moving,rough,standing,tidy,xx,yy
FLOOR=497                                                                                    # 발끝을 세운 걸음에서 앞코가 게임 그림의 칸(세로 488) 밖으로 나가지 않게 한다
BOOTS='040-black-ankle-boots';LINE=(13,10,16);LEATHER=[(20,18,25),(34,32,40),(49,47,57),(72,69,82),(128,123,141),(238,235,247)]
STAND={'front':T.JOINT['stand',0],'back':dict(l=[(198,325),(195,375),(200,430),(178,462)],r=[(314,325),(317,375),(312,430),(334,462)]),'front-right':T.STILL,'right':dict(l=[(218,330),(218,390),(214,450),(290,460)],r=[(262,330),(268,390),(270,450),(356,460)])}
def boot(b,limb,J,far_=False,front=False,dull=False):
    """발 하나에 부츠를 신긴다. limb은 다리와 발의 자리(도트판), J는 엉덩이, 무릎, 발목, 발끝. dull이면 다른 발에 가려 광택이 흐리다"""
    knee,ankle,toe=(np.array(J[k],float) for k in(1,2,3));d=ankle-knee;s=((xx-knee[0])*d[0]+(yy-knee[1])*d[1])/(d@d);foot=toe-ankle;foot[1]*=1-ease((toe[1]-440)/12)*ease((ankle[1]-428)/12);L=np.hypot(*foot);f=foot/L;n=np.array([-f[1],f[0]]);n=n if n@d>0 else -n
    if front:w=ease((toe[1]-412)/24);n=w*np.array([0.,1.])+(1-w)*d/np.hypot(*d);n/=np.hypot(*n);f=np.array([n[1],-n[0]]);f=f if f@foot>0 else -f;L=abs(foot@f)                          # 앞을 보는 발은 바닥이 다리와 직각이다
    seg=lambda p,q:np.hypot(*(np.stack([xx,yy])-p[:,None,None]-np.clip(((xx-p[0])*(q-p)[0]+(yy-p[1])*(q-p)[1])/((q-p)@(q-p)),0,1)*(q-p)[:,None,None]))
    along=(xx-ankle[0])*f[0]+(yy-ankle[1])*f[1];deep=(xx-ankle[0])*n[0]+(yy-ankle[1])*n[1];D=np.hypot(*d);top=1-(42 if front else 60)/D;part=limb&((s>top)|(along>8)&(seg(ankle,toe)<34));z,_=label(part);q=np.bincount(z.ravel());q[0]=0
    if q.max()<6:return
    # 모양: 발을 모두 덮은 자리에 둥근 앞코와 뒤꿈치를 바깥으로 덧붙인다. x0·x1은 뒤꿈치와 앞코의 끝, 바닥의 양 끝은 두 단으로 들린다
    part=z==q.argmax();low=deep[part].max()+U*.4;sole=part&(deep>low-34);x0,x1=along[sole].min()-U*(1.2 if front else 1.7),along[sole].max()+U*(1.4 if front else 1.9);ra,rb,H_=(26,20,44) if front else (62,38,68)
    e1,e0=((along-x1+ra)/ra).clip(0,1),((x0+rb-along)/rb).clip(0,1);dome=(1-e1**2.)**.5*(1-e0**2.)**.5;floor=low+U*.4-U*1.*((e1>.70)|(e0>.60))-U*1.*((e1>.88)|(e0>.84));go=(along-x0)/(x1-x0)                 # go: 뒤꿈치 0 ~ 앞코 1
    m=(grow(part)|(along>x0)&(along<x1)&(deep>low-H_*dome*(1 if front else .80+.20*ease((go-.30)/.35))))&(deep<floor);m&=((s>top-4/D)|(along>8))&(yy<FLOOR);m=tidy(m,8)
    side=((xx-ankle[0])*(-d[1])+(yy-ankle[1])*d[0])/D/26*(1 if f[0]>=0 else -1)*(-1 if d[1]>=0 else 1);up=(low+U*.4-deep)/U                                    # side: 앞쪽이 +, up: 바닥에서 몇 도트
    # 가죽: 통에 세로로 비치는 광, 앞코 위의 큰 광택, 굽에 비치는 한 줄
    t=2.1-1.1*ease((-side-.30)/.6)-.9*ease((side-.45)/.5)*(up>8)+.4*grain(side*4+20,up,1,4);t=np.where((abs(side+.20)<.13)&(up>8)&(s>top+.06)|(abs(side-.02)<.13)&(up>9.6)&(s>top+.24),3.,t);t=np.where((up<=8.6)&(up>3.5)&(go>.45),2.+.8*np.exp(-((go-.70)/.15)**2)*(up>4.6),t);t=np.where((up<=4.6)&(up>3.5),1.2,t);t=t-.5*far_
    b.put(m,LEATHER,(t.round()+.5)/6);heel=m&(up<2.6);b.put(heel,LEATHER,(np.where((go>.40)&(go<.80),3.,1.5)-.4*far_+.5)/6);b.put(m&(up>=2.6)&(up<3.5),LEATHER[0])
    q=along[m&(abs(up-10)<.8)]
    if not front and q.size:back_=(q.max()-along)/U;b.put(m&(back_>-.5)&(back_<4.6)&(abs(up-8.7+.5*(back_-2.6).clip(0))<.6),LEATHER[0])      # 발목이 접히는 골
    b.put(edge(m),LINE);hot=m&~edge(m)
    def spot(g_,u_,w,h,c=5):b.put(hot&(abs(along-x0-g_*(x1-x0))<U*w)&(abs(up-u_)<h),LEATHER[min(c,4-(c<5)) if dull else c])
    if front:spot(.62,6.2,2.1,1.05,4);spot(.67,6.2,1.1,1.05)
    else:spot(.71,6.4,2.6,1.05,4);spot(.745,6.4,1.6,1.05);spot(.73,5.0,1.1,.5,4);spot(.17,6.8,1.1,1.05,4);spot(.15,6.8,.6,1.05)
@lru_cache(None)
def _legs():return dict(zip(ORDER,M.cells(ROOT/'art/player/template/base/legs-green.png')))
def feet(s):
    """장면의 두 다리: (자리, 관절, 먼 발인지, 앞모습인지)들. 뒤에 있는 발부터"""
    if not hasattr(s,'at'):
        v=s.view;c=_legs()[v];fill=(c[...,1]>150)&(c[...,0]<100)&(fy>372);z,_=label(fill);q=np.bincount(z.ravel());q[0]=0;parts=[z==k for k in np.nonzero(q>150)[0]];flip=v=='front-left';u={'front-left':'front-right','back-right':'front-right'}.get(v,v);J=STAND[u];J={k:[(512-x,y) for x,y in J[k]] if flip else J[k] for k in 'lr'};gap=lambda p,k:np.min([T.far(np.array(J[k][a],float),np.array(J[k][a+1],float))[p].mean() for a in(1,2)])
        for k in ('l','r') if flip else ('r','l'):
            near=[p for p in parts if gap(p,k)<=gap(p,'lr'[k=='l'])]
            if near:yield binary_dilation(np.any(near,0),tee3.disk(6)),J[k],k==('l' if flip else 'r') and v not in('front','back'),v in('front','back')
    else:
        a,b,u=s.at;side=T.view(a)=='side'
        for k in 'rl':
            key=T.source(a,b,u,k);p=T.limbs(key)[k] if u<=0 or u>=1 else T.near(T.limbs(key)[k],T.warp(T.JOINT_(key),s.joints,{k:1}))
            if p.any():yield p,s.joints[k],side and k=='r',not side
def boots(s):
    b=Board(s);s.bare=np.zeros_like(s.bare)
    for p,J,far_,front in feet(s):boot(b,rough(p),J,far_,front,far_ and s.view=='right')
    return b.done()
def icon(name):
    """옷장 아이콘: 두 짝을 비스듬히 겹친다"""
    s=standing('right');b=Board(s);s.bare=np.zeros_like(s.bare)
    for dx,dy,far_ in((58,-22,True),(0,0,False)):
        p=lambda x,y:np.array([x+dx,y+dy],float);leg=(T.far(p(205,330),p(203,452))<26)|(T.far(p(203,452),p(262,458))<24);leg&=T.YY<484+dy;boot(b,rough(leg),[p(206,330),p(205,385),p(203,446),p(280,458)],far_)
    return crop(*b.done(),name)
DRAW={BOOTS:boots}
def between(name,a,b,u):return DRAW[name](moving(a,b,u))
MAKE={BOOTS:dict(part='신발',slot='shoes',id='costume-040',draw='gown3',dark=True)}
if __name__=='__main__':
    look('gown3',sys.argv[2],[BOOTS]) if sys.argv[1:2]==['--look'] else main('gown3',MAKE,sys.argv[1:],icon)
