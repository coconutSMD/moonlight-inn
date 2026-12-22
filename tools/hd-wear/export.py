"""고화질 옷 원본 시트를 다시 그린다: python tools/hd-wear/export.py [출력 폴더]

동작을 하나라도 바꾸면 모든 옷을 함께 다시 뽑아야 관절이 맞는다. 그다음 prep-art.py --dev-costumes art, prep-assets.py를 돌린다."""
import sys,numpy as np
from multiprocessing import Pool
from pathlib import Path
from PIL import Image
import closet as C
G=dict(standing=(['standing'],4),walk=(['walk'],6),dance=(['dance1','dance2','dance3','dance4','recover'],12));G['sweep-start']=(['sweep-start'],6)
def sheet(fr,cols):
  s=Image.new('RGBA',(256*cols,256*-(-len(fr)//cols)))
  for i,f in enumerate(fr):s.paste(f,(i%cols*256,i//cols*256))
  return s
def peach(im,own=None):
  """숯색 몸을 살구색으로 칠한다. own이 거짓인 곳(빗자루)은 그대로 둔다."""
  tone=[(0,(58,30,26)),(38,(150,82,62)),(48,(214,124,92)),(60,(238,156,117)),(70,(248,181,141)),(84,(252,196,156)),(110,(255,214,176)),(255,(255,240,214))]
  a=np.array(im);m=a[...,3]>0
  if own is not None:m&=own
  lum=a[...,:3].astype(float)@np.array([.3,.5,.2]);xs=[t[0] for t in tone]
  for ch in range(3):a[...,ch][m]=np.interp(lum,xs,[t[1][ch] for t in tone])[m].round()
  return Image.fromarray(a)
def body(paint):
  R={}
  for g,(ks,cols) in G.items():
    fr=[]
    for k in ks:
      for L,f,view,Z in C.clip(k):
        if not paint:fr.append(Z.copy());continue
        own=np.full((256,256),-1)
        for i,p in enumerate(f['order']):own[L[p][...,3]>0]=i
        fr.append(peach(Z,own!=f['order'].index('broom') if 'broom' in f['order'] else None))
    R[g]=sheet(fr,cols)
  return R
def one(n):
  if n=='000-body':R=body(0)
  elif n=='004-peach-paint':R=body(1)
  elif n=='025-plum-knit':
    B=body(0);R={}
    for g in G:
      a=np.array(Image.open(PL/f'{g}.png').convert('RGBA'));b=np.array(B[g]);lost=(a[...,3]==0)&(b[...,3]>0);same=(a==b).all(-1);a[same]=0;R[g]=Image.fromarray(a);print(n,g,'덮지 못한 맨몸',lost.sum())
  else:
    gs={'010-apple-book':('standing','walk','sweep-start'),'coach-band':('standing','dance')}.get(n,G)
    R={g:sheet([C.draw(n,k,i) for k in G[g][0] for i in range(len(C.clip(k)))],G[g][1]) for g in gs}
  o=OUT/n;o.mkdir(parents=True,exist_ok=True)
  for g,i in R.items():i.save(o/f'{g}.png')
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else C.ART/'hd'
PL=C.ART/'hd/025-plum-knit/source'
if __name__=='__main__':
  with Pool(4) as p:p.map(one,['000-body','004-peach-paint','025-plum-knit',*C.I],chunksize=1)
