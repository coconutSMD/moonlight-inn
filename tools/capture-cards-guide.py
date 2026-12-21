# 카드 짝 맞추기 첫 플레이 설명서 캡처 세 장을 실제 게임에서 찍는다.
# 준비: 이 폴더를 http://localhost:8765 로 띄운 상태(미리보기 서버), Python playwright와 Chrome.
# 사용법: python -I tools/capture-cards-guide.py   → art/minigames/cards/guide/1-memorize·2-match·3-fail.png
#   그다음 python -I tools/prep-art.py --dev-minigame-guide art 로 게임용 사진을 만든다.
# Codex 테스트 계정으로 일반 등급 모험을 시작한다.
#   1) 외우는 시간  2) 한 짝을 맞추고 한 장을 뒤집은 순간  3) 기회 1개·시간 막대가 거의 빈 때 틀린 짝(빨강)
import runpy, shutil, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
open_game = runpy.run_path(str(Path(__file__).with_name("test-layout-ui.py")))["open_adventure_game"]
OUT = sys.argv[1] if len(sys.argv) > 1 else 'art/minigames/cards/guide'
BASE = 'http://127.0.0.1:8765/'
with sync_playwright() as p:
    chromium = shutil.which('chromium')
    b = p.chromium.launch(executable_path=chromium) if chromium else p.chromium.launch(channel='chrome')
    _, page = open_game(b, BASE, "cards", capture=True)
    play = page.locator('#layer .adv-play')
    page.wait_for_selector('.cards[data-phase="show"]')
    cards = page.get_by_role('group', name='카드 판').get_by_role('button')
    pairs_by_name = {}
    for index, label in enumerate(cards.evaluate_all("buttons => buttons.map(button => button.getAttribute('aria-label'))")):
        name = label.split(', ', 1)[1]
        pairs_by_name.setdefault(name, []).append(cards.nth(index))
    pairs = list(pairs_by_name.values())
    page.wait_for_timeout(1200)
    play.screenshot(path=OUT + '/1-memorize.png')
    # 2. 짝 맞추기: 한 짝은 맞춰서 금색, 한 장은 뒤집는 중
    page.wait_for_selector('.cards[data-phase="play"]', timeout=20000)
    page.wait_for_timeout(500)
    frame = play.bounding_box()
    for card in pairs[0]:
        box = card.bounding_box()
        print('2 marks', [round((box[k] - frame[k]) / frame[d] * 100, 1) for k,d in [('x','width'),('y','height')]],
              [round(box[d] / frame[d] * 100, 1) for d in ('width','height')])
    pairs[0][0].click(); page.wait_for_timeout(250); pairs[0][1].click(); page.wait_for_timeout(500)
    pairs[1][0].click(); page.wait_for_timeout(450)
    play.screenshot(path=OUT + '/2-match.png')
    # 3. 실패: 틀린 짝으로 기회를 1까지 줄이고, 시간 막대가 거의 비었을 때 틀린 짝(빨강)
    pairs[2][0].click(); page.wait_for_timeout(1000)          # 틀림 1 (pairs[1][0]과)
    pairs[3][0].click(); page.wait_for_timeout(200); pairs[4][0].click(); page.wait_for_timeout(1000)  # 틀림 2
    page.wait_for_selector('.adv-timer.danger', timeout=30000)
    # 마지막 두 장의 오답 표시가 끝나기 전에 캡처 전용 탭의 애니메이션을 멈춘다.
    pairs[5][0].click()
    page.wait_for_timeout(350)
    pairs[1][1].evaluate('''card => {
        card.click();
        setTimeout(() => { window.requestAnimationFrame = () => 0; }, 420);
    }''')
    page.wait_for_timeout(500)
    page.screenshot(clip=frame, path=OUT + '/3-fail.png')
    print('lives', page.locator('.adv-lives').get_attribute('aria-label'))
    b.close()
print('ok')
