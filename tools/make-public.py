# 사용법: python -I tools/make-public.py          (개발판으로 공개판을 만든다)
#        python -I tools/make-public.py --check  (공개판이 지금 개발판과 같은지 검사만 한다)
#
# 공개판은 개발판 dev/index.html에서 판 이름과 제목을 바꾸고 개발판 전용 구간을 뺀다.
#   1. const EDITION='dev' → 'public'  (공개판 뉴스·버전, 건너뛰기 없음, 시각 고정 주소 없음, 개업 전 기록 새로 시작)
#   2. 화면 제목과 아이폰 홈 화면 이름의 '모량여관 개발판' → '모량여관'
# 게임 그림·글꼴·음원과 라이브러리를 모두 루트 img/, fonts/, audio/, lib/ 로 복사한다.
# 새 버전 표시 dev/version.json 과 그림 보관함 dev/sw.js 도 루트로 옮긴다. 먼저 tools/prep-assets.py 가 최신이어야 한다.
# 루트 manifest.webmanifest 와 아이콘은 공개판 것을 그대로 둔다.
import sys, subprocess, shutil, filecmp, importlib.util, json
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
# 개발판에만 있는 폴더(임시 직원, 직원 이펙트, 직원 정보). 공개판에 넣을 때 이 줄에서 빼고 index.html의 개발판 전용 표시도 푼다.
DEV_FOLDERS = {'staff-dummy', 'staff-fx', 'staff-info'}
DEV_ONLY_NAMES = DEV_FOLDERS | {'icon-staff.webp', 'moon-orchard.webp', 'moongate.webp', 'enemies-e.webp', 'enemies-e.json', 'frozen-fx.webp', 'skill-icons-e.webp', 'frost-rise.mp3', 'e-dragon.mp4', 'dusk-eclipse.mp4', 'dusk-summon.webp', 'dusk-summon.mp4'}
# sw.js: 지문 붙은 그림·글꼴만 보관하는 그림 보관함(서비스 워커). 게임 페이지와 version.json은 보관하지 않는다.
FILES = ['version.json', 'sw.js']
# 손님과 모험, 미니게임, 요리 및 관련 그림은 두 판이 공유한다.
# 개발판 뉴스와 시험 도구만 아래 표식으로 구분한다.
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
            # 배포 검사에서 지문 표의 경로도 확인하므로 복사에서 빠지는 그림은 여기서도 제외한다.
            if marker.startswith('const ASSET_HASH='):
                hashes = json.loads(marker.split('=', 1)[1].removesuffix(';'))
                shared = {key: value for key, value in hashes.items()
                          if not DEV_ONLY_NAMES.intersection(Path(key).parts)}
                if len(shared) != len(hashes):
                    line = 'const ASSET_HASH=' + json.dumps(shared, ensure_ascii=False, separators=(',', ':')) + ';\n'
            kept.append(line)
    if end_marker:
        sys.exit('개발판 전용 구간이 끝나지 않았어요.')
    return ''.join(kept)


def assets_ready():
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('prep_assets', Path(__file__).with_name('prep-assets.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.main(['--check'])


def public_page():
    html = strip_dev_code((DEV / 'index.html').read_bytes().decode('utf-8'))
    swaps = SWAPS.copy()
    # 공개판 1.9.2의 기사만 덧붙이는 배포다. 개발판 1.1~1.4의 저장 처리와
    # 연속 전투·시전 연출을 분리할 때 바뀐 줄까지 공개판 원문으로 유지한다.
    if "const PUBLIC_VERSION='1.9.2',DEV_VERSION='1.4';" in html:
        action = '        const action=enemy?battleMonsterTurn(b):battleUse(btGame());'
        wait = '        let wait=1000;\n'
        swaps.extend([
            ("DEV_VERSION='1.4'", "DEV_VERSION='1.0'"),
            ('if(PUBLIC)delete s.staffTrial;', 'if(PUBLIC||s.staffTrial!==true)delete s.staffTrial;'),
            ("get busy(){\n      return !!this.current||this.b.phase!=='player';\n    }",
             "get busy(){return !!this.current||this.b.phase!=='player';}"),
            (wait, ''), (action, wait + action),
        ])
    for old, new in swaps:
        if html.count(old) != 1:
            sys.exit(f'개발판에서 바꿀 곳을 찾지 못했어요: {old}')
        html = html.replace(old, new)
    head = html[:html.index('<body')]
    if '개발판' in head:
        sys.exit('공개판 머리말에 아직 "개발판"이 남아 있어요.')
    return html


def folder_files(source, exclude=frozenset()):
    return {path.relative_to(source) for path in source.rglob('*')
            if path.is_file() and not exclude.intersection(path.relative_to(source).parts)}


def same_folder(name):
    source, target = DEV / name, ROOT / name
    if not source.is_dir() or not target.is_dir():
        return False
    files = folder_files(source, DEV_ONLY_NAMES)
    installed = folder_files(target)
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
        shutil.copytree(source, target, copy_function=shutil.copyfile, ignore=shutil.ignore_patterns(*DEV_ONLY_NAMES))
    for name in FILES:
        shutil.copyfile(DEV / name, ROOT / name)
    total = sum(f.stat().st_size for name in FOLDERS for f in (ROOT / name).rglob('*') if f.is_file())
    folders = ', '.join(name + '/' for name in FOLDERS if (ROOT / name).is_dir())
    print(f'공개판을 만들었어요: index.html, {folders} (자료 {round(total / 1024)} KB)')
    subprocess.run([sys.executable, '-I', str(ROOT / 'tools' / 'pages.py'), '--prepare'], check=True)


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
