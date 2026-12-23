"""새 머리의 머리카락 그림(art/player/base3/wear/<이름>.png)을 256칸 도트로 바꾼다: python tools/hd-wear/hair3.py [이름…]

그림은 고치지 않는다. 머리카락만 떼어 도트마다 색을 모으고, 정해진 수의 색으로 맞춘다.
윗줄 앞머리 겹(앞, 오른쪽 비스듬한 앞, 오른쪽 옆), 아랫줄 뒷머리 겹(오른쪽 옆, 오른쪽 비스듬한 뒤, 뒤).
그림 10px이 몸의 한 칸이고 머리 가운데가 칸 안 x=256, 턱끝이 y=448이다. 옆모습은 두 겹을 이어 hair 한 장으로 만든다.
입히는 순서: behind(앞쪽 세 방향에서 목 뒤로 보이는 머리) → 몸과 옷 → 표정 → hair.
"""
import sys
import numpy as np
from PIL import Image
from scipy.cluster.vq import kmeans2
from scipy.ndimage import binary_erosion,label
from body3 import K as DOT,OY
from sheets3 import ROOT,HG,HY
N=256;Q=6;KIND={'024-black-bob':10}                                                       # 색 수
AT={'front':128,'back':128,'front-right':113.5,'back-right':113.5,'right':112.25}         # 머리 가운데가 놓이는 도트
CELL=[('front','front'),('front','front-right'),('front','right'),('back','right'),('back','back-right'),('back','back')]
def split(a):
    """머리카락만 남긴다. 분홍 배경, 초록 마네킹, 둘이 비친 자리는 뺀다"""
    r,g,b=(a[...,i].astype(int) for i in range(3));m=(np.minimum(r,b)-g<46+.22*g)&~(g>np.minimum(r,b)+4)
    z,_=label(m);c=np.bincount(z.ravel());c[0]=0;return m&(c[z]>400)
def dots(a,at):
    m=split(a);j=(np.arange(N*Q)+.5)/Q;x=np.floor((j-at)/DOT*HG+256).astype(int);y=np.floor((j-OY)/DOT*HG+HY).astype(int);u=(x>=0)&(x<512);v=(y>=0)&(y<500)
    core=binary_erosion(m,iterations=2);M=np.zeros((N*Q,N*Q));E=M.copy();E[np.ix_(v,u)]=core[np.ix_(y[v],x[u])];C=np.zeros((N*Q,N*Q,3));M[np.ix_(v,u)]=m[np.ix_(y[v],x[u])];C[np.ix_(v,u)]=a[np.ix_(y[v],x[u])]
    f=lambda e:e.reshape(N,Q,N,Q,-1).sum((1,3));n=f(M)[...,0];e=f(E)[...,0];c=np.where((e>2)[...,None],f(C*E[...,None])/np.maximum(e,1)[...,None],f(C*M[...,None])/np.maximum(n,1)[...,None])          # 배경색이 섞인 가장자리는 색에 넣지 않는다
    on=n>Q*Q/2
    for _ in range(2):p=np.pad(on,1);on&=(p[:-2,1:-1]*1+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])>1
    return c,on
def main(name):
    im=np.asarray(Image.open(ROOT/f'art/player/base3/wear/{name}.png').convert('RGB'));f={k:dots(im[i//3*512:i//3*512+512,i%3*512:i%3*512+512],AT[k[1]]) for i,k in enumerate(CELL)}
    q=np.concatenate([c[on] for c,on in f.values()]);P,_=kmeans2(q,KIND[name],seed=4,minit='++');P=P[np.argsort(P.sum(1))].clip(0,255).round()
    def put(c,on,down=0):
        i=((c[...,None,:]-P)**2).sum(-1).argmin(-1);o=np.zeros((N,N,4),'uint8');o[on,:3]=P[np.maximum(i-down,0)][on];o[on,3]=255;return o
    side=put(*f['back','right'])
    for y in np.nonzero(side[...,3].any(1))[0]:e=np.nonzero(side[y,:,3])[0][-1];side[y,e:e+4]=side[y,e-1]      # 두 겹 사이의 한두 도트 틈을 잇는다
    fr=put(*f['front','right']);reach=np.maximum.accumulate(fr[...,3][:,::-1],1)[:,::-1]>0;side[~reach&(np.arange(N)>AT['right'])]=0;side[fr[...,3]>0]=fr[fr[...,3]>0]
    o={'hair-front':put(*f['front','front']),'hair-front-right':put(*f['front','front-right']),'hair-right':side,'hair-back-right':put(*f['back','back-right']),'hair-back':put(*f['back','back']),
       'behind-front':put(*f['back','back'],3)[:,::-1],'behind-front-right':put(*f['back','back-right'],3)}
    for n in list(o):
        if 'right' in n:o[n.replace('right','left')]=o[n][:,::-1]
    d=ROOT/f'art/player/base3/dots/{name}';d.mkdir(parents=True,exist_ok=True)
    for n,a in o.items():Image.fromarray(np.ascontiguousarray(a)).save(d/f'{n}.webp',lossless=True,exact=True)
if __name__=='__main__':
    for n in sys.argv[1:] or KIND:main(n)      # 두 겹으로 받은 첫 단발만. 새 머리는 kit3.py가 바꾼다
