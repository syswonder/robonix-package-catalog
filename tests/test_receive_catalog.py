import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest


RECEIVER = Path(__file__).resolve().parents[1] / "deploy/receive_catalog.py"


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
