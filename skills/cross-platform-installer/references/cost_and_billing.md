# CI Cost & Billing Playbook (GitHub Actions Release Builds)

Hard lessons from a real incident: an evening of repeated full-matrix
release-workflow dispatches (6 runs in ~2 hours, overlapping, all
failure/cancelled) exhausted the account's monthly Actions budget; every
subsequent job died at queue time until the budget reset. This playbook
prevents that failure mode. The mandatory summary lives in `SKILL.md`
("Cost & Billing Safety"); this file is the detailed reference.

## How minutes are billed

- Billing is per job **actually run**, priced by runner OS multiplier ×
  actual runtime minutes. Failed and cancelled jobs bill for the time they
  ran; **skipped jobs bill 0**.
- Multipliers (standard hosted runners): **Linux (`ubuntu-latest`) 1×,
  Windows (`windows-latest`) 2×, macOS (`macos-latest`/`macos-14`) 10×**.
  `plan-matrix` emits `billable_multiplier` per target using exactly these
  values.
- Personal accounts include 2,000 minutes/month for private repos;
  organizations have account-type-specific included amounts. Usage beyond
  included minutes requires a payment method **and** an Actions
  budget/spending limit above $0. Budgets reset monthly.
- GitHub's default per-job timeout is **360 minutes**. A hung job (stalled
  download, infinite wait) bills until that cap unless `timeout-minutes`
  is set — the scaffolded workflow sets Windows 45 / macOS 30 / Linux 60 /
  wheel 15.

## Estimate before you dispatch

```
billable_minutes ≈ Σ_over_jobs (estimated_runtime_minutes × multiplier)
cost ≈ billable_minutes × $0.008  (Linux base per-minute rate)
```

Worked example (one full release, Dec 1-style job durations): 3 macOS jobs
× ~3 min × 10 = 90, 5 Linux jobs × ~8 min × 1 = 40, 5 Windows jobs × ~6 min
× 2 = 60, wheel ~2 → ~192 billable minutes ≈ $1.50. A single full-matrix
run is cheap; **repeated** full-matrix runs during workflow debugging are
what spike the bill (each redispatch re-pays every job).

## Dispatch discipline

1. **Canary first**: before a multi-OS matrix, dispatch the cheapest single
   job (`os=linux bundle=core`, or the wheel job) to prove runners start,
   billing is healthy, and workflow syntax is valid.
2. **One OS at a time** (`os` input), **one bundle at a time** for debug
   (`bundle` input; non-matching matrix jobs are skipped and bill 0).
3. **Concurrency**: the scaffolded workflow sets
   `concurrency: { group: release-installers, cancel-in-progress: true }`
   so a new dispatch cancels the previous run instead of stacking parallel
   matrices. Do not remove it.
4. **Rerun failed jobs, don't redispatch**: if builds succeeded but
   publish/transfer failed, `gh run rerun <run-id> --failed` re-executes
   only failed jobs. A fresh dispatch rebuilds everything.
5. **Tag pushes are final-release only**: `on.push.tags: ["v*"]` runs every
   job with no `os`/`bundle` filtering possible. Hotfixes go through
   `workflow_dispatch`.
6. **Local-first**: build the host OS on the dev machine (free, and usually
   faster with warm caches); spend CI minutes only on foreign OSes. Never
   smoke-test workflow logic on macOS runners (10×) — use Linux (1×).

## Billing-blocked signature & remediation

Symptom: every job fails in 1–5 seconds, never starts, with annotation:

> "The job was not started because recent account payments have failed or
> your spending limit needs to be increased. Please check the 'Billing &
> plans' section in your settings"

This is an **account-level** block (failed payment method and/or Actions
budget exhausted), not a workflow bug. Repeated dispatches will always
fail the same way and fix nothing. Remediation is owner-only, at
`github.com/settings/billing` (user accounts) or the org billing page:

1. Fix/update the payment method; pay any outstanding balance.
2. Raise/create the **Actions budget (spending limit)** above $0 — enough
   headroom above month-to-date spend to finish the planned runs
   (a $10–25 cap covers many full releases at the rates above).
3. Add budget alerts at 50% / 80% so exhaustion is never a surprise.
4. Wait a few minutes after saving, then dispatch the canary job again.

Note the monthly reset: included minutes and budgets refresh on the
account's billing cycle date — if the cap is hit late in the cycle,
waiting for the reset is also a valid (if slower) path.

## Artifact quota & the 2 GB ceiling

- `actions/upload-artifact` storage counts against the account's included
  artifact storage (10 GB for personal accounts) with 90-day default
  retention. Stale artifacts silently exhaust the quota and later uploads
  fail. The scaffolded workflow sets `retention-days: 7`; prefer direct
  publishing to the GitHub Release from build jobs for large assets, and
  prune expired artifacts when uploads start failing.
- Single files over **2,147,483,648 bytes** are rejected by both GitHub
  Release assets and Git LFS. Hefty tier installers (full ML stacks) cross
  this routinely. Handle explicitly, never silently:
  ```bash
  split -b 1000M -d -a 2 <big-file> <big-file>.part
  sha256sum <big-file> | awk -v b=<big-file> '{print $1"  "b}' > <big-file>.sha256
  # reassemble on the user side:  cat <big-file>.part* > <big-file> && sha256sum -c <big-file>.sha256
  ```
  Ship the parts + sidecar and reassembly instructions; keep download
  links gated/disabled until the parts are verified present.
- `if-no-files-found: error` (scaffolded default) — `warn` hides missing
  builds until users hit dead links.

## Harvesting artifacts from failed runs (Dec 1 pattern)

A run's overall conclusion is `failure` if **any** job failed — including a
final publish job — even when every build job succeeded. Before rebuilding
anything:

```bash
gh api repos/<owner>/<repo>/actions/runs/<run-id>/jobs \
  --jq '.jobs[] | "\(.name) \(.conclusion)"'   # per-job truth
gh run download <run-id> --repo <owner>/<repo>  # harvest before retention expiry
```

Forensic tip: when provenance of an installer is in question, the xar TOC
inside a `.pkg` records creator timestamps and the build user (`runner`,
uid 501 on GitHub macOS runners); `.deb` member compression
(`data.tar.zst` vs `data.tar.xz`/`.gz`) dates the dpkg generation. Use
these to distinguish Actions-built artifacts from local ones.

## Pre-release checklist

- [ ] Budget check: payment method valid, Actions budget above month-to-date spend
- [ ] Canary dispatch (single cheap job) green before the full matrix
- [ ] `os`/`bundle` selection reviewed — no accidental `all` debug runs
- [ ] Per-job timeouts present; concurrency guard present
- [ ] Oversized assets (>2 GB) planned: split parts + `.sha256` + instructions
- [ ] Artifact retention ≤ 7 days (or direct-to-Release publishing)
- [ ] Post-build: HEAD-check every download URL (200 + expected size);
      smoke-run binaries outside the repo before enabling links
