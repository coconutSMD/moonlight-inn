"""Build the GitHub Pages upload, without changing either game in the checkout."""
import argparse
import filecmp
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 1_000_000_000
FILES = ('index.html', 'manifest.webmanifest', 'version.json', 'sw.js',
         'icon.png', 'icon-192.png', 'icon-512.png', 'icon-maskable.png')
ASSETS = ('img', 'fonts', 'audio', 'lib')
# Only literal, stamped URLs. ASSET_HASH keys, logical IDs, and SVG fragment IDs stay untouched.
URL = re.compile(r'(?<![\w./-])((?:img|fonts|audio|lib)/[\w./-]+)\?[hv]=[\w.-]+')
MARKER = 'const DEV_LOCAL_ASSETS=null;'
CLOUD_ORIGIN = 'https://moonlight-inn-images-test.coconutsmd.workers.dev/'


def asset_files(base):
    files = {}
    for folder in ASSETS:
        directory = base / folder
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError(f'자료 폴더 확인 필요: {directory}')
        for path in directory.rglob('*'):
            if path.is_symlink():
                raise ValueError(f'링크는 배포할 수 없어요: {path}')
            if path.is_file() and not path.name.startswith('.'):
                files[path.relative_to(base).as_posix()] = path
    return files


def render(html, files, local=None):
    def stamp(match):
        key = match[1]
        if key not in files:
            raise ValueError(f'게임에서 참조한 파일이 없어요: {key}')
        prefix = '../' if local is not None and key not in local else ''
        return prefix + match[0]

    html = URL.sub(stamp, html)
    hashes = json.loads(re.search(r'const ASSET_HASH=(\{.*?\});', html)[1])
    missing = hashes.keys() - files.keys()
    if missing:
        raise ValueError(f'동적 자료가 없어요: {sorted(missing)[:5]}')
    if local is None:
        return html
    if html.count(MARKER) != 1:
        raise ValueError('개발판 자료 경로 표시를 확인하세요.')
    paths = json.dumps(sorted(local), separators=(',', ':'))
    return html.replace(MARKER, f'const DEV_LOCAL_ASSETS=new Set({paths});')


def cloud_html(html, pins):
    """Only redirect stamped WORLD assets. The source checkout still works offline."""
    world = re.search(r'^const WORLD=\{.+\};$', html, re.M)
    if not world or 'function assetKey(url){url=url.replace(' not in html or 'matchAll(/(?:https' not in html:
        raise ValueError('게임 그림 주소나 미리 읽기 형식이 바뀌었어요.')
    seen = set()

    def redirect(match):
        path, stamp = match.groups()
        if path not in pins:
            return match[0]
        if stamp != pins[path][:8]:
            raise ValueError(f'그림 지문이 달라요: {path}')
        seen.add(path)
        return f'"{CLOUD_ORIGIN}{pins[path]}/{path}?h={stamp}"'

    literal = re.compile(r'"(img/[\w./-]+\.webp)\?h=([0-9a-f]+)"')
    new = literal.sub(redirect, world[0])
    rest = html[:world.start()] + literal.sub('', world[0]) + html[world.end():]
    unsafe = (pins.keys() - seen) | (pins.keys() & set(re.findall(r'img/[\w./-]+\.webp', rest)))
    if unsafe:
        raise ValueError(f'그림 참조 위치 확인 필요: {sorted(unsafe)[:5]}')
    return html[:world.start()] + new + html[world.end():]


def cloud_pins(root, dev):
    pins = json.loads((root / 'tools/cloud-images.json').read_text(encoding='utf-8'))
    if not isinstance(pins, dict) or not pins.keys() <= dev.keys():
        raise ValueError('Cloudflare 목록에 있는 원본 파일을 확인하세요.')
    for name, pin in pins.items():
        if not re.fullmatch(r'img/(?:guests|restaurant/dining|hot-spring)/[\w./-]+\.webp', name):
            raise ValueError(f'손님 그림만 이전할 수 있어요: {name}')
        if hashlib.sha256(dev[name].read_bytes()).hexdigest()[:16] != pin:
            raise ValueError(f'업로드할 원본과 달라요: {name}')
    return pins


def check_cloud(root):
    """Opt-in network check. Normal builds and tests work offline."""
    from concurrent.futures import ThreadPoolExecutor
    from http.client import HTTPException
    from urllib.request import Request, urlopen

    dev = asset_files(root / 'dev')
    pins = cloud_pins(root, dev)

    def check_image(name):
        pin = pins[name]
        url = f'{CLOUD_ORIGIN}{pin}/{name}?h={pin[:8]}'
        request = Request(url, headers={'Origin': 'https://coconutsmd.github.io',
                                        'User-Agent': 'Moonlight-Inn asset verification'})
        source = dev[name].read_bytes()
        try:
            with urlopen(request, timeout=40) as response:
                if response.status != 200 or response.url != url or response.headers.get_content_type() != 'image/webp':
                    raise ValueError(f'그림 주소나 파일 형식을 확인하세요: {name}')
                if (response.headers.get('Access-Control-Allow-Origin') != '*' or
                        'immutable' not in response.headers.get('Cache-Control', '')):
                    raise ValueError(f'그림 접근과 캐시 설정을 확인하세요: {name}')
                if response.read(len(source) + 1) != source:
                    raise ValueError(f'Cloudflare 그림이 원본과 달라요: {name}')
        except (OSError, HTTPException) as exc:
            raise ValueError(f'Cloudflare 그림을 받을 수 없어요: {name} ({exc})') from exc
        return len(source)

    with ThreadPoolExecutor(max_workers=6) as pool:
        size = sum(pool.map(check_image, pins))
    print(f'Cloudflare 그림 {len(pins)}장, {size:,}바이트가 모두 원본과 같아요.')


def plan(root):
    public = asset_files(root)
    dev = asset_files(root / 'dev')
    shared = {k for k in public.keys() & dev.keys() if filecmp.cmp(public[k], dev[k], shallow=False)}
    local = dev.keys() - shared
    # During regeneration the public folder may still contain files from the previous build.
    pins = {}
    if (root / 'tools/cloud-images.json').is_file():
        pins = {k: v for k, v in cloud_pins(root, dev).items() if k in local}
    local -= pins.keys()
    output = {}
    for source, prefix, files, keep in ((root, '', public, None), (root / 'dev', 'dev/', dev, local)):
        for name in FILES:
            path = source / name
            if path.is_symlink() or not path.is_file():
                raise ValueError(f'게임 파일 확인 필요: {path}')
            if name == 'index.html':
                html = path.read_text(encoding='utf-8')
                if prefix and pins:
                    html = cloud_html(html, pins)
                html = render(html, files, keep)
                output[prefix + name] = html.encode('utf-8')
            else:
                output[prefix + name] = path
        for name in (files if keep is None else keep):
            output[prefix + name] = files[name]
    return output, shared, local, sum(dev[k].stat().st_size for k in shared)


def write_output(site, output):
    # Require a new directory so a stale or unrelated file can never be published.
    site.mkdir(parents=True)
    for name, data in output.items():
        dest = site / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, bytes):
            dest.write_bytes(data)
        else:
            shutil.copyfile(data, dest)


def stage(root, site):
    output, shared, _, saved = plan(root)
    write_output(site, output)
    return len(shared), saved


def branch_config(shared, local, cloud=None):
    # GitHub's branch publisher uses Jekyll. Exclude entire shared subtrees where possible.
    # Jekyll also treats each exclusion as a prefix, so keeper must not exclude keeper-hd.
    exclude = ['art', 'supabase', 'docs', 'tools', 'AGENTS.md', 'README.md', 'CLAUDE.md',
               'icon-source.webp', 'dev/index.html']
    parents = {str(p) for k in local for p in Path(k).parents}
    paths = set()
    for name in shared | set(cloud or {}):
        key = Path(name)
        while str(key.parent) not in parents and len(key.parts) > 1:
            key = key.parent
        paths.add(key.as_posix())
    for key in sorted(paths):
        if any(k.startswith(key) for k in local):
            key = key[:-1] + '[' + key[-1] + ']'
        exclude.append('dev/' + key)
    return ('# Generated by tools/pages.py --prepare. GitHub Pages branch publishing only.\n'
            'theme: null\nexclude:\n' + ''.join('  - ' + json.dumps(x) + '\n' for x in exclude)
            + 'dev_local: ' + json.dumps(sorted(local)) + '\n'
            + 'dev_cloud: ' + json.dumps(cloud or {}, sort_keys=True) + '\n')


def archive_size(output):
    dirs = {p for name in output for p in Path(name).parents}
    size = 512 * len(dirs)
    for name, data in output.items():
        length = len(data) if isinstance(data, bytes) else data.stat().st_size
        size += len(tarfile.TarInfo('./' + name).tobuf(tarfile.GNU_FORMAT)) + (length + 511) // 512 * 512
    return (size + 1024 + 10239) // 10240 * 10240


def preview(root, site):
    # No deployment, no change to the regular site or to Jekyll's branch settings.
    if site.resolve().is_relative_to(root.resolve()):
        raise ValueError('시험본은 저장소 밖의 새 폴더에 만드세요.')
    output, _, _, _ = plan(root)
    size = archive_size(output)
    check_size(size)
    write_output(site, output)
    print(f'손님 이미지 분리 시험본 예상 용량 {size/1e6:.2f} MB')


def prepare(root):
    # Check during the usual Windows game preparation too, without copying the site or requiring GNU tar.
    output, shared, local, _ = plan(root)
    size = archive_size(output)
    check_size(size)
    print(f'배포 예상 용량 {size/1e6:.2f} MB ({size/LIMIT:.1%})')
    # Share exactly the staged game's URLs with GitHub's Jekyll renderer.
    cloud = {path: CLOUD_ORIGIN + pin + '/' + path
             for pin, path in re.findall(re.escape(CLOUD_ORIGIN) + r'([a-f0-9]{16})/(img/[\w./-]+\.webp)\?h=',
                                         output['dev/index.html'].decode('utf-8'))}
    (root / '_config.yml').write_text(branch_config(shared, local, cloud), encoding='utf-8')


def check_size(size, limit=LIMIT):
    if size > limit:
        raise ValueError(f'배포 중단 — 사이트 용량 {size:,}바이트가 한도 {limit:,}바이트를 초과했어요.')
    if size * 10 >= limit * 9:
        print('::warning::배포 용량이 한도의 90% 이상이에요. 다음 업데이트 전에 여유 공간을 확인하세요.')


def build(root, site):
    count, saved = stage(root, site)
    # Measure the same uncompressed tar that upload-pages-artifact makes, headers included.
    with tempfile.TemporaryFile() as archive:
        subprocess.run(['tar', '--dereference', '--hard-dereference', '-C', str(site),
                        '-cf', '-', '--exclude=.[^/]*', '.'], stdout=archive, check=True)
        size = archive.tell()
    message = (f'공유 자료 {count:,}개로 {saved/1e6:.2f} MB 절약. '
               f'배포 묶음 {size/1e6:.2f} MB / {LIMIT/1e6:.0f} MB ({size/LIMIT:.1%}).')
    print(message, flush=True)
    if summary := os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(summary, 'a', encoding='utf-8') as out:
            print(message, file=out)
    check_size(size)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', nargs='?', type=Path, help='새 출력 폴더. 생략하면 용량만 검사')
    parser.add_argument('--prepare', action='store_true', help='게임 준비 중 용량을 검사하고 브랜치 게시 설정 갱신')
    parser.add_argument('--cloud-preview', '--inn8-preview', type=Path, metavar='DIR', help='Cloudflare 손님 그림을 연결한 별도 시험본')
    parser.add_argument('--check-cloud', action='store_true', help='Cloudflare에서 모든 손님 그림을 받아 원본과 비교')
    args = parser.parse_args()
    try:
        if args.check_cloud:
            if args.prepare or args.cloud_preview or args.output:
                parser.error('--check-cloud는 단독으로 사용하세요.')
            check_cloud(ROOT)
        elif args.cloud_preview and (args.prepare or args.output):
            parser.error('--cloud-preview는 단독으로 사용하세요.')
        elif args.cloud_preview:
            preview(ROOT, args.cloud_preview)
        elif args.prepare:
            prepare(ROOT)
        elif args.output:
            build(ROOT, args.output)
        else:
            with tempfile.TemporaryDirectory() as temp:
                build(ROOT, Path(temp) / 'site')
    except ValueError as exc:
        raise SystemExit(str(exc))
