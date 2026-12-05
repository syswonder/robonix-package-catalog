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
CN_FILING = '''<div id="cn-filing" class="container-xxl d-flex flex-wrap justify-content-center gap-3 mt-3 small">
  <a href="https://beian.miit.gov.cn/" target="_blank" rel="noopener noreferrer">浙ICP备2023005800号-2</a>
  <a href="https://beian.mps.gov.cn/#/query/webSearch?code=33010902005384" target="_blank" rel="noopener noreferrer"><img src="https://robonix.cn/images/police-filing.png" width="20" height="20" alt="" loading="lazy"> 浙公网安备33010902005384号</a>
</div>'''


def localize_html(page: str) -> str:
    # Mainland sites link to their mainland counterparts.
    page = CN_DOMAIN.sub(r"\1.cn", page)
    if 'id="cn-filing"' not in page:
        page = page.replace("</footer>", CN_FILING + "\n</footer>")
    return page


def receive(root: Path) -> None:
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
                    if total > 1024 * 1024 * 1024 or count > 50000:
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
            for page in stage.rglob("*.html"):
                page.write_text(localize_html(page.read_text(encoding="utf-8")), encoding="utf-8")
            for name, field in [("catalog", "packages"), ("packages", "packages"), ("robots", "robots")]:
                data = json.loads((stage / "api/v1" / (name + ".json")).read_text())
                if not isinstance(data.get(field), list) or not data[field]:
                    raise ValueError("Invalid or empty catalog API: " + name)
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
    receive(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/var/www/packages.robonix.cn"))
