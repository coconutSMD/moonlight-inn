# 사용법: python -I tools/make-public.py          (개발판으로 공개판을 만든다)
#        python -I tools/make-public.py --check  (공개판이 지금 개발판과 같은지 검사만 한다)
#
# 공개판은 개발판 dev/index.html에서 판 이름과 제목을 바꾸고 개발판 전용 구간을 뺀다.
#   1. const EDITION='dev' → 'public'  (공개판 뉴스·버전, 건너뛰기 없음, 시각 고정 주소 없음, 개업 전 기록 새로 시작)
#   2. 화면 제목과 아이폰 홈 화면 이름의 '모량여관 개발판' → '모량여관'
# 공개 허용 그림·글꼴·음원을 루트 img/, fonts/, audio/, lib/ 로 옮긴다.
# 새 버전 표시 dev/version.json 과 그림 보관함 dev/sw.js 도 루트로 옮긴다. 먼저 tools/prep-assets.py 가 최신이어야 한다.
# 루트 manifest.webmanifest 와 아이콘은 공개판 것을 그대로 둔다.
import sys, shutil, filecmp, importlib.util, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEV = ROOT / 'dev'
SWAPS = [
    ("const EDITION='dev';", "const EDITION='public';"),
    ('<title>모량여관 개발판</title>', '<title>모량여관</title>'),
    ('<meta name="apple-mobile-web-app-title" content="모량여관 개발판">',
     '<meta name="apple-mobile-web-app-title" content="모량여관">'),
]
FOLDERS = ['img', 'fonts', 'audio', 'lib']
# sw.js: 지문 붙은 그림·글꼴만 보관하는 그림 보관함(서비스 워커). 게임 페이지와 version.json은 보관하지 않는다.
FILES = ['version.json', 'sw.js']
# 개발판에만 있는 손님과 그림. 공개판 1.3부터 모든 손님과 재료를 공개판에도 넣는다.
# 다시 개발판에만 두고 싶은 손님이나 그림이 생기면 여기에 적는다.
DEV_ONLY_GUESTS = tuple(guest + suffix for guest in ('sleepy-duck', 'dulian', 'hamtori', 'jweri')
                        for suffix in ('', '-2', '-3'))
# 공개판 1.5부터 여관 6레벨·상점 그림과 Phaser 엔진 및 라이선스를 함께 배포한다.
# 공개판 1.6부터 댄스 연습 설명서도 포함한다.
# 공개판 1.7부터 전투와 튜토리얼에 필요한 그림을 함께 배포한다.
# 덕철이·둘이안·햄토리·줴리의 여관 7레벨 해금과 그림은 개발판에만 둔다.
# 사천성 미니게임(설명서 사진)은 개발판에만 둔다.
DEV_ONLY_ART = {
    path for guest in DEV_ONLY_GUESTS
    for path in (Path('guests') / guest, Path(f'hot-spring/soak-{guest}.webp'),
                 Path(f'restaurant/dining/{guest}.webp'))
} | {Path('minigames/shisen'), Path('restaurant/order-tickets/boar-barbecue.webp')} | {
    Path(f'items/{item}.webp') for item in ('goblin-dagger', 'skeleton-bone-fragment', 'mana-stone-fragment',
                                           'venom-stinger', 'troll-hide', 'boar-meat', 'rusty-key')
}
DEV_ONLY_WORLD = ()
DEV_MARKERS = {
    '/* DEV_ONLY_START */': '/* DEV_ONLY_END */',
    '<!-- DEV_ONLY_START -->': '<!-- DEV_ONLY_END -->',
}


def strip_dev_code(html):
    kept = []
    end_marker = None
    for line in html.splitlines(keepends=True):
        marker = line.strip()
        if marker in DEV_MARKERS and not end_marker:
            end_marker = DEV_MARKERS[marker]
        elif marker == end_marker:
            end_marker = None
        elif marker in DEV_MARKERS or marker in DEV_MARKERS.values():
            sys.exit('개발판 전용 구간의 시작과 끝을 확인하세요.')
        elif not end_marker:
            kept.append(line)
    if end_marker:
        sys.exit('개발판 전용 구간이 끝나지 않았어요.')
    return ''.join(kept)


def exclude_dev_guest(match):
    world = json.loads(match[1])
    for guests in (world['guests'], world['hotSpring']['guests'], world['restaurant']['guests']):
        for guest in DEV_ONLY_GUESTS:
            guests.pop(guest, None)
    for key in DEV_ONLY_WORLD:
        world.pop(key, None)
    return 'const WORLD=' + json.dumps(world, ensure_ascii=False, separators=(',', ':')) + ';'


def exclude_dev_hash(match):
    hashes = json.loads(match[1])
    for key in list(hashes):
        path = Path(key[4:])
        if key.startswith('img/') and DEV_ONLY_ART.intersection((path, *path.parents)):
            del hashes[key]
    return 'const ASSET_HASH=' + json.dumps(hashes, ensure_ascii=False, separators=(',', ':')) + ';'


def assets_ready():
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('prep_assets', Path(__file__).with_name('prep-assets.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.main(['--check'])


def public_page():
    html = strip_dev_code((DEV / 'index.html').read_bytes().decode('utf-8'))
    html = re.sub(r'^const ASSET_HASH=(\{.*\});$', exclude_dev_hash, html, count=1, flags=re.M)
    html, count = re.subn(r'^const WORLD=(.*);$', exclude_dev_guest, html, flags=re.M)
    if count != 1:
        sys.exit('공개판에서 풍경 자료를 찾지 못했어요.')
    for old, new in SWAPS:
        if html.count(old) != 1:
            sys.exit(f'개발판에서 바꿀 곳을 찾지 못했어요: {old}')
        html = html.replace(old, new)
    head = html[:html.index('<body')]
    if '개발판' in head:
        sys.exit('공개판 머리말에 아직 "개발판"이 남아 있어요.')
    return html


def public_files(source, name):
    files = {path.relative_to(source) for path in source.rglob('*') if path.is_file()}
    if name == 'img':
        files = {path for path in files if not DEV_ONLY_ART.intersection((path, *path.parents))}
    return files


def same_folder(name):
    source, target = DEV / name, ROOT / name
    if name != 'audio' and (not source.is_dir() or not target.is_dir()):
        return False
    files = public_files(source, name)
    installed = {path.relative_to(target) for path in target.rglob('*') if path.is_file()}
    return files == installed and all(filecmp.cmp(source / path, target / path, shallow=False) for path in files)


def check():
    page = ROOT / 'index.html'
    stale = []
    if not page.exists() or page.read_bytes().decode('utf-8') != public_page():
        stale.append('index.html')
    stale += [f'{name}/' for name in FOLDERS if not same_folder(name)]
    stale += [name for name in FILES if not (ROOT / name).exists() or (ROOT / name).read_bytes() != (DEV / name).read_bytes()]
    if stale:
        sys.exit('공개판이 개발판과 달라요: ' + ', '.join(stale) + ' → python -I tools/make-public.py')
    print('공개판이 개발판과 같아요.')


def build():
    (ROOT / 'index.html').write_bytes(public_page().encode('utf-8'))
    for name in FOLDERS:
        source, target = DEV / name, ROOT / name
        if target.exists():
            shutil.rmtree(target)
        for path in public_files(source, name):
            destination = target / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / path, destination)
    for name in FILES:
        shutil.copyfile(DEV / name, ROOT / name)
    total = sum(f.stat().st_size for name in FOLDERS for f in (ROOT / name).rglob('*') if f.is_file())
    folders = ', '.join(name + '/' for name in FOLDERS if (ROOT / name).is_dir())
    print(f'공개판을 만들었어요: index.html, {folders} (자료 {round(total / 1024)} KB)')


if __name__ == '__main__':
    os_args = sys.argv[1:]
    if os_args == ['--check']:
        assets_ready()
        check()
    elif not os_args:
        assets_ready()
        build()
    else:
        sys.exit(__doc__ or '사용법: python -I tools/make-public.py [--check]')
