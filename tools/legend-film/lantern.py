"""직원 뽑기 공통 현악곡과 장면별 효과음. 원음은 art/staff-info/lantern-source에 보관한다.
python tools/legend-film/lantern.py → art/staff-info/lantern_{score,sfx}.m4a
"""
from pathlib import Path
import subprocess
import numpy as np

OUT = Path(__file__).resolve().parents[2] / 'art/staff-info'
SR = 48000


def frames(seconds):
    return round(SR * seconds)


def source(name):
    path = OUT / 'lantern-source' / f'{name}.flac'
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
                                   '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'])
    return np.frombuffer(raw, '<f4').reshape(-1, 2)


def export(name, audio):
    if not np.isfinite(audio).all() or np.abs(audio).max() > .85:
        raise ValueError(f'lantern_{name} 음량 확인 필요')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2',
                    '-i', 'pipe:0', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart',
                    str(OUT / f'lantern_{name}.m4a')], input=audio.astype('<f4').tobytes(), check=True)


def join(a, b, seconds):
    n = frames(seconds)
    phase = np.linspace(0, np.pi / 2, n)[:, None]
    return np.vstack((a[:-n], a[-n:] * np.cos(phase) + b[:n] * np.sin(phase), b[n:]))


def score():
    strings = source('night')
    # 낮은 레를 남기고 첫 활의 부풀어 오르는 부분을 점등 직후로 당긴다.
    # 전용 곡이 없는 긴 장면은 두 악구 사이 여린 현의 잔향을 늘려 착지까지 이어 준다.
    first = join(strings[:frames(1.8)], strings[frames(3.8):frames(13.25)], 1)
    breath = strings[frames(11.35):frames(13.25)][::-1]
    music = join(join(first, breath, .4), strings[frames(11.35):], .4)[:frames(19)]
    t = np.arange(len(music)) / SR
    gain_db = np.interp(t, [0, 1.4, 3.4, 4.45, 5.4, 8.7, 12.8, 14, 15.8, 17.4, 19],
                        [10, 10, 8, 4, 1, 1, 3, 1, -3, 0, 1])
    music *= (10 ** (gain_db / 20) * np.clip((19 - t) / .65, 0, 1))[:, None]
    export('score', music)


def effects():
    room = source('room')
    # staffShowCues 순서로 1.5초씩. 각 소리의 끝을 무음으로 두어 다음 장면과 분리한다.
    slots = np.zeros((10, frames(1.5), 2))

    def layer(slot, start, end, gain_db, fade, attack=.008, delay=0, reverse=False, speed=1):
        clip = room[frames(start):frames(end)]
        if speed != 1:
            # 짧은 나무 소리는 높게, 등불이 터질 때의 울림은 낮게 분리한다.
            x = np.arange(len(clip))
            positions = np.arange(0, len(x), speed)
            clip = np.column_stack([np.interp(positions, x, ch) for ch in clip.T])
        if reverse:
            clip = clip[::-1]
        t = np.arange(len(clip)) / SR
        envelope = np.clip(np.minimum(t / attack, t[::-1] / fade), 0, 1)
        offset = frames(delay)
        slots[slot, offset:offset + len(clip)] += clip * (envelope * 10 ** (gain_db / 20))[:, None]

    # 밤바람과 종이가 스치는 소리
    layer(0, .21, 1.57, 5, .29, attack=.2)
    layer(1, 1.57, 2.83, 7, .18, attack=.06)
    # 점화, 불꽃이 커지며 색이 바뀌는 두 순간
    layer(2, 4.51, 5.74, 4, .39)
    layer(2, 2.86, 3.39, -3, .12, delay=.09)
    layer(3, 5.31, 6.37, 15, .28, attack=.07)
    layer(3, .76, 1.49, 7, .25, attack=.22, reverse=True)
    layer(4, 4.55, 5.42, 3, .32, attack=.08, speed=.78)
    layer(4, 7.73, 8.26, -1, .18)
    # 빛이 모이는 소리는 폭발 0.61초 전에 시작한다. 첫 노크 전에 저음을 거둔다.
    layer(5, 7.77, 8.39, 3, .034, attack=.09)
    layer(6, 8.99, 9.4, -2, .41, speed=.75)
    layer(6, 4.54, 5.51, 7, .61)
    # 전용 장면이 없는 등급의 노크, 문이 열리며 들어오는 바람, 착지
    layer(7, 10.49, 10.91, -4, .16, attack=.002, speed=1.64)
    layer(8, 5.18, 6.23, 13, .25, attack=.12, speed=.81)
    layer(8, .16, 1.56, 12, .45, attack=.21, reverse=True)
    layer(9, 13.48, 14.67, -4, .39)
    layer(9, 4.55, 5.91, 3, .68)
    export('sfx', slots.reshape(-1, 2))


if __name__ == '__main__':
    score()
    effects()
