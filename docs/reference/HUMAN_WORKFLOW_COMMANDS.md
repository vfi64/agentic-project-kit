# Human Workflow Meta Commands

## Reusing completed PR closeout evidence

The JSON result of `transfer post-merge-complete` can include an additive
`completion_receipt` after successful terminal validation, context-carrier refresh
and cleanup. `transfer pr-complete`, `transfer pr-create-complete` and `work finish`
forward it only after validating the current repository, PR and main branch.
The receipt binds HEAD, upstream, observed origin main, workspace settings and
handoff evidence hashes. The outer wrappers then omit their duplicate final
sync/check/status triplets; their initial checks remain. Human-readable
`next_action` wording and recovery flags are not completion evidence.

Missing, malformed, unavailable or changed evidence uses the existing full-check
path. Remote observation is read-only and bounded; an unavailable remote declines
reuse. The receipt is an in-process-chain optimization, not a signature, approval
or persistent state. It does not authorize a merge, bypass CI, remove the separate
administrative refresh PR or alter release gates. JSON outputs remain compatible:
`completion_receipt` is null when unavailable; `work finish` additionally reports
`completion_receipt_reused`. Revalidation has a cost, so omitted calls alone do not
prove an end-to-end speedup.

## Release tags during synchronization

Origin fetch/pull paths synchronize tags through a shared, atomic, non-forcing
fetch. Existing local tags are never replaced. A conflict blocks further work
and reports the tag name and local/remote targets; it does not authorize force,
tag deletion, a rebase fallback or publication. Resolve the conflict explicitly
with the maintainer. `release-status` reports `local_release_tag_missing` and
recommends `agentic-kit transfer sync-main` when a closeout receipt exists but
the corresponding local version tag is missing (KIT-GF-090).

## Local upstream merge without rewriting history

Use `agentic-kit transfer merge-upstream --branch <work-branch> --json` to preview
merging the already fetched `origin/main` (or `--upstream origin/<branch>`).
There is no fetch, push, GitHub PR merge or rebase in this command. Main, detached
HEAD, dirty start state and another active Git operation are refused.

The plan binds branch, HEAD, target commit, index content, worktree status and
merge message. Review it, then repeat the action with `--execute
--expected-signature <approval_signature>`. Execution rechecks under the workspace
mutation lock and requires the existing rule acknowledgement. Changed state needs
a new preview. Preview: AWAITING_APPROVAL, rc 0; invalid state/signature: BLOCKED,
rc 2. A failed Git action preserves evidence as FAIL, rc 2; do not bypass it.

Start stops before the commit: READY_TO_COMMIT (rc 0), or CONFLICT (rc 2) with
unmerged files retained. Resolve ordinary conflicts through
`agentic-kit transfer conflict-resolve-file`; generated artifacts still belong to
their generators. Do not hand-edit registry, entrypoint or handoff projections.

Once resolved and staged, preview `--continue` and approve its new signature to
create the merge commit. Unstaged or untracked work blocks continuation.
Alternatively preview `--abort`: explicitly approved execution discards tracked
merge progress and preserves untracked files. Abort also keeps the rules-confirmed
gate; if it blocks, diagnose it rather than bypassing it. Successful continue/abort:
PASS, rc 0; already integrated start: NOOP, rc 0. Repeated continuation blocks
because no merge is active. Inspect status, then use guarded push/PR closeout.

These commands provide a small human-facing layer over the lower-level agentic-kit wrappers. They do not replace the lower-level commands. They bundle the safest common sequences for command-line use and future GUI orchestration.

The meta commands are intentionally conservative:
- work finish is dry-run by default.
- work finish executes the full four-part slice closeout by default after `--execute`: work commit, handoff commit, PR/CI/merge, and post-merge handoff refresh PR.
- review-only PR publishing is an explicit opt-out with `--no-merge`.
- release prepare is dry-run by default.
- release run is resumable and stops at signed gates before irreversible release effects.
- release version values are supplied by the caller.
- previous release tags are derived from the latest local v* git tag unless explicitly supplied.
- low-level transfer commands remain available for diagnosis and recovery.

## JSON output contract (KIT-GF-023)

With `--json`, stdout contains exactly one JSON document, including transfer
capability blockers and early runtime/input errors. Consumers can use
`json.loads(stdout)` directly; terminal markers such as `FINAL_SIGNAL` and
`FINAL_NEXT` are confined to text mode or represented inside JSON string fields.
Pre-result errors include `result_status`, `returncode`, `error` and `next_action`.
The existing exit codes and remote actions are unchanged. Malformed CLI syntax
continues to use the CLI framework's stderr diagnostics.

## External documentation audit

Use `agentic-kit docs-audit --json` for a read-only audit of an external manifest
workspace's declared documents, version anchors, registry and optional handoff
contracts. `hygiene.doc_lifecycle: warn` keeps lifecycle warnings non-blocking;
missing declared files and integrity drift still block. Explicit
`agentic-kit doc-lifecycle-audit --strict --json` enforces lifecycle blockers.
See `docs/governance/DOCUMENTATION_SYSTEM_AUDIT_CONTRACT.md` for applicability.

## External legacy-reference evidence contexts (KIT-GF-068)

For a findings ledger that quotes removed launcher commands, declare its exact
root-relative POSIX path in `.agentic/config.yaml`:

```yaml
audit:
  ns_legacy:
    evidence_paths:
      - docs/validation/AGENTIC_KIT_GREENFIELD_FINDINGS.json
```

`agentic-kit audit-ns-legacy-references --root . --json` treats matching files as
`declared_evidence`. The declaration applies only to external manifest workspaces;
the Kit checkout retains its own context lists. Without it, behavior is unchanged.
Patterns use case-sensitive `fnmatchcase` over the whole relative path, including
its slash characters. Prefer exact paths: a broad glob also trusts active-looking
text inside any matched file. Keep executable scripts outside evidence paths;
active legacy instructions there still block. Unknown keys, invalid path forms
and invalid field types block with exit 2 and a configuration diagnostic.

## Workspace Kit maintenance (KIT-GF-051/021)

`agentic-kit kit status --root PATH --json` inspects the workspace `.venv` first,
then an explicitly declared `kit.interpreter`. It verifies package metadata,
module origin and virtualenv identity without importing the package or using a
global PATH fallback. Commands run through that interpreter's Python module;
a missing console script does not hide an intact installation. Doctor uses this
same discovery model. Missing and unverified installations have distinct
diagnostics. Global and editable packages outside the environment are refused.

### Optional stable release discovery (KIT-GF-092)

`agentic-kit kit status --check-release --root PATH --json` adds release_check:
installed, latest_release, index_url, checked_at (UTC), installation_kind
(wheel/editable) and result CURRENT, UPDATE_AVAILABLE, AHEAD or UNKNOWN. UNKNOWN
includes reason. Missing installation metadata is null, never guessed.
The original offline status and its exit code remain unchanged, including when
the optional index read fails. The query uses only kit.index_url, accepts Simple
JSON/HTML, excludes yanked files and pre/dev versions and includes post-releases.
The complete index observation has a 10-second deadline and 2 MiB response limit;
there are no retries, writes, extra indexes or implicit update actions.

`agentic-kit kit update --latest --root PATH --json` resolves the latest stable
release and delegates to the exact updater. --latest and --version are mutually
exclusive. resolved_version is additive output, outside the signed plan; latest
and exact-version plans have identical approval_signature for identical inputs.
Execute the returned --version command and signature. A subsequently published
release does not change that target; --latest --execute is refused rather than
silently re-resolving an authorized target.

Already current returns PASS with already_current: true, no plan, no writes and
no branch requirement. Editable returns PASS/checkout_required and a governed
checkout synchronization hint without a release-installation plan or index read.
AHEAD blocks an implicit downgrade. UNKNOWN blocks planning with reason and
next_safe_action. Planning an actual upgrade still requires the existing work
branch, provenance, artifact and signature checks. Exact managed pins support
X.Y.Z and X.Y.Z.postN; other existing exact-pin restrictions remain intact.

For an editable installation (KIT-GF-093) installed is the running package's
`__version__`, read in the owned interpreter; an editable checkout keeps the
distribution metadata of its last `pip install -e` after every pull. When that
metadata differs, release_check adds metadata_version beside installed. An
editable package that cannot be imported gives UNKNOWN with reason
running_version_unavailable; the metadata version is never used as a fallback.
Wheel installations are unchanged.

Start a normal Kit work branch before adoption. A Kit runtime containing this
route can update an older workspace-owned runtime:

    agentic-kit kit update --root PATH --version X.Y.Z --json
    agentic-kit kit update --root PATH --version X.Y.Z --execute --expected-signature SIG --json

The dry run returns `AWAITING_APPROVAL` with changed paths and an
`approval_signature`; signed execution returns `PASS` or `BLOCKED`. Exit codes
are 0 for approval/PASS and 2 for BLOCKED. JSON mode emits one document even on
configuration failures. Index access is declared `network_read`; installation
and file changes are local, bounded and signature-gated. The updater does not
create or merge a PR. Finish its changed files through the normal work lifecycle.

The signature binds workspace branch/head, interpreter identity and package
inventory, exact target wheel hashes, index, file hashes, target manifest ACK
and ordered actions. Main/master, downgrades, unavailable/yanked versions,
source-only packages, ambiguous pins, independently modified workflows and stale
signatures block. A matching managed source/workflow pair may contain custom
CI; its single exact pip-install pin is changed in each file, preserving all
other custom bytes. An unchanged Kit-written pair instead adopts the selected
target version's full managed template, with the resulting file hashes included
in the approval signature. The `workspace ci-update` replacement policy remains
strict (KIT-GF-042).

For an initialized workspace that originally omitted CI injection,
`agentic-kit workspace ci-update --inject-ci --root PATH` previews the missing
managed workflow. Add `--execute` only after reviewing that preview. The default
never creates a missing workflow; custom sources and workflows remain protected.
Execution rechecks the plan under the workspace lock (KIT-GF-101).

Optional `.agentic/config.yaml` configuration:

    kit:
      interpreter: /absolute/path/to/dedicated/venv/bin/python
      index_url: https://pypi.org/simple

The local `.venv` takes precedence over the declared interpreter. The default
index is PyPI; no fallback index or implicit latest version is used without --latest. Index URLs
must be HTTPS without credentials or query parameters; HTTP loopback is allowed
for isolated fixtures. Dry runs download verified binary wheels and create a
temporary preview environment under the workspace tmp directory. They leave
the selected installation and tracked files unchanged. Target-version
entrypoints are previewed and later generated by the target interpreter.

Orchestrated update commands and completed steps are saved beside the plan's `state_path` and
`log_path`. Installation and Git files cannot share an atomic transaction. A
partial failure remains BLOCKED with its completed steps; preserve that evidence,
diagnose the cause and obtain a fresh plan. No silent rollback occurs. Fresh
same-version runs repair projections and skip installation only when the recorded
Kit wheel hash and resolved dependency versions already match. A concurrent
branch or file edit detected after installation stops before file changes.
The JSON result reports the installed version, new manifest ACK and exact next
command. Cockpit should retest with a released Kit before setting VERIFIED_FIXED.

## agentic-kit work start

Start a patch, docs, or release-adjacent slice from a clean synchronized base.

Typical use:

    agentic-kit work start --branch codex/my-slice --kind patch --json

For the default `main` start ref, it runs sync-main, rules acknowledge,
post-merge-check, repo-status, and then creates or switches to the requested
branch.

For a local branch without tracking configuration, `missing_upstream` names
the manual Git step. If `origin/main` already exists, run
`git branch -u origin/main` while on `main`, then retry.

For a non-main `--from-ref`, such as a release tag or remote-tracking
integration branch, it fetches refs, acknowledges rules, skips the post-merge
check as a pre-PR gate, runs repo-status, and then creates or switches to the
requested branch. The lower-level branch-create wrapper accepts any start point
that resolves to a commit, including tags and `origin/...` refs.

## agentic-kit work check

Run common checks during a slice.

Typical use:

    agentic-kit work check --profile minimal --json
    agentic-kit work check --profile code --json
    agentic-kit work check --profile docs --json
    agentic-kit work check --profile release --json

## agentic-kit work finish

Finish a slice. It plans by default. On execution it commits selected work,
refreshes and commits the generated successor handoff package, pushes the
branch, opens the PR, waits for CI, merges, and runs the post-merge handoff
refresh closeout. The merge path requires the composite command's JSON
completion proof, including the PR number, `PASS` status, and verified
post-merge handoff completion; a zero process exit alone is insufficient.

Typical use:

    agentic-kit work finish --branch codex/my-slice --title "My slice" --message "My slice" --path src/file.py --dry-run --json

Use --execute only after reviewing the plan and selected paths.
Supply `--body` or `--body-file` for the PR description, and
`--release-note-category Fixed` (or another supported release category) to classify
the PR deterministically. The category is placed in the first body line as
`release-note-category: Fixed`, within the release-notes classifier's first 40 lines.
Both merge and review-only modes carry this metadata. The dry-run JSON includes
`pr_body`; unreadable files, unsupported or conflicting categories, and simultaneous
body options return `BLOCKED` before any subprocess or write.
Use --no-merge only when the intended result is an open review PR with pending
post-merge handoff markers.

Before the commit, in plan and execute mode, `work finish` runs the release checks
that depend only on repository content (G2): `transfer standard-error-scan` without
`--before-release` and the Kit CI pin guard of `release prepare`. A blocked scan stops
with `check_id` `KIT-CHK-RELEASE-CONTENT-AT-PR` and lists the failing scan steps; on the
branches of a release run whose A2 passed, the step is a no-op. The release-only steps
and their reasons are listed under `release_path` in `reference/check-producers.json`.

In an external project, `command-composition-check` loads the command manifest
through the workspace reference path or uses the installed package when the
workspace has no local copy (KIT-GF-121). A malformed or stale reference
blocks the check with a reference diagnosis. Commands depending on missing
evidence are reported as unverified. A valid reference still rejects unknown
commands. The standard error scan runs the external-aware reference check;
an existing workspace projection must be current, while a project without
a projection verifies the installed manifest against the active CLI.

With `release.changelog_summary: curated` the Unreleased bullets are the release summary,
for the Kit's own release as for a workspace (K8). A PR whose release-note category is
Added, Changed, Fixed or Breaking must therefore add or reword at least one Unreleased
bullet against its merge base with `origin/main`; otherwise `work finish` stops before the
commit with `check_id` `KIT-CHK-CURATED-UNRELEASED-LINE` and names the rerun with
`--path CHANGELOG.md`. A line counts only when it is committed or among the selected paths.
Other categories, the branches of a release run and an installation return are exempt;
without a readable merge base the check does not block.

## agentic-kit transfer chat-switch-complete

Generate and validate the deterministic successor package before changing chats:

    agentic-kit transfer chat-switch-complete --json

Read `validation_report.json` and `execution_contract.json` before continuing.
The context and prompt are generated projections of repository sources, not a
replacement for checking current Git state. Stop when validation fails.
This automated package applies to the Kit repository and external workspaces
with `.agentic/config.yaml`. A project created by `agentic-kit init` has
`.agentic/project.yaml` instead; it currently maintains
`docs/handoff/CURRENT_HANDOFF.md` and uses
`docs/handoff/STANDARD_AGENT_PROMPT.md` for the next session. Invalid package
validation returns a nonzero exit code in every output mode and leaves package
and canonical prompt files untouched.

## agentic-kit work recover

Run safe recovery and status commands after interrupted work.
Recovery preserves `.agentic/rule_ack/current.json` byte for byte, including
legacy tracked acknowledgements. It remains local runtime input, excluded from
commits. A dirty product file is preserved and may keep normalization `BLOCKED`;
a valid prior acknowledgement still permits a subsequent selected-path commit.
If acknowledgement is missing or stale, the commit stays blocked and names
`agentic-kit rules acknowledge` first in `next_action`; `--json` returns only JSON.

Typical use:

    agentic-kit work recover --json

## agentic-kit work rescue

Rescue local work from `main` before realigning `main` to the local `origin/main`. The command is dry-run by default and has no remote effect. On execution it creates a local `rescue/...` branch, commits dirty work there when needed, verifies that the rescue branch contains the original `HEAD`, and only then resets `main` to the local base ref.

Typical use:

    agentic-kit work rescue --json
    agentic-kit work rescue --execute --expected-signature <dry-run-signature> --json

Use this when `main` has uncommitted changes or local commits that block normal startup recovery.

## agentic-kit release ready

Run release readiness through standard-error scan and release-status checks.

KIT-GF-096: in the Kit checkout, an OPEN finding with a `release_count_after`
deadline blocks readiness once the proposed target is the deadline release.
The gate counts local published version tags after the anchor, plus the proposed
target; it does not infer a count from patch-version arithmetic. The anchor tag
must exist. Malformed deadline authority blocks instead of silently passing.
External workspaces without the Kit planning authority are unaffected. The
same read-only check runs before `release prepare` (including its write mode).

Typical use:

    agentic-kit release ready --version <version> --from-tag <from-tag> --date <date> --json

If --from-tag is omitted, the command derives it from the latest local v* git tag.

Repeat `--summary-line "<text>"` to add an explicit changelog summary line to the
generated release-notes lines; it reaches the release-prep dry-run of the scan
(KIT-GF-045).

## agentic-kit release prepare

Generate release-notes summary evidence and run release-prep. It is dry-run by default.

KIT-GF-091: in the Kit development checkout, preparation assigns the target
version only to CLOSED findings with `fixed_in: unreleased`. The
`greenfield_release` result lists the IDs and source digest; write mode refreshes
the status projections through the signed `greenfield export` route. B4 signs
the prepared target-version IDs and exact catalog digest with the release
metadata change. A CLOSED entry with empty or missing `fixed_in` BLOCKS before
metadata writes: establish its historical release from evidence first. OPEN
entries and established versions are preserved; repeated preparation changes
nothing. External consumer workspaces and VERIFIED_FIXED are unaffected.

KIT-GF-086: `kit-ci-pin-guard` is the first step, in dry-run and write modes.
It compares the installed Kit numerically with every stable exact CI pin in
`.github/workflows/` and `.agentic/ci/`. An older runtime blocks with
`installed_kit_older_than_ci_pin` before release notes or metadata preparation;
the next action names `agentic-kit kit update --root . --version` and the highest
pin. A release run consequently stops in A3, before B2 can write.

The same guard precedes writes by `commands sync-entrypoints --execute`.
Its preview remains nonblocking. Unreadable or non-UTF-8 workflow files block
writes with `ci_pin_workflow_unreadable`; restore readable files before continuing.
No pins means PASS, including the Kit's source-installed checkout. Kit update's
target-runtime preview remains read-only; execute installs the runtime and writes
its new CI pins before entrypoint synchronization.

Typical use:

    agentic-kit release prepare --version <version> --from-tag <from-tag> --date <date> --dry-run --json

Repeat `--summary-line "<text>"` with the same lines as in `release ready` when the
generated lines alone do not cover the changelog quality categories; the evidence
report records them as `explicit_summary_lines` (KIT-GF-045).

Use --write only when readiness checks are clean. A successful write also refreshes command entrypoints and writes
`docs/reports/release/release-prepare-<version>.json` as release-metadata authority evidence for PR and CI gates.

In the Kit development checkout, `task-selection-review-refresh` runs the canonical
`scripts/task_selection_design_check.py` generator after entrypoint synchronization
and before successor handoff and Pages rendering. This keeps the archived review
matrix bound to the synchronized manifest. A missing or failing generator blocks
later preparation steps. Dry-run preparation does not render the matrix; consumer
workspaces skip this Kit-only projection even if they contain a same-named script.

In the Kit repository and external workspaces, creating a release section consumes exactly the matching
Unreleased bullets carried into that release, keeping the Unreleased heading.
Unmatched entries and historical sections are preserved. The dry run lists
CHANGELOG.md without modifying it; refreshing an existing release does not consume
later entries, even when their text is identical (KIT-GF-060, KIT-GF-064).

Release summaries must be single-line entries. In external workspaces, an existing
target release section with indented continuations, paragraphs or blank separators
between lists blocks preparation before writing. The error names CHANGELOG.md,
the version, line numbers and bounded excerpts, and requires one list of one-line
bullets. Release-publish surfaces the same diagnosis and preparation JSON errors
instead of only naming a changed file (KIT-GF-052). Historical release sections
and Unreleased entries are outside this target-section validation.

## agentic-kit ci status

Use `agentic-kit ci status --commit <sha> --branch <branch> --json` when a workflow needs the GitHub Actions verdict for a commit or branch without a pull request, such as main after a merge. The command is read-only and returns structured `PASS`, `PENDING`, or `BLOCKED` JSON instead of requiring raw `gh run list` parsing.

## agentic-kit release run

Run the end-to-end release lifecycle through existing orchestrators. It composes
`transfer sync-main`, `release ready`, `release prepare`, `work start`,
`work finish`, `release-publish`, the configured package-index workflow,
`post-release-check`, `post-release-doi-closeout`, and final `release-status`.

Typical use:

    agentic-kit release run --version <version> --json
    agentic-kit release run --version <version> --execute --expected-signature <signature> --json

In a curated workspace, and in the Kit's own checkout, run it without `--summary-line`:
the Unreleased bullets become the release section (K8). Explicit lines are accepted only
when they include every Unreleased bullet (`KIT-CHK-CURATED-UNRELEASED-COVERED`).

The command records state and subprocess logs under the workspace temp root, for
example `.agentic/tmp/release-run-<version>.json` and `.agentic/tmp/release-run-<version>.log`.
Reruns resume at the first unfinished step.

The declared publication policy selects the steps (KIT-GF-065): `none` ends at
C2; `github` adds C4; `github+pypi` also adds C3; `github+pypi+zenodo` also adds
D1–D5. Only those steps can be offered or covered by upfront consent. A C3
workflow file must exist before its gate can be approved. Github-only C4 does
one post-release check without a Zenodo wait.

Set `release.branch_prefix: release/` to use `release/<version>` and
`release/<version>-doi`. The unset default remains `codex/release-<version>`.
Prefixes must be safe relative branch prefixes ending in `/` or `-`.
Resuming after a publication-policy or branch-prefix change blocks before actions;
existing upfront consent also binds the applicable step sequence.

The command stops with `AWAITING_APPROVAL` at these gates:

- B4: execute `work finish` for the release metadata branch.
- C2: execute signed `release-publish`.
- C3: dispatch and watch the configured package-index workflow.
- D4: execute `work finish` for the DOI closeout branch.
- D2R: resume the original DOI PR after an API read failure, or regenerate a failed closeout on a replacement branch, with a fresh signed approval.

If B4 stops because a release PR check failed, `next_action` names the check
and includes its link when GitHub returns it for the same PR head. The result
uses the human-action marker. Cancelled or timed-out checks and a CI wait
timeout retain the recovery route.

Each gate prints an `approval_signature` over the exact branch, paths, tag,
target commit, or workflow it will affect. A rerun with `--execute
--expected-signature <signature>` executes only that gate, then continues until
the next gate or blocker. A stale signature blocks without running the gated
remote effect. If the workspace publication policy is `none`, package-index
publication, Zenodo wait, and DOI closeout are skipped.

After a recoverable B4 interruption, stay on the release branch and run
`agentic-kit release run --version <version> --json` again. Without a release
commit the ordinary B4 gate returns. With an open release PR, B4 offers
`resume-existing-release-pr` (KIT-GF-080): `transfer pr-complete` with the exact
head. Without a PR (nothing pushed, or pushed without a PR), B4 offers
`resume-unpublished-release-commits` (K7): projection files B4 left uncommitted are
committed with B4's own subject, then `work finish` publishes the existing commits.
Both resumes require a linear history on the approved base: the release commit with
exactly the approved paths, then only handoff or docs-pages projection commits; main
must not have moved. Each resume needs its own signature over base, head and commits.

After a failed D4, return to clean main through `transfer sync-main`, then run
`agentic-kit release run --version <version> --json`. This offers D2R, binding the
source PR and head, base, version and current commit. Approve using the exact
`next_action` printed by this dry run. After a recorded `pr-wait-ci` `GH_ERROR`,
D2R offers `resume-existing`: `transfer pr-complete` checks the original head,
waits for green CI and completes its post-merge handoff. No replacement is created.
If that PR merged before an interrupted handoff, a fresh signature binds its merge
commit, which must be on current main; `transfer post-merge-complete` finishes the
handoff without another merge. Source PR/head/base drift blocks before completion.
An unavailable lookup, no matching PR and multiple matching PRs have distinct
blockers. Original failure evidence remains in the append-only log and D4 result.

A source PR whose original head still matches but GitHub reports both
`mergeable: CONFLICTING` and `mergeStateStatus: DIRTY` needs regeneration on
current main. D2R then offers `regenerate-conflicting-original` with a fresh
signature and an explicit conflict reason. Unknown mergeability never selects
replacement. Head drift still blocks without regeneration.

Other failures retain replacement recovery, binding regenerated paths and DOI
facts as well. D2R starts `codex/release-<version>-doi-recovery` from current main, regenerates
closeout, acknowledges rules immediately before `transfer commit`, pushes, and
uses `transfer pr-create-complete --post-merge-complete` to merge the replacement
and handoff. `transfer pr-close-superseded` closes the original PR only after the
replacement has merged into the same base and its original head still matches.
The original branch is preserved. A failed recovery resumes its completed actions
after a fresh approval; it does not repeat regeneration or a completed commit.
Dirty starts, source-head drift and unrelated pre-existing recovery branches block.
If work start synchronizes a newer main, D2R stops before writing and requires
a fresh approval over the new target commit and regenerated paths.

GitHub readiness reads retry only named transient transport failures (502/503/504,
TLS timeout, connection reset or temporary DNS failure), at most twice within the
existing wait deadline. Each failed read and retry delay is included in readiness
output and retained by the calling orchestrator log. Rate limits, authorization
errors, malformed responses, head drift and red CI stop immediately. Observable
rate-limit reset information is preserved; no reset time is guessed. Mutations
are never blindly retried.

### Declared release consent

Set `release.approval: per_gate` or `release.approval: upfront` in
`.agentic/config.yaml`. With either explicit policy, execution requires
`--approved-by <owner>` and `--consent-source <work-order-or-click-reference>`.
These fields record caller-supplied attribution; they do not authenticate identity.
The default remains per-gate approval. Legacy callers without a declared policy
remain compatible, with missing attribution explicitly recorded as unspecified.

With `upfront`, the first B4 preview includes the consented release plan: version,
tag, preparation and DOI branches, publication policy, summary lines and workflow
inputs, plus B4's paths and source commit. Execute its signature once with the
attribution fields. Matching C2, C3 and D4 gates then proceed under that recorded
consent, including on resume. The only allowed commit transition is the successful
Kit B4 merge and handoff; its resulting HEAD is recorded as the publication target.
A changed version, tag, policy, workflow, summary or target commit blocks.
FAIL/BLOCKED stops the run; D2R recovery always needs a separate signed approval.
Gate subjects, approver, consent source and commit transition are retained in
the state, JSON result and append-only release log (KIT-GF-061).

C3 dispatches the workflow against the release tag and records dispatch intent
before the remote call. It takes a pre-dispatch run inventory, then searches up
to six times, two seconds apart, for the unique matching workflow_dispatch run,
head SHA and creation time. The inventory excludes older runs within GitHub's
one-second timestamp precision. Legacy dispatch states use the strict timestamp.
Missing or ambiguous identity blocks; a rerun searches the saved dispatch and
never dispatches it again. Every query is logged. Incomplete legacy identity
requires inspection, with no automatic redispatch (KIT-GF-055 follow-up).

`agentic-kit transfer pr-close-superseded <pr> --replacement-pr <merged-pr>
--expected-head-sha <sha> --json` is a dry run by default. Its `--execute` route
changes only the verified source PR's open state and emits one JSON document with
`--json`; its manifest declares `pull_request` and `network_read` remote effects.

## Preference and fallback rule

The authoritative preference and fallback policy is defined in these repository rule sources:

- `.agentic/transfer_safety_rules.yaml`
- `.agentic/transfer/one_command_transfer_protocol.yaml`

This document explains the human-facing commands. It must not duplicate the full policy payload. Local-to-LLM transfer headers, successor handoff contracts, and generated projections should render the current policy dynamically from those rule files.


## Failed CI and bounded PR output (KIT-GF-062 / KIT-GF-027)

Use `agentic-kit pr rerun-checks --pr N --json` to inspect a failed current-head
Actions run. A dry run returns `AWAITING_APPROVAL` with an `approval_signature`
over repository, PR head, run IDs, attempts and observed failed jobs. Execute with
`--execute --expected-signature SIG` only after approval. Its manifest effects
are `network_read` and `workflow_rerun`; it never merges a red PR.

The `AGP_CI_NOT_STARTED_V1` rule classifies a completed failed job as `NOT_RUN`
when it has no start (including the `0001-` sentinel), or its verified duration
is at most 3 seconds. A failed executable step always overrides that classification.
Missing step evidence, malformed timing, a pending run or a real test failure
blocks the rerun. Paginated current-attempt jobs are all inspected. The route
rechecks head and attempt immediately before execution and calls only the
failed-jobs endpoint. GitHub also reruns dependent jobs; this route never requests
a rerun of all jobs. See the [GitHub endpoint contract](https://docs.github.com/en/rest/actions/workflow-runs#re-run-failed-jobs-from-a-workflow-run). Completed failed runs with
zero jobs are eligible because no job could have executed; unavailable API data
is never treated as an empty job set. Other CI providers are outside this route.

Evidence and receipts live under the workspace temp root. They name attempted
and confirmed run IDs. Intent is saved before each remote request; a lost response
or repeated signature blocks another dispatch until the recorded attempt is
diagnosed. A new GitHub attempt requires a fresh plan and approval. Rerunning
cannot repair exhausted billing/quota; diagnose that cause before approval.

Add `--summary --json` to `transfer pr-create-complete`, `transfer pr-complete`
or `transfer pr-closeout-complete` for a result below 4 KB, with result, PR,
next action, limited failed-step details and `evidence_path`. The file preserves
all original step stdout/stderr. Detailed JSON remains available without
`--summary`; text summaries also name the evidence file when requested.

CI findings carry `ci_state: FAILED | NOT_RUN | PENDING`,
`execution_status: COMPLETED` and exit code 0: the command ran and found a domain
blocker. They retain `result_status: BLOCKED` and never authorize merge or release.
Execution/API/identity errors retain a nonzero exit code. Consumers must inspect
`result_status`, not just the process exit code. `NOT_RUN` names the signed rerun
route as its `next_action`; ordinary red CI names repair, pending CI names wait.
The workflow and release guards continue to require an explicit PASS.


## Consumer refresh CI (KIT-GF-063)

Managed workspace CI now classifies refresh PRs using manifest-derived state
and handoff paths. Only matching refresh branches with a complete, nonempty
administrative diff use `ADMIN_REFRESH_LIGHT`; the light lane still runs
`agentic-kit check`. Product, configuration or workflow changes and uncertain
diffs run the full audit suite. Adopt the template through `workspace ci-update`
or signed `kit update`. Customized CI keeps its existing topology: its owner
must explicitly wire in the installed policy module and retain the required
check in the light lane. See `docs/governance/CI_RUNTIME_POLICY_CONTRACT.md`.


## External safe merge context (KIT-GF-017)

The regular `agentic-kit transfer pr-merge-safe` route refreshes missing or stale
LLM-context carriers before its preflight. In a manifest workspace it uses the
workspace's own handoff-report location and restores known volatile files before
checking for substantive dirt. External operating layers do not acquire the
Kit repository's self-hosting rules. Expected-head matching, green PR checks,
mergeability and post-merge main CI remain required. The recovery-only context
bypass is unnecessary for normal operation.

The released 1.0.21 behavior passed the GF-017 installed-wheel fixture. Keep the
context refresh and external clean-worktree preflight together when changing this
flow; see `tools/retest_gf017_external.py` and the GF-017 report.


## Custom CI runtime-plan integration (KIT-GF-063)

Use `agentic-kit ci runtime-plan --base <sha> --head <sha> --json` with explicit
branch/event metadata or GitHub event environment. Unknown input is full.
The fragment below requires requirements-kit.txt pinned to a Kit release
containing this route (planned 1.0.25). Merge it into your existing workflow;
retain your existing Python/Node installation, checkout and test setup in the
heavy jobs. The check job is unconditional. always() ensures a failed classifier
with no output runs heavy jobs rather than skipping them.

```yaml
jobs:
  classify:
    runs-on: ubuntu-latest
    outputs:
      mode: ${{ steps.plan.outputs.mode }}
    steps:
      - uses: actions/checkout@v6
        with: {fetch-depth: 0}
      - uses: actions/setup-python@v6
        with: {python-version: '3.13'}
      - run: python -m pip install -r requirements-kit.txt
      - id: plan
        env:
          BASE: ${{ github.event.pull_request.base.sha }}
          HEAD: ${{ github.sha }}
          BRANCH: ${{ github.head_ref }}
          EVENT: ${{ github.event_name }}
        run: |
          agentic-kit ci runtime-plan --base "$BASE" --head "$HEAD" --branch "$BRANCH" --event-name "$EVENT" --json > runtime-plan.json
          python -c 'import json,os; p=json.load(open("runtime-plan.json")); f=open(os.environ["GITHUB_OUTPUT"],"a"); print("mode="+p["mode"],file=f)'
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with: {python-version: '3.13'}
      - run: python -m pip install -r requirements-kit.txt
      - run: agentic-kit check
  pytest:
    needs: classify
    if: always() && needs.classify.outputs.mode != 'light'
    runs-on: ubuntu-latest
    steps:
      - run: python -m pytest -q
  playwright:
    needs: classify
    if: always() && needs.classify.outputs.mode != 'light'
    runs-on: ubuntu-latest
    steps:
      - run: npx playwright test
```

The heavy jobs of this fragment report SKIPPED on a light pull request. Declare
their check names so the Kit's readiness routes (`pr wait-ci`, PR status,
merge-if-green, post-merge settlement) accept them (KIT-GF-073):

```yaml
gates:
  light_path_skipped_checks: [pytest, playwright]
```

A declared check counts as an accepted skip only when the Kit re-derives the
pull request as light from local Git objects (`ci runtime-plan` over
merge-base..head with the PR's head branch). On a full pull request, with
missing commits or with nothing declared, a skipped check still blocks; a
declared check that fails stays red. In the managed CI file, the classify job
may install the Kit with its own exact `python -m pip install
"agentic-project-kit==X.Y.Z"` line instead of requirements-kit.txt: `kit update`
keeps every identical pin of that file current (KIT-GF-071).


## Transfer orders with commands and published results (KIT-GF-074, KIT-GF-075, KIT-GF-076)

`agentic-kit transfer order-create` writes command actions as well as file
writes: `--run-command 'agentic-kit check --json'` (repeatable, one
shell-quoted argv each). Each command is checked against the command manifest
when the order is created. READ_ONLY Kit commands and read-only git/gh queries
need nothing; BOUNDED Kit commands and unlisted programs are written with a
`requires_allow_unlisted` warning, because `transfer remote-next` runs them only
with the local `--allow-unlisted` flag; DESTRUCTIVE Kit commands, raw git/gh
mutations, interpreters and unknown Kit commands are refused and no order is
written. An order's `agentic-kit` commands run with the workspace's own Kit.

After the order ran, `transfer remote-next` commits its results together with
its report: the files its write actions wrote, its command-run report and
`LATEST_COMMAND_RUN.txt`. The checkout then stays clean on the transfer branch,
which can be finished as a pull request. Any other change the order left behind
is never published and turns the result BLOCKED
(`unexpected_worktree_changes_after_transfer`). The `.gitkeep` carriers that
`workspace init` writes into the transfer inbox and outbox no longer block
remote-next.

