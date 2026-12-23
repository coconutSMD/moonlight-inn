"""움직인 큰 그림을 장면마다 256칸 도트로 새로 찍는다: python tools/hd-wear/pixel.py [s-폴더[/그림 이름] ...]

받는 곳은 art/player/hd2/render/(매끈한 큰 그림), 저장하는 곳은 dev/img/keeper-hd/(게임이 쓰는 도트)다.
완성된 도트를 돌리거나 늘리지 않으므로 깨지지 않는다. 옷마다 정해 둔 색만 쓰고, 반투명한 칸은 없다.
몸은 예전 맨몸 그림(art/player/hd/000-body)과 같은 색을 써서 어느 옷과 입어도 같은 캐릭터로 보인다.
"""
import sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.cluster.vq import kmeans2
from scipy.ndimage import label
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'art/player/hd2/render';OUT=ROOT/'dev/img/keeper-hd'
N=256;F=4                                                                         # 한 칸의 도트 수, 도트 하나를 살피는 촘촘함
# 옷마다 쓰는 색 수, 테두리 색, 지울 얼룩의 크기(이보다 작은 점은 둘레 색으로)
KIND={'s-body':dict(ink=None,small=9),'s-012-wide-denim':dict(n=7,ink=(20,28,66),small=3),
      's-025-plum-knit':dict(n=11,ink=(74,28,46),small=3),'s-024-black-bob':dict(n=7,ink=(16,14,30),small=5)}
W=np.array([.55,.9,.4])                                                            # 눈에 보이는 차이에 맞춘 거리
def load(p):return Image.open(p).convert('RGBA')
def solid(ims):return np.concatenate([(lambda a:a[a[:,3]>240][:,:3])(np.asarray(i).reshape(-1,4)) for i in ims]).astype(float)
def palette(name,broom=False):
    """앞·옆·뒤 그림에서 색을 고른다. 모든 자세와 동작이 이 색만 쓴다"""
    if name=='s-body':
        q=np.unique(solid([load(ROOT/f"art/player/hd/000-body/{'walk' if broom else 'standing'}.png")]),axis=0);return q[np.argsort(q.sum(1))]
    q=solid([load(SRC/name/f'stand-{v}.webp') for v in('front','right','back')]);q=q[np.random.default_rng(1).permutation(len(q))[:9000]]
    c,_=kmeans2(q*W,KIND[name]['n'],seed=4,minit='++');c=c/W;c=c[np.argsort(c.sum(1))]
    m=c.mean(0);c=(c-m)*1.12+m*1.04                                                # 단계 사이를 또렷하게
    if name=='s-024-black-bob':c=c+np.linspace(0,1,len(c))[:,None]**1.2*np.array([10,14,30])
    return c.clip(0,255).round()
JC=('...X..XX.','...X.X..X','...X.X...','...X.X...','X..X.X..X','.XX...XX.')
def letter(c,x,y,P):
    """가슴 글자는 칸이 작아 뭉개지므로 도트 글자로 다시 찍는다. 바탕은 바로 아래 골지를 옮겨 쓴다"""
    a=np.asarray(c).copy();h,w=len(JC),len(JC[0]);x-=w//2;y-=h//2;box=a[y-3:y+h+3,x-3:x+w+3];box[:]=a[y+9:y+h+15,x-3:x+w+3]
    ink=P[((P-(140,45,75))**2).sum(1).argmin()]
    for i,row in enumerate(JC):
        for j,v in enumerate(row):
            if v=='X':a[y+i,x+j,:3]=ink
    return Image.fromarray(a)
def nape(c):
    """턱과 어깨 사이로 배경이 비치지 않게 뒷머리의 목 언저리를 두 칸 내린다"""
    a=np.asarray(c).copy();ys,xs=np.nonzero(a[...,3])
    if len(xs):
        m=(xs.min()+xs.max())//2
        for x in range(m-30,m+31):
            on=np.nonzero(a[:,x,3])[0]
            if len(on):a[on[-1]:on[-1]+3,x]=a[on[-1],x]
    return Image.fromarray(a)
def dots(im,name,P):
    """그림 한 칸을 도트로. 칸마다 가장 많이 나온 색을 고르고 테두리는 한 칸 선으로 긋는다"""
    o=np.zeros((N,N,4),'uint8');box=im.getchannel('A').getbbox()
    if not box:return Image.fromarray(o)
    s=im.width/N;x0,y0=(max(0,int(v/s)-2) for v in box[:2]);x1,y1=(min(N,int(v/s)+3) for v in box[2:]);w,h=x1-x0,y1-y0
    a=np.asarray(im.resize((w*F,h*F),Image.LANCZOS,box=(x0*s,y0*s,x1*s,y1*s))).astype(float);al=a[...,3]/255;K=len(P);kind=KIND[name]
    use=P if kind['ink'] else P[1:]                                                # 몸의 가장 어두운 색은 테두리에만 쓴다
    idx=((a[...,:3]*W)[...,None,:]-use*W);idx=(idx**2).sum(-1).argmin(-1)+(K-len(use))
    hit=np.stack([((idx==j)*al).reshape(h,F,w,F).sum((1,3)) for j in range(K)],-1)
    if name!='s-body':hit*=1+.30*(np.arange(K)==K-1)+.18*(np.arange(K)==K-2)       # 가는 윤기가 묻히지 않게
    if name=='s-025-plum-knit':                                                    # 가슴 글자와 솔기가 묻히지 않게
        plum=P[:,0]-P[:,1]>45;near=hit[...,~plum].sum(-1)>F*F*.35;hit=np.where(plum&near[...,None],hit*2.1,hit)
    on=al.reshape(h,F,w,F).mean((1,3))>.5;j=hit.argmax(-1)
    for _ in range(2):                                                             # 작은 얼룩은 둘레에서 가장 많은 색으로
        bad=np.zeros((h,w),bool)
        for q in range(K):l,_n=label((j==q)&on,np.ones((3,3)));c=np.bincount(l.ravel());c[0]=99;bad|=c[l]<kind['small']
        p=np.pad(j,1,mode='edge');ok=np.pad(on&~bad,1);cnt=np.zeros((h,w,K))
        for dy in(-1,0,1):
            for dx in(-1,0,1):
                if dx or dy:cnt+=(p[1+dy:h+1+dy,1+dx:w+1+dx][...,None]==np.arange(K))*ok[1+dy:h+1+dy,1+dx:w+1+dx][...,None]
        j=np.where(bad&(cnt.sum(-1)>0),cnt.argmax(-1),j)
    l,_n=label(on,np.ones((3,3)));c=np.bincount(l.ravel());on&=c[l]>7                # 떨어져 나온 부스러기
    p=np.pad(on,1);near=p[1:-1,:-2].astype(int)+p[1:-1,2:]+p[:-2,1:-1]+p[2:,1:-1];on&=near>1            # 윤곽에서 한 칸만 튀어나온 점
    p=np.pad(on,1);near=p[1:-1,:-2].astype(int)+p[1:-1,2:]+p[:-2,1:-1]+p[2:,1:-1];fill=~on&(near>3);on|=fill
    p=np.pad(on,1);edge=on&~(p[1:-1,:-2]&p[1:-1,2:]&p[:-2,1:-1]&p[2:,1:-1])
    r=np.zeros((h,w,4),'uint8');r[...,:3]=P[j];r[...,3]=on*255;r[edge,:3]=kind['ink'] or P[0];r[~on]=0;o[y0:y1,x0:x1]=r;return Image.fromarray(o)
LETTER={('s-025-plum-knit','stand-front'):(136,181),('s-025-plum-knit','stand-front-right'):(136,180),('s-025-plum-knit','stand-front-left'):(119,180)}
def one(job):
    f,name,P,box=job
    with Image.open(f) as im:im=im.convert('RGBA')
    o=[dots(im.crop(b),name,P) for b in box];at=LETTER.get((name,f.stem))
    if at:o=[letter(c,*at,P) for c in o]
    return [nape(c) for c in o] if f.stem in('behind-front','behind-dance','behind-follow') else o
def main(names):
    jobs=[];pages=[]
    for name in names:
        name,_,only=name.partition('/')
        P=palette(name);PB=palette(name,True) if name=='s-body' else P;(OUT/name).mkdir(parents=True,exist_ok=True)
        for f in sorted((SRC/name).glob('*.webp')):
            if f.stem=='icon' or only and not f.stem.startswith(only):continue
            w,h=Image.open(f).size;cell=w if w==h else 384;cols,rows=w//cell,h//cell;pages.append((name,f.stem,cols,rows))
            for y in range(rows):jobs.append((f,name,PB if f.stem in('walk','sweep-start') else P,[(x*cell,y*cell,x*cell+cell,y*cell+cell) for x in range(cols)]))
    with Pool(4) as pool:done=iter(pool.map(one,jobs,2))
    for name,stem,cols,rows in pages:
        o=Image.new('RGBA',(cols*N,rows*N))
        for y in range(rows):
            for x,c in enumerate(next(done)):o.paste(c,(x*N,y*N))
        o.save(OUT/name/f'{stem}.webp',lossless=True,quality=100,method=6,exact=True)
        if stem=='stand-front' and name!='s-body':o.crop(o.getbbox()).save(OUT/name/'icon.webp',lossless=True,exact=True)
if __name__=='__main__':main(sys.argv[1:] or list(KIND))
