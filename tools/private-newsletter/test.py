"""Exercise the actual zip with local fixtures. No real account, provider or cloud operations."""

import sys, zipfile, subprocess, json, base64, io, contextlib, os, copy
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path

archive = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(archive))
sys.argv[0] = str(archive)
g = {"__name__": "testing"}
with zipfile.ZipFile(archive) as z:
    exec(z.read("__main__.py"), g)
subprocess.run(
    ["node", "-r", str(Path(__file__).with_name("test.cjs").resolve()), "-e", g["SCRIPT"]],
    env={"PATH": os.environ["PATH"], "TURNSTILE_SITE_KEY": g["SITEKEY"]},
    check=True,
)
c = g["c"]
prior = g["prior"]
for name in ("iam", "read", "private"):
    setattr(prior, name, lambda: None)
prior.pinned = lambda: "image"
prior.inspect = lambda *a: "attached"
g["network"].audit = lambda: None
c.cli = lambda *a: "placeholder"
c.policy = lambda: {"bindings": []}
writes = []
records = {}
grants = {}


def cloud(*args):
    if args[:2] == ("secrets", "get-iam-policy"):
        return {"bindings": grants.get(args[2], [])}
    return {}


c.cloud = cloud


def grant(args, **opts):
    assert args[:3] == ["gcloud", "secrets", "add-iam-policy-binding"]
    assert args[3] in g["PINS"].values() and args[4] == "--member=" + g["MEMBER"]
    grants[args[3]] = [{"role": "roles/secretmanager.secretAccessor", "members": [g["MEMBER"]]}]
    writes.append(args[3])
    return SimpleNamespace(returncode=0)


def result(data):
    return 200, json.dumps(data).encode()


def http(host, path, headers, body=None, method="GET"):
    if host.endswith(".run.app"):
        if not headers:
            return 403, b""
        if path == "/api/newsletter":
            return 404, b""
        return result({"status": "ready", "delivery": False})
    if method == "POST":
        data = json.loads(body)
        writes.append(path)
        if host == g["IDENTITY"]:
            records[path + "/" + g["SA"]] = {
                **data["serviceAccount"],
                "projectId": g["P"],
                "email": g["SA"],
            }
            return result(records[path + "/" + g["SA"]])
        if host == g["STORE"]:
            if "?secretId=" in path:
                p = path.replace("?secretId=", "/")
                records[p] = data
                records[p + "/versions?pageSize=2"] = {}
                return result(data)
            p = path.split(":")[0]
            v = {"name": p + "/versions/1", "state": "ENABLED"}
            records[p + "/versions?pageSize=2"] = {"versions": [v]}
            return result(v)
        assert path == g["ROOT"] + "?serviceId=" + g["SERVICE"]
        s = {
            **data,
            "name": g["TARGET"][4:],
            "uri": "https://mbd-newsletter-023-fixture.run.app",
            "latestCreatedRevision": "rev",
            "latestReadyRevision": "rev",
            "terminalCondition": {"state": "CONDITION_SUCCEEDED"},
            "traffic": [{"type": "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"}],
            "trafficStatuses": [{"percent": 100}],
        }
        records[g["TARGET"]] = s
        return result(
            {"name": "projects/" + g["P"] + "/locations/" + g["R"] + "/operations/id", "done": True}
        )
    if "releases?" in path:
        return result({"releases": [{"version": {"name": g["RELEASE"]}}]})
    if path.endswith("/customDomains"):
        return result({})
    if path.endswith("020f"):
        return result({"latestReadyRevision": "mbd-newsletter-020f-00015-dkr"})
    if path.endswith(":access"):
        assert path.endswith("MBD_STAGING_TURNSTILE_KEY/versions/1:access")
        return result({"payload": {"data": base64.b64encode(b"t" * 40).decode()}})
    return result(records[path]) if path in records else (404, b"")


class FixtureConnection:
    def __init__(self, host, timeout):
        self.host = host
        assert timeout == 55

    def request(self, method, path, body, headers):
        self.status, self.data = http(self.host, path, headers, body, method)

    def getresponse(self):
        return self

    def read(self, limit):
        return self.data[:limit]

    def close(self):
        pass


def must_stop(fn):
    try:
        fn()
    except c.Stop:
        return
    raise AssertionError("expected hold")


key = "xkeysib-" + "z" * 40
with patch("http.client.HTTPSConnection", FixtureConnection), patch("subprocess.run", grant), patch("time.sleep"), patch.object(
    sys.stdin, "isatty", return_value=True
), patch(
    "getpass.getpass", side_effect=["", "aaaaaa", key, key[-6:], key]
), contextlib.redirect_stdout(
    io.StringIO()
) as logs:
    run = g["run"]
    run(False)
    must_stop(lambda: run(True))
    must_stop(lambda: run(True))
    assert not writes
    original = g["create"]

    def interrupt(image):
        raise c.Stop("interruption")

    g["create"] = interrupt
    must_stop(lambda: run(True))
    assert len(writes) == 10
    g["create"] = original
    run(True)
    run(False)
    run(True)
    assert len(writes) == 11 and "DONE private verification passed" in logs.getvalue()
    assert key not in logs.getvalue() and key not in str(records)
    service = records[g["TARGET"]]
    for field, val in [("invokerIamDisabled", True), ("labels", {})]:
        must_stop(lambda: g["validate"]({**service, field: val}, "image"))
    must_stop(lambda: g["api"](g["RUN"], g["TARGET"], {}))
    must_stop(lambda: g["api"](g["HOSTING"], "/releases", {}))
print(
    "PASS audit, blank input, suffix mismatch, interrupted setup, repeat apply, IAM and write guards"
)
