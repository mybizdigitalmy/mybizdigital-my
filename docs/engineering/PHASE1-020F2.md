# PHASE1-020F.2 · Dedicated staging build validation

Base d0044105d0d3d77b5a98f4024b0218bf0fc030d3. The operator's 020F.1 v2 output confirms creation and direct IAM checks. The previous regional build used the default compute account. A separate runtime serves private 020D. The 020E confirmation already passed. Do not repeat it.

## Operator procedure

Build from the repository root with `python3 infra/020f2/pack.py mbd-020f2-v2.zip`. Upload the ZIP to the staging owner's Cloud Shell home and run `python3 ~/mbd-020f2-v2.zip`. Keep the same home directory. Use only one session. The first run can incur normal Cloud Build, source storage and logging usage. No new service, bucket, repository, network, policy or deployment is requested.

The package runs the 020F.1 identity and direct grant checks, reviews available regional inventory and global and regional triggers, then checks the existing staging bucket. It uploads one unique seven-file source archive to that bucket with create-only semantics. The source remains subject to the bucket's retention and lifecycle policy. Cloud Build uses the dedicated builder explicitly, a 600-second build timeout, and Cloud Logging. Docker runs the test with networking disabled and synthetic values. No image is published. No provider or database calls are needed. A pass validates this build path only. Registry push, live provider connectivity, deployment and website integration remain untested.

On interruption use `python3 ~/mbd-020f2-v2.zip check`. The local submission marker and regional build tag guard against repeats in the same home. They are not a distributed lock. If the marker exists without a matching build, review the staging bucket and build history before any manual recovery. Never remove the marker to force a retry. No service rollback is required. Leave 020D private and unchanged.

## Release gates

- Review default or implicit builds and triggers, other regions, inherited access and service dependencies before removing Editor. The earlier simulator window predates the December 25 build and omits unsupported events. This package leaves Editor unchanged. Specify the dedicated account explicitly for future staging builds.
- Cloud Shell allowlist entries do not establish a trusted Cloud Run outbound route. Preserve Brevo protection. Verify existing dedicated egress before enabling delivery. No new NAT or shared IP range. Review temporary entries with the account owner separately.
- Keep the website disabled. Require separate confirmation before any email. The previously confirmed 020E contact must not be reused for another opt-in.

## Reproduction

Run `python3 -m unittest discover -s tests/phase1 -p 'test_020f*.py'` and `(cd functions && node --input-type=module < ../infra/020f2/smoke.mjs)` with installed dependencies and Node 24. Local coverage includes mocked submission, duplicate prevention, wrong identity, public bucket, unexpected push configuration, missing history and closed HTTP routes. A live result requires the operator's Cloud Build record.

## Corrected validation package

The first build failed at step 1 with EACCES opening /app/website-020f.mjs. The private local umask carried through into the seven tar entries. The corrected archive sets only those regular files to 0644 for the non-root container user. The local archive stays 0600. A distinct tag and marker preserve the previous record. A fresh submission requires the original failed staging build. Use check after interruption. Leave IAM and the original marker unchanged.

## Validation result · 26 December 2026 MYT

Operator Cloud Shell evidence confirms build 19f69e2b-a684-43a4-9280-88a4b73ef9b0 in mybizdigital-staging, asia-southeast1. Both Docker steps succeeded under the dedicated builder. The build record reported no image publication. The first verifier expected a direct source path. The resolved source was in the project's Cloud Build bucket. The initial ranged read failed. A subsequent full read after metadata checks verified the exact resolved generation, all seven SHA-256 digests and modes, and byte equality with the original upload. No further build is needed for this validation.

The reusable review now checks object size before the full read and pins both reads to their respective generations. This revision was tested locally. The live evidence used the operator's one-off full-read check.

The default compute account still held direct Editor at review time. The regional history included one default or implicit build. Checks covered global and Singapore triggers and returned Run services. Compute inventory was skipped. The empty audit sample cannot rule out other dependencies. Keep Editor removal pending a separate dependency review. No release, registry push, website activation, live provider connectivity or new email test was established by this build.
