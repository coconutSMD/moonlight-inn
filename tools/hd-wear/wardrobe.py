"""원화의 다섯 방향을 여관 주인의 512칸 격자에 옮긴다. 좌우는 같은 그림을 뒤집는다."""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

from fit3 import clean, frames, palette, read

ART = Path(__file__).resolve().parents[2] / 'art/player/wardrobe'
ANGLES = ('front', 'front-right', 'right', 'back-right', 'back')
HAIR = ('023-black-fringe', '024-black-bob', '037-ring-braids', '042-long-waves',
         '046-pearl-curls', '052-silver-waves', '057-chestnut-hair')
# 원화 파일, 행 번호, 등방 배율, 정수리 높이, 방향별 중심. 그림의 세로·가로 비율은 고정한다.
WIGS = {
    '023': ('cuts', 0, 1.40, 34, (255, 221, 222, 220, 256)),
    '024': ('cuts', 1, 1.45, 37, (256, 225, 221, 222, 256)),
    '037': ('cuts', 2, 1.44, 16, (256, 227, 217, 224, 256)),
    '042': ('waves', 0, 1.75, 34, (256, 219, 196, 216, 256)),
    '046': ('waves', 1, 1.72, 32, (256, 230, 217, 217, 256)),
    '052': ('waves', 2, 1.75, 35, (256, 224, 202, 217, 256)),
    '057': ('waves', 3, 1.69, 41, (256, 220, 202, 218, 256)),
}
# 눈썹과 눈꼬리가 들어갈 공간. 표정·페인트와 관계없이 같은 모양으로 앞머리를 재단한다.
OPENINGS = (
    [(154,226),(166,206),(178,197),(227,191),(286,191),(334,197),(346,206),
     (358,226),(354,253),(333,286),(284,303),(219,303),(175,284),(155,253)],
    [(158,224),(173,205),(203,195),(257,190),(320,190),(342,199),
     (348,240),(335,274),(303,299),(249,306),(193,289),(171,258)],
    [(250,218),(263,201),(286,192),(339,190),(353,218),
     (347,268),(324,309),(280,299),(260,275)],
)


@lru_cache(2)
def sheet(root, source):
    with Image.open(root / (source + '.png')) as image:
        return np.asarray(image.convert('RGB'))


def cell(root, source, row, column):
    atlas = sheet(root, source)
    height, width = atlas.shape[:2]
    cols = np.rint(np.linspace(0, width, 6)).astype(int)
    rows = np.rint(np.linspace(0, height, {'cuts': 4, 'waves': 5, 'fabric': 5, 'lace': 7}[source])).astype(int)
    rgb = atlas[rows[row]:rows[row+1], cols[column]:cols[column+1]].copy()
    r, g, b = rgb.astype(int).transpose(2, 0, 1)
    # 초록 배경과 테두리의 색 번짐을 분리한다. 가는 머리카락은 남긴다.
    on = (g - np.maximum(r, b)) < 30
    rgb[..., 1] = np.minimum(g, np.maximum(r, b))
    raw = clean(np.dstack((rgb, on.astype('uint8') * 255)), 18)
    tile = Image.fromarray(raw)
    return tile.crop(tile.getbbox())


def fit(root, number, column):
    source, row, factor, y, centers = WIGS[number]
    tile = cell(root, source, row, column)
    w, h = round(tile.width * factor), round(tile.height * factor)
    x = round(centers[column] - w / 2)
    canvas = Image.new('RGBA', (512, 512))
    canvas.paste(tile.resize((w, h), Image.Resampling.BICUBIC), (x, y))
    # 같은 3칸 도트에 속한 표본만 평균낸다. 팔레트 변환 전에는 반투명 끝을 유지한다.
    small = canvas.resize((171, 171), Image.Resampling.BOX)
    a = np.array(small.resize((513, 513), Image.Resampling.NEAREST))[:512, :512].copy()
    a[a[..., 3] < 109] = 0
    a[a[..., 3] > 0, 3] = 255
    return clean(a, 40)


def split(a, column):
    if column >= 3:
        return {'wear': a}
    # 정수리와 얼굴을 감싸는 부분만 앞에 놓는다. 턱 아래로 내려온 머리는 옷과 손 뒤로 간다.
    front = a.copy()
    window = Image.new('1', (512, 512))
    ImageDraw.Draw(window).polygon(OPENINGS[column], fill=1)
    front[np.array(window)] = 0
    front[296:] = 0
    clean(front, 42)
    pieces = {'wear': front}
    if a[296:, :, 3].any():
        pieces['behind'] = a
    return pieces


def hair(name, root=ART):
    number = name[:3]
    complete = [fit(root, number, i) for i in range(5)]
    palette(complete)
    layers = {}
    for i, (pose, a) in enumerate(zip(ANGLES, complete)):
        for part, piece in split(a, i).items():
            layers[part + '-' + pose] = piece
            if 'right' in pose:
                layers[part + '-' + pose.replace('right', 'left')] = piece[:, ::-1].copy()
    im = Image.fromarray(complete[1])
    layers['icon'] = np.asarray(im.crop(im.getbbox()))
    return layers


CLOTHES = ('008-brown-plaid-off-shoulder', '048-mocha-cape', '055-night-dress', '059-track-jacket')
LACE = ('039-black-knot-dress', '044-ribbon-cape', '045-white-dress', '049-ivory-boots',
        '050-ivory-gloves', '040-black-ankle-boots')
FABRIC = CLOTHES + LACE
BOOTS = ('040-black-ankle-boots', '049-ivory-boots')
MITTENS = '050-ivory-gloves'


def sample_cloth(root, name, pose):
    # 선 자세와 동작 모두 같은 원단을 쓴다. 좌우 소매도 원화와 함께 뒤집는다.
    source, items, scale = ('lace', LACE, .765) if name in LACE else ('fabric', CLOTHES, .745)
    col = ANGLES.index(pose.replace('left', 'right'))
    tile = cell(root, source, items.index(name), col)
    if name == MITTENS:
        scale = .68
    size = tuple(round(v * scale / 2) for v in tile.size)
    tile = tile.resize(size, Image.Resampling.BOX)
    a = np.array(tile.resize(tuple(v * 2 for v in size), Image.Resampling.NEAREST))
    if 'left' in pose:
        a = a[:, ::-1].copy()
    # 옷본과 원화의 가장자리가 몇 칸 다를 때는 같은 옷의 바로 안쪽 색으로 잇는다.
    inner = nd.binary_erosion(a[..., 3] > 124, iterations=3)
    if name in (MITTENS, '049-ivory-boots'):
        # 흰 가죽의 원화 윤곽은 옷본의 먹선과 겹치지 않게 뺀다.
        inner &= a[..., :3].sum(-1) > 450
    index = nd.distance_transform_edt(~inner, return_distances=False, return_indices=True)
    return a[tuple(index)][..., :3]


def stitch(frame, cloth, moving, anchor, badges):
    # 원화의 가로세로를 늘리거나 몸을 옷에 맞추지 않는다. 옷단 기준으로 원단만 옮긴다.
    mask = frame[..., 3] > 0
    y, x = np.nonzero(mask)
    if not len(x):
        return
    hem = y.max() + 1
    if moving:
        lower = x[y >= hem - 10]
        center = (lower.min() + lower.max() + 1) // 2
        # 다리가 앞으로 나와 밑단을 가린 장면에도 무늬가 좌우로 튀지 않게 한다.
        center = np.clip(center, anchor - 6, anchor + 6)
    else:
        center = (x.min() + x.max() + 1) // 2
    h, w = cloth.shape[:2]
    u, v = x - center + w // 2, y - hem + h
    fabric = cloth[v.clip(0, h-1), u.clip(0, w-1)]
    if moving:
        # 들어 올린 팔과 양옆 소매는 원래의 관절을 따라 움직이는 주름과 그늘을 살린다.
        distance = np.maximum.reduce([-v, -u, u - w + 1, np.abs(x - center) - 51])
        sleeve = np.clip((distance + 2) / 12, 0, 1)[:, None]
        fabric = np.rint(fabric * (1 - sleeve) + frame[y, x, :3] * sleeve)
    if badges:
        # 트랙 재킷의 가슴 자수와 어깨 패치는 동작별 원화의 위치와 모양을 유지한다.
        side = np.abs(x - center)
        band = ((y >= hem - 90) & (y < hem - 32)) | ((y < hem - 82) & (side > 35))
        original = frame[y, x, :3]
        badge = (original[..., 0] > 90) | (original.max(axis=1) < 34)
        keep = band & ((side < 50) | (original.min(axis=1) > 65))
        fabric[keep] = (original[keep] * .82 + fabric[keep] * .18).round()
        fabric[keep & badge] = original[keep & badge]
    frame[y, x, :3] = fabric
    edge = mask & ~nd.binary_erosion(mask, iterations=3)
    frame[edge, :3] = (frame[edge, :3].astype(int) // 6 + (32, 19, 35))


def footwear(frame, pair, single, name):
    """발이 벌어지는 장면은 신발 한 짝씩 발끝에 맞춘다. 장갑은 손바닥 안에만 칠한다."""
    mask = frame[..., 3] > 0
    mittens = name == MITTENS
    # 걸을 때나 사선에서 두 발의 바깥선이 맞닿아도 발 사이 경계는 원래 위치에 남긴다.
    seam = mask & (frame[..., :3].sum(-1) < 205) if name == '049-ivory-boots' else None
    parts, count = nd.label(mask, np.ones((3, 3), bool))
    for index, (ys, xs) in enumerate(nd.find_objects(parts), 1):
        area = parts[ys, xs] == index
        if area.sum() < 60:
            continue
        piece = frame[ys, xs]
        h, w = area.shape
        if mittens and w > 70:
            # 두 손을 맞잡으면 따로 나뉘지 않으므로 원래 장면의 손가락 경계를 유지한다.
            continue
        cloth = pair
        if mittens or (count > 1 and w < 95):
            cloth = single[:, ::-1] if xs.stop <= frame.shape[1] // 2 else single
        ch, cw = cloth.shape[:2]
        y, x = np.nonzero(area)
        v = (y + ch - h).clip(0, ch - 1)
        u = (x + (cw - w)//2).clip(0, cw - 1)
        piece[y, x, :3] = cloth[v, u]
    edge = mask & ~nd.binary_erosion(mask, iterations=3)
    frame[edge, :3] = (frame[edge, :3].astype(int) // 7 + (31, 19, 35))
    if seam is not None:
        frame[seam & ~edge, :3] = (75, 46, 61)


def dress(name, layers, root=ART):
    """서 있는 그림, 소매, 움직이는 옷과 아이콘을 한 벌로 맞춘다. 가림판은 그대로 쓴다."""
    cloth = {pose: sample_cloth(root, name, pose) for pose in
             ('front', 'front-left', 'front-right', 'left', 'right', 'back-left', 'back-right', 'back')}
    single = None
    if name == MITTENS:
        single = cloth['right']
    elif name in BOOTS:
        pair = cloth['front']
        single = pair[:, pair.shape[1]//2:]
    for key, source in layers.items():
        if not key.startswith('wear-'):
            continue
        a = read(source) if isinstance(source, Path) else source.copy()
        pose = key[5:]
        angle = pose if pose in cloth else 'front' if pose == 'dance' else 'front-right'
        for frame in frames(a):
            if single is not None:
                footwear(frame, cloth[angle], single, name)
            else:
                badges = name == '059-track-jacket' and angle.startswith('front')
                stitch(frame, cloth[angle], pose not in cloth, 128 if angle == 'front' else 114, badges)
        layers[key] = a
    palette([a for key, a in layers.items() if key.startswith('wear-')])
    # 만세를 할 때 손 앞으로 다시 그리는 소매도 같은 장면의 같은 픽셀을 쓴다.
    if 'over-dance' in layers:
        over = layers['over-dance']
        over = read(over) if isinstance(over, Path) else over.copy()
        mask = (over[..., 3] > 0) & (layers["wear-dance"][..., 3] > 0)
        over[mask] = layers['wear-dance'][mask]
        layers['over-dance'] = over
    icon = Image.fromarray(layers['wear-front'])
    layers['icon'] = np.array(icon.crop(icon.getbbox()))
