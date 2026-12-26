# 도박꾼의 그릇 찾기(개발판) 첫 플레이 설명서 캡처 세 장을 실제 게임에서 찍는다.
# 준비: 이 폴더를 http://localhost:8765 로 띄운 상태(미리보기 서버), Python playwright와 Chromium.
# 사용법: python -I tools/capture-bowls-guide.py   → art/minigames/bowls/guide/1-hide·2-shuffle·3-pick.png
#   그다음 python -I tools/prep-art.py --dev-minigame-guide art 로 게임용 사진을 만든다.
# Codex 테스트 계정으로 도박꾼의 첫 판을 시작한다.
#   1) 그릇이 들려 손님이 보일 때  2) 그릇들이 섞이는 도중  3) 그릇을 고를 차례
# 설명서의 표시(marks) 위치는 찍을 때 계산해서 출력한다. MINIGAME_GUIDES.bowls에 옮겨 적는다.
import os, runpy, shutil, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
open_gambler = runpy.run_path(str(Path(__file__).with_name("test-layout-ui.py")))["open_gambler"]
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'art/minigames/bowls/guide')
OUT.mkdir(parents=True, exist_ok=True)
# 큰 화면 캡처는 한 장에 1초 가까이 걸린다. 찍는 동안만 놀이의 장면 요청을 붙잡아 멈춰 둔다(게임 규칙은 그대로).
HOLD = """() => {
  const real = window.requestAnimationFrame, held = [];
  window.requestAnimationFrame = f => window.__hold ? (held.push(f), 0) : real.call(window, f);
  window.__release = () => { window.__hold = false; held.splice(0).forEach(f => real.call(window, f)); };
}"""
# 정해진 순간에 멈춘다. ready가 참이 되는 장면에서 더 진행하지 않는다.
STOP = """ready => new Promise(done => {
  const test = eval(ready);
  const look = setInterval(() => { if (test()) { window.__hold = true; clearInterval(look); setTimeout(done, 350); } }, 5);
})"""


def pct(box, frame, grow=0):
    return [round((box['x'] - grow - frame['x']) / frame['width'] * 100, 1), round((box['y'] - grow - frame['y']) / frame['height'] * 100, 1),
            round((box['width'] + 2 * grow) / frame['width'] * 100, 1), round((box['height'] + 2 * grow) / frame['height'] * 100, 1)]


with sync_playwright() as p:
    chromium = os.environ.get('CHROMIUM') or shutil.which('chromium') or ('/opt/pw-browsers/chromium' if os.path.exists('/opt/pw-browsers/chromium') else None)
    b = p.chromium.launch(executable_path=chromium) if chromium else p.chromium.launch(channel='chrome')
    _, page, _ = open_gambler(b, 'http://127.0.0.1:8765/', capture=True)
    page.evaluate(HOLD)
    page.locator('[data-act="gambler-start"]').tap()
    play = page.locator('#layer .adv-play')
    frame = play.bounding_box()
    box = lambda sel: page.locator(sel).bounding_box()

    page.evaluate(STOP, "() => document.querySelector('.bw-guest.on')")
    play.screenshot(path=OUT / '1-hide.png')
    guest = box('.bw-guest')
    print('1 marks ring', pct(guest, frame, 6))
    page.evaluate('__release()')

    # 섞는 도중: 컵 네 개 이상이 자리를 많이 벗어난 순간
    page.evaluate("window.__home = [...document.querySelectorAll('.bw-bowl')].map(b => b.getBoundingClientRect()).map(r => [r.x, r.y])")
    page.evaluate(STOP, "() => document.querySelector('.bowls').dataset.phase === 'shuffle' && [...document.querySelectorAll('.bw-bowl')].map(b => b.getBoundingClientRect()).filter(r => window.__home.every(([x, y]) => Math.hypot(r.x - x, r.y - y) > r.width * .35)).length >= 4")
    play.screenshot(path=OUT / '2-shuffle.png')
    page.evaluate('__release()')

    page.evaluate(STOP, "() => document.querySelector('.bowls').dataset.phase === 'pick' && +document.querySelector('.adv-timer i').style.getPropertyValue('--t') < .8")
    play.screenshot(path=OUT / '3-pick.png')
    print('2·3 marks box time', pct(box('.adv-time'), frame))
    b.close()
print('ok')
