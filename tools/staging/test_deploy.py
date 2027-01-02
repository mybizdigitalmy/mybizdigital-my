"""Run against an assembled archive. Simulated Hosting only, no network."""

import contextlib
import gzip
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import deploy as d

ARCHIVE = Path(sys.argv.pop(1))
with ZipFile(ARCHIVE) as z:
    d.BUNDLE_DIGEST = d.sha(z.read("bundle.json"))
    if z.read("__main__.py") != Path(d.__file__).read_bytes().replace(
        b"REPLACE_WITH_BUNDLE_DIGEST", d.BUNDLE_DIGEST.encode()
    ):
        raise ValueError("Archive source mismatch")
bundle, blobs = d.load_bundle(ARCHIVE)
CANDIDATE = d.SITE + "/versions/test"


class MockHosting:
    def __init__(self):
        self.current = (d.PREVIOUS, d.PREVIOUS_NOTE)
        self.old = {"/index.html": "a" * 64, "/assets/qa-020f6.js": "a" * 64}
        self.old.update({f"/asset{i}": "a" * 64 for i in range(186)})
        self.domains = []
        self.writes = []
        self.config = {}
        self.sent = set()
        self.drift = False
        self.wrong_headers = False

    def request(self, host, path, method="GET", body=None, token=None):
        if host == d.WEB:
            if token or method != "GET":
                raise AssertionError("Unexpected public request")
            url = path.split("?")[0]
            if url.endswith("/"):
                url += "index.html"
            if url not in bundle["paths"]:
                return 404, {}, b""
            return 200, bundle["headers"], gzip.decompress(blobs[bundle["paths"][url]])
        if token != "fixture":
            raise AssertionError("Missing test token")
        if method != "GET":
            self.writes.append(path)
        if host == d.UPLOAD:
            key = path.split("/")[-1]
            if d.sha(body) != key:
                raise AssertionError("Upload mismatch")
            self.sent.add(key)
            return {}
        if host != d.API:
            raise AssertionError("Network outside Hosting")
        url = path.removeprefix("/v1beta1/")
        if url == d.RESOURCE:
            return {"name": d.RESOURCE, "defaultUrl": "https://" + d.WEB}
        if url == d.RESOURCE + "/customDomains":
            return {"customDomains": self.domains}
        if url == d.SITE + "/releases?pageSize=1":
            return {
                "releases": [{"version": {"name": self.current[0]}, "message": self.current[1]}]
            }
        if url == d.PREVIOUS:
            return {
                "name": url,
                "fileCount": "188",
                "status": "FINALIZED",
                "config": {
                    "rewrites": [
                        {"glob": "/api/newsletter", "run": {"serviceId": "mbd-newsletter-020f"}}
                    ]
                },
            }
        if url.endswith("/files?pageSize=500"):
            files = self.old if url.startswith(d.PREVIOUS) else self.paths
            return {"files": [{"path": p, "hash": h} for p, h in files.items()]}
        if url == d.SITE + "/versions":
            return {"name": CANDIDATE, "status": "CREATED"}
        if url == CANDIDATE + ":populateFiles":
            self.paths = body["files"]
            return {
                "uploadUrl": "https://" + d.UPLOAD + "/upload/" + CANDIDATE + "/files",
                "uploadRequiredHashes": list(blobs),
            }
        if url == CANDIDATE + "?updateMask=status,config":
            if self.sent != set(blobs):
                raise AssertionError("Incomplete upload")
            self.config = body["config"]
            if self.wrong_headers:
                self.config["headers"] = []
            if self.drift:
                self.current = (d.SITE + "/versions/unrelated", "other release")
            return {}
        if url == CANDIDATE:
            return {"name": url, "status": "FINALIZED", "config": self.config}
        if url.startswith(d.SITE + "/releases?versionName="):
            self.current = (url.split("=")[1], body["message"])
            return {}
        raise AssertionError(url)


class DeployTests(unittest.TestCase):
    def setUp(self):
        self.api = MockHosting()
        self.enterContext(
            patch.object(
                d,
                "cloud",
                side_effect=lambda *args: d.PROJECT if args[0] == "config" else "fixture",
            )
        )
        self.enterContext(patch.object(d, "request", self.api.request))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.host = d.Hosting()

    def execute(self, mode):
        d.run(mode, bundle, blobs, self.host)

    def test_release_repeat_audit_restore(self):
        self.execute("audit")
        self.assertFalse(self.api.writes)
        self.execute("apply")
        self.assertEqual(self.api.current, (CANDIDATE, d.NOTE))
        self.assertEqual(set(self.api.config), {"headers"})
        writes = len(self.api.writes)
        self.execute("apply")
        self.execute("audit")
        self.assertEqual(len(self.api.writes), writes)
        self.execute("rollback")
        self.assertEqual(self.api.current, (d.PREVIOUS, d.PREVIOUS_NOTE))

    def test_wrong_project(self):
        with patch.object(d, "cloud", return_value="other"), self.assertRaises(d.Stop):
            d.Hosting()
        self.assertFalse(self.api.writes)

    def test_custom_domain(self):
        self.api.domains = ["example.invalid"]
        with self.assertRaises(d.Stop):
            self.execute("apply")
        self.assertFalse(self.api.writes)

    def test_unknown_baseline(self):
        self.api.current = (CANDIDATE, "other release")
        with self.assertRaises(d.Stop):
            self.execute("apply")
        self.assertFalse(self.api.writes)

    def test_competing_release(self):
        self.api.drift = True
        with self.assertRaises(d.Stop):
            self.execute("apply")
        self.assertFalse(any("/releases?" in p for p in self.api.writes))

    def test_header_drift(self):
        self.api.wrong_headers = True
        with self.assertRaises(d.Stop):
            self.execute("apply")
        self.assertFalse(any("/releases?" in p for p in self.api.writes))


if __name__ == "__main__":
    unittest.main()
