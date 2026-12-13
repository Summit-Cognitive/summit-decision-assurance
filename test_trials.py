import unittest
from pathlib import Path
import tempfile
import json
import subprocess
import sys
import os


class Trials(unittest.TestCase):
    @unittest.skipUnless(Path("dist/brief/inventory.json").exists(), "build required")
    def test_no_frontmatter_as_option(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for client in ("codex", "copilot", "gemini", "claude"):
                fake = root/client
                fake.write_text("""#!/bin/sh
test -d "$CODEX_HOME" || exit 3
case "$*" in
  *" ---"*) exit 4 ;;
esac
echo 'Not logged in' >&2
exit 1
""")
                fake.chmod(0o700)
            outfile = root / "results.json"
            result = subprocess.run([sys.executable, "evaluate.py", "--attempt", "--output", str(outfile)],
                                    env={**os.environ,"PATH":tmp})
            self.assertEqual(result.returncode, 2)
            rows = json.loads(outfile.read_text())
            self.assertEqual(len(rows), 48)
            self.assertTrue(all(r["reason"]=="client authentication" for r in rows))
