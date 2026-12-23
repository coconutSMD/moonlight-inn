"""새 몸에 입힐 옷의 공용 밑그림과 옛 옷 참고 그림

python tools/hd-wear/sheets3.py guide  → art/player/template/base/<wear|legs>-<green|blue>.png (legs는 팔 없는 하의용)
python tools/hd-wear/sheets3.py hair   → art/player/template/base/hair-bob-<green|blue>.png
python tools/hd-wear/sheets3.py ref 025-plum-knit <저장할 그림>

두 그림 모두 1536x1024, 3칸x2줄(한 칸 512px)이고 순서가 같다.
윗줄 앞, 오른쪽 비스듬한 앞, 오른쪽 옆 / 아랫줄 오른쪽 비스듬한 뒤, 뒤, 왼쪽 비스듬한 앞.
왼쪽 방향은 오른쪽을 뒤집어 만들고, 마지막 칸은 글자가 있는 옷에만 쓴다.
밑그림은 머리 없는 마네킹, 한 칸(단위) 14px, 발바닥은 칸 안 y=484, 발 가운데는 칸 안 x=256.
"""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
import body3
from body3 import Page,view,body,Path
ROOT=Path(__file__).resolve().parents[2];ORDER=['front','front-right','right','back-right','back','front-left']
G=14;FOOT=484;MID={'front':0,'back':0,'front-left':14,'back-left':14,'left':13.6}
SKIN=dict(green=dict(ink=(0,96,0),t=[(0,236,0)]*2+[(0,220,0)]*2),blue=dict(ink=(0,40,120),t=[(40,140,255)]*2+[(34,128,240)]*2))
def mannequin(name,sk,arms=True):
    flip='right' in name;n=name.replace('right','left');p=Page(G,512,256-MID[n]*G,FOOT-29*G,7)
    if n=='front-left' and arms:body(p,sk)
    elif n=='front-left':body3.FAR,keep=[(15,8),(16,8),(16,9),(15,9)],body3.FAR;body(p,sk,False);body3.FAR=keep          # 팔을 몸통 뒤에 숨긴다
    else:view(p,sk,{'left':'side','back-left':'back-side'}.get(n,n),False,arms)
    a=p.a
    if not arms:a[(a[...,3]>0)&(distance_transform_edt(a[...,3]>0)<=7)]=(*sk['ink'],255)              # 팔을 뺀 자리의 끊긴 테두리
    return Image.fromarray(a[:,::-1].copy() if flip else a)
def guide():
    for c,sk in SKIN.items():
        for kind,arms in(('wear',True),('legs',False)):
            o=Image.new('RGBA',(1536,1024),(255,0,255,255))
            for i,n in enumerate(ORDER):o.alpha_composite(mannequin(n,sk,arms),(i%3*512,i//3*512))
            o.convert('RGB').save(ROOT/f'art/player/template/base/{kind}-{c}.png')
# ---- 머리카락 ----
# 한 칸(단위) 10px, 머리 가운데가 칸 안 x=256, 턱끝이 y=448. 윗줄은 앞머리 겹(앞, 오른쪽 비스듬한 앞, 오른쪽 옆), 아랫줄은 뒷머리 겹(오른쪽 옆, 오른쪽 비스듬한 뒤, 뒤)
HG=10;HY=448;HMID={'front':0,'back':0,'front-left':18.6,'back-left':18.6,'left':18.6}
HAIR=[('front',1),('front-left',1),('left',1),('left',0),('back-left',0),('back',0)]
HT=[(238,236,242),(200,198,206),(160,157,168),(48,44,54)]
H_SIDE=[(6,-37.9),(12.2,-35.4),(17,-30.8),(20,-24),(20.9,-16),(21.5,-9),(22.2,-3),(21.6,1),(20.6,3.4)]            # 가운데(0)에서 바깥까지의 윤곽
def bob(p,n,front):
    """턱까지 오는 단발의 밑그림. 정수리 위로 두 칸 부풀고 옆머리는 턱 아래로 두 칸 내려온다"""
    x,y=p.x-HMID[n],p.y;w=1 if n in('front','back') else 1.06
    out=[(0,-38.4)]+[(a*w,b) for a,b in H_SIDE]+[(0,3.8)]+[(-a*w,b) for a,b in H_SIDE[::-1]];m=p.area([(a+HMID[n],b) for a,b in out]);m&=y<1.5+.7*abs(np.sin(x*.72+.6))
    # 얼굴이 드러나는 자리: 앞머리 끝은 눈 바로 위, 옆머리는 볼을 감싼다
    a,b={'front':(-12.8,12.8),'front-left':(-17.6,6.6),'left':(-26,-4.6)}.get(n,(0,0));bang=-15.7+1.7*abs(np.sin((x-b)*.5))
    face=(x>a+(.9*np.clip((y+7)/8,0,1)**2 if n!='left' else 0))&(x<b-1.6*np.clip((y+6)/8,0,1)**2)&(y>bang);split=7.4-.05*(y+30);cutline=np.zeros_like(m)
    if front:m&=~face
    if n=='left':m&=(x<split) if front else (x>split);cutline=abs(x-split)<.9
    p.put(m,HT[1]);u=x/np.clip(1.02-.55*np.clip((-y-18)/21,0,1)**2,.35,2)                   # 머릿결은 정수리에서 퍼져 내려온다
    s=np.sin(u*1.5+.7*np.sin(u*.6))>.62;p.put(m&s&(y>-35),HT[2]);p.put(m&(abs(y+26.5-(x/17)**2*4.5+.7*np.sin(u*1.5))<1.5)&~s,HT[0])
    p.put(m&(distance_transform_edt(m)<=7)&~cutline,HT[3])
def hair():
    for c,sk in SKIN.items():
        o=Image.new('RGBA',(1536,1024),(255,0,255,255))
        for i,(n,front) in enumerate(HAIR):
            p=Page(HG,512,256-HMID[n]*HG,HY,6)
            if n=='front-left':body(p,sk);body3.head(p,sk)
            else:view(p,sk,{'left':'side','back-left':'back-side'}.get(n,n))
            bob(p,n,front);a=p.a if n in('front','back') else p.a[:,::-1].copy();o.alpha_composite(Image.fromarray(a),(i%3*512,i//3*512))
        o.convert('RGB').save(ROOT/f'art/player/template/base/hair-bob-{c}.png')
def ref(name,path,box=(76,150,180,244)):
    """옛 몸에 입힌 옷을 같은 순서로 크게 늘어놓는다"""
    big=ROOT/f'art/player/hd2/render/s-{name}';src=big if big.exists() else ROOT/f'dev/img/keeper-hd/{name}';skin=ROOT/('art/player/hd2/render/s-body' if big.exists() else 'dev/img/keeper-hd/000-body')
    o=Image.new('RGBA',(1536,1024),(236,230,220,255))
    for i,n in enumerate(ORDER):
        for d in(skin,src):
            im=Image.open(d/f'stand-{n}.webp').convert('RGBA');k=im.width/256;im=im.crop([int(v*k) for v in box]);o.alpha_composite(im.resize((500,452),Image.LANCZOS if big.exists() else Image.NEAREST),(i%3*512+6,i//3*512+50))
    o.convert('RGB').save(path)
if __name__=='__main__':{'guide':guide,'hair':hair}[sys.argv[1]]() if sys.argv[1]!='ref' else ref(*sys.argv[2:4])
