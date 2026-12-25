# 카트 화면의 큰 글자 뒤에 까는 붓 자국을 그린다. 마른 붓으로 한 번에 그은 획이고 색은 화면에서 입힌다.
# 사용법: python tools/kart/brush.py (numpy, Pillow 필요) → dev/lib/kart/brush.webp. 그다음 python tools/prep-assets.py 를 돌린다.
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

WIDTH, HEIGHT, HAIRS = 1600, 360, 150
rng = np.random.default_rng(4)
ink = np.zeros((HEIGHT, WIDTH))
x = np.arange(WIDTH) / WIDTH

for i in range(HAIRS):  # 붓털 한 올씩
    v = (i + .5) / HAIRS
    edge = min(v, 1 - v) * 2
    y = HEIGHT * (.1 + .8 * v) + rng.normal(0, 1.5)
    start = .02 + .05 * (1 - edge) ** 2 + rng.random() * .018
    end = .985 - .16 * (1 - edge) ** 1.5 - rng.random() ** 2 * .17
    path = y + 7 * np.sin(x * 3.1 + .4) - 9 * x + 1.6 * np.sin(x * 23 + i * .31)
    thick = rng.uniform(1.6, 3.4)
    dry = .35 + .65 * (rng.random() < .8)
    noise = np.interp(x, np.linspace(0, 1, 60), rng.random(60))
    stroke = np.clip((x - start) / .012, 0, 1) * np.clip((end - x) / .02, 0, 1)
    gap = np.clip((noise + 1.05 - 1.15 * np.clip((x - .45) / .55, 0, 1) ** 1.6 * (1.25 - dry) - .25) * 3, 0, 1)
    for d in range(-4, 5):
        rows = np.clip((path + d).round().astype(int), 0, HEIGHT - 1)
        np.maximum.at(ink, (rows, np.arange(WIDTH)), np.clip(thick - abs(d) + .5, 0, 1) * stroke * gap)

alpha = Image.fromarray((ink * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(.9)).resize((800, 180), Image.LANCZOS)
brush = Image.new('RGBA', alpha.size, (255, 255, 255, 0))
brush.putalpha(alpha)
target = Path(__file__).resolve().parents[2] / 'dev/lib/kart/brush.webp'
brush.save(target, quality=70, method=6)
print(f'{target.stat().st_size / 1024:.1f}KB')
