# 사용법: python -I tools/casino-dummy.py
#
# 카지노 건물 임시 그림. 찜질방 1레벨 그림(dev/img/sauna/level1)을 좌우로 뒤집고 붉은빛으로 물들인 뒤 ‘카지노’ 간판을 단다.
# 진짜 건물 그림(낮·달빛 × 빈·불 켜짐)을 받으면 이 도구와 dev/img/casino-dummy/를 지운다. 개발판에만 들어간다.
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'dev/img/sauna/level1'
TARGET = ROOT / 'dev/img/casino-dummy'
FONT = ROOT / 'art/fonts/GmarketSansTTFMedium.ttf'
FILES = {'day-idle': 'day', 'day-occupied': 'day-lit', 'moon-idle': 'moon', 'moon-occupied': 'moon-lit'}


def tint(art):
    """지붕을 어두운 포도주색으로 바꾼다. 윤곽은 그대로다."""
    alpha = art.getchannel('A')
    base = art.convert('RGB')
    h, s, v = base.convert('HSV').split()
    wine = Image.merge('HSV', (h.point(lambda x: 247 if x < 40 or x > 215 else x), s, v.point(lambda x: round(x * .7)))).convert('RGB')
    # 숯불과 불빛처럼 진한 색은 원래대로 둔다.
    out = Image.composite(base, wine, s.point(lambda x: 255 if x > 195 else 0)).convert('RGBA')
    out.putalpha(alpha)
    return out


def sign(art, night, lit):
    pen = ImageDraw.Draw(art)
    w, h = 560, 168
    x, y = art.width // 2 - w // 2, SIGN_TOP
    dark = night and not lit
    pen.rounded_rectangle((x, y, x + w, y + h), 18, fill='#1d120d')
    pen.rounded_rectangle((x + 6, y + 6, x + w - 6, y + h - 6), 13, fill='#8b6530' if dark else '#d9a651')
    pen.rounded_rectangle((x + 14, y + 14, x + w - 14, y + h - 14), 8, fill='#2c1220' if dark else '#5c1730')
    font = ImageFont.truetype(str(FONT), 112)
    pen.text((art.width // 2, y + h // 2 + 2), '카지노', font=font, anchor='mm', fill='#b99a5c' if dark else '#ffe08a')
    return art


SIGN_TOP = 200
if __name__ == '__main__':
    TARGET.mkdir(parents=True, exist_ok=True)
    for source, target in FILES.items():
        art = Image.open(SOURCE / f'{source}.webp').convert('RGBA').transpose(Image.FLIP_LEFT_RIGHT)
        art = sign(tint(art), source.startswith('moon'), source.endswith('occupied'))
        art = art.crop((80, 94, 944, 634))  # 양옆 빈자리를 덜어 8:5를 지킨다.
        art.save(TARGET / f'{target}.webp', lossless=True, method=6)
        print(target, art.size)
