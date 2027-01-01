"""표정을 입었을 때만 쓰는 공통 얼굴선. 몸과 동작은 기존 그림을 쓴다."""
from functools import lru_cache

import numpy as np
from PIL import Image
from scipy import ndimage as nd

OPEN_EARS = ('023-black-fringe', '037-ring-braids', '046-pearl-curls')
TONES = ('charcoal', 'light', 'pale', 'pearl')
ANGLES = ('front', 'front-right', 'right', 'front-left', 'left')
# 진주빛 원본 전체를 딱 한 번 평행이동한다. 눈, 입, 귀, 턱의 상대 위치는 그대로다.
PEARL_OFFSET = (-1, 9)


@lru_cache(None)
def source(folder, name):
    with Image.open(folder.parent / name) as image:
        return np.asarray(image.convert('RGBA'))


def pearl_layer(folder):
    original = source(folder, 'pearl/ready/047-pearl-eyes/wear-front-right.webp')
    # 먼 눈 끝에 붙은 검은 볼 선은 공통 겹에 한 번만 둔다.
    layer = original.copy()
    layer[216:261, 336:345] = 0
    dx, dy = PEARL_OFFSET
    return np.roll(layer, (dy, dx), axis=(0, 1))


def diagonal(out, folder, ink, skin, shade):
    """진주빛 원화에 함께 남아 있는 둥근 본판 선과 도트 선 중 도트 선을 취한다."""
    ref = source(folder, 'pearl/ready/pearl/body-front-right.webp')
    dx, dy = PEARL_OFFSET
    # 귀 위쪽은 원래 두상에 연결한다. 원본 귀의 열린 부분은 앞머리 아래로 들어간다.
    out[188:240, 116:171] = skin
    out[240:300] = 0
    out[240:258, 122:335] = skin
    out[225:258, 335:] = 0
    out[225:258, 335:344] = ink
    out[225:240, 331:335] = skin
    # 각 줄의 양 끝은 원본의 먹선, 안쪽은 선택한 페인트로 채운다.
    # 턱의 마지막 줄에서만 목 뒤 그늘을 잇는다.
    for y, left, inner, outer, right in (
        (249, 135, 150, 336, 345), (255, 150, 162, 336, 345),
        (261, 180, 189, 330, 336), (267, 189, 201, 324, 330),
        (273, 201, 213, 312, 324), (279, 213, 240, 297, 312),
        (285, 240, 297, 297, 297),
    ):
        row = out[y+dy:y+dy+6]
        row[:, left+dx:inner+dx] = ink
        row[:, inner+dx:outer+dx] = skin
        row[:, outer+dx:right+dx] = ink
    out[294:300, 224:229] = ink
    out[294:300, 229:239] = shade
    # 047의 귓바퀴와 그 안쪽 한 획을 원본 크기로 오린다.
    ear = np.zeros((512, 512), bool)
    for y, left, right in ((189,129,150), (195,123,156), (201,117,156),
                           (207,117,156), (213,117,156), (219,117,156),
                           (225,117,162), (231,117,162), (237,123,162),
                           (243,123,162), (249,135,162), (255,150,162)):
        part = ref[y:y+6, left:right]
        dest = np.s_[y+dy:y+dy+6, left+dx:right+dx]
        out[dest] = np.where(part[..., :1] == 4, ink, skin)
        ear[dest] = True
    out[237:252, :122] = 0
    out[237:252, 116:122] = ink
    out[252:258, 122:134] = ink
    out[258:264, 161:167] = ink
    out[264:270, 161:167] = 0
    out[264:270, 167:179] = ink
    # 귀를 드러내는 머리는 귓불과 뺨 사이의 머리 한 겹만 걷는다.
    ear[219:270, 149:179] = True
    ear[231:252, 116:122] = True
    ear[252:258, 122:134] = True
    # 옆머리를 넘긴 머리에서는 반대쪽 눈꼬리와 이어진 뺨 선도 머리 앞으로 나온다.
    ear[225:270, 335:344] = True
    return ear & (out[..., 3] > 0)


def jaw(out, folder, pose, ink, skin):
    """정면과 옆면은 트랙 시트의 양 볼, 턱을 한 줄씩 원위치에서 분리한다."""
    ref = source(folder, f'track/ready/058-brown-eyes/wear-{pose}.webp')
    line = (ref == (11, 3, 2, 255)).all(-1)
    # 눈, 입과 턱선의 먹색이 같다. 서로 닿지 않는 바깥쪽 선의 범위만 읽는다.
    front = pose == 'front'
    start, end = (250, 302) if front else (261, 300)
    if front:
        line[:270, 171:341] = False
        line[270:292, 211:301] = False
    else:
        line[:279, 206:323] = False
        line[279:291, 242:305] = False
        line[279:291, 323:] = False
        line[285:291, 317:] = False
        out[253:261, 332:] = 0
        out[253:261, 332:338] = ink
    for y in range(start, end):
        xx = np.flatnonzero(line[y])
        left, right = xx[0], xx[-1]+1
        # 정면 귀의 바깥은 남기고 턱 아래에 원래 목을 연결한다.
        if front and y < 264:
            out[y, 152:360] = 0
        else:
            out[y] = 0
        if not front and y >= 291:
            out[y, 222:267] = out[302, 222:267]
        out[y, left:right] = skin
        out[y, line[y]] = ink


def soften(out, pose, ink, skin, shade):
    """원화의 외곽과 안쪽에 있는 같은 먹선을 본판의 명암으로 분리한다."""
    start = {'front': 250, 'right': 253, 'front-right': 198}[pose]
    part = out[start:302]
    line = (part == ink).all(-1)
    ys, xs = np.ogrid[start:302, :512]
    if pose == 'front-right':
        # 047의 눈꼬리와 뺨이 이어지는 원본 405칸은 보존한다.
        line &= ~((xs >= 335) & (ys >= 225) & (ys < 270))
    # 한 칸 두께의 선이 턱의 모서리에서만 두꺼워지지 않도록 안쪽 계단의 색을 나눈다.
    # 턱 바로 밑의 목은 선의 두께에 포함하지 않는다.
    solid = part[...,3] != 0
    if pose == 'right':
        solid[291-start:,222:267] = False
    elif pose == 'front-right':
        solid[294-start:,:239] = False
    distance = nd.distance_transform_cdt(np.pad(solid, 1), metric='chessboard')[1:-1,1:-1]
    def mix(a, b, t):
        return np.rint(a * (1-t) + b * t).astype('uint8')
    part[line] = mix(ink, shade, .14)
    part[line & (distance >= 4)] = mix(ink, shade, .38)
    part[line & (distance >= 6)] = mix(ink, shade, .51)
    if pose == 'front-right':
        inside = (xs >= 128) & (xs < 171) & (ys >= 210) & (ys < 252)
        part[line & inside] = mix(ink, shade, .32)
        part[(part == skin).all(-1) & inside & (distance >= 7)] = mix(skin, shade, .64)


def portrait(base, folder, angle):
    """원본 몸에 공통 얼굴선만 교체한다. 왼쪽은 같은 그림을 뒤집고 좌표를 바꾸지 않는다."""
    reverse = angle in ('front-left', 'left')
    pose = angle.replace('left', 'right')
    out = (base[:, ::-1] if reverse else base).copy()
    # 팔레트의 세 색을 본판의 이마, 머리 바깥 선, 목에서 읽는다.
    skin, shade = out[200, 256].copy(), out[303, 256].copy()
    top = out[80:180][out[80:180, :, 3] > 0]
    ink = top[top[:, :3].sum(1).argmin()].copy()
    reveal = None
    if pose == 'front-right':
        reveal = diagonal(out, folder, ink, skin, shade)
    else:
        jaw(out, folder, pose, ink, skin)
    soften(out, pose, ink, skin, shade)
    if reverse:
        out = out[:, ::-1].copy()
        if reveal is not None:
            reveal = reveal[:, ::-1].copy()
    return out, reveal


@lru_cache(None)
def hairline(folder, reverse):
    """트랙 코디의 이마 윗선만 눈과 같은 격자에서 읽는다. 머리 아래의 살에만 쓴다."""
    ref = source(folder, 'track/source.png')
    xs = [161,165,169,172,176,179,183,186,190,194,197,200,203,207,
          212,216,219,223,226,230,233,237,241,244,248,251]
    ys = [89,92,96,99,103,106,110,113,117,120,124]
    tile = ref[np.ix_(ys, xs)].copy()
    tile[tile[..., :3].mean(-1) > 160] = 0
    # 어두운 모근만 줄이고 원래 그림의 흰 피부와 눈썹은 가져오지 않는다.
    mask = tile[...,3] != 0
    palette = Image.fromarray(tile[mask, :3][None]).quantize(16)
    tile[mask, :3] = np.asarray(palette.convert('RGB'))[0]
    layer = np.zeros((512,512,4), 'uint8')
    layer[117:172,172:302] = tile.repeat(5, 0).repeat(5, 1)
    return layer if reverse else layer[:, ::-1].copy()


def chestnut_ear(folder, body, tone, reverse, hair):
    """밤빛 긴 머리의 틈으로 보이는 귓바퀴. 트랙의 눈과 같은 격자와 원점이다."""
    ref = source(folder, 'track/source.png')
    origin = body[:, ::-1] if reverse else body
    ink, skin, shade = origin[231, 335], origin[200, 256], origin[303, 256]
    xs = [262,265,269,273,276,280,283,287,291,294,298,301,304]
    ys = [156,159,163,166,170,174,177,181,184,188,191]
    ear = ref[np.ix_(ys, xs)].copy()
    value = ear[..., :3].mean(-1)
    if tone != 'pale':
        ear[value > 200] = skin
        ear[(value <= 200) & (value >= 72)] = shade
    ear[value < 72] = ink
    # 원화의 갈색 머리와 목은 제외한다.
    spans = [(6,11),(5,11),(5,12),(6,12),(6,12),(6,12),
             (5,11),(4,10),(3,10),(3,8),(3,6)]
    for row, (left, right) in zip(ear, spans, strict=True):
        row[:left] = row[right:] = 0
    layer = np.zeros_like(body)
    layer[212:267, 135:200] = ear[:, ::-1].repeat(5, 0).repeat(5, 1)
    if reverse:
        layer = layer[:, ::-1].copy()
    edge = hairline(folder, reverse)
    reveal = (edge[...,3] != 0) & (hair[...,3] == 0) & (body[...,3] == 255)
    layer[reveal] = edge[reveal]
    return layer


def frames(target, folder, tone):
    layers = {}
    for angle in ANGLES:
        with Image.open(target / tone / f'body-{angle}.webp') as image:
            body = np.asarray(image.convert('RGBA'))
        shaped, reveal = portrait(body, folder, angle)
        layers['body-'+angle] = shaped
        if angle in ('front', 'front-right'):
            # 동작의 목과 몸은 따로 있는 시트에 있으므로 여기서는 머리만 쓴다.
            head = shaped.copy()
            if angle == 'front-right':
                head[294:300, :239] = 0
            head[302 if angle == 'front' else 300:] = 0
            layers['head-'+angle] = head
        if reveal is not None:
            ear = np.zeros_like(body)
            ear[reveal] = shaped[reveal]
            layers['ear-'+angle] = ear
            with Image.open(target / '057-chestnut-hair' / f'wear-{angle}.webp') as image:
                hair = np.asarray(image.convert('RGBA'))
            layers['temple-'+angle] = chestnut_ear(folder, shaped, tone, angle == 'front-left', hair)
    return layers
