"""옷장의 표정 겹을 원본 도트 그대로 512칸 몸에 맞춘다.

python -I tools/prep-art.py --dev-keeper-faces art
python tools/hd-wear/face3.py --look 그림.png [027-calm ...]
"""
from dataclasses import dataclass
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

from fit3 import body
import portrait3

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'art/player/wardrobe'
DIRECTIONS = ('front', 'front-left', 'front-right', 'left', 'right')


@dataclass(frozen=True)
class Face:
    eyes: str
    mouth: str
    top: int
    lip: int = 270
    dot: int = 6
    other: str = ''  # 윙크의 경우에만 주인의 왼쪽 눈을 따로 지정한다.


FACES = {
    '047-pearl-eyes':     Face('pearl', 'pearl', 199, 272),
    '054-violet-eyes':    Face('hood', 'pink', 200),
    '058-brown-eyes':     Face('track', 'track', 199, 276, 5),
    '027-calm':           Face('cat', 'dash', 202),
    '034-asleep':         Face('sleep', 'small', 201),
    '033-smile':          Face('smile', 'laugh', 201),
    '030-kiss':           Face('blond', 'kiss', 203, 269),
    '036-wink':           Face('smile', 'smirk', 201, 270, 6, 'pearl'),
    '043-tongue':         Face('cat', 'tongue', 202, 268),
    '038-silver-glasses': Face('frames', 'dash', 199),
    '028-angry':          Face('amber', 'shout', 199, 268),
    '029-dazed':          Face('rain', 'round', 197),
    '031-cry':            Face('water', 'tremble', 196),
    '032-hurt':           Face('hurt', 'tremble', 199),
    '035-fedup':          Face('sidelong', 'pout', 203),
}


def pick(path, xs, ys):
    """원본의 도트 가운데를 읽는다. 색을 섞거나 반사광을 보강하지 않는다."""
    with Image.open(path) as im:
        return np.array(im.convert('RGBA'))[np.ix_(ys, xs)]


def separate_skin(tile, mask):
    """흰 바탕이 섞인 칸에서 바탕만 분리한다. 흰색에 합치면 원래 RGB가 나온다."""
    # 가장 어두운 채널을 표현할 수 있는 최소 불투명도를 16단계 중 고른다.
    # 속눈썹과 동공, 반사광과 입은 마스크 대상이 아니다.
    colors = tile[mask, :3].astype('int32')
    alpha = np.minimum(255, ((255 - colors.min(1) + 15) // 16) * 16)
    delta = np.rint((255 - colors) * 255 / np.maximum(alpha[:, None], 1))
    tile[mask, :3] = 255 - delta
    tile[mask, 3] = alpha
    tile[tile[..., 3] == 0] = 0


def pearl(folder):
    # 진주빛 시트에서 보이는 두 눈의 칸 경계가 다르다. 끝 열의 검은 얼굴선은 제외한다.
    path = folder.parent / 'pearl/ready/047-pearl-eyes/wear-front-right.webp'
    rows = [192, 198, 204, 211, 219, 225, 231, 238, 246, 252, 258, 264, 270]
    near = pick(path, [184,192,198,204,210,216,223,231,237,243,249,255,261], rows)
    far = pick(path, [294,301,309,315,321,327,333], rows)
    for tile in (near, far):
        r, g, _, _ = tile.astype('int16').transpose(2, 0, 1)
        separate_skin(tile, (r > 220) & (r - g > 7))
    lip = pick(path, [270,276,282], [270])
    return near, far, lip


# 트랙 원본은 앞왼쪽이다. 양 눈, 눈썹, 입, 볼의 모든 칸을 같은 격자에서 읽는다.
TRACK_X = [161,165,169,172,176,179,183,186,190,194,197,200,203,207,212,216,
           219,223,226,230,233,237,241,244,248,251,255,258,262,265,269]
TRACK_Y = [145,149,152,156,159,163,166,170,174,177,181,184,188,191,195,199,202,206]


@lru_cache(None)
def track_grid(folder, *, original=False):
    tile = pick(folder.parent / 'track/source.png', TRACK_X, TRACK_Y)
    # 양쪽 가장자리의 머리와 턱선은 공통 얼굴에서 온다. 눈 밑의 볼과 입은 그대로 둔다.
    spans = [(1,24),(1,28),(1,29),(1,29),(1,30),(1,30),(1,31),(1,31),
             (1,31),(2,31),(2,31),(2,30),(2,29),(3,31),(3,30),(4,26),
             (5,26),(7,22)]
    for row, (left, right) in zip(tile, spans, strict=True):
        row[:left] = row[right:] = 0
    r, g, b, alpha = tile.astype('int16').transpose(2, 0, 1)
    # 조명만 남은 피부는 건너뛴다. 눈의 흰자와 반사광은 불투명하게 유지한다.
    tint = (r > 146) & (r - b > 10)
    bare = (r > 230) & (g > 220) & (b > 215)
    bare[7:12, 2:10] = False
    bare[7:12, 16:27] = False
    tile[bare] = 0
    if not original:
        separate_skin(tile, tint & ~bare & (alpha > 0))
    return tile


def track(folder):
    tile = track_grid(folder)
    # 정면과 옆면에서는 가까운 눈의 안쪽만 쓴다. 사선 턱에 붙은 그늘을 빼낸다.
    near = tile[:16, 14:28].copy()
    spans = [(4,10),(2,12),(2,13),(2,14),(1,14),(1,14),(1,14),(2,14),
             (2,14),(2,13),(3,12),(4,12),(5,14),(5,14),(5,13),(6,12)]
    for row, (start, end) in zip(near, spans, strict=True):
        row[:start] = row[end:] = 0
    return near[:, ::-1], tile[:16, 1:10][:, ::-1], tile[16:17, 12:14][:, ::-1]


@lru_cache(None)
def tiles(folder):
    table = json.loads((folder / 'face-cells.json').read_text(encoding='utf-8'))
    palette = {k: list(bytes.fromhex(v)) for k, v in table['palette'].items()}
    palette['.'] = [0, 0, 0, 0]

    def decode(rows):
        if not rows or not rows[0] or len(set(map(len, rows))) != 1:
            raise ValueError(f'표정 칸의 행 길이가 달라요 {rows}')
        return np.array([[palette[c] for c in line] for line in rows], dtype='uint8')

    eyes = {k: (decode(t['near']), decode(t['far'])) for k, t in table['eyes'].items()}
    lips = {k: decode(t) for k, t in table['mouth'].items()}
    for key, reader in [('pearl', pearl), ('track', track)]:
        near, far, lips[key] = reader(folder)
        eyes[key] = near, far
    return eyes, lips


def place(dst, tile, x, y, dot, flip=False):
    """한 칸을 정수 배의 정사각형으로 확장한다. 위치를 벗어나도 그림을 자르지 않는다."""
    if flip:
        tile = tile[:, ::-1]
    rows, cols = tile.shape[:2]
    x -= cols * dot // 2
    target = dst[y:y + rows * dot, x:x + cols * dot]
    part = np.repeat(np.repeat(tile, dot, axis=0), dot, axis=1)
    mask = part[..., 3] > 0
    if target.shape != part.shape:
        raise ValueError('표정 조각이 캔버스를 벗어났어요')
    if np.any(target[mask, 3]):
        raise ValueError('눈과 입의 원본 칸이 겹쳐요')
    target[mask] = part[mask]


def render_one(name, pose, folder=ART, *, original=False):
    if pose not in DIRECTIONS:
        raise ValueError(f'표정이 없는 방향이에요 {pose}')
    f = FACES[name]
    eyes, lips = tiles(folder)
    profile = pose in ('left', 'right')
    straight = pose == 'front'
    flip = pose in ('left', 'front-left')
    dot = min(f.dot, 5) if profile else f.dot
    layer = np.zeros((512, 512, 4), dtype='uint8')
    # 사선 원본은 통째로 평행이동하거나 정수 배율로 한 번만 놓는다.
    if not straight and not profile:
        if f.eyes == 'pearl':
            layer = portrait3.pearl_layer(folder)
            if not original:
                separate_skin(layer, (layer[..., 0] > 220) &
                               (layer[..., 0].astype('int16') - layer[..., 1] > 7))
            return layer[:, ::-1].copy() if flip else layer
        if f.eyes == 'track':
            place(layer, track_grid(folder, original=original), 262, 197, 5, flip=True)
            return layer[:, ::-1].copy() if flip else layer
    # 앞오른쪽 기준. 윙크는 고개를 돌려도 주인의 오른쪽 눈을 감는다.
    left, right = f.eyes, f.other or f.eyes
    if flip:
        left, right = right, left
    cx = 294 if profile else 205 if straight else 221
    if f.eyes == 'track' and straight:
        cx += 6
    cy = f.top + (2 if profile else 0)
    place(layer, eyes[left][0], cx, cy, dot)
    if not profile:
        other = eyes[right][0 if straight else 1]
        other_x = 512 - cx if straight else 308
        place(layer, other, other_x, cy, dot, flip=straight)
        if f.eyes == 'frames':
            # 양쪽 렌즈의 윗테와 같은 줄에 코받침을 둔다.
            x1 = cx + eyes[left][0].shape[1] * dot // 2
            x2 = other_x - other.shape[1] * dot // 2
            layer[cy + dot*5:cy + dot*6, x1:x2] = eyes[left][0][5, -1]
    lip = lips[f.mouth]
    mx = 314 if profile else 256 if straight else 275
    my = f.lip - (5 if profile else 0)
    pixel = min(dot, 4 if profile else 5) if len(lip) > 1 else dot
    place(layer, lip, mx, my - len(lip) * pixel // 2, pixel)
    return layer[:, ::-1].copy() if flip else layer


def originals(name, folder):
    """원래 페인트에서는 피부색을 분리하지 않고 원본 색으로 한 번만 그린다."""
    tone = {'047-pearl-eyes': 'pearl', '058-brown-eyes': 'pale'}.get(name)
    if not tone:
        return {}
    return {f'original-{tone}-{pose}': render_one(name, pose, folder, original=True)
            for pose in ('front-right', 'front-left')}


def render(name, folder=ART):
    return {v: render_one(name, v, folder) for v in DIRECTIONS}


@lru_cache(None)
def shadow_bounds(folder, pose):
    return portrait3.portrait(body(pose), folder, pose)


def bang_shade(hair, pose, name='', folder=ART):
    """머리와 피부 픽셀은 그대로 두고 앞머리 바로 아래의 살에만 그림자를 놓는다."""
    mask = hair[..., 3] != 0
    skin, ear = shadow_bounds(folder, pose)
    if name in portrait3.OPEN_EARS and ear is not None:
        mask &= ~ear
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
    base = Image.open(folder / 'portrait-pale' / f'body-{pose}.webp').convert('RGBA')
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
