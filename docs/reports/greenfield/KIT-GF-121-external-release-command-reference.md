---
artifact_type: evidence
status: active
review_policy: historical_evidence
---

# KIT-GF-121 External release A2 without a projected command reference

Kit 1.4.1 blocked the first release of an external workspace with the generic
profile and GitHub publication. A2 reached the standard error scan and the
composition check reported both a missing command reference and invalid names.
The workspace had no local command reference. Its installed Kit manifest
contained all six command names and matched the live CLI.

The composition check hard-coded the repository path used by Kit self-hosting.
It replaced unavailable input with an empty set and treated every candidate as
unknown. The standard error scan also skipped the standalone reference check
for external projects even though KIT-GF-083 added the appropriate route.

Use the central workspace/manifest loader and compare a complete reference with
the active registry. A present projection has priority, so a corrupt or stale
copy cannot be silently replaced by the package. External projects without a
projection use their installed reference. Missing evidence, corrupt data,
drift and unknown commands have distinct outcomes. KIT-GF-032 still restricts
Kit-specific self-hosting checks. The first-release range contract in KIT-GF-118
is unchanged.

The native regression reproduces the error with a synthetic GitHub-publication
workspace, tests both reference consumers in the external standard error scan,
and verifies failure classification. The installed-wheel J6 journey uses an
isolated local origin. It checks the first release through B4 without touching
the affected project or publishing a release.

The fixed-path review covered command reference, release guardrails, Kit
updates, handoff and site generation. Kit-owned paths remain legitimate for
self-hosting outputs. The Kit update projection has other fixed inventory
paths and would need an independent reproducer for a non-default configuration.
