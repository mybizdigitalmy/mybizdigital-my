"""Assemble a private verifier using the same immutable audit modules as the staging release."""

import json, sys, hashlib, re, zipfile
from pathlib import Path

here = Path(__file__).resolve().parent


def build(source, target):
    if (
        hashlib.sha256(Path(source).read_bytes()).hexdigest()
        != "8e46f34304f10707f13c164c313c0db771de85db0a0b30c23f9a6835a72d7895"
    ):
        raise ValueError("Unknown audit source")
    with zipfile.ZipFile(source) as old, zipfile.ZipFile(
        target, "x", compression=zipfile.ZIP_DEFLATED
    ) as out:
        for f in ("network.py", "checks.py", "prior.py"):
            out.writestr(f, old.read(f))
        (key,) = set(re.findall(rb"0x[A-Za-z0-9_-]{18,64}", old.read("client7.js")))
        out.writestr("sitekey", key)
        out.writestr("verify.cjs", (here / "verify.cjs").read_bytes().replace(b"__SITE_KEY__", key))
        out.write(here / "configure.py", "__main__.py")


if __name__ == "__main__":
    build(*sys.argv[1:])
