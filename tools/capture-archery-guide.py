# 양궁 첫 플레이 설명서 캡처 세 장을 실제 게임에서 찍는다.
# 준비: 이 폴더를 http://localhost:8765 로 띄운 상태(미리보기 서버), Python playwright와 Chromium.
# 사용법: python -I tools/capture-archery-guide.py   → art/minigames/archery/guide/1-aim·2-wind·3-score.png
#   그다음 python -I tools/prep-art.py --dev-minigame-guide art 로 게임용 사진을 만든다.
# Codex 테스트 계정으로 희귀 등급 모험을 시작한다.
#   1) 손잡이를 밀어 조준점을 옮기는 중  2) 바람을 거슬러 조준한 순간  3) 화살이 꽂혀 점수가 나온 순간
# 고화질 장면으로 찍는다. 조준하는 동안은 낮은 해상도로 돌리고, 찍는 순간만 해상도를 올린다(그래픽카드가 없어도 된다).
# 설명서의 표시(marks) 위치는 찍을 때 계산해서 출력한다. MINIGAME_GUIDES.archery에 옮겨 적는다.
import os, runpy, shutil, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
ui = runpy.run_path(str(Path(__file__).with_name("test-layout-ui.py")))
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'art/minigames/archery/guide')
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    chromium = os.environ.get('CHROMIUM') or shutil.which('chromium') or ('/opt/pw-browsers/chromium' if os.path.exists('/opt/pw-browsers/chromium') else None)
    b = p.chromium.launch(executable_path=chromium) if chromium else p.chromium.launch(channel='chrome')
    ctx, page = ui['open_adventure_game'](ui['SoftGpu'](b), 'http://127.0.0.1:8765/', 'archery', grade='희귀', capture=True)
    play = page.locator('#layer .adv-play')
    frame = play.bounding_box()

    def mark(selector):
        box = page.locator(selector).bounding_box()
        return [round((box['x'] - frame['x']) / frame['width'] * 100, 1), round((box['y'] - frame['y']) / frame['height'] * 100, 1),
                round(box['width'] / frame['width'] * 100, 1), round(box['height'] / frame['height'] * 100, 1)]

    def shot(name):
        for ratio, height in ((2, 849), (.16, 850)):
            page.evaluate('value => {window.__dpr = value}', ratio)
            page.set_viewport_size({'width': 1280, 'height': height})
            if ratio == 2:
                page.wait_for_timeout(500)
                play.screenshot(path=OUT / name)

    page.wait_for_selector('.archery[data-phase=draw]', timeout=20000)
    page.wait_for_timeout(1200)
    page.locator('.archery').tap(position={'x': 400, 'y': 120})
    page.wait_for_selector('.archery[data-phase=aim]', timeout=20000)
    ui['aim_archery'](page, -.62, .3)
    stick = page.locator('.ar-stick').bounding_box()
    page.mouse.move(stick['x'] + stick['width'] / 2, stick['y'] + stick['height'] / 2)
    page.mouse.down()
    page.mouse.move(stick['x'] + stick['width'] * .68, stick['y'] + stick['height'] * .4)
    shot('1-aim.png')
    page.mouse.up()
    print('1', 'stick', mark('.ar-stick'), 'sight', mark('.ar-sight'))
    ui['aim_archery'](page)
    shot('2-wind.png')
    print('2', 'wind', mark('.ar-wind'), 'fire', mark('.ar-fire'))
    page.keyboard.press('Space')
    page.wait_for_selector('.archery[data-phase=show]')
    page.wait_for_timeout(350)
    shot('3-score.png')
    print('3', 'score', mark('.adv-round'), 'time', mark('.adv-time'))
    assert page.locator('.archery.hd').count(), '중간에 도트 장면으로 바뀌었어요. 다시 찍으세요.'
    b.close()
print('ok')
