import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
import zipfile
import brief_release as b


class BriefTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        for folder in ('plugins', '.agents', '.claude-plugin'):
            shutil.copytree(b.ROOT / folder, self.path / folder)

    def test_clean_and_reproducible(self):
        first = b.build(self.path / 'out', self.path)
        self.assertEqual(first, b.build(self.path / 'again', self.path))
        self.assertEqual(len(first), 4)
        for name in first:
            with zipfile.ZipFile(self.path / 'out' / name) as z:
                self.assertEqual(sum(p.endswith('/SKILL.md') for p in z.namelist()), 3)
                for p in z.namelist():
                    self.assertNotIn('mcp.json', p)
                    if p.endswith('.json'):
                        self.assertNotIn('mcpServers', json.loads(z.read(p)))
                if name.startswith('brief-openai'):
                    meta = json.loads(z.read('plugin.json'))['extensions']['com.openai']
                    self.assertNotIn('review', meta)
                    self.assertFalse(meta.get('requires_local_executor'))

    def test_accidental_dependency(self):
        (self.path / b.SOURCE / 'mcp.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'unexpected product file'):
            b.build(self.path / 'out', self.path)

    def test_catalog_path(self):
        file = self.path / '.claude-plugin/marketplace.json'
        file.write_text(file.read_text().replace('./plugins/', './missing/'))
        with self.assertRaisesRegex(ValueError, 'marketplace'):
            b.build(self.path / 'out', self.path)

    def test_stale_candidate(self):
        old = self.path / 'out'
        old.mkdir()
        (old / 'stale.zip').touch()
        with self.assertRaisesRegex(ValueError, 'archive old'):
            b.build(old, self.path)
