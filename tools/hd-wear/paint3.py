"""피부색 페인트를 더한다: python tools/hd-wear/paint3.py [번호-이름]

색은 body3.SKINS에 있는 것을 쓴다. 새 몸은 그 색으로 다시 칠해 내보내고, 예전 몸과 아이콘은 살구색 페인트(004)의 색만 바꾼다. 모양은 그대로다.
이어서 python tools/prep-art.py --dev-costumes art, python tools/prep-assets.py를 돌리고, dev/index.html의 COSTUMES, KEEPER_HD.wear, KEEPER_HD.next.skin에 더한다.
"""
import sys,tempfile
from pathlib import Path
import numpy as np
from PIL import Image
import body3 as B
import export3 as X
ART=X.ROOT/'art/player';MASTER='004-peach-paint'
PAINTS={'026-pale-paint':'pale'}                                    # 옷 폴더 이름: body3.SKINS의 이름
# 어두운 쪽부터: 외곽선, 가장 짙은 그늘, 그늘, 바탕, 밝은 면, 반짝임
ramp=lambda sk,shine:np.array([sk['ink'],*sk['t'][::-1],shine],float)
def recolor(im,skin):
    """살구색의 밝기 자리를 새 피부색의 같은 자리로 옮긴다"""
    a=np.asarray(im.convert('RGBA')).copy();old=ramp(B.LIGHT,(255,241,206));new=ramp(B.SKINS[skin],(255,255,255));w=np.array([.3,.59,.11]);v=a[...,:3]@w;on=a[...,3]>0
    for c in range(3):a[...,c][on]=np.interp(v[on],old@w,new[:,c]).round()
    return Image.fromarray(a)
def make(name):
    skin=PAINTS[name]
    for kind in('hd','costumes'):
        for f in sorted((ART/kind/MASTER).rglob('*.png')):
            to=ART/kind/name/f.relative_to(ART/kind/MASTER);to.parent.mkdir(parents=True,exist_ok=True);recolor(Image.open(f),skin).save(to,optimize=True)
    with tempfile.TemporaryDirectory() as d:
        B.dots(d);out=X.BASE/'dots'/skin;out.mkdir(parents=True,exist_ok=True)
        for f in sorted((Path(d)/skin).iterdir()):(out/f.name).write_bytes(f.read_bytes())
    return X.main(skin)
if __name__=='__main__':
    for n in sys.argv[1:] or PAINTS:print(n,make(n))
    X.listing()
