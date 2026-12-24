"""긴소매 옷본을 만든다. 몸판은 흰 티(001), 소매는 플럼 니트(025)의 받은 그림을 쓴다. 두 그림은 같은 마네킹에 그려 자리가 맞는다.

python tools/hd-wear/long3.py                       → 아래 TOPS의 모든 윗옷
python tools/hd-wear/long3.py 009-cocoa-sky-stripe-knit

소매의 자주색은 밝기만 읽어 새 색으로 바꾼다. 가슴의 고양이는 아이콘에서 가져온다. 새로 그리는 것은 없다.
결과는 받은 그림과 같은 자리에 둔다. 그 뒤는 wear3.py와 export3.py가 다른 옷과 똑같이 바꾼다.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing,binary_dilation,binary_opening,distance_transform_edt as E,gaussian_filter,label,map_coordinates
import motion3 as M
import tee3,pants3
from sheets3 import ROOT,ORDER
BASE=ROOT/'art/player/base3';BODY='001-white-tee';ARM='025-plum-knit';PLATES=tee3.ACTS
PLUM=np.array([(76,16,42),(113,24,61),(150,42,84),(187,62,111),(216,103,137)],float);TONE=(0,.42,.72,1,1.25)
def tone(a):
    """자주색 소매의 밝기. 0 선, 1 바탕"""
    p=a.reshape(-1,3).astype(float);best=np.full(len(p),1e9);t=np.zeros(len(p))
    for k in range(4):
        u=PLUM[k+1]-PLUM[k];s=((p-PLUM[k])@u/(u@u)).clip(0,1);d=((p-PLUM[k]-s[:,None]*u)**2).sum(1);m=d<best;best[m]=d[m];t[m]=(TONE[k]+s*(TONE[k+1]-TONE[k]))[m]
    return t.reshape(a.shape[:2]),best.reshape(a.shape[:2])
def sleeves(c,view):
    """니트 그림에서 소매 두 개. 글자와 목둘레 띠, 몸판은 뺀다"""
    on=M.split(c);r,g,b=(c[...,k].astype(int) for k in range(3));cream=on&(g>125);t,_=tone(c);plum=on&~cream&(t>.3)
    knit=binary_closing(np.pad(cream,20),np.ones((13,13)))[20:-20,20:-20]                      # 몸판의 세로줄과 글자
    m=plum&~knit;z,n=label(m);q=np.bincount(z.ravel());q[0]=0
    return on,t,z,q
disk=tee3.disk
def cells(name):
    o={('stand',v):c for v,c in zip(ORDER,M.cells(BASE/f'wear/{name}.png'))}
    for act,f in PLATES.items():o.update({(act,i):c for i,c in enumerate(M.cells(BASE/act/f'wear/{name}-{f}.png'))})
    return o
def pieces(z,q,t,c,roots,view='',stand=False):
    """조각의 이름: 목둘레 띠, 소매 끝, 소매, 드러난 어깨 위의 띠"""
    neck=(c[...,1]>190)&(c[...,0]<60)&(c[...,2]<60);yy,xx=np.mgrid[:512,:512];neck&=yy<230;N,C,S,F=[],[],[],[];near=lambda m,k,w=4:binary_dilation(m,iterations=k+w)&~binary_dilation(m,iterations=k);hand=(c[...,1]>150)&(c[...,2]<110)&(c[...,0]<190)
    for k in np.nonzero(q>120)[0]:
        m=z==k;ring=near(m,9);n=(neck&ring).sum()/ring.sum();y,x=np.nonzero(m);h=(hand&ring).sum()/ring.sum();r=min(np.hypot(x.mean()-p[0],y.mean()-p[1]) for p in roots)
        if n>.2 and y.mean()<185 and q[k]>1000 and abs(x.mean()-256)<60:N.append(k)
        elif view=='right' and q[k]<900:N.append(k)
        elif q[k]<1400 and r<(45 if stand else 36):F.append(k)
        elif h>.19 and q[k]<3800 or q[k]<900 and r>60:C.append(k)
        else:S.append(k)
    return N,C,S,F
def join(c,k,ref,zones,view,roots,stand,level=(60,175,205,244,255)):
    """흰 티 한 칸(c)과 니트 한 칸(k)을 긴소매 한 칸으로 합친다"""
    T=M.split(c);on,t,z,q=sleeves(k,view);N,C,S,F=pieces(z,q,t,k,roots,view,stand);yy,xx=np.mgrid[:512,:512];cuff=np.isin(z,C);fill=binary_closing(np.isin(z,F),disk(5));arm=np.isin(z,S)|cuff;band=binary_dilation(np.isin(z,N+F),iterations=7);small=np.isin(z,[a for a in C if q[a]<1000])
    line=on&(t<.3)&binary_dilation(arm,iterations=9)&~fill;full=binary_closing(arm|line,disk(3))&on;r=np.min([np.hypot(xx-p[0],yy-p[1]) for p in roots],0);old=np.isin(zones,(2,3,5))&T
    lum=c.astype(float)@[.3,.59,.11];tw=np.interp(lum,level,[0,.42,.72,1,1.12]);tn=np.where(T,tw,1.);tn[old]=1                       # 짧은 소매의 끝단과 그늘은 지운다
    skin=lambda a:(a[...,1]>150)&(a[...,2]<110)&(a[...,0]<190)
    # 손: 소매 끝에 닿은 살. 드러난 어깨는 손이 아니다
    g,n=label(skin(k)&~on);hand=np.zeros(T.shape,bool);by=binary_dilation(cuff,iterations=14)
    for a in range(1,n+1):
        m=g==a
        if m.sum()<900 or not(m&by).any():continue
        y,x=np.nonzero(m)
        if min(np.hypot(x.mean()-p[0],y.mean()-p[1]) for p in roots)>45 and (m&(np.hypot(xx-256,yy-90)<30)).sum()<50:hand|=m
    U=T|full|fill
    U|=binary_closing(np.pad(U,30),disk(6))[30:-30,30:-30];U=gaussian_filter(U.astype(float),2.5)>.5;rim=binary_dilation(hand,iterations=8)&~full;U&=~(hand|rim)
    tn[full]=np.where(line,0,t)[full].clip(0,1.1);sm=binary_closing(small,disk(7))&(on|small);full|=sm;tn[sm]=.72
    inner=line&T&~binary_dilation(cuff,iterations=9)&(r<(74 if stand else 62))|band&line&(r<90)&~binary_dilation(cuff,iterations=9);tn[inner&full]=1
    if stand:tn[T&~full&(tw<.5)&(yy>125)&(yy<300)&(E(np.pad(U,1))[1:-1,1:-1]>8)]=1
    p=np.pad(U,1);lab,n=label(p);b=np.bincount(lab.ravel());b[0]=0;U=(b[lab]>700)[1:-1,1:-1]&U;lab,n=label(~U);b=np.bincount(lab.ravel());b[0]=9999;U|=(b[lab]<160)&~hand
    e=E(np.pad(U|hand|rim,1))[1:-1,1:-1];tn[T&~full&(tw<(.97 if stand else .6))&(e>8)&((yy>125)&(yy<300)&binary_dilation(full,iterations=22) if stand else old|binary_dilation(full,iterations=4))]=1;tn[fill]=1;tn[U&(e<=7)]=0
    zo=np.where(U,zones,0);ii=E(zones==0,return_distances=False,return_indices=True);zo=np.where(U&(zo==0),zones[ii[0],ii[1]],zo);g,n=label(full);side=np.zeros(T.shape,int)
    for a in range(1,n+1):
        m=g==a;d=[np.hypot(xx-p[0],yy-p[1])[m].min() for p in roots];side[m]=2+int(np.argmin(d))
    if view=='right':side[full]=2
    ii=E(side==0,return_distances=False,return_indices=True);lab=side[ii[0],ii[1]] if full.any() else side;zo[full]=lab[full];zo[(zo==5)|fill]=lab[(zo==5)|fill];zo[binary_dilation(cuff,iterations=6)&full]=5;zo[~U]=0
    back=ref.copy();back[hand|rim]=k[hand|rim]                                             # 손은 니트 그림의 손을 쓴다
    return U,tn,zo,back,full|fill|(old&T)
def build(body=BODY,free=False):
    """동작 30칸의 옷본: 옷 자리, 밝기, 구역(1 몸판 2·3 소매 4 목깃 5 소매 끝 6 밑단), 옷 없는 그림, 몸통 좌표, 소매 좌표(어깨 0, 소매 끝 1)"""
    R=tee3.main(body,free=free);A,K=cells(body),cells(ARM);out={};refs={('stand',v):c for v,c in zip(ORDER,M.cells(ROOT/'art/player/template/base/wear-green.png'))};refs.update({(a,i):c for a,f in PLATES.items() for i,c in enumerate(M.cells(BASE/a/f'{f}.png'))});yy,xx=np.mgrid[:512,:512].astype(float)
    level=(60,175,205,244,255)
    if free:v=tee3.tones(tee3.stood(body)['front']);a,b,c_,d=(float(np.dot(v[k],(.3,.59,.11))) for k in('line','shade','base','light'));level=(a+4,a+(b-a)*.6,b,max(c_,b+2),max(d,c_+3,b+4))
    for key in A:
        act,i=key;view=i if act=='stand' else tee3.VIEW(act,i);Q,mv=(np.eye(2),np.zeros(2)) if act=='stand' else tee3.matrix(act,i);I=np.linalg.inv(Q);lx,ly=(I[k,0]*(xx-mv[0])+I[k,1]*(yy-mv[1]) for k in(0,1))
        roots=[Q@np.array(p,float)+mv for p in tee3.ROOTS.get(view,((165,140),(335,140)) if view!='right' else ((212,130),)*2)];U,tn,zo,ref,full=join(A[key],K[key],refs[key],R[key][0].astype(int),view,roots,act=='stand',level)
        s=np.zeros(U.shape);g,n=label(zo==5);side=np.array([[np.hypot(xx-p[0],yy-p[1])] for p in roots])[:,0]
        for k in(0,1):
            tip=None
            for a in range(1,n+1):
                m=g==a
                if m.sum()>500 and (E(zo!=2+k,return_distances=True)[m].max()>=0) and (binary_dilation(m,iterations=9)&(zo==2+k)).sum()>40:tip=np.array([xx[m].mean(),yy[m].mean()])
            if tip is None:tip=roots[k]+[-30 if k==0 else 30,125]
            d=tip-roots[k];L=np.hypot(*d);v=((xx-roots[k][0])*d[0]+(yy-roots[k][1])*d[1])/L/L;m=zo==2+k;s[m]=v[m]
        out[key]=dict(on=U,t=tn,z=zo,ref=ref,lx=lx,ly=ly,s=s,view=view,knit=K[key],bare=refs[key],full=full,art=A[key],cloth=M.split(A[key]))
    return out
# ── 색과 무늬 ─────────────────────────────────────────────
hx=pants3.hx;soft=pants3.soft
# 색 넷: 선, 그늘, 바탕, 밝은 면
CREAM='56331f d8ba93 f4e1c6 fdf2e0';COCOA='1b0c08 38190f 55291a 74402c';SKY='1b1210 5b93c4 8cc3ea bfe2f8';WINE='22040d 4d0a1d 74142f 9c2f4b'
def ramp(t,cols):c=hx(cols);return np.stack([np.interp(t,(.12,.55,1,1.2),c[:,k]) for k in range(3)],-1)
def ribs(o,g,m,cols):
    """목깃과 밑단의 골"""
    return o+(hx(cols)[1]-o)*(soft(1.7-abs((g['lx']-250)%13-6.5))*m[...,None]*.75)
def knit(g):
    """009: 코코아 바탕에 하늘색 줄. 줄의 자리는 아이콘을 따른다"""
    t,z,y,s=g['t'],g['z'],(g['ly']-100)/4.44,g['s'];o=ramp(t,COCOA);blue=ramp(t,SKY);body=np.max([np.minimum(y-a,b-y) for a,b in((-9,3),(9.5,11),(17,23),(29.5,31),(37,43))],0)*4.44;arm=np.max([np.minimum(s-a,b-s) for a,b in((-.6,-.08),(.22,.40),(.52,.565),(.68,.86))],0)*120
    m=np.where(np.isin(z,(2,3)),arm,np.where(np.isin(z,(4,5,6)),9,body));o=o+(blue-o)*soft(m);return ribs(o,g,np.isin(z,(4,6))&(t>.6),SKY)
CAT=(138,71,175,101)
def cat(g):
    """011: 크림색 바탕, 입은 사람의 왼쪽 가슴에 아이콘의 고양이"""
    t,z=g['t'],g['z'];o=ribs(ramp(t,CREAM),g,np.isin(z,(4,6))&(t>.6),CREAM)
    if g['view'] in('front','front-right'):
        cx,k=((300,1.62) if g['view']=='front' else (296,1.5));x,y=156.5+(g['lx']-cx)/k,86+(g['ly']-178)/1.62;box=(x>CAT[0])&(x<CAT[2])&(y>CAT[1])&(y<CAT[3])&np.isin(z,(1,));a=pants3.tex('011-cream-cat-sweatshirt',x,y);key=((222-a@[.3,.59,.11])/55).clip(0,1)*box;o=o+(hx('5a2f1f')[0]-o)*key[...,None]
    return o
HIGH={'front':1,'front-right':1,'back-right':-1,'back':-1,'front-left':-1,'right':0}
def wine(g):
    """007: 플럼 니트를 버건디로 물들이고 글자를 지운 뒤 밑단을 비스듬히 자른다"""
    c=g['knit'];on,t,z,q=sleeves(c,g['view']);r_,gg=c[...,0].astype(int),c[...,1].astype(int);cream=binary_closing(np.pad(on&(gg>125),20),disk(4))[20:-20,20:-20]&on;light=np.interp(gg,[60,140,165,200,240],[0,.7,.8,.9,1]);t=np.where(on&(gg>125),light,np.where(on&(t>.3),t,0))
    wide=binary_closing(np.pad(on&(gg>125),40),disk(13))[40:-40,40:-40]&on&(E(on)>9)&(g['ly']>120)&(g['ly']<240)          # 글자: 크림색 몸판에 둘러싸인 어두운 조각
    if 'front' in g['view']:t=np.where(wide&(g['lx']>250)&(gg<150),1,t);t=np.where(wide&(g['lx']>250)&binary_dilation(wide&(gg<100)&(g['lx']>250),iterations=5),1,t)
    k=HIGH[g['view']];cut=318-17*k*((g['lx']-250)/100).clip(-1.2,1.2)-(0 if k else -16);body=~np.isin(z,np.nonzero(q>120)[0]);gone=on&(g['ly']>cut)&body;t=np.where(body&on&(g['ly']>cut-7),0,t);st=body&on&(t>.6);o=ramp(t,WINE);o=o+(hx(WINE)[1]-o)*soft(1.6-abs(g['ly']-cut+18))*st[...,None]
    return o,on&~gone,on
TOPS={'007-burgundy-asymmetric-top':wine,'009-cocoa-sky-stripe-knit':knit,'011-cream-cat-sweatshirt':cat}
def main(names):
    G=build();keys=[('stand',v) for v in ORDER]+[(a,i) for a in PLATES for i in range(6)]
    for n in names:
        done={}
        for k in keys:
            g=G[k];r_=TOPS[n](g);o,on,was=r_ if isinstance(r_,tuple) else (r_,g['on'],None);back=(g['knit'] if was is not None else g['ref']).astype(float).copy()
            if was is not None:e=binary_dilation(was&~on,iterations=5)&~on;back[e]=g['bare'][e]
            back[on]=o[on];done[k]=back.clip(0,255).round().astype('uint8')
        for act,f in (('stand',None),*PLATES.items()):
            c=[done[k] for k in keys if k[0]==act];to=BASE/f'wear/{n}.png' if act=='stand' else BASE/act/f'wear/{n}-{f}.png';Image.fromarray(pants3.flat(np.concatenate([np.concatenate(c[a:a+3],1) for a in(0,3)]))).save(to,optimize=True)
        print(n)
if __name__=='__main__':main(sys.argv[1:] or list(TOPS))
