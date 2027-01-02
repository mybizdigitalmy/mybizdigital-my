"""Build a staging-only overlay from the verified static site and QA tooling."""

import ast
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HOST = "mybizdigital-staging.web.app"
STATIC = "ad1f621e9d88a92461bad855b853f5e664ac1f9c3c8648582fb52d2977982bae"
QA = "8e46f34304f10707f13c164c313c0db771de85db0a0b30c23f9a6835a72d7895"


def edit(source, changes):
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError("Review staging adaptation for " + old)
        source = source.replace(old, new)
    return source


def sources():
    directory = ROOT / "services/newsletter"
    limits = (
        (directory / "limits.mjs").read_text().replace("footer-023-v1", "staging-newsletter-v1")
    )
    server = edit(
        (directory / "server.mjs").read_text(),
        [
            ("const host = 'mybizdigital.my'", f"const host = '{HOST}'"),
            ("mbd-newsletter-023", "mbd-newsletter-020f"),
            (
                "!/^mybizdigital-(?:prod|production)(?:-[a-z0-9]{1,8})?$/.test(project)",
                "project !== 'mybizdigital-staging'",
            ),
            ("contacts/lists/3", "contacts/lists/4"),
            ("list.id !== 3", "list.id !== 4 || list.folderId !== 1"),
            ("MyBizDigital Newsletter Subscribers", "MyBizDigital Staging DOI"),
            ("includeListIds: [3]", "includeListIds: [4]"),
            ("'newsletter-023'", "'staging-newsletter'"),
        ],
    )
    client = edit(
        (ROOT / "site/assets/newsletter.js").read_text(),
        [
            ("https://mybizdigital.my", "https://" + HOST),
            ("'newsletter-023'", "'staging-newsletter'"),
            (
                "I agree to receive product updates and promotions by email via Brevo.",
                "I agree to receive a confirmation email via Brevo and join the staging test list only.",
            ),
            ("Confirm by email to subscribe.", "Test signup only. Confirm by email."),
            (
                "const response = await fetch(route, { ...options, signal: AbortSignal.timeout(12000) });",
                """const signal = AbortSignal.timeout(22000);
    let response;
    for (let i = 0; i < 3; i++) {
      response = await fetch(route, { ...options, signal });
      if (response.status !== 503 || response.headers.get('Retry-After') !== '4' || i === 2) break;
      await new Promise((resolve) => setTimeout(resolve, 4200));
    }""",
            ),
        ],
    )
    return limits, server, client


def runtime(limits, server):
    # The pinned QA image accepts a single Node command without a build or filesystem writes.
    start = """const {createServer}=require('node:http');
const {createHmac}=require('node:crypto');
"""
    end = (HERE / "readiness.cjs").read_text()
    server = edit(
        server,
        [
            (
                "prepare(env, send = fetch, now = Date.now())",
                "prepare(env, send = fetch, now = Date.now(), stage = () => {})",
            ),
            (
                "await identity(send, project);",
                "stage('identity'); await identity(send, project); stage('provider');",
            ),
            (
                "const r = await request(path);\n      if (r.status !== 200) fail();",
                """const kind = path.startsWith('contacts/') ? 'list' : 'template';
      const r = await request(path).catch(() => { stage(kind + '-connection'); fail(); });
      if (r.status !== 200) {
        stage(kind + '-' + (Number.isInteger(r.status) ? r.status : 'response'));
        fail();
      }""",
            ),
            ("  if (\n    list.id", "  stage('list-settings');\n  if (\n    list.id"),
            (
                "list.name !== 'MyBizDigital Staging DOI' ||",
                """list.name !== 'MyBizDigital Staging DOI') fail();
  stage('template-settings');
  if (""",
            ),
            (
                "tpl.sender?.email !== 'support@mybizdigital.my' ||",
                """tpl.sender?.email !== 'support@mybizdigital.my') fail();
  stage('template-link');
  if (""",
            ),
        ],
    )
    code = (
        limits
        + "\n"
        + edit(
            server.split("if (import.meta.main)")[0],
            [
                (
                    "const fail = () => {\n  throw Error('Configuration or provider unavailable');\n};",
                    "",
                )
            ],
        )
    )
    return start + re.sub("^import .*?;$", "", code, flags=re.M).replace("export ", "") + end


def build(qa, static, output):
    for file, digest in [(qa, QA), (static, STATIC)]:
        if sha256(Path(file).read_bytes()).hexdigest() != digest:
            raise ValueError("Unexpected source archive")
    limits, server, client = sources()
    with ZipFile(static) as site, ZipFile(qa) as prev, ZipFile(
        output, "x", compression=ZIP_DEFLATED
    ) as out:
        data = site.read("bundle.json")
        assert (
            json.loads(data)["source"]["/assets/newsletter.js"]
            == sha256((ROOT / "site/assets/newsletter.js").read_bytes()).hexdigest()
        )
        out.writestr("bundle.json", data)
        for name in ("base.py", "network.py", "prior.py", "checks.py", "qa.cjs"):
            code = prev.read(name)
            if name == "base.py":
                code = code.replace(b"open for supervised check", b"open for staging newsletter")
            out.writestr(name, code)
        (key,) = set(re.findall(rb"0x[A-Za-z0-9_-]{18,64}", prev.read("client7.js")))
        out.writestr("sitekey", key)
        helpers = prev.read("__main__.py").decode()
        patch = next(
            ast.get_source_segment(helpers, n)
            for n in ast.parse(helpers).body
            if getattr(n, "name", None) == "patch"
        )
        out.writestr(
            "revision.py",
            "import re,time,json,base as b\nfrom base import RUN,TARGET,P,N,R,ok\n" + patch,
        )
        for name in ("deploy.py", "resume.py"):
            out.write(HERE.parent / "staging" / name, name)
        out.writestr("newsletter.js.gz", gzip.compress(client.encode(), mtime=0))
        out.writestr("newsletter.cjs", runtime(limits, server))
        out.write(HERE / "activate.py", "__main__.py")


if __name__ == "__main__":
    build(*sys.argv[1:])
