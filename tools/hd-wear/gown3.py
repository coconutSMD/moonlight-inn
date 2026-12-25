"""검은 매듭단추 원피스(039)와 앵클 부츠(040)를 만든다: python tools/hd-wear/gown3.py [이름…]     미리보기만: gown3.py --look 폴더

원피스의 몸판과 소매는 흰 티(001) 그림을 검게 물들인 것이고, 허리 아래 치맛자락과 매듭단추만 도형으로 그린다. 동작의 자리는 tee3.py가 흰 티에 쓰는 것과 같다.
부츠는 마네킹의 발과 종아리 모양을 조금 부풀려 가죽 색, 굽, 광택을 입힌다. 동작의 발 자리는 tween3.py의 관절을 쓴다.
서 있는 여섯 칸(wear/<이름>.png)과 동작 24칸을 다른 옷과 같은 규격으로 저장하므로 그 뒤는 wear3.py, export3.py가 똑같이 바꾼다.
"""
import json,sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation,binary_opening,distance_transform_edt as E,gaussian_filter,label
import motion3 as M
import tee3,tween3 as T
from sheets3 import ROOT,ORDER
BASE=ROOT/'art/player/base3';BOOK=BASE/'wear.json';GOWN,BOOTS='039-black-knot-dress','040-black-ankle-boots';LINE=7
yy,xx=np.mgrid[:512,:512].astype(float)
# 검은 천과 가죽의 밝기 단계: 선, 그늘, 바탕, 밝은 면, 광
CLOTH=[(0,(13,10,17)),(.28,(31,28,38)),(.55,(49,45,58)),(.8,(74,69,86)),(1,(112,106,126))];LEATHER=[(0,(11,9,14)),(.3,(27,24,33)),(.55,(45,42,53)),(.8,(92,88,106)),(1,(206,204,218))]
SILVER=[(0,(96,92,112)),(.5,(204,202,216)),(1,(252,252,255))]
def tone(ramp,t):k=[a for a,_ in ramp];return np.stack([np.interp(t,k,[c[i] for _,c in ramp]) for i in range(3)],-1)
ease=lambda v:(lambda k:k*k*(3-2*k))(np.clip(v,0,1))
def cells(path):return M.cells(path)
def sheet(cs):return Image.fromarray(np.concatenate([np.concatenate(cs[k:k+3],1) for k in(0,3)]).clip(0,255).round().astype('uint8'))
# ── 원피스 ────────────────────────────────────────────────
TOP,LOW=206,374                                                                          # 치맛자락이 퍼지기 시작하는 높이와 치맛단
FLARE={'front':(255,99,152,0),'front-right':(243,96,146,.25),'right':(216,70,110,None),'back-right':(233,96,146,None),'back':(256,99,152,None),'front-left':(269,96,146,-.25)}      # 가운데, 허리와 치맛단의 반너비, 앞 가운데가 돌아간 정도
KNOTS=(122,166,212,262,314)                                                              # 매듭단추의 높이
def folds(view,lx,ly):
    """치맛자락의 자리와 밝기. lx, ly는 서 있을 때의 좌표"""
    cx,w0,w1,_=FLARE[view];h=(ly-TOP)/(LOW-TOP);half=w0+(w1-w0)*h.clip(0,1.05)**1.15;u=(lx-cx)/half;hem=1-.030*(.5-.5*np.cos((u+.1)*np.pi*4.4))-.035*u*u;on=(abs(u)<1)&(h>=0)&(h<hem)
    k=ease(h*1.6-.05);f=np.cos((u*3.1+.18)*np.pi)*.6+np.cos((u*5.3-.4)*np.pi)*.4;t=.57+.27*f*k-.17*ease((abs(u)-.72)/.3)-.05*ease((u-.1)/.9)-.18*np.exp(-((h-.04)/.04)**2)      # 주름과 허리 밑 그늘
    stitch=(abs(h-hem+.075)<.010);t=np.where(stitch,.22,t);return on,t,h
def black(c,on):
    """흰 티의 밝기를 검은 천의 밝기로"""
    l=c.astype(float)@[.3,.59,.11];return tone(CLOTH,np.interp(l,(45,120,185,226,244,255),(0,.12,.26,.50,.58,.70)))
def knot(o,lx,ly,x,y,s=1.,sx=1.,keep=None):
    """매듭단추 하나: 가운데 매듭과 양옆 고리"""
    a=(lx-x)/(s*sx);b=(ly-y)/s;d=np.minimum(np.hypot(a,b)-7.2,np.minimum(np.hypot((abs(a)-17)/1.25,b)-5.4,np.maximum(abs(a)-17,abs(b)-2.5)));hole=np.hypot((abs(a)-17)/1.25,b)<1.7;m=(d<0)&~hole;e=(d<3.4)&~m
    if keep is not None:m,e=m&keep,e&keep
    o[e]=CLOTH[0][1];o[m]=tone(SILVER,.62-b/11-a/60)[m]
def front(o,view,lx,ly,keep):
    cx,w0,w1,turn=FLARE[view]
    if turn is None:return
    mid=lambda v:cx+turn*(w0*.86+(w1-w0)*((np.asarray(v,float)-TOP)/(LOW-TOP)).clip(0,1)**1.15);seam=keep&(abs(lx-mid(ly)-2)<1.7)&(ly>112)&(ly<LOW-6);o[seam]=tone(CLOTH,.16)
    for y in KNOTS:knot(o,lx,ly,float(mid(y)),y,1.06,1 if view=='front' else .92,keep)
def dressed(c,ref,view,A,mv,sleeve,arm,body):
    """흰 티를 입은 한 칸을 원피스 한 칸으로. sleeve는 소매인 곳, arm은 치마 앞에 놓인 팔과 그 선, body는 옷이 꼭 덮어야 하는 몸통"""
    inv=np.linalg.inv(A);lx,ly=(inv[k,0]*(xx-mv[0])+inv[k,1]*(yy-mv[1]) for k in(0,1));tee=cover(c);on,t,h=folds(view,lx,ly);belly=binary_dilation(body,iterations=8)&(ly>128);on|=belly&(ly>=TOP)&(ly<LOW-10);on=gaussian_filter(on.astype(float),3)>.5;skirt=on&(ly>=TOP)&~sleeve&~arm;tee&=(ly<TOP+4)|sleeve;tee|=belly&(ly<TOP+4)&~arm&~sleeve;o=ref.astype(float).copy();up=tee&~skirt;src=M.split(c);o[up]=np.where(src[...,None],black(c,up),tone(CLOTH,.50+0*lx))[up];o[skirt]=tone(CLOTH,t)[skirt];waist=(up|skirt)&~sleeve&(abs(ly-TOP-3*np.cos((lx-FLARE[view][0])/110*1.5))<1.8);o[waist]=tone(CLOTH,.12)
    keep=(up|skirt)&~sleeve&(E(up|skirt)>LINE*.6);front(o,view,lx,ly,keep);whole=up|skirt;out=E(whole)<=LINE;edge=skirt&out&~(binary_dilation(arm,iterations=LINE+2)&(E(whole|arm)>LINE));o[edge]=CLOTH[0][1];o[skirt&binary_dilation(sleeve,iterations=4)&(ly>TOP-6)]=CLOTH[0][1];return o,whole
def cover(c):
    """흰 티인 곳. 마네킹과 닿은 자리의 옅은 초록 점까지 옷으로 본다"""
    m=M.split(c);a=c.astype(int);pale=(a.min(-1)>90)&~((a[...,0]-a[...,1]>110)&(a[...,2]-a[...,1]>110));return m|pale&binary_dilation(m,iterations=3)
def armed(l,view,act=None,i=None):
    """치마보다 앞에 있는 팔"""
    o=np.zeros(l.shape,bool)
    for k,v in enumerate((2,3)):
        a=tee3.limb(l,v);hand=tee3.HAND.get((act,i),{}).get(k)
        if k==0 or view=='front':q=a
        elif hand:q=a&(np.hypot(xx-hand[0],yy-hand[1])<=hand[2])
        else:continue
        o|=q|(binary_dilation(q,iterations=7)&(l==0))
    return o
def trunk(l):
    """옷이 덮을 몸통. 팔 뒤로 좁게 보이는 등도 넣고, 목과 부스러기는 뺀다"""
    z,_=label(binary_opening(l==1,tee3.disk(2)));q=np.bincount(z.ravel());q[0]=0;b=(q>120)[z];b[:,:90]=b[:,400:]=False;b[:M.neck(l)[0]+60]=False;return b
blob=lambda m:(lambda z:(np.bincount(z.ravel())>400)[z]&m)(label(m)[0])                  # 부스러기를 뺀 덩어리
def between(name,a,b,u):
    """두 자세 사이의 장면 하나: (그림, 옷인 곳). 치마와 부츠를 비틀어 옮기면 끝이 뜯기므로, 옮긴 흰 티와 관절 위에 그 자리에서 다시 그린다"""
    l=T.compose(None,a,b,u);J=T.joints(a,b,u);ref=T.KEYS[l].astype(float);side=T.view(a)=='side'
    if name==BOOTS:
        o=ref;on=np.zeros(l.shape,bool)
        for k in 'rl':
            key=T.source(a,b,u,k);p=T.near(T.limbs(key)[k],T.warp(T.JOINT_(key),J,{k:1}))
            if p.any():on|=boot(o,p,J[k],side and k=='r',not side)
        return o.clip(0,255).round().astype('uint8'),on
    tag=np.zeros(l.shape,int);c,m=T.blend('001-white-tee',a,b,u,tag);c=np.where(m[...,None],c,ref);P,Q=((np.eye(2),np.zeros(2)) if k[0]=='stand' else tee3.matrix(*k) for k in(a,b));view='front-right' if side else 'front';body=T.limbs_at(a,b,u)
    arm=body['n'].copy() if side else body['n']|body['f']
    if side and a[0]!='walk':h=[tee3.HAND.get(k,{}).get(1,(0,0,46))[2] for k in(a,b)];arm|=body['f']&(np.hypot(xx-J['f'][2][0],yy-J['f'][2][1])<=h[0]+(h[1]-h[0])*u)
    arm&=~m;o,on=dressed(c.astype(float),ref,view,P[0]+(Q[0]-P[0])*u,P[1]+(Q[1]-P[1])*u,m&blob(np.isin(tag,(2,3))),arm,trunk(l));return o.clip(0,255).round().astype('uint8'),T.opened(on&~arm,3)
def move(job):
    act,i=job;view=tee3.VIEW(act,i);S=tee3.stood('001-white-tee')[view];ref=cells(BASE/act/f'{tee3.ACTS[act]}.png')[i];c,z,_=tee3.scene(S,ref,view,act,i,tee3.tones(S));A,mv=tee3.matrix(act,i);l=M.man(ref);return dressed(c,ref,view,A,mv,np.isin(z,(2,3,5)),armed(l,view,act,i),trunk(l))[0]
def gown():
    a=cells(BASE/'wear/001-white-tee.png');m=cells(ROOT/'art/player/template/base/legs-green.png');stand=[]
    for v,c,leg in zip(ORDER,a,m):
        # 서 있는 칸의 마네킹은 팔도 몸통과 같은 색이라, 흰 티 그림에서 옷 옆에 보이는 초록이 팔이다
        tee=M.split(c);skin=(c[...,1]>150)&(c[...,0]<100)&(c[...,2]<100);z,n=label(skin&(yy>140));arm=np.zeros(tee.shape,bool)
        for k in range(1,n+1):
            q=z==k;y=np.nonzero(q.any(1))[0]
            if q.sum()>400 and y[0]<290:arm|=q
        arm=binary_dilation(arm,iterations=7)&~tee&(c[...,0]<200)
        zone=tee3.zones(v,xx,yy);sleeve=tee&np.isin(zone,(2,3,5));base=c.copy();base[tee]=(0,236,0);stand.append(dressed(c,base,v,np.eye(2),np.zeros(2),sleeve,arm,np.zeros(tee.shape,bool))[0])
    with ProcessPoolExecutor(4) as pool:keys=[(act,i) for act in tee3.ACTS for i in range(6)];got=dict(zip(keys,pool.map(move,keys)))
    return stand,got
# ── 부츠 ─────────────────────────────────────────────────
STAND={'front':T.JOINT['stand',0],'back':dict(l=[(198,325),(195,375),(200,430),(178,462)],r=[(314,325),(317,375),(312,430),(334,462)]),'front-right':T.STILL,'right':dict(l=[(218,330),(218,390),(214,450),(290,460)],r=[(262,330),(268,390),(270,450),(356,460)])}
def boot(o,limb,J,far_=False,front=False):
    """발 하나에 부츠를 신긴다. J는 엉덩이, 무릎, 발목, 발끝"""
    knee,ankle,toe=(np.array(J[k],float) for k in(1,2,3));d=ankle-knee;s=((xx-knee[0])*d[0]+(yy-knee[1])*d[1])/(d@d);foot=toe-ankle;foot[1]*=1-ease((toe[1]-440)/12)*ease((ankle[1]-428)/12);L=np.hypot(*foot);f=foot/L;n=np.array([-f[1],f[0]]);n=n if n@d>0 else -n
    if front:w=ease((toe[1]-412)/24);n=w*np.array([0.,1.])+(1-w)*d/np.hypot(*d);n/=np.hypot(*n);f=np.array([n[1],-n[0]]);f=f if f@foot>0 else -f;L=abs(foot@f)                          # 앞을 보는 발은 바닥이 다리와 직각이다
    along=(xx-ankle[0])*f[0]+(yy-ankle[1])*f[1];deep=(xx-ankle[0])*n[0]+(yy-ankle[1])*n[1];D=np.hypot(*d);top=1-(30 if front else 46)/D;part=limb&((s>top)|(along>8)&(T.far(ankle,toe)<34));z,_=label(part);q=np.bincount(z.ravel());q[0]=0
    if q.max()<200:return np.zeros(xx.shape,bool)
    part=z==q.argmax();low=np.percentile(deep[part],99);m=binary_dilation(part,tee3.disk(5))|(binary_dilation(part,tee3.disk(6))&(deep>low-16)&(along>-60));m&=(s>top-6/D)|(along>8);m=gaussian_filter(m.astype(float),2.2)>.5
    e=E(m);sole=m&(deep>low-9);welt=m&(abs(deep-low+11.5)<2.3);up=(along/L).clip(-1,1.4);side=((xx-ankle[0])*(-d[1])+(yy-ankle[1])*d[0])/np.hypot(*d)/26
    t=.52-.16*ease((side*np.sign(f[0] or 1)*-1-.1)/.9)+.07*ease((e-9)/12);shine=np.exp(-(((along-L*.62)/13)**2+((deep-low+33)/7)**2));t=t+.55*shine;t=t+.24*np.exp(-(((side*np.sign(f[0] or 1)-.12)/.18)**2))*ease((s-top-.16)/.12)*ease((1.05-s)/.2)       # 앞코와 목의 광택
    t=np.where(sole,.40+.14*ease((along+10)/60),t);t=np.where(welt,.78,t);cuff=m&~sole&(abs((s-top)*D-11)<1.6)&(deep<low-30);t=np.where(cuff,.16,t);t=t*(.86 if far_ else 1);t=np.where(e<=LINE,0,t);t=np.where(m&(abs(deep-low+15.4)<1.7),.05,t);o[m]=tone(LEATHER,t.clip(0,1))[m];return m
def boot_icon():
    """옷장 아이콘: 두 짝을 비스듬히 겹친다. 서 있는 그림 그대로면 옆으로 납작해 부츠로 읽히지 않는다"""
    import wear3
    yy_=np.zeros((512,512,3));leg=T.far(np.array([180.,330.]),np.array([177.,452.]))<27;leg|=T.far(np.array([177.,452.]),np.array([232.,458.]))<25;leg&=yy<484;m=boot(yy_,leg,[(182,330),(180,385),(177,446),(248,458)]);col,on=wear3.soften(yy_.clip(0,255).round().astype('uint8'),m);one=wear3.snap(col,wear3.whole(on),wear3.stand(BOOTS)[1]);y,x=np.nonzero(one[...,3]);one=one[y.min():y.max()+1,x.min():x.max()+1];h,w=one.shape[:2];dx,dy=int(w*.42),int(h*.26);o=np.zeros((h+dy,w+dx,4),'uint8')
    for q,x,y in((one,dx,0),(one,0,dy)):s=o[y:y+h,x:x+w];k=q[...,3]>0;s[k]=q[k]
    return o
def boots():
    legs=dict(zip(ORDER,cells(ROOT/'art/player/template/base/legs-green.png')));stand=[]
    for v in ORDER:
        c=legs[v];o=c.astype(float).copy();fill=(c[...,1]>150)&(c[...,0]<100)&(yy>372);z,n=label(fill);q=np.bincount(z.ravel());q[0]=0;parts=[z==k for k in np.nonzero(q>150)[0]];flip=v=='front-left';u={'front-left':'front-right','back-right':'front-right'}.get(v,v);J=STAND[u];J={k:[(512-x,y) for x,y in J[k]] if flip else J[k] for k in 'lr'}
        for k in ('l','r') if flip else ('r','l'):
            near=[p for p in parts if np.min([T.far(np.array(J[k][a],float),np.array(J[k][a+1],float))[p].mean() for a in(1,2)])<=np.min([T.far(np.array(J['lr'[k=='l']][a],float),np.array(J['lr'[k=='l']][a+1],float))[p].mean() for a in(1,2)])]
            if near:boot(o,binary_dilation(np.any(near,0),tee3.disk(6)),J[k],k==('l' if flip else 'r') and v not in('front','back'),v in('front','back'))
        stand.append(o)
    got={}
    for act,f in tee3.ACTS.items():
        for i,c in enumerate(cells(BASE/act/f'{f}.png')):
            o=c.astype(float).copy();J=T.JOINT[act,i];P=T.limbs((act,i));side=T.view((act,i))=='side'
            for k in 'rl':
                if P[k].any():boot(o,P[k],J[k],side and k=='r',not side)
            got[act,i]=o
    return stand,got
MAKE={GOWN:(gown,dict(part='원피스',slot='onepiece',id='costume-039',draw='gown3',dark=True)),BOOTS:(boots,dict(part='신발',slot='shoes',id='costume-040',draw='gown3',dark=True))}
def snug(name):
    """서 있는 원피스와 팔 사이에 비치는 몸통을 옆의 천으로 메운다. 두 마네킹의 팔 굵기가 조금 달라 생기는 틈이다"""
    import wear3
    from body3 import grow
    d=BASE/f'dots/{name}'
    for f in d.glob('stand-*.webp'):
        v=f.stem[6:];a=np.array(Image.open(f).convert('RGBA'));on=a[...,3]>0;arm=np.asarray(Image.open(BASE/f'dots/light/arms-{v}.webp').convert('RGBA'))[...,3]>0;body=np.asarray(Image.open(BASE/f'dots/light/stand-{v}.webp').convert('RGBA'))[...,3]>0
        gap=~on&~arm&T.closed(on|arm,9);y=np.nonzero(on.any(1))[0];gap[:y[0]+40]=False;gap[y[-1]-3:]=False;gap&=body|T.closed(on|arm,4);near=E(~(on&(E(on)>5)),return_distances=False,return_indices=True);a[gap]=a[near[0][gap],near[1][gap]];Image.fromarray(a).save(f,lossless=True,exact=True)
def look(folder,names=None):
    for n in names or MAKE:
        stand,got=MAKE[n][0]();rows=[np.concatenate(stand,1)]+[np.concatenate([got[act,i] for i in range(6)],1) for act in tee3.ACTS];Image.fromarray(np.concatenate(rows).clip(0,255).astype('uint8')).resize((1920,1600),Image.LANCZOS).save(f'{folder}/{n}.png')
def main(*names):
    names=names or list(MAKE);book=json.loads(BOOK.read_text(encoding='utf-8'));book.update({n:MAKE[n][1] for n in names});BOOK.write_text(json.dumps(dict(sorted(book.items())),ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    for n in names:
        stand,got=MAKE[n][0]();sheet(stand).save(BASE/f'wear/{n}.png',optimize=True)
        for act,f in tee3.ACTS.items():sheet([got[act,i] for i in range(6)]).save(BASE/act/f'wear/{n}-{f}.png',optimize=True)
    import wear3,export3
    wear3.KIND.update({n:MAKE[n][1] for n in names});export3.WEAR.update({n:MAKE[n][1]['slot'] for n in names})
    for n in names:
        wear3.main(n)
        if n==GOWN:snug(n)
    print(export3.main(*names))
    if BOOTS in names:export3.save((export3.OUT/BOOTS/'icon.webp',boot_icon()))
    export3.listing()
if __name__=='__main__':
    look(sys.argv[2],sys.argv[3:]) if sys.argv[1:2]==['--look'] else main(*sys.argv[1:])
