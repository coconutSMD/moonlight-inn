"""그림 요청에 붙일 밑그림. python tools/hd-wear/template.py → art/player/template/*.png

3칸×2줄, 한 칸 512px, 배경 #FF00FF. 순서: 정면, 비스듬한 앞, 옆 / 비스듬한 뒤, 뒤, (빈칸)
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ART = Path(__file__).resolve().parents[2] / 'art/player'
RIG = ART / 'hd/rig'
CLIP = json.loads((RIG / 'rig.json').read_text())['clips']['standing']
VIEWS = ('front', 'front-right', 'right', 'back-right', 'back')
CELL, KEY = 512, (255, 0, 255)

# 이름: (보여 줄 층, 칸에서 차지할 비율). 팔은 곧게 편 모양을 따로 그린다.
SHEETS = {
    '1-body': (('farLeg', 'nearLeg', 'body', 'farArm', 'farHand', 'head', 'nearArm', 'nearHand'), .90),
    '2-torso-legs': ('torso', .74),
    '3-arm': (None, .74),
    '4-head': (('head',), .66),
}
LINE = np.array([48, 26, 24.])

def layer(name, frame):
    x, y, w, h = frame['rect']
    return Image.open(RIG / CLIP['layers'][name]).convert('RGBA').crop((x, y, x + w, y + h))

def blur(a, r):
    n = int(r * 3)
    g = np.exp(-np.arange(-n, n + 1) ** 2 / (2 * r * r))
    g /= g.sum()
    for axis in (0, 1):
        a = np.apply_along_axis(np.convolve, axis, a, g, 'same')
    return a

def paint(mask, line=7):
    """실루엣(0~1)을 매끈한 차콜 마네킹으로 칠한다."""
    a = np.clip((blur(mask, 7) - .5) * 14 + .5, 0, 1)
    inner = np.clip((blur(a, line) - .80) * 9 + .5, 0, 1)
    ys, xs = np.nonzero(a > .5)
    y, x = np.mgrid[:a.shape[0], :a.shape[1]]
    # 왼쪽 위에서 오는 부드러운 빛
    t = (x - xs.min()) / np.ptp(xs) * .5 + (y - ys.min()) / np.ptp(ys) * .5
    tone = np.array([88, 84, 92.]) * (1 - t[..., None]) + np.array([52, 48, 58.]) * t[..., None]
    rgb = LINE * (1 - inner[..., None]) + tone * inner[..., None]
    return Image.fromarray(np.dstack([rgb, a * 255]).round().astype('uint8'), 'RGBA')

def smooth(im, size):
    """원래 도트 그림의 계단을 없애고 매끈하게 키운다."""
    a = np.asarray(im).astype(float) / 255
    a[..., :3] *= a[..., 3:]
    a = np.dstack([np.asarray(Image.fromarray(a[..., i].astype('float32')).resize(size, Image.BICUBIC)) for i in range(4)])
    a = np.dstack([blur(a[..., i], 2) for i in range(4)])
    rgb = np.clip(a[..., :3] / np.maximum(a[..., 3:], 1e-3), 0, 1)
    alpha = np.clip((a[..., 3:] - .5) * 5 + .5, 0, 1)
    return Image.fromarray((np.dstack([rgb, alpha]) * 255).round().astype('uint8'), 'RGBA')

def figure(names, frame, k):
    out = Image.new('RGBA', (256, 256))
    for n in frame['order']:
        if n in names:
            out.alpha_composite(layer(n, frame))
    out = smooth(out, (round(256 * k),) * 2)
    return out.crop(out.getbbox())

# 보는 방향: (어깨 반폭, 허리 반폭, 다리 간격, 다리 반폭, 발이 향하는 쪽)
TORSO = {'front': (102, 92, 54, 37, 0), 'front-right': (90, 80, 46, 32, 8), 'right': (64, 62, 0, 46, 22),
         'back-right': (90, 80, 46, 32, 8), 'back': (102, 92, 54, 37, 0)}

def torso(view):
    """머리와 팔을 뺀 몸. 목, 어깨, 두 다리, 발이 또렷하다."""
    sh, wa, gap, leg, toe = TORSO[view]
    m = Image.new('L', (CELL, CELL))
    d = ImageDraw.Draw(m)
    c = CELL // 2
    d.rounded_rectangle((c - 42, 62, c + 42, 150), radius=10, fill=255)
    d.polygon([(c - 42, 104), (c + 42, 104), (c + sh, 134), (c + wa, 300), (c - wa, 300), (c - sh, 134)], fill=255)
    d.rounded_rectangle((c - wa, 230, c + wa, 322), radius=26, fill=255)
    for side in ((-1, 1) if gap else (0,)):
        x = c + side * gap
        d.rounded_rectangle((x - leg, 280, x + leg, 430), radius=16, fill=255)
        d.ellipse((x - leg - 5 + toe - (6 if side < 0 else 0), 392, x + leg + 5 + toe + (6 if side > 0 else 0), 448), fill=255)
    out = paint(np.asarray(m) / 255, 6)
    return out.crop(out.getbbox())

def arm(size):
    """어깨가 위, 손이 아래인 곧은 팔."""
    m = Image.new('L', (size, size))
    d = ImageDraw.Draw(m)
    c, w = size // 2, size * .15
    d.rounded_rectangle((c - w, 20, c + w, size * .84), radius=w, fill=255)
    r = size * .175
    d.ellipse((c - r, size - 20 - 2 * r, c + r, size - 20), fill=255)
    out = paint(np.asarray(m) / 255, 6)
    return out.crop(out.getbbox())

def sheet(names, fill):
    if names is None:
        cells = [arm(round(CELL * fill) + 40)] * 5
    elif names == 'torso':
        cells = [torso(v) for v in VIEWS]
    else:
        frames = [next(f for f in CLIP['frames'] if f['direction'] == v) for v in VIEWS]
        tall = 0
        for f in frames:
            box = Image.new('RGBA', (256, 256))
            for n in names:
                box.alpha_composite(layer(n, f))
            box = box.getbbox()
            tall = max(tall, box[2] - box[0], box[3] - box[1])
        cells = [figure(names, f, CELL * fill / tall) for f in frames]
    page = Image.new('RGBA', (CELL * 3, CELL * 2), (*KEY, 255))
    for i, c in enumerate(cells):
        page.alpha_composite(c, (i % 3 * CELL + (CELL - c.width) // 2, i // 3 * CELL + (CELL - c.height) // 2))
    return page.convert('RGB')

if __name__ == '__main__':
    out = ART / 'template'
    out.mkdir(exist_ok=True)
    for name, spec in SHEETS.items():
        sheet(*spec).save(out / f'{name}.png', optimize=True)
        print(name)
