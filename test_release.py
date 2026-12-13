import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile
import release as r


class BuildTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)

    def test_listing_limits(self):
        listing = json.loads((r.ROOT / 'listing.json').read_text())
        ui = listing['extensions']['com.openai']['interface']
        for key, value in [('shortDescription', 'a'*31), ('displayName', 'a'*31),
                           ('defaultPrompt', ['One', 'one']), ('defaultPrompt', ['x'*129]),
                           ('defaultPrompt', ['@mention']), ('capabilities', ['x'*121]),
                           ('supportURL', 'https://summitcognitive.ai/' + 'a'*1024)]:
            with self.subTest(key=key):
                original = ui.copy()
                ui[key] = value
                with self.assertRaisesRegex(ValueError, key):
                    r.validate_listing(listing)
                ui.clear()
                ui.update(original)
        ui['shortDescription'] = 'x'*30
        r.validate_listing(listing)

    def test_reproducible(self):
        first = r.build(self.out)
        self.assertEqual(first, r.build(self.out / 'next'))
        self.assertEqual(len(first['pending']), 12)
        self.assertFalse(first['published'])

    def test_profiles(self):
        r.build(self.out)
        files = list(self.out.glob('*.zip'))
        self.assertEqual(len(files), 4)
        for path in files:
            with zipfile.ZipFile(path) as z:
                self.assertEqual(sum(n.endswith('SKILL.md') for n in z.namelist()), 3)
                for name in z.namelist():
                    if name.endswith('SKILL.md'):
                        self.assertIn(b'public-read-only-v1', z.read(name))
                        self.assertIn(b'approved Hyperagent callback', z.read(name))
                if path.name.startswith('openai'):
                    entry = json.loads(z.read('mcp.json'))['mcpServers']['summit']
                    self.assertEqual(entry['extensions']['com.openai']['auth']['client']['mode'], 'dcr')
                    self.assertIn('assets/icon.svg', z.namelist())
                elif path.name.startswith('portable'):
                    entry = json.loads(z.read('mcp.json'))['mcpServers']['summit']
                    self.assertEqual(set(entry), {'type', 'url'})
                    self.assertNotIn('extensions', json.loads(z.read('plugin.json')))
                elif path.name.startswith('gemini'):
                    entry = json.loads(z.read('gemini-extension.json'))['mcpServers']['summit']
                    self.assertEqual(entry['includeTools'], r.TOOLS)
                else:
                    entry = json.loads(z.read('.mcp.json'))['mcpServers']['summit']
                self.assertEqual(entry.get('url', entry.get('httpUrl')), r.URL)

    def test_reject_placeholders(self):
        for value in ['https://example.com/path', 'http://summitcognitive.ai', 'file:///test',
                      'https://test.invalid', 'https://a@b.com', 'https://a.com/?data=123']:
            with self.assertRaises(ValueError):
                r.build(self.out, {'supportURL': value})

    def test_require_dns_names(self):
        for host in ('127.0.0.2', '192.168.1.1', '10.0.0.1', '[::1]', 'app.localhost',
                     'example.internal', '127.1', 'app.local', 'app.invalid'):
            self.assertFalse(r.valid_link('https://' + host + '/support'))

    def test_stale_version_is_preserved_and_rejected(self):
        stale = self.out / 'openai-0.0.9.zip'
        stale.write_bytes(b'previous build')
        with self.assertRaisesRegex(ValueError, 'archive existing dist'):
            r.build(self.out)
        self.assertEqual(stale.read_bytes(), b'previous build')
        self.assertFalse((self.out / 'inventory.json').exists())

    def test_review_is_bound_to_build(self):
        sample = {key: 'fixture-123' for key in r.CHECKS}
        sample.update({k: 'https://summitcognitive.ai/' + k for k in r.LINKS})
        sample['inventory_sha256'] = r.build(self.out, sample)['inventory_sha256']
        self.assertEqual(r.build(self.out, sample)['pending'], [])
        sample['supportURL'] += '/changed'
        self.assertIn('inventory_sha256', r.build(self.out, sample)['pending'])
