"""받은 옷 그림으로 게임에 쓸 시트를 만든다: python tools/hd-wear/painted.py <옷 폴더> [출력 폴더]

몸은 s-body, 옷은 s-<옷 폴더> 이름으로 저장한다. 옷장 아이콘은 앞모습에서 옷만 오려 만든다. 8방향은 한 칸 512px, 걷기·쓸기·춤은 384px.
"""
import copy
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageFilter

import motion as T
from motion import KEYS, M, lerp, shift, track

COLS={'walk':6,'sweep-start':6,'dance':12}
WIDE={'025-plum-knit':5}                                                 # 바지 위에 내어 입는 상의: 밑단을 넓히는 칸 수
def jobs():
    K=KEYS;S=K[0];I=K[6];out=[];d=lambda p:shift(p,4,.03)
    for n,k in(('front',0),('front-right',6),('right',1),('back-right',2),('back',3)):out.append(('stand-'+n,0,K[k],k,None))
    rig=lambda c,i:M.rigged(c,i)
    for i in range(24):
        out.append(('walk',i,rig('walk',i),12+(i+3)//6%4,('walk',i)))
        out.append(('sweep-start',i,rig('sweep-start',i),(16,17,18),('sweep-start',i)))
    n=0
    def row(ps,ks):
        nonlocal n
        for i,p in enumerate(ps):out.append(('dance',n,p,ks(i) if callable(ks) else ks,None));n+=1
    ends=lambda m:[p for p in track(m,11)]+[m[-1][1]]
    for k in(19,20,21):row(ends([(0,S),(.1,d(S)),(.5,shift(K[k],-2.5,-.015)),(.75,shift(K[k],1.2,.01)),(1,K[k])]),(0,k))
    row(ends([(0,S),(.12,d(S)),(.38,shift(K[22],-3)),(.6,K[22]),(.8,shift(K[23],4,.05)),(1,K[23])]),lambda i:(0,22) if i<7 else 23)
    row(ends([(0,K[23]),(.5,d(S)),(1,S)]),(23,0))
    # 전투: 공격 12장(5번째가 치는 순간), 피격 8장
    A=lambda t:M.limbs(M.sample(M.CL['attack'],t))
    for i,(t,k) in enumerate(((.05,6),(.16,(6,7)),(.27,7),(.34,7),(.385,4),(.43,8),(.47,8),(.52,8),(.60,(8,6)),(.70,6),(.82,6),(.92,6))):out.append(('battle',i,A(t),k,None))
    H=K[5]
    for i,p in enumerate((lerp(H,I,.25),H,shift(H,-1),lerp(H,I,.12),lerp(H,I,.7),shift(I,3,.03),shift(I,-1),I)):out.append(('battle',12+i,p,(5,6),None))
    return out
def frames():
    """게임 장면 전체. 바지가 접히지 않도록 다리를 바지 밑그림 자세 가까이에 둔다."""
    import bottoms as B
    out=[]
    for n,i,p,k,b in jobs():
        if n=='battle':continue                                            # 전투는 선 그림을 쓴다. 이 자세는 바지 밑그림 번호에만 남아 있다
        q=KEYS[T.nearest(p,k) if isinstance(k,tuple) else k];d=(p['hip']-p['neck'])-(q['hip']-q['neck']);L=np.hypot(*d);d=d*(np.tanh(L/3)*3/max(L,1e-6)-1)
        p=copy.deepcopy(p);p['hip']=p['hip']+d                              # 허리가 그림보다 많이 기울면 상의가 번진다
        for s in('near','far'):p[s]['hip']=p[s]['hip']+d
        out.append((n,i,B.legs(p,B.KEYS[B.nearest(p)]),k,b))
    return out
def one(j):
    n,i,p,k,b=j;b=T.broom(*b) if b else None;o=[]
    if LOWER:
        import bottoms as B
        q,_,body,_=T.figure(p,k,b);key=B.nearest(p);wear=T.warp(ART[key],B.points(B.KEYS[key]),B.points(p))*(1-T.front(q))
        if b is not None:wear=wear*(1-T.pre(T.arr(b))[...,3:])
    else:body,wear=T.parts(ART,p,k,b,WIDE.get(name,0))
    for a in(body,wear):
        im=Image.fromarray((a*255).clip(0,255).round().astype('uint8'),'RGBa')
        if not n.startswith('stand'):im=im.resize((384,384),Image.LANCZOS)
        o.append(im.convert('RGBA'))
    return n,i,o
def letters(im,box):
    """뒤집은 그림에서 가슴 글자만 바로 읽히게 다시 뒤집는다."""
    x0,y0,x1,y1=box;box=(512-x1,y0,512-x0,y1);part=im.crop(box);w,h=part.size
    e=np.minimum.reduce(np.broadcast_arrays(np.arange(w)[None],np.arange(w)[::-1][None],np.arange(h)[:,None],np.arange(h)[::-1][:,None]))
    m=Image.fromarray((np.clip(e/3,0,1)*255).astype('uint8'));out=im.copy();out.paste(part.transpose(Image.FLIP_LEFT_RIGHT),box[:2],m);return out
if __name__=='__main__':
    name=sys.argv[1];OUT=Path(sys.argv[2]) if len(sys.argv)>2 else M.ART.parents[1]/'dev/img/keeper-hd'
    LOWER=name in('012-wide-denim',)                                        # 하의는 bottoms.py의 24자세로 받은 그림이다
    if LOWER:
        import bottoms
        ART=bottoms.gather(M.ART/'hd2'/name)
    else:ART=T.gather(M.ART/'hd2'/name)
    MARK={'025-plum-knit':(261,351,284,369)}.get(name);sheets={}
    with Pool(4) as pool:
        for n,i,o in pool.imap_unordered(one,frames(),4):
            for who,im in zip(('s-body','s-'+name),o):sheets.setdefault((who,n),{})[i]=im
    for (who,n),fr in sheets.items():
        d=OUT/who;d.mkdir(parents=True,exist_ok=True);c=COLS.get(n,1);w=fr[0].width;page=Image.new('RGBA',(w*c,w*-(-len(fr)//c)))
        for i,im in fr.items():page.paste(im,(i%c*w,i//c*w))
        save=lambda im,f:im.save(d/f,quality=92,alpha_quality=100,method=5)
        save(page,n+'.webp')
        if n.endswith('right'):
            left=page.transpose(Image.FLIP_LEFT_RIGHT)
            if who!='s-body' and n=='stand-front-right' and MARK:left=letters(left,MARK)
            save(left,n.replace('right','left')+'.webp')
    icon=sheets['s-'+name,'stand-front'][0];a=icon.getchannel('A')
    # 소매와 밑단 곁에 남은 가는 선은 몸을 입히면 가려지지만 아이콘에서는 보이므로 뺀다.
    keep=a.filter(ImageFilter.MinFilter(7)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(.7));icon.putalpha(ImageChops.multiply(a,keep))
    icon=icon.crop(icon.getchannel('A').point(lambda v:255*(v>8)).getbbox());icon.thumbnail((224,224),Image.LANCZOS)
    icon.save(OUT/('s-'+name)/'icon.webp',quality=94,alpha_quality=100,method=5)
