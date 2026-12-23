"""움직인 큰 그림을 장면마다 192칸 도트로 새로 찍는다(시안): python tools/hd-wear/pixel.py <출력 폴더>

완성된 도트를 돌리거나 늘리지 않으므로 깨지지 않는다. 옷마다 색을 정해 두고 모든 장면에서 같은 색만 쓴다. 아직 게임에는 연결하지 않았다."""
import sys,numpy as np
from PIL import Image
from scipy.cluster.vq import kmeans2
from scipy.ndimage import label
S=sys.argv[1].rstrip('/')+'/';B='dev/img/keeper-hd/s-'
op=lambda p:Image.open(B+p+'.webp').convert('RGBA')
H='024-black-bob/'
LAY=[('hairb',H+'behind-','hair'),('body','body/','body'),('denim','012-wide-denim/','denim'),('knit','025-plum-knit/','knit'),('hair',H,'hair')]
NC=dict(hair=7,body=5,denim=6,knit=11)
W=np.array([.55,.9,.4])
def lin(rgb):return np.asarray(rgb,float)*W                                  # 눈에 보이는 차이에 맞춘 거리
PAL={}
for k,src in(('hair',H),('body','body/'),('denim','012-wide-denim/'),('knit','025-plum-knit/')):
    q=[]
    for v in('front','right','back'):
        a=np.asarray(op(src+'stand-'+v)).reshape(-1,4);q.append(a[a[:,3]>240][:,:3])
    q=np.concatenate(q).astype(float);r=np.random.default_rng(1);q=q[r.permutation(len(q))[:9000]]
    c,_=kmeans2(lin(q),NC[k],seed=4,minit='++');c=c/W;c=c[np.argsort(c.sum(1))]
    m=c.mean(0);c=np.clip((c-m)*1.12+m*1.04,0,255)                             # 단계 사이를 또렷하게
    if k=='hair':c=c+np.linspace(0,1,len(c))[:,None]**1.2*np.array([10,14,30])
    if k=='body':c=c*np.linspace(1,1.1,len(c))[:,None]
    PAL[k]=c.clip(0,255).round()
INK=dict(hair=(16,14,30),body=(38,28,38),denim=(20,28,66),knit=(74,28,46))
def dots(im,k,n):
    """그림 한 겹을 n칸 도트로. 칸마다 가장 많이 나온 색을 고르고 테두리는 한 칸 선으로 긋는다"""
    s=im.width;f=6;a=np.asarray(im.resize((n*f,n*f),Image.LANCZOS)).astype(float);al=a[...,3]/255;P=PAL[k]
    d=((lin(a[...,:3])[...,None,:]-lin(P))**2).sum(-1);idx=d.argmin(-1)
    hit=np.stack([((idx==j)*al).reshape(n,f,n,f).sum((1,3)) for j in range(len(P))],-1)
    lum=P.sum(1);hit*=1+.30*(lum==lum.max())+.18*(np.arange(len(P))==len(P)-2)              # 가는 윤기가 묻히지 않게
    if k=='knit':                                                              # 가슴 글자와 솔기
        plum=(P[:,0]-P[:,1]>45);near=hit[...,~plum].sum(-1)>f*f*.35;hit=np.where(plum[None,None]&near[...,None],hit*2.1,hit)
    on=al.reshape(n,f,n,f).mean((1,3))>.5;j=hit.argmax(-1)
    small=dict(hair=5,body=9,denim=4,knit=3).get(k,3)
    for _ in range(2):                                                          # 작은 얼룩은 둘레에서 가장 많은 색으로
        bad=np.zeros((n,n),bool)
        for q in range(len(P)):
            l,m=label((j==q)&on,np.ones((3,3)));c=np.bincount(l.ravel());c[0]=99;bad|=c[l]<small
        p=np.pad(j,1,mode='edge');po=np.pad(on&~bad,1);cnt=np.zeros((n,n,len(P)))
        for dy in(-1,0,1):
            for dx in(-1,0,1):
                if dx or dy:
                    a_=p[1+dy:n+1+dy,1+dx:n+1+dx];b_=po[1+dy:n+1+dy,1+dx:n+1+dx];cnt+=(a_[...,None]==np.arange(len(P)))*b_[...,None]
        j=np.where(bad&(cnt.sum(-1)>0),cnt.argmax(-1),j)
    l,m=label(on);c=np.bincount(l.ravel());on&=c[l]>5
    o=np.zeros((n,n,4),'uint8');o[...,:3]=P[j];o[...,3]=on*255
    p=np.pad(on,1);e=on&~(p[1:-1,:-2]&p[1:-1,2:]&p[:-2,1:-1]&p[2:,1:-1]);o[e,:3]=INK[k];return Image.fromarray(o)
def crop(sheet,i,col):w=384;return sheet.crop((i%col*w,i//col*w,i%col*w+w,i//col*w+w))
def frame(parts,n):
    o=Image.new('RGBA',(n,n))
    for im,k in parts:o.alpha_composite(dots(im,k,n))
    return o
def auto(k,ims,nc):
    q=np.concatenate([(lambda a:a[a[:,3]>240][:,:3])(np.asarray(i).reshape(-1,4)) for i in ims]).astype(float);q=q[np.random.default_rng(1).permutation(len(q))[:9000]];c,_=kmeans2(lin(q),nc,seed=4,minit='++');c=c/W;PAL[k]=c[np.argsort(c.sum(1))].round();INK[k]=tuple((PAL[k][0]*.6).astype(int))
if __name__=='__main__':
    import os
    from multiprocessing import Pool
    BG=(226,216,192,255);N=192
    fp=lambda i:i//6*12+11 if i<24 else (i-24)//12*12+max(0,10-(i-24)%12) if i<60 else 0
    sh={s:[(op((H+'behind-') +s),'hair'),(op('body/dance'),'body'),(op('012-wide-denim/'+s),'denim'),(op('025-plum-knit/'+s),'knit'),(op(H+s),'hair')] for s in('dance','follow')}
    seq=[]
    for m in range(4):seq+=[('dance',0)]*3+[('dance',m*12+i) for i in range(1,12,2)]+[('follow',m*6+i) for i in range(0,6)]+[('follow',m*6+5)]*3+([('follow',24+m*12+i) for i in range(0,12,2)] if m<3 else [('dance',48+i) for i in range(0,12,2)])+[('follow',60+m*6+i) for i in range(0,6,2)]
    def go(q):s,i=q;return frame([(crop(im,fp(i) if s=='follow' and a==1 else i,12),k) for a,(im,k) in enumerate(sh[s])],N)
    with Pool(4) as p:fr=p.map(go,seq,4)
    out=[]
    for f in fr:b=Image.new('RGBA',(N,N),BG);b.alpha_composite(f);out.append(b.crop((16,8,180,188)).resize((164*4,180*4),0).convert('RGB'))
    q=out[12].quantize(120);g=[f.quantize(palette=q,dither=0) for f in out];g[0].save(S+'도트-춤.gif',save_all=True,append_images=g[1:],duration=70,loop=0)
    o=Image.new('RGB',(5*656,3*720));big=[]
    for c,v in enumerate(('front','front-right','right','back-right','back')):
        parts=[(op(p),k) for p,k in((H+'behind-'+v,'hair'),('body/stand-'+v,'body'),('012-wide-denim/stand-'+v,'denim'),('025-plum-knit/stand-'+v,'knit'),(H+'stand-'+v,'hair')) if os.path.exists(B+p+'.webp')]
        b=Image.new('RGBA',(N,N),BG);b.alpha_composite(frame(parts,N));o.paste(b.crop((16,8,180,188)).resize((656,720),0).convert('RGB'),(c*656,0));o.paste(out[(9,29,51,60,75)[c]],(c*656,720))
    B0='dev/img/keeper-hd/';old=lambda n,v:Image.open(B0+n+'/stand-'+v+'.webp').convert('RGBA')
    for c,(v,L) in enumerate((('front',['005-sky-stripe-shirt','014-washed-denim']),('front-right',['009-cocoa-sky-stripe-knit','016-black-cargo']),('front',['011-cream-cat-sweatshirt','003-olive-skirt']),('back-right',['008-brown-plaid-off-shoulder','015-ice-stripe','022-beige-fur']),('front',['006-white-puff-blouse','013-burgundy-curved']))):
        L=sorted(L,key=lambda n:n[:3]in('005','009','011','008','006','022'));parts=[(op(H+'behind-'+v),'hair')] if v[:5]=='front' else [];parts.append((old('000-body',v),'body'))
        for n in L:im=old(n,v);auto(n,[old(n,q) for q in('front','back')],9);parts.append((im,n))
        parts.append((op(H+'stand-'+v),'hair'));b=Image.new('RGBA',(N,N),BG)
        b.alpha_composite(frame(parts,N));o.paste(b.crop((16,8,180,188)).resize((656,720),0).convert('RGB'),(c*656,1440))
    o.save(S+'도트-시안.png')
