import io
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

RECEIVER = Path(__file__).resolve().parents[1] / "deploy/receive_static.py"


def archive(files):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:gz") as tar:
        for name, text in files.items():
            data = text.encode()
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            tar.addfile(entry, io.BytesIO(data))
    return output.getvalue()


class StaticReceiverTests(unittest.TestCase):
    def test_docs_localization_preserves_hydration_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload = archive({
                "index.html": '<body><div id="__docusaurus">https://book.robonix.ai</div></body>',
                "assets/main.js": 'const docs="https://book.robonix.ai/";',
                "search-index.json": '{"url":"https://packages.robonix.ai/"}',
            })
            subprocess.run([sys.executable, str(RECEIVER), tmp, "book"], input=payload, check=True, capture_output=True)
            root = Path(tmp) / "current"
            html = (root / "index.html").read_text()
            self.assertIn('https://book.robonix.cn', html)
            self.assertLess(html.index('</div>'), html.index('id="cn-filing"'))
            self.assertIn('https://book.robonix.cn/', (root / "assets/main.js").read_text())
            self.assertIn('https://packages.robonix.cn/', (root / "search-index.json").read_text())

    def test_reports_preserve_raw_evidence_and_reject_partial_upload(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, str(RECEIVER), tmp, "reports"]
            evidence = '{"original":"https://hub.robonix.ai/"}'
            subprocess.run(cmd, input=archive({"index.html": "redirect", "reports/index.html": "<body>https://ci-reports.robonix.ai/</body>", "reports/result.json": evidence}), check=True, capture_output=True)
            root = Path(tmp)
            old = (root / "current").readlink()
            self.assertEqual((root / "current/reports/result.json").read_text(), evidence)
            self.assertIn('浙ICP备2023005800号-2', (root / "current/reports/index.html").read_text())
            result = subprocess.run(cmd, input=archive({"index.html": "broken"}), capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((root / "current").readlink(), old)
