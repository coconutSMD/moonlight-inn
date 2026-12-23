"""새 머리의 머리카락 그림(art/player/base3/wear/<이름>.png)을 512칸 도트로 바꾼다: python tools/hd-wear/hair3.py [이름…]

그림은 고치지 않는다. 머리카락만 떼어 도트마다 색을 모으고, 정해진 수의 색으로 맞춘다(wear3.soften).
윗줄 앞머리 겹(앞, 오른쪽 비스듬한 앞, 오른쪽 옆), 아랫줄 뒷머리 겹(오른쪽 옆, 오른쪽 비스듬한 뒤, 뒤).
그림 10px이 몸의 한 칸이고 머리 가운데가 칸 안 x=256, 턱끝이 y=448이다. 옆모습은 두 겹을 이어 hair 한 장으로 만든다.
입히는 순서: behind(앞쪽 세 방향에서 목 뒤로 보이는 머리) → 몸과 옷 → 표정 → hair.
"""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import label
from body3 import K as DOT,OY,R
from sheets3 import ROOT,HG,HY
from wear3 import J,N,palette,snap,soften,whole
KIND={'024-black-bob':40}                                                                 # 색 수
AT={'front':128*R,'back':128*R,'front-right':113.5*R,'back-right':113.5*R,'right':112.25*R}      # 머리 가운데가 놓이는 도트
CELL=[('front','front'),('front','front-right'),('front','right'),('back','right'),('back','back-right'),('back','back')]
def split(a):
    """머리카락만 남긴다. 분홍 배경, 초록 마네킹, 둘이 비친 자리는 뺀다"""
    r,g,b=(a[...,i].astype(int) for i in range(3));m=(np.minimum(r,b)-g<46+.22*g)&~(g>np.minimum(r,b)+4)
    z,_=label(m);c=np.bincount(z.ravel());c[0]=0;return m&(c[z]>400)
def dots(a,at,g=HG,hy=HY,m=None):
    """머리 쪽 그림 한 칸을 도트로. 한 단위가 g픽셀이고 턱끝이 hy다"""
    m=split(a) if m is None else m;c,on=soften(a,m,np.floor((J-at)/DOT*g+256).astype(int),np.floor((J-OY)/DOT*g+hy).astype(int));return c,whole(on)
def main(name):
    im=np.asarray(Image.open(ROOT/f'art/player/base3/wear/{name}.png').convert('RGB'));f={k:dots(im[i//3*512:i//3*512+512,i%3*512:i%3*512+512],AT[k[1]]) for i,k in enumerate(CELL)};P=palette([c[on] for c,on in f.values()],KIND[name])
    def put(c,on,shade=1):return snap(c*shade,on,P)
    side=put(*f['back','right'])
    for y in np.nonzero(side[...,3].any(1))[0]:e=np.nonzero(side[y,:,3])[0][-1];side[y,e:e+4*R]=side[y,e-R]      # 두 겹 사이의 몇 도트 틈을 잇는다
    fr=put(*f['front','right']);reach=np.maximum.accumulate(fr[...,3][:,::-1],1)[:,::-1]>0;side[~reach&(np.arange(N)>AT['right'])]=0;side[fr[...,3]>0]=fr[fr[...,3]>0]
    o={'hair-front':put(*f['front','front']),'hair-front-right':put(*f['front','front-right']),'hair-right':side,'hair-back-right':put(*f['back','back-right']),'hair-back':put(*f['back','back']),
       'behind-front':put(*f['back','back'],.72)[:,::-1],'behind-front-right':put(*f['back','back-right'],.72)}
    for n in list(o):
        if 'right' in n:o[n.replace('right','left')]=o[n][:,::-1]
    d=ROOT/f'art/player/base3/dots/{name}';d.mkdir(parents=True,exist_ok=True)
    for n,a in o.items():Image.fromarray(np.ascontiguousarray(a)).save(d/f'{n}.webp',lossless=True,exact=True)
if __name__=='__main__':
    for n in sys.argv[1:] or KIND:main(n)      # 두 겹으로 받은 첫 단발만. 새 머리는 kit3.py가 바꾼다
