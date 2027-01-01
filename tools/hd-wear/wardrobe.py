"""원화의 다섯 방향을 여관 주인의 512칸 격자에 옮긴다. 좌우는 같은 그림을 뒤집는다."""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

from fit3 import body, clean, frames, palette, read

ART = Path(__file__).resolve().parents[2] / 'art/player/wardrobe'
ANGLES = ('front', 'front-right', 'right', 'back-right', 'back')
READY = Path(__file__).resolve().parents[2] / 'dev/img/innkeeper/039-black-knot-dress'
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
    cols = np.rint(np.linspace(0, width, 5 if source in ('trim', 'tailored') else 6)).astype(int)
    rows = np.rint(np.linspace(0, height, {'cuts': 4, 'waves': 5, 'fabric': 5, 'lace': 7, 'trim': 5, 'tailored': 5}[source])).astype(int)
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


def silver(a):
    """042의 금발 원화를 처음 정한 은빛으로 물들인다. 가닥의 명암은 그대로다."""
    a = a.copy()
    value = a[..., :3].astype(float) @ (.3, .59, .11)
    steps = (30, 90, 140, 185, 220, 250)
    tones = ((72, 62, 86), (134, 120, 150), (178, 165, 192), (219, 208, 226), (245, 238, 242), (255, 253, 246))
    a[..., :3] = np.stack([np.interp(value, steps, c) for c in zip(*tones)], -1).round()
    a[a[..., 3] == 0] = 0
    return a


def split(a, column):
    if column >= 3:
        return {'wear': a}
    # 정수리와 얼굴을 감싸는 부분만 앞에 놓는다. 턱 아래로 내려온 머리는 옷과 손 뒤로 간다.
    front = a.copy()
    window = Image.new('1', (512, 512))
    ImageDraw.Draw(window).polygon(OPENINGS[column], fill=1)
    front[np.array(window)] = 0
    front[296:] = 0
    clean(front, 80)
    pieces = {'wear': front}
    if a[296:, :, 3].any():
        pieces['behind'] = a
    return pieces


def hair(name, root=ART):
    number = name[:3]
    complete = [fit(root, number, i) for i in range(5)]
    if number == '042':
        complete = [silver(a) for a in complete]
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


# 굵은 무늬와 단추가 손톱만 한 화면에서도 읽히도록 같은 옷본에 방향별 원단을 놓는다.
TAILORED = ('008-brown-plaid-off-shoulder', '048-mocha-cape', '055-night-dress', '039-black-knot-dress')
MITTENS = '050-ivory-gloves'
TRIM = (MITTENS, '049-ivory-boots', '040-black-ankle-boots', '061-low-sneakers')
FABRIC = TAILORED + TRIM + ('059-track-jacket', '044-ribbon-cape', '045-white-dress', '060-faded-jeans')


def sample_cloth(root, name, pose):
    # 비스듬한 뒷모습은 등 솔기가 보이는 원단을 고른다. 앞·옆·뒤를 늘리지 않는다.
    col = ANGLES.index(pose.replace('left', 'right'))
    if name in TAILORED or name in TRIM:
        small = name in TRIM
        source, items = ('trim', TRIM) if small else ('tailored', TAILORED)
        row = items.index(name)
        # 상의와 원피스의 비스듬한 원화는 화면 왼쪽을, 신발은 오른쪽을 향한다.
        direction = (0, 1, 2, 3, 3)[col]
        if name == MITTENS:
            # 손을 내리면 손등이 바깥으로 돌아와 양쪽 모두 리본이 드러난다.
            direction = (0, 0, 2, 3, 3)[col]
        if name.startswith('008') and col == 1:
            direction = 0
        tile = cell(root, source, row, direction)
        if name in TAILORED and direction in (1,2):
            tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        height = (45, 62, 52, 44)[row] if small else (112, 124, 124, 129)[row]
        scale = height / tile.height
    elif name == '059-track-jacket':
        tile = cell(root, 'fabric', 3, col)
        scale = .745
    else:
        tile = cell(root, 'lace', 1 if name == '044-ribbon-cape' else 2, col)
        scale = .765
    # 작은 금속 단추와 신발 끈은 두 칸 단위로 남긴다.
    step = 2 if name in TRIM or name == '059-track-jacket' else 3
    size = tuple(round(v * scale / step) for v in tile.size)
    tile = tile.resize(size, Image.Resampling.BOX)
    a = np.array(tile.resize(tuple(v * step for v in size), Image.Resampling.NEAREST))
    if 'left' in pose:
        a = a[:, ::-1].copy()
    # 원화와 옷본의 외곽선이 이중으로 그려지지 않도록 안쪽 원단을 끝까지 잇는다.
    inner = nd.binary_erosion(a[..., 3] > 124, iterations=4 if name not in TRIM else 3)
    if name in TRIM:
        inner &= a[..., :3].sum(-1) > 130
    if name in (MITTENS, '049-ivory-boots'):
        inner &= a[..., :3].sum(-1) > 340
    distance, index = nd.distance_transform_edt(~inner, return_indices=True)
    cloth = a[tuple(index)][..., :3]
    # 소매 끝처럼 옷본이 넓은 자리에 가장 가까운 체크 한 칸이 줄무늬처럼 번지지 않게 한다.
    # 안쪽 원단의 색만 사용하며 리본과 단추가 있는 영역은 그대로 둔다.
    if name in TAILORED or name in TRIM:
        margin = (distance > 1)
        if name.startswith('055'):
            # 금단추와 흰 레이스는 제자리에만 두고 빈자리는 보랏빛 천으로 잇는다.
            r, b = a[..., 0].astype(int), a[..., 2].astype(int)
            plain = inner & (a[..., :3].sum(-1) < 400) & (b > r - 12)
            index = nd.distance_transform_edt(~plain, return_distances=False, return_indices=True)
            cloth[margin] = a[tuple(index)][..., :3][margin]
        smooth = nd.gaussian_filter(cloth.astype(float), (3, 3, 0))
        cloth[margin] = smooth[margin].round()
    return cloth


def blacken(rgb):
    """이름이 검은 옷인 039와 040의 자줏빛을 먹색으로 옮긴다. 명암, 흰 단추와 은색 죔쇠, 장미는 남긴다."""
    rgb = rgb.astype(float)
    value = rgb @ (.3, .59, .11)
    # 천은 어둡게 누르고 흰 장식은 원래 밝기까지 이어 준다.
    shade = np.interp(value, (0, 30, 60, 100, 150, 255), (12, 24, 42, 72, 150, 255))
    out = shade[..., None] * (.96, .95, 1.12)
    rose = (rgb[..., 0] - rgb[..., 2] > 34) & (rgb[..., 0] - rgb[..., 1] > 60) & (value > 70)
    out[rose] = rgb[rose]
    return np.clip(np.rint(out), 0, 255).astype('uint8')


def neckline(frame, name, angle):
    """쇄골이 드러나는 옷은 양끝을 그대로 두고 가운데 천만 턱 쪽으로 조금 올린다."""
    on = frame[..., 3] > 0
    ys, xs = np.nonzero(on)
    if not len(ys):
        return
    move = frame.shape[0] != 512
    if name.startswith('008'):
        # 어깨선 위의 살을 넘어갈 수 없도록 목 아래에 있는 옷의 중심 폭 안에서만 잇는다.
        center = (xs.min()+xs.max())//2
        if move:
            center = 128 if angle == 'front' else 114
        top = ys.min()
        x = np.arange(on.shape[1])
        rise = np.clip((54 - abs(x-center))//2, 0, 10)
        y = np.arange(on.shape[0])[:, None]
        fill = (y >= on.argmax(0)-rise) & (y < on.argmax(0)) & (y >= top-10)
        if not move:
            fill &= body(angle)[..., 3] > 0
        frame[fill] = (81, 47, 39, 255)
    if not move and angle.startswith('front') and name.startswith(('039','044','048','055','059')):
        # 깃의 뒷단이 턱선을 침범하지 않게 한다.
        frame[:301] = 0


def stitch(frame, cloth, moving, anchor, badges, offset):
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
    u, v = x - center + w // 2 - offset, y - hem + h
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


@lru_cache(None)
def side_shoe(root, name):
    """옆으로 길게 보이는 신발의 원화. 오른쪽을 향한다. 발목 구멍과 외곽선은 뺀다."""
    a = np.array(cell(root, 'trim', TRIM.index(name), 2))
    h, w = a.shape[:2]
    on = nd.binary_erosion(np.pad(a[..., 3] > 124, 1), iterations=7)[1:-1, 1:-1]
    cols = np.flatnonzero(on.any(0))
    top = on.argmax(0)
    # 목 안쪽의 어두운 구멍은 발이 들어가 보이지 않는다.
    mouth = {'049': .17, '040': .17, '061': .24}[name[:3]]
    top = np.maximum(top, np.where(np.arange(w) < w * .62, round(h * mouth), 0))
    bottom = h - 1 - on[::-1].argmax(0)
    return a[..., :3].astype(float), cols[0], cols[-1], top, bottom


def wrap_shoe(zone, root, name, flip, far):
    """원화를 발 모양에 맞춰 앞코부터 뒤꿈치까지 이어 그린다. 모자란 자리를 이웃 색으로 번지게 채우지 않는다.

    far는 옆모습에서 뒤쪽 발의 앞코가 차지하는 비율이다. 가까운 신발 뒤로 같은 신발의 앞코를 놓는다.
    """
    shape = zone[:, ::-1] if flip else zone
    art, first, last, tops, bottoms = side_shoe(root, name)
    h, w = shape.shape
    out = np.zeros((h, w, 3))
    near = w * (1 - far)
    seam = np.zeros((h, w), bool)
    high = shape.argmax(0)
    low = h - 1 - shape[::-1].argmax(0)
    y, x = np.nonzero(shape)
    # 신발 끈과 죔쇠가 뭉개지지 않게 두 칸씩 묶고 그 안의 네 점을 평균낸다.
    bx, by = x // 2 * 2, y // 2 * 2
    total = np.zeros((len(y), 3))
    for dx in (.5, 1.5):
        for dy in (.5, 1.5):
            px, py = np.minimum(bx + dx, w - 1), by + dy
            behind = px >= near
            t = np.where(behind, 1 - (w - px) / near, px / near)
            u = np.rint(first + t.clip(0, 1) * (last - first)).astype(int)
            column = px.astype(int)
            span = np.maximum(1, low[column] - high[column])
            v = ((py - high[column]) / span).clip(0, 1)
            v = np.rint(tops[u] + v * (bottoms[u] - tops[u])).astype(int)
            total += art[v, u]
    out[y, x] = total / 4
    if far:
        seam[:, max(0, int(near) - 1):int(near) + 2] = True
        seam &= shape
    return (out[:, ::-1], seam[:, ::-1]) if flip else (out, seam)


def footwear(frame, cloth, name, angle, root=ART):
    """신발과 손목의 옷본이 맞닿아도 앞코와 바닥 선을 한 짝씩 맞춘다."""
    mittens = name == MITTENS
    mask = frame[..., 3] > 0
    parts, _ = nd.label(mask, np.ones((3, 3), bool))
    ch, cw = cloth.shape[:2]
    for index, (ys, xs) in enumerate(nd.find_objects(parts), 1):
        area = parts[ys, xs] == index
        if area.sum() < 60:
            continue
        h, w = area.shape
        together = w >= (73 if mittens else 95) and angle not in ('right', 'left')
        # 신발 위쪽이 붙은 사선 그림은 발목 사이의 골을 기준으로 나눈다.
        split = w // 2
        if together and not mittens:
            gap = (~area[:max(1, h//2)]).sum(0)
            gap[:w//3] = gap[-(w//3):] = 0
            between = np.flatnonzero(gap == gap.max())
            if gap.max() > h//6:
                split = int(np.median(between))
            split += -3 if 'right' in angle else 3 if 'left' in angle else 0
        for start, end in ([(0, split), (split, w)] if together else [(0, w)]):
            zone = area[:, start:end]
            y, x = np.nonzero(zone)
            if not len(x):
                continue
            left = xs.start + (start+end)//2 < frame.shape[1]//2
            reverse = left and (mittens or angle in ('front', 'back'))
            patch = cloth[:, ::-1] if reverse else cloth
            # 손목은 소매 뒤에 들어가고 금실과 리본은 손등에 남는다.
            v = y - y.max() + ch-1 - (3 if mittens else 0)
            u = x + (cw - (end-start))//2
            if not mittens and 'front-' in angle:
                # 발목은 몸의 중심선과 다르다. 발목 아래에 신발 끈이 오게 맞춘다.
                ankle = np.flatnonzero(zone[h//4])
                if len(ankle):
                    anchor = cw * (.67 if 'left' in angle else .33)
                    u = x + round(anchor - ankle.mean())
            elif not mittens and angle in ('left', 'right'):
                u += (end-start-cw)//2 * (1 if angle=='left' else -1)
            rgb = patch[v.clip(0, ch-1), u.clip(0, cw-1)].copy()
            seam = np.zeros(len(y), bool)
            if not mittens and angle not in ('front', 'back') and end - start > cw * 1.2:
                # 옆과 비스듬한 방향에서는 발이 원화보다 길다.
                side = angle in ('left', 'right')
                long, line = wrap_shoe(zone, root, name, 'left' in angle, .2 if side else 0)
                rgb = long[y, x].round().astype('uint8')
                seam = line[y, x]
            inner = nd.distance_transform_cdt(np.pad(zone, 1), metric='chessboard')[1:-1, 1:-1]
            edge = (inner[y, x] <= 3) | seam
            if name.startswith('061'):
                # 트랙 원본의 검은 캔버스와 흰 바닥 색을 쓴다.
                value = rgb.astype(float).mean(1)
                rgb[:] = np.clip((value[:, None] - 65) * (1.20,1.25,1.30) + (15,17,19), 0, 255)
            if name.startswith('040'):
                rgb[:] = blacken(rgb)
            ink = (19, 16, 24) if name.startswith(('040','061')) else (36, 23, 34)
            rgb[edge] = rgb[edge]//10 + ink
            frame[ys, xs][:, start:end][y, x, :3] = rgb


def finish_cloth(frame, name, slot):
    """목밑 그늘과 옷단, 접힌 부분의 밝기를 한 팔레트에 맞춘다. 옷본 밖은 칠하지 않는다."""
    mask = frame[..., 3] > 0
    y, x = np.nonzero(mask)
    if not len(x):
        return
    # 바지 길이는 옷본 그대로 둔다. 열마다 밑단을 잘라 올리면 옆모습의 비스듬한 단이 뜯긴다.
    # 머리카락의 3칸 도트에 맞춰 넓은 단색 천에도 그늘과 반사광을 한 단씩 둔다.
    lo, hi, start, end = y.min(), y.max()+1, x.min(), x.max()+1
    tile = mask[lo:hi, start:end]
    dist = nd.distance_transform_edt(np.pad(tile, 1))[1:-1, 1:-1]
    depth = dist[y-lo, x-start]
    rgb = frame[y, x, :3].astype(float)
    bright = rgb.mean(1)
    if name not in FABRIC or name.startswith('060'):
        # 샘플은 원래 윤곽과 작은 단추, 자수를 건드리지 않는다.
        sy, sx = y//3*3+1, x//3*3+1
        sample = frame[np.minimum(sy,len(mask)-1), np.minimum(sx,mask.shape[1]-1), :3]
        core = (depth > 4) & (np.abs(sample.mean(1)-bright)<46)
        rgb[core] = .23*rgb[core] + .77*sample[core]
    edge = depth <= 3
    near = (depth > 3) & (depth <= 6)
    # 어깨에는 턱 아래로 떨어지는 그늘을 두고 짙은 먹선에는 머리의 자줏빛을 조금 섞는다.
    if slot in ('top','onepiece','outer'):
        center = (start + end)//2
        dark = ((y - lo < 9) & (abs(x-center) < 47)) | (y >= hi-6)
        rgb[dark] *= (.84, .77, .82)
    rgb[near] = rgb[near] * (.85, .78, .84) + (6, 3, 5)
    rgb[edge] = rgb[edge]*.15 + (39, 24, 39)
    if name not in FABRIC or name.startswith('060'):
        lit = (depth >= 7) & (depth < 10) & (x < (start+end)//2) & (bright>62)
        rgb[lit] = rgb[lit]*.83 + (41, 36, 36)
    frame[y, x, :3] = np.clip(np.rint(rgb),0,255).astype('uint8')


def puff_pattern(pose):
    """055의 옆모습과 동작에 쓰는 옷본. 케이프처럼 벌어진 어깨 대신 봉긋한 소매가 같은 039를 쓴다.

    039를 먼저 내보내야 한다. 소매의 명암만 보랏빛으로 옮긴다.
    """
    a = read(READY / f'wear-{pose}.webp')
    value = a[..., :3].astype(float) @ (.3, .59, .11)
    tones = ((30, 14, 38), (74, 38, 96), (128, 74, 156), (196, 158, 214))
    a[..., :3] = np.stack([np.interp(value, (20, 50, 90, 170), c) for c in zip(*tones)], -1).round()
    a[a[..., 3] == 0] = 0
    return a


def dress(name, layers, root=ART, slot=None):
    """서 있는 그림, 소매, 움직이는 옷과 아이콘을 한 벌로 맞춘다. 가림판은 그대로 쓴다."""
    if slot is None:
        slot = {'048':'onepiece','055':'onepiece','059':'top','060':'bottom'}.get(name[:3])
    poses = ('front', 'front-left', 'front-right', 'left', 'right', 'back-left', 'back-right', 'back')
    cloth = {}
    if name in FABRIC and not name.startswith('060'):
        cloth = {pose: sample_cloth(root, name, pose) for pose in poses}
    for key, source in layers.items():
        if not key.startswith('wear-'):
            continue
        a = read(source) if isinstance(source, Path) else source.copy()
        pose = key[5:]
        if name.startswith('055') and (pose in ('left', 'right') or pose not in poses):
            a = puff_pattern(pose)
        angle = pose if pose in poses else 'front' if pose == 'dance' else 'front-right'
        for frame in frames(a):
            if name in TRIM:
                footwear(frame, cloth[angle], name, angle, root)
                continue
            if cloth:
                neckline(frame, name, angle)
                badges = name == '059-track-jacket' and angle.startswith('front')
                offset = 0
                if angle.startswith('front-'):
                    # 사선은 소매를 뺀 몸 중심에 단추와 리본을 맞춘다.
                    shift = {'008': 8, '039': -6, '048': -6, '055': -7}.get(name[:3], 0)
                    offset = shift if 'right' in angle else -shift
                stitch(frame, cloth[angle], pose not in poses, 128 if angle == 'front' else 114, badges, offset)
            finish_cloth(frame, name, slot)
            if name.startswith('039'):
                on = frame[..., 3] > 0
                frame[on, :3] = blacken(frame[on, :3])
        layers[key] = a
    palette([a for key, a in layers.items() if key.startswith('wear-')])
    if name.startswith('055'):
        layers['over-dance'] = read(READY / 'over-dance.webp')
    # 만세를 할 때 손 앞으로 다시 그리는 소매도 같은 장면의 같은 픽셀을 쓴다.
    if 'over-dance' in layers:
        over = layers['over-dance']
        over = read(over) if isinstance(over, Path) else over.copy()
        mask = (over[..., 3] > 0) & (layers["wear-dance"][..., 3] > 0)
        over[mask] = layers['wear-dance'][mask]
        layers['over-dance'] = over
    # 내보낼 때 떨어진 실밥을 거르는 정면 옷과 아이콘의 자르는 범위도 똑같아야 한다.
    icon = Image.fromarray(clean(layers['wear-front'].copy(), 32 if slot == 'bottom' else 16))
    layers['icon'] = np.array(icon.crop(icon.getbbox()))


def exposed_skin(target):
    """목 아래와 맨손의 명암만 따로 만든다. 팔을 가리는 소매와 장갑이 이 위에 놓인다."""
    layers = {}
    for file in sorted((target / MITTENS).glob('wear-*.webp')):
        pose = file.stem[5:]
        original = read(target / 'light' / f'body-{pose}.webp')
        gloves = read(file)
        cast = np.zeros_like(original)
        for out, scene, glove in zip(frames(cast), frames(original), frames(gloves), strict=True):
            skin = (scene[..., 3] > 0) & (scene[..., :3].sum(-1) > 200)
            if not skin.any():
                continue
            if len(out) == 512:
                # 턱선 바로 밑의 본판 명암에서 시작해 어깨 쪽으로 갈수록 옅게 한다.
                y, x = np.ogrid[:512,:512]
                neck = skin & (y >= 298) & (y < 329) & (abs(x-256) < 58)
                out[neck] = (142, 63, 73, 19)
                out[neck & (y < 316)] = (142, 63, 73, 41)
                out[neck & (y < 307)] = (97, 41, 60, 62)
            # 팔과 몸이 붙은 곳을 넘지 않게 같은 순간의 손목 본을 쓴다.
            parts, _ = nd.label(glove[..., 3] > 0, np.ones((3,3), bool))
            for i, box in enumerate(nd.find_objects(parts), 1):
                hand = (parts[box] == i) & skin[box]
                if hand.sum() < 100:
                    continue
                h, w = hand.shape
                y, x = np.ogrid[:h, :w]
                # 주먹의 둥근 부분만 살리고 손목에 직선 경계가 생기지 않게 한다.
                depth = nd.distance_transform_edt(np.pad(hand, 1))[1:-1, 1:-1]
                palm = hand & (y > h//3)
                out[box][palm & (depth <= 8)] = (142, 63, 73, 41)
                out[box][palm & (depth <= 4)] = (97, 41, 60, 62)
                out[box][palm & (depth >= 12) & (x < w*.58) & (y < h*.70)] = (255, 250, 233, 41)
        layers['cast-' + pose] = cast
    return layers
