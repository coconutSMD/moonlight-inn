"""새 몸에 입힐 옷의 공용 밑그림과 옛 옷 참고 그림

python tools/hd-wear/sheets3.py guide  → art/player/template/base/<wear|legs>-<green|blue>.png (legs는 팔 없는 하의용)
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
def ref(name,path):
    """옛 몸에 입힌 옷을 같은 순서로 크게 늘어놓는다"""
    big=ROOT/f'art/player/hd2/render/s-{name}';src=big if big.exists() else ROOT/f'dev/img/keeper-hd/{name}';skin=ROOT/('art/player/hd2/render/s-body' if big.exists() else 'dev/img/keeper-hd/000-body')
    o=Image.new('RGBA',(1536,1024),(236,230,220,255))
    for i,n in enumerate(ORDER):
        for d in(skin,src):
            im=Image.open(d/f'stand-{n}.webp').convert('RGBA');k=im.width/256;im=im.crop([int(v*k) for v in(76,150,180,244)]);o.alpha_composite(im.resize((500,452),Image.LANCZOS if big.exists() else Image.NEAREST),(i%3*512+6,i//3*512+50))
    o.convert('RGB').save(path)
if __name__=='__main__':guide() if sys.argv[1]=='guide' else ref(*sys.argv[2:4])
