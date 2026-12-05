#!/usr/bin/env python3
"""Receive a Pages artifact on stdin and atomically publish a validated site."""
import fcntl
import json
import os
import re
from pathlib import Path, PurePosixPath
import shutil
import sys
import tarfile
import tempfile


CN_DOMAIN = re.compile(r"(?<![\w.-])(packages\.robonix|hub\.robonix|book\.robonix|ci-reports\.robonix|robonix)\.ai(?![\w.-])")
CN_FILING = '''<div id="cn-filing" style="display:flex;flex-wrap:wrap;justify-content:center;gap:16px;padding:20px;font-size:12px;line-height:1.8">
  <a href="https://beian.miit.gov.cn/" target="_blank" rel="noopener noreferrer" style="color:inherit">浙ICP备2023005800号-2</a>
  <a href="https://beian.mps.gov.cn/#/query/webSearch?code=33010902005384" target="_blank" rel="noopener noreferrer" style="color:inherit"><img src="https://robonix.cn/images/police-filing.png" width="20" height="20" alt="" loading="lazy"> 浙公网安备33010902005384号</a>
</div>'''


def localize_html(page: str) -> str:
    # Mainland sites link to their mainland counterparts.
    page = CN_DOMAIN.sub(r"\1.cn", page)
    if 'id="cn-filing"' not in page:
        page = page.replace("</footer>", CN_FILING + "\n</footer>")
    return page


def receive(root: Path, kind: str) -> None:
    releases = root / "releases"
    releases.mkdir(parents=True, exist_ok=True)
    with (root / ".deploy.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        stage = Path(tempfile.mkdtemp(prefix="release-", dir=releases))
        try:
            total = 0
            count = 0
            with tarfile.open(fileobj=sys.stdin.buffer, mode="r|*") as archive:
                for member in archive:
                    path = PurePosixPath(member.name)
                    if path.is_absolute() or ".." in path.parts:
                        raise ValueError("Unsafe archive path")
                    if not (member.isdir() or member.isfile()):
                        raise ValueError("Only regular files and directories are allowed")
                    total += member.size
                    count += 1
                    if total > 5 * 1024 * 1024 * 1024 or count > 500000:
                        raise ValueError("Artifact exceeds deployment limits")
                    target = stage.joinpath(*path.parts)
                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with archive.extractfile(member) as source, target.open("wb") as dest:
                            shutil.copyfileobj(source, dest)
                        target.chmod(0o644)
            if not (stage / "index.html").is_file():
                raise ValueError("Missing homepage")
            if kind == "book" and not (stage / "assets").is_dir():
                raise ValueError("Missing documentation assets")
            if kind == "reports" and not (stage / "reports/index.html").is_file():
                raise ValueError("Missing reports index")
            for page in stage.rglob("*"):
                if not page.is_file():
                    continue
                suffixes = {".html", ".js", ".css", ".xml", ".txt"}
                if kind == "book":
                    suffixes.add(".json")
                if page.suffix not in suffixes:
                    continue
                old = page.read_text(encoding="utf-8")
                new = CN_DOMAIN.sub(r"\1.cn", old)
                if page.suffix == ".html" and 'id="cn-filing"' not in new:
                    if "</body>" in new:
                        new = new.replace("</body>", CN_FILING + "</body>")
                    else:
                        new += CN_FILING
                if new != old:
                    page.write_text(new, encoding="utf-8")
            (stage / "CNAME").write_text(root.name + "\n")
            stage.chmod(0o755)
            pending = root / ".current-next"
            pending.unlink(missing_ok=True)
            pending.symlink_to(stage.relative_to(root))
            os.replace(pending, root / "current")
            print("Published " + stage.name, flush=True)
        except BaseException:
            shutil.rmtree(stage)
            raise
        # Keep the current release and two prior releases for rollback.
        old = sorted((p for p in releases.iterdir() if p.is_dir() and p != stage),
                     key=lambda p: p.stat().st_mtime, reverse=True)
        for path in old[2:]:
            shutil.rmtree(path)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if os.environ.get("SSH_ORIGINAL_COMMAND") == "status":
        marker = root / "current/source-revision.txt"
        print(marker.read_text().strip() if marker.exists() else "none")
    else:
        receive(root, sys.argv[2])
