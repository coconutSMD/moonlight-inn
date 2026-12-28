"""코스튬 뽑기 현악곡과 효과음. python tools/costume-audio.py 실행 후 prep-assets.py를 돌린다."""
from pathlib import Path
import subprocess
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dev/audio/costume'
SR = 48000


def samples(seconds):
    return round(seconds * SR)


def read(name):
    path = ROOT / 'art/audio/costume' / f'{name}.flac'
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-af', 'highpass=f=34',
                                   '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'])
    return np.frombuffer(raw, '<f4').reshape(-1, 2)


def export(name, audio):
    if not np.isfinite(audio).all() or np.abs(audio).max() > .85:
        raise ValueError(f'{name} 음량 확인 필요')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2',
                    '-i', 'pipe:0', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart',
                    str(OUT / f'{name}.m4a')], input=audio.astype('<f4').tobytes(), check=True)


def score():
    # 캡슐이 열릴 때 현이 고조되고, 중복 의상은 조각 변환이 끝날 때까지 잔향이 이어진다.
    strings = read('silk')[samples(.13):samples(6.53)]
    t = np.arange(len(strings)) / SR
    db = np.interp(t, [0, .65, 1.4, 2.1, 2.7, 3.9, 4.8, 5.6, 6.4],
                   [-8, -8, -6, -6, -6, -8, -6, 2, 4])
    envelope = np.clip(np.minimum(t / .07, (6.4 - t) / .34), 0, 1)
    export('silk', strings * (envelope * 10 ** (db / 20))[:, None])


def effects():
    case, cloth = read('atelier'), read('cloth')
    # 1.5초씩. dev/index.html의 costumeDrawTimes가 각 장면에 해당하는 소리만 꺼낸다.
    slots = np.zeros((7, samples(1.5), 2))

    def layer(slot, source, start, end, gain, attack, fade, delay=0):
        clip = source[samples(start):samples(end)]
        t = np.arange(len(clip)) / SR
        edge = np.clip(np.minimum(t / attack, t[::-1] / fade), 0, 1)
        i = samples(delay)
        slots[slot, i:i+len(clip)] += clip * (edge * 10 ** (gain / 20))[:, None]

    # 회전하는 구슬. 1.06초에 시작하는 바람에 1.79초 잠금쇠와 2.105초의 섬광을 맞춘다.
    layer(0, case, .18, 1.60, 5, .025, .17)
    layer(1, case, 4.595, 6.01, -3, .05, .14)
    layer(1, case, 2.095, 2.43, -12, .01, .14, .679)
    # 한 벌이 펼쳐지는 소리, 여섯 벌의 짧은 옷깃과 마지막 망토
    layer(2, cloth, 3.36, 4.38, 4, .08, .55)
    layer(3, cloth, .67, 1.04, -1, .035, .16)
    layer(4, cloth, 3.46, 3.98, 1, .04, .24)
    # 조각이 흩어지는 사각거림과 마지막 조각이 모이는 가벼운 울림
    layer(5, case, 8.26, 9.65, 16, .12, .32)
    layer(5, cloth, 3.26, 4.40, -3, .14, .48, .10)
    layer(6, case, 9.69, 11.05, 8, .08, .54)
    layer(6, case, .78, 1.54, 2, .11, .31)
    export('weave', slots.reshape(-1, 2))


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    score()
    effects()
