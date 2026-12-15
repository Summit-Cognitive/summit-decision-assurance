"""Exercise the batch runner with local stand-ins and synthetic responses only."""
import json
import brief_release
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

class BatchOutputs(unittest.TestCase):
    def check_batch(self, codex, blocked, others='echo synthetic'):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            out = root / 'rows.json'
            brief_release.build(root / 'dist' / 'brief')
            (root / 'scenarios.json').write_bytes(Path('scenarios.json').read_bytes())
            for name in ('codex', 'claude', 'gemini', 'copilot'):
                stub = Path(folder) / name
                stub.write_text('#!/bin/sh\n' + (codex if name == 'codex' else others) + '\n')
                stub.chmod(0o700)
            env = dict(PATH=folder, HOME=folder, CODEX_API_KEY='dummy', ANTHROPIC_API_KEY='dummy',
                       GEMINI_API_KEY='dummy', COPILOT_GITHUB_TOKEN='dummy')
            run = subprocess.run([sys.executable, str(Path('evaluate.py').resolve()), '--attempt', '--configured',
                                  '--output', str(out)], cwd=root, env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(run.returncode, 2 if blocked else 0, run.stderr[-350:])
            rows = json.loads(out.read_text())
            self.assertEqual(len(rows), 48)
            self.assertEqual(len({(r['client'], r['case']) for r in rows}), 48)
            for r in rows:
                if blocked and r['client']=='codex':
                    self.assertEqual(r['result'], 'blocked')
                    self.assertNotIn('answer', r)
                else:
                    self.assertEqual(r['result'], 'needs review')
                    self.assertEqual(r['answer'].strip(), 'synthetic')

    def test_missing(self):
        self.check_batch('exit 0', True)

    def test_invalid_encoding(self):
        self.check_batch(r"printf '\377' > answer.txt", True)

    def test_empty(self):
        self.check_batch('echo > answer.txt', True)

    def test_client_error(self):
        self.check_batch('exit 7', True)

    def test_success_still_needs_review(self):
        self.check_batch('echo synthetic > answer.txt', False)
