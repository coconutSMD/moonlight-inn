"""기존 겹 그림을 512칸 여관 주인의 몸에 맞춘다. 원본은 그대로 보관한다."""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree

DOTS = Path(__file__).resolve().parents[2] / 'art/player/base3/dots'
CELL = (232, 256)
Y = np.arange(512)[:, None]
NEIGHBORS = np.ones((3, 3), bool)


def read(path):
    with Image.open(path) as image:
        return np.array(image.convert('RGBA'))


@lru_cache(None)
def body(pose):
    return read(DOTS / 'light' / f'stand-{pose}.webp')


def clean(a, limit=16):
    """옷에서 떨어진 작은 마네킹 잔여물만 거른다. 빈 동작 칸은 그대로 둔다."""
    labels, _ = nd.label(a[..., 3], NEIGHBORS)
    counts = np.bincount(labels.ravel())
    counts[0] = limit + 1
    a[counts[labels] <= limit] = 0
    return a


def expression(a, pose):
    # 귀와 턱의 먹선, 목에는 표정의 볼터치도 닿지 않는다.
    b = body(pose)
    skin = (b[..., 3] > 0) & (b[..., :3].sum(-1) > 200)
    a[~skin | (Y >= 292)] = 0
    return a


def finish(a, slot, pose):
    """export3의 서 있는 그림과 동작 시트에 같은 검사를 적용한다."""
    if slot == 'face':
        return expression(a.copy(), pose)
    if slot not in ('top', 'bottom', 'outer', 'onepiece', 'shoes'):
        return a
    a = a.copy()
    for cell in frames(a):
        # 바지 발밑에 남은 한 줄은 최대 28칸이다.
        clean(cell, 32 if slot == 'bottom' else 16)
    return a


def frames(a):
    if a.shape[:2] == (512, 512):
        yield a
        return
    h, w = CELL
    for y in range(0, len(a), h):
        for x in range(0, a.shape[1], w):
            yield a[y:y+h, x:x+w]


def cover_waist(sheet, fitting):
    """하의가 몸보다 좁은 장면에서 옆선 안쪽의 천을 이어 댄다. 몸 겹은 한 칸도 지우지 않는다."""
    out = sheet.copy()
    for cloth, guide in zip(frames(out), frames(fitting)):
        on = cloth[..., 3] > 0
        extra = (guide[..., 3] > 0) & ~on
        if not extra.any() or not on.any():
            continue
        # 각 프레임 안의 옆선만 움직인다. 주머니와 무늬는 원본 위치에 남긴다.
        full = on | extra
        margin = nd.binary_dilation(extra, iterations=3) & full
        lining = nd.binary_erosion(on, iterations=4)
        if lining.any():
            nearest = nd.distance_transform_edt(~lining, return_distances=False, return_indices=True)
            cloth[margin] = cloth[tuple(nearest[:, margin])]
        rim = margin & ~nd.binary_erosion(full, iterations=3)
        colors = cloth[on]
        cloth[rim] = colors[colors[:, :3].sum(-1).argmin()]
    return out


def fit_eyes(a, pose, number):
    if number in ('054', '058'):
        # 턱선과 눈·입이 같은 먹색이다. 턱 아래까지 이어지는 덩어리만 걷고 속눈썹을 남긴다.
        color = (5, 5, 5) if number == '054' else (11, 3, 2)
        ink = (a[..., :3] == color).all(-1)
        labels, _ = nd.label(ink, NEIGHBORS)
        jaw = np.unique(labels[292:][ink[292:]])
        a[np.isin(labels, jaw)] = 0
        if number == '058':
            return expression(clean(a, 38), pose)
    else:
        # 진주빛의 눈과 입이 앞머리 밑으로 오도록 기존 표정의 높이에 맞춘다.
        a = np.roll(a, 12 if pose == 'front' else 6, axis=0)
        if pose == 'front':
            a = np.roll(a, 6, axis=1)
            # 정면 원화 양쪽 볼 끝에 남은 마네킹의 선과 바탕색.
            x = np.arange(512)
            a[(Y > 247) & ((x < 184) | (x >= 334))] = 0
            a[(Y > 234) & (a[..., :3].min(-1) > 242) & (abs(x-256) < 37)] = 0
    # 눈·입을 따로 자르면 끝이 끊기므로 표정 전체를 한 번만 옮긴다.
    if pose != 'front':
        a = np.roll(a, 7 if 'left' in pose else -7, axis=1)
    return expression(clean(a), pose)


def cheek(a):
    # 선·눈동자·반짝임을 남기고 밝은 분홍색 화장만 피부색과 섞는다.
    r, g, b, alpha = a.astype(int).transpose(2, 0, 1)
    pink = (r >= 218) & (b >= 155) & (r - g >= 14) & (b > g) & (alpha > 0)
    a[pink, 3] = np.where(g[pink] > 195, 102, 153)


def gloves(pose, sample):
    """기본 손에서 손목 아래만 장갑 색으로 물들인다. 먼 팔도 몸 밖으로 커지지 않는다."""
    b = body(pose)
    skin = (b[..., 3] > 0) & (b[..., :3].sum(-1) > 200)
    # 팔과 몸통은 먹선으로 나뉜다. 사선에서 몸 뒤에 가려진 손도 포함한다.
    regions, _ = nd.label(skin & (Y >= 350))
    hands = np.zeros_like(skin)
    seam = np.zeros_like(skin)
    for i, (ys, xs) in enumerate(nd.find_objects(regions), 1):
        if not (390 < ys.stop < 425 and xs.stop - xs.start > 22):
            continue
        end = ys.stop
        mask = (regions == i) & (Y >= end - 48)
        hands |= nd.binary_dilation(mask, structure=NEIGHBORS, iterations=5) & (Y >= end - 50)
        seam |= mask & (Y < end - 45)
    # 원본 아이보리와 옅은 분홍색을 손등과 그늘에 각각 쓴다.
    colors = sample[sample[..., 3] > 0, :3]
    white = colors[colors.sum(-1).argmax()]
    out = np.zeros_like(b)
    out[hands & (b[..., 3] > 0)] = (53, 36, 45, 255)
    out[hands & skin & ~seam] = (*white, 255)
    out[hands & skin & ((b[..., 1] < 170) | seam)] = (250, 216, 226, 255)
    return clean(out)


@lru_cache(4)
def pearl_sheet(folder, number):
    # 머리·눈·의상은 미리 축소해 둔 겹보다 큰 원화에 가는 끈과 반짝임이 더 남아 있다.
    return read(next(folder.glob(f'{number:02d}_*.png')))


def pearl_piece(folder, pose, guide):
    """큰 원화의 해당 방향을 자른다. 가로·세로에 같은 배율을 한 번만 적용한다."""
    number = int(folder.name[:3]) - 45
    source = pearl_sheet(folder.parent.parent, number)
    angle = pose.replace('left', 'right')
    row, col = divmod(('front', 'front-right', 'right', 'back-right', 'back').index(angle), 3)
    cell = source[row*512:(row+1)*512, col*512:(col+1)*512].copy()
    r, g, b = cell[..., :3].astype(int).transpose(2, 0, 1)
    cell[((r-g > 72) & (b-g > 72)) | ((g-r > 10) & (g-b > 10))] = 0
    clean(cell, 60)
    if 'left' in pose:
        cell = cell[:, ::-1]
    # 옷본의 중심과 길이만 참조하고 무늬·색은 원화에서 바로 가져온다.
    ys, xs = np.nonzero(guide[..., 3])
    x, y = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
    h = int(ys.max() - ys.min() + 1)
    if number == 3:
        x = 256 + (15 if 'left' in pose else -15 if 'right' in pose else 0)
        y, h = 361, 124
    tile = Image.fromarray(cell)
    tile = tile.crop(tile.getbbox())
    tile = tile.resize((round(h * tile.width / tile.height), h), Image.Resampling.BOX)
    image = Image.new('RGBA', (512, 512))
    image.paste(tile, (round(x - tile.width/2), round(y - h/2)))
    rgba = np.array(image)
    rgba[rgba[..., 3] < 128] = 0
    rgba[rgba[..., 3] > 0, 3] = 255
    return clean(rgba)


def mocha_skirt(a, pose):
    # 원피스의 양옆은 팔 뒤에 들어간다. 손목과 겹치는 곳의 원단만 걷어 낸다.
    pattern = read(DOTS / '045-white-dress' / f'stand-{pose}.webp')
    dst = (pattern[..., 3] > 0) & (Y >= 360)
    a[(Y >= 360) & ~dst] = 0
    # 밑단의 흰 레이스 아래로 작은 구멍이 생기지 않도록 안감을 댄다.
    lining = dst & (a[..., 3] == 0)
    if lining.any():
        white = (a[..., 1] > 218) & (Y >= 390)
        nearest = nd.distance_transform_edt(~white, return_distances=False, return_indices=True)
        a[lining] = a[tuple(nearest[:, lining])]
    edge = dst & ~nd.binary_erosion(pattern[..., 3] > 0, iterations=3)
    a[edge] = (47, 30, 41, 255)
    return a


def fit_skirt(a, pose, front):
    """045 옷본의 팔·허리 경계에 맞춰 원단을 오린다. 주름과 단추 간격은 원본 그대로 둔다."""
    pattern = read(DOTS / '045-white-dress' / f'stand-{pose}.webp')
    # 양쪽 팔 사이가 비는 옆모습은 등과 배에 해당하는 무늬를 따로 댄다.
    side = pose in ('left', 'right')
    flip = pose.endswith('left')
    if flip:
        a = a[:, ::-1].copy()
        pattern = pattern[:, ::-1]
    if side:
        a = np.roll(a, -17, axis=1)
    start = 357
    dst = (pattern[..., 3] > 0) & (Y >= start)
    # 옷본과 원단의 중앙, 밑단을 한 번만 맞춘다. 남는 시접은 재단하고 모자라는 곳은 안감으로 잇는다.
    panels = [(a.copy(), dst)]
    if side:
        back = np.arange(512) < 244
        panels = [(read(front.with_name('wear-back.webp')), dst & back),
                  (read(front), dst & ~back)]
    a[start:] = 0
    for src, panel in panels:
        lower = (src[..., 3] > 0) & (Y >= 376)
        ys, xs = np.nonzero(lower)
        x0 = (xs.min() + xs.max()) // 2
        col = np.nonzero(dst)[1]
        x1 = (col.min() + col.max()) // 2
        y0 = ys.max()
        dy = np.nonzero(dst)[0].max() - y0
        cloth = np.roll(src, (dy, x1-x0), axis=(0, 1))
        cloth[:start + dy] = 0
        a[panel] = cloth[panel]
        missing = panel & (cloth[..., 3] == 0)
        if missing.any():
            nearest = nd.distance_transform_edt(cloth[..., 3] == 0, return_distances=False, return_indices=True)
            a[missing] = cloth[tuple(nearest[:, missing])]
    edge = dst & ~nd.binary_erosion(pattern[..., 3] > 0, iterations=3)
    a[edge] = (33, 22, 55, 255)
    return a[:, ::-1].copy() if flip else a


def fit_boot(a, pose):
    """부츠 위로 튀어나온 검은 조각과 두 발 사이를 가로지르는 선을 없앤다."""
    a[:422] = 0
    # 부츠 윗선은 발목에 이어지고, 두 발이 벌어지는 방향은 사이를 비운다.
    foot = body(pose)
    ankle = (Y >= 422) & (Y < 444)
    leg = foot[..., 3] > 0
    boot = (a[..., 3] > 0) & nd.binary_dilation(leg, iterations=4)
    a[ankle & ~boot] = 0
    a[ankle & leg & ~boot] = (255, 251, 253, 255)
    edge = ankle & (a[..., 3] > 0) & ~nd.binary_erosion(a[..., 3] > 0, iterations=3)
    a[edge] = (48, 31, 43, 255)
    return a


def wave_ink(layers):
    """042의 앞뒤 머리를 합친 외곽에만 먹선을 입힌다. 두 겹이 나뉜 가로선은 보이지 않는다."""
    for key in layers:
        layers[key] = clean(layers[key].copy())
    for key, a in layers.items():
        if not key.startswith('wear-'):
            continue
        back = layers.get(key.replace('wear-', 'behind-'))
        on = a[..., 3] > 0
        if back is not None:
            on |= back[..., 3] > 0
        edge = on & ~nd.binary_erosion(on, iterations=3)
        for piece in (a, back):
            if piece is not None:
                piece[edge & (piece[..., 3] > 0), :3] = (91, 65, 84)


def hair_dots(a, pearl):
    """큰 도트의 경계만 고르게 잡고 3칸마다 머릿결과 바깥 먹선을 따로 입힌다."""
    on = a[..., 3] != 0
    if not on.any():
        return
    # 모량여관 머리의 3칸 격자로 색을 묶는다. 윤곽은 색과 분리해 반투명한 테두리가 생기지 않는다.
    step = 3
    dots = np.s_[1::step, 1::step]
    coverage = nd.gaussian_filter(on.astype('f'), 3.3)[dots]
    area = nd.gaussian_filter(on.astype('f'), 1.55)[dots]
    color = nd.gaussian_filter(a[..., :3].astype('f') * on[..., None], (1.55,1.55,0))[dots]
    color /= np.maximum(area[..., None], 1e-5)
    mask = coverage > .48
    if pearl:
        # 1칸보다 가는 끊어진 가닥이 귀와 어깨 옆에 뜨지 않도록 한다.
        mask = nd.binary_opening(mask, iterations=2)
        objects, _ = nd.label(mask, NEIGHBORS)
        mask &= np.bincount(objects.ravel())[objects] >= 30
    rim = mask & ~nd.binary_erosion(mask)
    # 정수리는 옅은 잿빛, 그늘은 머리색에 맞춘 짙은 먹색이다.
    ink = np.array([57, 39, 58] if pearl else [53, 41, 85])
    color = (color - 219) * 1.14 + 222
    color[rim] = ink + np.maximum(color[rim] - 103, 0) * .31
    small = np.zeros((*mask.shape, 4), np.uint8)
    small[mask, :3] = np.clip(color[mask], 0, 255).round()
    small[mask, 3] = 255
    a[:] = small.repeat(step, 0).repeat(step, 1)[:512, :512]
    clean(a, 100)


def resample(a, sigma, edge=None):
    """큰 격자의 계단을 줄인다. 투명한 바깥의 검은색이 섞이지 않게 색과 면적을 함께 평균낸다."""
    on = a[..., 3] > 0
    if not on.any():
        return
    # 시트의 인접한 장면끼리 색이 섞이거나 가장자리에 띠가 생기지 않게 한다.
    a[on & (a[..., :3].sum(-1) < 38), :3] = (38, 25, 38)
    area = nd.gaussian_filter(on.astype('f'), sigma, mode='constant')
    rgb = nd.gaussian_filter(a[..., :3].astype('f') * on[..., None], (sigma, sigma, 0), mode='constant')
    # 깃털은 한 칸이 커서 윤곽의 계단만 한 번 더 고른다. 안쪽 하이라이트는 남긴다.
    mask = area >= .48 if not edge else nd.gaussian_filter(on.astype('f'), edge) >= .47
    a[:] = 0
    a[mask, :3] = (rgb[mask] / np.maximum(area[mask, None], 1e-6)).round().clip(0, 255)
    a[mask, 3] = 255
    clean(a)


def palette(images):
    """방향과 동작이 바뀌어도 같은 색표를 쓰도록 서 있는 겹에서 48색을 뽑는다."""
    colors = np.concatenate([a[a[..., 3] > 0, :3] for a in images if a.shape[:2] == (512, 512)])
    sample = Image.fromarray(colors[None]).quantize(48, Image.Quantize.MEDIANCUT, kmeans=3)
    table = np.array(sample.getpalette()[:144], dtype='uint8').reshape(-1, 3)
    tree = cKDTree(table)
    for a in images:
        on = a[..., 3] > 0
        a[on, :3] = table[tree.query(a[on, :3])[1]]


def collection(folder):
    """겹 이름마다 그대로 쓸 원본 파일이나 옷본에 맞춘 픽셀을 돌려준다."""
    name = folder.name
    if name.startswith('056'):
        return {file.stem: file for file in folder.glob('*-*.webp')}
    layers = {}
    for file in sorted(folder.glob('*-*.webp')):
        part, pose = file.stem.split('-', 1)
        if name.startswith(('057', '059', '060', '061')):
            # 청바지용 몸 가림판은 옷을 맞추는 데만 쓰고, 재킷 소매 가림판은 그대로 쓴다.
            if part == 'cut' and name.startswith('060'):
                continue
            if part in ('wear', 'behind', 'over'):
                slot = {'057':'hair', '059':'top', '060':'bottom', '061':'shoes'}[name[:3]]
                a = read(file)
                cloth = a
                if slot == 'bottom' and (folder / f'cut-{pose}.webp').exists():
                    cloth = cover_waist(a, read(folder / f'cut-{pose}.webp'))
                fitted = clean(a.copy()) if slot == 'hair' else finish(cloth, slot, pose)
                layers[file.stem] = file if np.array_equal(a, fitted) else fitted
            else:
                layers[file.stem] = file
            continue
        if name == 'pearl':
            # 귀와 볼에 전용 먹선이 들어간 합성본 대신 기본 몸을 물들인 겹만 사용한다.
            if part in ('body', 'head') and pose not in ('walk', 'sweep', 'dance', 'archer'):
                continue
            part = {'bare': 'body', 'plain': 'head'}.get(part, part)
            layers[f'{part}-{pose}'] = file
            continue
        if part in ('cut', 'pearl', 'pale', 'solo'):
            continue
        a = read(file)
        if name.startswith(('046', '047', '048')) and a.shape[:2] == (512, 512):
            a = pearl_piece(folder, pose, a)
        if name[:3] in ('047', '054', '058'):
            a = fit_eyes(a, pose, name[:3])
        if a.shape[:2] == (512, 512):
            if name.startswith('050'):
                a = gloves(pose, a)
            elif name.startswith('048'):
                a = mocha_skirt(a, pose)
            elif name.startswith('055'):
                a = fit_skirt(a, pose, folder / 'wear-front.webp')
            elif name.startswith('049'):
                a = fit_boot(a, pose)
        layers[f'{part}-{pose}'] = np.ascontiguousarray(a)
    if name == 'pearl' or name.startswith(('057', '059', '060', '061')):
        return layers
    for key, a in layers.items():
        pose = key.split('-', 1)[1]
        for frame in frames(a):
            clean(frame)
            if name.startswith(('046', '052')):
                if key.startswith('wear-'):
                    # 정수리로 비치는 검은 두피의 가는 틈을 같은 머리카락의 인접 색으로 덮는다.
                    holes = (Y < 170) & (body(pose)[..., 3] > 0) & (a[..., 3] == 0)
                    if holes.any():
                        nearest = nd.distance_transform_edt(a[..., 3] == 0, return_indices=True)[1]
                        a[holes] = a[tuple(nearest[:, holes])]
                hair_dots(frame, name.startswith('046'))
            elif name.startswith('053'):
                resample(frame, .6, edge=1.35)
            elif not name.startswith('050') or a.shape[:2] != (512, 512):
                resample(frame, .6)
        if name.startswith(('047', '054', '058')):
            expression(a, pose)
    palette(list(layers.values()))
    if name.startswith(('047', '054', '058')):
        for a in layers.values():
            cheek(a)
    if name.startswith('050'):
        for key, a in layers.items():
            if a.shape[:2] != (512, 512):
                # 손을 쥐는 장면에도 장갑이 맨손의 경계 밖으로 나오지 않는다.
                skin = read(folder.parent / 'pearl' / (key.replace('wear-', 'body-') + '.webp'))
                a[skin[..., 3] == 0] = 0
                for cell in frames(a):
                    clean(cell)
    if name.startswith(('048', '055')):
        layers['over-dance'] = cuffs(layers['over-dance'])
    return layers


def cuffs(a):
    """만세를 할 때 맨손 위에 다시 얹는 소매는 주먹을 덮지 않는다."""
    glove = read(DOTS.parents[1] / 'pearl/ready/050-ivory-gloves/wear-dance.webp')
    hands = read(DOTS.parents[1] / 'pearl/ready/pearl/hands-dance.webp')
    out = a.copy()
    out[(glove[..., 3] > 0) & (hands[..., 3] > 0)] = 0
    return out
