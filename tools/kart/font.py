# 카트 화면의 굵은 글꼴을 만든다. 원본 art/minigames/kart/font/(Black Han Sans, OFL 1.1)에서 카트 화면에 쓰는 글자만 남긴다.
# 사용법: python tools/kart/font.py (fontTools 필요) → dev/lib/kart/big.woff2. 그다음 python tools/prep-assets.py 를 돌린다.
# 카트 화면(race-hud.js, race-play.js)의 글을 바꾼 뒤에 다시 돌린다.
import re
from pathlib import Path

from fontTools import subset

ROOT = Path(__file__).resolve().parents[2]
KART = ROOT / 'dev/lib/kart'

code = ''.join((KART / name).read_text(encoding='utf-8') for name in ('race-hud.js', 'race-play.js'))
texts = re.sub(r'/\*[\s\S]*?\*/|(?<!:)//.*', '', code)  # 주석은 뺀다
chars = ''.join(sorted(set(re.findall('[가-힣]', texts)) | set(' !%+,-./0123456789:×')))

options = subset.Options()
options.flavor = 'woff2'
font = subset.load_font(str(ROOT / 'art/minigames/kart/font/BlackHanSans-Regular.ttf'), options)
missing = [c for c in chars if ord(c) not in font.getBestCmap()]
subsetter = subset.Subsetter(options)
subsetter.populate(text=chars)
subsetter.subset(font)
subset.save_font(font, str(KART / 'big.woff2'), options)
print(f'{len(chars)}글자 {(KART / "big.woff2").stat().st_size / 1024:.1f}KB', '원본에 없는 글자: ' + ''.join(missing) if missing else '')
