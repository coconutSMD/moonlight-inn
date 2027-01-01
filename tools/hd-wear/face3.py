"""옷장의 표정 겹을 원본 도트 그대로 512칸 몸에 맞춘다.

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

from fit3 import body
import portrait3

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'art/player/wardrobe'
DIRECTIONS = ('front', 'front-left', 'front-right', 'left', 'right')


@dataclass(frozen=True)
class Face:
    # 원화의 왼눈과 오른눈 중심, 눈썹과 눈 사이 경계, 눈 중심, 입 중심.
    left: int
    right: int
    split: int
    eye: int
    lip: tuple
    # 가까운 눈, 먼 눈, 입의 배율. 각 조각마다 가로와 세로에 항상 같은 값을 쓴다.
    scale: float
    far: float
    mouth: float
    center: int = 233
    baseline: int = 270


# expressions-pixel.png의 순서. 윙크는 웃는 눈과 장밋빛 눈을 같은 쪽에 유지한다.
FACES = {
    '027-calm': Face(105, 274, 166, 226, (190, 282), .53, .39, .48, 236),
    '028-angry': Face(457, 630, 186, 222, (542, 275), .57, .415, .48, 235),
    '029-dazed': Face(805, 974, 149, 215, (889, 283), .59, .425, .44, 231),
    '030-kiss': Face(106, 271, 505, 570, (188, 620), .57, .445, .58, 235, 272),
    '031-cry': Face(457, 626, 506, 561, (539, 624), .58, .43, .49, 230),
    '032-hurt': Face(806, 970, 512, 564, (889, 623), .585, .49, .44, 235),
    '033-smile': Face(105, 267, 852, 908, (189, 968), .55, .43, .49, 233),
    '034-asleep': Face(458, 625, 866, 915, (541, 964), .55, .43, .53, 239),
    '035-fedup': Face(804, 975, 851, 910, (886, 964), .55, .42, .60, 235),
    '038-silver-glasses': Face(108, 269, 1191, 1254, (190, 1317), .59, .43, .46),
    '043-tongue': Face(456, 628, 1191, 1255, (543, 1311), .62, .45, .54, 230, 271),
    '054-violet-eyes': Face(803, 976, 1191, 1252, (889, 1317), .60, .44, .58, 234, 273),
    '036-wink': None,
    '047-pearl-eyes': None,
    '058-brown-eyes': None,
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


@lru_cache(None)
def expressions(folder):
    with Image.open(folder / 'expressions-pixel.png') as sheet:
        if sheet.mode != 'RGBA' or sheet.size != (1086, 1448):
            raise ValueError('표정 원화의 크기와 투명도를 확인하세요')
        return sheet.copy()


def lip_bounds(point):
    # 입꼬리와 양 볼의 경계. 홍조가 입 조각에 딸려 나오지 않게 한다.
    u, v = point
    dx, dy = {
        (188,620): (29,21), (539,624): (26,10), (889,623): (29,10),
        (543,1311): (32,20), (189,968): (24,21), (542,275): (25,20),
        (886,964): (13,14), (889,283): (18,20),
    }.get(point, (18,10))
    return u-dx, v-dy, u+dx, v+dy


@lru_cache(None)
def eyes(folder, mouth):
    sheet = expressions(folder).copy()
    sheet.paste((0,0,0,0), lip_bounds(mouth))
    return sheet


def piece(sheet, box, pivot, scale, part):
    """원화에서 정사각 표본을 읽는다. 반사광을 피부, 홍채와 한 색으로 섞지 않는다."""
    pitch = 3
    x0, y0, x1, y1 = box
    cx, cy = pivot
    step = pitch / scale
    left, top = int((cx - x0) / step), int((cy - y0) / step)
    w = left + int((x1 - cx) / step)
    h = top + int((y1 - cy) / step)
    region = (cx-left*step, cy-top*step, cx+(w-left)*step, cy+(h-top)*step)
    tile = np.array(sheet.resize((w, h), Image.Resampling.BOX, box=region))
    rgb = tile[..., :3].astype(float)
    alpha = tile[..., 3].astype(float)
    # 작은 반사광이 어두운 윗눈썹과 한 색으로 뭉개지지 않게 한다.
    if part == 'eye':
        samples = np.asarray(sheet.resize((w*3,h*3), Image.Resampling.BOX, box=region))
        lights = (samples[..., :3].min(-1) > 221) & (samples[..., 3] > 198)
        rgb[lights.reshape(h,3,w,3).sum((1,3)) >= 4] = 255
        blush = (rgb[..., 0] - rgb[..., 1] > 22) & (rgb[..., 0] > 205) & (alpha < 238)
        alpha[blush] *= .68
    if part == 'brow':
        alpha *= .65
    # 투명 여백의 잔여색 제거. 옅은 색으로 칠한 부분에만 피부가 비쳐 보이게 한다.
    alpha[alpha < (80 if part == 'mouth' else 50)] = 0
    alpha[alpha > 225] = 255
    tile[..., :3] = np.clip(rgb, 0, 255).astype('uint8')
    tile[..., 3] = alpha.astype('uint8')
    return Image.fromarray(tile).resize((w*pitch, h*pitch), Image.Resampling.NEAREST), left*pitch, top*pitch


def paste(dst, sheet, box, pivot, at, scale, part):
    image, dx, dy = piece(sheet, box, pivot, scale, part)
    dst.alpha_composite(image, (at[0]-dx, at[1]-dy))


def pearl_tint(layer):
    separate_skin(layer, (layer[..., 0] > 220) &
                  (layer[..., 0].astype('int16') - layer[..., 1] > 7))


def portrait_eyes(folder, track, original):
    if not track:
        layer = portrait3.pearl_layer(folder)
        if not original:
            pearl_tint(layer)
    else:
        layer = np.zeros((512, 512, 4), 'uint8')
        grid = track_grid(folder, original=original)
        layer[197:287, 185:340] = grid[:, ::-1].repeat(5, 0).repeat(5, 1)
    return layer


def from_portrait(folder, pose, track, original):
    """정면과 옆면도 사선의 눈썹과 홍채를 한 조각으로 쓴다. 뺨과 목은 제외한다."""
    if not track and pose == 'front':
        # 정면 원화에는 동공 위와 아래의 반사광이 각각 있다. 양옆은 옛 볼 테두리다.
        src = portrait3.source(folder, 'pearl/ready/047-pearl-eyes/wear-front.webp')
        front = np.zeros_like(src)
        front[201:276,166:346] = src[186:261,159:339]
        front[249:264,166:178] = 0
        front[264:270,166:187] = 0
        front[255:270,337:346] = 0
        if not original:
            pearl_tint(front)
        return front
    layer = portrait_eyes(folder, track, original)
    if pose == 'front-right':
        return layer
    if track:
        eye = layer[197:277, 200:270].copy()
        lip = layer[277:282, 270:280]
        for row, (l, r) in enumerate(((4,10),(2,12),(2,13),(2,14),(1,14),(1,14),
                (1,14),(2,14),(2,14),(2,13),(3,12),(4,12),(5,14),(5,14),(5,13),(6,12))):
            eye[5*row:5*row+5,:70-5*r] = 0
            eye[5*row:5*row+5,70-5*l:] = 0
    else:
        eye = layer[198:282, 180:267].copy()
        lip = layer[276:282, 266:284]
    front = pose == 'front'
    x = 211 if front else (295 if track else 294)
    y = 198 if front else 199
    if not track:
        step = .80
        w, h = (round(i*step) for i in eye.shape[1::-1])
        eye = np.asarray(Image.fromarray(eye).resize((w,h), Image.Resampling.NEAREST))
        y = 200
    out = np.zeros_like(layer)
    h, w = eye.shape[:2]
    x -= w//2
    out[y:y+h,x:x+w] = eye
    if front:
        out[y:y+h,512-x-w:512-x] = eye[:, ::-1]
    mx = (256 if front else 307) - lip.shape[1]//2
    my = 273
    out[my:my+lip.shape[0],mx:mx+lip.shape[1]] = lip
    return out


def render_one(name, pose, folder=ART, *, original=False):
    if pose not in DIRECTIONS:
        raise ValueError(f'표정이 없는 방향이에요 {pose}')
    flip = 'left' in pose
    pose = pose.replace('left','right')
    if name in ('047-pearl-eyes', '058-brown-eyes'):
        layer = from_portrait(folder, pose, name == '058-brown-eyes', original)
    else:
        layer = expression(name, pose, folder, flip)
    return layer[:, ::-1].copy() if flip else layer


def expression(name, pose, folder, flip):
    wink = name == '036-wink'
    glasses = name == '038-silver-glasses'
    f = FACES['033-smile' if wink else name]
    sheet = eyes(folder, f.lip)
    front, profile = pose == 'front', pose == 'right'
    dest = Image.new('RGBA', (512,512))
    centers = [205,307] if front else [293] if profile else [221,307]
    for i, x in enumerate(centers):
        far = not front and i == 1
        if wink and i == (0 if flip else 1):
            pearl = from_portrait(folder, pose, False, False)
            if profile:
                pearl[273:] = 0
            elif i == 1:
                pearl[:, :274 if front else 289] = 0
            else:
                pearl[:, 241 if front else 267:] = 0
            dest.alpha_composite(Image.fromarray(pearl))
            continue
        scale = f.far if far else f.scale
        if profile:
            scale *= .88
        cx = f.right if i else f.left
        # 눈썹과 홍채는 분리하되 홍채와 속눈썹, 눈물의 간격은 그대로다.
        pivot = (cx, f.eye)
        eye_x = x
        box = [cx-66, f.split, cx+66, f.eye+74]
        if glasses and not profile:
            # 안경은 코받침 가운데에서 좌우의 테를 잇는다.
            pivot = (190, f.eye)
            eye_x = 256 if front else 269
            box[0],box[2] = (190,341) if i else (37,190)
        paste(dest, sheet, box, pivot, (eye_x,f.center), scale, 'eye')
        by = 204 if name in ('029-dazed','031-cry','054-violet-eyes') else 206
        paste(dest,sheet,(cx-58,f.split-54,cx+58,f.split), (cx, f.split-24),
              (x,by), .35 if far else .43, 'brow')
    mx = 256 if front else 304 if profile else 275
    if profile and name == '031-cry':
        mx = 309  # 옆모습에서 눈물 끝과 떨리는 입술 사이에 살 한 칸을 남긴다.
    mouth = FACES['034-asleep'].lip if wink else f.lip
    baseline = 274 if profile and name == '031-cry' else f.baseline
    paste(dest, expressions(folder), lip_bounds(mouth), mouth, (mx, baseline),
          f.mouth, 'mouth')
    layer = np.array(dest)
    layer[..., 3] = np.minimum(255, 16*np.rint(layer[...,3]/16)).astype('uint8')
    # 불투명한 눈과 옅은 홍조는 따로 감색한다. 512색 안에서 눈에 더 많은 색을 남긴다.
    for opacity in np.unique(layer[..., 3]):
        if not opacity:
            continue
        mask = layer[..., 3] == opacity
        colors = Image.fromarray(layer[mask, :3][None])
        table = colors.quantize(228 if opacity == 255 else 17, dither=Image.Dither.NONE)
        layer[mask, :3] = np.asarray(table.convert('RGB'))[0]
    layer[layer[...,3] == 0] = 0
    return layer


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
    # 밤빛 가르마 안의 검은 경계 아래에도 앞머리와 같은 그늘을 둔다.
    crown = name == '057-chestnut-hair' and pose.startswith('front-')
    if crown:
        edge = portrait3.hairline(folder, pose == 'front-left')[...,3] != 0
        mask |= edge
        visible &= ~edge
    for depth, alpha in ((12, 20), (9, 38), (6, 52), (3, 69)):
        cast = nd.maximum_filter(mask, size=(depth+1, 7), origin=(depth//2, 1))
        shadow[cast & visible] = (104, 50, 64, alpha) if crown else (130, 62, 69, alpha)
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
