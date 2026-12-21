import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import brief_release
import client_check


class ClientTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.dist = self.path / 'archives'
        brief_release.build(self.dist)

    def test_expected_archive_layouts(self):
        for client in client_check.PACKAGES:
            dest = self.path / client
            info = client_check.unpack(client, self.dist, dest)
            self.assertEqual(info['client'], client)
            self.assertEqual(len(list(dest.rglob('SKILL.md'))), 3)

    def test_reject_changed_content(self):
        package = next(self.dist.glob('brief-claude-*.zip'))
        package.write_bytes(package.read_bytes() + b'changed')
        with self.assertRaisesRegex(ValueError, 'archive changed'):
            client_check.unpack('claude', self.dist, self.path / 'rejected')

    def test_gemini_requires_separate_review(self):
        package = next(self.dist.glob('brief-gemini-*.zip'))
        package.write_bytes(package.read_bytes() + b'changed')
        inventory = self.dist / 'inventory.json'
        data = json.loads(inventory.read_text())
        data['sha256'][package.name] = hashlib.sha256(package.read_bytes()).hexdigest()
        inventory.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'fresh content review'):
            client_check.unpack('gemini', self.dist, self.path / 'rejected')
