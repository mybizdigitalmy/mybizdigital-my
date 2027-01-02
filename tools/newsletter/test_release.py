"""Run against the packaged entry point with no network or gcloud."""

import sys, json, zipfile, gzip

archive = sys.argv[1]
sys.argv[0] = archive
sys.path.insert(0, archive)
with zipfile.ZipFile(archive) as f:
    env = {"__name__": "test"}
    exec(f.read("__main__.py"), env)
    bundle = json.loads(f.read("bundle.json"))
b = env["b"]
old = env["ORIGINAL"]
new = b.SITE + "/versions/abc123"
files = bundle["paths"] | {"/__/firebase/init.js": "a" * 64, "/__/firebase/init.json": "b" * 64}
cfg = {"headers": [{"glob": "**", "headers": bundle["headers"]}]}


class Hosting:
    active = old

    def target(self):
        pass

    def api(self, name):
        return {
            "status": "FINALIZED",
            "config": cfg if name == old[0] else cfg | {"rewrites": [env["RULE"]]},
        }

    def inventory(self, name):
        return files.copy() if name == old[0] else files | {env["ASSET"]: b.sha(env["JS"])}

    def current(self):
        return self.active

    def publish(self, expected, name, label):
        assert self.active == expected
        self.active = (name, label)


h = Hosting()
env["resume"].Recovery = lambda: h
b.runtime = env["prior"].pinned = lambda: "digest"
b.c.cli = lambda *a: "dummy"
s = dict(
    name=b.TARGET[4:],
    labels={b.MARK: "synthetic"},
    etag="a",
    ingress="INGRESS_TRAFFIC_ALL",
    latestCreatedRevision=b.S + "-abc",
    latestReadyRevision=b.S + "-abc",
    terminalCondition={"state": "CONDITION_SUCCEEDED"},
    trafficStatuses=[{"percent": 100}],
    traffic=[{"type": "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"}],
    uri="https://" + b.S + "-test.run.app",
    template=dict(
        timeout="30s",
        serviceAccount=b.c.RUNTIME,
        maxInstanceRequestConcurrency=1,
        scaling={"maxInstanceCount": 1},
        vpcAccess={
            "egress": "ALL_TRAFFIC",
            "networkInterfaces": [dict(network=b.network.net, subnetwork=b.network.sub)],
        },
        containers=[dict(command=["node"], args=["-e", b.load("qa.cjs").decode()], image="digest")],
    ),
)
b.service = lambda: s
grants = []
b.grants = lambda: grants


def public(enable, *args):
    grants[:] = env["GRANT"] if enable else []


def revision(service, template):
    service["template"] = template
    return service


env["revision"].patch = revision
b.public = public
b.fb = lambda *args: None
b.stage = lambda *args: new
fail = False


def request(host, path, method="GET", body=None, headers=None):
    if path == env["ASSET"]:
        return 200, {}, gzip.decompress(env["JS"])
    if method == "POST":
        assert body["email"].endswith(".invalid") and "X-Turnstile-Token" not in headers
        return (503 if fail else 400 if headers["Origin"] == "https://" + b.WEB else 403), {}, b""
    if not grants and not headers:
        return 403, {}, b""
    return (
        200,
        {"content-type": "application/json"},
        json.dumps(
            {"status": "staging-newsletter", "sitekey": env["PUBLIC_KEY"], "supervised": False}
        ).encode(),
    )


b.request = request
env["update"](s, False)
run = env["run"]
run("audit")
run("apply")
run("audit")
run("apply")
assert h.active[0] == new and grants
run("close")
assert h.active == old and not grants
fail = True
try:
    run("apply")
except b.c.Stop as e:
    assert "rejection check" in str(e)
else:
    raise AssertionError()
assert h.active == old and not grants
print(
    "PASS simulated activation, audit, repeated apply, close and rollback after failed HTTP probe"
)
