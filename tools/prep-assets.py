# 사용법: python tools/prep-assets.py          (글꼴 줄이기 + 그림·글꼴 주소 지문 + 새 버전 표시)
#        python tools/prep-assets.py --check  (최신인지 검사만. fontTools 없이도 된다)
#
# 1. 글꼴: art/fonts/ 의 원본 글꼴에서 dev/index.html 에 실제로 나오는 글자만 남겨
#    dev/fonts/<이름>.woff2 로 만든다. 남긴 글자와 원본 지문은 art/fonts/subset.json 에 적는다.
#    글자가 새로 늘었거나 원본이 바뀌었을 때만 다시 만든다(fontTools, brotli 필요).
# 2. 지문: dev/index.html 안의 img/…, fonts/… 주소 뒤에 그 파일 내용의 지문 ?h=xxxxxxxx 를 붙인다.
#    양궁 장면 스크립트(lib/archery-….js)에도 붙인다. 바뀐 파일만 주소가 달라져 폰이 바로 새로 받고, 그대로인 파일은 캐시를 계속 쓴다.
#    실행 중에 주소를 만드는 그림(아이템·도감·안내 사진)은 ASSET_HASH 표에서 찾는다.
# 3. 새 버전 표시: 페이지 내용으로 BUILD 를 만들고 dev/version.json 에 같은 값을 쓴다.
#    켜 둔 앱이 돌아올 때 version.json 이 다르면 새로고침한다.
# prep-art.py 로 그림을 바꾼 뒤와 dev/index.html 을 고친 뒤에 다시 돌린다.
import sys, subprocess, re, json, hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEV = ROOT / 'dev'
PAGE = DEV / 'index.html'
FONT_SRC = ROOT / 'art' / 'fonts'
RECORD = FONT_SRC / 'subset.json'
FONT_KINDS = ('.ttf', '.otf', '.woff')
# Folders whose addresses the game builds while it runs.
DYNAMIC = ('img/items/', 'img/farm/', 'img/guestbook/catalog/', 'img/tutorial/', 'img/restaurant/order-tickets/', 'img/battle/', 'audio/')
ADDRESS = re.compile(r'(?<![\w./-])((?:img|fonts)/[\w./-]+?\.(?:webp|png|woff2|mp4)|img/staff-fx/clips\.json|img/staff-info/[\w-]+\.m4a|lib/(?:archery[\w.-]*?\.js|kart/[\w.-]+?\.(?:js|woff2|webp)))(?:\?[hv]=[\w.-]+)?')
BLOCK = re.compile(r'// ===== ASSET HASH START =====\n.*?// ===== ASSET HASH END =====', re.S)
CRLF, LF = chr(13) + chr(10), chr(10)
BUILD_LINE = re.compile(r"const BUILD='[0-9a-f]*';")


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def wanted_chars(html):
    chars = {c for c in html if c >= ' ' and c != '\x7f'} | {chr(c) for c in range(0x20, 0x7f)}
    return ''.join(sorted(chars))


def font_sources():
    return sorted(f for f in FONT_SRC.iterdir() if f.suffix in FONT_KINDS)


def font_record(text):
    return {'chars': text, 'sources': {src.name: fingerprint(src) for src in font_sources()}}


def fonts_current(html):
    if not RECORD.exists():
        return False
    saved = json.loads(RECORD.read_text(encoding='utf-8'))
    if not set(wanted_chars(html)) <= set(saved.get('chars', '')):
        return False
    if saved.get('sources') != font_record('')['sources']:
        return False
    return all((DEV / 'fonts' / (src.stem + '.woff2')).exists() for src in font_sources())


def build_fonts(html):
    from fontTools import subset  # only needed when the fonts are rebuilt
    text = wanted_chars(html)
    (DEV / 'fonts').mkdir(exist_ok=True)
    for src in font_sources():
        opt = subset.Options()
        opt.flavor = 'woff2'
        opt.layout_features = ['*']
        opt.notdef_outline = True
        opt.drop_tables += ['FFTM']
        font = subset.load_font(str(src), opt)
        sub = subset.Subsetter(opt)
        sub.populate(text=text)
        sub.subset(font)
        if src.name == 'GmarketSansTTFMedium.ttf':
            # Keep the original intact and give the web subset its own name under the OFL.
            names = {1: 'Inn Display Medium', 3: 'InnDisplay-Medium-' + fingerprint(src),
                     4: 'Inn Display Medium', 6: 'InnDisplay-Medium'}
            for record in font['name'].names:
                if record.nameID in names:
                    record.string = names[record.nameID].encode(record.getEncoding())
        out = DEV / 'fonts' / (src.stem + '.woff2')
        subset.save_font(font, str(out), opt)
        print(f'  {src.name} {round(src.stat().st_size / 1024)}KB → {out.name} {round(out.stat().st_size / 1024)}KB')
    RECORD.write_text(json.dumps(font_record(text), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for licence in FONT_SRC.glob('*.txt'):
        (DEV / 'fonts' / licence.name).write_bytes(licence.read_bytes())


def stamped(html):
    missing = set()

    def stamp(m):
        path = m.group(1)
        target = DEV / path
        if not target.is_file():
            missing.add(path)
            return m.group(0)
        return f'{path}?h={fingerprint(target)}'

    table = {}
    for folder in DYNAMIC:
        for f in sorted((DEV / folder).rglob('*')):
            if f.is_file():
                table[f.relative_to(DEV).as_posix()] = fingerprint(f)
    block = ('// ===== ASSET HASH START =====\n'
             '// tools/prep-assets.py 가 만든 값. 손으로 고치지 말고 도구를 다시 돌린다.\n'
             'const ASSET_HASH=' + json.dumps(table, ensure_ascii=False, separators=(',', ':')) + ';\n'
             "const BUILD='';\n"
             '// ===== ASSET HASH END =====')
    previous = BLOCK.search(html)
    if not previous:
        sys.exit('dev/index.html 에 ASSET HASH 표시가 없어요.')
    # Stamp live references only. Removed assets may still appear in the old generated table.
    html = ADDRESS.sub(stamp, html[:previous.start()]) + block + ADDRESS.sub(stamp, html[previous.end():])
    # The build id covers everything else in the page, including every fingerprint above.
    # A hosting change also needs a refresh even if the source images are identical.
    pins = json.loads((ROOT / 'tools/cloud-images.json').read_text(encoding='utf-8'))
    build = hashlib.sha256((html + json.dumps(pins, sort_keys=True)).encode('utf-8')).hexdigest()[:12]
    html = BUILD_LINE.sub(f"const BUILD='{build}';", html, count=1)
    return html, build, missing


def version_json(build):
    return json.dumps({'build': build}) + '\n'


def main(args):
    raw = PAGE.read_bytes().decode('utf-8')
    # Git may check the page out with Windows line ends; fingerprints and BUILD use plain ones.
    crlf = CRLF in raw
    html = raw.replace(CRLF, LF)
    if args == ['--check']:
        problems = []
        if not fonts_current(html):
            problems.append('글꼴')
        new, build, missing = stamped(html)
        if new != html:
            problems.append('주소 지문')
        version = DEV / 'version.json'
        if not version.exists() or version.read_text(encoding='utf-8').strip() != version_json(build).strip():
            problems.append('version.json')
        if missing:
            problems.append('없는 파일 ' + ', '.join(sorted(missing)))
        if problems:
            sys.exit('그림·글꼴 준비가 최신이 아니에요: ' + ', '.join(problems) + ' → python tools/prep-assets.py')
        print('그림·글꼴 준비가 최신이에요.')
        return
    if args:
        sys.exit('사용법: python tools/prep-assets.py [--check]')
    if not fonts_current(html):
        print('글꼴 줄이는 중')
        build_fonts(html)
    new, build, missing = stamped(html)
    if missing:
        sys.exit('주소에 적힌 파일이 없어요: ' + ', '.join(sorted(missing)))
    PAGE.write_bytes((new.replace(LF, CRLF) if crlf else new).encode('utf-8'))
    (DEV / 'version.json').write_text(version_json(build), encoding='utf-8')
    total = sum(f.stat().st_size for f in (DEV / 'fonts').glob('*.woff2'))
    print(f'지문을 붙였어요. BUILD {build}, 글꼴 합계 {round(total / 1024)}KB')
    subprocess.run([sys.executable, '-I', str(ROOT / 'tools' / 'pages.py'), '--prepare'], check=True)


if __name__ == '__main__':
    main(sys.argv[1:])
