# 사용법: python -I tools/make-public.py          (개발판으로 공개판을 만든다)
#        python -I tools/make-public.py --check  (공개판이 지금 개발판과 같은지 검사만 한다)
#
# 공개판은 개발판 dev/index.html에서 판 이름과 제목을 바꾸고 개발판 전용 구간을 뺀다.
#   1. const EDITION='dev' → 'public'  (공개판 뉴스·버전, 건너뛰기 없음, 시각 고정 주소 없음, 개업 전 기록 새로 시작)
#   2. 화면 제목과 아이폰 홈 화면 이름의 '모량여관 개발판' → '모량여관'
# 게임 그림·글꼴·음원과 라이브러리를 모두 루트 img/, fonts/, audio/, lib/ 로 복사한다.
# 새 버전 표시 dev/version.json 과 그림 보관함 dev/sw.js 도 루트로 옮긴다. 먼저 tools/prep-assets.py 가 최신이어야 한다.
# 여관 주인의 코스튬은 tools/public-costumes.json에 적힌 공개판 v1.9.5의 것을 그대로 쓴다. 개발판 코스튬을 공개하기로 하면
# 이 파일을 지우고 다시 돌린다. 그러면 PUBLIC_COSTUME 표시만 빠지고 개발판의 코드와 그림이 나간다.
# 루트 manifest.webmanifest 와 아이콘은 공개판 것을 그대로 둔다.
import sys, re, hashlib, subprocess, shutil, filecmp, importlib.util, json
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
# 임시 직원과 쓰지 않는 농장 2레벨 그림은 제외한다. 확인한 손님 그림은 두 판에서 같은 Cloudflare 주소를 쓴다.
DEV_ONLY_NAMES = {'staff-dummy', 'farm-2'}
CLOUD_IMAGES = json.loads((ROOT / 'tools/cloud-images.json').read_text(encoding='utf-8'))

COSTUMES = ROOT / 'tools/public-costumes.json'
HELD = json.loads(COSTUMES.read_text(encoding='utf-8')) if COSTUMES.exists() else None
HELD_ART = 'img/innkeeper'
COSTUME_MARK = re.compile(r'(?:/\*|<!--) PUBLIC_COSTUME_(START|END) ([\w-]+) (?:\*/|-->)')


def omit_asset(folder, names):
    prefix = Path(folder).relative_to(DEV)
    return {name for name in names if name in DEV_ONLY_NAMES or (prefix / name).as_posix() in CLOUD_IMAGES
            or (HELD and (prefix / name).as_posix() == HELD_ART)}


def hold_costumes(html):
    """표시한 구역을 공개판 코스튬 코드로 바꾸고 그림 지문도 공개판 것으로 맞춘다."""
    kept, name, seen = [], None, []
    for line in html.splitlines(keepends=True):
        mark = COSTUME_MARK.fullmatch(line.strip())
        if mark:
            if (mark[1] == 'START') != (name is None) or (name and mark[2] != name):
                sys.exit(f'코스튬 구역의 시작과 끝을 확인하세요: {mark[2]}')
            name = mark[2] if mark[1] == 'START' else None
            if name:
                seen.append(name)
                if HELD and HELD['code'].get(name):
                    kept.append(HELD['code'][name] + '\n')
        elif not name or not HELD:
            kept.append(line)
    if name:
        sys.exit(f'코스튬 구역이 끝나지 않았어요: {name}')
    html = ''.join(kept)
    if not HELD:
        return html
    if sorted(seen) != sorted(HELD['code']):
        sys.exit('코스튬 구역과 tools/public-costumes.json의 이름이 달라요.')

    def stamp(match):
        if match[1] not in HELD['art']:
            sys.exit(f'공개판에 없는 코스튬 그림이에요: {match[1]}')
        return f"{match[1]}?h={HELD['art'][match[1]]}"
    return re.sub(r'(img/innkeeper/[\w./-]+)\?h=[0-9a-f]+', stamp, html)


def held_art_ready():
    if not HELD:
        return True
    files = {path.relative_to(ROOT).as_posix(): path for path in (ROOT / HELD_ART).rglob('*') if path.is_file()}
    return files.keys() == HELD['art'].keys() and all(
        hashlib.sha256(files[name].read_bytes()).hexdigest()[:8] == pin for name, pin in HELD['art'].items())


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
    html = hold_costumes(strip_dev_code((DEV / 'index.html').read_bytes().decode('utf-8')))
    spec = importlib.util.spec_from_file_location('pages', Path(__file__).with_name('pages.py'))
    pages = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pages)
    html = pages.cloud_html(html, CLOUD_IMAGES)
    for old, new in SWAPS:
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
    def held(file):
        return HELD and (Path(name) / file).as_posix().startswith(HELD_ART + '/')
    files = {file for file in folder_files(source, DEV_ONLY_NAMES)
             if (Path(name) / file).as_posix() not in CLOUD_IMAGES and not held(file)}
    installed = {file for file in folder_files(target) if not held(file)}
    return files == installed and all(filecmp.cmp(source / path, target / path, shallow=False) for path in files)


def check():
    page = ROOT / 'index.html'
    stale = []
    if not page.exists() or page.read_bytes().decode('utf-8') != public_page():
        stale.append('index.html')
    stale += [f'{name}/' for name in FOLDERS if not same_folder(name)]
    stale += [name for name in FILES if not (ROOT / name).exists() or (ROOT / name).read_bytes() != (DEV / name).read_bytes()]
    if not held_art_ready():
        stale.append(HELD_ART + '/')
    if stale:
        sys.exit('공개판이 개발판과 달라요: ' + ', '.join(stale) + ' → python -I tools/make-public.py')
    print('공개판이 개발판과 같아요.')


def build():
    # 코스튬 그림은 루트에만 남은 공개판 원본이다. 다르면 지우거나 덮어쓰기 전에 멈춘다.
    if not held_art_ready():
        sys.exit('공개판 코스튬 그림이 목록과 달라요: git checkout public-v1.9.5 -- ' + HELD_ART)
    (ROOT / 'index.html').write_bytes(public_page().encode('utf-8'))
    for name in FOLDERS:
        source, target = DEV / name, ROOT / name
        keep = ROOT / HELD_ART if HELD and HELD_ART.startswith(name + '/') else None
        for old in target.iterdir() if target.exists() else ():
            if old != keep:
                shutil.rmtree(old) if old.is_dir() else old.unlink()
        shutil.copytree(source, target, copy_function=shutil.copyfile, ignore=omit_asset, dirs_exist_ok=True)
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
