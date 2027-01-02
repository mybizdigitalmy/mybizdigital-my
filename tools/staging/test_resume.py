"""Simulate recovery with the original package. No Google calls."""

import contextlib
import io
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs

import deploy as d
import resume as recovery
from test_deploy import MockHosting, bundle, blobs, CANDIDATE

DRAFT = d.SITE + "/versions/earlier"


class PreviousAttempt(MockHosting):
    def __init__(self):
        super().__init__()
        self.paths = {}
        self.existing = dict(bundle["paths"])
        self.config = {"headers": [{"glob": "**", "headers": bundle["headers"]}]}
        self.partial = False
        self.persistent = False
        self.reads = 0
        self.extra = False

    def request(self, host, path, method="GET", body=None, token=None):
        url = path.removeprefix("/v1beta1/")
        if host == d.API and method == "GET":
            if url == d.SITE + "/versions?pageSize=25":
                return {
                    "versions": [{"name": d.PREVIOUS, "status": "FINALIZED"}],
                    "nextPageToken": "token=",
                }
            if url == d.SITE + "/versions?pageSize=25&pageToken=token%3D":
                return {"versions": [{"name": DRAFT, "status": "FINALIZED"}]}
            if url in (DRAFT, CANDIDATE):
                return {
                    "status": "FINALIZED",
                    "name": url,
                    "config": self.config,
                    "fileCount": "202",
                }
            if "/files?pageSize=75" in url:
                origin, query = url.split("?")
                start = int(parse_qs(query).get("pageToken", ["0"])[0])
                if start == 0:
                    self.reads += 1
                data = dict(self.existing if origin == DRAFT + "/files" else self.paths)
                if self.partial and self.reads == 1:
                    data.pop("/index.html")
                if self.persistent:
                    data["/index.html"] = "a" * 64
                if self.extra:
                    data["/foreign"] = "b" * 64
                entries = list(data.items())[start : start + 75]
                return {
                    "files": [
                        {"path": k.lstrip("/"), "hash": v, "status": "ACTIVE"} for k, v in entries
                    ],
                    "nextPageToken": str(start + 75) if start + 75 < len(data) else "",
                }
        if url == CANDIDATE + ":populateFiles":
            self.writes.append(path)
            self.paths.update(body["files"])
            return {
                "uploadUrl": "https://" + d.UPLOAD + "/upload/" + CANDIDATE + "/files",
                "uploadRequiredHashes": list(body["files"].values()),
            }
        return super().request(host, path, method, body, token)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.server = PreviousAttempt()
        self.enterContext(
            patch.object(
                d, "cloud", side_effect=lambda *a: d.PROJECT if a[0] == "config" else "fixture"
            )
        )
        self.enterContext(patch.object(d, "request", self.server.request))
        self.enterContext(patch.object(recovery, "request", self.server.request))
        self.enterContext(patch.object(recovery.time, "sleep"))
        self.log = self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.host = recovery.Recovery()

    def attempt(self, mode="apply"):
        recovery.execute(mode, bundle, blobs, self.host)

    def test_match_and_repeat(self):
        self.attempt()
        self.attempt()
        self.assertEqual(self.server.current, (DRAFT, d.NOTE))
        self.assertEqual(len(self.server.writes), 1)
        self.assertIn("/releases?", self.server.writes[0])

    def test_slow_inventory(self):
        self.server.partial = True
        self.attempt()
        self.assertEqual(self.server.current, (DRAFT, d.NOTE))
        self.assertEqual(len(self.server.writes), 1)

    def test_read_only_diagnostics(self):
        self.server.persistent = True
        self.attempt("audit")
        self.assertFalse(self.server.writes)
        self.assertIn("Changed /index.html", self.log.getvalue())

    def test_rebuild_when_incomplete(self):
        self.server.existing.pop("/robots.txt")
        self.attempt()
        self.assertEqual(self.server.current, (CANDIDATE, d.NOTE))
        self.assertEqual(self.server.paths, bundle["paths"])
        self.assertEqual(sum(p.endswith(":populateFiles") for p in self.server.writes), 5)

    def test_never_publish_changed_or_extra_file(self):
        for attr in ["persistent", "extra"]:
            setattr(self.server, attr, True)
            with self.assertRaises(d.Stop):
                self.attempt()
            self.assertFalse(any("/releases?" in p for p in self.server.writes))
            setattr(self.server, attr, False)

    def test_concurrent_change(self):
        self.server.existing.clear()
        self.server.drift = True
        with self.assertRaises(d.Stop):
            self.attempt()
        self.assertFalse(any("/releases?" in p for p in self.server.writes))

    def test_unknown_active_release(self):
        self.server.current = (CANDIDATE, "unrelated")
        with self.assertRaises(d.Stop):
            self.attempt()
        self.assertFalse(self.server.writes)


if __name__ == "__main__":
    unittest.main()
