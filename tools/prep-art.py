# 사용법: python -I tools/prep-art.py --check art   (재료 검사만)
#        python -I tools/prep-art.py --dev-hearth art  (식당 조리대 배경·화덕 갱신)
#        python -I tools/prep-art.py art           (검사 후 img/ 에 게임용 파일 만들고 index.html 의 WORLD DATA 갱신)
#        python -I tools/prep-art.py --dev-guests art  (개발판 손님 그림과 공통 기분 말풍선 갱신)
#        python -I tools/prep-art.py --dev-guestbook art  (개발판 도감 종이, 분류·수집 그림, 손님 초상화 갱신)
#        python -I tools/prep-art.py --dev-menu art  (개발판 메뉴 그림·상점 진열대·튜토리얼 손 그림 갱신)
#        python -I tools/prep-art.py --dev-sign art  (개발판 공사 표지판 갱신)
#        python -I tools/prep-art.py --dev-village-board art  (마을 게시판, 공사 자재·효과와 세계지도 갱신)
#        python -I tools/prep-art.py --dev-sauna art  (찜질방 외형과 수증기 그림 갱신)
#        python -I tools/prep-art.py --dev-casino art  (개발판 카지노 외형 갱신)
#        python -I tools/prep-art.py --dev-hot-spring art  (온천과 손님 입욕 그림 갱신)
#        python -I tools/prep-art.py --dev-restaurant art  (식당과 손님 식사 모션 갱신)
#        python -I tools/prep-art.py --dev-farm-2 art  (개발판 2레벨 농장 외형 갱신)
#        python -I tools/prep-art.py --dev-hot-spring-4 art  (개발판 4레벨 온천 외형 갱신)
#        python -I tools/prep-art.py --dev-restaurant-3 art  (개발판 3레벨 식당 외형 갱신)
#        python -I tools/prep-art.py --dev-inn-3 art  (개발판 3레벨 여관 그림 갱신)
#        python -I tools/prep-art.py --dev-inn-4 art  (개발판 4레벨 여관 그림 갱신)
#        python -I tools/prep-art.py --dev-inn-5 art  (개발판 5레벨 여관 그림 갱신)
#        python -I tools/prep-art.py --dev-inn-6 art  (개발판 6레벨 여관 그림 갱신)
#        python -I tools/prep-art.py --dev-inn-7 art  (개발판 7레벨 여관 그림 갱신)
#        python -I tools/prep-art.py --dev-inn-8 art  (개발판 8레벨 여관 그림 갱신)
#        python -I tools/prep-art.py --dev-inn-9 art  (개발판 9레벨 여관 외형 갱신)
#        python -I tools/prep-art.py --dev-preferences art  (손님 선호도 안내의 게임 캡처 갱신)
#        python -I tools/prep-art.py --dev-item-guide art  (첫 아이템 안내의 게임 캡처와 삽화 갱신)
#        python -I tools/prep-art.py --dev-merchant-guide art  (방랑 상인 안내의 게임 캡처 갱신)
#        python -I tools/prep-art.py --dev-gambler art   (도박꾼 창·움직임·컵 그림 갱신)
#        python -I tools/prep-art.py --dev-merchant-shop art   (강담의 보따리 상점 그림 갱신)
#        python -I tools/prep-art.py --dev-items art  (가방·도감에서 함께 쓰는 아이템 그림 갱신)
#        python -I tools/prep-art.py --dev-currency art  (금화·캐시 티켓 아이콘 갱신)
#        python -I tools/prep-art.py --dev-sky-glow art  (낮·아침 하늘의 해 주변 빛 갱신)
#        python -I tools/prep-art.py --dev-loading art  (로딩 화면 일러스트 갱신)
#        python -I tools/prep-art.py --dev-attendance art  (출석 아이콘·도장 갱신)
#        python -I tools/prep-art.py --dev-farm art  (농장·빈 밭 심기 버튼·작물 갱신)
#        python -I tools/prep-art.py --dev-keeper-hud art  (여관 주인 정보 패널·플레이어 서 있는 그림 갱신)
#        python -I tools/prep-art.py --dev-costumes art  (코스튬 착용 레이어·아이콘과 내 정보의 옷장 버튼 갱신)
#        python -I tools/prep-art.py --dev-minigames art  (플레이어 모험 미니게임 그림 갱신)
#        python -I tools/prep-art.py --dev-adventure-ui art  (모험 창 액자·양피지·체력·등급·시작 버튼 갱신)
#        python -I tools/prep-art.py --dev-minigame-ui art  (미니게임 진행 화면과 공통 도움말 버튼 그림 갱신)
#        python -I tools/prep-art.py --dev-starlight art  (손님 진화 배경)
#        python -I tools/prep-art.py --dev-windows-f art  (공통 창·메뉴·단추·전투 프레임 갱신)
#        python -I tools/prep-art.py --dev-lantern-nav art  (여관·관리 마당 이동 버튼 갱신)
#        python -I tools/prep-art.py --dev-ticket-lantern art  (여관 티켓 등불 간판과 확인창 갱신)
#        python -I tools/prep-art.py --dev-away-log art  (자리를 비운 동안 창 액자·양피지·판·버튼·아이콘 갱신)
#        python -I tools/prep-art.py --dev-minigame-guide art  (미니게임 첫 플레이 설명서 사진 갱신: 숲길 청소·카드 짝 맞추기·댄스 연습·사천성·양궁·컵 찾기)
#        python -I tools/prep-art.py --dev-adventure-popup art  (모험 작은 창 액자·버튼·보상 줄·구분선·아이콘 갱신)
#        python -I tools/prep-art.py --dev-cards-ui art  (카드 짝 맞추기 카드 앞면 틀·뒷면·짝 배너 갱신)
#        python -I tools/prep-art.py --dev-shop-ui art  (상점 메뉴판·버튼·아이콘·배너·카드·진열 배경 갱신)
# 그림을 만든 뒤에는 python tools/prep-assets.py 로 주소 지문과 새 버전 표시를 다시 붙인다.
# 사용자 그림은 2배 픽셀(2x2)이라 NEAREST 로 절반 크기(세계 좌표 1px)로 줄인다. 창·버튼·아이콘은 save()가 HIRES 배율만큼 다시 키워 저장한다.
# 배치 파일(JSON)에서는 그림 위치·칸 크기·기준점·그리는 순서만 쓴다. 시간·속도·경로 같은 시스템 값은 쓰지 않는다.
import sys, os, json, fnmatch, shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageStat, ImageFilter

PHASES = ['dawn', 'daybreak', 'morning', 'noon', 'sunset', 'evening', 'night']
# 사용자 미리보기의 모습을 따르는 레이어 불투명도(스펙 16장, 밤 세트)
OPACITY = {'night': {'glow': 0.35, 'moonGlow': 0.6, 'clouds': 0.15}}
GROUND_OFFSET = 10  # 낮 땅 띠의 풀 윗면이 기준보다 20px(2x) 높아서 세계 10px 내린다

errors = []
def err(msg): errors.append(msg)

def is_2x(im):
    im = im.convert('RGBA')
    s = im.resize((im.width // 2, im.height // 2), Image.NEAREST).resize(im.size, Image.NEAREST)
    m = ImageChops.difference(im, s).convert('L').point(lambda v: 255 if v > 6 else 0)
    return ImageStat.Stat(m).mean[0] / 255 < 0.001

def half(im):
    return im.resize((im.width // 2, im.height // 2), Image.NEAREST)

SKY_FADE = 200  # 낮·아침 빛 그림은 위쪽 끝(세계 y=0)에서 덜 사라진 채 끝난다. 위 200px에 걸쳐 투명해지게 해서 그 위 하늘과 이어 준다.

def fade_top(im, rows=SKY_FADE):
    a = im.getchannel('A')
    if a.crop((0, 0, im.width, 1)).getextrema()[1] == 0:
        return im
    ramp = Image.new('L', (1, im.height), 255)
    for y in range(rows):
        u = y / rows
        ramp.putpixel((0, y), round(255 * u * u * (3 - 2 * u)))
    out = im.copy()
    out.putalpha(ImageChops.multiply(a, ramp.resize(im.size, Image.NEAREST)))
    return out

def prepare_sky_glow(art, check_only):
    for pid in PHASES:
        glow = (load_phase(art, pid) or {}).get('glow')
        if errors:
            for e in errors: print('문제:', e)
            sys.exit(1)
        if glow is None: continue
        im = half(glow); faded = fade_top(im)
        if faded is im: continue
        if not check_only: save(faded, f'dev/img/sky/{pid}/glow.webp', lossless=False)
        print(f'{pid} 하늘 빛의 위쪽 끝을 이어 붙임')

def find_layout(d):
    for f in os.listdir(d):
        if f.endswith('_Layout.json'):
            return os.path.join(d, f)
    return None

def load_phase(art, pid):
    """Return list of layer dicts with full-size images and 2x top-left positions."""
    d = os.path.join(art, pid)
    lp = find_layout(d) if os.path.isdir(d) else None
    if not lp:
        err(f'{d} 에 배치 파일(_Layout.json)이 없어요'); return None
    L = json.load(open(lp, encoding='utf-8'))
    def img(rel):
        p = os.path.join(d, rel)
        if not os.path.exists(p): err(f'{p} 이 없어요'); return None
        return Image.open(p).convert('RGBA')
    def cell(sheet, i):
        cw, ch = sheet['cellSizePx']; cols = sheet['columns']
        im = img(sheet['file']); c, r = i % cols, i // cols
        return im.crop((c * cw, r * ch, c * cw + cw, r * ch + ch)) if im else None
    out = {'bg': None, 'glow': None, 'afterglow': None, 'moonGlow': None, 'sun': None, 'moon': None, 'stars': [], 'clouds': []}
    bg = L['background']; out['bg'] = img(bg if isinstance(bg, str) else bg['file'])
    if isinstance(L.get('horizonGlow'), dict): out['glow'] = img(L['horizonGlow']['file'])
    if pid == 'sunset' and isinstance(L.get('afterglow'), dict): out['afterglow'] = img(L['afterglow']['file'])
    if isinstance(L.get('moonGlow'), dict): out['moonGlow'] = img(L['moonGlow']['file'])
    if 'sheets' in L:  # 새벽 세트 형식
        S, P = L['sheets'], L['initialPositionsPx']
        out['moon'] = cell(S['celestial'], 0)
        for q in P.get('stars', []):
            sh = S['stars']; out['stars'].append((cell(sh, q['cell']), q['center'], sh['pivotPx']))
        for q in P.get('clouds', []):
            sh = S['clouds']; out['clouds'].append((cell(sh, q['cell']), q['center'], sh['pivotPx']))
    else:
        if isinstance(L.get('sun'), dict): out['sun'] = img(L['sun']['file'])
        if isinstance(L.get('moon'), dict): out['moon'] = img(L['moon']['file'])
        for key in ('stars', 'clouds'):
            sec = L.get(key)
            if not isinstance(sec, dict): continue
            for q in sec.get('initialPositionsPx', []):
                if 'png' in q: out[key].append((img(q['png']), q['center'], q['pngPivotPx']))
                else: out[key].append((cell(sec, q['cell']), q['center'], sec['pivotPx']))
    # 검사
    if out['bg'] is not None and out['bg'].size != (2560, 1600): err(f'{pid} 배경 크기가 2560x1600 이 아니에요: {out["bg"].size}')
    for k in ('bg', 'glow', 'afterglow', 'moonGlow', 'sun', 'moon'):
        if out[k] is not None and not is_2x(out[k]): err(f'{pid} {k} 그림이 2배 픽셀이 아니에요')
    for k in ('stars', 'clouds'):
        for i, (im, c, pv) in enumerate(out[k]):
            if im is not None and not is_2x(im): err(f'{pid} {k}[{i}] 그림이 2배 픽셀이 아니에요')
    return out

def check_ground(art):
    gp = os.path.join(art, 'ground', 'Daylight_Ground_2560x1600.png')
    if not os.path.exists(gp): err(f'{gp} 이 없어요'); return None, None
    g = Image.open(gp).convert('RGBA')
    if not is_2x(g): err('땅 띠가 2배 픽셀이 아니에요')
    wind = []
    for i in range(1, 25):
        p = os.path.join(art, 'wind', 'frame_%02d.png' % i)
        if not os.path.exists(p): err(f'{p} 이 없어요'); continue
        wind.append(Image.open(p).convert('RGBA'))
    if wind and ImageChops.difference(wind[0], g).getbbox() is not None:
        err('바람 풀 1장이 땅 띠와 달라요')
    return g, wind

def check_tent(art):
    res = {}
    for k, f in (('day', 'Tent_Day_Sheet.png'), ('moon', 'Tent_Moonlight_Sheet.png')):
        p = os.path.join(art, 'tent', f)
        if not os.path.exists(p): err(f'{p} 이 없어요'); continue
        im = Image.open(p).convert('RGBA')
        if im.size != (640, 512 * 12): err(f'{f} 크기가 640x6144 가 아니에요: {im.size}')
        if not is_2x(im): err(f'{f} 가 2배 픽셀이 아니에요')
        res[k] = im
    return res

# 고화질 배율(2026-12-20, docs/그림-규격-프롬프트.md·docs/고화질-점검-2026-12-20.md).
# 창·버튼·아이콘 그림은 아이패드·갤럭시 탭(화면 2배)과 커진 창(최대 1.25배)에서 늘려 그리면 흐려지거나 점이 고르지 않다.
# 그래서 지금 크기(원본 2배 픽셀의 절반, 그림 1점 = 1px)를 k배로 NEAREST 확대해 저장하고,
# 화면에서는 CSS 크기를 그대로 둔 채 부드럽게 줄여 그린다(image-rendering:auto). 도트 원본이라 점은 고르게 남는다.
# 9조각 틀(border-image)의 자르는 숫자는 dev/index.html 에서 같은 k배로 쓴다(tools/test-hires.py 가 확인).
# 풍경·손님·건물 시트·전투·미니게임·옷 레이어는 메모리가 크거나 캔버스가 원래 크기로 그리므로 1배 그대로 둔다.
# 먼저 맞는 줄을 쓴다. 숫자를 바꾸면 해당 --dev-… 변환을 다시 돌리고 border-image 숫자도 고친다.
HIRES = [
    ('adventure/parchment.webp', 5), ('adventure/frame.webp', 5), ('adventure/rank-*', 5),
    ('adventure/stamina-fill.webp', 5), ('adventure/clock.webp', 5), ('adventure/*', 4),
    ('away/sparkle.webp', 5), ('away/*', 3),
    ('items/crops/*', 1), ('items/*', 4),
    ('guestbook/paper.webp', 1),  # 바탕 무늬: 원래 크기로 반복해서 깐다
    ('guestbook/catalog/*', 3), ('guestbook/oak.webp', 2),
    ('menu/room-slot-cover.webp', 3), ('menu/bag.webp', 1), ('menu/shop.webp', 1), ('menu/*', 2),
    ('keeper/stand-*', 1), ('keeper/*', 2),
    ('ranking/*', 3), ('currency/*', 2), ('merchant-shop/*', 2),
    ('shop/draw/ready/star-*', 1),  # 별밤 버튼은 원본이 이미 706×314다.
    ('shop/draw/ready/*', 2), ('shop/draw/fx/*', 2),
    ('shop/ticket-[0-9]*', 4),
    *((f'shop/{name}', 2) for name in ('card-*', 'slot-*', 'board.webp', 'menu-button*')),
    ('village/notices.webp', 3), ('village/frame.webp', 3),
    ('farm/meadow/*', 3),
    ('restaurant/hearth/background.webp', 2),
    ('restaurant/order-tickets/shelf-wood.webp', 3),
    *((f'restaurant/order-tickets/{name}.webp', 2) for name in (
        'chill', 'coin', 'cookbook', 'crate', 'flip', 'frame', 'header', 'lock', 'panel-wood',
        'restaurant-lv1', 'restaurant-lv2-preview', 'shelf-frame', 'shelf-plate', 'stir', 'upgrade')),
]

def fit_hires(image, dest, size, resample):
    """큰 원본은 고화질 크기로 바로 줄이고, 원본이 그보다 작으면 보통 크기로 줄인 뒤 NEAREST로 키운다."""
    k = hires_factor(dest)
    base = image.copy()
    base.thumbnail(size, resample)
    big = image.copy()
    big.thumbnail((size[0] * k, size[1] * k), resample)
    return big if big.width >= base.width * k else base.resize((base.width * k, base.height * k), Image.NEAREST)

def hires_factor(path):
    rel = Path(path).as_posix()
    if not rel.startswith('dev/img/'):
        return 1
    rel = rel[len('dev/img/'):]
    return next((k for pattern, k in HIRES if fnmatch.fnmatch(rel, pattern)), 1)

def fine_dots(im):
    """2×2 도트를 한 점으로 보고 계단진 윤곽만 두 배 촘촘하게 잇는다(EPX). 새 색은 만들지 않는다."""
    p = np.array(im.convert('RGBA'))
    p[p[..., 3] == 0] = 0
    p = np.ascontiguousarray(p).view(np.uint32)[..., 0]
    edge = np.pad(p, 1, mode='edge')
    u, d, l, r = edge[:-2, 1:-1], edge[2:, 1:-1], edge[1:-1, :-2], edge[1:-1, 2:]
    corner = (u != d) & (l != r)
    out = np.empty((p.shape[0] * 2, p.shape[1] * 2), np.uint32)
    for y, vert in ((0, u), (1, d)):
        for x, side in ((0, l), (1, r)):
            out[y::2, x::2] = np.where(corner & (vert == side), side, p)
    return Image.fromarray(out.view(np.uint8).reshape(*out.shape, 4))

def fine_guest(im, path):
    """굵은 도트로 그린 손님 그림(숙소·온천)만 촘촘하게 바꾼다. 이미 고화질인 그림은 그대로 둔다."""
    rel = Path(path).as_posix()
    if not fnmatch.fnmatch(rel, 'dev/img/guests/*/*') and not fnmatch.fnmatch(rel, 'dev/img/hot-spring/soak-*'):
        return im
    if im.width % 2 or im.height % 2:
        return im
    small = im.convert('RGBA').resize((im.width // 2, im.height // 2), Image.NEAREST)
    same = small.resize(im.size, Image.NEAREST).tobytes() == im.convert('RGBA').tobytes()
    return fine_dots(small) if same else im

def save(im, path, lossless=True, *, exact=False, hires=True):
    """hires=False: 부르는 쪽이 큰 원본에서 이미 고화질 크기(fit_hires)로 뽑은 그림이라 다시 키우지 않는다."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = fine_guest(im, path)
    k = hires_factor(path) if hires else 1
    if k > 1:
        if max(im.size) * k > 16383:
            sys.exit(f'{path}: {k}배로 키우면 WebP 한계(16383px)를 넘어요')
        im = im.resize((im.width * k, im.height * k), Image.NEAREST)
    if lossless: im.save(path, lossless=True, method=6, exact=exact)
    else: im.save(path, quality=90, method=6)

SERVICE_BASES = {'kamo', 'ollu', 'rangcho', 'sutkong'}
SERVICE_GUESTS = {key + suffix for key in SERVICE_BASES for suffix in ('', '-2', '-3')}
HD_WEBP_BASES = SERVICE_BASES | {'soongi', 'chamusae', 'solpangu', 'namuna', 'haeba', 'jinuk', 'danhong', 'dor', 'beoseo', 'bosong', 'eunaeng', 'puru'}
HD_WEBP_GUESTS = {guest + suffix for guest in HD_WEBP_BASES for suffix in ('', '-2', '-3')}
HD_GUESTS = {'hamtori', 'hamtori-2', 'hamtori-3'} | HD_WEBP_GUESTS
HD_GRID = {
    'front': (1, 1), 'portrait': (1, 1),
    'blink': (6, 2), 'soakBlink': (6, 2),
    'arrive': (6, 4), 'depart': (6, 4), 'turn': (6, 4),
}


def hd_motion(source, image, columns=12, rows=8):
    """Keep native WebP sheets intact. Strip only exact 2x pixel repetition from HD PNGs."""
    if source.suffix == '.webp':
        cell = 768 if source.stem == 'portrait' else 256
        if (image.format != 'WEBP' or image.mode != 'RGBA' or image.size != (cell * columns, cell * rows)
                or image.getchannel('A').getextrema() != (0, 255)):
            sys.exit(f'{source}은 {cell}px 투명 WebP 프레임 {columns}열 {rows}행이어야 해요')
        return image
    if image.mode != 'RGBA' or image.size != (320 * columns, 320 * rows):
        sys.exit(f'{source}은 320px 투명 프레임 {columns}열 {rows}행이어야 해요')
    native = half(image)
    if native.resize(image.size, Image.NEAREST).tobytes() != image.tobytes():
        sys.exit(f'{source}은 정확한 2배 픽셀 그림이어야 해요')
    return native


def load_dev_guests(art):
    """Keep the sheet layout and the original animation cycle length separate."""
    layouts = (
        ('front', 1, 1, {'src': 'front'}),
        ('idle', 4, 12, {'src': 'idle'}),
        ('blink', 4, 4, {'src': 'blink'}),
        ('walk', 4, 12, {'left': 'walk-left', 'right': 'walk-right'}),
        ('sideWalk', 4, 12, {'left': 'side-left', 'right': 'side-right'}),
        ('arrive', 3, 6, {'left': 'arrive-left', 'right': 'arrive-right'}),
        ('depart', 3, 6, {'left': 'depart-left', 'right': 'depart-right'}),
    )
    guests, images = {}, {}
    root = Path(art) / 'guests'
    doze_frames = {f'{guest}-{star}': frames
                   for guest in ('sleepy-duck', 'dulian', 'hamtori', 'jweri', *HD_WEBP_BASES)
                   for star, frames in ((2, 48), (3, 64))}
    for folder in sorted(root.glob('*/')):
        guest = {}
        hd = folder.name in HD_GUESTS
        service = folder.name in SERVICE_GUESTS
        webp = folder.name in HD_WEBP_GUESTS or service
        ext = '.webp' if webp else '.png'
        portrait = (('portrait', 1, 1, {'src': 'portrait'}),) if (folder / ('portrait' + ext)).is_file() else ()
        variants = (
            ('walkFront', 4, 12, {'src': 'walk-front'}),
            ('walkBack', 4, 12, {'src': 'walk-back'}),
            ('lookAround', 4, 12, {'src': 'look-around'}),
            ('doze', 4, doze_frames.get(folder.name, 32), {'src': 'doze'}),
            ('welcome', 4, 12, {'src': 'lantern-lift'}),
            ('checkCloth', 4, 12, {'src': 'check-cloth'}),
            ('guidePath', 4, 12, {'src': 'guide-path'}),
            ('herbScent', 4, 12, {'src': 'herb-scent'}),
            ('spinThread', 4, 12, {'src': 'spin-thread'}),
            ('healServe', 4, 12, {'src': 'heal-serve'}),
            ('letterServe', 4, 16, {'src': 'letter-serve'}),
            ('turn', 4, 4, {'left': 'turn-left', 'right': 'turn-right'}),
            ('attack', 4, 8, {'left': 'attack-left', 'right': 'attack-right'}),
            ('soakBlink', 4, 4, {'src': 'soak-blink'}),
        )
        four_way = all((folder / f'walk-{direction}{ext}').is_file() for direction in ('front', 'back'))
        extra = tuple(layout for layout in variants
                      if (four_way or folder.name.endswith(('-2', '-3'))) and
                      any((folder / (stem + ext)).is_file() for stem in layout[3].values()))
        # 손님 전용 장면이 없으면 실제 길 위에서 쓰는 입장·퇴장 방향만 요구한다.
        if service:
            active = (layouts[0], layouts[1], layouts[4],
                      ('arrive', 3, 6, {'left': 'arrive-left'}),
                      ('depart', 3, 6, {'right': 'depart-right'}))
            extra = (variants[-1],) if (folder / 'soak-blink.webp').is_file() else ()
            if not portrait:
                err(f'{folder}의 증명사진이 없어요')
        else:
            active = layouts
        for motion, columns, frames, files in active + portrait + extra:
            cell = 160 if hd and not webp else 256
            if webp and motion == 'portrait':
                cell = 768
            base_frames = frames
            rows = (frames + columns - 1) // columns
            if hd:
                columns, rows = HD_GRID.get(motion, (12, 8))
                frames = columns * rows
            sheet = {'w': cell, 'h': cell, 'columns': columns, 'frames': frames}
            if base_frames != frames:
                sheet['baseFrames'] = base_frames
            size = (cell * columns, cell * ((frames + columns - 1) // columns))
            for direction, stem in files.items():
                source = folder / (stem + ext)
                if not source.is_file():
                    err(f'{source} 이 없어요')
                    continue
                with Image.open(source) as original:
                    image = hd_motion(source, original, columns, rows) if hd or webp else original.convert('RGBA')
                if not webp and (image.size != size or image.getchannel('A').getextrema() != (0, 255)):
                    err(f'{source} 그림은 {size[0]}×{size[1]}px 투명 시트여야 해요')
                    continue
                target = f'img/guests/{folder.name}/{stem}.webp'
                images[target] = source if webp else image
                sheet[direction] = target
            guest[motion] = sheet
        guests[folder.name] = guest
    source = root / 'mood-bubbles.png'
    if source.is_file():
        with Image.open(source) as original:
            bubbles = original.convert('RGBA')
        alpha = bubbles.getchannel('A')
        if bubbles.size != (192, 128) or any(
            alpha.crop((x, y, x + 64, y + 64)).getextrema() != (0, 255)
            for y in (0, 64) for x in (0, 64, 128)
        ):
            err(f'{source}은 투명한 64×64px 말풍선 여섯 칸을 3열 2행으로 담아야 해요')
        else:
            images['img/guests/mood-bubbles.webp'] = bubbles
    return guests, images

def write_dev_images(images, update_world):
    page = Path('dev/index.html')
    before, data = page.read_text(encoding='utf-8').split('const WORLD=', 1)
    encoded, after = data.split(';\n// ===== WORLD DATA END =====', 1)
    world = json.loads(encoded)
    update_world(world)
    updated = json.dumps(world, ensure_ascii=False, separators=(',', ':'))
    for target, image in images.items():
        dest = Path('dev') / target
        if isinstance(image, Path):
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(image, dest)
        else:
            save(image, dest)
    if updated != encoded:
        page.write_text(before + 'const WORLD=' + updated + ';\n// ===== WORLD DATA END =====' + after, encoding='utf-8', newline='\n')

def write_dev_guests(guests, images):
    if not images:
        return
    write_dev_images(images, lambda world: world['guests'].update(guests))
    print('개발판 손님 그림 갱신:', ', '.join(guests))

# 원본 이름, 한 장의 너비, 왼쪽부터 출입문 중심까지의 거리(세계 좌표 픽셀)
INN_SHEETS = {
    3: ('Tent_Lv3', 320, 147),
    4: ('Inn_Lv4', 320, 156),
    5: ('Inn_Lv5', 320, 196),
    6: ('Inn_Lv6', 320, 196),
    7: ('Inn_Lv7', 400, 192),
    8: ('Inn_Lv8', 448, 219),
}

def prepare_inn_sheets(art, level, check_only):
    root = Path(art) / 'tent' / f'level-{level}'
    prefix, width, door_x = INN_SHEETS[level]
    height, frames = 256, 12
    data = {'w': width, 'h': height, 'doorX': door_x, 'frames': frames}
    images = {}
    for occupancy in ('empty', 'occupied'):
        data[occupancy] = {}
        for lighting, source_light in (('day', 'Day'), ('moon', 'Moonlight')):
            source = root / f'{prefix}_{source_light}_{occupancy.title()}_Sheet.png'
            with Image.open(source) as sheet:
                if sheet.mode != 'RGBA' or sheet.size != (width * 2, height * 2 * frames):
                    sys.exit(f'{source}에는 {width * 2}×{height * 2}px 투명 프레임 {frames}장이 세로로 들어가야 해요')
                native = half(sheet)
                if native.resize(sheet.size, Image.Resampling.NEAREST).tobytes() != sheet.tobytes():
                    sys.exit(f'{source}은 정확한 2배 픽셀 그림이어야 해요')
                alpha = native.getchannel('A')
                for y in range(0, native.height, height):
                    if alpha.crop((0, y, width, y + height)).getextrema() != (0, 255):
                        sys.exit(f'{source}의 {y // height + 1}번째 프레임은 배경이 투명한 여관 그림이어야 해요')
            target = f'img/tent-{level}-{occupancy}-{lighting}.webp'
            data[occupancy][lighting] = target
            if not check_only:
                images[target] = native
    if not check_only:
        write_dev_images(images, lambda world: world.update({f'inn{level}': data}))

# 9레벨부터는 화면 크기의 두 배 그림을 그대로 쓴다. 프레임마다 빈자리를 덜어 내고 바닥선 아래 20px을 남긴다.
INN9_FRAME, INN9_BOX = (1024, 640), (20, 84, 1004, 628)

def prepare_inn_9(art, check_only):
    width, height = INN9_FRAME
    left, top, right, bottom = INN9_BOX
    for name in ('day-idle', 'day-occupied', 'moon-idle', 'moon-occupied'):
        source = Path(art) / 'tent' / 'level-9' / f'{name}.webp'
        with Image.open(source) as sheet:
            if sheet.mode != 'RGBA' or sheet.size != (width, height * 12):
                sys.exit(f'{source}에는 {width}×{height}px 투명 프레임 12장이 세로로 들어가야 해요')
            native = Image.new('RGBA', (right - left, (bottom - top) * 12))
            for i in range(12):
                frame = sheet.crop((0, height * i, width, height * (i + 1)))
                box = frame.getchannel('A').getbbox()
                if not box or box[0] < left or box[1] < top or box[2] > right or box[3] != 608:
                    sys.exit(f'{source}의 {i + 1}번째 프레임이 자르는 자리를 벗어나요: {box}')
                native.paste(frame.crop(INN9_BOX), (0, (bottom - top) * i))
        if not check_only:
            save(native, Path('dev/img/inn-9') / f'{name}.webp')
    print('9레벨 여관의 낮·밤, 빈방·투숙 그림 4장 확인')

def dining_sheets(art, images, check_only):
    guests = {}
    root = Path(art) / 'restaurant' / 'dining'
    for source in sorted([*root.glob('*.png'), *root.glob('*.webp')]):
        target = f'img/restaurant/dining/{source.stem}.webp'
        with Image.open(source) as sheet:
            if source.stem in SERVICE_GUESTS and source.stem not in HD_GUESTS:
                native = hd_motion(source, sheet, 1, 24)
                boxes = [native.crop((0, y, 256, y + 256)).getbbox() for y in range(0, native.height, 256)]
                if not all(boxes):
                    sys.exit(f'{source}에 빈 식사 장면이 있어요')
                guests[source.stem] = {'src': target, 'columns': 1, 'frames': 24,
                                       'moodBottom': round(100 * (256 - min(b[1] for b in boxes)) / 256)}
                if not check_only:
                    images[target] = source
                continue
            if source.stem in HD_GUESTS:
                # HD cells already contain the seat offset at 55%, 76.875%.
                native = hd_motion(source, sheet)
                cell = native.width // 12
                boxes = [native.crop((x, y, x + cell, y + cell)).getbbox()
                         for y in range(0, native.height, cell) for x in range(0, native.width, cell)]
                if not all(boxes):
                    sys.exit(f'{source}에 빈 식사 장면이 있어요')
                head = min(box[1] for box in boxes)
                guests[source.stem] = {'src': target, 'columns': 12, 'frames': 96, 'baseFrames': 24,
                                       'moodBottom': round(100 * (cell - head) / cell)}
                if not check_only:
                    images[target] = source if source.suffix == '.webp' else native
                continue
            if sheet.mode != 'RGBA' or sheet.size != (1024, 1536) or not is_2x(sheet):
                sys.exit(f'{source}에는 256×256px 투명 프레임 24장이 4열로 들어가야 해요')
            native = half(sheet)
        # Both stalls align the seat with (88, 123) in this 160px dining frame.
        # The taller Dodoring has its own seated origin in the supplied illustration.
        offset = (19, 2) if source.stem == 'dodoring-2' else (24, 24)
        strip = Image.new('RGBA', (160, 160 * 24))
        head = 160
        for i in range(24):
            x, y = i % 4 * 128, i // 4 * 128
            cell = native.crop((x, y, x + 128, y + 128))
            box = cell.getchannel('A').getbbox()
            if not box:
                sys.exit(f'{source}의 {i + 1}번째 식사 장면이 비었어요')
            head = min(head, offset[1] + box[1])
            strip.paste(cell, (offset[0], i * 160 + offset[1]))
        guests[source.stem] = {'src': target, 'columns': 1, 'frames': 24, 'moodBottom': round(100 * (160 - head) / 160)}
        if not check_only:
            images[target] = fine_dots(strip)
    if not guests:
        sys.exit('식당에 사용할 손님 식사 그림이 없어요')
    return guests


def prepare_restaurant(art, check_only):
    root = Path(art) / 'restaurant'
    images, data = {}, {'w': 320, 'h': 256, 'frames': 24, 'level2': {'w': 464, 'h': 304, 'frames': 24}}
    for level, info, scale in [(1, data, 2), (2, data['level2'], 1)]:
        w, h = info['w'], info['h']
        for name, light in [('Day', 'day'), ('Moonlight', 'moon')]:
            path = (root / 'level-1' / f'Restaurant_Lv1_{name}_Sheet.png' if level == 1 else
                    root / 'level-2' / f'level-2-{light}.png')
            with Image.open(path) as sheet:
                if sheet.mode != 'RGBA' or sheet.size != (w * scale, h * scale * info['frames']):
                    sys.exit(f'{path}에는 {w * scale}×{h * scale}px 투명 프레임 24장이 세로로 들어가야 해요')
                native = half(sheet) if scale == 2 else sheet.copy()
            for i in range(info['frames']):
                frame = native.crop((0, i * h, w, (i + 1) * h))
                if frame.getextrema()[3] != (0, 255):
                    sys.exit(f'{path}의 {i + 1}번째 식당 그림을 확인해 주세요')
            info[light] = f'img/restaurant/level-{level}-{light}.webp'
            images[info[light]] = native
            if light == 'day':
                info['portrait'] = f'img/restaurant/level-{level}.webp'
                images[info['portrait']] = native.crop((0, 0, w, h))
    data['guests'] = dining_sheets(art, images, check_only)
    if not check_only:
        write_dev_images(images, lambda world: world.update(restaurant=data))
        # 2레벨 원본에 양쪽 의자와 그릇이 모두 들어 있다.
        for light in ('day', 'moon'):
            Path(f'dev/img/restaurant/extra-seat-{light}.webp').unlink(missing_ok=True)

# 3레벨 식당은 멈춘 그림 한 장에 움직이는 네 곳(천, 아궁이, 등불, 김)만 24장씩 겹친다. 전체를 24장 펼치면 60MB가 넘는다.
# 칸마다 둘레 8px을 더 담아 화면에서 줄여 그려도 옆 칸이 비치지 않는다. 자리는 index.html의 RESTAURANT3_PARTS와 같다.
RESTAURANT3_BOX = (23, 80, 1001, 626)
RESTAURANT3_PARTS = [((218, 340, 830, 378), (8, 8)), ((136, 486, 296, 604), (8, 62)), ((828, 356, 976, 430), (184, 62)), ((186, 350, 268, 444), (348, 62))]
RESTAURANT3_CELL = (628, 188)

def prepare_restaurant_3(art, check_only):
    cw, ch = RESTAURANT3_CELL
    for light in ('day', 'moon'):
        source = Path(art) / 'restaurant' / 'level-3' / f'level-3-{light}.webp'
        with Image.open(source) as sheet:
            if sheet.mode != 'RGBA' or sheet.size != (1024, 640 * 24):
                sys.exit(f'{source}에는 1024×640px 투명 프레임 24장이 세로로 들어가야 해요')
            frames = [sheet.crop((0, 640 * i, 1024, 640 * (i + 1))) for i in range(24)]
        left, top, right, bottom = RESTAURANT3_BOX
        still, parts, solid = frames[0].copy(), Image.new('RGBA', (cw * 4, ch * 6)), frames[0].getchannel('A')
        moving = Image.new('L', still.size)
        for i, frame in enumerate(frames):
            box = frame.getchannel('A').getbbox()
            if not box or box[0] < left or box[1] < top or box[2] > right or box[3] != 608:
                sys.exit(f'{source}의 {i + 1}번째 프레임이 자르는 자리를 벗어나요: {box}')
            solid = ImageChops.darker(solid, frame.getchannel('A'))
            for channel in ImageChops.difference(frames[0], frame).split():
                moving = ImageChops.lighter(moving, channel)
            for (x0, y0, x1, y1), (sx, sy) in RESTAURANT3_PARTS:
                parts.paste(frame.crop((x0 - 8, y0 - 8, x1 + 8, y1 + 8)), (i % 4 * cw + sx - 8, i // 4 * ch + sy - 8))
        # 움직이는 동안 비는 점은 멈춘 그림에서 지운다. 등불이 흔들릴 때 자국이 남지 않는다.
        holes = ImageChops.multiply(moving.point(lambda v: 255 if v else 0), ImageChops.invert(solid))
        still.paste((0, 0, 0, 0), mask=holes)
        for i, frame in enumerate(frames):
            drawn = still.copy()
            for (x0, y0, x1, y1), (sx, sy) in RESTAURANT3_PARTS:
                x, y = i % 4 * cw + sx, i // 4 * ch + sy
                drawn.alpha_composite(parts.crop((x, y, x + x1 - x0, y + y1 - y0)), (x0, y0))
            if drawn.tobytes() != frame.tobytes():
                sys.exit(f'{source}의 {i + 1}번째 프레임에 네 곳 밖에서 움직이는 점이 있어요')
        if not check_only:
            save(still.crop(RESTAURANT3_BOX), Path('dev/img/restaurant-3') / f'{light}.webp')
            save(parts, Path('dev/img/restaurant-3') / f'{light}-parts.webp')
    print('3레벨 식당의 낮·밤 그림 24장씩 확인')

def prepare_hearth(art, check_only):
    """벽돌과 선반은 원본 좌표로 그리고 화덕은 중복 픽셀만 뺀다."""
    for level in (1, 2):
        for part, size in (('room', (2880, 1080)), ('stove', (1760, 1760))):
            src = Path(art) / 'inn-hearth' / f'level-{level}-{part}.png'
            with Image.open(src) as original:
                image = original.convert('RGBA')
            if image.size != size or not is_2x(image):
                sys.exit(f'{src}의 크기와 2배 픽셀을 확인해 주세요')
            if image.getchannel('A').getextrema() != ((0, 255) if part == 'stove' else (255, 255)):
                sys.exit(f'{src}의 투명 영역을 확인해 주세요')
            if not check_only:
                out = Path('dev/img/inn-hearth') / (src.stem + '.webp')
                save(half(image) if part == 'stove' else image.convert('RGB'), out, exact=True)


def prepare_kitchen(art, check_only):
    root = Path(art) / 'restaurant' / 'kitchen'
    dest = Path('dev/img/restaurant/kitchen')
    with Image.open(root.parent / 'hearth' / 'background.png') as wall:
        if wall.size != (768, 406):
            sys.exit('화덕 주방 배경은 768×406px 그림이 필요해요')
        if check_only:
            wall.verify()
        else:
            save(wall, dest.parent / 'hearth' / 'background.webp')
    with Image.open(root / 'cauldron.webp') as stove:
        if stove.n_frames != 24:
            sys.exit('조리용 솥의 24프레임을 확인해 주세요')
        if not check_only:
            dest.mkdir(parents=True, exist_ok=True)
            (dest / 'cauldron.webp').write_bytes((root / 'cauldron.webp').read_bytes())
    with Image.open(root / 'cauldron.png') as still:
        if not check_only:
            save(still, dest / 'cauldron-still.webp')
    for source in sorted((root.parent / 'order-tickets').glob('*.png')):
        with Image.open(source) as sprite:
            if check_only:
                sprite.verify()
            else:
                if source.stem in ('slime-pudding', 'mushroom-pudding', 'fried-bat-wings', 'bone-soup'):
                    sprite.thumbnail((256, 256), Image.Resampling.LANCZOS)
                save(sprite, dest.parent / 'order-tickets' / (source.stem + '.webp'))
    source = Path(art) / 'restaurant' / 'recipes' / 'slime-pudding.png'
    with Image.open(source) as original:
        icon = original.convert('RGBA')
        bounds = icon.getchannel('A').getbbox()
        if not bounds:
            sys.exit(f'{source}에 푸딩 그림이 필요해요')
        if not check_only:
            icon = icon.crop(bounds)
            icon.thumbnail((320, 320), Image.Resampling.LANCZOS)
            save(icon, dest.parent / 'recipes' / 'slime-pudding.webp')

def prepare_guestbook(art, check_only):
    root = Path(art) / 'guestbook'
    portraits, images = {}, {}
    for source in [root / 'paper.png', root / 'oak.png', *sorted(root.glob('*/[23].png'))]:
        target = Path('img/guestbook') / source.relative_to(root).with_suffix('.webp')
        with Image.open(source) as image:
            images[target] = image.convert('RGBA')
        if source.parent != root:
            portraits.setdefault(source.parent.name, {})[source.stem] = target.as_posix()
    # 미연의 스킬 아이콘은 도감에서 최대 48px로 보인다.
    with Image.open(root / 'slippery.png') as icon:
        if icon.mode != 'RGBA' or icon.getchannel('A').getextrema() != (0, 255):
            sys.exit('미연의 스킬 그림에는 투명한 배경이 필요해요')
        dest = Path('img/guestbook/slippery.webp')
        images[dest] = fit_hires(icon, Path('dev') / dest, (144, 144), Image.Resampling.LANCZOS)
    for name in ('anonymous-guest', 'oakleaf-potion', 'wooden-cookbook', 'bag', 'chest', 'mushroom-soup'):
        source = root / 'catalog' / f'{name}.png'
        with Image.open(source) as image:
            if image.mode != 'RGBA' or image.width != image.height or image.getchannel('A').getextrema() != (0, 255) or not is_2x(image):
                sys.exit(f'{source}은 투명한 정사각형 2배 픽셀 그림이어야 해요')
            images[Path('img/guestbook/catalog') / f'{name}.webp'] = half(image)
    if check_only:
        return

    def set_portraits(world):
        if portraits:
            world['guestbookPortraits'] = portraits
        else:
            world.pop('guestbookPortraits', None)
    write_dev_images(images, set_portraits)

def prepare_item_icons(art, check_only):
    # F·E 재료의 원본은 게임 크기의 두 배다.
    for name in ('twig', 'pebble', 'leaf', 'leather', 'bone', 'gravel', 'rope', 'slime-jelly',
                 'wolf-tooth', 'bat-wing', 'spider-silk', 'broken-arrow', 'worn-glove', 'wild-mushroom'):
        source = Path(art) / 'items' / f'{name}.png'
        with Image.open(source) as icon:
            if icon.size != (128, 128) or icon.mode != 'RGBA' or icon.getchannel('A').getextrema() != (0, 255):
                sys.exit(f'{source}은 128×128px 투명 PNG여야 해요')
            native = half(icon)
            if native.resize(icon.size, Image.Resampling.NEAREST).tobytes() != icon.tobytes():
                sys.exit(f'{source}은 정확한 2배 픽셀 그림이어야 해요')
            if not check_only:
                save(native, Path('dev/img/items') / f'{name}.webp', exact=True)

    # D 재료는 원본에 포함된 64px 게임용 그림을 그대로 쓴다.
    for name in ('goblin-dagger', 'skeleton-bone-fragment', 'mana-stone-fragment', 'venom-stinger',
                 'troll-hide', 'boar-meat', 'rusty-key'):
        source = Path(art) / 'items' / f'{name}.png'
        with Image.open(source) as icon:
            if icon.size != (64, 64) or icon.mode != 'RGBA' or icon.getchannel('A').getextrema() != (0, 255):
                sys.exit(f'{source}은 64×64px 투명 PNG여야 해요')
            if not check_only:
                save(icon, Path('dev/img/items') / f'{name}.webp', exact=True)

    # 밭에 표시하는 성장 시트와 수확물 아이콘은 별도 원본이다.
    for source in sorted((Path(art) / 'items/crops').glob('*.png')):
        with Image.open(source) as icon:
            if icon.size != (256, 256) or icon.mode != 'RGBA' or icon.getchannel('A').getextrema() != (0, 255):
                sys.exit(f'{source}은 256×256px 투명 PNG여야 해요')
            if not check_only:
                save(icon, Path('dev/img/items/crops') / (source.stem + '.webp'), exact=True)

    for tier in ('uncommon', 'rare', 'high', 'hero', 'legendary', 'unique', 'legend'):
        filename = f'border-{tier}'
        source = Path(art) / 'items' / 'borders' / f'{filename}.png'
        with Image.open(source) as border:
            if border.size != (64, 64) or border.mode != 'RGBA' or border.getpixel((32, 32))[3] != 0:
                sys.exit(f'{source}은 가운데가 투명한 64×64px 등급 테두리여야 해요')
            if not check_only:
                save(border, Path('dev/img/items/borders') / f'{filename}.webp', exact=True)

def prepare_loading_art(art, check_only):
    """로딩 화면 일러스트. 픽셀 격자가 없는 회화풍 그림이라 부드럽게(LANCZOS) 다루고 손실 WebP로 가볍게 저장한다.
    원본: art/ui/loading/loading.png(있으면 우선) 또는 loading.webp. 화면에는 자르지 않고 맞춰 줄여 보여 주고,
    남는 위아래·양옆은 같은 그림을 흐리게 깐 작은 그림(loading-blur.webp)으로 채운다."""
    folder = Path(art) / 'ui' / 'loading'
    source = next((folder / n for n in ('loading.png', 'loading.webp') if (folder / n).exists()), None)
    if not source:
        sys.exit(f'{folder}/loading.png 또는 loading.webp가 필요해요')
    with Image.open(source) as im:
        im = im.convert('RGB')
        w, h = im.size
        print(f'{source.name}: {w}×{h}px, 비율 {w / h:.3f}')
        if w < 1280 or h < 720:
            sys.exit('로딩 그림은 1280×720px 이상이어야 해요')
        if check_only:
            return
        if w > 1920:
            im = im.resize((1920, round(h * 1920 / w)), Image.Resampling.LANCZOS)
        out = Path('dev/img/loading')
        out.mkdir(parents=True, exist_ok=True)
        im.save(out / 'loading.webp', 'WEBP', quality=82, method=6)
        blur = im.resize((96, round(96 * im.height / im.width)), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(3))
        blur.save(out / 'loading-blur.webp', 'WEBP', quality=70, method=6)
        for f in ('loading.webp', 'loading-blur.webp'):
            print(f'  dev/img/loading/{f}: {(out / f).stat().st_size // 1024}KB')

def prepare_currency_icons(art, check_only):
    for name in ('oak-leaf-coin', 'inn-voucher'):
        for size in (256, 96):
            source = Path(art) / 'currency' / f'{name}-{size}.png'
            with Image.open(source) as icon:
                if icon.size != (size, size) or icon.mode != 'RGBA' or icon.getchannel('A').getextrema() != (0, 255):
                    sys.exit(f'{source}은 {size}×{size}px 투명 PNG여야 해요')
                # The artist supplied a separate small drawing for use at UI sizes.
                if size == 96 and not check_only:
                    save(icon, Path('dev/img/currency') / f'{name}.webp', exact=True)

def prepare_attendance_art(art, check_only):
    """출석 이벤트 그림. 아이콘은 2배 픽셀이라 NEAREST로 절반, 도장·효과 시트는 부드러운 그림이라 LANCZOS로 절반 크기로 저장한다.
    시트 셀 크기: 도장 256×320(8열×3행, 22프레임), 보상 효과 352×352(8열×4행, 25프레임)."""
    plan = (
        ('icon', (256, 256), Image.Resampling.NEAREST),
        ('mystery', (24, 24), None),
        ('seal-normal', (144, 144), Image.Resampling.LANCZOS),
        ('seal-gold', (144, 144), Image.Resampling.LANCZOS),
        ('stamp-normal', (2048, 960), Image.Resampling.LANCZOS),
        ('stamp-gold', (2048, 960), Image.Resampling.LANCZOS),
        ('reward-burst', (2816, 1408), Image.Resampling.LANCZOS),
    )
    for name, size, method in plan:
        source = Path(art) / 'ui' / 'attendance' / f'{name}.png'
        with Image.open(source) as original:
            image = original.convert('RGBA')
        if image.size != size or image.getchannel('A').getextrema()[0] != 0:
            sys.exit(f'{source}은 {size[0]}×{size[1]}px 투명 PNG여야 해요')
        if check_only:
            continue
        if method is not None:
            image = image.resize((size[0] // 2, size[1] // 2), method)
        save(image, Path('dev/img/attendance') / f'{name}.webp', exact=True)

def prepare_plot_lantern(art, check_only):
    """빈 밭의 등불은 원본과 함께 제공된 무손실 게임용 그림을 그대로 쓴다."""
    source = Path(art) / 'plot-lantern'
    dest = Path('dev/img/plot-lantern')
    for name in ('normal', 'hover', 'pressed', 'disabled'):
        for ext, size in (('png', 1024), ('webp', 256)):
            path = source / f'{name}.{ext}'
            with Image.open(path) as image:
                if image.size != (size, size) or image.convert('RGBA').getchannel('A').getextrema() != (0, 255):
                    sys.exit(f'{path}: {size}×{size} 투명 그림 필요')
        if not check_only:
            dest.mkdir(parents=True, exist_ok=True)
            (dest / f'{name}.webp').write_bytes((source / f'{name}.webp').read_bytes())


def prepare_farm_2(art, check_only):
    """2레벨 농장. 낮 그림만 쓰고 시간대 색은 게임이 입힌다. 24장 중 첫 장은 정지 허수아비와 같아야 한다."""
    source, dest = Path(art) / 'farm/lv2', Path('dev/img/farm-2')
    images = {}
    for name, size in (('field-day', (1024, 512)), ('scarecrow-day', (1024, 512)), ('scarecrow-wind-day', (192, 224 * 24))):
        with Image.open(source / (name + '.webp')) as image:
            if image.mode != 'RGBA' or image.size != size:
                sys.exit(f'{name}: {size} 투명 그림이어야 해요')
            images[name] = image.copy()
    field, stand, wind = images.values()
    if field.getchannel('A').getbbox()[3] != 480:
        sys.exit('2레벨 농장의 땅에 닿는 높이가 480이 아니에요')
    first = Image.new('RGBA', stand.size)
    first.paste(wind.crop((0, 0, 192, 224)), (416, 96))
    if ImageChops.difference(first.convert('RGBa'), stand.convert('RGBa')).getbbox(alpha_only=False):
        sys.exit('허수아비 움직임의 첫 장이 정지 그림과 달라요')
    still = stand.copy()
    still.alpha_composite(field)
    if not check_only:
        save(field, dest / 'field.webp')
        save(wind, dest / 'wind.webp')
        save(still.crop(still.getchannel('A').getbbox()), dest / 'still.webp')
    print('2레벨 농장의 밭과 허수아비 24장 확인')

def prepare_farm(art, check_only):
    """Keep the supplied neutral artwork. The world applies its own time-of-day tint."""
    prepare_plot_lantern(art, check_only)
    source = Path(art) / 'farm/lv1'
    dest = Path('dev/img/farm')
    for name, size in (('decor', (1024, 340)), ('wood', (384, 216)), ('basket', (96, 96)),
                       ('shoot', (96, 96)), ('wheat', (96, 96))):
        with Image.open(Path(art) / 'farm/meadow' / (name + '.png')) as image:
            if image.mode != 'RGBA' or image.size != size:
                sys.exit(f'{name}: {size} RGBA PNG 필요')
            if not check_only:
                save(image, dest / 'meadow' / (name + '.webp'), exact=True)

    for name, size in (('farm_lv1_ground', (768, 192)), ('farm_lv1_still', (768, 192)),
                       ('scarecrow_wind_24_6x4', (768, 512))):
        with Image.open(source / (name + '.png')) as image:
            if image.mode != 'RGBA' or image.size != size:
                sys.exit(f'{name}: {size} RGBA PNG 필요')
            if name.startswith('scarecrow'):
                strip = Image.new('RGBA', (128, 128 * 24))
                for i in range(24):
                    x, y = 128 * (i % 6), 128 * (i // 6)
                    strip.paste(image.crop((x, y, x+128, y+128)), (0, i*128))
                image = strip
            if not check_only:
                save(image, dest / (name.split('_')[-1] + '.webp' if name.startswith('farm_') else 'wind.webp'), exact=True)

    with Image.open(Path(art) / 'farm/unknown-seed.png') as seed:
        if seed.mode != 'RGBA' or seed.size != (256, 256):
            sys.exit('미지의 씨앗: 256×256 RGBA PNG 필요')
        if not check_only:
            save(seed.resize((512, 512), Image.NEAREST), dest / 'unknown-seed.webp', exact=True)  # 상점 칸에서 크게 보인다

    # FARM_SEEDS 순서로 낮·저녁·밤이 열, 새싹·성장·수확이 행이다.
    # 한 칸은 화면의 128×128을 4배로 그린 원본이며 흙에 닿는 높이도 112×4다.
    cell = 512
    grades = ('common', 'uncommon', 'rare', 'advanced', 'heroic', 'legendary', 'unique', 'legend')
    for index, grade in enumerate(grades):
        path = Path(art) / 'farm/crops' / (grade + '_growth_3x3.png')
        with Image.open(path) as sheet:
            if sheet.mode != 'RGBA' or sheet.size != (cell * 3, cell * 3):
                sys.exit(f'{path}: 1536×1536 RGBA PNG 필요')
            alpha = sheet.getchannel('A')
            for y in range(0, sheet.height, cell):
                for x in range(0, sheet.width, cell):
                    bounds = alpha.crop((x, y, x + cell, y + cell)).getbbox()
                    if not bounds or bounds[3] != 448:
                        sys.exit(f'{path}: 작물 바닥 기준점 오류 ({x}, {y})')
            if not check_only:
                save(sheet, dest / f'crops-{index}.webp', exact=True, hires=False)


def prepare_ranking_art(art, check_only):
    """단상은 발 위치가 맞도록 여백까지 원본 규격을 유지한다."""
    sizes = {
        'ranking-trophy': (256, 256), 'table-header': (768, 64),
        'row-normal': (768, 52), 'row-self': (768, 52), 'self-badge': (44, 30),
        'table-frame-9slice': (96, 96), 'scrollbar-track': (20, 120), 'scrollbar-thumb': (14, 54),
    }
    for rank, medal in enumerate(('gold', 'silver', 'bronze'), 1):
        sizes[f'podium-rank{rank}'] = (256, 192)
        for side in ('left', 'right'):
            sizes[f'laurel-{medal}-{side}'] = (48, 56)
    for name, size in sizes.items():
        source = Path(art) / 'ui' / 'ranking' / f'{name}.png'
        with Image.open(source) as image:
            if image.size != size or image.mode != 'RGBA':
                sys.exit(f'{source}은 {size[0]}×{size[1]}px RGBA PNG여야 해요')
            if not check_only:
                save(image, Path('dev/img/ranking') / f'{name}.webp', exact=True)


KEEPER_POSES = ('front', 'front-right', 'right', 'back-right', 'back', 'back-left', 'left', 'front-left')


def prepare_ui_icon(path, dest, check_only, *, size=(128, 128)):
    """여백의 거의 투명한 점은 경계 계산에서만 제외하고 아이콘 비율을 유지한다."""
    with Image.open(path) as source:
        icon = source.convert('RGBA')
    bounds = icon.getchannel('A').point(lambda a: a if a >= 5 else 0).getbbox()
    if not bounds:
        sys.exit(f'{path}에 아이콘 그림이 필요해요')
    if not check_only:
        save(fit_hires(icon.crop(bounds), dest, size, Image.Resampling.LANCZOS), dest, exact=True, hires=False)


def prepare_costume_sheets(folder, out, check_only):
    """원본의 2배 픽셀과 256px 프레임을 확인한다. 착용 그림의 원점은 그대로 둔다."""
    for name, cols, rows in [('icon', 1, 1), ('standing', 4, 2), ('walk', 12, 1), ('sweep-start', 12, 1)]:
        path = folder / 'icon.png' if name == 'icon' else folder / 'sheets' / f'{name}.png'
        with Image.open(path) as source:
            sheet = source.convert('RGBA')
        reduced = half(sheet)
        if sheet.size != (cols * 256, rows * 256) or reduced.resize(sheet.size, Image.NEAREST).tobytes() != sheet.tobytes():
            sys.exit(f'{path}은 2배 픽셀 그림 {cols}×{rows}칸이어야 해요')
        for i in range(cols * rows):
            x, y = i % cols * 128, i // cols * 128
            frame = reduced.crop((x, y, x + 128, y + 128))
            if not frame.getbbox():
                sys.exit(f'{path}의 {i+1}번 그림이 비어 있어요')
            if name == 'standing' and not check_only:
                save(frame, out / f'{KEEPER_POSES[i]}.webp', exact=True)
        if not check_only and name != 'standing':
            save(reduced.crop(reduced.getbbox()) if name == 'icon' else reduced, out / f'{name}.webp', exact=True)


def prepare_hd_costumes(art, check_only):
    """고화질 몸(000, 페인트)과 그 위에 겹치는 옷. 256px 칸을 줄이지 않고 쓰며 몸은 발 위치(아래 16px)를 확인한다."""
    layouts = {'standing': (4, 2), 'walk': (6, 4), 'sweep-start': (6, 4), 'dance': (12, 5), 'archer': (6, 4)}
    for folder in sorted((Path(art) / 'player' / 'hd').iterdir()):
        if folder.name == 'rig' or not folder.is_dir():
            continue
        out = Path('dev/img/keeper-hd') / folder.name
        body = folder.name == '000-body' or folder.name.endswith('-paint')
        if (folder / 'icon.png').is_file():
            prepare_ui_icon(folder / 'icon.png', out / 'icon.webp', check_only)
        # 손장식은 무대에서 따로 띄우고, 조교 머리띠는 무대에서만 쓴다.
        for name in {'010-apple-book': ('standing', 'walk', 'sweep-start'), 'coach-band': ('standing', 'dance')}.get(folder.name, layouts):
            cols, rows = layouts[name]
            with Image.open(folder / f'{name}.png') as source:
                sheet = source.convert('RGBA')
            if sheet.size != (cols * 256, rows * 256):
                sys.exit(f'{folder}/{name}은 256px {cols}×{rows}칸이어야 해요')
            for i in range(cols * rows):
                x, y = i % cols * 256, i // cols * 256
                frame = sheet.crop((x, y, x + 256, y + 256))
                box = frame.getbbox()
                if not box or body and box[3] > 241:
                    sys.exit(f'{folder}/{name}의 {i+1}번 그림이 비었거나 발이 바닥보다 내려왔어요')
                if name == 'standing' and not check_only:
                    if folder.name != 'coach-band' or KEEPER_POSES[i] == 'front':
                        save(frame, out / f'stand-{KEEPER_POSES[i]}.webp', exact=True)
            if name != 'standing' and not check_only:
                save(sheet, out / f'{name}.webp', exact=True)


def prepare_shop_scenes(art, check_only):
    from io import BytesIO
    src = Path(art) / 'ui/shop/scenes'
    out = Path('dev/img/shop/feature')
    for name in ('reading-cafe', 'moon-orchard', 'pearl-reader', 'dusk-summon'):
        dest = out / (name + '.webp')
        with Image.open(src / (name + '.png')) as scene:
            w, h = (8, 5) if name == 'dusk-summon' else (2, 1)
            if scene.width * h != scene.height * w:
                sys.exit(f'{name}: 뽑기 배경은 가로세로 {w}:{h}이어야 합니다')
            encoded = BytesIO()
            scene.convert('RGB').save(encoded, format='WEBP', quality=90, method=6)
            if check_only:
                if not dest.exists() or dest.read_bytes() != encoded.getvalue():
                    sys.exit(f'{dest}: 뽑기 배경을 다시 준비하세요')
            else:
                out.mkdir(exist_ok=True, parents=True)
                dest.write_bytes(encoded.getvalue())
    # 볼드모트의 무음 반복 영상은 게임용으로 준비된 파일을 그대로 쓴다.
    movie = src / 'dusk-summon.mp4'
    dest = out / movie.name
    if check_only:
        if not dest.exists() or dest.read_bytes() != movie.read_bytes():
            sys.exit(f'{dest}: 직원 뽑기 영상을 다시 준비하세요')
    else:
        shutil.copyfile(movie, dest)
    print('뽑기 배경 4장, 직원 뽑기 영상 1편 확인')


def write_outfit(out, layers, series, check_only):
    expected = {k + '.webp' for k in layers}
    if check_only:
        if expected != {f.name for f in out.glob('*.webp')}:
            sys.exit(f'{out}: {series} 그림 목록이 달라요')
    else:
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob('*.webp'):
            if old.name not in expected:
                old.unlink()
    for key, source in layers.items():
        dest = out / (key + '.webp')
        if isinstance(source, Path):
            if not check_only:
                shutil.copyfile(source, dest)
            elif source.read_bytes() != dest.read_bytes():
                sys.exit(f'{dest}: {series} 코스튬을 다시 준비하세요')
        elif not check_only:
            # 작은 아이콘을 압축할 때 투명한 칸의 RGB까지 정면 원화와 같게 둔다.
            Image.fromarray(source).save(dest, lossless=True, method=4, quality=85,
                                         exact=(key == 'icon'))
        else:
            with Image.open(dest) as image:
                if not np.array_equal(image.convert('RGBA'), source):
                    sys.exit(f'{dest}: {series} 코스튬을 다시 준비하세요')


def prepare_outfit(art, check_only, series, names=()):
    # 표정별 가림판은 쓰지 않는다. 옷장과 동작에 같은 얼굴선을 쓴다.
    sys.path.insert(0, str(Path(__file__).resolve().parent / 'hd-wear'))
    from fit3 import collection
    import face3, portrait3, wardrobe
    sys.path.pop(0)
    base = Path(art) / 'player' / series / 'ready'
    target = Path('dev/img/innkeeper')
    groups = {
        'hair': dict.fromkeys(wardrobe.HAIR),
        'faces': dict.fromkeys(names or face3.FACES),
        'pearl': {'046-pearl-curls': None, '047-pearl-eyes': None, '048-mocha-cape': 14,
                  '049-ivory-boots': 13, '050-ivory-gloves': 21, 'pearl': 42},
        'starlight': {'052-silver-waves': None, '053-violet-plume': 9, '054-violet-eyes': None,
                  '055-night-dress': 14, '056-star-halo': 3},
        'track': {'057-chestnut-hair': None, '058-brown-eyes': None, '059-track-jacket': 38,
                  '060-faded-jeans': 17, '061-low-sneakers': 13}
    }[series]
    if series == 'faces':
        book = Path(art) / 'player' / 'base3' / 'wear.json'
        base_faces = json.loads(book.read_text(encoding='utf-8'))
        if groups.keys() - face3.FACES.keys():
            sys.exit('등록된 표정 이름을 확인하세요')
    atlas = Path(art) / 'player' / 'wardrobe'
    for name, count in groups.items():
        if name in face3.FACES:
            layers = {'wear-' + pose: a for pose, a in face3.render(name, atlas).items()}
            # 기존 12종은 export3로도 같은 얼굴이 나오게 기본 도트 원본을 맞춘다.
            dots = Path(art) / 'player' / 'base3' / 'dots' / name
            if series == 'faces' and name in base_faces:
                write_outfit(dots, layers, series, check_only)
            layers.update(face3.originals(name, atlas))
            front = Image.fromarray(layers['wear-front'])
            layers['icon'] = np.asarray(front.crop(front.getbbox()))
            write_outfit(target / name, layers, series, check_only)
            continue
        if name in wardrobe.HAIR:
            write_outfit(target / name, wardrobe.hair(name, atlas), series, check_only)
            continue
        files = sorted((base / name).glob('*.webp'))
        if len(files) != count or not (base / name / 'icon.webp').is_file():
            sys.exit(f'{name}: 겹 그림과 옷장 아이콘 {count}장을 확인하세요')
        out = target / name
        layers = collection(base / name)
        if name in wardrobe.FABRIC:
            wardrobe.dress(name, layers, atlas)
        else:
            layers['icon'] = base / name / 'icon.webp'
        write_outfit(out, layers, series, check_only)
    if series == 'pearl':
        write_outfit(target / 'skin-shade', wardrobe.exposed_skin(target), '목과 맨손의 명암', check_only)
    # 머리 원본에는 손대지 않고 최종 앞머리의 투명 경계에서 각도별로 한 번만 만든다.
    if series in ('faces', 'hair'):
        ears = {}
        for tone in ('charcoal', 'light', 'pearl', 'pale'):
            for pose in ('front-left', 'front-right'):
                with Image.open(target / tone / f'body-{pose}.webp') as image:
                    ears[f'{tone}-{pose}'] = portrait3.ear(np.asarray(image.convert('RGBA')), pose == 'front-left', atlas)
        write_outfit(target / 'ear', ears, '본판 귀', check_only)
        shades = {}
        for hair in wardrobe.HAIR:
            for pose in face3.DIRECTIONS:
                with Image.open(target / hair / f'wear-{pose}.webp') as image:
                    shades[f'{hair}-{pose}'] = face3.bang_shade(np.asarray(image.convert('RGBA')), pose, hair, atlas)
        write_outfit(target / 'face-shade', shades, '앞머리 그림자', check_only)
    print(f'{series} 코스튬 {len(groups)}종 확인')


def prepare_costumes(art, check_only):
    """착용본으로 좌표를 검증한다. 착용 레이어는 원점을 유지하고 아이콘만 여백을 뺀다."""
    ui = Path(art) / 'ui' / 'wardrobe'
    dest = Path('dev/img/shop/costumes')
    prepare_ui_icon(ui / 'frame.png', dest / 'frame.webp', check_only, size=(384, 128))
    prepare_ui_icon(ui / 'hanger.png', dest / 'hanger.webp', check_only)
    player = Path(art) / 'player'
    for folder in sorted((player / 'costumes').glob('[0-9][0-9][0-9]-*')):
        out = dest / folder.name
        if (folder / 'sheets').is_dir():
            prepare_costume_sheets(folder, out, check_only)
            continue
        # 페인트는 의상 아래에 쓰는 전신 그림이라 기본 몸과 윤곽이 같아야 한다.
        paint = (folder / 'standing').is_dir()
        # 두 하의의 착용본에는 흰 티도 들어 있다. 검증에만 쓰고 게임용 하의는 따로 저장한다.
        base = player / 'standing'
        if folder.name in ('002-black-shorts', '003-olive-skirt'):
            base = player / 'costumes' / '001-white-tee' / 'on-player'
        icon_path = folder / 'icon.png'
        if paint or icon_path.is_file():
            prepare_ui_icon(icon_path, out / 'icon.webp', check_only)
        for pose in KEEPER_POSES:
            with Image.open(folder / ('standing' if paint else 'overlay') / f'{pose}.png') as source:
                layer = source.convert('RGBA')
            if layer.size != (256, 256) or not layer.getbbox() or not is_2x(layer):
                sys.exit(f'{folder}/{pose} 레이어는 256×256px 2배 픽셀 그림이어야 해요')
            with Image.open(base / f'{pose}.png') as original:
                body = original.convert('RGBA')
            if paint:
                if layer.getchannel('A').tobytes() != body.getchannel('A').tobytes():
                    sys.exit(f'{folder}/{pose} 페인트의 윤곽이 기본 모습과 달라요')
            else:
                with Image.open(folder / 'on-player' / f'{pose}.png') as reference:
                    worn = Image.alpha_composite(body, layer)
                    if worn.size != reference.size or worn.tobytes() != reference.convert('RGBA').tobytes():
                        sys.exit(f'{folder}/{pose} 레이어를 합친 모습이 착용본과 달라요')
            if not check_only:
                sprite = half(layer)
                save(sprite, out / f'{pose}.webp', exact=True)
                if pose == 'front' and not icon_path.is_file():
                    save(sprite.crop(sprite.getbbox()), out / 'icon.webp', exact=True)


def prepare_keeper_hud(art, check_only):
    """여관 주인 정보 패널. 원본이 이미 화면 1배 크기(도트 2×2px)라 크기를 그대로 두고 무손실 WebP로 저장한다.
    배치 좌표는 art/ui/innkeeper-hud/layout.json을 참고해 index.html의 CSS에 옮겼다."""
    plan = (
        ('panel', (282, 90)),
        ('portrait_frame', (64, 64)),
        ('level_badge', (50, 22)),
        ('xp_track', (180, 14)),
        ('xp_fill', (176, 10)),
        ('xp_end', (2, 8)),
    )
    for name, size in plan:
        source = Path(art) / 'ui' / 'innkeeper-hud' / f'{name}.png'
        with Image.open(source) as original:
            image = original.convert('RGBA')
        if image.size != size:
            sys.exit(f'{source}은 {size[0]}×{size[1]}px PNG여야 해요')
        if not check_only:
            save(image, Path('dev/img/keeper') / f"{name.replace('_', '-')}.webp", exact=True)
        # 체력 막대: 경험치 막대(초록)와 같은 그림을 빨간 팔레트로 바꿔 hp-fill·hp-end를 만든다.
        if name in ('xp_fill', 'xp_end'):
            red = {(128, 155, 84): (184, 58, 48), (83, 107, 56): (122, 32, 30), (178, 201, 123): (230, 106, 84), (180, 198, 125): (238, 124, 100)}
            hp = image.copy()
            hp.putdata([(*red.get(px[:3], px[:3]), px[3]) for px in image.getdata()])
            if not check_only:
                save(hp, Path('dev/img/keeper') / f"{name.replace('xp_', 'hp-')}.webp", exact=True)
    # 플레이어 8방향 서 있는 그림: 256×256 2배 픽셀 → 128×128. 기준점(발밑)은 원본 (128, 240).
    for name in KEEPER_POSES:
        source = Path(art) / 'player' / 'standing' / f'{name}.png'
        with Image.open(source) as original:
            image = original.convert('RGBA')
        if image.size != (256, 256) or not is_2x(image):
            sys.exit(f'{source}은 256×256px 2배 픽셀 PNG여야 해요')
        if not check_only:
            save(image.resize((128, 128), Image.Resampling.NEAREST), Path('dev/img/keeper') / f'stand-{name}.webp', exact=True)

def recolor_broom_walk(sheet):
    """걷기 시트의 사람 부분(몸·머리·테두리)을 쓸기 시트의 숯색 팔레트로 바꾼다. 빗자루 색은 그대로 둔다."""
    import colorsys
    w, h = sheet.size
    px = list(sheet.getdata())
    kind = bytearray(w * h)  # 0 투명, 1 몸, 2 빗자루, 3 어두운 테두리
    for i, (r, g, b, a) in enumerate(px):
        if a == 0:
            continue
        hue, sat, val = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        hue *= 360
        if val < 0.36:
            kind[i] = 3
        elif sat > 0.35 and (15 <= hue <= 55 or ((hue < 15 or hue > 340) and val > 0.5)):
            # 손잡이·솔(주황~노랑)과 밝은 빨간 띠. 어두운 적갈색 테두리는 여기에 들지 않는다.
            kind[i] = 2
        else:
            kind[i] = 1
    # 테두리는 주변(반지름 6px)에 몸이 더 많으면 사람 테두리, 아니면 빗자루 테두리로 본다.
    mask = lambda k: Image.frombytes('L', (w, h), bytes(255 if v == k else 0 for v in kind)).filter(ImageFilter.BoxBlur(6))
    near_body, near_broom = list(mask(1).getdata()), list(mask(2).getdata())
    # 밝기(0~255) → 쓸기 시트의 색. 사이는 직선으로 섞는다.
    ramp = [(30, (32, 30, 36)), (60, (45, 43, 50)), (68, (60, 58, 65)), (76, (69, 66, 73)), (112, (93, 88, 97))]
    def tone(lum):
        if lum <= ramp[0][0]:
            return ramp[0][1]
        for (l0, c0), (l1, c1) in zip(ramp, ramp[1:]):
            if lum <= l1:
                t = (lum - l0) / (l1 - l0)
                return tuple(round(a + (b - a) * t) for a, b in zip(c0, c1))
        return ramp[-1][1]
    out = []
    for i, (r, g, b, a) in enumerate(px):
        k = kind[i]
        if k == 1 or (k == 3 and near_body[i] >= near_broom[i]):
            out.append(tone(0.299 * r + 0.587 * g + 0.114 * b) + (a,))
        else:
            out.append((r, g, b, a))
    result = Image.new('RGBA', (w, h))
    result.putdata(out)
    return result

def prepare_sweep_keeper(base, check_only):
    """빗자루를 든 여관 주인(오른쪽 보기). 두 시트 모두 128×128 칸 12장을 가로 한 줄로 이은 그림이 된다.
    칸 안에서 발바닥은 y=120, 머리 가운데는 x=64(쓰레기 시트 원본의 기준점 (128,240)의 절반)."""
    out = Path('dev/img/minigames/sweep')
    # 멈춰서 쓸기 시작: 256×256 칸 4열×3줄, 2배 픽셀 → 절반.
    source = base / 'broom-sweep-start.png'
    with Image.open(source) as original:
        sheet = original.convert('RGBA')
    if sheet.size != (1024, 768) or not is_2x(sheet):
        sys.exit(f'{source}은 1024×768px(256×256 칸 4열×3줄) 2배 픽셀 PNG여야 해요')
    if not check_only:
        row = Image.new('RGBA', (128 * 12, 128), (0, 0, 0, 0))
        for i in range(12):
            cell = sheet.crop((i % 4 * 256, i // 4 * 256, i % 4 * 256 + 256, i // 4 * 256 + 256))
            row.alpha_composite(half(cell), (i * 128, 0))
        save(row, out / 'keeper-sweep-start.webp', exact=True)
    # 빗자루 들고 걷기: 4열×3줄 칸(원본은 흐릿한 확대본). 쓸기 시트와 키를 맞춰 줄인다.
    source = base / 'broom-walk.png'
    with Image.open(source) as original:
        sheet = original.convert('RGBA')
    if sheet.width < 1024 or abs(sheet.width / sheet.height - 4 / 3) > 0.02:
        sys.exit(f'{source}은 4열×3줄 칸, 가로 1024px 이상 그림이어야 해요')
    if not check_only:
        sheet = recolor_broom_walk(sheet)
    cw, ch = sheet.width / 4, sheet.height / 3
    cells = [sheet.crop((round(c * cw), round(r * ch), round((c + 1) * cw), round((r + 1) * ch))) for r in range(3) for c in range(4)]
    solid = lambda im: im.getchannel('A').point(lambda v: 255 if v > 128 else 0)
    boxes = [solid(cell).getbbox() for cell in cells]
    # 12장 공통 기준: 가장 높은 머리 꼭대기부터 평균 발바닥까지 = 쓸기 그림의 키(104px).
    top = min(b[1] for b in boxes)
    feet = sum(b[3] for b in boxes) / 12
    scale = 104 / (feet - top)
    # 머리 가운데: 각 칸의 머리 줄(꼭대기 아래 30%)에서 칠해진 가로 범위의 가운데를 평균.
    heads = []
    for cell, b in zip(cells, boxes):
        y = round(b[1] + (feet - top) * 0.3)
        line = solid(cell).crop((0, y, cell.width, y + 1)).getbbox()
        heads.append((line[0] + line[2]) / 2)
    head = sum(heads) / 12
    if not check_only:
        row = Image.new('RGBA', (128 * 12, 128), (0, 0, 0, 0))
        for i, cell in enumerate(cells):
            # 원본 바깥의 옅은 얼룩은 지운다.
            cell = cell.copy()
            cell.putalpha(cell.getchannel('A').point(lambda v: 0 if v < 24 else v))
            small = cell.resize((round(cell.width * scale), round(cell.height * scale)), Image.Resampling.LANCZOS)
            # 칸 하나에 따로 놓아 이웃 칸으로 넘치지 않게 한다.
            frame = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
            x, y = round(64 - head * scale), round(120 - feet * scale)
            frame.alpha_composite(small, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))
            row.paste(frame, (i * 128, 0))
        save(row, out / 'keeper-broom-walk.webp', exact=True)

def prepare_adventure_ui(art, check_only):
    """모험 창 UI. art/ui/adventure/ (2배 픽셀) → dev/img/adventure/ (절반).
    액자는 화면 크기에 맞춰 늘어나도록 둘로 나눈다.
      frame.webp: 위쪽 가운데 장식을 걷어 내고 위 테두리를 평평하게 이은 9조각용 액자(480×335).
      frame-crest.webp: 지붕·명패·월계수가 있는 위쪽 가운데 장식(340×70). 액자 위 가운데에 겹친다."""
    base = Path(art) / 'ui' / 'adventure'
    out = Path('dev/img/adventure')
    def load(rel, size=None):
        source = base / rel
        with Image.open(source) as original:
            im = original.convert('RGBA')
        if (size and im.size != size) or not is_2x(im):
            sys.exit(f'{source}은 ' + (f'{size[0]}×{size[1]}px ' if size else '') + '2배 픽셀 PNG여야 해요')
        return im
    frame = load('modal/adventure_frame.png', (960, 758))
    plain = frame.crop((0, 88, 960, 758))
    # 위 테두리(왼쪽 모서리 장식과 계단 사이의 평평한 나무 띠, x 70~130)를 가운데에 이어 붙인다.
    tile = plain.crop((70, 0, 130, 72))
    for x in range(66, 894, 60):
        piece = tile.crop((0, 0, min(60, 894 - x), 72))
        plain.paste(piece, (x, 0))
    crest = frame.crop((140, 0, 820, 140))
    # 양피지: 위·아래 가운데의 작은 마름모는 가로로 늘어나면 찌그러지므로 옆의 선으로 덮는다.
    parchment = load('modal/parchment_adventure.png', (880, 582))
    parchment.paste(parchment.crop((300, 0, 380, 44)), (400, 0))
    parchment.paste(parchment.crop((300, 0, 380, 44)), (460, 0))
    parchment.paste(parchment.crop((300, 544, 380, 582)), (400, 544))
    parchment.paste(parchment.crop((300, 544, 380, 582)), (460, 544))
    parts = {
        'frame': plain,
        'frame-crest': crest,
        'parchment': parchment,
        'close': load('modal/close_button.png', (62, 62)),
        'stamina-panel': load('adventure/stamina_panel.png', (720, 76)),
        'stamina-track': load('adventure/stamina_track.png', (432, 30)),
        'stamina-fill': load('adventure/stamina_fill.png', (416, 16)),
        'stamina-icon': load('icons/stamina.png', (28, 38)),
        'stamina-icon-off': load('icons/stamina_disabled.png', (28, 38)),
        'clock': load('icons/clock.png', (24, 24)),
        # 체력 하트(모험 창 체력 아이콘). 묶음에 없어 따로 그린 14×13 픽셀 하트.
        'heart-icon': load('heart_icon.png', (28, 26)),
        'heart-icon-off': load('heart_icon_off.png', (28, 26)),
    }
    for state in ('normal', 'hover', 'pressed', 'disabled'):
        parts[f'start-{state}'] = load(f'adventure/start_{state}.png', (656, 80))
    for grade in ('common', 'uncommon', 'rare', 'advanced'):
        for state in ('normal', 'hover', 'selected', 'pressed'):
            parts[f'rank-{grade}-{state}'] = load(f'adventure/ranks/{grade}_{state}.png')
    if check_only:
        return
    for name, im in parts.items():
        save(half(im), out / f'{name}.webp', exact=True)

def prepare_lantern_images(source, out, sizes, check_only):
    for name, size in sizes.items():
        path = source / f'{name}.png'
        with Image.open(path) as im:
            if im.mode != 'RGBA' or im.size != size or not is_2x(im):
                sys.exit(f'{path}은 {size} 크기의 투명 2배 픽셀 PNG여야 해요')
            if not check_only:
                save(half(im), out / f'{name}.webp', exact=True)


def prepare_starlight(art, check_only):
    path = Path(art) / 'ui/starlight/garden.png'
    with Image.open(path) as im:
        if im.size != (1536, 1024):
            sys.exit(f'{path}은 1536×1024 크기여야 해요')
        if not check_only:
            save(im.convert('RGB'), 'dev/img/starlight/garden.webp', lossless=False, hires=False)


def prepare_windows_f(art, check_only):
    """등불 창의 모서리는 고정하고 테두리와 목재 무늬는 화면에서 반복한다."""
    sizes = {name: (384, 384) for name in ('back', 'close', 'info', 'plus', 'minus')}
    sizes.update({'button-' + tone: (2368, 448) for tone in ('gold', 'wood', 'red', 'moss', 'disabled')})
    sizes.update({'frame-lantern': (3040, 2000), 'frame-plain': (3040, 2000),
                  'oak': (2048, 432), 'walnut': (2048, 384), 'lamp': (336, 416)})
    prepare_lantern_images(Path(art) / 'windows-f', Path('dev/img/windows-f'), sizes, check_only)
    print('공통 창 F 그림 15종 확인')


def prepare_lantern_nav(art, check_only):
    sizes = {f'{side}-{state}': (192, 216) for side in ('left', 'right')
             for state in ('normal', 'hover', 'pressed', 'disabled')}
    prepare_lantern_images(Path(art) / 'ui/lantern-nav', Path('dev/img/lantern-nav'), sizes, check_only)
    print('여관·관리 마당 이동 버튼 8종 확인')


def prepare_ticket_lantern(art, check_only):
    """티켓 단추와 확인창의 2배 픽셀 원본. 장수와 사용 효과는 화면에서 그린다."""
    source = Path(art) / 'ui/ticket-lantern/assets'
    sizes = {'time': (1328, 352), 'hp': (1328, 352), 'window': (1776, 1168),
             'cancel': (524, 204), 'use': (856, 204), 'ticket': (176, 116),
             'heart': (224, 224), 'hourglass': (224, 224)}
    prepare_lantern_images(source, Path('dev/img/ticket-lantern'), sizes, check_only)
    print('여관 티켓 등불 간판과 확인창 그림 8종 확인')


def prepare_away_log(art, check_only):
    """자리를 비운 동안 창. art/ui/away-log/assets/ (2배 픽셀) → dev/img/away/*.webp (절반).
    창·양피지·제목판·지붕·초승달·반짝임·통계판·보상판·보상 칸·소제목 태그·세로 구분선, 확인·닫기 버튼 4상태,
    시계·손님·침대 아이콘만 쓴다. 금화·재료·경험치·버섯 등 게임에 이미 있는 그림과
    잠자는 마스코트·말풍선·랜턴·금화 주머니·친밀도 하트·월계수·잎 가지는 보관만 한다."""
    base = Path(art) / 'ui' / 'away-log' / 'assets'
    use = {name: f'panels/{name.replace("-", "_")}.png' for name in (
        'window-frame', 'parchment', 'title-plaque', 'stats-panel', 'detail-rewards-panel', 'reward-slot', 'section-tag', 'vertical-divider')}
    use.update({'title-roof': 'decor/title_roof.png', 'crescent': 'decor/crescent.png', 'sparkle': 'decor/sparkle.png',
                'time': 'icons/time.png', 'guests': 'icons/guests.png', 'bed': 'icons/bed.png'})
    for kind in ('confirm', 'close'):
        for state in ('normal', 'hover', 'pressed', 'disabled'):
            use[f'{kind}-{state}'] = f'buttons/{kind}_{state}.png'
    parts = {}
    for name, rel in use.items():
        source = base / rel
        with Image.open(source) as original:
            im = original.convert('RGBA')
        if im.width % 2 or im.height % 2 or not is_2x(im):
            sys.exit(f'{source}은 2배 픽셀 PNG여야 해요')
        parts[name] = im
    if check_only:
        return
    for name, im in parts.items():
        save(half(im), Path('dev/img/away') / f'{name}.webp', exact=True)

def prepare_minigame_guide(art, check_only):
    """미니게임 첫 플레이 설명서 사진. art/minigames/<게임>/guide/ 의 실제 플레이 캡처(2배 화면, 3:2 근처)를
    864×579(설명서 사진 칸 비율)로 줄여 dev/img/minigames/<게임>/guide-1~3.webp 로 만든다. 캡처라 2배 픽셀 검사는 하지 않는다.
    카트는 패드용과 컴퓨터용이 따로 있어 guide-pad-1~2.webp·guide-key-1~2.webp 가 된다.
    카드 짝 맞추기 캡처는 tools/capture-cards-guide.py, 사천성·양궁·카트·컵 찾기 캡처는 tools/capture-shisen-guide.py·capture-archery-guide.py·capture-kart-guide.py·capture-bowls-guide.py 로 다시 찍을 수 있다."""
    games = {
        'sweep': ['1-stop.png', '2-chance.png', '3-rounds-ladybug.png'],
        'cards': ['1-memorize.png', '2-match.png', '3-fail.png'],
        'dance': ['1-demo.png', '2-play.png', '3-chance.png'],
        'shisen': ['1-match.png', '2-turns.png', '3-clear.png'],
        'archery': ['1-aim.png', '2-wind.png', '3-score.png'],
        'bowls': ['1-hide.png', '2-shuffle.png', '3-pick.png'],
        'kart': [f'{way}-{name}.png' for way in ('pad', 'key') for name in ('1-keys', '2-goal')],
    }
    for game, files in games.items():
        base = Path(art) / 'minigames' / game / 'guide'
        shots = []
        for name in files:
            with Image.open(base / name) as original:
                im = original.convert('RGB')
            if im.width < 864 or not 1.4 <= im.width / im.height <= 1.6:
                sys.exit(f'{base / name}은 가로 864px 이상, 가로:세로 약 3:2인 캡처여야 해요')
            shots.append(im)
        if check_only:
            continue
        for name, im in zip(files, shots):
            page = name[:5] if name[0].isalpha() else name[0]  # pad-1-keys.png → pad-1, 1-stop.png → 1
            save(im.resize((864, 579), Image.LANCZOS), Path('dev/img/minigames') / game / f'guide-{page}.webp', lossless=False)

def prepare_adventure_popup(art, check_only):
    """모험 작은 창(출발 안내·성공·실패). art/ui/adventure-popup/ (2배 픽셀) → dev/img/adventure/pop-*.webp (절반).
    작은 창에 맞는 것만 쓴다: 늘어나는 나무 창(panel_9slice), 금색·갈색 9조각 버튼 4상태, 보상 줄, 구분선, 성공 종·경험치 책·반짝임.
    큰 액자·양피지·제목판·랜턴·월계수·숲 바닥 띠·고정 크기 버튼은 보관만 한다."""
    base = Path(art) / 'ui' / 'adventure-popup'
    use = {
        'panel': 'panels/panel_9slice.png', 'row': 'panels/reward_row.png', 'divider': 'decorations/divider_long.png',
        'bell': 'icons/success_bell.png', 'book': 'icons/xp_book.png', 'sparkle': 'decorations/sparkle.png',
    }
    for kind in ('primary', 'secondary'):
        for state in ('normal', 'hover', 'pressed', 'disabled'):
            use[f'{kind}-{state}'] = f'buttons/{kind}_9slice_{state}.png'
    parts = {}
    for name, rel in use.items():
        source = base / rel
        with Image.open(source) as original:
            im = original.convert('RGBA')
        if im.width % 2 or im.height % 2 or not is_2x(im):
            sys.exit(f'{source}은 2배 픽셀 PNG여야 해요')
        parts[name] = im
    if check_only:
        return
    for name, im in parts.items():
        save(half(im), Path('dev/img/adventure') / f'pop-{name}.webp', exact=True)

def prepare_minigame_ui(art, check_only):
    """미니게임 진행 화면 UI. art/ui/minigame/ (2배 픽셀) → dev/img/adventure/play-*.webp (절반).
    지금 놀이에 맞는 것만 쓴다: 위쪽 나무 띠, 라운드 리본·산 아이콘, 기회 구슬, 시간 막대, 포기 버튼, ! 말풍선, 안내판·빗자루.
    조사하기 버튼, 보상 칸·아이콘, 대상 표시, 바깥 액자·제목 장식은 보관만 한다."""
    base = Path(art) / 'ui' / 'minigame'
    # 설명서와 뽑기 확률에 공통으로 쓰는 버튼은 별도 고해상도 원본이다.
    prepare_ui_icon(base / 'buttons/help.png', Path('dev/img/adventure/play-help.webp'), check_only)
    use = {
        'header': 'frame/header_panel.png', 'ribbon': 'status/round_ribbon_blank.png', 'mountain': 'icons/mountain.png',
        'chance-on': 'status/chance_full.png', 'chance-off': 'status/chance_empty.png',
        'timer-track': 'status/timer_track.png', 'timer-gold': 'status/timer_fill_gold.png',
        'timer-warning': 'status/timer_fill_warning.png', 'timer-danger': 'status/timer_fill_danger.png',
        'notice': 'markers/notice.png', 'hint': 'prompt/hint_plate_blank.png', 'broom': 'icons/broom.png',
    }
    for state in ('normal', 'hover', 'pressed'):
        use[f'giveup-{state}'] = f'buttons/give_up_{state}.png'
    parts = {}
    for name, rel in use.items():
        source = base / rel
        with Image.open(source) as original:
            im = original.convert('RGBA')
        if im.width % 2 or im.height % 2 or not is_2x(im):
            sys.exit(f'{source}은 2배 픽셀 PNG여야 해요')
        parts[name] = im
    if check_only:
        return
    for name, im in parts.items():
        save(half(im), Path('dev/img/adventure') / f'play-{name}.webp', exact=True)

def prepare_cards_ui(art, check_only):
    """카드 짝 맞추기 그림. art/ui/cards/ → dev/img/minigames/cards/.
    원본은 2배 픽셀이 아닌 큰 픽셀아트(한 픽셀 약 10px, 고르지 않음)라 내용만 잘라 LANCZOS로 줄인다.
    가장자리 반투명은 알파 128 기준으로 정리한다(원본 알파 최대값이 254라 그대로 두면 살짝 비친다).
      card-front.png(빈 카드 틀) · card-back.png(침대 뒷면) → 320×480(2:3, 게임 카드 비율)
      pair-banner.png('짝 0/5'가 그려진 배너) → 글자를 걷어 낸 빈 배너(왼쪽 도토리·잎 | 늘어나는 양피지 | 오른쪽 잎), 높이 104"""
    base = Path(art) / 'ui' / 'cards'
    out = Path('dev/img/minigames/cards')
    def load(name, size):
        source = base / name
        with Image.open(source) as original:
            im = original.convert('RGBA')
        if im.size != size:
            sys.exit(f'{source}은 {size[0]}×{size[1]}px PNG여야 해요')
        im.putalpha(im.getchannel('A').point(lambda v: 255 if v >= 128 else 0))
        return im
    front = load('card-front.png', (1536, 1024))
    back = load('card-back.png', (1024, 1536))
    banner = load('pair-banner.png', (2172, 724))
    for name, im, box in (('card-front.png', front, (445, 26, 1092, 978)), ('card-back.png', back, (80, 110, 944, 1444))):
        if im.getbbox() is None or not all(abs(a - b) <= 2 for a, b in zip(im.getchannel('A').getbbox(), box)):
            sys.exit(f'{base / name}의 카드 위치가 달라졌어요(예상 {box}, 실제 {im.getchannel("A").getbbox()}). 자를 곳을 다시 정해야 해요')
    # 배너: 글자('짝 0/5', x 930~1605)를 빼고 왼쪽 끝~도토리(197~880), 맑은 양피지 띠(880~920), 오른쪽 잎~끝(1630~1976)을 잇는다.
    top, bottom = 155, 568
    blank = Image.new('RGBA', (683 + 40 + 346, bottom - top), (0, 0, 0, 0))
    blank.paste(banner.crop((197, top, 880, bottom)), (0, 0))
    blank.paste(banner.crop((880, top, 920, bottom)), (683, 0))
    blank.paste(banner.crop((1630, top, 1976, bottom)), (723, 0))
    if check_only:
        return
    save(front.crop((445, 26, 1092, 978)).resize((320, 480), Image.Resampling.LANCZOS), out / 'card-front.webp', exact=True)
    save(back.crop((80, 110, 944, 1444)).resize((320, 480), Image.Resampling.LANCZOS), out / 'card-back.webp', exact=True)
    h = 104
    save(blank.resize((round(blank.width * h / blank.height), h), Image.Resampling.LANCZOS), out / 'pair-banner.webp', exact=True)

def compose_shop_banner(ban):
    """‘상점’ 간판. 원본은 그림·글씨가 왼쪽에 쏠리고 덩굴이 오른쪽에 있어서, 틀만 남기고 다시 조립한다.
    틀은 왼쪽 끝(모서리 잎 포함)을 뒤집어 오른쪽 끝으로 쓰고 가운데는 맑은 바탕을 이어 붙인다.
    스케치에 맞춰 아이콘·‘상’·‘점’을 가로로 같은 간격에 한 칸씩 배치한다.
    좌표는 간판을 자른 그림(1826×437) 기준이다."""
    bg = (62, 39, 25)
    w, h = ban.size
    flip = Image.Transpose.FLIP_LEFT_RIGHT
    cap = ban.crop((0, 0, 200, h))
    strip = ban.crop((990, 0, 1170, h))
    middle = Image.new('RGBA', (w - 400, h))
    for i in range(0, w - 400, strip.width):
        middle.paste(strip if (i // strip.width) % 2 == 0 else strip.transpose(flip), (i, 0))
    base = Image.new('RGBA', (w, h))
    base.paste(cap, (0, 0)); base.paste(middle, (200, 0)); base.paste(cap.transpose(flip), (w - 200, 0))
    def piece(box):
        """가장자리에서 이어진 바탕을 제거해 아이콘이나 글씨를 잘라 낸다."""
        crop = ban.crop(box)
        pw, ph = crop.size
        px = crop.load()
        dist = [[max(abs(px[x, y][i] - bg[i]) for i in range(3)) for x in range(pw)] for y in range(ph)]
        alpha = Image.new('L', (pw, ph), 0)
        out, todo = set(), [(x, y) for x in range(pw) for y in range(ph) if x in (0, pw - 1) or y in (0, ph - 1)]
        while todo:
            x, y = todo.pop()
            if (x, y) in out or not (0 <= x < pw and 0 <= y < ph) or dist[y][x] > 10:
                continue
            out.add((x, y))
            todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        for y in range(ph):
            for x in range(pw):
                if (x, y) not in out:
                    alpha.putpixel((x, y), 255)
        crop.putalpha(alpha)
        return crop.crop(alpha.getbbox())
    icon = piece((205, 60, 565, 385))
    sang = piece((619, 60, 813, 385))
    jeom = piece((813, 60, 985, 385))
    title_height = max(sang.height, jeom.height)
    icon_scale = title_height / max(icon.size)
    icon = icon.resize((round(icon.width * icon_scale), round(icon.height * icon_scale)), Image.Resampling.LANCZOS)
    for art, center in ((icon, .14), (sang, .44), (jeom, .74)):
        x = round(w * center - art.width / 2)
        base.alpha_composite(art, (x, (h - art.height) // 2))
    return base

def prepare_shop_ui(art, check_only):
    """상점 화면 그림. art/ui/shop/ → dev/img/shop/ (개발판 전용).
    menu-sheet.png(메뉴판 시안, 2배 픽셀 아님)에서 알파 128 기준으로 조각을 잘라 쓴다:
      메뉴판(위 침대 장식 + 늘어나는 가운데 + 아래 도토리), 메뉴 버튼 보통·선택, 갈래 제목의 별·줄, 오른쪽 진열판, 메뉴 아이콘 6개.
    글자는 그림의 것을 쓰지 않고 게임 글꼴로 쓴다. banner.png·costume-orb.png 는 잘라서 LANCZOS로 줄인다.
    카드·진열 칸·티켓 아이콘·구매 버튼의 2배 픽셀 원본은 절반으로 줄인다."""
    base = Path(art) / 'ui' / 'shop'
    out = Path('dev/img/shop')
    def load(name, size, solid=True):
        source = base / name
        with Image.open(source) as original:
            im = original.convert('RGBA')
        if im.size != size:
            sys.exit(f'{source}은 {size[0]}×{size[1]}px 그림이어야 해요')
        if solid:
            im.putalpha(im.getchannel('A').point(lambda v: 255 if v >= 128 else 0))
        return im
    def stack(parts, vertical):
        w = parts[0].width if vertical else sum(p.width for p in parts)
        h = sum(p.height for p in parts) if vertical else parts[0].height
        joined, at = Image.new('RGBA', (w, h), (0, 0, 0, 0)), 0
        for part in parts:
            joined.paste(part, (0, at) if vertical else (at, 0))
            at += part.height if vertical else part.width
        return joined
    def cut_icon(im, box):
        """버튼 바탕 위의 아이콘만 남긴다. 줄마다 양옆 바탕색과 많이 다른 곳이 그림이고, 안에 갇힌 구멍은 채운다."""
        crop = im.crop(box)
        w, h = crop.size
        px = crop.load()
        mask = [[False] * w for _ in range(h)]
        for y in range(h):
            edge = [px[x, y] for x in (0, 1, 2, w - 3, w - 2, w - 1)]
            bg = [sorted(c[i] for c in edge)[3] for i in range(3)]
            for x in range(w):
                mask[y][x] = max(abs(px[x, y][i] - bg[i]) for i in range(3)) > 30
        outside, todo = set(), [(x, y) for x in range(w) for y in range(h) if x in (0, w - 1) or y in (0, h - 1)]
        while todo:
            x, y = todo.pop()
            if (x, y) in outside or not (0 <= x < w and 0 <= y < h) or mask[y][x]:
                continue
            outside.add((x, y))
            todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        icon = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        left = {(x, y) for x in range(w) for y in range(h) if (x, y) not in outside}
        while left:
            group, todo = [], [left.pop()]
            while todo:
                x, y = todo.pop()
                group.append((x, y))
                for near in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if near in left:
                        left.remove(near)
                        todo.append(near)
            if len(group) >= 12:  # 바탕의 얼룩은 버린다
                for x, y in group:
                    icon.putpixel((x, y), px[x, y][:3] + (255,))
        icon = icon.crop(icon.getbbox())
        side = max(icon.size)
        square = Image.new('RGBA', (side, side), (0, 0, 0, 0))
        square.paste(icon, ((side - icon.width) // 2, (side - icon.height) // 2))
        return square

    sheet = load('menu-sheet.png', (1024, 1536))
    parts = {
        'menu-panel': stack([sheet.crop((17, 28, 451, 174)), sheet.crop((17, 560, 451, 568)), sheet.crop((17, 1038, 451, 1170))], True),
        'menu-button': stack([sheet.crop((488, 366, 508, 448)), sheet.crop((640, 366, 680, 448)), sheet.crop((790, 366, 810, 448))], False),
        'menu-button-on': stack([sheet.crop((488, 457, 508, 540)), sheet.crop((640, 457, 680, 540)), sheet.crop((790, 457, 810, 540))], False),
        'menu-star': sheet.crop((500, 256, 529, 285)),
        # 줄은 원본이 고르지 않아 맑은 한 열을 늘이고 끝 마름모만 붙인다.
        'menu-line': stack([sheet.crop((700, 256, 701, 285)).resize((320, 29), Image.Resampling.NEAREST), sheet.crop((876, 256, 906, 285))], False),
        'board': sheet.crop((483, 722, 766, 1123)),
    }
    for name, box in (('recipe', (76, 246, 160, 324)), ('costume', (80, 360, 158, 424)), ('staff', (80, 466, 158, 530)),
                      ('ticket', (80, 646, 158, 716)), ('goods', (80, 744, 158, 814)), ('deal', (80, 846, 158, 918))):
        parts[f'icon-{name}'] = cut_icon(sheet, box)
    # 직원과 상점은 같은 완성 아이콘을 쓴다. 중복 변환은 마지막 프레임의 크기에 맞춰
    # 큰 원본에서 바로 뽑는다. 세 결정의 경계와 투명 픽셀이 섞이지 않아야 따로 등장한다.
    parts['icon-piece'] = load('icon-piece.webp', (256, 256), solid=False)
    shard = load('common-shard.png', (1024, 1024), solid=False)
    for name, side in (('one', 252), ('six', 144)):
        parts[f'draw/shard-{name}'] = shard.resize((side, side), Image.Resampling.NEAREST)
    banner = compose_shop_banner(load('banner.png', (2172, 724)).crop((173, 129, 1999, 566)))
    parts['banner'] = banner.resize((round(banner.width * 144 / banner.height), 144), Image.Resampling.LANCZOS)
    orb = load('costume-orb.png', (1536, 1024)).crop((468, 65, 1063, 936))
    parts['costume-orb'] = orb.resize((round(orb.width * 440 / orb.height), 440), Image.Resampling.LANCZOS)
    doubles = {'card-wide': ('card-horizontal.png', (640, 212)), 'card-tall': ('card-vertical.png', (320, 432)),
               'ticket-stack': ('ticket-stack.png', (256, 256))}
    for number, color in ((1, 'olive'), (2, 'fern'), (3, 'teal'), (5, 'sand'), (6, 'navy'), (7, 'wine'), (8, 'plum')):
        doubles[f'slot-{color}'] = (f'slots/moryang_slot_0{number}_{color}.png', (256, 256))
    for count in (1, 5, 10, 30, 50):
        doubles[f'ticket-{count:02d}'] = (f'tickets/ticket_{count:02d}.png', (256, 256))
    for category, size in (('general-goods', (176, 44)), ('ticket-exchange', (250, 44)), ('costume-draw', (400, 50))):
        for state in ('normal', 'pressed', 'disabled'):
            doubles[f'buy-{category}-{state}'] = (f'buy-buttons/{category}/{state}.png', size)
    # Keep the full transparent canvas on both halves of the capsule and each light layer.
    scene = (1632, 1116)
    draw = {
        'ready/panel': scene, 'scene': scene,
        'layers/background': scene, 'layers/frame': scene, 'layers/machine': (608, 800),
        'layers/aura': (896, 844), 'layers/shadow': (672, 56), 'layers/reflection': (824, 128),
        'ui/balance': (220, 76), 'ui/skip': (254, 76), 'ui/flourish': (408, 36), 'ui/wardrobe': (96, 32),
        'fx/burst': (792, 792), 'fx/spark': (28, 28), 'fx/star': (56, 56),
        'capsule_top': (512, 512), 'capsule_base': (512, 512),
    }
    for button in ('one', 'six', 'help'):
        for state in ('normal', 'hover', 'pressed', 'disabled'):
            draw[f'ready/{button}_{state}'] = (76, 76) if button == 'help' else (472, 200)
    for level, grade in enumerate(('common', 'uncommon', 'rare', 'advanced', 'hero', 'unique', 'legend'), 1):
        for light in ('aura', 'seam'):
            draw[f'lights/{level}_{grade}_{light}'] = scene
    for key, size in draw.items():
        doubles[f'draw/{key}'] = (f'draw/{key}.png', size)
    # 별밤 시안(가운데 줄)의 투명 여백을 유지한다. 횟수와 비용은 게임에서 표시한다.
    stars = load('draw/ready/star-buttons.png', (1448, 1086), solid=False)
    parts['draw/ready/star-one'] = stars.crop((9, 367, 715, 681))
    parts['draw/ready/star-multi'] = stars.crop((733, 367, 1439, 681))
    for name, (rel, size) in doubles.items():
        im = load(rel, size, solid=False)
        if not is_2x(im):
            sys.exit(f'{base / rel}은 2배 픽셀 PNG여야 해요')
        parts[name] = half(im)
    if check_only:
        return
    for name, im in parts.items():
        save(im, out / f'{name}.webp', exact=True)
    (out / 'feature').mkdir(exist_ok=True)
    # 코스튬 뽑기 배경: 뽑기 방 그림에서 금테를 잘라내고, 진열판을 가득 채워도 점이 고르도록 도트를 세 배로 키운다.
    room = parts['draw/layers/background'].convert('RGB').crop((9, 9, 807, 549))
    room = room.resize((room.width * 3, room.height * 3), Image.NEAREST)
    room.save(out / 'feature' / 'costume.webp', quality=88, method=6)

def prepare_minigames(art, check_only):
    """플레이어 모험 미니게임 그림. art/minigames/<게임>/ → dev/img/minigames/<게임>/."""
    base = Path(art) / 'minigames' / 'sweep'
    # 지나가며 화면을 가리는 무당벌레: 512×256 칸 4장이 가로로 이어진 2배 픽셀 시트 → 절반(1024×128).
    source = base / 'ladybug-walk-right.png'
    with Image.open(source) as original:
        sheet = original.convert('RGBA')
    if sheet.size != (2048, 256) or not is_2x(sheet):
        sys.exit(f'{source}은 2048×256px(512×256 칸 4장) 2배 픽셀 PNG여야 해요')
    if not check_only:
        save(half(sheet), Path('dev/img/minigames/sweep') / 'ladybug-walk-right.webp', exact=True)
    prepare_sweep_keeper(base / 'keeper', check_only)
    # 걷는 숲길: 낮·밤 2560×1600 2배 픽셀, 가로로 이어 붙는 그림 → 절반(1280×800).
    for name in ('day', 'night'):
        source = base / 'forest' / f'forest_{name}.png'
        with Image.open(source) as original:
            forest = original.convert('RGB')
        if forest.size != (2560, 1600) or not is_2x(forest):
            sys.exit(f'{source}은 2560×1600px 2배 픽셀 그림이어야 해요')
        if not check_only:
            save(half(forest), Path('dev/img/minigames/sweep') / f'forest-{name}.webp')
    # 치울 물건(쓰레기·흙먼지·돌·잎사귀)과 치우면 안 되는 새싹: 정사각형 투명 PNG → 128×128.
    for name in ('trash', 'dust', 'rock', 'leaf', 'sprout'):
        source = base / 'objects' / f'{name}.png'
        with Image.open(source) as original:
            icon = original.convert('RGBA')
        if icon.width != icon.height or icon.width < 128 or icon.getchannel('A').getextrema()[0] != 0:
            sys.exit(f'{source}은 가로세로 128px 이상인 정사각형 투명 PNG여야 해요')
        if not check_only:
            save(icon.resize((128, 128), Image.Resampling.LANCZOS), Path('dev/img/minigames/sweep') / f'{name}.webp', exact=True)
    # 청소할 길 바닥: 화면을 채우는 불투명 배경. 가로:세로 16:10이면 세계 크기 1280×800으로 맞춘다.
    source = base / 'ground.png'
    with Image.open(source) as original:
        ground = original.convert('RGB')
    if abs(ground.width / ground.height - 1.6) > 0.02 or ground.width < 1280:
        sys.exit(f'{source}은 가로 1280px 이상, 가로:세로 16:10 그림이어야 해요')
    if not check_only:
        ground = ground.resize((1280, 800), Image.Resampling.LANCZOS)
        save(ground, Path('dev/img/minigames/sweep') / 'ground.webp', lossless=False)

def prepare_menu_icon(art, name, check_only):
    source = Path(art) / 'menu' / f'{name}.png'
    with Image.open(source) as original:
        icon = original.convert('RGBA')
    # Ignore stray nearly transparent pixels when fitting the sprite inside its menu tile.
    bounds = icon.getchannel('A').point(lambda value: value if value > 1 else 0).getbbox()
    if not bounds:
        sys.exit(f'{source}에 보이는 픽셀이 없어요')
    if check_only:
        return
    icon = icon.crop(bounds)
    icon.thumbnail((96, 96), Image.Resampling.NEAREST)
    side = max(icon.size)
    tile = Image.new('RGBA', (side, side))
    tile.paste(icon, ((side - icon.width) // 2, (side - icon.height) // 2))
    save(tile, Path('dev/img/menu') / f'{name}.webp')

def prepare_dev_menu(art, check_only):
    for name in ('bag', 'shop'):
        prepare_menu_icon(art, name, check_only)
    # 아래 메뉴 나무틀(9조각)·선택 테두리(9조각)·메뉴 아이콘 묶음(5×3칸). 2배 픽셀 원본.
    for name in ('frame', 'tabs', 'selection'):
        source = Path(art) / 'menu' / f'{name}.png'
        with Image.open(source) as original:
            image = original.convert('RGBA')
        if image.width % 2 or image.height % 2 or not is_2x(image):
            sys.exit(f'{source}은 2배 픽셀 PNG여야 해요')
        if not check_only:
            save(half(image), Path('dev/img/menu') / f'{name}.webp', exact=True)
    for name, size in [('shop-interior', (960, 400)), ('shop-shelf', (900, 60)), ('room-slot-cover', (246, 150))]:
        source = Path(art) / 'menu' / f'{name}.png'
        with Image.open(source) as image:
            if image.width <= image.height:
                sys.exit(f'{source}은 가로형 그림이어야 해요')
            if not check_only:
                dest = Path('dev/img/menu') / f'{name}.webp'
                save(fit_hires(image, dest, size, Image.Resampling.BOX), dest, lossless=name!='shop-interior', hires=False)
    source = Path(art) / 'menu' / 'tutorial-tap-hand-hires.png'
    with Image.open(source) as hand:
        if hand.size != (128, 128) or hand.mode != 'RGBA' or hand.getchannel('A').getextrema() != (0, 255):
            sys.exit(f'{source}은 투명 배경의 128×128px 손 그림이어야 해요')
        if not check_only:
            save(hand, Path('dev/img/menu/tutorial-tap-hand.webp'))

def prepare_build_sign(art, check_only):
    source = Path(art) / 'notice' / 'construction-sign.png'
    with Image.open(source) as original:
        if original.mode != 'RGBA' or original.getchannel('A').getextrema() != (0, 255):
            sys.exit(f'{source}은 배경이 투명한 공사 표지판 그림이어야 해요')
        if not check_only:
            # Fit the visible wood, ignoring almost transparent pixels in the outer margin.
            bounds = original.getchannel('A').point(lambda a: 255 if a >= 16 else 0).getbbox()
            sign = original.crop(bounds)
            sign.thumbnail((264, 168), Image.Resampling.LANCZOS)
            save(sign, Path('dev/img/build-sign.webp'))

def prepare_village_board(art, check_only):
    out = Path('dev/img/village')
    sources = [('town-hall-bulletin-board-large', 'board', (1024, 896), (0, 255)),
               ('bulletin-window-frame', 'frame', (1024, 512), (0, 255)),
               ('bulletin-notices', 'notices', (1408, 792), (255, 255))]
    for filename, name, size, alpha in sources:
        path = Path(art) / 'notice' / f'{filename}.png'
        with Image.open(path) as original:
            art_image = original.convert('RGBA')
            native = half(art_image)
            if art_image.size != size or art_image.getchannel('A').getextrema() != alpha:
                sys.exit(f'{path}의 크기나 투명도를 확인해 주세요')
            if native.resize(size, Image.Resampling.NEAREST).tobytes() != art_image.tobytes():
                sys.exit(f'{path}은 정확한 2배 픽셀 그림이어야 해요')
            if not check_only:
                save(native.crop(native.getchannel('A').getbbox()), out / f'{name}.webp')
    # Keep the full 1672×940 pixel grid and the shared origin of the terrain, fog and roads.
    for filename, name in [('world_base', 'map'), ('fog_initial', 'clouds'),
                           ('roads/nature', 'road-nature'), ('roads/animoul', 'road-animoeul')]:
        path = Path(art) / 'notice' / 'atlas' / f'{filename}.png'
        with Image.open(path) as source:
            image = source.convert('RGBA')
            alpha = (255, 255) if name == 'map' else (0, 255)
            if image.size != (3344, 1880) or image.getchannel('A').getextrema() != alpha:
                sys.exit(f'{path}의 크기나 투명도를 확인해 주세요')
            native = half(image)
            if native.resize(image.size, Image.Resampling.NEAREST).tobytes() != image.tobytes():
                sys.exit(f'{path}은 정확한 2배 픽셀 그림이어야 해요')
            if not check_only:
                save(native, out / f'{name}.webp')
    with Image.open(Path(art) / 'notice' / 'bulletin-construction-pile.png') as pile:
        if pile.mode != 'RGBA' or pile.getchannel('A').getextrema() != (0, 255):
            sys.exit('게시판 건설 자재는 배경이 투명해야 해요')
        if not check_only:
            pile.thumbnail((240, 160), Image.Resampling.NEAREST)
            save(pile, out / 'pile.webp')
    for side in ('back', 'front'):
        path = Path(art) / 'notice' / f'construction-portal-{side}-sheet.png'
        with Image.open(path) as sheet:
            if sheet.size != (2560, 1280) or sheet.mode != 'RGBA' or not is_2x(sheet):
                sys.exit(f'{path}의 4×4 프레임과 2배 픽셀을 확인해 주세요')
            if not check_only:
                native = half(sheet)
                strip = Image.new('RGBA', (320, 16 * 160))
                for i in range(16):
                    x, y = i % 4 * 320, i // 4 * 160
                    strip.paste(native.crop((x, y, x + 320, y + 160)), (0, i * 160))
                save(strip, out / f'portal-{side}.webp')

# 수증기 24장에서 김이 지나는 자리. dev/index.html의 .sauna-art>span::after 위치와 같아야 한다.
SAUNA_STEAM = (456, 16, 568, 536)

def crop_steam(image, source):
    # 빈 칸까지 담으면 한 장이 메모리 60MB를 쓴다. 김이 있는 자리만 남기면 약 5MB다.
    left, top, right, bottom = SAUNA_STEAM
    strip = Image.new('RGBA', (right - left, (bottom - top) * 24))
    for i in range(24):
        frame = image.crop((0, i * 640, 1024, (i + 1) * 640))
        box = frame.getchannel('A').getbbox()
        if box and (box[0] < left or box[1] < top or box[2] > right or box[3] > bottom):
            sys.exit(f'{source} {i + 1}번째 김이 자르는 자리를 벗어나요: {box}')
        strip.paste(frame.crop(SAUNA_STEAM), (0, i * (bottom - top)))
    return strip

def prepare_sauna(art, check_only):
    # 한 장짜리 건물에 투명한 수증기만 겹쳐서 건물을 24장씩 내려받지 않는다.
    images, levels = {}, {}
    for level in range(1, 4):
        base = Path(art) / 'sauna' / f'level{level}' / 'game'
        levels[level] = {}
        for phase in ('day', 'moon'):
            for state in ('idle', 'occupied', 'steam'):
                name = f'{phase}-{state}.webp'
                steam = state == 'steam'
                source = base / 'layers' / name if steam else base / name
                with Image.open(source) as image:
                    if image.mode != 'RGBA' or image.size != (1024, 640 * (24 if steam else 1)):
                        sys.exit(f'{source} 찜질방 그림 크기와 투명도를 확인해 주세요')
                    cropped = crop_steam(image, source) if steam else None
                target = f'img/sauna/level{level}/{name}'
                images[target] = cropped or source
                levels[level][phase + state.capitalize()] = target
    if not check_only:
        write_dev_images(images, lambda world: world.update(sauna=levels))
    print(f'찜질방 1~3레벨의 낮·밤 건물과 수증기 {len(images)}장 확인')

# 양옆과 위의 빈자리를 덜어 낸 자리. 8:5와 건물 아래 여백 5%를 지켜 .casino-art의 translateY(5%)와 맞춘다.
CASINO_BOX = {1: (128, 152, 896, 632), 2: (40, 48, 984, 638)}

def prepare_casino(art, check_only):
    for level, frame in CASINO_BOX.items():
        base = Path(art) / 'casino' / f'level{level}' / 'game'
        left, top, right, bottom = frame
        for name in ('day', 'day-lit', 'moon', 'moon-lit'):
            source = base / f'{name}.webp'
            with Image.open(source) as image:
                box = image.getchannel('A').getbbox() if image.mode == 'RGBA' else None
                if image.size != (1024, 640) or not box:
                    sys.exit(f'{source} 카지노 그림 크기와 투명도를 확인해 주세요')
                if box[0] < left or box[1] < top or box[2] > right or box[3] != 608:
                    sys.exit(f'{source} 건물이 자르는 자리를 벗어나요: {box}')
                if not check_only:
                    save(image.crop(frame), Path(f'dev/img/casino/level{level}') / f'{name}.webp')
    print('카지노 1·2레벨의 낮·밤 건물 8장 확인')
    # 섯다 좌석과 입구 버튼은 표시 크기의 두 배로 준비된 투명 PNG다.
    files = {'seat': (728, 416), 'seat-turn': (728, 416), 'rim': (236, 236), 'rim-turn': (236, 236),
             'say': (640, 116), 'say-me': (640, 116), 'tail': (36, 30), 'tail-me': (36, 30),
             'talk': (276, 128), 'talk-open': (276, 128), 'reply': (306, 128), 'reply-down': (306, 128)}
    sprites = {f'seats/{name}.png': size for name, size in files.items()}
    sprites.update({'lobby/info.png': (348, 128), 'lobby/leave.png': (348, 128),
                    'lobby/felt.webp': (1064, 1064), 'lobby/wine.webp': (1064, 1064),
                    'lobby/join.png': (848, 180), 'lobby/book.webp': (1672, 941)})
    for filename, size in sprites.items():
        src = Path(art) / 'casino' / filename
        dest = Path('dev/img/casino') / filename
        with Image.open(src) as image:
            solid = filename == 'lobby/book.webp'
            if image.size != size or (image.mode != 'RGB' if solid else
                                       image.mode != 'RGBA' or image.getchannel('A').getextrema() != (0, 255)):
                sys.exit(f'{src} 카지노 그림 크기와 투명도를 확인해 주세요')
        if not check_only:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
        elif not dest.exists() or dest.read_bytes() != src.read_bytes():
            sys.exit(f'{dest} 갱신 필요')

def prepare_hot_spring(art, check_only):
    root = Path(art) / 'hot-spring'
    pool = root / 'level1-hot-spring.png'
    sheets = sorted([*root.glob('soak-*.png'), *root.glob('soak-*.webp')])
    if not sheets:
        sys.exit('온천에 사용할 손님 입욕 시트가 없어요')
    images, guests = {}, {}
    pool_target = 'img/hot-spring/' + pool.stem + '.webp'
    steps = root / 'onsen-lv2-stone-steps.png'
    portrait = 'img/hot-spring/stone-steps.webp'
    flow = 'img/hot-spring/stone-steps-flow.webp'
    with Image.open(steps) as image:
        if image.mode != 'RGBA' or image.size != (2560, 1920) or not is_2x(image):
            sys.exit(f'{steps}의 4×6 프레임과 2배 픽셀을 확인해 주세요')
        if not check_only:
            native = half(image)
            strip = Image.new('RGBA', (320, 24 * 160))
            for frame in range(24):
                x, y = frame % 4 * 320, frame // 4 * 160
                # Keep the waterline and seats fixed. Foreshorten the front stones
                # below row 120 so both steps fit on the strip of turf.
                strip.paste(native.crop((x, y, x + 320, y + 120)), (0, frame * 160))
                bank = native.crop((x, y + 120, x + 320, y + 148))
                strip.paste(bank.resize((320, 16), Image.Resampling.NEAREST), (0, frame * 160 + 120))
            images[portrait] = strip.crop((0, 0, 320, 160))
            images[flow] = strip
    # The third pool has separate steam sheets so guests sit behind the steam.
    level3 = {}
    for key, part in [('src', 'day'), ('day', 'day-body-flow'), ('moon', 'night-body-flow'),
                      ('steamDay', 'day-steam-flow'), ('steamMoon', 'night-steam-flow')]:
        source = root / 'level-3' / f'level3-{part}.webp'
        target = 'img/hot-spring/' + source.name
        with Image.open(source) as image:
            size = (416, 160 if key == 'src' else 24 * 160)
            if image.mode != 'RGBA' or image.size != size:
                sys.exit(f'{source}은 {size[0]}×{size[1]}px 투명 그림이어야 해요')
            level3[key] = target
            if not check_only:
                images[target] = image.copy()
    for source in [pool, *sheets]:
        with Image.open(source) as image:
            key = source.stem.removeprefix('soak-')
            target = 'img/hot-spring/' + source.stem + '.webp'
            if key in HD_GUESTS:
                native = hd_motion(source, image)
                guests[key] = {'src': target, 'columns': 12, 'frames': 96, 'baseFrames': 12}
                if not check_only:
                    images[target] = source if source.suffix == '.webp' else native
                continue
            size = (384, 256) if source == pool else (1024, 768)
            if image.mode != 'RGBA' or image.size != size or image.getchannel('A').getextrema() != (0, 255):
                sys.exit(f'{source}은 {size[0]}×{size[1]}px 투명 그림이어야 해요')
            if source != pool:
                guests[key] = {'src': target, 'columns': 4, 'frames': 12}
            if not check_only:
                images[target] = source if key in SERVICE_GUESTS else image.copy()
    if not check_only:
        write_dev_images(images, lambda world: world.update(hotSpring={
            'src': pool_target, 'level2': {'src': portrait, 'sheet': flow}, 'level3': level3, 'guests': guests}))

# 4레벨 온천은 멈춘 그림 위에 물 세 곳과 김 세 줄기만 24장씩 겹친다. 칸 둘레의 8px 여유는 3레벨 식당과 같다.
# 자리는 index.html의 SPRING4와 같다.
SPRING4_BOX = (31, 80, 992, 544)
SPRING4_WATER = [((144, 360, 896, 464), (8, 8)), ((200, 160, 360, 280), (8, 128)), ((184, 280, 400, 360), (184, 128))]
SPRING4_STEAM = [((432, 288, 480, 416), (416, 128)), ((624, 288, 672, 416), (480, 128)), ((808, 288, 856, 416), (544, 128))]
SPRING4_CELL = (768, 264)

def prepare_hot_spring_4(art, check_only):
    cw, ch = SPRING4_CELL
    left, top, right, bottom = SPRING4_BOX
    for light, name in (('day', 'day'), ('night', 'moon')):
        parts = Image.new('RGBA', (cw * 4, ch * 6))
        for layer, places in (('body', SPRING4_WATER), ('steam', SPRING4_STEAM)):
            source = Path(art) / 'hot-spring' / 'level-4' / f'level4-{light}-{layer}-flow.webp'
            with Image.open(source) as sheet:
                if sheet.mode != 'RGBA' or sheet.size != (1024, 576 * 24):
                    sys.exit(f'{source}에는 1024×576px 투명 프레임 24장이 세로로 들어가야 해요')
                frames = [sheet.crop((0, 576 * i, 1024, 576 * (i + 1))) for i in range(24)]
            still = frames[0].copy() if layer == 'body' else Image.new('RGBA', (1024, 576))
            solid, moving = frames[0].getchannel('A'), Image.new('L', still.size)
            for i, frame in enumerate(frames):
                box = frame.getchannel('A').getbbox()
                if not box or box[0] < left or box[1] < top or box[2] > right or box[3] > bottom:
                    sys.exit(f'{source}의 {i + 1}번째 프레임이 자르는 자리를 벗어나요: {box}')
                solid = ImageChops.darker(solid, frame.getchannel('A'))
                for channel in ImageChops.difference(frames[0], frame).split():
                    moving = ImageChops.lighter(moving, channel)
                for (x0, y0, x1, y1), (sx, sy) in places:
                    parts.paste(frame.crop((x0 - 8, y0 - 8, x1 + 8, y1 + 8)), (i % 4 * cw + sx - 8, i // 4 * ch + sy - 8))
            if layer == 'body':
                still.paste((0, 0, 0, 0), mask=ImageChops.multiply(moving.point(lambda v: 255 if v else 0), ImageChops.invert(solid)))
                image = still
            for i, frame in enumerate(frames):
                drawn = still.copy()
                for (x0, y0, x1, y1), (sx, sy) in places:
                    x, y = i % 4 * cw + sx, i // 4 * ch + sy
                    drawn.alpha_composite(parts.crop((x, y, x + x1 - x0, y + y1 - y0)), (x0, y0))
                if ImageChops.difference(drawn.convert('RGBa'), frame.convert('RGBa')).getbbox(alpha_only=False):
                    sys.exit(f'{source}의 {i + 1}번째 프레임에 정한 자리 밖에서 움직이는 점이 있어요')
        if not check_only:
            save(image.crop(SPRING4_BOX), Path('dev/img/hot-spring-4') / f'{name}.webp')
            save(parts, Path('dev/img/hot-spring-4') / f'{name}-parts.webp')
    print('4레벨 온천의 낮·밤 그림 24장씩 확인')

def prepare_gambler_window(art, check_only):
    """도박꾼 창 부품. 받은 크기 그대로 쓴다(배치 1600×1080)."""
    for path in sorted((Path(art) / 'gambler' / 'window').glob('*.png')):
        if path.stem in ('cards', 'dice', 'cups'):  # 칸에는 게임 화면 사진을 쓴다
            continue
        with Image.open(path) as original:
            image = original.convert('RGBA')
        if not check_only:
            save(image, Path('dev/img/gambler') / (path.stem + '.webp'), hires=False)
    # 컵 찾기의 엎어 놓은 컵. 배경의 옅은 얼룩을 지우고 바닥을 그림 높이의 96%에 맞춘다.
    with Image.open(Path(art) / 'minigames' / 'bowls' / 'cup.png') as original:
        cup = original.convert('RGBA')
    cup.putalpha(cup.getchannel('A').point(lambda v: 255 if v >= 128 else 0))
    cup = cup.crop(cup.getchannel('A').getbbox())
    size, tall = 384, 350
    cup = cup.resize((round(cup.width * tall / cup.height), tall), Image.LANCZOS)
    board = Image.new('RGBA', (size, size))
    board.paste(cup, ((size - cup.width) // 2, round(size * .96) - tall))
    if not check_only:
        save(board, Path('dev/img/gambler/cup.webp'), hires=False)
    # 여관 앞 도박꾼. 왼쪽에서 와서 왼쪽으로 떠나므로 쓰는 시트만 만든다.
    for name in ('front', 'idle', 'blink', 'side-left', 'side-right', 'arrive-right', 'depart-left', 'invite'):
        with Image.open(Path(art) / 'gambler' / 'motions' / (name + '.png')) as original:
            image = original.convert('RGBA')
        if image.width % 256 or image.height % 256:
            sys.exit(f'{name}: 한 칸은 256×256이어야 해요')
        if not check_only:
            save(image, Path('dev/img/guests/gambler') / (name + '.webp'), hires=False)


def prepare_merchant_shop(art, check_only):
    root = Path(art) / 'merchant-shop'
    output = Path('dev/img/merchant-shop')

    def part(name):
        path = root / (name + '.png')
        with Image.open(path) as original:
            if original.mode != 'RGBA' or original.width % 2 or original.height % 2:
                sys.exit(f'{path}은 가로·세로가 짝수인 RGBA 그림이어야 해요')
            native = half(original)
            if native.resize(original.size, Image.Resampling.NEAREST).tobytes() != original.tobytes():
                sys.exit(f'{path}은 정확한 2배 픽셀 그림이어야 해요')
        return native

    # At native resolution the cloth sits five pixels inside the display board.
    board = part('window/display-board')
    board.alpha_composite(part('window/open-bundle-cloth'), (5, 5))
    # The counter hides the lower torso; the shadow and hands rest on its front lip.
    merchant = part('merchant/leaning-merchant')
    merchant.paste((0, 0, 0, 0), (0, 87, merchant.width, merchant.height))
    merchant.alpha_composite(part('merchant/contact-shadow'), (7, 97))
    merchant.alpha_composite(part('merchant/foreground-hands'), (0, 85))
    if not check_only:
        save(board, output / 'display.webp')
        save(merchant, output / 'gangdam.webp')
    for name in ('window/main-frame', 'window/detail-parchment', 'ui/item-medallion',
                 'ui/detail-divider', 'ui/selection-corners', 'ui/price-tag-normal',
                 'ui/price-tag-selected', 'ui/lantern-cord', 'shadows/lantern-shadow',
                 'ui/buy-normal', 'ui/buy-pressed', 'ui/buy-disabled', 'ui/close-normal', 'ui/close-pressed'):
        image = part(name)
        if not check_only:
            save(image, output / (Path(name).name + '.webp'))

TUTORIAL_PHOTOS = {
    'merchant': ('merchant-loot', 'merchant-visit', 'merchant-shelf', 'merchant-level'),
    'preferences': ('guest-cards', 'spring-hours', 'walking', 'bathing'),
    'items': ('return-gift', 'bag-items', 'item-sale'),
}

def prepare_tutorial_photos(art, folder, check_only):
    for name in TUTORIAL_PHOTOS[folder]:
        source = Path(art) / 'tutorial' / folder / f'{name}.png'
        with Image.open(source) as photo:
            if photo.mode != 'RGB' or photo.size != (576, 324):
                sys.exit(f'{source}은 576×324px RGB 그림이어야 해요')
            if not check_only:
                save(photo, Path('dev/img/tutorial') / f'{name}.webp')

def prepare_battle_panel(art, check_only):
    # 큰 숲 배경만 따로 압축하고 나머지는 Phaser가 한 번에 읽는 그림판에 넣는다.
    src = Path(art) / 'battle/preparation'
    dst = Path('dev/img/battle')
    with Image.open(src / 'forest.png') as forest:
        if forest.size != (644, 966):
            sys.exit('전투 준비 지도 크기를 확인해 주세요.')
        if not check_only:
            save(forest.convert('RGB'), dst / 'route.webp', lossless=False)
    # HD 원화에 이름표와 안쪽 테두리가 포함되어 있다.
    sources = {p.stem: p for p in src.glob('*.png')
               if p.stem not in ('forest', 'player_name_plate', 'profile_inner_border')}
    # 전투 준비에는 모험 창의 나뭇잎 장식이 있는 원본 버튼을 쓴다.
    sources['button_battle'] = Path(art) / 'ui/adventure-popup/buttons/secondary_normal.png'
    pack_battle_atlas(sources, dst / 'preparation', check_only)
    home = {key: src.parent / 'home' / f'{key}.png' for key in ('quest_board', 'gold', 'material', 'xp')}
    pack_battle_atlas(home, dst / 'home', check_only)
    # 모험지 ID로 카드 배경을 찾는다. 숲 배경은 준비 화면의 route.webp와 같다.
    overview = {p.stem: p for p in (src.parent / 'overview').glob('*.png')}
    pack_battle_atlas(overview, dst / 'overview', check_only)


def pack_battle_atlas(sources, output, check_only):
    parts = []
    for name, path in sources.items():
        with Image.open(path) as im:
            parts.append((im.height, im.width, name))
    # 전체 보기에는 F 18곳과 E 21곳이 들어간다. 한 줄에 네 곳씩 담는다.
    width = min(3328 if output.name == 'overview' else 2048, 1 + sum(w + 2 for _, w, _ in parts))
    atlas = Image.new('RGBA', (width, 2048))
    frames = {}
    rows = {}
    bottom = 1
    for h, w, name in sorted(parts, reverse=True):
        path = sources[name]
        # 높이순으로 넣으므로 앞줄의 남은 폭에 맞는 그림은 높이도 맞는다.
        for y, x in rows.items():
            if x + w < atlas.width:
                break
        else:
            x, y = 1, bottom
            bottom = y + h + 2
        if x + w >= atlas.width or y + h >= atlas.height:
            sys.exit(f'전투 그림판 공간 부족: {path}')
        with Image.open(path) as im:
            atlas.paste(im.convert('RGBA'), (x, y))
        frames[name] = {'frame': dict(x=x, y=y, w=w, h=h), 'trimmed': False, 'rotated': False}
        rows[y] = x + w + 2
    if not check_only:
        save(atlas.crop((0, 0, atlas.width, bottom)), output.with_suffix('.webp'))
        output.with_suffix('.json').write_text(json.dumps({'frames': frames}, indent=2) + '\n', encoding='utf-8', newline='\n')


def enemy_hit(mask, offset=(0, 0)):
    def center(size):
        weights = mask.resize(size, Image.Resampling.BOX).tobytes()
        return round(sum(k*v for k, v in enumerate(weights)) / sum(weights))
    dx, dy = offset
    return center((256, 1))+dx, center((1, 256))+dy


def prepare_e_enemies(art, check_only):
    # 원본 순서: 일반 10, 정예 21, 보스 21, 서리 드래곤. 공중에 뜬 몬스터의 높이도 그대로 둔다.
    src = Path(art) / 'battle' / 'enemies-e.png'
    dest = Path('dev/img/battle/enemies-e.webp')
    data = []
    with Image.open(src) as sheet:
        if sheet.size != (2048, 1792) or sheet.mode != 'RGBA':
            sys.exit(f'{src}: 256px 8열 7행 RGBA 확인')
        for i in range(56):
            x, y = i % 8 * 256, i // 8 * 256
            cell = sheet.crop((x, y, x+256, y+256))
            mask = cell.getchannel('A')
            bounds = mask.getbbox()
            if i >= 53:
                if bounds:
                    sys.exit(f'{src}: 마지막 세 칸은 비워 주세요')
                continue
            if not bounds or bounds[3] > 240 or {v for _, v in mask.getcolors()} != {0, 255} or not cell.getcolors(64):
                sys.exit(f'{src}: {i}번 칸의 발 위치·투명도·색 수 확인')
            cx, cy = enemy_hit(mask)
            if mask.getpixel((cx, cy)) != 255:
                sys.exit(f'{src}: {i}번 칸의 피격 위치 확인')
            left, top, right, bottom = bounds
            data.append({'box': bounds, 'hit': [cx, cy, right-left, bottom-top]})
        if not check_only:
            save(sheet, dest, hires=False, exact=True)
        with Image.open(dest) as game:
            if game.size != sheet.size or game.convert('RGBA').tobytes() != sheet.tobytes():
                sys.exit(f'{dest}: E등급 몬스터 원본과 외형이 달라요')
    output = dest.with_suffix('.json')
    text = json.dumps(data, separators=(',', ':')) + '\n'
    if not check_only:
        output.write_text(text, encoding='utf-8', newline='\n')
    elif output.read_text(encoding='utf-8') != text:
        sys.exit('E등급 몬스터의 피격 위치를 다시 만들어 주세요')
    print(f'E등급 몬스터 {len(data)}장과 피격 위치 확인')


def prepare_battle_vfx(art, rows, check_only):
    src = Path(art) / 'battle'
    dest = Path('dev/img/battle/vfx')
    # 날개, 꼬리, 모자를 포함한 전체 크기를 재되, 타격점은 불투명한 몸통 쪽에 둔다.
    # 긴 꼬리나 들고 있는 물건 때문에 중심이 치우친 그림만 원본 256px 단위로 보정한다.
    offsets = {10:(0,24), 11:(-16,0), 12:(-13,0), 13:(-9,0), 17:(-15,0),
               19:(-18,0), 20:(-11,0), 21:(-20,0), 23:(0,8), 29:(-16,0),
               32:(-34,0), 34:(-22,0), 36:(-12,0), 37:(-21,16), 38:(-8,0),
               39:(-12,0), 40:(-16,0), 41:(0,8), 43:(-15,0)}
    foes = []
    with Image.open(src / 'enemies.png') as atlas:
        alpha = atlas.getchannel('A').point(lambda a: 255 if a >= 96 else 0)
        for i in range(44):
            x, y = i % 8 * 256, i // 8 * 256
            mask = alpha.crop((x, y, x+256, y+256))
            left, top, right, bottom = mask.getbbox()
            cx, cy = enemy_hit(mask, offsets.get(i, (0, 0)))
            if not mask.getpixel((cx, cy)):
                sys.exit(f'전투 몬스터 {i}: 피격 위치 확인')
            foes.append([cx, cy, right-left, bottom-top])

    tiers = ('base', 'enhanced', 'high', 'ultimate')
    magic = ('sword', 'axe', 'bow', 'shield', 'helm', 'armor')
    names = [f'{key}_{tier}' for key in rows for tier in tiers if tier != 'high' or key in magic]
    names.extend(('enemy_hit_base', 'block_base', 'shield_break_base'))
    clips = {}
    for name in names:
        path = src / 'vfx' / (name + '.png')
        with Image.open(path) as im:
            if im.mode != 'RGBA' or im.width != 4*192 or im.height % 192:
                sys.exit(f'{path}: 192px 네 열 RGBA 확인')
            # 빈 마지막 칸은 제외한다. 첫 프레임과 끝의 투명 한 장은 유지한다.
            alpha = im.getchannel('A')
            frames = [alpha.crop((x, y, x+192, y+192)).getbbox()
                      for y in range(0, im.height, 192) for x in range(0, im.width, 192)]
            count = max(i for i, box in enumerate(frames) if box) + 2
            if count > len(frames) or frames[0] or not all(frames[1:count-1]):
                sys.exit(f'{path}: 프레임 순서 확인')
            clips[name] = count
            if not check_only:
                save(im, dest / (name + '.webp'))
    data = json.dumps({'foes': foes, 'clips': clips}, separators=(',', ':')) + '\n'
    if not check_only:
        (dest / 'frames.json').write_text(data, encoding='utf-8', newline='\n')
    elif (dest / 'frames.json').read_text(encoding='utf-8') != data:
        sys.exit('전투 이펙트 자료를 다시 만들어 주세요')
    print(f'피격 위치 {len(foes)}종, 이펙트 {len(clips)}개 {sum(clips.values())}프레임 확인')

def prepare_frozen_board(art, check_only):
    # 한 장에 빙결 24칸, 해제 24칸. 정지 그림도 23번 칸을 그대로 쓴다.
    src = Path(art) / 'battle'
    dest = Path('dev/img/battle/frozen-fx.webp')
    with Image.open(src / 'frozen-fx.png') as sheet, Image.open(src / 'frozen-cell.png') as still:
        if sheet.size != (1024, 768) or sheet.mode != 'RGBA' or still.size != (128, 128) or still.mode != 'RGBA':
            sys.exit('빙결 그림은 128px 8열 6행과 정지 한 칸의 RGBA 원본을 확인하세요')
        for i in range(48):
            x, y = i % 8 * 128, i // 8 * 128
            cell = sheet.crop((x, y, x+128, y+128))
            if bool(cell.getchannel('A').getbbox()) != (0 < i < 47):
                sys.exit(f'빙결 그림 {i}번 칸의 투명 영역 확인')
            if i in (23, 24) and cell.tobytes() != still.tobytes():
                sys.exit(f'빙결 그림 {i}번 칸과 정지 그림이 다릅니다')
        if not check_only:
            save(sheet, dest, exact=True, hires=False)
        with Image.open(dest) as game:
            if game.size != sheet.size or game.convert('RGBA').tobytes() != sheet.tobytes():
                sys.exit(f'{dest}: 빙결 원본과 게임 그림이 다릅니다')
    print('머지판 빙결·해제 48칸과 정지 그림 확인')


def prepare_battle_intro(art, check_only):
    # 완성된 영상과 효과음을 함께 둔다. 그림 일괄 로딩 대상인 img/battle 밖에서 필요할 때만 받는다.
    for filename in ('e-dragon.mp4', 'dusk-eclipse.mp4'):
        movie = Path(art) / 'battle' / filename
        target = Path('dev/img/encounters') / movie.name
        if not check_only:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(movie, target)
        if not target.is_file() or target.read_bytes() != movie.read_bytes():
            sys.exit(f'{filename} 전투 영상을 다시 준비하세요')
        print(f'{filename} 전투 영상 확인')


def prepare_keeper_skills(art, check_only):
    # 개발판 전용. 기본 마법 시트와 공개판의 이펙트 목록은 공유하지 않는다.
    rows = ('wound', 'drain', 'glare', 'opening', 'brace', 'thorns', 'soup', 'expose',
            'dispirit', 'whirl', 'flurry', 'charge', 'breathe', 'will', 'shadow', 'cliff')
    src = Path(art) / 'battle'
    dest = Path('dev/img/battle/keeper-skills')
    sheet = Image.new('RGBA', (5 * 128, len(rows) * 128))
    def check_palette(image, name):
        colors = image.getcolors(64)
        if not colors or any(pixel[3] not in (0, 255) for _, pixel in colors):
            sys.exit(f'{name}: 직원 도트 규격 64색 및 불투명 윤곽 확인')

    def output(image, name):
        path = dest / (name + '.webp')
        if not check_only:
            save(image, path, hires=False)
        else:
            with Image.open(path) as saved:
                if saved.size != image.size or saved.convert('RGBA').tobytes() != image.tobytes():
                    sys.exit(f'{path}: 원본과 다른 스킬 그림')
    for row, name in enumerate(rows):
        for level in range(1, 6):
            key = f'{name}-{level}'
            with Image.open(src / (key + '.png')) as icon:
                if icon.mode != 'RGBA' or icon.size != (128, 128) or not icon.getbbox():
                    sys.exit(f'{key}: 128px 투명 아이콘 확인')
                check_palette(icon, key)
                sheet.paste(icon, ((level - 1) * 128, row * 128))
                output(icon, key)
    output(sheet, 'tiles')
    clips = {}
    motions = [f'{name}_{tier}' for name in rows for tier in ('base', 'enhanced', 'ultimate')]
    for key in motions + ['wound_tick_base', 'thorns_hit_base']:
        with Image.open(src / 'vfx' / (key + '.png')) as fx:
            if fx.mode != 'RGBA' or fx.width != 768 or fx.height % 192 or fx.height > 4096:
                sys.exit(f'{key}: 192px 네 열 RGBA 확인')
            alpha = fx.getchannel('A')
            bounds = [alpha.crop((x, y, x+192, y+192)).getbbox()
                      for y in range(0, fx.height, 192) for x in range(0, fx.width, 192)]
            count = max(i for i, box in enumerate(bounds) if box) + 2
            if bounds[0] or count > len(bounds) or not all(bounds[1:count-1]):
                sys.exit(f'{key}: 비어 있는 첫 장과 끝 장 및 연속 프레임 확인')
            if any(min(box[:2]) < 1 or max(box[2:]) > 191 for box in bounds if box):
                sys.exit(f'{key}: 칸 가장자리 잘림')
            for i in range(1, count - 1):
                x, y = i % 4 * 192, i // 4 * 192
                check_palette(fx.crop((x, y, x + 192, y + 192)), f'{key} {i}')
            clips[key] = count
            output(fx, key)
    for name in ('drained', 'braced', 'thorned', 'bleeding', 'glared', 'exposed', 'opened'):
        key = f'badge-{name}_star1'
        with Image.open(src / 'staff-fx' / (key + '.png')) as badge:
            if badge.size != (192, 288) or badge.mode != 'RGBA':
                sys.exit(f'{key}: 48px 24장 배지 규격 확인')
            for i in range(24):
                x, y = i % 4 * 48, i // 4 * 48
                frame = badge.crop((x, y, x + 48, y + 48))
                if not frame.getbbox():
                    sys.exit(f'{key}: 빈 배지 프레임 {i}')
                check_palette(frame, key)
    manifest = json.dumps(clips, separators=(',', ':')) + '\n'
    path = dest / 'frames.json'
    if check_only:
        if path.read_text() != manifest:
            sys.exit('주인 스킬 이펙트 목록을 갱신하세요')
    else:
        path.write_text(manifest, encoding='utf-8')
    print(f'주인 스킬 아이콘 {len(rows)*5}개와 이펙트 {len(clips)}개 확인')


def prepare_battle(art, check_only):
    prepare_keeper_skills(art, check_only)
    prepare_battle_intro(art, check_only)
    prepare_battle_panel(art, check_only)
    prepare_e_enemies(art, check_only)
    prepare_frozen_board(art, check_only)
    sizes = {'board': (1152, 1728), 'forest': (1774, 887), 'moongate': (1586, 992), 'enemies': (2048, 1536),
             'chests/weapon': (128, 128), 'chests/armor': (128, 128)}
    # Phaser 장당 128px, 종류별 한 줄. dev/index.html의 BT_ROWS와 같은 순서.
    rows = ('sword', 'axe', 'bow', 'punch', 'swing', 'thrust', 'stone', 'kick', 'rest', 'heavyPunch', 'heavySwing', 'heavyKick', 'boulder', 'triple', 'lunch', 'shield', 'helm', 'armor', 'smash', 'doping', 'focus')
    sheet = Image.new('RGBA', (7*128, len(rows)*128))
    prepare_battle_vfx(art, rows, check_only)
    for key in rows:
        for level in range(1, 8 if key in ('sword', 'axe', 'bow', 'shield', 'helm', 'armor') else 6):
            sizes[f'{key}-{level}'] = (128, 128)
    for key, size in sizes.items():
        source = Path(art) / 'battle' / f'{key}.png'
        with Image.open(source) as im:
            if im.size != size:
                sys.exit(f'{source}: {size} 크기를 확인해 주세요')
            if not check_only:
                rgba = im.convert('RGBA')
                save(rgba, Path('dev/img/battle') / f'{key}.webp', lossless=key != 'forest')
                if '-' in key:
                    kind, level = key.split('-')
                    sheet.paste(rgba, ((int(level)-1)*128, rows.index(kind)*128))
    if not check_only:
        save(sheet, Path('dev/img/battle/magic.webp'))
    # 원본의 2배 확대 픽셀을 되돌리고 소환 대기 48장과 발동 30장을 한 판에 담는다.
    def motion(key, size):
        source = Path(art) / 'battle' / f'{key}.png'
        with Image.open(source) as im:
            if im.size != size or im.mode != 'RGBA':
                sys.exit(f'{source}: {size} RGBA 확인')
            return half(im)

    # 동료 바는 고정 배경과 개별 초상화로 분리해 발동한 칸만 들어 올린다.
    def ally(key, size=(80, 80)):
        return motion('companions/' + key, size)

    bar = ally('bar', (448, 96))
    socket = Image.alpha_composite(ally('socket'), ally('shadow'))
    well, rim, mask = ally('well'), ally('rim'), ally('mask').getchannel('A')
    # 40px 칸 기준 초상화 0~4, 위쪽 테두리 5, 대기 8~55, 발동 56~93.
    allies = Image.new('RGBA', (8*40, 12*40))
    for i, name in enumerate(('danhong', 'dodoring', 'puru', 'dor', 'beoseo')):
        bar.alpha_composite(socket, (8+i*42, 4))
        face = Image.new('RGBA', well.size)
        face.paste(ally(name, (68, 68)), (3, 3))
        face.putalpha(ImageChops.multiply(face.getchannel('A'), mask))
        tile = Image.alpha_composite(well, face)
        tile.alpha_composite(rim)
        allies.paste(tile, (i*40, 0))
    allies.paste(ally('raised'), (5*40, 0))
    allies.paste(ally('idle', (640, 480)), (0, 40))
    allies.paste(ally('skill', (640, 400)), (0, 7*40))
    bubble = Image.new('RGBA', (32, 33))
    bubble.paste(ally('bubble', (64, 46)), (0, 0))
    bubble.paste(ally('tail', (24, 20)), (0, 23))
    if not check_only:
        save(bar, Path('dev/img/battle/ally-bar.webp'))
        save(allies, Path('dev/img/battle/allies.webp'))
        save(bubble, Path('dev/img/battle/ally-bubble.webp'))

    summon = Image.new('RGBA', (10*192, 8*192))
    for key, cols, rows_count, start in [('summon-idle', 8, 6, 0), ('summon-activate', 6, 5, 48)]:
        src = motion(key, (cols*512, rows_count*544))
        for i in range(cols*rows_count):
            x, y = (i % cols)*256 + 32, (i // cols)*272 + 48
            pos = start+i
            summon.paste(src.crop((x, y, x+192, y+192)), ((pos % 10)*192, (pos // 10)*192))
    discard = motion('discard-idle', (2048, 1024))
    queue = Image.new('RGBA', (8*40, 7*36))
    queue.paste(motion('queue-occupied', (640, 360)), (0, 0))
    queue.paste(motion('queue-enter', (400, 144)), (0, 5*36))
    if not check_only:
        save(summon, Path('dev/img/battle/summon.webp'))
        save(discard, Path('dev/img/battle/discard.webp'))
        save(queue, Path('dev/img/battle/queue.webp'))
    print(f'전투 배경, 판, 마법, 장비 상자 등 {len(sizes)}장 확인')

def staff_fx_sheet(job):
    source, output, check_only = job
    with Image.open(source) as im:
        rgba = im.convert('RGBA')
    if not check_only:
        save(rgba, output)
    return rgba.size


def prepare_staff_info(art, check_only):
    """직원별 게임용 모션과 초상화를 보존하고 스킬 원화를 왼쪽 위부터 6열씩 나눈다."""
    src, dest = Path(art) / 'staff-info', Path('dev/img/staff-info')
    if not check_only:
        (dest / 'skills').mkdir(exist_ok=True, parents=True)
    # 10열 6행 시트. 여러 시설에서 일하는 직원은 시설별로 동작을 따로 받는다.
    works = {
        'knight': ('farm',), 'wizard': ('restaurant',), 'h001': ('onsen',),
        'novice': ('sauna',), 'ghost': ('farm',),
        'punk': ('restaurant',), 'fan': ('sauna',), 'granny': ('onsen',),
        'hunter': ('restaurant', 'farm'), 'wolf': ('onsen', 'sauna'), 'chemist': ('farm', 'onsen'),
        'pirate': ('restaurant',), 'bear': ('sauna',), 'trainer': ('restaurant', 'farm'),
        'hacker': ('onsen', 'sauna'), 'idol': ('restaurant', 'sauna'),
        'hero1': ('restaurant', 'onsen'), 'hero2': ('farm', 'sauna'),
        'hero3': ('farm', 'onsen'), 'hero4': ('restaurant', 'sauna'),
        'bloom': ('restaurant', 'farm'), 'dusk': ('farm',),
    }
    images = {}
    # 레전드 소환 장면. 문부터 주문까지 이어지는 영상(reel)과 목소리(voice), 화면을 꽉 채우는 첫 장면(webp)과 되풀이되는 영상(mp4)이다.
    # 모든 직원의 공통 연출은 등불 음악과 장면별 효과음을 나눠 쓴다.
    for name in ('lantern_score.m4a', 'lantern_sfx.m4a',
                 'dusk_reel.mp4', 'dusk_voice.m4a', 'dusk_score.m4a', 'dusk_sfx.m4a', 'dusk_summon.webp', 'dusk_summon.mp4'):
        if not (src / name).is_file():
            sys.exit(f'직원 소환 자료 누락: {name}')
        if not check_only:
            shutil.copyfile(src / name, dest / name)
        elif not (dest / name).exists() or (src / name).read_bytes() != (dest / name).read_bytes():
            sys.exit(f'{name}: 직원 소환 자료를 갱신하세요')
    figures = {}
    for staff, jobs in works.items():
        figures[staff] = []
        for star in (1, 2, 3):
            art_row = {}
            for pose in ('idle', *jobs, 'portrait', 'stand'):
                if pose == 'stand' and star != 1:
                    continue
                name = f'{staff}_{pose}_{star}star.webp'
                images[name] = {'portrait': (768, 768), 'stand': (256, 256)}.get(pose, (2560, 1536))
                art_row[pose] = f'img/staff-info/{name}'
            figures[staff].append(art_row)
    missing = [name for name in images if not (src / name).is_file()]
    if missing:
        sys.exit('직원 그림 누락: ' + ', '.join(missing))
    for name, size in images.items():
        with Image.open(src / name) as image:
            if image.size != size or image.mode != 'RGBA':
                sys.exit(f'{name}: 크기나 투명 배경을 확인하세요')
            if size == (2560, 1536):
                alpha = image.getchannel('A')
                for i in range(60):
                    x, y = (i % 10) * 256, (i // 10) * 256
                    if not alpha.crop((x, y, x + 256, y + 256)).getbbox():
                        sys.exit(f'{name}: {i + 1}번째 동작이 비어 있어요.')
        if not check_only:
            shutil.copyfile(src / name, dest / name)
        elif not (dest / name).exists() or (src / name).read_bytes() != (dest / name).read_bytes():
            sys.exit(f'{name}: 직원 그림을 갱신하세요')
    # 개발판 전용 구간에만 주소를 쓴다. 지문은 prep-assets.py가 붙인다.
    import re
    page = Path('dev/index.html')
    before, rest = page.read_text(encoding='utf-8').split('// ===== STAFF FIGURES START =====', 1)
    current, after = rest.split('// ===== STAFF FIGURES END =====', 1)
    lines = ['', '// tools/prep-art.py --dev-staff-info art', 'const STAFF_FIGURES={']
    for staff, rows in figures.items():
        lines.append(f'  {staff}:[null,')
        for row in rows:
            fields = ', '.join(f"{pose}:'{url}'" for pose, url in row.items())
            lines.append('    {' + fields + '},')
        lines.append('  ],')
    block = '\n'.join(lines + ['};', ''])
    if re.sub(r'\?h=[0-9a-f]{8}', '', current) != block:
        if check_only:
            sys.exit('직원 정보 그림 목록을 갱신하세요.')
        page.write_text(before + '// ===== STAFF FIGURES START =====' + block
                        + '// ===== STAFF FIGURES END =====' + after, encoding='utf-8', newline='\n')
    # 스킬 번호는 dev/index.html STAFF_ICONS의 이름과 짝을 이룬다.
    index = 0
    for number, rows in enumerate((4, 4, 3), 1):
        with Image.open(src / f'skills-{number}.png') as sheet:
            w, h = sheet.size
            if abs(w/6-h/rows) > 1 or w < 1536:
                sys.exit(f'스킬 {number}: 6열, {rows}행 크기 확인')
            for row in range(rows):
                for col in range(6):
                    index += 1
                    tile = dest / 'skills' / f'{index:02}.webp'
                    if check_only:
                        if not tile.exists() or Image.open(tile).size != (256, 256):
                            sys.exit(f'{tile}: 스킬 아이콘 확인')
                    else:
                        box = (round(w*col/6), round(h*row/rows), round(w*(col+1)/6), round(h*(row+1)/rows))
                        icon = sheet.crop(box).resize((256, 256), Image.Resampling.LANCZOS)
                        icon.save(tile, quality=94, method=6)
    print(f'직원 정보: {len(figures)}명 각 3단계, 스킬 {index}개 확인')


def prepare_staff_fx(art, check_only):
    """직원 전투 스킬 이펙트. 원본은 art/battle/staff-fx/, 규칙은 docs/직원-이펙트.md. 개발판에만 넣는다."""
    import hashlib
    from concurrent.futures import ProcessPoolExecutor
    src, dest = Path(art) / 'battle' / 'staff-fx', Path('dev/img/staff-fx')
    clips = json.loads((src / 'clips.json').read_text(encoding='utf-8'))
    names = [f'{name}_star{star}' for name, clip in clips.items() for star in range(1, len(clip['frames']) + 1)]
    if {p.stem for p in src.glob('*.png')} != set(names):
        sys.exit('art/battle/staff-fx: clips.json과 그림 이름이 달라요')
    jobs = [(str(src / (name + '.png')), str(dest / (name + '.webp')), check_only) for name in names]
    with ProcessPoolExecutor() as pool:
        sizes = dict(zip(names, pool.map(staff_fx_sheet, jobs)))
    # 몬스터 몸의 테두리(256px 칸 기준). 이펙트 크기와 머리 위·발밑 자리를 여기에 맞춘다.
    foes = []
    with Image.open(Path(art) / 'battle' / 'enemies.png') as atlas:
        alpha = atlas.getchannel('A').point(lambda a: 255 if a >= 96 else 0)
        for i in range(44):
            x, y = i % 8 * 256, i // 8 * 256
            foes.append(alpha.crop((x, y, x+256, y+256)).getbbox())
    data = {'foes': foes, 'clips': {}}
    for name, clip in clips.items():
        w, h = clip.get('cell', [192, 192])
        for star, frames in enumerate(clip['frames'], 1):
            if sizes[f'{name}_star{star}'] != (w * 4, -(-frames // 4) * h):
                sys.exit(f'{name}_star{star}: {w}x{h} 네 열, {frames}장 확인')
        # h: 그림마다의 주소 지문(별 1·2·3)
        data['clips'][name] = {**{k: v for k, v in clip.items() if k not in ('staff', 'skill', 'part')},
                               'h': [hashlib.sha256((dest / f'{name}_star{star}.webp').read_bytes()).hexdigest()[:8] for star in range(1, len(clip['frames']) + 1)]}
    text = json.dumps(data, separators=(',', ':')) + '\n'
    output = dest / 'clips.json'
    if not check_only:
        output.write_text(text, encoding='utf-8', newline='\n')
    elif output.read_text(encoding='utf-8') != text:
        sys.exit('직원 이펙트 자료를 다시 만들어 주세요')
    print(f'직원 이펙트 {len(clips)}종, 그림 {len(names)}장 확인')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    check_only = '--check' in sys.argv
    art = args[0] if args else 'art'
    if '--dev-staff-info' in sys.argv:
        prepare_staff_info(art, check_only)
        return
    if '--dev-staff-fx' in sys.argv:
        prepare_staff_fx(art, check_only)
        return
    if '--dev-battle-intro' in sys.argv:
        prepare_battle_intro(art, check_only)
        return
    if '--dev-keeper-skills' in sys.argv:
        prepare_keeper_skills(art, check_only)
        return
    if '--dev-battle' in sys.argv:
        prepare_battle(art, check_only)
        return
    if '--dev-currency' in sys.argv:
        prepare_currency_icons(art, check_only)
        return
    if '--dev-sky-glow' in sys.argv:
        prepare_sky_glow(art, check_only)
        return
    if '--dev-loading' in sys.argv:
        prepare_loading_art(art, check_only)
        return
    if '--dev-attendance' in sys.argv:
        prepare_attendance_art(art, check_only)
        return
    if '--dev-sauna' in sys.argv:
        prepare_sauna(art, check_only)
        return
    if '--dev-casino' in sys.argv:
        prepare_casino(art, check_only)
        return
    if '--dev-farm' in sys.argv:
        prepare_farm(art, check_only)
        return
    if '--dev-ranking' in sys.argv:
        prepare_ranking_art(art, check_only)
        return
    if '--dev-minigames' in sys.argv:
        prepare_minigames(art, check_only)
        return
    if '--dev-adventure-ui' in sys.argv:
        prepare_adventure_ui(art, check_only)
        return
    if '--dev-starlight' in sys.argv:
        prepare_starlight(art, check_only)
        return
    if '--dev-windows-f' in sys.argv:
        prepare_windows_f(art, check_only)
        return
    if '--dev-lantern-nav' in sys.argv:
        prepare_lantern_nav(art, check_only)
        return
    if '--dev-ticket-lantern' in sys.argv:
        prepare_ticket_lantern(art, check_only)
        return
    if '--dev-away-log' in sys.argv:
        prepare_away_log(art, check_only)
        return
    if '--dev-minigame-guide' in sys.argv:
        prepare_minigame_guide(art, check_only)
        return
    if '--dev-adventure-popup' in sys.argv:
        prepare_adventure_popup(art, check_only)
        return
    if '--dev-minigame-ui' in sys.argv:
        prepare_minigame_ui(art, check_only)
        return
    if '--dev-cards-ui' in sys.argv:
        prepare_cards_ui(art, check_only)
        return
    if '--dev-shop-ui' in sys.argv:
        prepare_shop_ui(art, check_only)
        return
    if '--dev-shop-scenes' in sys.argv:
        prepare_shop_scenes(art, check_only)
        return
    if '--dev-keeper-faces' in sys.argv:
        prepare_outfit(art, check_only, 'faces', args[1:])
        return
    for flag, series in (('--dev-pearl', 'pearl'), ('--dev-star-outfit', 'starlight'),
                         ('--dev-track-outfit', 'track'), ('--dev-keeper-hair', 'hair')):
        if flag in sys.argv:
            prepare_outfit(art, check_only, series)
            return
    if '--dev-costumes' in sys.argv:
        prepare_costumes(art, check_only)
        prepare_hd_costumes(art, check_only)
        return
    if '--dev-keeper-hud' in sys.argv:
        prepare_keeper_hud(art, check_only)
        return
    if '--dev-items' in sys.argv:
        prepare_item_icons(art, check_only)
        return
    if '--dev-merchant-guide' in sys.argv:
        prepare_tutorial_photos(art, 'merchant', check_only)
        return
    if '--dev-gambler' in sys.argv:
        prepare_gambler_window(art, check_only)
        return
    if '--dev-merchant-shop' in sys.argv:
        prepare_merchant_shop(art, check_only)
        return
    if '--dev-preferences' in sys.argv:
        prepare_tutorial_photos(art, 'preferences', check_only)
        return
    if '--dev-item-guide' in sys.argv:
        prepare_tutorial_photos(art, 'items', check_only)
        return
    for level in INN_SHEETS:
        if f'--dev-inn-{level}' in sys.argv:
            prepare_inn_sheets(art, level, check_only)
            return
    if '--dev-inn-9' in sys.argv:
        prepare_inn_9(art, check_only)
        return
    if '--dev-hearth' in sys.argv:
        prepare_hearth(art, check_only)
        return
    if '--dev-kitchen' in sys.argv:
        prepare_kitchen(art, check_only)
        return
    if '--dev-restaurant' in sys.argv:
        prepare_restaurant(art, check_only)
        return
    if '--dev-restaurant-3' in sys.argv:
        prepare_restaurant_3(art, check_only)
        return
    if '--dev-farm-2' in sys.argv:
        prepare_farm_2(art, check_only)
        return
    if '--dev-hot-spring-4' in sys.argv:
        prepare_hot_spring_4(art, check_only)
        return
    if '--dev-hot-spring' in sys.argv:
        prepare_hot_spring(art, check_only)
        return
    if '--dev-village-board' in sys.argv:
        prepare_village_board(art, check_only)
        return
    if '--dev-sign' in sys.argv:
        prepare_build_sign(art, check_only)
        return
    if '--dev-menu' in sys.argv:
        prepare_dev_menu(art, check_only)
        return
    if '--dev-guestbook' in sys.argv:
        prepare_guestbook(art, check_only)
        return
    guests, guest_images = load_dev_guests(art)
    if errors:
        sys.exit('\n'.join(errors))
    if '--dev-guests' in sys.argv:
        if not check_only: write_dev_guests(guests, guest_images)
        return
    phases = {pid: load_phase(art, pid) for pid in PHASES}
    ground, wind = check_ground(art)
    tent = check_tent(art)
    notice = Image.open(os.path.join(art, 'notice', 'game-ready.png')).convert('RGBA')
    if notice.size != (300, 200) or half(notice).resize(notice.size, Image.NEAREST).tobytes() != notice.tobytes():
        err('게임 준비중 팻말은 300×200 크기의 정확한 2배 픽셀 그림이어야 해요')
    if errors:
        for e in errors: print('문제:', e)
        sys.exit(1)
    if (Path(art) / 'guestbook').is_dir():
        prepare_guestbook(art, check_only)
    if (Path(art) / 'menu').is_dir():
        prepare_dev_menu(art, check_only)
    prepare_build_sign(art, check_only)
    prepare_village_board(art, check_only)
    for level in INN_SHEETS:
        prepare_inn_sheets(art, level, check_only)
    prepare_inn_9(art, check_only)
    prepare_restaurant(art, check_only)
    prepare_restaurant_3(art, check_only)
    prepare_kitchen(art, check_only)
    prepare_hearth(art, check_only)
    prepare_hot_spring(art, check_only)
    prepare_sauna(art, check_only)
    prepare_casino(art, check_only)
    prepare_item_icons(art, check_only)
    prepare_currency_icons(art, check_only)
    prepare_windows_f(art, check_only)
    prepare_starlight(art, check_only)
    prepare_plot_lantern(art, check_only)
    prepare_lantern_nav(art, check_only)
    prepare_ticket_lantern(art, check_only)
    prepare_merchant_shop(art, check_only)
    for folder in TUTORIAL_PHOTOS:
        prepare_tutorial_photos(art, folder, check_only)
    print('재료 검사 통과')
    if check_only: return
    write_dev_guests(guests, guest_images)
    data = {'phases': {}, 'groundOffset': GROUND_OFFSET}
    for pid, P in phases.items():
        op = OPACITY.get(pid, {})
        base = f'img/sky/{pid}/'
        e = {'bg': base + 'bg.webp', 'layers': []}
        save(half(P['bg'].convert('RGB')), base + 'bg.webp', lossless=False)
        hb = half(P['bg'].convert('RGB')); e['top'] = '#%02x%02x%02x' % hb.getpixel((640, 0))
        for k, name in (('glow', 'glow'), ('afterglow', 'afterglow')):
            if P[k] is not None:
                save(fade_top(half(P[k])), base + name + '.webp', lossless=False); e[name] = {'src': base + name + '.webp', 'op': op.get('glow', 1) if k == 'glow' else 1}
        if P['moonGlow'] is not None:
            save(half(P['moonGlow']), base + 'moonglow.webp'); e['moonGlow'] = {'src': base + 'moonglow.webp', 'w': P['moonGlow'].width // 2, 'h': P['moonGlow'].height // 2, 'op': op.get('moonGlow', 1)}
        for k in ('sun', 'moon'):
            if P[k] is not None:
                save(half(P[k]), base + k + '.webp'); e[k] = {'src': base + k + '.webp', 'w': P[k].width // 2, 'h': P[k].height // 2}
        for k in ('stars', 'clouds'):
            items = []
            for i, (im, c, pv) in enumerate(P[k]):
                f = base + f'{k[:-1]}-{i + 1}.webp'; save(half(im), f)
                items.append({'src': f, 'x': (c[0] - pv[0]) // 2, 'y': (c[1] - pv[1]) // 2, 'w': im.width // 2, 'h': im.height // 2})
            e[k] = items
            if k == 'clouds': e['cloudOp'] = op.get('clouds', 1)
        del e['layers']
        data['phases'][pid] = e
    # 땅
    save(half(ground), 'img/ground.webp')
    hg = half(ground); data['groundBottom'] = '#%02x%02x%02x' % hg.getpixel((640, 799))[:3]
    data['soilTop'] = 612 + GROUND_OFFSET  # 풀 덤불이 끝나고 흙이 시작되는 세계 y
    # 바람: 움직이는 부분만 남긴 세로 시트(가로는 땅 띠 전체 너비 유지)
    M = Image.new('L', ground.size, 0)
    for f in wind:
        d = ImageChops.difference(f, wind[0]).convert('L').point(lambda v: 255 if v > 0 else 0)
        M = ImageChops.lighter(M, d)
    M = M.filter(ImageFilter.MaxFilter(3))
    top, bot = M.getbbox()[1], M.getbbox()[3]
    top -= top % 2; bot += bot % 2
    hh = (bot - top) // 2
    sheet = Image.new('RGBA', (1280, hh * 24), (0, 0, 0, 0))
    for i, f in enumerate(wind):
        part = f.crop((0, top, 2560, bot)); mask = M.crop((0, top, 2560, bot))
        cut = Image.new('RGBA', part.size, (0, 0, 0, 0)); cut.paste(part, (0, 0), mask)
        sheet.paste(half(cut), (0, i * hh))
    save(sheet, 'img/grass-sheet.webp')
    data['grass'] = {'src': 'img/grass-sheet.webp', 'y': top // 2, 'h': hh, 'frames': 24}
    # 텐트
    for k in ('day', 'moon'):
        save(half(tent[k]), f'img/tent-{k}.webp')
    data['tent'] = {'day': 'img/tent-day.webp', 'moon': 'img/tent-moon.webp', 'frames': 12, 'w': 320, 'h': 256}
    notice = half(notice)
    save(notice, 'img/ready-notice.webp')
    data['notice'] = {'src': 'img/ready-notice.webp', 'w': notice.width}
    # index.html 갱신
    js = '// ===== WORLD DATA START =====\n// tools/prep-art.py 가 만든 값. 손으로 고치지 말고 도구를 다시 돌린다.\nconst WORLD=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n// ===== WORLD DATA END ====='
    html = open('index.html', encoding='utf-8').read()
    a, b = html.find('// ===== WORLD DATA START ====='), html.find('// ===== WORLD DATA END =====')
    if a < 0 or b < 0:
        print('index.html 에 WORLD DATA 표시가 없어요. 파일만 만들었어요.')
    else:
        html = html[:a] + js + html[b + len('// ===== WORLD DATA END ====='):]
        open('index.html', 'w', encoding='utf-8').write(html)
        print('index.html WORLD DATA 갱신')
    total = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk('img') for f in fs)
    print('img/ 합계', round(total / 1024), 'KB')
    print('바람 띠: y', top // 2, '높이', hh)

if __name__ == '__main__':
    main()
