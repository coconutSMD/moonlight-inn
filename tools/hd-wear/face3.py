"""여관 주인의 표정 원화를 머리와 같은 격자에 등록한다. 원화에 피부와 얼굴선은 없다.

python -I tools/prep-art.py --dev-keeper-faces art
python tools/hd-wear/face3.py --look 그림.png [027-calm ...]
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

from fit3 import body, expression

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'art/player/wardrobe'
DOT = 3
DIRECTIONS = ('front', 'front-left', 'front-right', 'left', 'right')


@dataclass(frozen=True)
class Portrait:
    # 원화 한 칸의 가로 중심, 눈썹·눈·입의 세로 중심과 눈의 위아래 경계.
    cx: int
    brow: int
    eye: int
    bounds: tuple
    lip: int
    # 표정별 눈·입 배율과 혈색의 농도. 각 조각은 가로세로 비율을 유지한다.
    size: float
    lip_scale: float
    flush: int
    detail: bool = False


# 표정별로 고른 원화와 기준점. 눈꺼풀, 홍채, 반사광과 눈물은 한 조각으로 옮긴다.
FACES = {
    '047-pearl-eyes':     Portrait(172, 125, 190, (139, 235), 246, .54, .51, 6),
    '054-violet-eyes':    Portrait(626, 969,1044, (992,1096),1115, .40, .35, 4, True),
    '058-brown-eyes':     Portrait(854, 124, 190, (139, 235), 246, .55, .47, 4),
    '027-calm':           Portrait(211, 978,1055,(1010,1098),1116, .38, .41, 2, True),
    '034-asleep':         Portrait(512, 427, 490, (465, 515), 534, .51, .44, 3),
    '033-smile':          Portrait(854, 423, 480, (450, 507), 535, .54, .46, 6),
    '030-kiss':           Portrait(1045,564, 640, (609, 674), 702, .40, .35, 7, True),
    '036-wink':           Portrait(512, 699, 759, (713, 801), 812, .54, .44, 5),
    '043-tongue':         Portrait(626, 558, 638, (592, 680), 700, .39, .36, 4, True),
    '038-silver-glasses': Portrait(211, 158, 250, (178, 322), 325, .46, .37, 2, True),
    '028-angry':          Portrait(1045,980,1049, (999,1098),1116, .38, .34, 3, True),
    '029-dazed':          Portrait(1045,147, 242, (171, 307), 320, .40, .42, 2, True),
    '031-cry':            Portrait(172,1269,1341,(1287,1425),1398, .53, .53, 4),
    '032-hurt':           Portrait(626, 168, 243, (209, 277), 315, .40, .39, 6, True),
    '035-fedup':          Portrait(211, 558, 638, (593, 680), 698, .38, .40, 2, True),
}

# 512칸 기준. 각 눈의 원화 쪽, x, y, 배율. 멀어지는 눈 전체와 입술을 별도로 놓는다.
# 고개를 돌려도 윙크, 점과 눈물이 주인의 원래 쪽에 남도록 원화의 좌우를 고른다.
ANGLES = {
    'front':       (((-1, 205, 232, 1), (1, 307, 232, 1)), (256, 268)),
    'front-right': (((-1, 220, 232, 1), (1, 312, 230, .83)), (275, 267)),
    'front-left':  ((( 1, 292, 232, 1),(-1, 200, 230, .83)), (237, 267)),
    'right':       (((-1, 295, 231, .91),), (317, 264)),
    'left':        ((( 1, 217, 231, .91),), (195, 264)),
}


@lru_cache(2)
def source(folder, detail):
    name, size = ('expressions-detail.png', (1254, 1254)) if detail else ('expressions.png', (1024, 1536))
    with Image.open(folder / name) as im:
        if im.mode != 'RGBA' or im.size != size:
            raise ValueError('표정 원화의 크기와 투명도를 확인하세요')
        a = np.array(im)
    # 투명 여백의 잔류 색은 도트 표본에 포함하지 않는다.
    a[a[..., 3] < 40] = 0
    return Image.fromarray(a)


def sample(part, w, h, accent):
    # 같은 크기의 묶음 안에서 명암을 고른다. 흰 반사광과 가는 입술이 평균에 묻히지 않게 한다.
    tile = np.array(part.resize((w, h), Image.Resampling.LANCZOS), dtype=float)
    if accent == 'eye':
        hi = np.asarray(part.resize((w*5, h*5), Image.Resampling.BICUBIC))
        patch = hi.reshape(h, 5, w, 5, 4)
        white = ((patch[..., :3].min(-1) > 217) & (patch[..., 3] > 180)).sum((1,3))
        tile[white >= 7, :3] = (255, 249, 247)
        tile[..., :3] = (tile[..., :3] - 102)*1.18 + 105
    if accent == 'mouth':
        tile[..., :3] *= (.87, .65, .70)
        tile[..., 3] *= 1.55
    tile[..., 3] = (tile[..., 3] - 52)*1.32 + 52
    return Image.fromarray(np.clip(tile, 0, 255).astype('uint8'))


def piece(dst, sheet, box, point, pos, scale, opacity=1, accent=None):
    """원화 기준점에 맞춰 한 번만 작게 읽은 뒤 정수 도트로 배치한다."""
    part = sheet.crop(box)
    w, h = (max(1, round(d * scale / DOT)) for d in part.size)
    x = round(pos[0] - (point[0] - box[0]) * w * DOT / part.width)
    y = round(pos[1] - (point[1] - box[1]) * h * DOT / part.height)
    tile = sample(part, w, h, accent)
    if opacity != 1:
        tile.putalpha(tile.getchannel('A').point(lambda a: round(a * opacity)))
    dst.alpha_composite(tile.resize((w*DOT, h*DOT), Image.Resampling.NEAREST), (x, y))


@lru_cache(32)
def isolate(folder, name):
    # 눈물이 입 아래로 내려오거나 입술이 안경테 가까이에 오는 칸은 가로로만 자를 수 없다.
    p = FACES[name]
    plate = source(folder, p.detail)
    half, rise = (55, 28) if p.detail else (26, 17)
    if name.startswith('038'):
        half, rise = 30, 10
    box = (p.cx-half, p.lip-rise, p.cx+half, p.lip+rise)
    mouth = np.array(plate.crop(box))
    labels, _ = nd.label(mouth[..., 3], np.ones((3, 3)))
    lip = 1 + np.argmax(np.bincount(labels.ravel())[1:])
    mouth[labels != lip] = 0
    return Image.fromarray(mouth)


def cheek(dst, x, y, side, scale, amount, number):
    # 옅은 혈색 위에 원화의 짧은 붓 자국만 남긴다. 눈물과 안경에는 덧칠하지 않는다.
    warm = number in ('033', '030', '036', '032')
    cool = number in ('031', '054', '034')
    if warm:
        # 웃을 때는 볼이 눈꼬리를 따라 올라간다.
        y -= 4
        x += side * 3
    if number == '031':
        y -= 7
        x += side * 7
    yy, xx = np.mgrid[-5:6, -10:11]
    rx, ry = (9, 5.5) if warm else (11, 3.7) if cool else (10, 4.4)
    strength = np.maximum(0, 1 - (xx/(rx*scale))**2 - ((yy + .18*side*xx)/ry)**2)
    tile = np.zeros((11, 21, 4), 'uint8')
    tile[..., :3] = (241, 109, 141) if cool else (255, 116, 114) if warm else (242, 108, 105)
    tile[..., 3] = np.rint(amount * strength**1.4)*16
    dst.alpha_composite(Image.fromarray(tile).resize((63, 33), Image.Resampling.NEAREST),
                        (x - 31, y - 16))


def finish(image, pose):
    # 반투명 가장자리는 바탕이 비치도록 계단을 줄이고 홍채의 명암은 보존한다.
    a = np.array(image)
    a[..., 3] = np.minimum(255, np.rint(a[..., 3]/16)*16).astype('uint8')
    a[a[..., 3] < 16] = 0
    on = a[..., 3] > 0
    rgb = Image.fromarray(a[on, :3][None]).quantize(112, dither=Image.Dither.NONE)
    a[on, :3] = np.asarray(rgb.convert('RGB'))[0]
    return expression(a, pose)


def render_one(name, pose, folder=ART):
    p = FACES[name]
    plate = source(folder, p.detail)
    eyes, (mx, my) = ANGLES[pose]
    profile = len(eyes) == 1
    number = name[:3]
    image = Image.new('RGBA', (512, 512))
    cx = p.cx
    width, anchor, brow_scale = (191, 104, .34) if p.detail else (153, 84, .43)
    for side, x, y, scale in eyes:
        far = not profile and scale < 1
        if number == '029' and not profile:
            x += 3*side
        cheek(image, x + round(side*7*scale), y+23, side, scale, p.flush, number)
        # 원화의 눈썹 곡률은 유지하고 표정에 따라 눈꺼풀과의 거리만 달리한다.
        high = number in ('029', '031', '028')
        by = y - (30 if high else 26) + (3 if far else 0)
        inner = {'038': 18 if profile else 0, '031': 25, '028': 29}.get(number, 16)
        x1, x2 = (cx-width, cx-inner) if side < 0 else (cx+inner, cx+width)
        pivot = cx + anchor*side
        bottom = min(p.brow + 25, p.bounds[0])
        piece(image, plate, (x1, p.brow-26, x2, bottom), (pivot, p.brow),
              (x-side*6, by), brow_scale*scale, .85 if high else .57)
        point, target = (pivot, p.eye), (x, y)
        if number == '038' and profile:
            target = (x, y-5)
        if number == '038' and not profile:
            # 양쪽 안경테가 코받침 한 곳에서 만나야 사선에서 먼 눈을 작게 그려도 끊기지 않는다.
            point = (cx, 267)
            target = ({'front': 256, 'front-left': 241, 'front-right': 271}[pose], 239)
        piece(image, plate, (x1, p.bounds[0], x2, p.bounds[1]), point,
              target, p.size*scale, accent='eye')
        if number not in ('031', '038'):
            # 원화의 점과 짧은 볼터치.
            top = p.bounds[1] + (12 if number == '032' else 0)
            piece(image, plate, (pivot-31, top, pivot+31, top+22),
                  (pivot, top+10), (x+side*3, y+26), brow_scale*scale,
                  1 if number == '047' and side < 0 else .53)
    mouth = isolate(folder, name)
    if profile:
        mx += (8 if number == '043' else 4) * eyes[0][0]
        my -= 1
    if number == '032':
        my -= 3
    piece(image, mouth, (0, 0, *mouth.size), (mouth.width/2, mouth.height/2),
          (mx, my), p.lip_scale*(.84 if profile else 1.05), accent='mouth')
    return finish(image, pose)


def render(name, folder=ART):
    return {v: render_one(name, v, folder) for v in DIRECTIONS}


def bang_shade(hair, pose):
    """머리와 피부 픽셀은 그대로 두고 앞머리 바로 아래의 살에만 그림자를 놓는다."""
    mask = hair[..., 3] != 0
    skin = body(pose)
    y = np.arange(512)[:, None]
    visible = ((skin[..., 3] == 255) & (skin[..., :3].sum(-1) > 200)
               & ~mask & (y > 74) & (y < 242))
    shadow = np.zeros_like(hair)
    for depth, alpha in ((12, 20), (9, 38), (6, 52), (3, 69)):
        cast = nd.maximum_filter(mask, size=(depth+1, 7), origin=(depth//2, 1))
        shadow[cast & visible] = (130, 62, 69, alpha)
    return shadow


def look(path, names):
    """도트 격자와 몸 위치를 유지한 채 장밋빛 얼굴을 포함한 표정을 한 장에 비교한다."""
    names = names or list(FACES)
    folder = ROOT / 'dev/img/innkeeper'
    pose = 'front-right'
    row = Image.new('RGBA', (5 * 344, ((len(names)+4)//5) * 295), '#f6ecd6')
    base = Image.open(folder / 'pale' / f'body-{pose}.webp').convert('RGBA')
    hair = Image.open(folder / '042-long-waves' / f'wear-{pose}.webp').convert('RGBA')
    back = Image.open(folder / '042-long-waves' / f'behind-{pose}.webp').convert('RGBA')
    for i, name in enumerate(names):
        image = Image.alpha_composite(back, base)
        image.alpha_composite(Image.fromarray(bang_shade(np.asarray(hair), pose)))
        image.alpha_composite(Image.fromarray(render_one(name, pose)))
        image.alpha_composite(hair)
        row.alpha_composite(image.crop((54, 25, 398, 320)), (i % 5 * 344, i // 5 * 295))
    row.save(path)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--look']:
        look(sys.argv[2], sys.argv[3:])
    else:
        subprocess.run([sys.executable, '-I', 'tools/prep-art.py', '--dev-keeper-faces',
                        'art', *sys.argv[1:]], cwd=ROOT, check=True)
