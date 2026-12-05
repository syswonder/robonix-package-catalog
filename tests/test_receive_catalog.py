import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
import importlib.util


RECEIVER = Path(__file__).resolve().parents[1] / "deploy/receive_catalog.py"
SPEC = importlib.util.spec_from_file_location("receiver", RECEIVER)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def artifact(extra=None):
    output = io.BytesIO()
    files = {"index.html": b"catalog"}
    for name, field in [("catalog", "packages"), ("packages", "packages"), ("robots", "robots")]:
        files[f"api/v1/{name}.json"] = json.dumps({field: [{"name": "test"}]}).encode()
    with tarfile.open(fileobj=output, mode="w") as archive:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
        if extra:
            archive.addfile(extra)
    return output.getvalue()


class ReceiverTests(unittest.TestCase):
    def test_mainland_links_and_filing(self):
        source = '<a href="https://packages.robonix.ai/api/v1/packages.json">packages.robonix.ai</a><a href="https://robonix.ai/">Home</a><a href="https://hub.robonix.ai/">Hub</a><a href="https://book.robonix.ai/">Docs</a><footer></footer>'
        result = MODULE.localize_html(source)
        self.assertIn('https://packages.robonix.cn/api/v1/packages.json', result)
        self.assertIn('https://robonix.cn/', result)
        self.assertIn('https://hub.robonix.cn/', result)
        self.assertIn('https://book.robonix.cn/', result)
        self.assertIn('浙ICP备2023005800号-2', result)
        self.assertIn('浙公网安备33010902005384号', result)
        self.assertEqual(result, MODULE.localize_html(result))
        self.assertEqual(MODULE.localize_html('https://notrobonix.ai/ https://packages.robonix.ai.example/'), 'https://notrobonix.ai/ https://packages.robonix.ai.example/')

    def test_publish_and_retain_three_releases(self):
        with tempfile.TemporaryDirectory() as tmp:
            for _ in range(4):
                subprocess.run([sys.executable, str(RECEIVER), tmp], input=artifact(),
                               check=True, capture_output=True)
            root = Path(tmp)
            self.assertEqual((root / "current/index.html").read_text(), "catalog")
            self.assertEqual(len(list((root / "releases").iterdir())), 3)

    def test_invalid_upload_preserves_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, str(RECEIVER), tmp]
            subprocess.run(cmd, input=artifact(), check=True, capture_output=True)
            root = Path(tmp)
            current = (root / "current").readlink()
            link = tarfile.TarInfo("link")
            link.type = tarfile.SYMTYPE
            link.linkname = "/tmp"
            for payload in [b"not a tar", artifact(tarfile.TarInfo("../escape")), artifact(link)]:
                with self.subTest(payload_size=len(payload)):
                    result = subprocess.run(cmd, input=payload, capture_output=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual((root / "current").readlink(), current)
                    self.assertEqual(len(list((root / "releases").iterdir())), 1)
