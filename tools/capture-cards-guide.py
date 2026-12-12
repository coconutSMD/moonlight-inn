# 카드 짝 맞추기 첫 플레이 설명서 캡처 세 장을 실제 게임에서 찍는다.
# 준비: 이 폴더를 http://localhost:8765 로 띄운 상태(미리보기 서버), Python playwright와 Chrome.
# 사용법: python -I tools/capture-cards-guide.py   → art/minigames/cards/guide/1-memorize·2-match·3-fail.png
#   그다음 python -I tools/prep-art.py --dev-minigame-guide art 로 게임용 사진을 만든다.
# 빈 브라우저 프로필에 시험용 저장을 넣고(여관 3레벨, 손님 13명 만남) 일반 등급 모험을 카드 게임이 나올 때까지 시작한다.
#   1) 외우는 시간  2) 한 짝을 맞추고 한 장을 뒤집은 순간  3) 기회 1개·시간 막대가 거의 빈 때 틀린 짝(빨강)
import json, re, sys, time
from playwright.sync_api import sync_playwright

OUT = sys.argv[1] if len(sys.argv) > 1 else 'art/minigames/cards/guide'
BASE = 'http://localhost:8765'
guests = ['dodoring', 'bami', 'haeba', 'puru', 'dor', 'namuna', 'jinuk', 'bosong', 'yeoul', 'beoseo', 'danhong', 'chamusae', 'soongi']
seed = {'v': 1, 'heroes': {}, 'parties': [], 'season': 1, 'inn': 3, 'boardBuilt': True, 'innkeeper': '주인장', 'openingCue': '',
        'discovered': guests, 'gold': 5000, 't': 100000, 'lastSeen': int(time.time() * 1000), 'minigameGuides': {'sweep': True, 'cards': True},
        'keeper': {'lv': 20, 'exp': 0, 'hp': 40, 'hpAt': 100000, 'expScale': 2},
        'guestWorld': {'guestbookGuide': 'read', 'itemGuide': 'read', 'introduced': guests}}

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    page = b.new_context(viewport={'width': 1280, 'height': 800}, device_scale_factor=2).new_page()
    page.goto(BASE + '/manifest.webmanifest')
    page.evaluate('s => localStorage.setItem("moonlight-inn-v1", s)', json.dumps(seed, ensure_ascii=False))
    page.goto(BASE + '/dev/?t=12:00')
    page.wait_for_function('document.getElementById("loading").hidden', timeout=60000)
    page.wait_for_timeout(1500)
    for _ in range(12):
        btn = page.locator('#layer button:visible').filter(has_text=re.compile('확인|닫기|접기|다음|시작'))
        if btn.count() == 0: break
        btn.first.click(); page.wait_for_timeout(400)
    page.click('[data-act="village-board"]', timeout=5000); page.wait_for_timeout(500)
    page.click('#layer [data-act="adventure"]'); page.wait_for_timeout(500)
    for _ in range(10):
        page.click('#layer .adv-go'); page.wait_for_timeout(400)
        page.click('#layer [data-act="adv-play"]'); page.wait_for_timeout(900)
        if page.locator('#layer .adv-field.cards').count(): break
        page.click('#layer [data-act="adv-quit"]'); page.wait_for_timeout(300)
        page.click('#layer [data-act="adv-quit-yes"]'); page.wait_for_timeout(2000)
        page.click('#layer [data-act="adv-leave"]'); page.wait_for_timeout(500)
    else:
        sys.exit('카드 게임이 나오지 않았어요')
    play = page.locator('#layer .adv-play')
    # 1. 외우는 시간: 모든 카드가 앞면, '외워요! n초'
    page.wait_for_function('document.querySelector("[data-cd-msg]").textContent.includes("외워요")')
    page.wait_for_timeout(1200)
    play.screenshot(path=OUT + '/1-memorize.png')
    # 2. 짝 맞추기: 한 짝은 맞춰서 금색, 한 장은 뒤집는 중
    page.wait_for_function('document.querySelector("[data-cd-msg]").textContent.includes("찾아요")', timeout=20000)
    page.wait_for_timeout(500)
    start = time.time()
    # 카드 판은 Phaser 캔버스라 카드 요소가 없다. 판이 data-cards에 적어 둔 [이름, 중심 x, y](CSS 픽셀)로 누른다.
    cards = json.loads(page.get_attribute('.cd-stage', 'data-cards'))
    stage = page.locator('.cd-stage').bounding_box()
    by = {}
    for i, (n, _, _) in enumerate(cards): by.setdefault(n, []).append(i)
    pairs = list(by.values())
    class card:
        def __init__(self, i): self.i = i
        def click(self): page.mouse.click(stage['x'] + cards[self.i][1], stage['y'] + cards[self.i][2])
    card(pairs[0][0]).click(); page.wait_for_timeout(250); card(pairs[0][1]).click(); page.wait_for_timeout(500)
    card(pairs[1][0]).click(); page.wait_for_timeout(450)
    play.screenshot(path=OUT + '/2-match.png')
    # 3. 실패: 틀린 짝으로 기회를 1까지 줄이고, 시간 막대가 거의 비었을 때 틀린 짝(빨강)
    card(pairs[2][0]).click(); page.wait_for_timeout(1000)          # 틀림 1 (pairs[1][0]과)
    card(pairs[3][0]).click(); page.wait_for_timeout(200); card(pairs[4][0]).click(); page.wait_for_timeout(1000)  # 틀림 2
    rest = 60 * 0.82 - (time.time() - start)
    if rest > 0: page.wait_for_timeout(int(rest * 1000))
    card(pairs[5][0]).click(); page.wait_for_timeout(200); card(pairs[1][1]).click(); page.wait_for_timeout(380)
    play.screenshot(path=OUT + '/3-fail.png')
    print('lives', page.locator('[data-cd-lives]').get_attribute('aria-label'))
    b.close()
print('ok')
