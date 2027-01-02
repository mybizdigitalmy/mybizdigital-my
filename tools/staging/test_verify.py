"""Test the guarded release against the existing Hosting fixture and paginated file lists."""

import contextlib
import io
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs

import deploy as d
from test_deploy import MockHosting, bundle
import verify as v


class TwoDrafts(MockHosting):
    def __init__(self, pair=v.APP_LINKS):
        super().__init__()
        self.extra = {k: ("a" if i == 0 else "b") * 64 for i, k in enumerate(sorted(pair))}
        self.old.pop("/asset0")
        self.old.pop("/asset1")
        self.old.update(self.extra)
        self.data = {key: {**bundle["paths"], **self.extra} for key in v.DRAFTS}
        self.drift = False
        self.rewrite = False

    def request(self, host, path, method="GET", body=None, token=None):
        if host == d.API and method == "GET":
            url = path.removeprefix("/v1beta1/")
            if url in self.data:
                config = {"headers": [{"glob": "**", "headers": bundle["headers"]}]}
                if self.rewrite:
                    config["rewrites"] = [{"glob": "**"}]
                return {
                    "name": url,
                    "fileCount": str(len(self.data[url])),
                    "status": "FINALIZED",
                    "config": config,
                }
            if "/files?pageSize=75" in url:
                origin, query = url.split("?")
                start = int(parse_qs(query).get("pageToken", ["0"])[0])
                entries = list(self.data[origin.removesuffix("/files")].items())
                if self.drift:
                    self.current = (d.SITE + "/versions/unrelated", "new release")
                return {
                    "files": [
                        {"path": k, "hash": h, "status": "ACTIVE"}
                        for k, h in entries[start : start + 75]
                    ],
                    "nextPageToken": str(start + 75) if start + 75 < len(entries) else "",
                }
        return super().request(host, path, method, body, token)


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.server = TwoDrafts()
        self.log = self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(
            patch.object(
                d,
                "cloud",
                side_effect=lambda *args: d.PROJECT if args[0] == "config" else "fixture",
            )
        )
        self.enterContext(
            patch.object(d, "request", side_effect=lambda *a, **k: self.server.request(*a, **k))
        )
        self.host = v.Verifier()

    def execute(self, mode="apply"):
        v.execute(mode, bundle, self.host)

    def held(self):
        with self.assertRaises(d.Stop):
            self.execute()
        self.assertFalse(self.server.writes)

    def test_apply_repeat_audit_rollback(self):
        self.execute("audit")
        self.assertFalse(self.server.writes)
        self.execute()
        self.execute()
        self.execute("audit")
        self.assertEqual(self.server.current, (v.DRAFTS[1], d.NOTE))
        self.assertEqual(len(self.server.writes), 1)
        self.execute("rollback")
        self.assertEqual(self.server.current, v.BASELINE)
        self.assertEqual(len(self.server.writes), 2)
        self.assertTrue(all("/releases?versionName=" in p for p in self.server.writes))

    def test_init_pair(self):
        self.server = TwoDrafts(v.FIREBASE_INIT)
        self.execute()
        self.assertEqual(self.server.current, (v.DRAFTS[1], d.NOTE))

    def test_unknown_even_when_stable(self):
        self.server = TwoDrafts(("/other.js", "/other.html"))
        self.held()
        self.assertIn("/other.js", self.log.getvalue())

    def test_changed_from_prior(self):
        self.server.old[next(iter(self.server.extra))] = "c" * 64
        self.held()

    def test_different_between_drafts(self):
        self.server.data[v.DRAFTS[0]][next(iter(self.server.extra))] = "c" * 64
        self.held()

    def test_missing_page(self):
        self.server.data[v.DRAFTS[1]].pop("/index.html")
        self.held()

    def test_modified_script(self):
        self.server.data[v.DRAFTS[0]]["/assets/enquiries.js"] = "0" * 64
        self.held()

    def test_third_extra(self):
        self.server.data[v.DRAFTS[1]]["/unexpected"] = "c" * 64
        self.held()

    def test_drift(self):
        self.server.drift = True
        self.held()

    def test_backend_route(self):
        self.server.rewrite = True
        self.held()

    def test_draft_creation_forbidden(self):
        with self.assertRaises(d.Stop):
            self.host.api(d.SITE + "/versions", "POST", {"status": "CREATED"})
        self.assertFalse(self.server.writes)


if __name__ == "__main__":
    unittest.main()
