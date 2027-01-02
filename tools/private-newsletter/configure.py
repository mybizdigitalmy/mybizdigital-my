"""Private customer newsletter preflight. No release, public access or email."""

import base64, getpass, http.client, json, re, secrets, sys, time, warnings, zipfile
import checks as c, network, prior
from checks import PROJECT as P, NUMBER as N, REGION as R, require as check, Stop

SERVICE = "mbd-newsletter-023"
ACCOUNT = "mbd-newsletter-prod"
SA = ACCOUNT + "@" + P + ".iam.gserviceaccount.com"
MEMBER = "serviceAccount:" + SA
DESCRIPTION = "Private MyBizDigital customer newsletter checks"
TAG = {"mbd-purpose": "customer-newsletter-check"}
ROOT = "/v2/projects/" + P + "/locations/" + R + "/services"
TARGET = ROOT + "/" + SERVICE
SM = "/v1/projects/" + P + "/secrets"
IAM = "/v1/projects/" + P + "/serviceAccounts"
RUN = "run.googleapis.com"
STORE = "secretmanager.googleapis.com"
IDENTITY = "iam.googleapis.com"
HOSTING = "firebasehosting.googleapis.com"
RELEASE = "sites/" + P + "/versions/a5b1b688d81d3566"
KEY = "MBD_PROD_BREVO_KEY"
QUOTA = "MBD_PROD_QUOTA_KEY"
TURN = "MBD_PROD_TURNSTILE_KEY"
PINS = {"BREVO_API_KEY": KEY, "LIMIT_KEY": QUOTA, "TURNSTILE_SECRET": TURN}
with zipfile.ZipFile(sys.argv[0]) as z:
    SCRIPT = z.read("verify.cjs").decode()
    SITEKEY = z.read("sitekey").decode()
VALUES = {
    "MBD_MODE": "verify",
    "MBD_PROJECT": P,
    "CUSTOMER_ORIGIN": "https://mybizdigital.my",
    "TURNSTILE_SITE_KEY": SITEKEY,
}


def log(*args):
    print(*args, flush=True)


def request_https(host, path, headers, body=None, method="GET"):
    conn = http.client.HTTPSConnection(host, timeout=55)
    try:
        conn.request(method, path, body, headers=headers)
        r = conn.getresponse()
        return r.status, r.read(2097152)
    finally:
        conn.close()


def api(host, path, body=None, optional=False):
    check(host in (RUN, STORE, IDENTITY, HOSTING), "unknown destination")
    if body is not None:
        allowed = {(RUN, ROOT + "?serviceId=" + SERVICE), (IDENTITY, IAM)}
        for k in PINS.values():
            allowed.update([(STORE, SM + "?secretId=" + k), (STORE, SM + "/" + k + ":addVersion")])
        check((host, path) in allowed, "write scope")
    headers = {
        "Authorization": "Bearer " + c.cli("auth", "print-access-token", "--project=" + P),
        "X-Goog-User-Project": P,
        "Content-Type": "application/json",
    }
    status, raw = request_https(
        host,
        path,
        headers,
        json.dumps(body).encode() if body is not None else None,
        "POST" if body is not None else "GET",
    )
    if optional and status == 404:
        return None
    check(200 <= status < 300, host + " " + path.split("?")[0] + " HTTP " + str(status))
    return json.loads(raw)


def site():
    release = api(HOSTING, "/v1beta1/sites/" + P + "/releases?pageSize=1")["releases"][0]
    check(release["version"]["name"] == RELEASE, "unexpected Hosting release")
    check(
        not api(HOSTING, "/v1beta1/projects/" + N + "/sites/" + P + "/customDomains").get(
            "customDomains"
        ),
        "review custom domains before setup",
    )
    qa = api(RUN, ROOT + "/mbd-newsletter-020f")
    check(
        qa["latestReadyRevision"].split("/")[-1] == "mbd-newsletter-020f-00015-dkr"
        and not qa.get("reconciling"),
        "test revision changed",
    )
    log("PASS existing Hosting release and public test revision")


def account(create=False):
    a = api(IDENTITY, IAM + "/" + SA, optional=True)
    if a is None and create:
        log("Creating dedicated verifier identity without project roles")
        a = api(
            IDENTITY,
            IAM,
            {
                "accountId": ACCOUNT,
                "serviceAccount": {"displayName": DESCRIPTION, "description": DESCRIPTION},
            },
        )
        time.sleep(8)
    if a is None:
        return False
    check(
        a["email"] == SA
        and a["projectId"] == P
        and not a.get("disabled")
        and a.get("description") == DESCRIPTION
        and a.get("displayName") == DESCRIPTION,
        "unexpected service identity",
    )
    check(not c.grants(c.policy(), MEMBER), "unexpected direct project role")
    check(
        not c.cloud("iam", "service-accounts", "get-iam-policy", SA).get("bindings"),
        "service account impersonation grants",
    )
    check(
        not c.cloud(
            "iam", "service-accounts", "keys", "list", "--iam-account=" + SA, "--managed-by=user"
        ),
        "user-managed keys",
    )
    return True


def secret_state(k):
    check(k in PINS.values(), "secret scope")
    path = SM + "/" + k
    s = api(STORE, path, optional=True)
    if s is None:
        return "absent"
    check(
        s.get("labels") == TAG
        and s["replication"].get("userManaged", {}).get("replicas") == [{"location": R}],
        "unrecognised secret " + k,
    )
    policy = c.cloud("secrets", "get-iam-policy", k).get("bindings", [])
    binding = [{"role": "roles/secretmanager.secretAccessor", "members": [MEMBER]}]
    check(policy in ([], binding), "review direct grants on " + k)
    v = api(STORE, path + "/versions?pageSize=2")
    versions = v.get("versions", [])
    if not versions:
        check(not policy and not v.get("nextPageToken"), "empty secret drift")
        return "empty"
    check(
        len(versions) == 1
        and versions[0]["name"].endswith("/versions/1")
        and versions[0]["state"] == "ENABLED"
        and not v.get("nextPageToken"),
        "version drift " + k,
    )
    return "ready" if policy else "unbound"


def provision(k, state, value):
    check(k in PINS.values() and secret_state(k) == state, "secret changed")
    if state == "ready":
        return
    if state == "absent":
        api(
            STORE,
            SM + "?secretId=" + k,
            {"labels": TAG, "replication": {"userManaged": {"replicas": [{"location": R}]}}},
        )
        check(secret_state(k) == "empty", "secret creation")
    if state in ("empty", "absent"):
        check(value and re.fullmatch(rb"[!-~]{32,512}", value), "invalid credential")
        result = api(
            STORE,
            SM + "/" + k + ":addVersion",
            {"payload": {"data": base64.b64encode(value).decode()}},
        )
        check(result["name"].endswith("/versions/1"), "unexpected secret version")
    check(secret_state(k) == "unbound", "secret policy changed")
    # The CLI reads the policy and updates it with its etag. No project-level grant.
    import subprocess

    op = subprocess.run(
        [
            "gcloud",
            "secrets",
            "add-iam-policy-binding",
            k,
            "--member=" + MEMBER,
            "--role=roles/secretmanager.secretAccessor",
            "--project=" + P,
            "--quiet",
            "--format=none",
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=90,
    )
    check(
        op.returncode == 0 and secret_state(k) == "ready",
        "secret IAM pending for " + k + "; run audit",
    )
    log("PASS dedicated version and access for", k)


def inputs(states):
    values = {}
    if states[KEY] in ("absent", "empty"):
        check(sys.stdin.isatty(), "use an interactive Cloud Shell terminal")
        log("Use the saved MyBizDigital-Production-Newsletter key, never the staging key.")
        log("Both entries are hidden. Empty input cancels before writes.")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            tail = getpass.getpass("READY 1/2 | Enter only the last six characters (hidden): ")
            check(re.fullmatch("[!-~]{6}", tail), "cancelled or invalid suffix")
            key = getpass.getpass("READY 2/2 | Enter the full customer API key (hidden): ")
            check(
                re.fullmatch(r"xkeysib-[!-~]{24,504}", key)
                and secrets.compare_digest(key[-6:], tail),
                "cancelled or key mismatch",
            )
            values[KEY] = key.encode()
    if states[TURN] in ("absent", "empty"):
        log("Copying the approved shared widget secret in memory from its pinned version")
        data = api(STORE, SM + "/MBD_STAGING_TURNSTILE_KEY/versions/1:access")
        values[TURN] = base64.b64decode(data["payload"]["data"], validate=True)
        check(re.fullmatch(rb"[!-~]{32,512}", values[TURN]), "widget binding")
    if states[QUOTA] in ("absent", "empty"):
        values[QUOTA] = secrets.token_hex(32).encode()
    return values


def spec(image):
    env = [{"name": k, "value": v} for k, v in VALUES.items()]
    env.extend({**prior.secret(v), "name": k} for k, v in PINS.items())
    return {
        "labels": TAG,
        "ingress": "INGRESS_TRAFFIC_ALL",
        "invokerIamDisabled": False,
        "template": {
            "serviceAccount": SA,
            "scaling": {"minInstanceCount": 0, "maxInstanceCount": 1},
            "maxInstanceRequestConcurrency": 1,
            "timeout": "30s",
            "vpcAccess": prior.VPC,
            "containers": [
                {
                    "image": image,
                    "command": ["node"],
                    "args": ["-e", SCRIPT],
                    "env": env,
                    "resources": {"limits": {"cpu": "1", "memory": "512Mi"}, "cpuIdle": True},
                }
            ],
        },
    }


def create(image):
    check(api(RUN, TARGET, optional=True) is None, "existing service; audit first")
    log("Creating IAM-protected verifier only. No Hosting, public invoker or mail.")
    op = api(RUN, ROOT + "?serviceId=" + SERVICE, spec(image))
    name = op["name"]
    check(
        re.fullmatch(
            "projects/(" + P + "|" + N + ")/locations/" + R + "/operations/[a-zA-Z0-9_.-]+", name
        ),
        "operation identity",
    )
    for _ in range(80):
        if op.get("done"):
            break
        time.sleep(5)
        op = api(RUN, "/v2/" + name)
    check(op.get("done") and not op.get("error"), "private creation pending or failed; run audit")
    return api(RUN, TARGET)


def validate(s, image):
    check(
        s["name"] in (TARGET[4:], TARGET[4:].replace(P, N))
        and s.get("labels", {}).get("mbd-purpose") == TAG["mbd-purpose"]
        and not s.get("invokerIamDisabled")
        and not s.get("defaultUriDisabled")
        and s.get("ingress") == "INGRESS_TRAFFIC_ALL",
        "unexpected service or IAM enforcement",
    )
    check(
        not c.cloud("run", "services", "get-iam-policy", SERVICE, c.REGION_ARG).get("bindings"),
        "unexpected service grants",
    )
    check(
        not s.get("reconciling")
        and s["terminalCondition"]["state"] == "CONDITION_SUCCEEDED"
        and s["latestReadyRevision"] == s["latestCreatedRevision"],
        "revision not ready",
    )
    (traffic,) = s["trafficStatuses"]
    (rule,) = s["traffic"]
    check(
        traffic["percent"] == 100
        and not traffic.get("tag")
        and rule["type"] == "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
        and traffic.get("revision", s["latestReadyRevision"]).split("/")[-1]
        == s["latestReadyRevision"].split("/")[-1],
        "traffic",
    )
    t = s["template"]
    check(
        t["serviceAccount"] == SA
        and not t.get("volumes")
        and t["timeout"] == "30s"
        and t["maxInstanceRequestConcurrency"] == 1
        and t["scaling"]["maxInstanceCount"] == 1
        and not t["scaling"].get("minInstanceCount")
        and not s.get("scaling", {}).get("minInstanceCount"),
        "runtime limits",
    )
    (a,) = t["containers"]
    check(
        a["image"] == image
        and a["command"] == ["node"]
        and a["args"] == ["-e", SCRIPT]
        and not a.get("volumeMounts")
        and a["resources"].get("cpuIdle", True),
        "image or command drift",
    )
    env = {v["name"]: v for v in a["env"]}
    check(
        len(env) == len(a["env"]) == len(VALUES) + len(PINS)
        and all(env[k]["value"] == v for k, v in VALUES.items()),
        "runtime mode",
    )
    for k, v in PINS.items():
        ref = env[k]["valueSource"]["secretKeyRef"]
        check(prior.ref(ref["secret"], v) and str(ref["version"]) == "1", "secret version")
    net = t["vpcAccess"]
    (iface,) = net["networkInterfaces"]
    check(
        net["egress"] == "ALL_TRAFFIC"
        and not net.get("connector")
        and not iface.get("tags")
        and iface["network"].split("/")[-1] == network.net
        and iface["subnetwork"].split("/")[-1] == network.sub,
        "network drift",
    )
    check(
        re.fullmatch("https://" + SERVICE + r"-[a-z0-9.-]+\.run\.app", s["uri"]),
        "unexpected service URL",
    )
    return s["uri"][8:]


def probe(host):
    path = "/private-check"
    check(request_https(host, path, {})[0] in (401, 403), "anonymous access review")
    log("PASS anonymous access denied")
    auth = {"Authorization": "Bearer " + c.cli("auth", "print-identity-token", "--project=" + P)}
    check(request_https(host, "/api/newsletter", auth)[0] == 404, "newsletter route must be disabled")
    for _ in range(14):
        status, raw = request_https(host, path, auth)
        check(status in (200, 503), "private check HTTP " + str(status))
        try:
            d = json.loads(raw)
        except ValueError:
            d = {}
        if status == 200 and d == {"status": "ready", "delivery": False}:
            log("PASS runtime identity, customer list 3, active template 5, sender and DOI link")
            return
        result = d.get("status", "startup")
        if not re.fullmatch(
            "bindings|identity|startup|(?:list|template)-(?:settings|link|connection|[0-9]{3})",
            result,
        ):
            result = "unknown"
        check(
            result
            in (
                "identity",
                "startup",
                "list-connection",
                "template-connection",
                "list-503",
                "template-503",
            ),
            "private provider check " + result,
        )
        time.sleep(5)
    raise Stop("readiness pending; run audit")


def run(apply):
    log("PHASE1-024E", P, R, "apply" if apply else "read-only audit")
    prior.iam()
    image = prior.pinned()
    check(prior.inspect(prior.read(), image) == "attached", "private reference")
    prior.private()
    network.audit()
    site()
    s = api(RUN, TARGET, optional=True)
    exists = account()
    states = {k: secret_state(k) for k in PINS.values()}
    for k, state in states.items():
        log(k, state)
    check(exists or all(v == "absent" for v in states.values()), "orphaned customer resources")
    if s is None and not apply:
        log("AUDIT private service absent. No changes.")
        return
    if s is None:
        values = inputs(states)
        if not exists:
            check(account(True), "identity unavailable")
        for k, state in states.items():
            provision(k, state, values.pop(k, None))
        time.sleep(18)
        site()
        s = create(image)
    else:
        check(exists and all(v == "ready" for v in states.values()), "incomplete configuration")
    probe(validate(s, image))
    site()
    log("DONE private verification passed. Customer delivery disabled. No website changes.")


if __name__ == "__main__":
    try:
        check(sys.argv[1:] in (["apply"], ["audit"]), "use apply or audit")
        run(sys.argv[1] == "apply")
    except BaseException as exc:
        log("HOLD", str(exc) if isinstance(exc, Stop) else type(exc).__name__)
        log(
            "Stopped. Do not enter credentials. Inspect with python3 ~/mbd-private-v2.zip audit"
        )
        sys.exit(1)
