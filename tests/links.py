from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import re


class Doc(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.ids = set()
        self.feed(path.read_text())

    def handle_starttag(self, t, att):
        a = dict(att)
        if "id" in a:
            self.ids.add(a["id"])
        for k in ["href", "src", "poster"]:
            if k in a and a[k]:
                self.links.append((t, a[k]))


root = Path("site").resolve()
docs = {p: Doc(p) for p in root.rglob("*.html")}
issues = []
total = 0
for p, d in docs.items():
    for tag, url in d.links:
        u = urlsplit(url)
        if u.netloc or u.scheme:
            continue
        total += 1
        file = (
            ((root if u.path.startswith("/") else p.parent) / unquote(u.path.lstrip("/"))).resolve()
            if u.path
            else p
        )
        if file.is_dir():
            file = file / "index.html"
        if not file.is_relative_to(root) or not file.is_file() or (
            u.fragment and file in docs and unquote(u.fragment) not in docs[file].ids
        ):
            issues.append((str(p.relative_to(root)), tag, url))
print(len(docs), total, len(issues))
print(issues[:12])

assert len(docs) == 44 and not issues
wa = 0
for path, doc in docs.items():
    for tag, url in doc.links:
        if "wa.me/" in url:
            assert url.startswith("https://wa.me/601128194900?text=") and url.split("text=")[1]
            wa += 1
    assert "noindex" in path.read_text()

    assert not re.search(r"<!--|\bV\d+\.\d+|mbd-v\d+|\son\w+=", path.read_text()), path
assert wa == 5
print("PASS", wa, "WhatsApp links")
paths = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
assert not any(
    re.search(
        r"careers|affiliate|intake|apply|choices|referral|^api/|[.](py|zip|env|db|sqlite3)$",
        p,
        re.I,
    )
    for p in paths
)
assert sum(n.startswith("blog/") and n.endswith(".html") for n in paths) == 4
assert sum(n.startswith(("apps/", "demos/")) and n.endswith(".html") for n in paths) == 31
for p in docs:
    html = p.read_text()
    assert not re.search(
        r"\b(7|seven)[ -]years?\b|\b(7|tujuh) tahun\b|/api/applications|/api/referrals|checkout[.]html",
        html,
        re.I,
    )
for slug in ("index", "terms-and-conditions", "product-support", "order-support"):
    assert re.search("5-year|five-year", (root / (slug + ".html")).read_text(), re.I)
print("PASS allowlist, 3 blog articles, 31 demo pages, warranty and exclusions")

for file in root.rglob("*"):
    if file.suffix in (".css", ".html", ".js"):
        assert not re.search(
            r"(?i)phase[-_]?1|mbd-v[0-9]{3}|design[-_]?001|\bV1\.[89]\d", file.read_text()
        ), file
assert "Illustrative feedback" in (root / "index.html").read_text()
