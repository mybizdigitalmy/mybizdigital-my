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


# Exercise the actual packaged Hosting guards, pagination and publish implementation.
deploy = env["deploy"]
active = old
posts = []
drift = False


def firebase(host, path, method="GET", body=None, token=None):
    global active
    assert host == deploy.API and token == "fixture"
    assert path.startswith("/v1beta1/")
    resource = path.removeprefix("/v1beta1/")
    if method == "POST":
        target = {b.SITE + "/releases?versionName=" + name: name for name in (new, old[0])}[
            resource
        ]
        active = (target, body["message"])
        posts.append(active)
        return {}
    assert method == "GET"
    if resource == deploy.RESOURCE:
        return {"name": resource, "defaultUrl": "https://" + b.WEB}
    if resource == deploy.RESOURCE + "/customDomains":
        return {}
    if resource == b.SITE + "/releases?pageSize=1":
        return {"releases": [{"version": {"name": active[0]}, "message": active[1]}]}
    name = resource.split("/files?")[0]
    assert name in (old[0], new)
    if name == resource:
        return {
            "status": "FINALIZED",
            "config": cfg if name == old[0] else cfg | {"rewrites": [env["RULE"]]},
        }
    inventory = files.copy()
    if name == new:
        inventory[env["ASSET"]] = "0" * 64 if drift else b.sha(env["JS"])
    offset = int(resource.split("pageToken=")[1]) if "pageToken=" in resource else 0
    result = {
        "files": [{"path": k, "hash": v} for k, v in list(inventory.items())[offset : offset + 75]]
    }
    if offset + 75 < len(inventory):
        result["nextPageToken"] = str(offset + 75)
    return result


deploy.request = firebase
deploy.cloud = lambda *args: b.P if args[0] == "config" else "fixture"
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
assert active[0] == new and grants
run("close")
assert active == old and not grants
fail = True
try:
    run("apply")
except b.c.Stop as e:
    assert "rejection check" in str(e)
else:
    raise AssertionError()
assert active == old and not grants
print(
    "PASS simulated activation, audit, repeated apply, close and rollback after failed HTTP probe"
)

assert posts == [(new, env["LABEL"]), old] * 2
h = env["NewsletterHosting"]()
for expected, name, label, drift in [
    (old, new, "wrong label", False),
    (old, "sites/other/versions/abc", env["LABEL"], False),
    (old, new, env["LABEL"], True),
    ((new, env["LABEL"]), old[0], old[1], False),
]:
    try:
        h.publish(expected, name, label)
    except (b.c.Stop, deploy.Stop):
        pass
    else:
        raise AssertionError("unexpected publication")
assert len(posts) == 4
print("PASS real publisher blocked incorrect label, project, asset hash and stale release")
