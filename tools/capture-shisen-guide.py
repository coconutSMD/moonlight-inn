# 사천성(개발판) 첫 플레이 설명서 캡처 세 장을 실제 게임에서 찍는다.
# 준비: 이 폴더를 http://localhost:8765 로 띄운 상태(미리보기 서버), Python playwright와 Chromium.
# 사용법: python -I tools/capture-shisen-guide.py   → art/minigames/shisen/guide/1-match·2-turns·3-clear.png
#   그다음 python -I tools/prep-art.py --dev-minigame-guide art 로 게임용 사진을 만든다.
# Claude 테스트 주소(?test=claude)의 빈 저장에 시험용 기록(여관 3레벨)을 넣고, 일반 등급 모험을 사천성이 나올 때까지 시작한다.
#   1) 같은 그림 두 장이 선으로 이어지는 순간  2) 판 바깥으로 두 번 꺾여 이어지는 순간  3) 몇 짝만 남고 시간 막대가 줄어든 때
# 설명서의 표시(marks) 위치는 찍을 때 계산해서 출력한다. MINIGAME_GUIDES.shisen에 옮겨 적는다.
import json, os, re, shutil, sys, time
from playwright.sync_api import sync_playwright

OUT = sys.argv[1] if len(sys.argv) > 1 else 'art/minigames/shisen/guide'
BASE = 'http://localhost:8765'
KEY = 'test:claude:dev:moonlight-inn-v1'
SRC = open('dev/index.html', encoding='utf-8').read()
# 페이지 안에서 판을 읽어 이을 짝을 찾는 데 게임의 길 찾기 함수를 그대로 쓴다.
PATH_JS = SRC[SRC.index('function shisenEmpty('):SRC.index('// 이을 수 있는 같은 그림 한 쌍')]
guests = ['dodoring', 'bami', 'haeba', 'puru', 'dor', 'namuna', 'jinuk', 'bosong']
seed = {'v': 1, 'heroes': {}, 'parties': [], 'season': 1, 'inn': 3, 'boardBuilt': True, 'innkeeper': '주인장', 'openingCue': '', 'dodoringLetter': 'read',
        'discovered': guests, 'gold': 5000, 't': 100000, 'lastSeen': int(time.time() * 1000),
        'minigameGuides': {'sweep': True, 'cards': True, 'dance': True, 'shisen': True},
        'keeper': {'lv': 40, 'exp': 0, 'hp': 80, 'hpAt': 100000, 'expScale': 2},
        'guestWorld': {'guestbookGuide': 'read', 'itemGuide': 'read', 'bagUnlocked': True, 'introduced': guests}}
MOVES = '''([src,turns])=>{eval(src);const t=[...document.querySelectorAll('.ss-tile')];
  const cols=new Set(t.map(e=>e.style.left)).size,rows=t.length/cols;
  const board=t.map(e=>e.disabled?null:e.getAttribute('aria-label'));const out=[];
  for(let i=0;i<board.length;i++)for(let j=i+1;j<board.length;j++)if(board[i]!=null&&board[i]===board[j]){
    const p=shisenPath(board,cols,rows,i,j);if(p)out.push({i,j,turns:p.length-2,dist:Math.abs(i%cols-j%cols)+Math.abs(Math.floor(i/cols)-Math.floor(j/cols)),outside:p.some(([x,y])=>x<0||y<0||x>=cols||y>=rows)});}
  return out;}'''


def pct(box, frame):
    return [round((box['x'] - frame['x']) / frame['width'] * 100, 1), round((box['y'] - frame['y']) / frame['height'] * 100, 1),
            round(box['width'] / frame['width'] * 100, 1), round(box['height'] / frame['height'] * 100, 1)]


def union(a, b, pad=0):
    x, y = min(a['x'], b['x']) - pad, min(a['y'], b['y']) - pad
    return {'x': x, 'y': y, 'width': max(a['x'] + a['width'], b['x'] + b['width']) + pad - x, 'height': max(a['y'] + a['height'], b['y'] + b['height']) + pad - y}


with sync_playwright() as p:
    chromium = os.environ.get('CHROMIUM') or shutil.which('chromium') or ('/opt/pw-browsers/chromium' if os.path.exists('/opt/pw-browsers/chromium') else None)
    b = p.chromium.launch(executable_path=chromium) if chromium else p.chromium.launch(channel='chrome')
    page = b.new_context(viewport={'width': 1280, 'height': int(os.environ.get('SHOT_H', 874))}, device_scale_factor=2, has_touch=True).new_page()
    page.goto(BASE + '/manifest.webmanifest')
    page.evaluate('([k,s]) => localStorage.setItem(k, s)', [KEY, json.dumps(seed, ensure_ascii=False)])
    page.goto(BASE + '/dev/?t=12:00&test=claude')
    page.wait_for_function('document.getElementById("loading").hidden', timeout=90000)
    if '테스트 · Claude' not in page.title():
        sys.exit('테스트 표시가 없어요: ' + page.title())
    page.wait_for_timeout(1500)
    for _ in range(12):
        btn = page.locator('#layer button:visible').filter(has_text=re.compile('확인|닫기|접기|다음|시작|받기'))
        if btn.count() == 0: break
        btn.first.click(); page.wait_for_timeout(400)
    page.click('[data-act="village-board"]', timeout=5000); page.wait_for_timeout(500)
    page.click('#layer [data-act="adventure"]'); page.wait_for_timeout(500)
    for _ in range(30):
        page.click('#layer .adv-grade[data-grade="일반"]'); page.wait_for_timeout(150)
        page.click('#layer .adv-go'); page.wait_for_timeout(300)
        page.click('#layer [data-act="adv-play"]'); page.wait_for_timeout(800)
        if page.locator('#layer .adv-field.shisen').count(): break
        page.click('#layer [data-act="adv-quit"]'); page.wait_for_timeout(300)
        page.click('#layer [data-act="adv-quit-yes"]'); page.wait_for_timeout(1800)
        page.click('#layer [data-act="adv-leave"]'); page.wait_for_timeout(400)
    else:
        sys.exit('사천성이 나오지 않았어요')
    page.wait_for_selector('.adv-field.shisen.ready', timeout=15000)
    page.wait_for_timeout(600)
    play = page.locator('#layer .adv-play')
    tiles = page.locator('.ss-tile')
    moves = lambda: page.evaluate(MOVES, [PATH_JS, 0])
    frame = play.bounding_box()

    # 큰 화면 캡처는 선이 사라지는 0.4초보다 오래 걸린다. 찍는 동안만 선과 두 패를 멈춰 둔다(게임 규칙은 그대로).
    def shot(m, path):
        page.evaluate("document.querySelectorAll('.ss-tile.gone').forEach(e => e.style.visibility = 'hidden')")
        tiles.nth(m['i']).tap(); page.wait_for_timeout(350)
        style = page.add_style_tag(content='.ss-line{opacity:1!important;animation:none!important}.ss-tile.gone{animation:none!important;filter:brightness(1.12)}')
        tiles.nth(m['j']).tap(); page.wait_for_timeout(60)
        play.screenshot(path=path)
        style.evaluate('el => el.remove()')
    # 1. 꺾이지 않거나 한 번 꺾여 이어지는 짝: 두 번째 패를 누른 직후(선과 두 패가 함께 보일 때)
    m = sorted(moves(), key=lambda m: (m['turns'] == 2, m['turns'] != 1, -m['dist']))[0]
    a, c = tiles.nth(m['i']).bounding_box(), tiles.nth(m['j']).bounding_box()
    shot(m, OUT + '/1-match.png')
    print('1 marks ring', pct(a, frame), pct(c, frame))
    page.wait_for_timeout(900)
    # 2. 판 바깥으로 두 번 꺾여 이어지는 짝(없으면 아무 짝이나 없애며 기다린다)
    for _ in range(12):
        ms = moves()
        two = [m for m in ms if m['turns'] == 2 and m['outside']]
        if two: break
        tiles.nth(ms[0]['i']).tap(); page.wait_for_timeout(80); tiles.nth(ms[0]['j']).tap(); page.wait_for_timeout(700)
    else:
        sys.exit('두 번 꺾이는 짝이 나오지 않았어요')
    m = two[0]
    a, c = tiles.nth(m['i']).bounding_box(), tiles.nth(m['j']).bounding_box()
    shot(m, OUT + '/2-turns.png')
    print('2 marks ring', pct(a, frame), pct(c, frame))
    page.wait_for_timeout(900)
    # 3. 세 짝만 남기고, 시간 막대가 절반 아래로 내려갔을 때
    while page.locator('.ss-tile:not(:disabled)').count() > 6:
        ms = moves()
        tiles.nth(ms[0]['i']).tap(); page.wait_for_timeout(60); tiles.nth(ms[0]['j']).tap(); page.wait_for_timeout(500)
    page.wait_for_function("+document.querySelector('.adv-timer i').style.getPropertyValue('--t') < 0.45", timeout=60000, polling=100)
    play.screenshot(path=OUT + '/3-clear.png')
    print('3 marks box timer', pct(page.locator('.adv-timer').bounding_box(), frame), 'left', pct(page.locator('[data-ss-left]').bounding_box(), frame))
    b.close()
print('ok')
