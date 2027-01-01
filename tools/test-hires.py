"""고화질 그림 점검(1단계, 2026-12-20).

prep-art.py 의 HIRES 표(창·버튼·아이콘 그림을 k배로 저장)와 dev/index.html 의 9조각 틀이 서로 맞는지 본다.
- 표의 줄마다 dev/img/ 에 맞는 그림이 있어야 한다(지운 그림이 표에 남지 않게).
- 그림 한 변은 WebP 한계 16383px 이하.
- border-image 로 쓰는 k>1 그림: 자르는 숫자는 k의 배수이고(옛 숫자를 k배로 바꿨는지), 그림 크기 안에 들어가야 한다.
- 표시 방식: 'image-rendering:pixelated' 는 정해 둔 곳에만 남는다(나머지는 부드럽게 줄여 그린다).
python -I tools/test-hires.py → 'hires OK'
"""
import fnmatch, importlib.util, json, re, sys
from pathlib import Path
from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('prep_art', ROOT / 'tools' / 'prep-art.py')
prep = importlib.util.module_from_spec(spec); spec.loader.exec_module(prep)
IMG = ROOT / 'dev' / 'img'
html = (ROOT / 'dev' / 'index.html').read_text(encoding='utf-8')
errors = []

files = sorted(p.relative_to(IMG).as_posix() for p in IMG.rglob('*.webp'))
for pattern, k in prep.HIRES:
    if not any(fnmatch.fnmatch(f, pattern) for f in files):
        errors.append(f'HIRES 의 {pattern} 에 맞는 그림이 없어요')
for f in files:
    with Image.open(IMG / f) as im:
        if max(im.size) > 16383: errors.append(f'{f}: {im.size} 가 WebP 한계를 넘어요')

# 농장 시트는 별도 확대 없이 각 열(시간대)과 행(성장 단계)을 512px로 보존한다.
for index in range(8):
    with Image.open(IMG / 'farm' / f'crops-{index}.webp') as sheet:
        if sheet.size != (1536, 1536) or sheet.mode != 'RGBA':
            errors.append(f'농장 작물 {index}: 투명한 512×512 그림 3행 3열이 필요해요')

def factor(rel):
    return prep.hires_factor('dev/img/' + rel)

# border-image:url(img/X?h=…) 숫자… 와 border-image-source + border-image-slice 짝(같은 규칙 안)을 모두 본다.
checked = 0
for m in re.finditer(r'border-image:\s*url\(img/([^?)]+)[^)]*\)\s*([0-9 ]+)', html):
    rel, nums = m.group(1), [int(n) for n in m.group(2).split()]
    k = factor(rel)
    if k == 1: continue
    with Image.open(IMG / rel) as im: w, h = im.size
    t, r, b, l = {1: lambda a: (a, a, a, a), 2: lambda a, c: (a, c, a, c), 3: lambda a, c, d: (a, c, d, c),
                  4: lambda a, c, d, e: (a, c, d, e)}[len(nums[:4])](*nums[:4])
    line = html.count('\n', 0, m.start()) + 1
    if any(n % k for n in nums): errors.append(f'index.html:{line} {rel} 자르는 숫자 {nums} 가 {k}의 배수가 아니에요')
    if t + b > h or l + r > w: errors.append(f'index.html:{line} {rel} 자르는 숫자 {nums} 가 그림({w}×{h})보다 커요')
    checked += 1
for m in re.finditer(r'\{([^{}]*border-image-slice:\s*([0-9 ]+)[^{}]*)\}', html):
    body = m.group(1)
    src = re.search(r'url\(img/([^?)]+)', body)
    if not src: continue
    k = factor(src.group(1))
    if k > 1 and any(int(n) % k for n in m.group(2).split()):
        errors.append(f'index.html:{html.count(chr(10), 0, m.start()) + 1} {src.group(1)} border-image-slice 가 {k}의 배수가 아니에요')
    checked += 1
# 그림을 다른 규칙에서 border-image-slice 만 주는 곳(.grade-frame: items/borders 는 4배)
grade = re.search(r'\.grade-frame\{[^}]*border-image-slice:(\d+)', html)
if not grade or int(grade.group(1)) % factor('items/borders/border-hero.webp'):
    errors.append('.grade-frame 의 border-image-slice 가 items/borders 배율과 맞지 않아요')

# 점 그대로 키우는 곳: 1배 그림이 늘 커지는 자리만(풍경은 placeCamera 의 data-crisp 일 때만).
KEEP = ['#world[data-crisp] :is(', '.mm-sky,.mm-turf{', '.mm-scare{', '.mm-actors{', '.mm-plot-actors{',
        '.board-map{', '.dance-stage canvas', '.ar-scene{', '.adv-walker{', '.sw-passer{', '.keeper-figure', '.rank-look img{',
        '.letter-stamp::before{', '.opening-portrait{', '.field-character{']
for m in re.finditer(r'image-rendering:pixelated', html):
    start = html.rfind('}', 0, m.start()) + 1
    rule = html[start:m.start()].strip()
    if not any(k in rule for k in KEEP):
        errors.append(f'index.html:{html.count(chr(10), 0, m.start()) + 1} 예상하지 않은 pixelated: {rule[:80]}')
if "toggleAttribute('data-crisp'" not in html: errors.append('placeCamera 가 data-crisp 를 달지 않아요')

# 예전 캐릭터와 코스튬은 모두 256칸 도트다. 반투명한 칸이 있으면 키울 때 번진다.
for f in sorted((ROOT / 'dev/img/keeper-hd').glob('*/*.webp')):
    if f.stem == 'icon': continue
    with Image.open(f) as im:
        w, h = im.size
        if w % 256 or h % 256 or f.stem.startswith(('stand', 'behind-front')) and (w, h) != (256, 256):
            errors.append(f'{f.relative_to(ROOT)} 은 한 칸 256px 이어야 해요 ({w}×{h})')
        levels = im.convert('RGBA').getchannel('A').histogram()
        if sum(levels[1:255]): errors.append(f'{f.relative_to(ROOT)} 에 반투명한 칸이 있어요')

# 새 캐릭터는 512칸이다. 동작은 한 줄에 여섯 장면씩, 몸·옷은 256×232, 소품은 432×400만 잘라 담는다. 장면 수는 NEW_KEEPER_HEADS와 같다.
# 받은 그림이 조금씩 다른 색으로 흩어지지 않게 한 장의 색은 정해진 색표 안에서만 쓴다.
heads = re.search(r'const NEW_KEEPER_HEADS=\{(.*)\};', html)[1]
scenes = {p: v.count('[') - 1 for p, v in re.findall(r'(\w+):(\[\[.*?\]\])', heads)}
if set(scenes) != {'walk', 'sweep', 'dance', 'archer'}: errors.append(f'NEW_KEEPER_HEADS 의 동작이 달라요: {scenes}')
wears = {k: v['slot'] for k, v in json.loads((ROOT / 'art/player/base3/wear.json').read_text(encoding='utf-8')).items()}
keeper = IMG / 'innkeeper'
wears.update({'046-pearl-curls': 'hair', '052-silver-waves': 'hair', '057-chestnut-hair': 'hair',
              '047-pearl-eyes': 'face', '053-violet-plume': 'ornament', '054-violet-eyes': 'face',
              '058-brown-eyes': 'face', '060-faded-jeans': 'bottom',
              '048-mocha-cape': 'onepiece', '049-ivory-boots': 'shoes', '050-ivory-gloves': 'gloves',
              '055-night-dress': 'onepiece', '059-track-jacket': 'top', '061-low-sneakers': 'shoes'})
for f in sorted(keeper.glob('*/*.webp')):
    if f.stem == 'icon': continue
    if f.stem.startswith('cut-') and wears.get(f.parent.name) in ('face', 'bottom'):
        errors.append(f'{f.relative_to(ROOT)} 몸을 지우는 가림판은 내보내지 않아요')
    with Image.open(f) as im:
        n = scenes.get(f.stem.split('-', 1)[1])
        w, h = (432, 400) if f.parent.name == 'props' else (256, 232)
        size = (w * 6, h * -(-n // 6)) if n else (512, 512)
        if im.size != size: errors.append(f'{f.relative_to(ROOT)} 은 {size[0]}×{size[1]} 이어야 해요 ({im.size[0]}×{im.size[1]})')
        rgba = im.convert('RGBA')
        soft = sum(n > 0 for n in rgba.getchannel('A').histogram()[1:255])
        face = wears.get(f.parent.name) == 'face'
        if n and f.stem.startswith('wear-'):
            alpha = rgba.getchannel('A')
            for k in range(n):
                x, y = k % 6 * w, k // 6 * h
                if not alpha.crop((x, y, x + w, y + h)).getbbox():
                    errors.append(f'{f.relative_to(ROOT)} {k}번째 장면이 비었어요')
        # 표정의 볼과 눈가 등은 피부색이 비치도록 최대 스무 단계까지 허용한다.
        if soft > (20 if face else 4 if f.parent.name in ('face-shade', 'skin-shade') else 0): errors.append(f'{f.relative_to(ROOT)} 에 반투명한 칸이 있어요')
        if rgba.getcolors(512 if face else 64) is None: errors.append(f'{f.relative_to(ROOT)} 의 색이 너무 많아요')

# 피부색을 바꿔도 모든 방향과 동작의 머리·몸·팔·손은 같은 픽셀을 차지해야 한다.
def pixels(path):
    with Image.open(path) as image:
        return np.array(image.convert('RGBA'))


for f in sorted((keeper / 'charcoal').glob('*.webp')):
    base = pixels(f)[..., 3]
    for tone in ('light', 'pale', 'pearl'):
        if not np.array_equal(base, pixels(keeper / tone / f.name)[..., 3]):
            errors.append(f'{tone}/{f.name}이 기본 몸의 윤곽과 달라요')
    if f.stem.startswith('body-'):
        cast = pixels(keeper / 'skin-shade' / f.name.replace('body-', 'cast-'))[..., 3]
        if not cast.any() or cast.max() >= 128 or np.any((cast > 0) & (base == 0)):
            errors.append(f'{f.name}의 옷 그늘이 비었거나 본판에서 벗어났어요')
        glove = keeper / '050-ivory-gloves' / f.name.replace('body-', 'wear-')
        if np.any((pixels(glove)[..., 3] > 0) & (base == 0)):
            errors.append(f'{glove.name}의 장갑이 맨손보다 커요')

# 옷장 한 칸과 실제 정면에 쓰는 옷이 같고, 앞쪽에서 옷깃이 턱을 가리지 않게 한다.
for name, slot in wears.items():
    if slot not in ('top', 'bottom', 'onepiece', 'outer', 'gloves', 'shoes'):
        continue
    front = pixels(keeper / name / 'wear-front.webp')
    y, x = np.nonzero(front[..., 3])
    if not np.array_equal(front[y.min():y.max()+1, x.min():x.max()+1], pixels(keeper / name / 'icon.webp')):
        errors.append(f'{name}의 아이콘과 착용한 옷의 정면이 달라요')
    if slot in ('top', 'onepiece', 'outer'):
        for pose in ('front', 'front-left', 'front-right'):
            if pixels(keeper / name / f'wear-{pose}.webp')[:301, :, 3].any():
                errors.append(f'{name}/{pose}의 옷깃이 턱을 덮어요')

# 표정이 바뀌어도 원래 몸과 같은 귀와 턱을 쓰고 귀가 눈을 덮지 않아야 한다.
if any(keeper.glob('portrait-*')):
    errors.append('옷장에 표정 전용 몸이 남아 있어요')
angles = ('front', 'front-left', 'front-right', 'left', 'right')
fronts = {}
for pose in angles:
    light = pixels(keeper / 'light' / f'body-{pose}.webp')
    ears = {}
    eyelids = {}
    if pose.startswith('front-'):
        for tone in ('charcoal', 'light', 'pale', 'pearl'):
            base = pixels(keeper / tone / f'body-{pose}.webp')
            cut = pixels(keeper / 'ear' / f'{tone}-{pose}.webp')
            ear = cut[..., 3] > 0
            if not ear.any() or not np.array_equal(ears.setdefault('ear', ear), ear):
                errors.append(f'{tone}/{pose} 귀가 없거나 피부색에 따라 모양이 달라요')
            if not np.array_equal(base[ear], cut[ear]):
                errors.append(f'{tone}/{pose} 귀가 본판과 달라요')
    inside = (light[..., 3] > 0) & (light[..., :3].sum(-1) > 200)
    inside[292:] = False
    bangs = {k: pixels(keeper / k / f'wear-{pose}.webp')[..., 3] > 0
             for k, slot in wears.items() if slot == 'hair'}
    # 오른쪽의 깃털처럼 머리 뒤로만 넘어가는 방향은 앞 장식이 비어 있다.
    ornaments = {k: pixels(keeper / k / f'wear-{pose}.webp')[..., 3] > 0
                 for k, slot in wears.items()
                 if slot == 'ornament' and (keeper / k / f'wear-{pose}.webp').is_file()}
    if pose in ('front-left', 'front-right'):
        # 밤빛 가르마 안의 이마선은 058의 눈과 같은 5칸 격자에 붙는다.
        hairline = pixels(keeper / 'face-shade' / f'057-chestnut-hair-{pose}.webp')[...,3] == 255
        temple = hairline if pose == 'front-left' else hairline[:, ::-1]
        if not temple[141, 235] or temple[142, 235] or temple[152:196, 221:256].any():
            errors.append(f'{pose} 밤빛 머리의 이마선 위치가 달라요')
    for name, fringe in bangs.items():
        shade = pixels(keeper / 'face-shade' / f'{name}-{pose}.webp')[..., 3]
        strong = shade >= 128
        if name == '057-chestnut-hair' and pose.startswith('front-'):
            strong[117:172] &= shade[117:172] != 255
        if not shade.any() or strong.any() or ((shade > 0) & (~inside | fringe)).any():
            errors.append(f'{name}/{pose}의 앞머리 그림자가 피부와 맞지 않아요')
    for name, slot in wears.items():
        if slot != 'face':
            continue
        face = pixels(keeper / name / f'wear-{pose}.webp')
        drawn = face[..., 3] > 0
        if name in ('027-calm', '043-tongue'):
            # 입만 바뀌고 눈은 같은 그림으로 돌아가는 것을 막는다.
            lid = face[217:245]
            same = eyelids.setdefault(lid.tobytes(), name)
            if same != name:
                errors.append(f'{pose}의 무심한 얼굴과 메롱 얼굴의 눈이 같아요')
        if pose == 'front-right' and name[:3] in ('027','028','029','030','031','038','043','054'):
            # 가까운 쪽 동공 안의 흰 반사광과 어두운 눈매가 모두 남아야 한다.
            iris = face[217:244, 210:240]
            bright = (iris[..., :3].min(-1) > 232) & (iris[..., 3] >= 245)
            dark = (iris[..., :3].mean(-1) < 73) & (iris[..., 3] > 200)
            if bright.sum() < 9 or dark.sum() < 9:
                errors.append(f'{name}의 눈매나 반사광이 사라졌어요')
        if pose == 'front' and drawn.any():
            y, x = np.nonzero(drawn)
            crop = face[y.min():y.max()+1, x.min():x.max()+1]
            if not np.array_equal(crop, pixels(keeper / name / 'icon.webp')):
                errors.append(f'{name}의 아이콘이 정면 표정과 달라요')
            other = fronts.setdefault(face.tobytes(), name)
            if other != name:
                errors.append(f'{other}와 {name}의 정면 표정이 같아요')
        for item, decoration in ornaments.items():
            if np.any(drawn & decoration):
                errors.append(f'{pose}에서 머리 장식 {item}이 {name} 표정을 가려요')
        for hair, fringe in bangs.items():
            if np.any(drawn & fringe):
                errors.append(f'{pose}에서 {hair}의 앞머리가 {name} 표정을 가려요')
        if any((drawn & ear).any() for ear in ears.values()):
            errors.append(f'{name}/{pose}의 눈이나 볼이 귀에 가려져요')
        if not drawn.any() or (drawn & ~inside).any():
            errors.append(f'{name}/{pose}의 표정이 비었거나 공통 얼굴선을 덮어요')

# 진주빛과 트랙 코디의 앞오른쪽 그림을 원본에서 직접 읽은 도트와 비교한다.
# 피부색을 분리한 칸은 흰색에 올려 비교한다. 방향 전환과 무관한 세로·가로 늘림도 잡는다.
def on_white(a):
    rgb, alpha = a[..., :3].astype('int32'), a[..., 3:].astype('int32')
    return 255 - ((255 - rgb) * alpha + 127) // 255


def verify_dots(name, source, grid, step, expected):
    layer = pixels(keeper / name / 'wear-front-right.webp')
    source = pixels(ROOT / 'art/player' / source)
    count = 0
    for x, y, xs, ys in grid:
        crop = layer[y:y+step*len(ys), x:x+step*len(xs)]
        dots = crop.reshape(len(ys), step, len(xs), step, 4)
        first = dots[:, 0, :, 0]
        if not (dots == first[:, None, :, None]).all():
            errors.append(f'{name}의 한 도트 안에서 색이 섞였어요')
        used = first[..., 3] > 0
        count += int(used.sum())
        original = source[np.ix_(ys, xs)]
        if not np.array_equal(on_white(first[used]), on_white(original[used])):
            errors.append(f'{name}의 색이 도트 원본과 달라요')
    if count != expected or np.count_nonzero(layer[..., 3]) != count*step*step:
        errors.append(f'{name}의 도트 수가 달라요')


# 진주빛은 눈 사이를 다시 재배치하지 않고 원화의 8,064픽셀을 함께 1칸 왼쪽, 9칸 아래로 옮긴다.
# 뺨 테두리 405칸과 본판 턱선의 홍조 27칸만 뺀다.
reference = pixels(ROOT / 'art/player/pearl/ready/047-pearl-eyes/wear-front-right.webp')
moved = np.roll(reference, (9, -1), axis=(0, 1))
stamp = pixels(keeper / '047-pearl-eyes/wear-front-right.webp')
plate = pixels(keeper / 'light/body-front-right.webp')
moved[225:270, 335:344] = 0
moved[plate[..., :3].sum(-1) <= 200] = 0
if (np.count_nonzero(stamp[..., 3]) != 7632 or
        not np.array_equal(stamp[..., 3] > 0, moved[..., 3] > 0) or
        not np.array_equal(on_white(stamp), on_white(moved))):
    errors.append('진주빛 원본의 눈, 입, 볼 위치나 색이 달라요')
# 실제로 머리와 귀까지 얹었을 때도 눈꼬리와 볼터치가 전부 남아야 한다.
pearl = pixels(keeper / '047-pearl-eyes/original-pearl-front-right.webp')
for overlay in ('046-pearl-curls/wear', 'ear/pearl'):
    piece = pixels(keeper / f'{overlay}-front-right.webp')
    visible = piece[..., 3] != 0
    pearl[visible] = piece[visible]
if not np.array_equal(pearl[moved[..., 3] != 0], moved[moved[..., 3] != 0]):
    errors.append('진주빛의 사선 원본이 옆머리에 가리거나 색이 바뀌었어요')
# 트랙은 양쪽 눈부터 입까지 모두 5칸짜리 정사각 도트로 한 번만 옮긴다.
track_x = [161,165,169,172,176,179,183,186,190,194,197,200,203,207,212,216,
           219,223,226,230,233,237,241,244,248,251,255,258,262,265,269]
track_y = [145,149,152,156,159,163,166,170,174,177,181,184,188,191,195,199,202,206]
verify_dots('058-brown-eyes', 'track/source.png', [(185, 197, track_x[::-1], track_y)], 5, 347)

# 원본 페인트에서는 옅은 눈가도 반투명 합성 없이 그대로 놓인다.
for name, tone in [('047-pearl-eyes', 'pearl'), ('058-brown-eyes', 'pale')]:
    original = pixels(keeper / name / f'original-{tone}-front-right.webp')
    tint = pixels(keeper / name / 'wear-front-right.webp')
    mirror = pixels(keeper / name / f'original-{tone}-front-left.webp')
    mask = tint[..., 3] > 0
    if (not np.array_equal(original[..., 3], mask * 255) or
            not np.array_equal(original[mask, :3], on_white(tint)[mask]) or
            not np.array_equal(original[:, ::-1], mirror)):
        errors.append(f'{name} 원래 페인트의 사선 원본 색, 위치 또는 좌우가 달라요')

if errors:
    print('\n'.join(errors)); sys.exit(1)
print(f'hires OK (그림 {len(files)}장, 9조각 틀 {checked}곳)')
