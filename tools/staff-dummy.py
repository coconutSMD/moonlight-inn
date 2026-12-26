# 사용법: python -I tools/staff-dummy.py [미리보기.png]
#
# 직원 뽑기의 임시 직원 그림. 사용자가 직원을 정하고 그림을 줄 때까지만 쓴다.
# 새로 그리지 않고 여관 주인의 몸과 코스튬(dev/img/innkeeper)을 겹쳐 입히고 머리카락과 상의를 물들인다.
# 결과는 dev/img/shop/staff-dummy/ 에 두고, 공개판에는 복사하지 않는다(make-public.py의 DEV_FOLDERS).
import sys
from pathlib import Path
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
WEAR = ROOT / 'dev/img/innkeeper'
OUT = ROOT / 'dev/img/shop/staff-dummy'
POSE = 'front-right'
CAMEL, WASHED, ROLLUP, CARGO, WINE, SKIRT = ('017-camel-work', '014-washed-denim', '018-button-rollup',
                                             '016-black-cargo', '013-burgundy-curved', '003-olive-skirt')
SHORT, BOB = '023-black-fringe', '024-black-bob'
# 등급: 상의, 하의, 머리, 머리색(어두운 곳·가운데·밝은 곳), 상의색(없으면 그대로), 손에 든 것
STAFF = {
    'e': dict(top='005-sky-stripe-shirt', bottom=WASHED, hair=SHORT, dye=('#2f1a16', '#7a4630', '#c98a5a')),
    'd': dict(top='001-white-tee', bottom=CAMEL, hair=BOB, dye=('#3d1714', '#a8472c', '#f0a060')),
    'c': dict(top='008-brown-plaid-off-shoulder', bottom=ROLLUP, hair=SHORT, dye=('#1b2a22', '#3f6b4c', '#9fcf8c')),
    'b': dict(top='006-white-puff-blouse', bottom=CARGO, hair=BOB, dye=('#5a3414', '#d09a3c', '#fff0a8')),
    'a': dict(top='009-cocoa-sky-stripe-knit', bottom=WINE, hair=SHORT, dye=('#2b3047', '#7f8bb0', '#eef3ff'),
              cloth=('#14182c', '#2f3a63', '#7f93cc')),
    's': dict(top='006-white-puff-blouse', bottom=SKIRT, hair=BOB, dye=('#3a2a5c', '#a48bd6', '#fdf3ff'),
              cloth=('#10142e', '#2b3872', '#5168b8'), hand='010-apple-book', face='027-calm'),
}


def rgb(code):
    return tuple(int(code[i:i + 2], 16) for i in (1, 3, 5))


def layer(name, part):
    path = WEAR / name / f'{part}-{POSE}.webp'
    return Image.open(path).convert('RGBA') if path.exists() else None


def dyed(art, colors, low, high):
    """밝기만 남기고 세 색으로 물들인다. low~high 밝기를 색 전체에 펼친다."""
    dark, mid, light = map(rgb, colors)
    def ramp(k):
        def at(v):
            u = min(1, max(0, (v - low) / (high - low)))
            a, b, f = (dark, mid, u * 2) if u < .5 else (mid, light, u * 2 - 1)
            return round(a[k] + (b[k] - a[k]) * f)
        return [at(v) for v in range(256)]
    tone = art.convert('L')
    return Image.merge('RGBA', [tone.point(ramp(k)) for k in range(3)] + [art.getchannel('A')])


def cut(art, *masks):
    alpha = art.getchannel('A')
    for mask in masks:
        if mask:
            alpha = ImageChops.multiply(alpha, ImageChops.invert(mask.getchannel('A')))
    art = art.copy()
    art.putalpha(alpha)
    return art


def draw(one):
    hair = lambda part: (lambda art: art and dyed(art, one['dye'], 14, 150))(layer(one['hair'], part))
    top = layer(one['top'], 'wear')
    if one.get('cloth'):
        top = dyed(top, one['cloth'], 30, 245)
    bottom, high = layer(one['bottom'], 'wear'), one['bottom'] == SKIRT
    lower = [bottom, layer('light', 'arms'), top] if not high else [
        layer('light', 'arms'), cut(top, layer(one['bottom'], 'waist'), bottom), bottom, cut(top, layer(one['top'], 'trunk'))]
    if not high:
        lower[0] = cut(bottom, layer(one['top'], 'cut'))
    body = Image.new('RGBA', (512, 512))
    for art in [hair('behind'), cut(layer('light', 'body'), layer(one['bottom'], 'cut')), *lower,
                one.get('hand') and layer(one['hand'], 'wear'),
                one.get('face') and layer(one['face'], 'wear'), hair('wear')]:
        if art:
            body.alpha_composite(art)
    return body


def main(preview=None):
    OUT.mkdir(parents=True, exist_ok=True)
    made = []
    for grade, one in STAFF.items():
        art = draw(one)
        art = art.crop(art.getbbox())
        art.save(OUT / f'{grade}.webp', 'WEBP', lossless=True, method=6)
        made.append(art)
        print(grade.upper(), art.size, (OUT / f'{grade}.webp').stat().st_size, 'bytes')
    if preview:
        board = Image.new('RGBA', (sum(a.width + 30 for a in made), max(a.height for a in made) + 40), (44, 58, 98, 255))
        x = 15
        for art in made:
            board.alpha_composite(art, (x, 20))
            x += art.width + 30
        board.save(preview)


if __name__ == '__main__':
    main(*sys.argv[1:2])
