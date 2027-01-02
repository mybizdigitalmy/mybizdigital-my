"""Staging-only Firebase Hosting release. Standard library, no saved credentials."""

from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import http.client
import json
import re
import subprocess
import sys
import time
import zipfile
from urllib.parse import quote

PROJECT = "mybizdigital-staging"
NUMBER = "421680894014"
SITE = "sites/" + PROJECT
RESOURCE = "projects/" + NUMBER + "/" + SITE
WEB = PROJECT + ".web.app"
API = "firebasehosting.googleapis.com"
UPLOAD = "upload-firebasehosting.googleapis.com"
PREVIOUS = SITE + "/versions/c376f8f38ae1d864"
PREVIOUS_NOTE = "020F.6 synthetic QA base 3f306c8a5e3c5010"
REVISION = "0374558d013912b3fc4921737fe37884049211a1"
NOTE = "Static staging " + REVISION[:12] + " | previous c376f8f38ae1d864"
BUNDLE_DIGEST = "REPLACE_WITH_BUNDLE_DIGEST"


class Stop(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Stop(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def log(*args):
    print(*args, flush=True)


def load_bundle(filename):
    with zipfile.ZipFile(filename) as archive:
        raw = archive.read("bundle.json")
        require(sha(raw) == BUNDLE_DIGEST, "Package manifest mismatch")
        bundle = json.loads(raw)
        hashes = bundle["paths"]
        require(
            len(hashes) == 202 and len(archive.namelist()) == len(set(hashes.values())) + 2,
            "Package inventory",
        )
        blobs = {}
        for path, key in hashes.items():
            require(
                re.fullmatch(r"/[a-zA-Z0-9_./-]+", path)
                and "/." not in path
                and not path.startswith("/api/"),
                "Unexpected path",
            )
            if key not in blobs:
                blobs[key] = archive.read("content/" + key)
                require(sha(blobs[key]) == key, "Compressed file mismatch")
            raw = gzip.decompress(blobs[key])
            require(sha(raw) == bundle["source"][path], "Source mismatch " + path)
        require(set(bundle["source"]) == set(hashes), "Source inventory")
        return bundle, blobs


def cloud(*args):
    result = subprocess.run(["gcloud", *args], stdout=subprocess.PIPE, text=True, timeout=100)
    require(result.returncode == 0 and result.stdout.strip(), "Check Cloud Shell authorisation")
    return result.stdout.strip()


def request(host, path, method="GET", body=None, token=None):
    private = host in (API, UPLOAD)
    require(path.startswith("/") and (private or (host == WEB and method == "GET")), "Destination")
    headers = {"Accept-Encoding": "identity"}
    if private:
        require(token, "Missing authorisation")
        headers.update({"Authorization": "Bearer " + token, "X-Goog-User-Project": PROJECT})
    else:
        require(token is None, "Public requests must not carry credentials")
        headers["Cache-Control"] = "no-cache"
    if isinstance(body, dict):
        body = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    elif body is not None:
        headers["Content-Type"] = "application/octet-stream"
    connection = http.client.HTTPSConnection(host, timeout=55)
    try:
        connection.request(method, path, body, headers)
        response = connection.getresponse()
        data = response.read(8 * 1024 * 1024)
        if not private:
            if response.getheader("Content-Encoding", "").lower() == "gzip":
                data = gzip.decompress(data)
            return response.status, {k.lower(): v for k, v in response.getheaders()}, data
        require(
            200 <= response.status < 300, f'{method} {path.split("?")[0]} HTTP {response.status}'
        )
        return json.loads(data) if host == API and data else {}
    finally:
        connection.close()


def version(name):
    require(re.fullmatch(SITE + r"/versions/[A-Za-z0-9_-]+", name), "Unexpected version")
    return name


class Hosting:
    def __init__(self):
        require(
            cloud("config", "get-value", "project") == PROJECT,
            "Select mybizdigital-staging in Cloud Shell",
        )
        self.token = cloud("auth", "print-access-token", "--project=" + PROJECT)

    def api(self, resource, method="GET", body=None):
        require(
            resource.startswith(SITE + "/")
            or resource == RESOURCE
            or resource == RESOURCE + "/customDomains",
            "Scope",
        )
        return request(API, "/v1beta1/" + resource, method, body, self.token)

    def target(self):
        site = self.api(RESOURCE)
        require(
            site["name"] in (RESOURCE, "projects/" + PROJECT + "/" + SITE)
            and site["defaultUrl"].rstrip("/")
            in ("https://" + WEB, "https://" + PROJECT + ".firebaseapp.com"),
            "Site identity",
        )
        domains = self.api(RESOURCE + "/customDomains")
        require(
            not domains.get("customDomains") and not domains.get("nextPageToken"),
            "Unexpected staging custom domain",
        )
        log("PASS staging project, Hosting site and default domains only")

    def current(self):
        record = self.api(SITE + "/releases?pageSize=1")["releases"][0]
        return version(record["version"]["name"]), record.get("message", "")

    def files(self, name):
        found = {}
        suffix = ""
        for _ in range(8):
            page = self.api(version(name) + "/files?pageSize=500" + suffix)
            for row in page["files"]:
                path = "/" + row["path"].lstrip("/")
                require(
                    path not in found and re.fullmatch("[a-f0-9]{64}", row["hash"]),
                    "Version file list",
                )
                found[path] = row["hash"]
            if not page.get("nextPageToken"):
                return found
            suffix = "&pageToken=" + quote(page["nextPageToken"], safe="")
        raise Stop("Incomplete version file list")

    def check_previous(self):
        old = self.api(PREVIOUS)
        require(
            old["status"] == "FINALIZED" and old["name"] == PREVIOUS, "Previous release unavailable"
        )
        require(int(old["fileCount"]) == 188, "Review previous release count")
        paths = self.files(PREVIOUS)
        require(
            len(paths) == 188 and "/assets/qa-020f6.js" in paths and "/index.html" in paths,
            "Previous release inventory",
        )
        routes = old.get("config", {}).get("rewrites", [])
        require(
            len(routes) == 1
            and routes[0].get("glob") == "/api/newsletter"
            and routes[0].get("run", {}).get("serviceId") == "mbd-newsletter-020f",
            "Previous QA route changed",
        )

    def check_candidate(self, name, bundle):
        detail = self.api(version(name))
        require(
            detail["status"] == "FINALIZED" and detail["name"] == name and name != PREVIOUS,
            "Draft finalisation",
        )
        config = detail["config"]
        require(
            not any(config.get(k) for k in ("redirects", "rewrites", "cleanUrls")),
            "Unexpected Hosting rules",
        )
        rules = config["headers"]
        require(len(rules) == 1 and rules[0].get("glob") == "**", "Hosting header scope")
        actual = {k.lower(): v for k, v in rules[0]["headers"].items()}
        require(actual == bundle["headers"], "Hosting header verification")
        require(self.files(name) == bundle["paths"], "Hosting file verification")
        log("PASS exact 202-file inventory, staging headers, no backend rewrites")

    def draft(self, bundle, blobs):
        new = self.api(SITE + "/versions", "POST", {"status": "CREATED"})
        name = version(new["name"])
        require(new["status"] == "CREATED" and name != PREVIOUS, "Cannot create a fresh draft")
        result = self.api(name + ":populateFiles", "POST", {"files": bundle["paths"]})
        required = set(result.get("uploadRequiredHashes", []))
        base = "/upload/" + name + "/files"
        require(
            required <= set(blobs)
            and (not required or result["uploadUrl"] == "https://" + UPLOAD + base),
            "Upload target mismatch",
        )
        log("Uploading", len(required), "content files to the unpublished staging version")

        def upload(key):
            request(UPLOAD, base + "/" + key, "POST", blobs[key], self.token)

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(upload, sorted(required)))
        config = {"headers": [{"glob": "**", "headers": bundle["headers"]}]}
        self.api(
            name + "?updateMask=status,config", "PATCH", {"status": "FINALIZED", "config": config}
        )
        self.check_candidate(name, bundle)
        return name

    def publish(self, expected, name, message):
        self.target()
        require(self.current() == expected, "Release changed, no publication attempted")
        self.api(SITE + "/releases?versionName=" + version(name), "POST", {"message": message})
        require(self.current() == (name, message), "Release status uncertain. Use audit")
        log("CONFIRMED staging release", name.split("/")[-1])


def acceptance(bundle):
    source = bundle["source"]
    pages = [path for path in source if path.endswith(".html")]
    require(len(pages) == 44, "Page inventory")
    selected = pages + [p for p in source if p.endswith((".js", ".css", ".txt"))]

    def check(path):
        url = path.removesuffix("index.html") if path.endswith("/index.html") else path
        code, h, body = request(WEB, url + "?review=" + REVISION[:12])
        require(
            code == 200 and sha(body) == source[path],
            "Hosted content " + path + " HTTP " + str(code),
        )
        require(
            "noindex" in h.get("x-robots-tag", "").lower()
            and "no-store" in h.get("cache-control", "").lower(),
            "Review headers " + path,
        )
        if path in pages:
            for key in [
                "content-security-policy",
                "x-content-type-options",
                "x-frame-options",
                "referrer-policy",
                "permissions-policy",
            ]:
                require(h.get(key) == bundle["headers"][key], "Review " + key + " on " + path)
        return b'id="newsletter-status"' in body and path in pages

    for attempt in range(12):
        try:
            check("/index.html")
            break
        except Stop:
            if attempt == 11:
                raise
            time.sleep(4)
    with ThreadPoolExecutor(max_workers=4) as pool:
        require(sum(pool.map(check, selected)) == 13, "Newsletter footer count")
    log("PASS 44 hosted pages, 13 disabled newsletter forms and", len(selected) - 44, "text assets")
    for path in [
        "/api/newsletter",
        "/api/applications",
        "/careers/",
        "/affiliate/",
        "/checkout.html",
        "/sitemap.xml",
        "/assets/qa-020f6.js",
    ]:
        code, _, _ = request(WEB, path + "?review=" + REVISION[:12])
        require(code == 404, "Expected disabled route " + path + " HTTP " + str(code))
    log("PASS newsletter, application, checkout, sitemap and previous test routes unavailable")


def run(mode, bundle, blobs, hosting):
    hosting.target()
    active = hosting.current()
    name, note = active
    log("Current staging version", name.rsplit("/", 1)[1])
    previous = (PREVIOUS, PREVIOUS_NOTE)
    if active == previous:
        hosting.check_previous()
        log("PASS previous staging release and rollback version", PREVIOUS.rsplit("/", 1)[1])
        if mode != "apply":
            log("Previous QA release is active. Website candidate is not deployed.")
            return
        name = hosting.draft(bundle, blobs)
        hosting.publish(previous, name, NOTE)
    else:
        require(note == NOTE, "Staging release differs from the expected baseline. No changes made")
        hosting.check_candidate(name, bundle)
        if mode == "rollback":
            hosting.check_previous()
            hosting.publish(active, PREVIOUS, PREVIOUS_NOTE)
            log("RESTORED previous staging QA release. Cloud Run permissions unchanged.")
            return
        log("Release already present. No writes.")
    acceptance(bundle)
    require(hosting.current() == (name, NOTE), "Hosting changed during verification")
    log("DONE staging Hosting and HTTP checks passed. No production changes or email.")
    log("https://" + WEB + "/")


if __name__ == "__main__":
    try:
        require(sys.version_info >= (3, 9), "Python 3.9 or later required")
        require(
            len(sys.argv) == 2 and sys.argv[1] in ("apply", "audit", "rollback", "check"),
            "Use check, audit, apply or rollback",
        )
        mode = sys.argv[1]
        log("PHASE1-023C", PROJECT, mode, "static website only")
        bundle, blobs = load_bundle(sys.argv[0])
        log("PASS local package integrity", REVISION[:12])
        if mode != "check":
            run(mode, bundle, blobs, Hosting())
    except (Exception, KeyboardInterrupt) as exc:
        log("HOLD", str(exc) if isinstance(exc, Stop) else type(exc).__name__)
        log("For read-only status run python3 ~/mbd-staging.zip audit")
        sys.exit(1)
