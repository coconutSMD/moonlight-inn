# 사용법: python -I tools/make-public.py          (개발판으로 공개판을 만든다)
#        python -I tools/make-public.py --check  (공개판이 지금 개발판과 같은지 검사만 한다)
#
# 공개판은 개발판 dev/index.html을 그대로 복사하고 세 곳만 바꾼다.
#   1. const EDITION='dev' → 'public'  (공개판 뉴스·버전, 건너뛰기 없음, 시각 고정 주소 없음, 개업 전 기록 새로 시작)
#   2. 화면 제목과 아이폰 홈 화면 이름의 '모량여관 개발판' → '모량여관'
# 그림 dev/img/ 와 글꼴 dev/fonts/ 는 루트 img/, fonts/ 로 똑같이 옮긴다(루트에만 있던 파일은 지운다).
# 새 버전 표시 dev/version.json 도 루트로 옮긴다. 먼저 tools/prep-assets.py 가 최신이어야 한다.
# 루트 manifest.webmanifest 와 아이콘은 공개판 것을 그대로 둔다.
import sys, shutil, filecmp, importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEV = ROOT / 'dev'
SWAPS = [
    ("const EDITION='dev';", "const EDITION='public';"),
    ('<title>모량여관 개발판</title>', '<title>모량여관</title>'),
    ('<meta name="apple-mobile-web-app-title" content="모량여관 개발판">',
     '<meta name="apple-mobile-web-app-title" content="모량여관">'),
]
FOLDERS = ['img', 'fonts']
FILES = ['version.json']


def assets_ready():
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('prep_assets', Path(__file__).with_name('prep-assets.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.main(['--check'])


def public_page():
    html = (DEV / 'index.html').read_bytes().decode('utf-8')
    for old, new in SWAPS:
        if html.count(old) != 1:
            sys.exit(f'개발판에서 바꿀 곳을 찾지 못했어요: {old}')
        html = html.replace(old, new)
    head = html[:html.index('<body')]
    if '개발판' in head:
        sys.exit('공개판 머리말에 아직 "개발판"이 남아 있어요.')
    return html


def same_folder(a, b):
    if not b.is_dir():
        return False
    cmp = filecmp.dircmp(a, b)
    if cmp.left_only or cmp.right_only or cmp.diff_files or cmp.funny_files:
        return False
    # dircmp compares by size and time; compare the bytes for the files it calls equal.
    _, mismatch, errors = filecmp.cmpfiles(a, b, cmp.common_files, shallow=False)
    if mismatch or errors:
        return False
    return all(same_folder(a / d, b / d) for d in cmp.common_dirs)


def check():
    page = ROOT / 'index.html'
    stale = []
    if not page.exists() or page.read_bytes().decode('utf-8') != public_page():
        stale.append('index.html')
    stale += [f'{name}/' for name in FOLDERS if not same_folder(DEV / name, ROOT / name)]
    stale += [name for name in FILES if not (ROOT / name).exists() or (ROOT / name).read_bytes() != (DEV / name).read_bytes()]
    if stale:
        sys.exit('공개판이 개발판과 달라요: ' + ', '.join(stale) + ' → python -I tools/make-public.py')
    print('공개판이 개발판과 같아요.')


def build():
    (ROOT / 'index.html').write_bytes(public_page().encode('utf-8'))
    for name in FOLDERS:
        target = ROOT / name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(DEV / name, target)
    for name in FILES:
        shutil.copyfile(DEV / name, ROOT / name)
    total = sum(f.stat().st_size for name in FOLDERS for f in (ROOT / name).rglob('*') if f.is_file())
    print('공개판을 만들었어요: index.html, img/, fonts/ (그림·글꼴', round(total / 1024), 'KB)')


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
