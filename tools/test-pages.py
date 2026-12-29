"""Small, independent test site for the deployment rules. Run with python3 -I tools/test-pages.py."""
from contextlib import redirect_stdout
from importlib.util import module_from_spec, spec_from_file_location
from io import StringIO
from pathlib import Path
import tempfile
import unittest

spec = spec_from_file_location('pages', Path(__file__).with_name('pages.py'))
pages = module_from_spec(spec)
spec.loader.exec_module(pages)


class PagesTest(unittest.TestCase):
    def test_dev_battle_assets_stay_out_of_public_hashes(self):
        spec = spec_from_file_location('make_public', Path(__file__).with_name('make-public.py'))
        public = module_from_spec(spec)
        spec.loader.exec_module(public)
        source = ('const ASSET_HASH={"img/battle/forest.webp":"1","img/battle/moongate.webp":"2",'
                  '"img/battle/enemies-e.webp":"3","img/battle/enemies-e.json":"4","img/battle/frozen-fx.webp":"5","audio/frost-rise.mp3":"6"};\n'
                  '/* DEV_ONLY_START */\nimg/battle/moongate.webp?h=2\n/* DEV_ONLY_END */\n')
        result = public.strip_dev_code(source)
        self.assertEqual(result, 'const ASSET_HASH={"img/battle/forest.webp":"1"};\n')
        pages.render(result, {'img/battle/forest.webp': b'forest'})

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
