"""진청 와이드 팬츠 그림(012)을 옷본으로 다른 바지를 만든다. 새 그림을 받지 않는다.

python tools/hd-wear/pants3.py                 → 아래 PANTS의 모든 바지
python tools/hd-wear/pants3.py 013-burgundy-curved

받은 그림을 선·천·바느질·단추로 나눠 읽고, 바지마다 정한 색으로 다시 칠한다. 옆줄, 접은 단, 주머니, 짧은 기장은 다리마다
잰 좌표(바깥선에서 안쪽으로 d, 밑단에서 허리로 h) 위에 얹는다. 그래서 다리를 들거나 굽혀도 따라간다.
결과는 받은 그림과 같은 자리(art/player/base3/wear, <동작>/wear)에 둔다. 그 뒤는 wear3.py와 export3.py가 다른 옷과 똑같이 바꾼다.
"""
import sys
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import binary_dilation,distance_transform_edt as E,gaussian_filter,gaussian_filter1d,label,map_coordinates
import motion3 as M
from sheets3 import ROOT,ORDER
BASE=ROOT/'art/player/base3';MASTER='012-wide-denim';PLATES={'walk':'front-right','sweep':'front-right','dance':'front','jump-archery':'front-and-right'}
INK,NAVY,TAN=(np.array(v,float) for v in((7,9,30),(27,40,90),(218,178,138)))
hx=lambda s:np.array([[int(v[i:i+2],16) for i in(0,2,4)] for v in s.split()],float)
def view(act,i):return ORDER[i] if act=='stand' else 'front' if act=='dance' or act=='jump-archery' and i<3 else 'front-right'
def read(c):
    """그림을 나눈다. t는 천의 밝기(0 선, 1 바탕, 1.9 물 빠진 곳), w는 바느질, metal은 리벳(1)과 단추(2)"""
    on=M.split(c);z,_=label(on,np.ones((3,3)));on=np.bincount(z.ravel())[z]>400;on&=z>0;a=c.astype(float);A=np.stack([INK,NAVY,TAN,]).T;A=np.vstack([A,np.full(3,300.)]);q=np.linalg.pinv(A)@np.concatenate([a.reshape(-1,3),np.full((512*512,1),300.)],1).T
    w=q[2].reshape(512,512).clip(0,1);t=(q[1].reshape(512,512)/np.maximum(1-w,.2)).clip(0,2.4);r,g,b=(a[...,k] for k in range(3))
    metal=np.zeros(on.shape,int);yy,xx=np.mgrid[:512,:512]
    for m,k in((on&(r-b>105)&(r-g>75),1),(on&(a.min(-1)>150),2)):
        z,n=label(m,np.ones((3,3)))
        for j in range(1,n+1):
            y,x=np.nonzero(z==j);p,q=np.ptp(x)+1,np.ptp(y)+1
            if len(y)>=30 and max(p,q)<34 and .62<p/q<1.6 and len(y)>.6*p*q:metal[np.hypot(yy-(y.min()+y.max())/2,xx-(x.min()+x.max())/2)<=max(p,q)/2+2.2]=k
    w[metal>0]=0;return on,t,w,metal
def seams(on,w,t):
    """밑단 바느질 줄. 다리의 방향과 너비를 알려 준다"""
    cloth=on&(t>.7)&(w<.2);top=np.nonzero(cloth.sum(1)>40)[0][0];mid=np.array([np.median(np.nonzero(cloth[top:top+14])[1]),top+6.]);z,n=label((w>.45)&on,np.ones((3,3)));S=[]
    for j in range(1,n+1):
        v,u=np.nonzero(z==j);p=np.stack([u,v],1).astype(float)
        if len(u)<60 or np.hypot(*(p-mid).T).min()<100:continue
        q=p-p.mean(0);e=np.linalg.eigh(q.T@q)[1][:,1];S.append((np.ptp(q@e),p,e if e[0]>0 else -e))
    S.sort(key=lambda s:-s[0]);return S,mid
def legs(c,on,t,w,act,i):
    """다리마다의 좌표. d는 바깥 옆선에서 안쪽으로, h는 밑단에서 허리로 잰 픽셀. 옆선이 보이지 않는 다리는 d가 없다"""
    S,mid=seams(on,w,t);v=view(act,i);mark=None
    if v=='right':      # 옆모습은 옆선이 밑단 바느질을 둘로 나눈다. 둘을 한 다리로 잇는다
        a,b=sorted(S[:2],key=lambda s:s[1][:,0].mean());p=np.concatenate([a[1],b[1]]);mark=(a[1][:,0].max()+b[1][:,0].min())/2;S=[(np.ptp(p[:,0]),p,np.array([1.,0]))]+S[2:3]
    S=S[:2]
    yy,xx=np.mgrid[:512,:512];wall=on&(t<.42)&(w<.3);free=on&~wall;own=np.zeros(on.shape,int)
    for k,(_,p,e) in enumerate(S):own[p[:,1].astype(int),p[:,0].astype(int)]=k+1
    for _ in range(420):                                                                   # 선을 넘지 않고 번져 나가 두 다리를 가른다
        g=[binary_dilation(own==k+1)&free&(own==0) for k in range(len(S))]
        if not any(q.any() for q in g):break
        for k,q in enumerate(g):own[q&(own==0)]=k+1
    ii=E(own==0,return_distances=False,return_indices=True);own=np.where(on,own[ii[0],ii[1]],0);side=[p.mean(0)[0] for _,p,_ in S];out=[]
    for k,(length,p,e) in enumerate(S):
        m=p.mean(0);n=np.array([e[1],-e[0]]);n=n if n@(mid-m)>0 else -n;s=(p-m)@e;f=np.polyfit(s,(p-m)@n,2);S_=(xx-m[0])*e[0]+(yy-m[1])*e[1];h=(xx-m[0])*n[0]+(yy-m[1])*n[1]-np.polyval(f,S_.clip(s.min()-6,s.max()+6))
        left=len(S)<2 or side[k]<side[1-k];near=k==0
        if act=='walk':
            q=(m-n*40).astype(int);b=c[q[1]-14:q[1]+15,q[0]-14:q[0]+15].reshape(-1,3).astype(int);near=((b[:,0]>120)&(b[:,1]>200)&(b[:,2]<90)).mean()>.3
        elif v in('front-right',):near=left
        elif v in('back-right','front-left'):near=not left
        d=None;off=0;leg=own==k+1
        if v in('front','back'):edge='lo' if left else 'hi'
        elif v=='right':edge='mid' if near else None
        else:edge=('hi' if v in('back-right','front-left') else 'lo') if near else None;off=9
        if True:
            r=h.round().astype(int);span=np.arange(-20,200);lo=np.full(len(span),np.nan);hi=lo.copy()
            for q in span:
                a=S_[leg&(r==q)]
                if len(a)>12:lo[q+20],hi[q+20]=np.percentile(a,(.5,99.5))
            ok=~np.isnan(lo);lo,hi=(gaussian_filter1d(np.interp(span,span[ok],q[ok]),5) for q in(lo,hi));u=(h+20).clip(0,len(span)-1);lo,hi=(np.interp(u,np.arange(len(span)),q) for q in(lo,hi));u=(S_-lo)/np.maximum(hi-lo,1);d=S_-lo-off if edge=='lo' else hi-S_-off if edge=='hi' else S_-(mark-m[0])+14.3 if edge else None
        out.append(dict(leg=leg,h=h,d=d,u=u,W=float(np.median(hi-lo)),edge=edge,H=float(np.clip((mid+[-62 if edge in('lo','mid') or edge is None and left else 62,0]-m)@n,70,150)),e=e if edge!='hi' else -e,n=n,m=m,near=near))
    return out,mid
# ── 색과 장식 ──────────────────────────────────────────────
# 천의 네 색: 선, 그늘, 바탕, 물 빠진 곳. stitch 바느질, metal 단추와 리벳, fade 물 빠진 곳의 세기
PANTS={
 '002-black-shorts':dict(cloth='0b0a10 1d1c25 2c2b36 4a4957',stitch='55535f',metal=None,fade=.35,cut=.24,bow=True),
 '013-burgundy-curved':dict(cloth='22040d 4f0b1f 73132e a33550',stitch='c4637a',metal='e9e4e2 b9b2b4 6d6468',fade=.8,soft=4),
 '014-washed-denim':dict(cloth='1f2d42 5b7a9b 7d9dbd dcdccb',stitch='d9c9a2',metal='e6c98a b98a45 6b4a24',fade=.85,soft=5),
 '015-ice-stripe':dict(cloth='27385f 86a3cf a9c4e8 e3eefb',stitch='6f8dbd',metal='f3f4f6 b9c2d0 6f7c92',fade=.9,stripes='ffffff'),
 '016-black-cargo':dict(cloth='08080d 191922 282833 464654',stitch='5b5a68',metal='d8d8de 9a9aa6 55555f',fade=.4,soft=4,cargo=True),
 '017-camel-work':dict(cloth='331a08 8a5019 b87328 dfa253',stitch='f0c581',metal='efd08a b98a45 6b4a24',fade=1,work=True),
 '018-button-rollup':dict(cloth='101c45 2f4d93 4568b8 6f93da',stitch='a9c4f0',metal='efd08a c08f3e 6b4a24',fade=.8,cuff=38)}
STOPS=(.3,.62,1,1.9)
def ramp(t,cols):return np.stack([np.interp(t,STOPS,cols[:,k]) for k in range(3)],-1)
soft=lambda v:np.clip(v+.5,0,1)[...,None]
band=lambda v,a,b:soft(np.minimum(v-a,b-v))
def side(L,g):return len(L)<2 or g['m'][0]<max(q['m'][0] for q in L)
def disc(o,p,r,cols,yy,xx,ink):
    """작은 쇠단추. 가장자리는 선, 왼쪽 위가 밝다"""
    q=np.hypot(xx-p[0],yy-p[1]);o=o+(ink-o)*soft(r+2.4-q);o=o+(cols[1]-o)*soft(r-q);return o+(cols[0]-o)*soft(r*.55-np.hypot(xx-p[0]+r*.25,yy-p[1]+r*.25))
ICON=1.11          # 아이콘의 한 픽셀이 이 판에서 차지하는 크기
@lru_cache(None)
def icon(name,smooth=0):
    a=np.asarray(Image.open(ROOT/f'art/player/costumes/{name}/icon.png').convert('RGBA')).astype(float);return gaussian_filter(a,(smooth,smooth,0)) if smooth else a
def tex(name,x,y,smooth=0):
    """아이콘 그림의 (x, y) 자리 색"""
    a=icon(name,smooth);return np.stack([map_coordinates(a[...,k],[y,x],order=1,mode='nearest') for k in range(3)],-1)
POCKET=Image.new('L',(220,240));ImageDraw.Draw(POCKET).polygon([(4*a,4*b) for a,b in[(9,2),(46,3),(44,14),(38,25),(41,52),(33,55),(1,48),(5,24),(2,20),(5,10)]],fill=255);POCKET=np.asarray(POCKET.resize((55,60),Image.BOX))/255.
def bow(o,p,ink,yy,xx):
    """검정 반바지 아이콘의 허리끈"""
    n='002-black-shorts';x,y=128.5+(xx-p[0])/ICON,75+(yy-p[1])/ICON;a=tex(n,x,y);box=(abs(x-128.5)<27)&(y>66)&(y<113);key=(((a@[.3,.59,.11])-50)/14).clip(0,1)*box
    o=o+(ink-o)*binary_dilation(key>.5,iterations=2)[...,None];return o+(a*1.45-o)*key[...,None]
@lru_cache(None)
def parts(act,i):
    c=dict(((a,k),c) for a,k,c in cells())[act,i];r=read(c);return c,r,legs(c,*r[:3],act,i)
def paint(name,act,i):
    """옷본 한 칸을 바지 하나로 칠한다"""
    P=PANTS[name];c,(on,t,w,metal),(L,mid)=parts(act,i);yy,xx=np.mgrid[:512,:512];C=hx(P['cloth']);ink=C[0];st=hx(P['stitch'])[0];wash=np.where(t>1,t-1,0)*(w<.2);t=np.where(t>1,1+(gaussian_filter(wash,P['soft']) if P.get('soft') else wash)*P['fade'],t);o=ramp(t,C);stitch=np.broadcast_to(st,o.shape).copy();gone=np.zeros(on.shape,bool)
    for g in L:
        leg,h,d,H=g['leg'],g['h'],g['d'],g['H'];z=leg[...,None]
        if 'cuff' in P:                                     # 접은 단은 아이콘에서 가져온다. 단추가 달린 바깥쪽은 크기를 지키고 나머지를 다리 너비에 맞춘다
            k=P['cuff'];y=243-(h-3)*32/(k-3);far=66+(g['u']*50).clip(0,51)
            x=far if d is None else np.where(d<24,47+(d+2)/ICON,70+(d-24).clip(0)/max(g['W']-24,1)*48) if g['edge']!='mid' else np.where(abs(d-14)<14,47+(d+2)/ICON,far)
            o=o+(tex(name,np.minimum(x,115),y)*1.04-o)*soft(k-h)*z*(on&(t>.45)|(h>5)&(h<k)&~binary_dilation(~on,iterations=5))[...,None]
        if 'stripes' in P and d is not None:
            q=ramp(np.where(t>1,1,t),np.array([C[0],hx('c9d6ea')[0],hx(P['stripes'])[0],hx('ffffff')[0]]));top=(h<H-12)[...,None]
            for a in(6,14.5,23):o=o+(q-o)*band(d,a,a+4.6)*z*top*(h>4)[...,None]
        if 'cargo' in P and d is not None:                  # 옆 주머니도 아이콘에서 가져온다
            k=float(np.clip(H/118,.9,1.12))*ICON;x,y=(d+(5 if g['edge']!='mid' else 15))/k,(H*.74-h)/k;m=map_coordinates(POCKET,[y,x],order=1)[...,None]*z
            edge=map_coordinates(np.pad(POCKET,8),[y+8,x+8],order=1);o=o+(ink-o)*binary_dilation(edge>.5,iterations=3)[...,None]*z;o=o+(((tex(name,50+x,88+y)-24)*1.7+44).clip(0)-o)*m
        if 'work' in P and g['edge']!='mid' and 'back' not in view(act,i):                # 작업 바지: 무릎을 덧댄 박음질. 자리는 아이콘을 따른다
            lo=g['edge']=='lo' or g['edge'] is None and side(L,g);v=g['u'] if lo else 1-g['u'];a=(h/H).clip(0,1);W=g['W'];q=.52+.42*(a/.62)**3;tilt=1.26*a**2/.62**3*W/H
            for q,m in((abs(h-.40*H),(v>.12)&(v<.62)),(abs(v-q)*W/np.hypot(1,tilt),(a>.03)&(a<.62))):o=o+((C[0]*.3+C[1]*.7)-o)*soft(1.9-q)*(m[...,None]*z)
            for q,m in(((h-.40*H)-5,(v>.12)&(v<.57)),((v-q)*W/np.hypot(1,tilt)+5,(a>.03)&(a<.58))):o=o+(st-o)*soft(1.1-abs(q))*(m[...,None]*z*.6)
        if 'cut' in P:k=(P['cut']+(.12 if (act,i) in(('dance',5),('jump-archery',0),('jump-archery',2)) else 0))*H;gone|=leg&(h<k);o=o+(st-o)*band(h,k+12,k+15.5)*z*.75;o=o+(ink-o)*soft(k+5-h)*z
    if 'cut' not in P:o=o+(stitch-o)*w[...,None]
    else:o=o+(stitch-o)*(w*(np.min([g['h']-(P['cut']+.02)*g['H'] for g in L],0)>9))[...,None]*.7
    for k in(1,2):
        z,n=label(metal==k)
        for j in range(1,n+1):
            v,u=np.nonzero(z==j);p=(u.mean(),v.mean());r=max(np.ptp(u),np.ptp(v))/2-2
            if P['metal']:o=disc(o,p,r,hx(P['metal']),yy,xx,ink)
            else:q=np.hypot(xx-p[0],yy-p[1])<r+3.5;o[q]=C[2] if k==2 else C[1]
            if k==2 and 'bow' in P:o=bow(o,np.array(p)+(0,3),ink,yy,xx)
    out=np.where(on[...,None],o,c).clip(0,255).round().astype('uint8')
    if gone.any():
        ref=refs(act)[i];_,dx,dy=M.offset(c,ref,False);r=np.roll(ref,(dy,dx),(0,1));keep=on&~gone;e=binary_dilation(gone,iterations=5)&~keep;out[e]=r[e]
    return out
def refs(act):return M.cells(ROOT/('art/player/template/base/'+{'stand':'legs','walk':'walk-front-right'}.get(act,act)+'-green.png'))
@lru_cache(None)
def cells():
    o=[('stand',i,c) for i,c in enumerate(M.cells(BASE/f'wear/{MASTER}.png'))]
    for act,f in PLATES.items():o+=[(act,i,c) for i,c in enumerate(M.cells(BASE/act/f'wear/{MASTER}-{f}.png'))]
    return o
def flat(a):
    """배경과 마네킹의 얼룩을 한 색으로 눌러 파일을 줄인다"""
    q=((a[...,None,:].astype(int)-M.KEY)**2).sum(-1);k=q.argmin(-1);o=np.where((q.min(-1)<2400)[...,None],M.KEY[k],np.minimum(a,252)//3*3+1);return o.astype('uint8')
def job(a):
    k,names=a;return k,{n:paint(n,*k) for n in names}
def main(names):
    keys=[(a,i) for a in('stand',*PLATES) for i in range(6)]
    with ProcessPoolExecutor(4) as pool:got=dict(pool.map(job,[(k,names) for k in keys],chunksize=2))
    for n in names:
        for act,f in (('stand',None),*PLATES.items()):
            a=np.concatenate([np.concatenate([got[act,k][n] for k in(r,r+1,r+2)],1) for r in(0,3)]);to=BASE/f'wear/{n}.png' if act=='stand' else BASE/act/f'wear/{n}-{f}.png';Image.fromarray(flat(a)).save(to,optimize=True)
        print(n)
if __name__=='__main__':main(sys.argv[1:] or list(PANTS))
