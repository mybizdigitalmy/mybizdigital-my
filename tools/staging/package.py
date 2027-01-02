"""Create a self-contained Cloud Shell archive from the verified local build."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = "07723368390bdea85d635bed4ac8a62a4dd47a502c8768534b7745e6101277c9"


def digest(content):
    return sha256(content).hexdigest()


def require(value):
    if not value:
        raise ValueError("Input differs from the reviewed release")


def package(destination):
    manifest = (ROOT / "config/release-manifest.json").read_bytes()
    require(digest(manifest) == MANIFEST)
    files = json.loads(manifest)["files"]
    build = ROOT / "build" / MANIFEST
    config = (build / "firebase.json").read_bytes()
    require(digest(config) == files["firebase.json"])
    headers = {
        h["key"].lower(): h["value"] for h in json.loads(config)["hosting"]["headers"][0]["headers"]
    }
    require("noindex" in headers["x-robots-tag"] and headers["cache-control"] == "no-store")
    paths, source, blobs = {}, {}, {}
    forms = 0
    for name, checksum in files.items():
        if not name.startswith("site/"):
            continue
        path = build / name
        require(path.resolve() == path and path.is_file())
        data = path.read_bytes()
        require(digest(data) == checksum)
        if name.endswith(".html"):
            require(b"noindex,nofollow,noarchive" in data)
            if b'id="newsletter-status"' in data:
                require(re.search(rb'<input[^>]+type="email"[^>]+disabled', data))
                require(re.search(rb"<button[^>]+disabled[^>]*>Notify me</button>", data))
                forms += 1
        if name == "site/assets/newsletter.js":
            require(b"location.origin !== 'https://mybizdigital.my'" in data)
        key = name.removeprefix("site")
        blob = gzip.compress(data, compresslevel=9, mtime=0)
        hashkey = digest(blob)
        paths[key], source[key], blobs[hashkey] = hashkey, checksum, blob
    require(len(paths) == 202 and forms == 13 and "/api/newsletter" not in paths)
    raw = json.dumps(dict(headers=headers, paths=paths, source=source), sort_keys=True).encode()
    script = Path(__file__).with_name("deploy.py").read_bytes()
    require(script.count(b"REPLACE_WITH_BUNDLE_DIGEST") == 1)
    with ZipFile(destination, "x") as archive:
        archive.writestr(
            ZipInfo("__main__.py"),
            script.replace(b"REPLACE_WITH_BUNDLE_DIGEST", digest(raw).encode()),
        )
        archive.writestr(ZipInfo("bundle.json"), raw)
        for key in sorted(blobs):
            archive.writestr(ZipInfo("content/" + key), blobs[key])
    print(destination, digest(destination.read_bytes()))


if __name__ == "__main__":
    package(Path(sys.argv[1]))
