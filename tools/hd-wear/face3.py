"""여관 주인의 눈, 볼, 입 전용 도트. 표정 안에 얼굴선과 피부 바탕색은 넣지 않는다.

python -I tools/prep-art.py --dev-keeper-faces art
python tools/hd-wear/face3.py --look 그림.png [027-calm ...]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from fit3 import expression

ROOT = Path(__file__).resolve().parents[2]
DOT = 3
# 눈의 중심과 입. 오른쪽을 보는 얼굴에서는 먼 눈만 좁은 눈매를 쓴다.
VIEWS = {
    'front': ((208, 304), 256, 269),
    'front-right': ((217, 306), 267, 269),
    'right': ((295,), 312, 267),
}
# 같은 홍채에서도 위쪽은 동공과 이어지고 아래쪽만 밝아진다.
IRIS = {
    'pearl': '1c141e 342333 593641 80515e b9787d f29494 ffcdbb fff2e4',
    'star':  '151329 252346 413676 6b55a1 8c82cf 93b5ff b8f1ff f4feff',
    'honey': '1e121a 39202a 683b33 a2593d df8843 ffc765 ffe4a6 fff8da',
    'mist':  '141526 243041 34495c 516b7f 64a0b3 80d8d1 b4f2dc f6fff1',
    'lamp':  '191426 28223c 3d375a 705068 b57353 efa349 ffce76 fff1c0',
}

def color(value):
    return (*bytes.fromhex(value), 255)


INK = {k: color(c) for k, c in {
    'X':'20141f', 'x':'422435', 'o':'7c4550', 's':'d38c8b', 'p':'ffc3ae',
    'w':'fffbfa', 'd':'e5ced6', 'g':'b393a5', '*':'ffffff',
    'l':'a24356', 'r':'e9657c', 'v':'ff9d98', 't':'ffddca', 'm':'612536',
    'i':'f5ffff', 'a':'8ccbeb', 'u':'bff5ff', 'h':'6798c8',
    'n':'887988', 'e':'c2bbce', 'f':'fff6ef',
}.items()}

INK.update({'b': (124, 59, 64, 117), 'c': (186, 79, 86, 65), 'j': (255, 242, 216, 130)})

# 눈매는 왼쪽 눈의 바깥쪽부터 읽는다. 반대쪽 눈도 빛이 들어오는 방향은 같다.
PEARL = (
    '         sssssss',
    '    x  oxxxxxxxxxo',
    '   xXxXXXXXXXXXXXXx',
    ' oxXXXXXXXXXXXXXXXxx',
    '  xXXXXgdddddddddgggs',
    'xxXXXgdddddddddddddww',
    '  xXXdwwwwwwwwwwwwwww',
    '  oXgwwwwwwwwwwwwwwww',
    '   xwwwwwwwwwwwwwwwww',
    '   owwwwwwwwwwwwwwwww',
    '    dwwwwwwwwwwwwwww',
    '    swwwwwwwwwwwwww',
    '     swwwwwwwwwww',
    '      sss     ss',
)

SOFT = (
    '         sssss',
    '       oxxxxxxxo',
    '  x  xXXXXXXXXXXXx',
    '   xXXXXXXXXXXXXXXx',
    ' oxXXXxgdddddddddgxo',
    '  xXXgdddddddddddwww',
    '  xXgwwwwwwwwwwwwwww',
    '   xdwwwwwwwwwwwwwww',
    '   owwwwwwwwwwwwwwww',
    '    wwwwwwwwwwwwwww',
    '    dwwwwwwwwwwwwww',
    '     dwwwwwwwwwwww',
    '       ss      ss',
)
ROUND = (
    '          sssss',
    '        oxxxxxxxo',
    '      xXXXXXXXXXXx',
    '   xXXXXXXXXXXXXXXx',
    '    XXXgdddddddddgxo',
    '  xxxXgddddddddddwwwd',
    '   xXgwwwwwwwwwwwwwww',
    '   Xdwwwwwwwwwwwwwwww',
    '   xwwwwwwwwwwwwwwww',
    '   owwwwwwwwwwwwwwww',
    '    dwwwwwwwwwwwwww',
    '    dwwwwwwwwwwwwww',
    '     swwwwwwwwwwww',
    '       ss     ss',
)
WING = (
    '        ssssss',
    '  x   oxxxxxxxxo',
    '   XxXXXXXXXXXXXXx',
    ' xXXXXXXXXXXXXXXXXx',
    '  xXXXxgdddddddddgxx',
    ' oxXXgddddddddddddwwo',
    '   Xdwwwwwwwwwwwwwwww',
    '   xwwwwwwwwwwwwwwwww',
    '    wwwwwwwwwwwwwwww',
    '    dwwwwwwwwwwwwwww',
    '     dwwwwwwwwwwwww',
    '       ss      ss',
)
ANGRY = (
    ' o',
    '  XXxxx',
    '   XXXXXXxx',
    '  xXXXXXXXXXxx',
    '   xXXXggXXXXXXxo',
    '   XdwwdddddXXXXXxx',
    '   owwwwwwwwwwwXXXXx',
    '    dwwwwwwwwwwwwwx',
    '     wwwwwwwwwwwww',
    '     swwwwwwwwwww',
    '      ss      ss',
)
LOW = (
    '        sssssss',
    '    x xxxxxxxxxxxo',
    '  xxXXXXXXXXXXXXXXXx',
    '   xXXXXXXXXXXXXXXXxo',
    '  xXXggddddddddddddww',
    '   Xdwwwwwwwwwwwwwwww',
    '   xwwwwwwwwwwwwwwww',
    '    dwwwwwwwwwwwwww',
    '     dwwwwwwwwwwww',
    '       ss     ss',
)
# 각 무늬의 수는 홍채의 명도, 별표는 흰빛이다. 홍채와 눈꺼풀을 따로 찍는다.
ROSE = (
    '  000000000',
    ' 00010000010',
    ' 01**10000021',
    ' 1***10000131',
    ' 12*210000132',
    ' 232210001232',
    ' 3432111124*3',
    '  45433345*4',
    '   56655665',
    '    577765',
)
CARAMEL = (
    '   0000000',
    '  010000011',
    ' 0***0000011',
    ' 1***00000121',
    ' 12*100000122',
    ' 231100000132',
    ' 342210001242',
    '  45421124*4',
    '   56544555',
    '    677766',
)
STAR = (
    '   0000000',
    '  001000001',
    ' 01*11000121',
    ' 2***1000112',
    ' 23*210001*2',
    ' 2342111*343',
    '  454323454',
    '   5667665',
    '     655',
)
DEW = (
    '  00000000',
    ' 0***000011',
    ' 1***0000121',
    ' 23210000132',
    ' 342211112*3',
    '  454344554',
    '   6777765',
)


GRIN = (
    '         oxxxx',
    '       xXXXXXXXxo',
    '     xXXXXXXXXXXXx',
    '  oXXXXXXxo  oxXXXx',
    '    XXXo       oxXXx',
    '  xXXx           xXo',
    '   xo             x',
)
SLEEP = (
    '   o               o',
    '   XXx          oxXx',
    '  xXXXXxooooooxXXXx',
    '    xXXXXXXXXXXXx',
    '   x   xxxxxxo',
    '      o',
)
SQUEEZE = (
    '    xxo',
    '     XXXxo',
    '       xXXXxo',
    '  xxo    oxXXXxo',
    '   xXXXXXXXXXXXXXx',
    '      xXXXXXXXXXo',
    '     xXXXxo',
    '    xXxo',
    '   xo',
)
TEARS = (
    '       oxXXXXXxo',
    '     xXXXXXXXXXXXx',
    '  xXXXXXXxxxXXXXXXXx',
    '   xXxoiiiiiiiooxXXo',
    '     iu***uuuuuuii',
    '     iu**uaaaaui',
    '      u*uaaahi',
    '      i*uaaai',
    '      i*uaahi',
    '      i*uaahi',
    '      iuuahhi',
    '       uaahi',
    '       i*ahi',
    '        iai',
)
SURPRISE = (
    '      sss',
    '    oxXXXxo',
    '   xXXXXXXXx',
    '  xX**X00XXXx',
    '  XX**X00XXXX',
    '  XXXXXXXXXXX',
    '  XXXXX00XXXX',
    '  xXXX111XXXx',
    '   xX21122Xx',
    '    oxXXXxo',
    '      sss',
)
SULK = (
    '    oxxxxxxxxxxxxxxo',
    ' xxXXXXXXXXXXXXXXXXx',
    '   xXXXXXXXXXXXXXXxo',
    '   gdddddddddddddddw',
    '    wwwwwwwwwwwwwww',
    '     wwwwwwwwwwwww',
    '       ss      ss',
)
PETULANT = (
    ' 0000000000',
    ' 0**0000011',
    ' 2300000123',
    '  34333454',
    '   455555',
)
HUSH = ('   cbbbbbcc', ' cbccccccc')
BROWS = {
    'angry': ('ob',' bb','  obb','    obbb','       bb'),
    'dazed': ('   bbbbc', ' cb    cb'),
    'hurt': ('       bo', '    bbbc', ' bbb'),
    'cry': ('       bb', '    bbbc', ' bbb'),
    'fedup': (' cbbbbbbbc',),
    'pearl': ('   ccccccc', '  ccc'),
    'star': ('    cccbbb', '  cccc'),
    'asleep': ('   cbbbbbc', ' cc     cc'),
}
MOUTHS = {
    'calm': (' blllb',),
    'angry': ('  mmmmm  ',' mfffffm ','mxxxxxxxm','mxlllllxm',' mlrrrlm ','  mmmmm  '),
    'dazed': (' lml ', 'ltttl', 'lvvvl', ' lml '),
    'kiss': (' bll ', '   ml', '  lm ', '   ml', ' bll '),
    'cry': ('  l   l  ',' lxmlmxl ',' lxrrrxl ',' lvvvvvl ','  lllll  '),
    'hurt': ('  lm  ml  ',' l  mm  l '),
    'smile': ('m     m', ' mxxxm ', ' lrrrl ', '  lvl  '),
    'asleep': ('  lll  ', ' l   l '),
    'fedup': (' l    ', '  mmm ', ' l    '),
    'wink': ('m  m  m', ' mm mm '),
    'glasses': ('l   l', ' mmm '),
    'tongue': ('m    mmml ', ' mmmmrrrl ', '     rvvl ', '      ll  '),
    'pearl': ('l     l', ' lmmml '),
    'star': (' lrrl ', '  vv  '),
    'brown': ('m  m  m', ' mm mm '),
}

# 옷장 순서와 아이템 이름은 그대로 두고 감정과 도트만 대응시킨다.
FACES = {
    '027-calm': 'calm', '028-angry': 'angry', '029-dazed': 'dazed', '030-kiss': 'kiss',
    '031-cry': 'cry', '032-hurt': 'hurt', '033-smile': 'smile', '034-asleep': 'asleep',
    '035-fedup': 'fedup', '036-wink': 'wink', '038-silver-glasses': 'glasses',
    '043-tongue': 'tongue', '047-pearl-eyes': 'pearl', '054-violet-eyes': 'star',
    '058-brown-eyes': 'brown',
}
OPEN = {
    'pearl': ('pearl', PEARL, ROSE),
    'star': ('star', WING, STAR),
    'brown': ('honey', ROUND, CARAMEL),
    'tongue': ('mist', LOW, DEW),
    'glasses': ('honey', SOFT, ROSE),
    'fedup': ('lamp', SULK, PETULANT),
    'calm': ('lamp', LOW, DEW),
    'wink': ('lamp', ROUND, CARAMEL),
    'angry': ('honey', ANGRY, DEW),
}
CLOSED = {
    'kiss': (GRIN, 226), 'smile': (GRIN, 225), 'asleep': (SLEEP, 233),
    'hurt': (SQUEEZE, 222), 'cry': (TEARS, 228), 'dazed': (SURPRISE, 218),
}


def stamp(canvas, rows, x, y, colors=INK, mirror=False):
    """도트 원화의 왼쪽 위 기준점. 좌우 반전에도 선 하나의 두께는 그대로다."""
    for j, row in enumerate(rows):
        for i, mark in enumerate(row):
            if mark == ' ':
                continue
            left = x + (-1-i if mirror else i) * DOT
            top = y + j * DOT
            canvas[top:top+DOT, left:left+DOT] = colors[mark]


def centered(canvas, rows, x, y, colors=INK):
    stamp(canvas, rows, x - max(map(len, rows))*DOT//2, y, colors)


def blush(canvas, x, y, width, strength):
    # 볼 가장자리는 피부색이 비치도록 둔다. 빛을 받는 지점만 살짝 밝힌다.
    a, b = np.mgrid[-6:7, -12:13]
    d = (b / width)**2 + (a / 5.5)**2
    alpha = np.rint(np.maximum(0, 1-d)**1.5 * strength)
    tint = np.zeros((13, 25, 4), 'uint8')
    tint[..., :3] = (255, 102, 127)
    tint[..., 3] = alpha * 13
    tint[alpha == 0] = 0
    tile = np.repeat(np.repeat(tint, DOT, 0), DOT, 1)
    left, top = x - 37, y - 19
    canvas[top:top+39, left:left+75] = tile
    stamp(canvas, ('jj',), x-6, y-2)


def eye(canvas, x, outer, far, mood):
    # 비스듬히 볼 때는 먼 눈의 여백과 꼬리만 줄여 동공과 반사광 크기를 유지한다.
    mirror = outer > 0
    if mood in CLOSED:
        rows, top = CLOSED[mood]
        if mood == 'dazed':
            centered(canvas, rows, x, top, {**INK, **iris_colors('lamp')})
        else:
            stamp(canvas, rows if not far else [r[2:] for r in rows],
                  x + outer * (9 if far else 11) * DOT, top, mirror=mirror)
        return
    palette, lid, pupil = OPEN[mood]
    rows = tuple(row[2:20] for row in lid) if far else lid
    top = {'angry': 212, 'calm': 221, 'tongue': 221, 'fedup': 225}.get(mood, 215)
    stamp(canvas, rows, x + outer * (10 if far else 12) * DOT, top, mirror=mirror)
    centered(canvas, pupil, x, top + (5 if mood == 'angry' else 4)*DOT, iris_colors(palette))


def iris_colors(palette):
    colors = {str(i): color(c) for i, c in enumerate(IRIS[palette].split())}
    colors['*'] = INK['*']
    return colors


def glasses(canvas, eyes, angle):
    # 얇은 은테의 윗변에만 흰 반사가 걸린다. 옆머리가 안경다리를 덮는다.
    cy = 229 if angle == 'right' else 231
    ends = []
    for i, x in enumerate(eyes):
        # 비스듬한 앞모습에서는 가까운 안경테 윗선과 깃털 사이를 한 칸 띄운다.
        rx, ry = (36, 33)
        if angle == 'front-right':
            rx, ry = (30, 34) if i else (36, 32)
        ends.append((x-rx, x+rx))
        a, b = np.mgrid[-39:40, -39:40]
        radius = np.hypot(a/ry, b/rx)
        lens = canvas[cy-39:cy+40, x-39:x+40]
        lens[abs(radius-1) <= .068] = INK['n']
        lens[abs(radius-1) <= .038] = INK['e']
        lens[(abs(radius-1) <= .03) & (a < -13) & (b < 15)] = INK['f']
    if len(ends) > 1:
        lo, hi = ends[0][1], ends[1][0]
        canvas[229:234,lo:hi] = INK['n']
        canvas[229:231,lo:hi] = INK['f']
    lo = ends[0][0]
    start = 229 if angle == 'right' else lo - 8
    canvas[225:231, start:lo+2] = INK['n']
    canvas[225:228, start:lo+2] = INK['e']
    if angle == 'front':
        canvas[225:231, 512-lo-2:512-start] = canvas[225:231, start:lo+2][:, ::-1]


def render_one(name, pose):
    mood = FACES[name]
    angle = pose.replace('left', 'right')
    eyes, mx, my = VIEWS[angle]
    canvas = np.zeros((512, 512, 4), 'uint8')
    strength = {'calm': 8, 'asleep': 8, 'fedup': 10, 'brown': 10, 'star': 10,
                'kiss': 14, 'cry': 14}.get(mood, 12)
    for i, x in enumerate(eyes):
        outer = 1 if i else -1
        far = i == 1 and angle != 'front'
        blush(canvas, x + outer * (6 if far else 14), 258, 9 if far else 11.6, strength)
        # 윙크할 때는 고개를 돌려도 캐릭터의 오른눈을 감는다.
        closed = mood == 'wink' and (i == 0) != ('left' in pose)
        if mood != 'glasses':
            brow = BROWS.get(mood, HUSH)
            by = 201 if mood in ('angry', 'cry', 'dazed') else 206
            stamp(canvas, brow, x + outer*14, by, mirror=outer > 0)
        eye(canvas, x, outer, far, 'smile' if closed else mood)
    if angle == 'right':
        # 옆에서 본 좁은 턱 안에 작은 입과 안경의 아랫변을 따로 둔다.
        canvas[:-4] = canvas[4:]
        canvas[-4:] = 0
    if mood == 'glasses':
        glasses(canvas, eyes, angle)
    if mood == 'pearl' and pose != 'left':
        # 장밋빛 얼굴의 눈물점은 캐릭터 오른눈 아래에 고정한다.
        mark = eyes[-1]+19 if 'left' in pose else eyes[0]-20
        stamp(canvas, ('x', 'o'), mark, 259)
    mouth = MOUTHS[mood]
    if angle == 'right':
        # 큰 입은 턱 안쪽에서 끝나는 별도 옆모습을 쓴다.
        mouth = {
            'angry': (' mmmmm ', 'mfffffm', 'mxxxxxm', 'mlrrrlm', ' mmmmm '),
            'cry': (' l   l ', ' lxmlx ', ' lrvvl ', '  lll  '),
            'tongue': ('m   ml ', ' mmmrrl', '    vvl', '     l '),
        }.get(mood, mouth)
    centered(canvas, mouth, mx, my - len(mouth)*DOT//2)
    if 'left' in pose:
        canvas = canvas[:, ::-1].copy()
    return expression(canvas, pose)


def render(name):
    return {v: render_one(name, v) for v in ('front', 'front-left', 'left', 'right', 'front-right')}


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
