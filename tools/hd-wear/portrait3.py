"""기존 머리의 귀와 머리카락 경계, 진주빛 표정의 기준점."""
from functools import lru_cache

import numpy as np
from PIL import Image
from scipy import ndimage as nd

PEARL_OFFSET = (-1, 9)


@lru_cache(None)
def source(folder, name):
    with Image.open(folder.parent / name) as image:
        return np.asarray(image.convert('RGBA'))


def pearl_layer(folder):
    original = source(folder, 'pearl/ready/047-pearl-eyes/wear-front-right.webp')
    # 먼 눈 끝에 붙은 검은 볼 선을 빼고 본판의 뺨 선을 남긴다.
    layer = original.copy()
    layer[216:261, 336:345] = 0
    dx, dy = PEARL_OFFSET
    return np.roll(layer, (dy, dx), axis=(0, 1))


@lru_cache(None)
def hairline(folder, reverse):
    """트랙 코디의 이마 윗선만 눈과 같은 격자에서 읽는다. 머리 아래의 살에만 쓴다."""
    ref = source(folder, 'track/source.png')
    xs = [161,165,169,172,176,179,183,186,190,194,197,200,203,207,
          212,216,219,223,226,230,233,237,241,244,248,251]
    ys = [89,92,96,99,103,106,110,113,117,120,124]
    tile = ref[np.ix_(ys, xs)].copy()
    tile[tile[..., :3].mean(-1) > 160] = 0
    # 어두운 모근만 줄이고 원래 그림의 흰 피부와 눈썹은 가져오지 않는다.
    mask = tile[...,3] != 0
    palette = Image.fromarray(tile[mask, :3][None]).quantize(16)
    tile[mask, :3] = np.asarray(palette.convert('RGB'))[0]
    layer = np.zeros((512,512,4), 'uint8')
    layer[117:172,172:302] = tile.repeat(5, 0).repeat(5, 1)
    return layer if reverse else layer[:, ::-1].copy()


def ear(body, reverse, folder=None):
    """옆머리 사이로 보이는 본판의 귀. 둥근 외곽선까지 통째로 오려 조각처럼 끊기지 않게 한다."""
    y, x = np.mgrid[:512, :512]
    # 비스듬한 오른쪽 그림에서 귀의 중심과 반지름. 아래는 턱선이 시작되기 전까지다.
    window = ((x - 147) / 23) ** 2 + ((y - 228) / 31) ** 2 <= 1
    if reverse:
        window = window[:, ::-1]
    out = np.zeros_like(body)
    out[window] = body[window]
    return out
