"""양궁에서 활을 당기는 24장을 옷마다 그린다: python tools/hd-wear/archer.py [출력 폴더]

다리·몸통은 서 있는 그림의 앞오른쪽, 머리는 오른쪽 그림을 쓰고 두 팔만 새 관절에 맞춰 그린다.
손의 자리(grip·nock)는 dev/index.html의 archerHands와 같은 식이다. 바꾸면 양쪽을 함께 고친다.
그다음 prep-art.py --dev-costumes art, prep-assets.py를 돌린다."""
import sys,numpy as np
from multiprocessing import Pool
from pathlib import Path
from PIL import Image
import closet as C, export as E
from wear import Ctx,X,Y,edge,dil,sh,hx,top,glyph
N=24
INK,DK,MID,LT=(47,24,21),(55,47,57),(69,66,73),(85,78,87)
# 025 플럼 니트는 관절 재단 없이 그린 옷이라 양궁 자세만 같은 색과 모양으로 재단한다.
PLUM,OAT=hx('391f2b 6f3b4f 8c5464 a06979 b8818a 512939'),hx('5b4a52 c9bfc0 ebe5dc f9f2e4 f9f2e4 a99ba3')
def plum(c):
  glyph(c,['.55.555','..5.5..','..5.5..','5.5.5..','.5..555'],0,19,8)
  z=c.inn&(c.o[...,1]==1);c.o[...,1][z&((c.U-c.lo<15-.75*c.t)&(c.t<20))]=2
  z&=(np.round(c.U)%5==0)&(c.t>9)&(c.t<c.hem-6)&(c.o[...,1]==1);c.o[...,1][z]=11
KNIT=C.item(top,dict(neck='slant',ease=3,rib=1,hem=1.5,cuff=5),{'base':OAT,11:hx('5b4a52 bdb1b4 dcd5d1 ebe5dc ebe5dc a99ba3'),2:PLUM,3:PLUM,5:PLUM,6:PLUM,8:PLUM},None,plum)
ease=lambda v:(lambda k:k*k*(3-2*k))(min(1,max(0,v)))
mix=lambda a,b,k:np.array(a,float)+(np.array(b,float)-np.array(a,float))*k
def hands(t):
  up,pull=ease(t/.35),ease((t-.35)/.65)
  grip=mix(mix((156,192),(159,172),up),(173,171),pull);nock=mix((grip[0]-18,grip[1]),(105,171),pull);nock[1]=grip[1]
  return grip,nock,up,pull
def limb(shoulder,elbow,hand,body,sprite,centre):
  """어깨에서 손목까지 굵기가 이어지는 팔과 손. 어깨는 몸통과 이어지도록 테두리를 비운다."""
  def seg(a,b):
    d=b-a;l=d@d or 1;k=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1])/l,0,1);return np.hypot(X-a[0]-k*d[0],Y-a[1]-k*d[1]),k
  d1,k1=seg(shoulder,elbow);d2,k2=seg(elbow,hand);r1,r2=9.4-1.2*k1,8.2-1.4*k2
  m=(d1<r1)|(d2<r2)
  a=np.zeros((256,256,4),np.uint8)
  def put(z,c):a[z]=(*c,255)
  put(m,MID);put(m&~sh(m,-3,-3),DK);put(m&~sh(m,3,3)&~sh(m,0,3),LT)
  joint=np.hypot(X-shoulder[0],Y-shoulder[1])<11;put(joint&m&body,MID)
  e=edge(m);put(e&~(joint&body),INK)
  h=np.zeros((256,256,4),np.uint8);dx,dy=np.round(hand-centre).astype(int);h[:]=np.roll(sprite,(dy,dx),(0,1))
  return a,h
ITEMS={**C.I,'025-plum-knit':KNIT}
CLIP=None
def clip():
  global CLIP
  if CLIP:return CLIP
  L,f,view,_=C.clip('standing')[1];H=C.clip('standing')[2];CLIP=[]
  body=L['body'][...,3]>0
  for i in range(N):
    grip,nock,up,pull=hands(i/(N-1))
    joints={k:dict(v) if isinstance(v,dict) else v for k,v in f['joints'].items()}
    near=(np.array(joints['near']['shoulder']),mix(mix((117,189),(120,184),up),(95,169),pull)+np.array([0,7])*np.sin(np.pi*pull),nock)
    far=(np.array(joints['far']['shoulder']),mix(mix((151,186),(151,183),up),(158,175),pull),grip)
    Q=dict(L);Q['head']=H[0]['head']
    for s,(a,b,c) in dict(near=near,far=far).items():
      d=(c-b)/np.hypot(*(c-b));Q[s+'Arm'],Q[s+'Hand']=limb(a,b,c,body,L[s+'Hand'],np.array(f['joints'][s]['hand']))
      joints[s].update(shoulder=list(a),elbow=list(b),wrist=list(c-d*3.2),hand=list(c))
    g=dict(f,joints=joints,order=['farLeg','nearLeg','body','broom','head','farArm','nearArm','farHand','nearHand'])
    z=Image.new('RGBA',(256,256))
    for k in g['order']:z.alpha_composite(Image.fromarray(Q[k]))
    CLIP.append((Q,g,view,z))
  return CLIP
def draw(name,i):
  L,f,view,_=clip()[i];it=ITEMS[name]
  if it['kind'] is C.hair:
    # 머리는 옆을 보므로 오른쪽 그림에서 가져오고 팔이 지나는 곳만 비운다.
    a=np.array(C.draw(name,'standing',2));a[dil(L['nearArm'][...,3]>0,0)|dil(L['farArm'][...,3]>0,0)|(L['nearHand'][...,3]>0)|(L['farHand'][...,3]>0)]=0
    return Image.fromarray(a)
  c=Ctx(L,f,view,True);it['kind'](c,it['sp'])
  if it['post']:it['post'](c)
  return C.rgb(c,it['pals'],it['pat'])
def one(n):
  if n=='000-body':frames=[z for *_,z in clip()]
  elif n=='004-peach-paint':
    frames=[E.peach(z) for *_,z in clip()]
  else:frames=[draw(n,i) for i in range(N)]
  o=OUT/n;o.mkdir(parents=True,exist_ok=True);E.sheet(frames,6).save(o/'archer.png')
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else C.ART/'hd'
NAMES=['000-body','004-peach-paint',*(n for n in ITEMS if n not in('010-apple-book','coach-band'))]
if __name__=='__main__':
  with Pool(4) as p:p.map(one,NAMES,chunksize=1)
