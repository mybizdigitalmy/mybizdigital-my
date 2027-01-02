"""Verify the two existing static staging drafts. Never create or upload a version."""

from pathlib import Path
import re
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from deploy import NOTE, PREVIOUS, PREVIOUS_NOTE, SITE, Hosting, Stop, acceptance, log, require
from resume import MANIFEST, Recovery, check_archive, same_rules

BASELINE = (PREVIOUS, PREVIOUS_NOTE)
DRAFTS = tuple(SITE + "/versions/" + key for key in ("673deded1784d492", "942fd302d409363a"))
APP_LINKS = frozenset(("/.well-known/assetlinks.json", "/.well-known/apple-app-site-association"))
FIREBASE_INIT = frozenset(("/__/firebase/init.js", "/__/firebase/init.json"))
KNOWN_PAIRS = (APP_LINKS, FIREBASE_INIT)


def package(output):
    root = Path(__file__).resolve().parent
    code = (root / "deploy.py").read_bytes()
    require(code.count(b"REPLACE_WITH_BUNDLE_DIGEST") == 1, "Unexpected base code")
    with ZipFile(output, "x") as archive:
        for name, data in (
            ("deploy.py", code.replace(b"REPLACE_WITH_BUNDLE_DIGEST", MANIFEST.encode())),
            ("resume.py", (root / "resume.py").read_bytes()),
            ("__main__.py", (root / "verify.py").read_bytes()),
        ):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


class Verifier(Recovery):
    def api(self, resource, method="GET", body=None):
        # Even inherited helpers cannot start another upload or modify a version.
        if method != "GET":
            allowed = {
                (SITE + "/releases?versionName=" + DRAFTS[-1], NOTE),
                (SITE + "/releases?versionName=" + PREVIOUS, PREVIOUS_NOTE),
            }
            require(
                method == "POST"
                and isinstance(body, dict)
                and (resource, body.get("message")) in allowed
                and set(body) == {"message"},
                "Unsupported release request",
            )
        return super().api(resource, method, body)

    def inspect_version(self, name, bundle, baseline):
        detail = self.api(name)
        require(
            detail.get("name") == name and detail.get("status") == "FINALIZED",
            "Version unavailable",
        )
        require(same_rules(detail, bundle), "Review Hosting rules or headers")
        files = self.inventory(name)
        expected = bundle["paths"]
        extra = files.keys() - expected.keys()
        missing = expected.keys() - files.keys()
        different = {p for p in files.keys() & expected.keys() if files[p] != expected[p]}
        log(
            "Version",
            name.rsplit("/", 1)[1],
            "files",
            len(files),
            "missing",
            len(missing),
            "different",
            len(different),
            "extra",
            len(extra),
        )
        for path in sorted(extra)[:6]:
            safe = path if re.fullmatch(r"/[a-zA-Z0-9._/-]{1,110}", path) else "[nonstandard path]"
            status = (
                "same"
                if baseline.get(path) == files[path]
                else "changed" if path in baseline else "absent"
            )
            log("Extra path", safe, "previous release", status)
        require(not missing and not different, "Approved file mismatch")
        require(
            int(detail.get("fileCount", -1)) == len(files),
            "Reported file count differs from inventory",
        )
        require(len(extra) == 2, "Unexpected number of additional files")
        return {key: files[key] for key in extra}

    def compare_versions(self, bundle):
        self.check_previous()
        baseline = self.files(PREVIOUS)
        first, second = [self.inspect_version(name, bundle, baseline) for name in DRAFTS]
        require(first == second, "Additional files differ across drafts")
        require(frozenset(first) in KNOWN_PAIRS, "Additional paths require review")
        require(
            all(baseline.get(key) == value for key, value in first.items()),
            "Additional files must match the previous staging release",
        )
        log(
            "PASS both drafts contain all 202 approved files and two recognised unchanged metadata files"
        )


def execute(mode, bundle, host):
    host.target()
    active = host.current()
    candidate = (DRAFTS[-1], NOTE)
    log("Current staging version", active[0].rsplit("/", 1)[1])
    require(active in (BASELINE, candidate), "Another release is active. No changes made")
    if mode == "rollback":
        if active == BASELINE:
            log("Previous staging release is already active")
            return
        host.check_previous()
        Hosting.publish(host, candidate, *BASELINE)
        log("RESTORED previous staging release")
        return
    if active == BASELINE:
        host.compare_versions(bundle)
        if mode == "audit":
            log("PASS read-only comparison. Previous staging release remains active.")
            return
        host.publish(BASELINE, *candidate)
    else:
        host.check_previous()
        baseline = host.files(PREVIOUS)
        extra = host.inspect_version(active[0], bundle, baseline)
        require(
            frozenset(extra) in KNOWN_PAIRS and all(baseline.get(k) == v for k, v in extra.items()),
            "Unexpected metadata on the active version",
        )
        log("Candidate already active. No writes.")
    acceptance(bundle)
    require(host.current() == candidate, "Release changed during acceptance")
    log("DONE staging Hosting and HTTP checks passed. No production changes or email.")
    log("https://mybizdigital-staging.web.app/")


if __name__ == "__main__":
    try:
        require(
            len(sys.argv) == 2 and sys.argv[1] in ("check", "audit", "apply", "rollback"),
            "Choose check, audit, apply or rollback",
        )
        mode = sys.argv[1]
        bundle, _ = check_archive(Path.home() / "mbd-staging.zip")
        log("PASS approved ZIP. Static staging only. No new drafts.")
        if mode != "check":
            execute(mode, bundle, Verifier())
    except (Exception, KeyboardInterrupt) as error:
        log("HOLD", str(error) if isinstance(error, Stop) else type(error).__name__)
        log("Read-only status: python3 ~/mbd-verify.zip audit")
        sys.exit(1)
