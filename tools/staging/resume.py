"""Resume the approved static staging release without running code from the old archive."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import sys
import time
from urllib.parse import quote
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from deploy import (
    Hosting,
    NOTE,
    PREVIOUS,
    PREVIOUS_NOTE,
    SITE,
    UPLOAD,
    Stop,
    load_bundle,
    log,
    request,
    require,
    run,
    sha,
    version,
)

ARCHIVE = "ad1f621e9d88a92461bad855b853f5e664ac1f9c3c8648582fb52d2977982bae"
MANIFEST = "32003b53f89ea452dadd2745da776caacc5818b5049d8cdd9a4b44d9912fd08b"


def package(output):
    root = Path(__file__).resolve().parent
    code = (root / "deploy.py").read_bytes()
    require(code.count(b"REPLACE_WITH_BUNDLE_DIGEST") == 1, "Base script changed")
    with ZipFile(output, "x") as archive:
        archive.writestr(
            ZipInfo("deploy.py"),
            code.replace(b"REPLACE_WITH_BUNDLE_DIGEST", MANIFEST.encode()),
            compress_type=ZIP_DEFLATED,
        )
        archive.writestr(
            ZipInfo("__main__.py"), Path(__file__).read_bytes(), compress_type=ZIP_DEFLATED
        )


def check_archive(path):
    require(
        path.is_file() and not path.is_symlink(),
        "Keep the original mbd-staging.zip in your home folder",
    )
    require(
        path.stat().st_size == 23776470 and sha(path.read_bytes()) == ARCHIVE,
        "Use the original approved mbd-staging.zip",
    )
    return load_bundle(path)


def same_rules(detail, bundle):
    config = detail.get("config", {})
    if any(config.get(k) for k in ("redirects", "rewrites", "cleanUrls", "i18n")):
        return False
    if config.get("trailingSlashBehavior") not in (
        None,
        "TRAILING_SLASH_BEHAVIOR_UNSPECIFIED",
        "NO_TRAILING_SLASH_BEHAVIOR",
    ):
        return False
    rules = config.get("headers", [])
    if len(rules) != 1 or rules[0].get("glob") != "**":
        return False
    values = rules[0].get("headers", {})
    return (
        len(values) == len(bundle["headers"])
        and {k.lower(): v for k, v in values.items()} == bundle["headers"]
    )


class Recovery(Hosting):
    def candidates(self, bundle):
        suffix = ""
        seen = set()
        for _ in range(8):
            page = self.api(SITE + "/versions?pageSize=25" + suffix)
            for entry in page.get("versions", []):
                if entry.get("status") != "FINALIZED" or entry["name"] == PREVIOUS:
                    continue
                name = version(entry["name"])
                if name in seen:
                    continue
                seen.add(name)
                if entry.get("config") and not same_rules(entry, bundle):
                    continue
                detail = self.api(name)
                if (
                    detail.get("name") == name
                    and detail.get("status") == "FINALIZED"
                    and same_rules(detail, bundle)
                ):
                    yield name
            if not page.get("nextPageToken"):
                return
            suffix = "&pageToken=" + quote(page["nextPageToken"], safe="")
        raise Stop("Too many previous versions. Review without writes")

    def inventory(self, name):
        found = {}
        suffix = ""
        for _ in range(16):
            page = self.api(version(name) + "/files?pageSize=75" + suffix)
            for row in page.get("files", []):
                path = "/" + row["path"].lstrip("/")
                require(
                    path not in found and re.fullmatch("[a-f0-9]{64}", row["hash"]),
                    "Ambiguous file inventory",
                )
                require(
                    row.get("status", "ACTIVE") == "ACTIVE", "File still pending. Run audit later"
                )
                found[path] = row["hash"]
            if not page.get("nextPageToken"):
                return found
            suffix = "&pageToken=" + quote(page["nextPageToken"], safe="")
        raise Stop("Incomplete file inventory")

    def compare(self, name, bundle):
        expected = bundle["paths"]
        actual = self.inventory(name)
        missing = expected.keys() - actual.keys()
        extra = actual.keys() - expected.keys()
        changed = {p for p in actual.keys() & expected.keys() if actual[p] != expected[p]}
        log(
            "Version",
            name.rsplit("/", 1)[1],
            "returned",
            len(actual),
            "expected",
            len(expected),
            "missing",
            len(missing),
            "extra",
            len(extra),
            "different",
            len(changed),
        )
        for label, paths in [("Missing", missing), ("Changed", changed)]:
            for path in sorted(paths)[:5]:
                log(label, path)
        if extra:
            log("Unrecognised paths withheld")
        return not (missing or changed or extra)

    def exact(self, name, bundle, delays):
        for delay in delays:
            if delay:
                time.sleep(delay)
            if self.compare(name, bundle):
                detail = self.api(version(name))
                require(
                    detail["name"] == name
                    and detail["status"] == "FINALIZED"
                    and same_rules(detail, bundle),
                    "Version settings changed",
                )
                require(
                    int(detail.get("fileCount", 0)) == len(bundle["paths"]),
                    "Firebase version file count differs",
                )
                return True
        return False

    def find(self, bundle):
        for name in self.candidates(bundle):
            if self.exact(name, bundle, (0, 2)):
                log("PASS all 202 paths and hashes match. Reusing the verified version.")
                return name
        return None

    def check_candidate(self, name, bundle):
        require(
            name != PREVIOUS and self.exact(name, bundle, (0, 3, 6, 10)),
            "File verification incomplete. No further changes",
        )
        log("PASS exact Hosting content and settings, no backend rewrites")

    def draft(self, bundle, blobs):
        name = self.find(bundle)
        if name:
            self.check_candidate(name, bundle)
            return name
        require(self.current() == (PREVIOUS, PREVIOUS_NOTE), "Release changed during recovery")
        log("No exact match. Preparing one new unpublished version in smaller groups.")
        draft = self.api(SITE + "/versions", "POST", {"status": "CREATED"})
        name = version(draft["name"])
        require(draft["status"] == "CREATED" and name != PREVIOUS, "Draft creation")
        base = "/upload/" + name + "/files"
        paths = sorted(bundle["paths"].items())

        def upload(key):
            request(UPLOAD, base + "/" + key, "POST", blobs[key], self.token)

        for offset in range(0, len(paths), 50):
            batch = dict(paths[offset : offset + 50])
            response = self.api(name + ":populateFiles", "POST", {"files": batch})
            needed = set(response.get("uploadRequiredHashes", []))
            require(
                needed <= set(batch.values())
                and (not needed or response.get("uploadUrl") == "https://" + UPLOAD + base),
                "Unexpected upload request",
            )
            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(upload, sorted(needed)))
            log(
                "Submitted",
                offset + len(batch),
                "of",
                len(paths),
                "paths. Uploads required",
                len(needed),
            )
        require(self.current() == (PREVIOUS, PREVIOUS_NOTE), "Staging changed during draft")
        config = {"headers": [{"glob": "**", "headers": bundle["headers"]}]}
        self.api(
            name + "?updateMask=status,config", "PATCH", {"status": "FINALIZED", "config": config}
        )
        self.check_candidate(name, bundle)
        return name

    def publish(self, expected, name, message):
        require(
            expected == (PREVIOUS, PREVIOUS_NOTE) and message == NOTE and name != PREVIOUS,
            "Only static staging publication is allowed",
        )
        super().publish(expected, name, message)


def execute(mode, bundle, blobs, hosting):
    if mode == "audit":
        hosting.target()
        active = hosting.current()
        if active == (PREVIOUS, PREVIOUS_NOTE):
            hosting.check_previous()
            log("Previous staging release is still active. Read-only version check.")
            if not hosting.find(bundle):
                log("No fully matching version found.")
            return
    run(mode, bundle, blobs, hosting)


if __name__ == "__main__":
    try:
        require(
            len(sys.argv) == 2 and sys.argv[1] in ("check", "audit", "apply"),
            "Choose check, audit or apply",
        )
        mode = sys.argv[1]
        bundle, blobs = check_archive(Path.home() / "mbd-staging.zip")
        log("PASS original staging ZIP, 202 files. No email or production changes.")
        if mode != "check":
            execute(mode, bundle, blobs, Recovery())
    except (Exception, KeyboardInterrupt) as exc:
        log("HOLD", str(exc) if isinstance(exc, Stop) else type(exc).__name__)
        log("For read-only status use python3 ~/mbd-resume.zip audit")
        sys.exit(1)
