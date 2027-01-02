"""Activate public double opt-in on the pinned Firebase staging release only."""

import copy, gzip, json, re, secrets, sys, time
import base as b
import checks as c
import deploy, prior, resume, revision
from base import ok, log, load, sha, P, R, S, WEB, ENDPOINT

ORIGINAL = (b.SITE + "/versions/942fd302d409363a", deploy.NOTE)
ASSET = "/assets/newsletter.js"
JS = load("newsletter.js.gz")
SCRIPT = ["-e", load("newsletter.cjs").decode()]
LABEL = "Staging double opt-in " + sha(JS + SCRIPT[1].encode())[:16]
GRANT = [{"role": "roles/run.invoker", "members": ["allUsers"]}]
PUBLIC_KEY = load("sitekey").decode()
SECRETS = {
    "BREVO_API_KEY": "MBD_STAGING_BREVO_KEY",
    "TURNSTILE_SECRET": b.SECRET,
    "LIMIT_KEY": "MBD_STAGING_QUOTA_KEY",
}
VALUES = {"MBD_PROJECT": P, "MBD_MODE": "live", "TURNSTILE_SITE_KEY": PUBLIC_KEY}
RULE = {"glob": ENDPOINT, "run": {"serviceId": S, "region": R}}


def baseline(h):
    raw = load("bundle.json")
    ok(sha(raw) == resume.MANIFEST, "static manifest")
    bundle = json.loads(raw)
    old = ORIGINAL[0]
    detail = h.api(old)
    ok(detail["status"] == "FINALIZED" and resume.same_rules(detail, bundle), "static headers")
    paths = h.inventory(old)
    extras = {"/__/firebase/init.js", "/__/firebase/init.json"}
    ok(
        paths.keys() - bundle["paths"].keys() == extras
        and all(paths.get(k) == v for k, v in bundle["paths"].items()),
        "static file drift",
    )
    config = copy.deepcopy(detail["config"])
    config["rewrites"] = [RULE]
    paths[ASSET] = sha(JS)
    return config, paths


def candidate(h, name, config, paths):
    data = h.api(name)
    ok(data["status"] == "FINALIZED" and data["config"] == config, "newsletter routing or headers")
    ok(h.inventory(name) == paths, "newsletter file verification")
    log("PASS exact newsletter rewrite, staging headers and 204 files")


class NewsletterHosting(deploy.Hosting):
    """Permit only the verified newsletter release and its exact inverse."""

    inventory = resume.Recovery.inventory

    def publish(self, expected, name, message):
        target = (name, message)
        if expected == ORIGINAL and message == LABEL:
            newsletter = name
        elif expected[1] == LABEL and target == ORIGINAL:
            newsletter = expected[0]
        else:
            raise c.Stop("Unsupported newsletter release transition")
        ok(deploy.version(newsletter) != ORIGINAL[0], "Expected a distinct newsletter release")
        candidate(self, newsletter, *baseline(self))
        super().publish(expected, name, message)


def update(s, enable):
    ok(not b.grants(), "service must be private before revision change")
    template = copy.deepcopy(s["template"])
    a = template["containers"][0]
    values = (
        VALUES
        if enable
        else {
            "GCLOUD_PROJECT": P,
            "MBD_MODE": "qa-only",
            "MBD_SHA": secrets.token_hex(32),
            "MBD_END": "0",
        }
    )
    pins = SECRETS if enable else {b.SECRET: b.SECRET}
    a["args"] = SCRIPT if enable else ["-e", load("qa.cjs").decode()]
    a["env"] = [{"name": k, "value": v} for k, v in values.items()]
    for k, v in pins.items():
        a["env"].append({**prior.secret(v), "name": k})
    return revision.patch(s, template)


def verify(s, digest, opened):
    b.owns(s)
    ok(
        s.get("etag")
        and not s.get("reconciling")
        and not s.get("invokerIamDisabled")
        and s["ingress"] == "INGRESS_TRAFFIC_ALL"
        and not s.get("defaultUriDisabled")
        and s["latestCreatedRevision"] == s["latestReadyRevision"]
        and s["terminalCondition"]["state"] == "CONDITION_SUCCEEDED",
        "revision state",
    )
    (traffic,) = s["trafficStatuses"]
    (rule,) = s["traffic"]
    ok(
        traffic["percent"] == 100
        and not traffic.get("tag")
        and rule["type"] == "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
        and b.grants() == (GRANT if opened else []),
        "traffic or IAM",
    )
    t = s["template"]
    (a,) = t["containers"]
    ok(
        a["image"] == digest
        and a["command"] == ["node"]
        and a["args"] == SCRIPT
        and not a.get("volumeMounts")
        and not t.get("volumes")
        and t["serviceAccount"] == c.RUNTIME,
        "runtime drift",
    )
    ok(
        t["timeout"] == "30s"
        and t["maxInstanceRequestConcurrency"] == 1
        and t["scaling"]["maxInstanceCount"] == 1
        and not t["scaling"].get("minInstanceCount"),
        "scaling",
    )
    net = t["vpcAccess"]
    (iface,) = net["networkInterfaces"]
    ok(
        net["egress"] == "ALL_TRAFFIC"
        and iface["network"].split("/")[-1] == b.network.net
        and iface["subnetwork"].split("/")[-1] == b.network.sub,
        "network",
    )
    env = {e["name"]: e for e in a["env"]}
    ok(
        len(env) == len(a["env"]) == len(VALUES) + len(SECRETS)
        and all(env[k]["value"] == v for k, v in VALUES.items()),
        "environment",
    )
    for k, v in SECRETS.items():
        ref = env[k]["valueSource"]["secretKeyRef"]
        ok(prior.ref(ref["secret"], v) and str(ref["version"]) == "1", "secret pin")
    ok(s["uri"].startswith("https://" + S + "-"), "service URL")
    return s["uri"][8:]


def ready(host, private=False):
    headers = {}
    if private:
        ok(b.request(host, ENDPOINT)[0] in (401, 403), "anonymous access before activation")
        headers["Authorization"] = "Bearer " + c.cli(
            "auth", "print-identity-token", "--project=" + P
        )
    deadline = time.monotonic() + 130
    last = None
    while True:
        code, h, raw = b.request(host, ENDPOINT, headers=headers)
        if (
            code == 200
            and "application/json" in h.get("content-type", "")
            and json.loads(raw)
            == {"status": "staging-newsletter", "sitekey": PUBLIC_KEY, "supervised": False}
        ):
            log("PASS staging service readiness, list 4 and template 5 startup checks")
            return
        reason = h.get("x-newsletter-check", "")
        if not re.fullmatch(
            r"configuration|identity|provider|(?:list|template)-(?:settings|link|connection|response|[1-5][0-9]{2})",
            reason,
        ):
            reason = "HTTP " + str(code)
        if reason != last:
            log("Waiting for readiness", reason)
            last = reason
        if (
            reason
            in (
                "configuration",
                "list-settings",
                "template-settings",
                "template-link",
                "list-401",
                "template-401",
                "list-403",
                "template-403",
            )
            or time.monotonic() >= deadline
        ):
            raise c.Stop("newsletter check " + reason)
        time.sleep(5)


def smoke():
    ready(WEB)
    status, headers, data = b.request(WEB, ASSET)
    if headers.get("content-encoding") == "gzip":
        data = gzip.decompress(data)
    ok(status == 200 and data == gzip.decompress(JS), "served newsletter script")
    for origin, consent, expected in [
        ("https://other.invalid", False, 403),
        ("https://" + WEB, False, 400),
        ("https://" + WEB, True, 400),
    ]:
        status, _, _ = b.request(
            WEB,
            ENDPOINT,
            "POST",
            {"email": "probe@example.invalid", "consent": consent},
            headers={"Origin": origin},
        )
        ok(status == expected, "rejection check HTTP " + str(status))
    log(
        "PASS hosted client and rejections for origin, consent and missing proof. No test email sent."
    )


def close(h):
    s = b.service()
    b.owns(s)
    a = s["template"]["containers"][0]
    ok(a["args"] in (SCRIPT, ["-e", load("qa.cjs").decode()]), "unknown service revision")
    b.close()
    current = h.current()
    if current != ORIGINAL:
        ok(current[1] == LABEL, "unrelated Hosting release left unchanged")
        candidate(h, current[0], *baseline(h))
        h.publish(current, *ORIGINAL)
    s = b.service()
    b.owns(s)
    digest = prior.pinned()
    a = s["template"]["containers"][0]
    if a["args"] == SCRIPT:
        ok(
            a["image"] == digest and s["template"]["serviceAccount"] == c.RUNTIME,
            "recovery identity",
        )
        s = update(s, False)
    b.validate(s, digest)
    log("DONE static staging restored and newsletter private")


def run(mode):
    ok(mode in ("audit", "apply", "close"), "use audit, apply or close")
    h = NewsletterHosting()
    h.target()
    if mode == "close":
        return close(h)
    digest = b.runtime()
    config, paths = baseline(h)
    current = h.current()
    s = b.service()
    if current[1] == LABEL:
        candidate(h, current[0], config, paths)
        verify(s, digest, True)
        ready(WEB) if mode == "audit" else smoke()
        log("DONE staging newsletter already active")
        return
    ok(current == ORIGINAL, "unexpected staging release")
    b.validate(s, digest)
    if mode == "audit":
        log("DONE original static staging active, newsletter disabled")
        return
    log("Opening worldwide staging signup. Real confirmation emails, staging list 4 only.")
    try:
        s = update(s, True)
        host = verify(s, digest, False)
        ready(host, True)
        name = b.stage(
            ORIGINAL[0],
            config,
            {k: v for k, v in paths.items() if not k.startswith("/__/")},
            {sha(JS): JS},
        )
        b.fb(name + "?updateMask=status,config", "PATCH", {"status": "FINALIZED", "config": config})
        candidate(h, name, config, paths)
        ok(h.current() == ORIGINAL, "staging release drift")
        b.public(True, s["etag"])
        ready(host)
        h.publish(ORIGINAL, name, LABEL)
        smoke()
        verify(b.service(), digest, True)
        log("DONE public staging signup active at https://" + WEB + "/ | Production unchanged")
    except BaseException:
        log("Checking rollback. If disconnected run python3 ~/mbd-newsletter-v3.zip close")
        close(h)
        raise


if __name__ == "__main__":
    try:
        run(sys.argv[1] if len(sys.argv) == 2 else "audit")
    except BaseException as exc:
        log("HOLD", str(exc) if isinstance(exc, (c.Stop, deploy.Stop)) else type(exc).__name__)
        log("Read-only status: python3 ~/mbd-newsletter-v3.zip audit")
        sys.exit(1)
