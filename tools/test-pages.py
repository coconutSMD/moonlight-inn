"""Small, independent test site for the deployment rules. Run with python3 -I tools/test-pages.py."""
from contextlib import redirect_stdout
from importlib.util import module_from_spec, spec_from_file_location
from io import StringIO
from pathlib import Path
import json
import re
import tempfile
import unittest

spec = spec_from_file_location('pages', Path(__file__).with_name('pages.py'))
pages = module_from_spec(spec)
spec.loader.exec_module(pages)


class PagesTest(unittest.TestCase):
    def test_cloud_redirect_is_limited_to_stamped_world_urls(self):
        name = 'img/guests/ollu/front.webp'
        pins = {name: 'a4ee94ab150429ed'}
        src = ('const WORLD={"guest":"' + name + '?h=a4ee94ab","other":"img/b.webp?h=0"};\n'
               'function assetKey(url){url=url.replace(/^https/,"");return url;}\n'
               r'html.matchAll(/(?:https)?(?:img|fonts)\//g)')
        new = pages.cloud_html(src, pins)
        self.assertIn(pages.CLOUD_ORIGIN + pins[name] + '/' + name + '?h=a4ee94ab', new)
        self.assertIn('"other":"img/b.webp?h=0"', new)
        self.assertIn('url=url.replace(', new)
        self.assertIn('matchAll(/(?:https', new)
        for changed in (src.replace('a4ee94ab', '11111111'), src.replace(name, 'img/c.webp'),
                        src + '\nasset("' + name + '");', src.replace('matchAll', 'match')):
            with self.assertRaises(ValueError):
                pages.cloud_html(changed, pins)

    def test_jekyll_omits_only_cloud_images(self):
        path = 'img/guests/ollu/front.webp'
        url = pages.CLOUD_ORIGIN + 'a4ee94ab150429ed/' + path
        output = pages.branch_config(set(), {'img/guests/ollu/idle.webp'}, {path: url})
        self.assertIn('  - "dev/' + path + '"', output)
        self.assertIn('dev_cloud: {"' + path + '": "' + url + '"}', output)
        self.assertIn('dev_local: ["img/guests/ollu/idle.webp"]', output)

    def test_published_cloud_images_match_in_both_games(self):
        root = pages.ROOT
        pins = json.loads((root / 'tools/cloud-images.json').read_text(encoding='utf-8'))
        urls = {name: pages.CLOUD_ORIGIN + pin + '/' + name for name, pin in pins.items()}
        config = (root / '_config.yml').read_text(encoding='utf-8')
        self.assertEqual(json.loads(re.search(r'^dev_cloud: (.*)$', config, re.M)[1]), urls)
        expected = {url + '?h=' + pins[name][:8] for name, url in urls.items()}
        output, _, _, _ = pages.plan(root)
        for prefix in ('', 'dev/'):
            html = output[prefix + 'index.html'].decode('utf-8')
            linked = set(re.findall(re.escape(pages.CLOUD_ORIGIN) + r'[a-f0-9]{16}/img/[\w./-]+\.webp\?h=[a-f0-9]{8}', html))
            self.assertEqual(linked, expected)
            self.assertFalse({prefix + name for name in pins} & output.keys())

    def test_preview_cannot_write_into_checkout(self):
        with self.assertRaises(ValueError):
            pages.preview(pages.ROOT, pages.ROOT / 'dev/site')

    def test_battle_hashes_keep_e_and_exclude_dummies(self):
        spec = spec_from_file_location('make_public', Path(__file__).with_name('make-public.py'))
        public = module_from_spec(spec)
        spec.loader.exec_module(public)
        source = ('const ASSET_HASH={"img/battle/forest.webp":"1","img/battle/moongate.webp":"2",'
                  '"img/battle/enemies-e.webp":"3","img/battle/enemies-e.json":"4","img/battle/frozen-fx.webp":"5","audio/frost-rise.mp3":"6","img/shop/staff-dummy/a.webp":"7"};\n'
                  '/* DEV_ONLY_START */\nimg/battle/moongate.webp?h=2\n/* DEV_ONLY_END */\n')
        result = public.strip_dev_code(source)
        self.assertNotIn('staff-dummy', result)
        self.assertNotIn('?h=2', result)
        self.assertIn('"img/battle/moongate.webp":"2"', result)
        pages.render(result, {name: b'art' for name in (
            'img/battle/forest.webp', 'img/battle/moongate.webp', 'img/battle/enemies-e.webp',
            'img/battle/enemies-e.json', 'img/battle/frozen-fx.webp', 'audio/frost-rise.mp3')})

    def test_casino_is_public_and_costumes_are_held(self):
        spec = spec_from_file_location('make_public', Path(__file__).with_name('make-public.py'))
        public = module_from_spec(spec)
        spec.loader.exec_module(public)
        self.assertEqual(public.omit_asset(public.DEV / 'audio', ['casino', 'cards']), set())
        page = public.public_page()
        self.assertTrue('"audio/casino/track-1.mp3":"' in page)
        # 코스튬은 tools/public-costumes.json에 적힌 것만 나간다. 개발판에만 있는 그림은 주소도 남지 않는다.
        self.assertEqual(public.omit_asset(public.DEV / 'img', ['innkeeper', 'casino']), {'innkeeper'})
        self.assertTrue(public.held_art_ready())
        used = set(pages.re.findall(r'(img/innkeeper/[\w./-]+)\?h=', page))
        self.assertTrue(used and used <= public.HELD['art'].keys())
        self.assertFalse('PUBLIC_COSTUME' in page)
        broken = public.hold_costumes
        with self.assertRaises(SystemExit):
            broken('/* PUBLIC_COSTUME_START layers */\n')

    def test_boundaries(self):
        out = StringIO()
        with redirect_stdout(out):
            pages.check_size(899_999_999)
            self.assertEqual(out.getvalue(), '')
            pages.check_size(900_000_000)
            self.assertIn('::warning::', out.getvalue())
            pages.check_size(1_000_000_000)
            with self.assertRaises(ValueError):
                pages.check_size(1_000_000_001)

    def test_missing_references(self):
        with self.assertRaisesRegex(ValueError, 'img/missing.webp'):
            pages.render('img/missing.webp?h=a', {})
        with self.assertRaisesRegex(ValueError, 'img/missing.webp'):
            pages.render('const ASSET_HASH={"img/missing.webp":"a"};', {})

    def test_both_games(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'source'
            site = Path(temp) / 'site'
            for base in (root, root / 'dev'):
                for folder in (*pages.ASSETS, 'art', 'docs', 'tools', 'supabase'):
                    (base / folder).mkdir(parents=True)
                    (base / folder / 'extra').write_bytes(b'raw')
                for name in pages.FILES:
                    (base / name).write_text(base.name)
                (base / 'img/a.webp').write_bytes(b'same')
                (base / 'img/b.webp').write_bytes(b'abc' if base == root else b'xyz')
                (base / 'index.html').write_text(
                    'const ASSET_HASH={"img/a.webp":"1"}; img/a.webp?h=1 img/b.webp?h=2 '
                    + (pages.MARKER if base != root else ''))
            (root / 'dev/img/only.webp').write_bytes(b'dev')
            pages.stage(root, site)
            dev = (site / 'dev/index.html').read_text()
            self.assertIn('{"img/a.webp":"1"}; ../img/a.webp?h=1 img/b.webp?h=2', dev)
            self.assertIn('new Set(["img/b.webp","img/only.webp"])', dev)
            self.assertFalse((site / 'dev/img/a.webp').exists())
            self.assertEqual((site / 'img/b.webp').read_bytes(), b'abc')
            self.assertEqual((site / 'dev/img/b.webp').read_bytes(), b'xyz')
            self.assertEqual((site / 'dev/img/only.webp').read_bytes(), b'dev')
            for base in (site, site / 'dev'):
                self.assertFalse({'art', 'docs', 'tools', 'supabase'} & {p.name for p in base.iterdir()})
                self.assertEqual((base / 'version.json').read_text(), 'source' if base == site else 'dev')
            with self.assertRaises(FileExistsError):
                pages.stage(root, site)


if __name__ == '__main__':
    unittest.main()
