"""Build the Netcup release from approved runtime paths, then check the archive."""
import re
import sys
import tarfile
from pathlib import Path

PAGES = """activate docs formBoards formSensors imprint index internal login logout
openstreetmaps privacy privacy_export register resetPassword settings sitemap""".split()
ROUTES = {name: "Pages/" + name for name in PAGES}
for name in """api/checkSession api/getBoardName api/getGpsData api/getSensorDataSet
api/getdata api/updateData api/v1/boards api/v1/login api/v1/sensor-data api/v1/session
ingest/receivejson ingest/sensormetadata ota/getupdate""".split():
    ROUTES[name] = name[0].upper() + name[1:]
ROUTES.update({"debug/ttn": "Webhooks/TTN/index", "webhooks/ttn": "Webhooks/TTN/ttn"})
WRAPPERS = {"public/" + k + ".php": "app/Http/" + v + ".php" for k, v in ROUTES.items()}
REQUIRED = set(WRAPPERS) | set(WRAPPERS.values()) | {
    ".htaccess", "public/.htaccess", "bootstrap/app.php", "vendor/autoload.php",
    "app/Support/install_guard.func.php", "config/.htaccess",
}
SKIP = {"public/tools", "public/install", "public/ota/bin"}


def check(name, data):
    if any(part in ("", ".", "..") for part in name.split("/")):
        raise ValueError(name)
    if name in WRAPPERS:
        depth = name.count("/")
        levels = "" if depth == 1 else f", {depth}"
        expected = f"<?php\nrequire_once dirname(__DIR__{levels}) . '/{WRAPPERS[name]}';"
        if data.strip() != expected.encode():
            raise ValueError("Unexpected entrypoint code: " + name)
    elif name not in {".htaccess", "public/.htaccess", "config/.htaccess", "public/robots.txt",
                      "public/favicon.ico", "vendor/composer/LICENSE", "vendor/composer/installed.json"}:
        if not re.fullmatch(
            r"(?:app|bootstrap|vendor|tools/maintenance)/(?:[\w-]+/)*[\w-]+(?:\.[\w-]+)*\.php"
            r"|public/(?:assets|register)/(?:[\w-]+/)*[\w-]+(?:\.min)?\.(?:css|js|png|webp|gif|svg)", name):
            raise ValueError("Unexpected release file: " + name)
    if re.search(rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----", data):
        raise ValueError("Private key in " + name)


def verify(path):
    seen = set()
    with tarfile.open(path, "r:gz") as archive:
        for item in archive:
            if not item.isfile() or item.name in seen:
                raise ValueError("Invalid archive entry: " + item.name)
            check(item.name, archive.extractfile(item).read())
            seen.add(item.name)
    if REQUIRED - seen:
        raise ValueError(f"Missing files: {sorted(REQUIRED - seen)}")


def pack(archive, path):
    name = path.as_posix()
    if path.is_symlink():
        raise ValueError("Symlink: " + name)
    if name in SKIP or path.name == ".DS_Store":
        return
    if path.is_dir():
        for child in sorted(path.iterdir()):
            pack(archive, child)
    elif path.is_file():
        check(name, path.read_bytes())
        archive.add(path, recursive=False)
    else:
        raise ValueError(name)


if __name__ == "__main__":
    with tarfile.open(sys.argv[1], "x:gz") as output:
        for root in (".htaccess", "app", "bootstrap", "public", "vendor", "config/.htaccess", "tools/maintenance"):
            if Path(root).parent.is_symlink():
                raise ValueError(root)
            if root == "tools/maintenance" and not Path(root).is_symlink():
                for script in Path(root).glob("*.php"):
                    pack(output, script)
            else:
                pack(output, Path(root))
    verify(sys.argv[1])
    print("Release security checks passed.")
