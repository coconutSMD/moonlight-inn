# 양궁 고화질 장면에 얹을 여관 주인의 머리를 다듬는다. 새 머리 코스튬이 생기면 번호를 넣어 다시 돌린다.
#   1) 저장소에서 python3 -m http.server 8765
#   2) python tools/archery/bake-heads.py <realesrgan 모델 폴더> 23 24
#      모델: github.com/xinntao/Real-ESRGAN 의 v0.2.5.0 릴리스에 든 realesrgan-x4plus-anime.param/.bin
#      필요한 것: pip install ncnn numpy pillow playwright
#   3) python -I tools/prep-art.py --dev-archery-heads art → index.html의 ARCHERY_HEADS에 추가 → prep-assets.py
# 돌리지 않아도 게임은 새 머리를 스스로 다듬어 보여 준다(조금 덜 매끈하다).
# 결과: art/minigames/archery/heads/<머리 번호>-<페인트 번호>.png (0은 착용하지 않음)
import base64, io, shutil, sys
from pathlib import Path

import ncnn
import numpy as np
from PIL import Image, ImageFilter
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[2] / 'art/minigames/archery/heads'
INK = '#2a1614'
NECK = 77  # 128칸 그림에서 목이 시작하는 줄. 목은 몸과 함께 게임이 그린다.
READ = """async ([hair, paint]) => {
  const id = n => n ? 'costume-' + String(n).padStart(3, '0') : null;
  if (!window.ArcheryKit) {
    const kit = document.createElement('script'); kit.src = 'lib/archery-kit.min.js';
    document.head.append(kit); await new Promise((ok, no) => { kit.onload = ok; kit.onerror = no; });
  }
  const read = async h => {
    const frames = await danceFigures({hair: id(h), accessory: id(paint)}, true, [archerJoints(1)]);
    return new Uint32Array(frames.head.getContext('2d').getImageData(0, 0, 128, 128).data.buffer);
  };
  const png = (pixels, big) => {
    const n = big ? 512 : 128, c = document.createElement('canvas'); c.width = c.height = n;
    const d = big ? ArcheryKit.xbr4x(pixels, 128, 128, {blendColors: true, scaleAlpha: true}) : pixels;
    c.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(d.buffer, d.byteOffset, d.byteLength), n, n), 0, 0);
    return c.toDataURL('image/png').split(',')[1];
  };
  const face = await read(0), worn = hair ? await read(hair) : null;
  return [png(face, false), worn && png(worn.map((c, i) => c === face[i] ? 0 : c), true)];
}"""


def blur(im, s):
    return np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(s))).astype(float) / 255


def edge(values, at, soft):
    return np.clip((values - at) / soft + .5, 0, 1)


def smooth_face(cells):
    """얼굴은 단순한 모양이라 계단을 완전히 없앤 곡선으로 다시 그린다. 색은 원화의 안쪽 색을 부드럽게 이어 쓴다."""
    a = np.array(cells)
    a[NECK:] = 0
    mask = Image.fromarray(np.where(a[..., 3] > 0, 255, 0).astype(np.uint8)).resize((512, 512), Image.NEAREST)
    shape = edge(blur(mask, 9), .5, .06)
    inner = edge(blur(Image.fromarray((shape * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(13)), 1.2), .5, .6)
    # 테두리 두 칸을 뺀 안쪽 색만 번지게 한다.
    core = np.asarray(Image.fromarray(np.where(a[..., 3] > 0, 255, 0).astype(np.uint8)).filter(ImageFilter.MinFilter(5))) > 0
    big = lambda layer: np.asarray(Image.fromarray(layer.astype(np.float32)).resize((512, 512), Image.NEAREST))
    # 가까운 색을 먼저 쓰고, 닿지 않는 곳은 멀리 번진 색으로 채운다.
    soft = lambda layer: blur_array(big(layer), 5) + 1e-3 * blur_array(big(layer), 16)
    weight = soft(core * 1.)
    colour = np.stack([soft(np.where(core, a[..., k], 0.)) / weight for k in range(3)], 2)
    ink = a[..., :3][(a[..., 3] > 0) & ~core]
    ink = ink[ink.sum(1).argmin()].astype(float)
    rgb = colour * inner[..., None] + ink * (1 - inner[..., None])
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), shape * 255]).round().astype(np.uint8), 'RGBA')


def blur_array(values, s):
    r = int(3 * s)
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s))
    k /= k.sum()
    p = np.pad(values, r, 'edge')
    p = sum(w * p[i:p.shape[0] - 2 * r + i] for i, w in enumerate(k))
    return sum(w * p[:, i:p.shape[1] - 2 * r + i] for i, w in enumerate(k))


def upscale(net, rgb, pad=10):
    """Real-ESRGAN anime, x4. Keep `data` alive while the network reads it: ncnn.Mat only borrows the array."""
    a = np.pad(rgb, ((pad, pad), (pad, pad), (0, 0)), 'edge').astype(np.float32) / 255
    data = np.ascontiguousarray(a.transpose(2, 0, 1)).copy()
    mat = ncnn.Mat(data)
    run = net.create_extractor()
    run.input('data', mat)
    out = np.array(run.extract('output')[1])
    if not np.isfinite(out).all() or abs(out.mean() - data.mean()) > .05:
        sys.exit('업스케일 결과가 이상해요')
    p = pad * 4
    return (np.clip(out.transpose(1, 2, 0), 0, 1) * 255).round().astype(np.uint8)[p:-p, p:-p]


def smooth(net, sharp):
    """xBR x4 -> back to x1.5 to drop the stair steps -> AI x4. Outside is ink so that no other colour bleeds into the rim."""
    alpha = np.asarray(sharp.getchannel('A').filter(ImageFilter.GaussianBlur(3))).astype(float) / 255
    flat = Image.new('RGBA', sharp.size, INK)
    flat.alpha_composite(sharp)
    small = flat.convert('RGB').resize((192, 192), Image.LANCZOS)
    result = Image.fromarray(upscale(net, np.array(small))).resize((512, 512), Image.LANCZOS)
    result.putalpha(Image.fromarray((np.clip((alpha - .38) / .24, 0, 1) * 255).astype(np.uint8)))
    return result


def main(model, hairs):
    net = ncnn.Net()
    base = str(Path(model) / 'realesrgan-x4plus-anime')
    net.load_param(base + '.param')
    net.load_model(base + '.bin')
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        page = browser.new_page()
        # 게임 함수는 밖에서 부를 수 없으므로 이 창에서만 열어 준다.
        html = (OUT.parents[3] / 'dev/index.html').read_text(encoding='utf-8')
        html = html.replace('function drawArcher(', 'Object.assign(window,{danceFigures,archerJoints});\nfunction drawArcher(', 1)
        page.route('**/dev/?*', lambda route: route.fulfill(body=html, content_type='text/html; charset=utf-8'))
        page.goto('http://127.0.0.1:8765/dev/?test=claude', wait_until='domcontentloaded')
        page.wait_for_function("typeof danceFigures === 'function'")
        for hair in hairs:
            for paint in (0, 4):
                face, worn = [part and Image.open(io.BytesIO(base64.b64decode(part))).convert('RGBA') for part in page.evaluate(READ, [hair, paint])]
                result = smooth_face(face)
                if worn:
                    result.alpha_composite(smooth(net, worn))
                result.save(OUT / f'{hair}-{paint}.png')
                print(f'{hair}-{paint}.png', flush=True)
        browser.close()


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit('사용법: python tools/archery/bake-heads.py <모델 폴더> <머리 번호 …>')
    main(sys.argv[1], [int(n) for n in sys.argv[2:]])
