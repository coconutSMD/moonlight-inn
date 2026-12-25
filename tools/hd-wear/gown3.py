"""앵클 부츠(040)를 만든다: python tools/hd-wear/gown3.py     미리보기만: gown3.py --look 폴더

마네킹의 발과 종아리 모양을 조금 부풀려 가죽 색, 두꺼운 굽, 광택을 입힌다. 동작의 발 자리는 tween3.py의 관절을 쓴다. 검은 원피스(039)는 cape3.py가 그린다.
서 있는 여섯 칸(wear/<이름>.png)과 동작 24칸을 다른 옷과 같은 규격으로 저장하므로 그 뒤는 wear3.py, export3.py가 똑같이 바꾼다.
"""
import json,sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation,distance_transform_edt as E,gaussian_filter,label
import motion3 as M
import tee3,tween3 as T
from sheets3 import ROOT,ORDER
BASE=ROOT/'art/player/base3';BOOK=BASE/'wear.json';BOOTS='040-black-ankle-boots';LINE=7
yy,xx=np.mgrid[:512,:512].astype(float)
# 가죽의 밝기 단계: 선, 그늘, 바탕, 밝은 면, 광
LEATHER=[(0,(11,9,14)),(.3,(27,24,33)),(.55,(45,42,53)),(.8,(92,88,106)),(1,(206,204,218))]
def tone(ramp,t):k=[a for a,_ in ramp];return np.stack([np.interp(t,k,[c[i] for _,c in ramp]) for i in range(3)],-1)
ease=lambda v:(lambda k:k*k*(3-2*k))(np.clip(v,0,1))
def cells(path):return M.cells(path)
def sheet(cs):return Image.fromarray(np.concatenate([np.concatenate(cs[k:k+3],1) for k in(0,3)]).clip(0,255).round().astype('uint8'))
def between(name,a,b,u):
    """두 자세 사이의 장면 하나: (그림, 옷인 곳). 부츠를 비틀어 옮기면 끝이 뜯기므로 옮긴 관절 위에 그 자리에서 다시 그린다"""
    l=T.compose(None,a,b,u);J=T.joints(a,b,u);o=T.KEYS[l].astype(float);side=T.view(a)=='side';on=np.zeros(l.shape,bool)
    for k in 'rl':
        key=T.source(a,b,u,k);p=T.near(T.limbs(key)[k],T.warp(T.JOINT_(key),J,{k:1}))
        if p.any():on|=boot(o,p,J[k],side and k=='r',not side)
    return o.clip(0,255).round().astype('uint8'),on
# ── 부츠 ─────────────────────────────────────────────────
STAND={'front':T.JOINT['stand',0],'back':dict(l=[(198,325),(195,375),(200,430),(178,462)],r=[(314,325),(317,375),(312,430),(334,462)]),'front-right':T.STILL,'right':dict(l=[(218,330),(218,390),(214,450),(290,460)],r=[(262,330),(268,390),(270,450),(356,460)])}
def boot(o,limb,J,far_=False,front=False):
    """발 하나에 부츠를 신긴다. J는 엉덩이, 무릎, 발목, 발끝"""
    knee,ankle,toe=(np.array(J[k],float) for k in(1,2,3));d=ankle-knee;s=((xx-knee[0])*d[0]+(yy-knee[1])*d[1])/(d@d);foot=toe-ankle;foot[1]*=1-ease((toe[1]-440)/12)*ease((ankle[1]-428)/12);L=np.hypot(*foot);f=foot/L;n=np.array([-f[1],f[0]]);n=n if n@d>0 else -n
    if front:w=ease((toe[1]-412)/24);n=w*np.array([0.,1.])+(1-w)*d/np.hypot(*d);n/=np.hypot(*n);f=np.array([n[1],-n[0]]);f=f if f@foot>0 else -f;L=abs(foot@f)                          # 앞을 보는 발은 바닥이 다리와 직각이다
    along=(xx-ankle[0])*f[0]+(yy-ankle[1])*f[1];deep=(xx-ankle[0])*n[0]+(yy-ankle[1])*n[1];D=np.hypot(*d);top=1-(40 if front else 58)/D;part=limb&((s>top)|(along>8)&(T.far(ankle,toe)<34));z,_=label(part);q=np.bincount(z.ravel());q[0]=0
    if q.max()<200:return np.zeros(xx.shape,bool)
    part=z==q.argmax();low=np.percentile(deep[part],99);m=binary_dilation(part,tee3.disk(5))|(binary_dilation(part,tee3.disk(8))&(deep>low-18)&(along>-60));m&=(s>top-6/D)|(along>8);m=gaussian_filter(m.astype(float),2.2)>.5
    e=E(m);sole=m&(deep>low-14);welt=m&(abs(deep-low+16.2)<2.1);up=(along/L).clip(-1,1.4);side=((xx-ankle[0])*(-d[1])+(yy-ankle[1])*d[0])/np.hypot(*d)/26
    t=.52-.16*ease((side*np.sign(f[0] or 1)*-1-.1)/.9)+.07*ease((e-9)/12);shine=np.exp(-(((along-L*.62)/12)**2+((deep-low+39)/6)**2))+.72*np.exp(-(((along-L*.98)/6)**2+((deep-low+31)/4.5)**2));t=t+.66*shine;t=t+.16*np.exp(-((deep-low+23)/3.)**2)*(along>0);t=t+.40*np.exp(-(((side*np.sign(f[0] or 1)-.12)/.18)**2))*ease((s-top-.16)/.12)*ease((1.05-s)/.2)       # 앞코와 목의 광택
    t=np.where(sole,.34+.16*ease((along+10)/60)-.10*(((along+400)%11)<3.6)*(deep>low-8),t);t=np.where(welt,.80,t);cuff=m&~sole&(abs((s-top)*D-11)<1.6)&(deep<low-30);t=np.where(cuff,.16,t);t=t*(.86 if far_ else 1);t=np.where(e<=LINE,0,t);t=np.where(m&(abs(deep-low+19.8)<1.7),.05,t);o[m]=tone(LEATHER,t.clip(0,1))[m];return m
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
MAKE={BOOTS:(boots,dict(part='신발',slot='shoes',id='costume-040',draw='gown3',dark=True))}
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
    for n in names:wear3.main(n)
    print(export3.main(*names))
    if BOOTS in names:export3.save((export3.OUT/BOOTS/'icon.webp',boot_icon()))
    export3.listing()
if __name__=='__main__':
    look(sys.argv[2],sys.argv[3:]) if sys.argv[1:2]==['--look'] else main(*sys.argv[1:])
