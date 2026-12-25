"""Run in Google Cloud Shell with python3 staging-secrets.py. No credential input.
Checks direct project bindings only. Does not inspect inherited IAM, secret payloads,
or create versions. On interruption, rerun to resume setup of empty tagged entries.
"""
import json
import subprocess
import sys

PROJECT = "mybizdigital-staging"
EMAIL = f"mbd-newsletter@{PROJECT}.iam.gserviceaccount.com"
MEMBER = "serviceAccount:" + EMAIL
ROLE = "mbdNewsletterBackend"
ACCESS = "roles/secretmanager.secretAccessor"
SECRETS = ["MBD_STAGING_" + s for s in ("BREVO_KEY", "TURNSTILE_KEY", "QUOTA_KEY", "RECIPIENT")]
PERMS = {"datastore.databases.get", "datastore.entities.get",
         "datastore.entities.create", "datastore.entities.update"}


def cloud(*args):
    result = subprocess.run(["gcloud", *args, "--project=" + PROJECT, "--quiet",
                             "--format=json"], check=True, stdout=subprocess.PIPE, text=True)
    return json.loads(result.stdout.strip() or "null")


def check(ok, reason):
    if not ok:
        raise SystemExit("Stopped: " + reason)


def verify_runtime():
    sa = cloud("iam", "service-accounts", "describe", EMAIL)
    check(sa["email"] == EMAIL and not sa.get("disabled"), "unexpected service account")
    role = cloud("iam", "roles", "describe", ROLE)
    check(set(role["includedPermissions"]) == PERMS and role["stage"] == "GA"
          and not role.get("deleted"), "review custom role")
    policy = cloud("projects", "get-iam-policy", PROJECT)
    direct = [b for b in policy["bindings"] if MEMBER in b["members"]]
    check(len(direct) == 1 and direct[0]["role"] == f"projects/{PROJECT}/roles/{ROLE}",
          "unexpected direct project role assignment")
    expr = direct[0].get("condition", {}).get("expression", "")
    target = f'"projects/{PROJECT}/databases/(default)"'
    check(expr.strip() in ("resource.name == " + target, "resource.name==" + target),
          "review database condition")
    print("PASS: direct staging role, condition and service account")


def inspect(name):
    info = cloud("secrets", "describe", name)
    check(info.get("labels", {}).get("purpose") == "mbd-020c", "unmanaged secret " + name)
    check(cloud("secrets", "versions", "list", name, "--limit=1") == [], "existing version " + name)
    bindings = cloud("secrets", "get-iam-policy", name).get("bindings", [])
    check(all(b["role"] == ACCESS and b["members"] == [MEMBER] and not b.get("condition")
              for b in bindings), "unexpected direct secret access " + name)
    return bool(bindings)


def main():
    verify_runtime()
    enabled = any(s["config"]["name"] == "secretmanager.googleapis.com"
                  for s in cloud("services", "list", "--enabled"))
    if enabled:
        existing = {s["name"].split("/")[-1] for s in cloud("secrets", "list")}
        for name in SECRETS:
            if name in existing:
                inspect(name)
    else:
        existing = set()
        print("Secret Manager API needs enabling.")
    print("Project", PROJECT, "runtime", EMAIL)
    print("Prepare four empty secrets with per-secret accessor grants:", *SECRETS)
    if input("Type APPLY to proceed, or press Enter for checks only: ") != "APPLY":
        return
    if not enabled:
        cloud("services", "enable", "secretmanager.googleapis.com")
    for name in SECRETS:
        if name not in existing:
            cloud("secrets", "create", name, "--replication-policy=automatic", "--labels=purpose=mbd-020c")
        if not inspect(name):
            cloud("secrets", "add-iam-policy-binding", name, "--role=" + ACCESS,
                  "--member=" + MEMBER, "--condition=None")
        check(inspect(name), "grant missing " + name)
        print("PASS: empty secret and runtime binding", name)
    print("Setup verified. No values stored. Delivery remains disabled.")


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, KeyError, ValueError, OSError, EOFError):
        sys.exit("Stopped. Check Cloud Shell access and metadata. Partial changes may remain.")
