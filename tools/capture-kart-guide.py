# 카트(개발판) 첫 플레이 설명서 캡처를 실제 게임에서 찍는다. 패드용 네 장과 컴퓨터용 네 장.
# 준비: 이 폴더를 http://localhost:8765 로 띄운 상태(미리보기 서버), Python playwright와 Chromium.
# 사용법: python -I tools/capture-kart-guide.py [pad 또는 key] [폴더]   → art/minigames/kart/guide/pad-1-steer.png … key-4-goal.png
#   그다음 python -I tools/prep-art.py --dev-minigame-guide art 로 게임용 사진을 만든다.
# Codex 테스트 계정으로 희귀 등급 모험을 시작하고 자동 운전으로 달린다.
#   1) 방향을 꺾는 순간  2) 드리프트로 게이지가 차는 중(각도 눈금이 떠 있다)  3) 부스터와 순간 부스터가 함께 켜진 순간  4) 두 바퀴째 결승문 앞
# 화면 시각을 직접 넘기며 찍어서 그래픽카드가 없는 느린 컴퓨터에서도 늘 같은 장면이 나온다.
# 설명서의 표시(marks) 위치는 찍을 때 계산해서 출력한다. MINIGAME_GUIDES.kart에 옮겨 적는다.
import os, runpy, shutil, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
ui = runpy.run_path(str(Path(__file__).with_name("test-layout-ui.py")))
args = sys.argv[1:]
WAYS = [args.pop(0)] if args and args[0] in ('pad', 'key') else ['pad', 'key']
OUT = Path(args[0] if args else 'art/minigames/kart/guide')
OUT.mkdir(parents=True, exist_ok=True)
RATIO = 864 / 579  # 설명서 사진 칸의 가로세로 비율

# 카트 한 판(__kart)을 꺼내 보고, __hold 뒤로는 화면 시각을 __step으로만 넘긴다. __skip이면 3D 그리기를 건너뛴다.
HOOK = """
    const raf = requestAnimationFrame.bind(window);
    let queue = [], clock = 0, game, view;
    window.requestAnimationFrame = f => window.__hold ? queue.push(f) : raf(t => {clock = t; window.__hold ? queue.push(f) : f(t);});
    window.__step = ms => {clock += ms; const now = queue; queue = []; for (const f of now) f(clock);};
    Object.defineProperty(window, 'createKartGame', {set(make) {game = make;}, get() {return game && (o => window.__kart = game(o));}});
    Object.defineProperty(window, 'createRaceView', {set(make) {view = make;}, get() {
        return view && ((...a) => {const v = view(...a), draw = v.draw; v.pin(1); v.draw = (...b) => {if (!window.__skip) draw(...b);}; return v;});
    }});
    window.__skip = true;
    localStorage.setItem('test:codex:dev:moonlight-inn-v1:guide-way', '%s');
"""
# 정한 때까지 달린다. 연기와 바큇자국이 남도록 마지막 1.5초는 그리면서 간다.
# both면 그 뒤로 두 부스터가 함께 켜지는 순간, goal이면 결승선 60m 앞까지 간다.
DRIVE = """([to, both, goal]) => {
    const race = __kart.state.race, end = race.track.length * race.laps - 60;
    const go = until => {while (!until()) {if (race.done) throw new Error('찍기 전에 완주함'); __step(1000 / 60);}};
    window.__skip = true;
    go(() => goal ? race.kart.prog > end - 80 : race.time >= to - 1.5);
    window.__skip = false;
    if (both) {  // 드리프트 버튼을 뗄 때부터는 부스터를 쓰지 않고 켜진 채로 둔다
        go(() => race.kart.drifting && race.kart.off > 0);
        __kart.robot(0);
        go(() => race.kart.minis && race.kart.slots);
        for (let i = 0; i < 6; i++) __step(1000 / 60);
    } else go(() => goal ? race.kart.prog > end : race.time >= to);
    return race.time;
}"""
GAUGE, LEAN, GOAL = ('box', '.kt-bar, .kt-ember'), ('box', '.kt-lean .kt-rim'), [('box', '.adv-progress, .adv-time>img, .adv-time>span')]
SHOTS = [  # 이름, 찍는 때(초, 결승 앞은 순서만), 두 부스터가 켜질 때까지, 눌린 모습으로 둘 버튼, 표시할 곳(패드), 표시할 곳(컴퓨터)
    ('1-steer', 3.5, False, ['right'], [('box', '.kt-wheel')], []),
    ('2-drift', 8.4, False, ['left', 'drift'], [('box', '.kt-left'), ('ring', '.kt-drift'), GAUGE, LEAN], [GAUGE, LEAN]),
    ('3-boost', 7.2, True, [], [('box', '.kt-boost'), ('ring', '.kt-quick')], [('box', '.kt-slots'), ('ring', '.kt-minis')]),
    ('4-goal', 99, False, [], GOAL, GOAL),
]


def capture(browser, way):
    class Stage(ui['SoftGpu']):
        def new_context(self, **options):
            ctx = super().new_context(**{**options, 'device_scale_factor': 1.5})
            ctx.add_init_script(HOOK % way)
            return ctx

    def mark(kind, selector):  # 고른 곳을 모두 감싸고 1%쯤 여유를 둔다
        frame, boxes = play.bounding_box(), [e.bounding_box() for e in page.locator(selector).all()]
        left, top = min(b['x'] for b in boxes), min(b['y'] for b in boxes)
        right, bottom = max(b['x'] + b['width'] for b in boxes), max(b['y'] + b['height'] for b in boxes)
        return [kind, round((left - frame['x']) / frame['width'] * 100 - .7, 1), round((top - frame['y']) / frame['height'] * 100 - 1, 1),
                round((right - left) / frame['width'] * 100 + 1.4, 1), round((bottom - top) / frame['height'] * 100 + 2, 1)]

    ctx, page = ui['open_adventure_game'](Stage(browser), 'http://127.0.0.1:8765/', 'kart', grade='희귀', capture=True)
    play = page.locator('#layer .adv-play')
    page.wait_for_function("() => window.__kart?.state.mode", timeout=60000, polling=100)
    box = play.bounding_box()
    height = round(850 + box['width'] / RATIO - box['height'])
    page.set_viewport_size({'width': 1280, 'height': height})
    page.evaluate("() => {window.__hold = true; __kart.skip(); __kart.robot(1);}")
    page.wait_for_timeout(300)
    for name, at, both, down, *marks in sorted(SHOTS, key=lambda s: s[1]):
        now = page.evaluate(DRIVE, [at, both, name == '4-goal'])
        page.evaluate("names => {for (const n of names) document.querySelector('.kt-pads .kt-' + n).classList.add('down');}", down)
        for ratio, extra in ((2, 1), (.16, 0)):  # 찍는 순간만 촘촘하게 그린다. 크기가 1px 바뀌면 장면이 새로 그려진다.
            page.evaluate('value => {window.__dpr = value}', ratio)
            page.set_viewport_size({'width': 1280, 'height': height + extra})
            page.wait_for_timeout(500)
            if ratio == 2:
                play.screenshot(path=OUT / f'{way}-{name}.png')
                spots = [mark(*spot) for spot in marks[way == 'key']]
        page.evaluate("() => {for (const e of document.querySelectorAll('.kt .down')) e.classList.remove('down'); __kart.robot(1);}")
        print(way, name, f'{now:.2f}초', 'marks:' + str(spots).replace(' ', ''), flush=True)
    ctx.close()


with sync_playwright() as p:
    chromium = os.environ.get('CHROMIUM') or shutil.which('chromium') or ('/opt/pw-browsers/chromium' if os.path.exists('/opt/pw-browsers/chromium') else None)
    b = p.chromium.launch(executable_path=chromium) if chromium else p.chromium.launch(channel='chrome')
    for way in WAYS:
        capture(b, way)
    b.close()
print('ok')
