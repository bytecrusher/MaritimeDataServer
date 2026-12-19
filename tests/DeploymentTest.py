"""Exercise the actual release and installer against disposable directories."""
import io
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

sys.path.insert(0, "tools/deployment")
from package import verify

archive = Path(sys.argv[1]).resolve()
verify(archive)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name in ("public/install/index.php", "public/tools/simulator/test.php", "public/extra.php",
                 "config/config.json", ".env", "var/log/data.log", "public/ota/bin/web/app.js",
                 "public/../app/foo.php", "app/key.pem", "public/login.php", "app/link.php"):
        invalid = root / "invalid.tar"
        with tarfile.open(archive) as source, tarfile.open(invalid, "w:gz") as output:
            for entry in source:
                if entry.name != name:
                    output.addfile(entry, source.extractfile(entry))
            item = tarfile.TarInfo(name)
            item.size = 3
            if name == "app/link.php":
                item.type = tarfile.SYMTYPE
                item.linkname = "/tmp"
                item.size = 0
            output.addfile(item, io.BytesIO(b"bad"))
        try:
            verify(invalid)
        except ValueError:
            continue
        raise AssertionError(name)

    for folder in ("config", "public/install", "public/tools", "public/ota/bin/web/beta/V1.16j", "var/log"):
        (root / folder).mkdir(parents=True)
    config = root / "config/config.json"
    config.write_text('{"installFinished":true}')
    old = root / "public/index.php"
    old.write_text("original")
    release = root / "public/ota/bin/web/beta/V1.16j/firmware.bin"
    release.write_bytes(b"release")
    log = root / "var/log/test.log"
    log.write_text("keep")
    cmd = ["bash", "tools/deployment/install.sh", str(root), str(archive), "php"]
    unexpected = release.with_name("debug.php")
    unexpected.touch()
    failed = subprocess.run(cmd, capture_output=True)
    assert failed.returncode and b"Unexpected OTA" in failed.stderr, failed.stderr
    assert old.read_text() == "original"
    assert not list(root.glob(".mds-release.*")), failed.stderr
    unexpected.unlink()
    # Simulate a failed move after the previous public tree has been parked.
    stub = root / "mv"
    stub.write_text('#!/bin/sh\ncase "$1" in */previous/public) ;; */.mds-release.*/public) exit 42;; esac\nexec /bin/mv "$@"\n')
    stub.chmod(0o700)
    failed = subprocess.run(cmd, env=dict(os.environ, PATH=str(root) + ":" + os.environ["PATH"]))
    assert failed.returncode == 42 and old.read_text() == "original"
    assert release.read_bytes() == b"release" and not list(root.glob(".mds-release.*"))
    subprocess.run(cmd, check=True)
    assert not (root / "public/install").exists() and not (root / "public/tools").exists()
    assert "app/Http/Pages/index.php" in old.read_text()
    assert release.read_bytes() == b"release" and log.read_text() == "keep"
    assert config.stat().st_mode & 0o777 == 0o600
    for folder in ("var", "var/log", "var/sessions", "var/ota", "var/status"):
        assert (root / folder).stat().st_mode & 0o777 == 0o700
    assert not list(root.glob(".mds-release.*"))
print("Deployment guard tests passed.")
