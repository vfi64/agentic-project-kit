## Unreleased

## v1.4.3 - 2026-12-30

- Fixed: `doc-registry register` accepts the empty registry written by `workspace init` and applies the external registry contract in adopting workspaces, including classes declared in `class_rules`.
- Fixed: `doc-registry register` adds an entry at the end of the documents list instead of the end of the file, so following sections such as `canonical_facts` stay intact, and it writes only text that matches the validated registry.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.4.3 DOI `10.5281/zenodo.25808564`.

Zenodo v1.4.3 DOI: 10.5281/zenodo.25808564

## v1.4.2 - 2026-12-22

- Fixed: External release preflight recognizes valid Kit commands from its installed manifest when no workspace reference is projected, and distinguishes manifest failures from unknown commands (KIT-GF-121).
- Fixed: PR branch-diff evidence treats Git's normal exit code 1 as a successful comparison with changes; invalid refs and other comparison errors remain blocking (KIT-FS-04).
- Fixed: Staging checks resolve symlinked repository roots before comparing selected paths with the Git index.
- Fixed: Terminal log upload, both Remote-Next report commits, and Next-Turn evidence refuse foreign staged paths before changing the index or committing.
- Fixed: Transfer commit, evidence commit-paths, evidence finalize-log, and agent stage-and-commit refuse foreign staged paths and leave the index intact.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.4.2 DOI `10.5281/zenodo.25545393`.

Zenodo v1.4.2 DOI: 10.5281/zenodo.25545393

## v1.4.1 - 2026-11-21

- Fixed: Evidence page tests accept a release branch without archived release evidence, and a failed release PR check reports its name and link instead of suggesting another release-run attempt.
- Fixed: The Agent Direct card and sequence show the tested Use workflow. Wide diagrams put each action and command at its arrow, and labels describe the sending actor.
- Fixed: Figure tests check word boundaries in the rendered SVGs. The generated-project walkthrough reports the verified match between the validated successor package and the five files on its simulated remote.
- Added: The website generates a ranked path chooser, a sequence diagram for each public work path, and diagrams showing the maintainer's role. The executor table includes Cursor Agent.
- Changed: The README and website explain how the Kit helps people direct AI coding agents, prioritize the available work paths and state the limits of the generated-project evidence.
- Changed: Workflow roles and steps now come from one source for the GUI and website. The walkthrough distinguishes the local successor package from repository files, and work start preserves the upstream hint alongside other blockers.
- Fixed: Work start explains how to connect a branch without an upstream, and the website walkthrough and its diagrams show the generated-project workflow, handoff and CI checks more clearly.
- Added: Source-bound, accessible wide and narrow SVGs explain control levels, repository memory and available work paths on the website.
- Changed: The website work-cycle table reads as labelled cards on narrow screens; project direction now records the Kit's primary abstraction goal and language-neutral follow-up.
- Fixed: `init` now creates the complete external operating layer used by `workspace init`, so generated projects can acknowledge rules and run the governed work cycle from their first commit. Historical partial `init` projects retain signed additive recovery; external `work finish` keeps the Kit pin guard and omits the Kit-only release scan. Journey J6 now uses this direct path; a missing handoff source returns a routed failure.
- Fixed: `generic` and `governance-wrapper` CI no longer installs a Python project or invokes `pytest` for a non-Python repository; Python project types keep their test step.
- Fixed: Website work-cycle commands retain their CLI spelling; the first-cycle story now shows agent work and manual handoff across two sessions, with clearer sources and a legible generated file map.
- Improved: Grouped website navigation and added a source-bound Codex/Claude walkthrough with a tested generated-project cycle; curated command descriptions now fail the site build when missing.
- Fixed: Invalid legacy chat handoff packages no longer write successor files or return success in text and prompt modes.
- Fixed: Generated website pages now share one navigation order and mark the current page or command area. The README and website opening explain the Kit's role, limits, and a two-session example more directly.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.4.1 DOI `10.5281/zenodo.24415051`.

Zenodo v1.4.1 DOI: 10.5281/zenodo.24415051

## v1.4.0 - 2026-11-15

- Fixed: An unclassified direct commit of the first release (no PR that could carry a category, e.g. the init or adoption commit) is listed under `Changed` with a warning instead of blocking under a publishing policy (KIT-GF-119); from the second release on an unclassified commit still blocks. `agentic-kit init` starts the new repository on `main` whatever `init.defaultBranch` says, so its first commit and the `init --github` push no longer land on `master` (KIT-GF-120).
- Fixed: The first release of a project without a previous `v*` tag no longer blocks `release run` in A2 (KIT-GF-118, owner decision 2026-11-15): without a previous tag the release is the first release, its notes start at the root commit (`release-notes-generate --first-release`, also `transfer standard-error-scan --first-release`) and list commits without a PR number as direct commits instead of blocking, only in the first release. Release tags the origin lists but the clone lacks block. The B4 gate carries `first_release` (range, root commit, direct commits), which the approval signature binds; `init` still creates no tag. Journey J6 (G4) runs `init`, the signed recovery with `--publication none`, the CI update and `release run` up to the B4 gate of the first release, without a hand tag or hand configuration; journey run steps may name a working directory inside the run root (`cwd`).
- Added: `workspace init --publication <policy>` writes the publication policy (`none`, `github`, `github+pypi`, `github+pypi+zenodo`; default unchanged) into the new manifest, also for the signed recovery of a generated project (`--recover-partial`), whose signature binds the policy. Routes that name the recovery keep the option, an invalid value fails before any write (`INVALID_PUBLICATION`), a recovery of an initialized workspace does not change its policy, and `workspace remove` recognizes the generated manifest with any policy. Nobody has to edit `.agentic/config.yaml` by hand to choose a policy (owner decision 2026-11-15 for journey J6).
- Workflow friction (owner plan 2026-11-13, slice 1): check-producer directory with CI law (G1); `work finish` without `--path` publishes existing commits (K1), always sets a release-note category from the branch kind (K2) and reports Unreleased lines the release gate would reject at the PR (G2); curated release sections no longer need three keyword categories (K3, owner E2 b); `kit update` writes the adoption line into Unreleased in curated workspaces (K4); `transfer commit` retries a held index.lock five times (K5); BLOCKED results name the resolving command (G3).
- Workflow friction slice 2a: `work finish` rebuilds the docs-pages projection after the handoff commit and commits any change before the PR, so the site staleness check has a producer on the standard path (G1, KIT-CHK-SITE-PROJECTION-FRESH).
- Workflow friction slice 2c: journey contracts (G4) run fixed workflows against the built wheel in a disposable workspace with a local origin — J1 (start, change, finish) and J3 (change already committed, then finish) — and fail CI on a BLOCKED step or a changed approval count; J2, J4 and J5 are listed as pending.
- Workflow friction slice 2c, journey J2 (G4): J2 adopts a Kit release in a curated workspace with real wheels from a loopback index (`kit update` plan and signed execution), plans the finish, emulates the merge with git and handoff steps and requires `release ready` to pass with only the adoption line; approvals now count signed executions and effects beyond none/fetch/push/network_read (owner decision 2026-11-13), so J2 needs two consents offline.
- Fixed: The managed workspace CI keys its pip cache on its managed source `.agentic/ci/agentic-gate.yaml`, so `actions/setup-python` no longer fails in a generic workspace without `requirements.txt` or `pyproject.toml` (G4 live-run preflight); `kit update` and `workspace ci-update` refresh the previous Kit-written template.
- Workflow friction slice 2b (G3): a BLOCKED or FAIL result without a resolving Kit command carries the human marker (`next_command_kind` `human`, empty `next_command`, mandatory `next_command_reason`); routed results say `next_command_kind` `kit`. The work orchestrators, `release ready`, `release prepare` and `transfer commit` comply; a ratchet test lists the remaining orchestrators as debt that may only shrink.
- Workflow friction slice 2b, second step (G3): `_emit` of the work/release commands and of `kit update`, `kit return-install` and `kit return-revert` routes every BLOCKED or FAIL payload before printing (`blocked_route.with_route`), so `release run`, `release abandon`, `work rescue` and the three `kit` commands comply; the ratchet checks the emitter by AST and its debt list drops from 32 to 26. The human-marker reason of a step that printed a Kit summary now names its `STATE=` and `NEXT=` instead of the banner line.
- Fixed: `work start` no longer blocks when `origin` was added after `workspace init` and nothing else changed (F1): `check_projection` classifies the difference as `projection_identity_bound_after_init`, and `work finish` regenerates the successor package with the origin identity in the same work cycle. Any other changed input still blocks.
- Fixed: The CI of projects generated with `agentic-kit init --github-actions` keys its pip cache on `.github/workflows/ci.yml` and `pyproject.toml`, so `actions/setup-python` no longer fails for the `generic` and `governance-wrapper` types without a dependency file (F2).
- Workflow friction, transfer orchestrators (G3): `transfer pr-complete`, `pr-create-complete`, `pr-closeout-complete`, `post-merge-complete`, `post-merge-settle`, `evidence-pr-complete`, `sync-main`, `remote-work-start`, `remote-next`, `admin-refresh-pr` and `chat-switch-complete` print only through the routing emitter `_emit_transfer`, so every BLOCKED or FAIL result names its resolving Kit command or carries the human marker with a reason, in JSON and as text lines; a missing rule confirmation names `agentic-kit rules acknowledge`. The ratchet accepts delegates that print only through routing emitters; its debt list shrinks from 26 to 15.
- Workflow friction K6: a CI wait that times out before any check left the queue reports `ci_state` `NOT_STARTED` instead of a plain timeout. `transfer pr-complete` and `pr-create-complete` then name `agentic-kit pr wait-ci <PR>` as a retry within the consent already given, with a reason that sends a person to GitHub Actions if the queue stays stuck; slow CI (`PENDING`) names the same command, `NOT_RUN` names `pr rerun-checks` (signed approval), failed CI keeps the human marker. `work finish` and `release run` keep the Kit route of a blocked nested result, and the human-marker reason of `work` reads the `STATE:`/`NEXT:` transfer summary block.
- Workflow friction G2: release checks that depend only on repository content run at the PR. `work finish` runs `transfer standard-error-scan` without `--before-release` and the Kit CI pin guard of `release prepare` before the commit (KIT-CHK-RELEASE-CONTENT-AT-PR); on the branches of a release run whose A2 passed the step is a no-op. `reference/check-producers.json` lists every step of `release ready`, `release prepare` and the `--before-release` scan under `release_path` with its stage; a test derives the steps from the source, so a new release check must be run at the PR or listed with its reason.
- Workflow friction K7 + J4: `release run` resumes a B4 that stopped before its release PR. After a stop behind the release commit (nothing pushed, or pushed without a PR) the B4 gate offers a signed resume (`resume-unpublished-release-commits`) that commits projection files B4 left uncommitted with B4's own subject and publishes the existing commits with `work finish` (K1), instead of blocking with `changed-paths-drift`. Both B4 resumes (K7 and the open-PR resume of release 1.1.4) accept a linear history on the approved base: the release commit with exactly the approved paths (approved directories included), then only handoff or docs-pages projection commits; whether the branch exists on the origin is read with `git ls-remote`, so the GitHub lookup runs only when a PR can exist. Journey J4 (G4) runs a release run in the release fixture, interrupts B4 by a refused push and requires the resume gate; the retest runner confines that fixture's remotes to the run's temporary root and drops `GH_REPO`/`GH_HOST`.
- Workflow friction K8 + J5: the Kit's own release takes the workspace route. Its curated summary is the Unreleased section, so `release run` needs no summary lines. `work finish` stops a PR with a product category (Added, Changed, Fixed, Breaking) in a curated workspace that adds no Unreleased line (`KIT-CHK-CURATED-UNRELEASED-LINE`). The changelog hygiene test reads shipped findings from the catalog instead of any mention in a released section. Journey J5 releases a curated workspace with exactly one line; no journey is pending.
- Workflow friction, workspace orchestrators (G3): `workspace adopt`, `dpa-intake`, `init`, `remove` and `upgrade`, `docs lifecycle sweep` and `dpa final-closeout-check` print only through the routing emitter `emit_routed`. Every result that ends one of them with a non-zero exit names its way on, also under its own status name (`BLOCK`, `BLOCKED_FOR_DPA_INTAKE`): a planning run of `workspace upgrade`, `workspace init` or `workspace remove` where one resolves it, otherwise the human marker with a reason. The ratchet's debt list shrinks from 15 to 8.
- Workflow friction, single commands (G3): `artifact-gc`, `chat session-start`, `workflow go`, `release-prep`, `release-publish` and `post-release-doi-closeout` print only through `emit_routed`. Every result that ends one of them with a non-zero exit names its way on: a busy state or failed step of `workflow go` names `workflow status --explain`, a DOI closeout before the release and its DOIs are verified names `post-release-check`, everything else carries the human marker with the refused path, blocker or error. `release-prep` and `release-publish` JSON now also carry `result_status`; `workflow go` refuses with exit 2 as before, now with a route. The ratchet's debt list shrinks from 8 to 2 (`init`, `github-create`).
- Workflow friction, project creation (G3): `init` and `github-create` are orchestrators with `--json` and `result_status`, and print only through `emit_routed`. JSON mode never asks: a missing project name blocks, the description defaults to `<name> project`, and a public repository needs the new `--confirm-public`. Invalid options, a missing Git, a non-empty target directory, a missing or signed-out `gh` and a refused public repository block with the human marker before anything is written (exit 2 for invalid input, 1 for a refusal or `gh`); a failing `gh repo create` after the project exists fails with the `github-create` retry in its reason. Text mode keeps the questions, asks for a public repository before creating the project, and reports refusals as `Error: …` plus route lines on stderr; `gh` and `git init` output is captured. The ratchet's debt list is empty.
- Workflow friction K9: every entry of the finding catalog carries a validated one-line `title`. `greenfield status` without `--json` prints one line per finding (id, Kit state, fixed in, title) instead of a Python dict; the JSON output and the status packaged in the wheel carry the title, so a workspace can read the catalog without the Kit's reports.
- Fixed: `transfer post-merge-complete` reports BLOCKED with a human route instead of PASS when the final known-volatile cleanup fails after a passing lifecycle (exit 2 as before, KIT-GF-112), and `artifact-gc` answers an unreadable `--older-than` with a routed `FAIL_INVALID_OLDER_THAN` result instead of a Click usage error (KIT-GF-113). The finding catalog records the fixes of #2782 and of F1 and F2 (#2786) as KIT-GF-109 to KIT-GF-111, each with an installed-wheel machine contract.
- Fixed: G3 remedy table (`g3_remedies`): a BLOCKED or FAIL whose cause a Kit command resolves names it as `next_command`. `workspace init` over an `init` project names the signed recovery (KIT-GF-114), a recovery with `--inject-ci` names the recovery without the flag and `workspace ci-update --inject-ci --execute` (KIT-GF-115), and a `release run` B4 stop names the plan run that offers the resume (KIT-GF-116). The manifest lists `push` and `release_publish` for `init` and `github-create`; `init` without `--github` stays without remote effects, so journeys count `init --github` as a consent (KIT-GF-117).

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.4.0 DOI `10.5281/zenodo.24250696`.

Zenodo v1.4.0 DOI: 10.5281/zenodo.24250696

## v1.3.0 - 2026-11-12

- Changed: External workspaces always use handoff projection v2; acceptance of external v1 projections is retired and an external v1 report enters the governed migration diagnosis. Workspaces below 1.2.0 adopt 1.1.11 first, then 1.2.0 (KIT-GF-096).
- Fixed: PR readiness no longer fails on a transient UNSTABLE merge state (KIT-GF-102).
- Fixed: External handoff projections keep a case-stable repository identity (KIT-GF-103).
- Fixed: `workspace init --recover-partial` accepts projects generated by `agentic-kit init --type python-cli|python-lib|governance-wrapper` by mapping the generator type to the workspace type (KIT-GF-104).
- Fixed: Transfer diagnostics scan a root nested in another repository instead of trusting that repository's ignore rules (KIT-GF-105).
- Fixed: The known-bad pattern scan applies its `tmp`/`.venv` exclusions relative to the project root, so projects below a directory named `tmp` are scanned (KIT-GF-106).
- Fixed: `transfer post-merge-check` reports unknown successor-package ancestry (e.g. in a shallow clone) as BLOCKED instead of requesting a package refresh (KIT-GF-107).
- Fixed: The absolute-path portability and ns-legacy reference audits no longer pass a root nested in another repository that ignores it (KIT-GF-108).

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.3.0 DOI `10.5281/zenodo.24169348`.

Zenodo v1.3.0 DOI: 10.5281/zenodo.24169348

## v1.2.0 - 2026-11-03

- Fixed: Allow initialized external workspaces to explicitly add a missing managed CI workflow through `workspace ci-update --inject-ci`, retaining custom-file and stale-plan guards (KIT-GF-101).
- Fixed: Resolve conflicted files during an owned detached-HEAD rebase while preserving branch and target guards (KIT-GF-100).
- Fixed: Preserve the repository identity in target handoff previews by decoding Git-quoted origin values in the target and writing Git syntax in future planners. Legacy 1.1.11 payloads remain compatible; real-wheel regressions now use a GitHub-shaped origin distinct from the project name (KIT-GF-099). No release or v2 activation is performed by this fix.
- Changed: Enable external handoff projection v2 for release B (KIT-GF-094). First adopt release A **1.1.11**, then B. All known external workspaces must adopt A before B is released.
- Changed: External content merges with current captured inputs require no refresh-only PR. Chat switches keep versioned handoff projections byte-identical; volatile identity remains in the ignored runtime file, producing no tracked handoff diff. Self-hosting retains its existing lifecycle.
- Fixed: The release-check advisory covers installations below 1.1.11. A direct jump from **1.1.10 or older** to B requires the documented migration route followed by another `kit update`; missing original adoption evidence leaves no governed installation return. KIT-GF-096 must remove external v1 compatibility no later than the second release after B.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.2.0 DOI `10.5281/zenodo.23910692`.

Zenodo v1.2.0 DOI: 10.5281/zenodo.23910692

## v1.1.11 - 2026-11-01

- Fixed: Stage external projection v2 across two releases: A retains v1 behavior while shipping the future migration planner; only a separately approved B activates the package-owned switch (KIT-GF-097).
- Fixed: Record normal update adoption evidence and return to the exact prior pinned version instead of hard-coded 1.1.10; preserve signed package identity, artifact hashes, exact file restoration and fresh-process checks (KIT-GF-098, KIT-GF-095).
- Fixed: Verify first adoption with the installed predecessor and real A/B/A-prime wheels; document direct legacy-to-B completion through existing routes and the missing-evidence return boundary. GF-094 remains PARTIAL until B; GF-096 expires from B. External deterministic content freshness remains inactive in A.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.1.11 DOI `10.5281/zenodo.23864349`.

Zenodo v1.1.11 DOI: 10.5281/zenodo.23864349

## v1.1.10 - 2026-10-31

- Fixed: Repaired the release check of an editable installation: it reads the running package version instead of the stale distribution metadata of its last editable install and reports differing metadata as metadata_version. The check stays read-only and bounded; an unimportable package is UNKNOWN without a guessed version. A regression machine contract with an editable fixture covers it (KIT-GF-093).

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.1.10 DOI `10.5281/zenodo.23844213`.

Zenodo v1.1.10 DOI: 10.5281/zenodo.23844213

## v1.1.9 - 2026-10-31

- Added: Optional single-index stable Kit release discovery and latest-version update planning with unchanged offline status, stable post-release support and exact signed execution (KIT-GF-092).
- Fixed: Reuse state-bound successful PR closeout evidence across nested wrappers; retain full checks whenever repository, remote or handoff evidence changes.
- Fixed: Assign released versions to closed findings during release preparation, include finding IDs in guarded B4 approval, and block missing version evidence before metadata writes (KIT-GF-091).

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.1.9 DOI `10.5281/zenodo.23840219`.

Zenodo v1.1.9 DOI: 10.5281/zenodo.23840219

## v1.1.8 - 2026-10-29

- Fixed: Kit synchronization fetches release tags without overwriting local tags, and release-status reports a missing local release tag instead of falling back silently to prepared (KIT-GF-090).
- Preserve annotated local tags during atomic synchronization and diagnose divergent tag targets; regression tests cover conflicts, idempotency and current_verified recovery with local bare origins (KIT-GF-090).

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.1.8 DOI `10.5281/zenodo.23771530`.

Zenodo v1.1.8 DOI: 10.5281/zenodo.23771530

## v1.1.7 - 2026-10-27

- Fixed: Refresh the Kit review matrix after release manifest synchronization and stop preparation if its generator fails, while leaving consumer workspaces and dry runs unchanged.
- Fixed: Run the four owned-runtime finding retests from an installed wheel; the owned interpreter now shares the dependencies beside the Kit in site-packages instead of starting without typer (KIT-GF-089).
- Fixed: Complete local upstream merges through explicit Kit previews and bound approvals, preserving conflicts and history with guarded continue and abort actions.
- Generate task-first website navigation, metadata-bound command detail pages and a source-bound self-hosting history with explicit evidence and authorization limits.
- Add reproducible version-delta acceptance for external bootstrap recovery, including all work-check profiles, preserved dirty planning state and selective local commits, while retaining the unknown-file collision guard.
- Recover partially generated external workspaces through a signed additive initialization plan, preserve project documents and provenance, and block Kit-internal gates until the external rule basis is initialized and valid (KIT-GF-087, KIT-GF-088).
- Share identity-bound task routes between command selection and website guidance, with explicit unknown states and no execution authority.
- Present the historical work-order findings and offline gate comparison on a source-bound evidence page, with explicit applicability denominators, mitigation scope and benchmark limitations.
- Refresh the optional generated website after archiving release evidence, include its declared projection paths in the signed E1 gate and archive commit, and stop before the archive commit or push if rendering fails.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.1.7 DOI `10.5281/zenodo.23698043`.

Zenodo v1.1.7 DOI: 10.5281/zenodo.23698043

## v1.1.6 - 2026-10-25

- Fixed: Prevent entrypoint synchronization and release preparation with an installed Kit older than workspace CI pins (KIT-GF-086).
- Repair the context benchmark's planning fault injection and isolate reference solutions from agent-visible Git history; require T1's actual target gate to fail before accepting its self-test, preserve failed-run evidence, and record the pilot's validity limitations.
- Complete the six remaining local finding machine contracts (KIT-GF-014, 015, 021, 032, 045 and 067): exercise the repaired continuation/fact checks, isolate the installed Kit in an owned interpreter, and run real release readiness with a local origin and committed successor package. Keep missing-contract and remote/release cases fail-closed; consumer VERIFIED_FIXED remains evidence-owned.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.1.6 DOI `10.5281/zenodo.23651539`.

Zenodo v1.1.6 DOI: 10.5281/zenodo.23651539

## v1.1.5 - 2026-10-22

- Run every repository-content check of the release-time `standard-gates-audit-suite` on each PR (a checkout test driven by the suite's own command list; only the state checks `release-publish --dry-run` and `audit-status-current-state` stay with the release run), and treat legacy shell-route calls quoted in the greenfield finding catalog as evidence, not as current instructions (KIT-GF-085, found when the first 1.1.5 release run stopped in `release ready`).
- Give six more local retests a machine contract (release preparation, CI template refresh and protection, CI runtime plan); contracts may name the running Kit's version as `{kit_version}`; one retest of the Kit's own release path is reclassified as a release-run retest (slice report of 2026-10-21, c1b).
- Give 21 more local finding retests a machine contract (executable retests, next part): `greenfield retest` now proves 21 more already released fixes itself (listed in the slice report of 2026-10-21 under docs/reports/greenfield/); each run uses its own OS temp root and may name the running Kit's interpreter as `{kit_python}`. The contracts found two defects: `transfer command-reference-check` ran the Kit's own test file in external workspaces and always failed (now it compares the workspace reference with the installed Kit and names stale files, KIT-GF-083), and `docs-audit` failed in a freshly initialized workspace because the empty successor package directory counted as an incomplete package (KIT-GF-084).
- Give up a stopped release run through the Kit: `release abandon --version <v>` plans, then with the plan's signature and an attributed consent deletes the release branch through `transfer branch-delete` (closing its unmerged PR), checks that the PR is closed, and archives the run state under `<tmp>/release-run-archive/`; it refuses while a tag, a GitHub Release, an approved publication gate or a merged release PR exists (KIT-GF-081). A failed wheel download in `kit update` is retried twice, every attempt is logged, and the blocker names the file and the error (KIT-GF-082).

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.1.5 DOI `10.5281/zenodo.23564978`.

Zenodo v1.1.5 DOI: 10.5281/zenodo.23564978

## v1.1.4 - 2026-10-20

- Wait for required checks that start late and let a blocked release finish its own release PR: `gates.required_checks` names checks `pr wait-ci` must see before readiness passes, so a required job that starts after other jobs is awaited instead of missed (the Kit declares `test`, KIT-GF-079); after a blocked B4 the release run completes its own open release PR when the branch holds exactly the release commits on an unchanged main (KIT-GF-080).
- Run the Kit's own CI suite in three deterministic shards: a test runs in shard `sha256(nodeid) % 3` with four xdist workers and work stealing, and the required `test` job passes only when the shards together ran exactly the full collection without failures (`python -m agentic_project_kit.ci_test_shards check`); the gate mode is classified once in a `classify` job, shards never report as skipped, and the extracted test wheel is built once per test process instead of once per module.
- Wait long enough for CI in releases: `work finish --ci-timeout-seconds` (default 900 instead of a fixed 300) and the release run passes the wait to every work finish, a DOI step that stopped on a CI timeout resumes its unchanged DOI pull request instead of regenerating it, and the evidence archive step completes its own open archive pull request when the evidence is byte-identical (KIT-GF-078).

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.1.4 DOI `10.5281/zenodo.23505873`.

Zenodo v1.1.4 DOI: 10.5281/zenodo.23505873

## v1.1.3 - 2026-10-20

- Make external retests executable: every catalog retest gets an execution class derived from the installed command manifest (`local`, `owner_remote`, `kit_release`), retest commands must name declared routes and options, and a local retest may carry a machine contract (a fixture the Kit builds, `agentic-kit`/`git` steps and exact expectations). `agentic-kit greenfield retest --id <id> | --all` runs the contracts with the installed Kit in a temporary workspace and reports PASS or FAIL per finding; a retest without a contract or one that needs GitHub or a release is reported as not verified, so the run is INCOMPLETE (exit 3), never PASS. Contracts exist for eight findings so far, and every retest must now name an existing route (KIT-GF-070, partial).
- Declare the push of `transfer remote-next` and `transfer remote-work-start` in the command manifest; both declared only `fetch` although they publish to the transfer or work branch (KIT-GF-077).

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.1.3 DOI `10.5281/zenodo.23499779`.

Zenodo v1.1.3 DOI: 10.5281/zenodo.23499779

## v1.1.2 - 2026-10-19

- Let `transfer order-create` write command orders: `--run-command '<argv>'` is checked against the command manifest when the order is created, flags commands that need the local `--allow-unlisted`, refuses commands no flag could allow, and an order's `agentic-kit` commands run with the workspace's own Kit instead of whatever PATH finds (KIT-GF-074).
- Publish what a transfer order produced: after the order ran, `transfer remote-next` commits the files its write actions wrote, its command-run report and `LATEST_COMMAND_RUN.txt` together with its report, so the checkout ends clean on the transfer branch; changes the order did not declare are never published and turn the result BLOCKED (KIT-GF-075).
- Stop counting the `.gitkeep` carriers that `workspace init` writes into the transfer inbox and outbox as obsolete transfer files, which blocked every `transfer remote-next` of a freshly initialized workspace (KIT-GF-076).
- Accept a consumer's light-path checks as SKIPPED only on a light pull request: a workspace names them under `gates.light_path_skipped_checks` in `.agentic/config.yaml`, and `pr wait-ci`, PR status, merge-if-green and post-merge settlement accept them when the Kit re-derives the `ci runtime-plan` classification of the pull request as light; on a full pull request, or when nothing is declared, a skipped check still blocks (KIT-GF-073).
- Let `kit update` maintain every Kit pin of the managed CI file, so a separate classify job beside the gate job is updated too; all pins must name the same exact version on their own `pip install` line (KIT-GF-071).
- Scope the external rule-mechanism inventory's surface evidence to the lines carrying its anchor instead of whole files, so unrelated edits of `.agentic/config.yaml` or the rules README keep `rule-registry check` PASS (inventory schema 2; a schema 1 inventory is refreshed by bootstrap), and let a signed `kit update` re-derive a Kit-derived inventory with the updated Kit; a hand-reviewed inventory is never touched (KIT-GF-072).

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.1.2 DOI `10.5281/zenodo.23484996`.

Zenodo v1.1.2 DOI: 10.5281/zenodo.23484996

## v1.1.1 - 2026-10-19

- Harden release run after 1.1.0: report C3 as `WAITING` with the pending environment while the package-index run waits for a deployment approval, settle C3 from the finished workflow run instead of a `gh run watch` that gave up, and resume an unchanged, already approved gate without asking again (a changed gate still asks).
- Add `release.changelog_summary: curated`: a release's CHANGELOG section carries the curated summary lines only (by default the Unreleased entries, which must all be covered) instead of also listing every PR title; the Kit repository uses it.
- Add `--release-note-category` to `transfer pr-create-complete`, so PRs created through it are classified for release notes like those of `work finish`.
- Stop `release-status --include-remote` from reporting a published GitHub release as missing: `gh` exits 1 for every error, so only a not-found answer now counts as missing, and a failed `gh release view` (for example a refused GraphQL call) falls back to the REST release endpoint; this blocked release-run step D5 for 1.1.0.
- Test the release-projection drift signal on fixtures instead of the live repository: between a DOI closeout PR and the administrative handoff refresh the release block drifts by design, and the live assertion failed CI on the 1.1.0 DOI PR.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.1.1 DOI `10.5281/zenodo.23481104`.

Zenodo v1.1.1 DOI: 10.5281/zenodo.23481104

## v1.1.0 - 2026-10-17

- Upgrade note for 1.0.x: transfer and typed work orders that run BOUNDED Kit commands, BOUNDED cockpit actions or unlisted commands now need the local `--allow-unlisted` flag; DESTRUCTIVE Kit commands, raw git/gh mutations and interpreters are refused in every order; transfer orders need a full 40-character `expected_current_head` bound to the commit they were written on; `work-order run --execute`, the next-turn.py slot and the `current.sh` slot report `BLOCKED_RETIRED_LANE`. Orders that ran under 1.0.25 can therefore stop and must be rewritten.
- Report a real conflict from `transfer rebase-on-upstream` instead of `CONFLICT: no`, keep the in-progress rebase as evidence and block when the conflict state cannot be observed; read `.git/config` with repeated keys such as several `remote.origin.fetch` lines; let `commands sync-entrypoints --execute` refresh the DPA readiness command-manifest ACK, so a manifest change no longer needs a separate release-prepare step.
- Add `agentic-kit context report`, which measures the files a successor is told to read (about 210,000 estimated tokens, 135,000 of them the command manifest), and `agentic-kit context render --profile slice|planning|release|handoff`, which renders a deterministic task packet of about 3,600 estimated tokens from the same authorities: current ACK, every execution-contract rule, manifest excerpts of the profile's commands, gates, open plan items and a checksummed path list for everything left out. Add the part 2 context benchmark harness with five tasks, deterministic success and ledger method checks, a no-LLM self-test, and its preregistration (`docs/reports/context_budget_20261016/`); the LLM runs await an owner decision.
- Fix `transfer remote-next` and `transfer continue` crashing with a ScannerError on every transfer order that starts with the required `COMMAND_MANIFEST_ACK` line, so no order could complete remote-next; found by the new offline gate benchmark (`docs/reports/gate_benchmark_20261016/`), which detects 11 of 11 injected faults on `main` against 5 of 10 on 1.0.25.
- Add `agentic-kit audit-drift-signals`, a report-only measurement of release-projection drift, refresh chains after product merges and Kit/consumer finding status, each with its denominator; `agentic-kit ledger report` now lists repeated failures by fingerprint and `--write-finding-drafts` writes local drafts that are never overwritten; the test suite no longer writes to the invocation ledger.
- Add a local invocation ledger: every `agentic-kit` process start (and in-process calls an orchestrator reports) is recorded with command name, timing, return code, Kit version, branch and call-tree ids, never arguments, in the git-ignored `.agentic/tmp/invocation-ledger/`; on in the Kit repository, opt-in elsewhere, bounded retention, and a ledger failure never changes a command's result. `agentic-kit ledger report` summarises it read-only. `agentic-kit doc-registry register` gains `--status`, `--review-policy` and `--summary`, so new runbooks are registered without hand edits.
- Retire the unrestricted work-order lanes: `work-order run --execute`, the next-turn.py fixed slot (`next_turn_runner`, GUI work-order run) and the `current.sh` agent command slot no longer execute code; they report `BLOCKED_RETIRED_LANE` and point to typed work orders, transfer orders and the planner executor (WOTB-04, WOTB-09). The commands are removed after a deprecation window.
- Bind the freshness anchor of a transfer order to the commit it was written on: a full 40-character hash equal to `HEAD` for an uncommitted order or to the parent of the commit that last changed it, checked again after switch and pull on every `transfer remote-next` path including `transfer continue`, so the order that runs is the order that was validated (WOTB-07, WOTB-08). Orders with short anchors, or changed after anchoring, now stop as stale.
- Confine every path named by a work order to the repository, refusing `..` segments and symlinks (WOTB-03, WOTB-06), and take command authority for typed and transfer orders from the command manifest: READ_ONLY Kit commands and read-only git/gh queries run, BOUNDED Kit commands, BOUNDED cockpit actions and unlisted commands need the new local `--allow-unlisted` flag, and DESTRUCTIVE Kit commands, raw git/gh mutations and interpreters are refused however they are wrapped (WOTB-01, WOTB-02, WOTB-05). Orders that ran BOUNDED or non-Kit commands now stop with a refusal that names the flag.
- Route the remote pushes, branch switches, pulls and branch deletions of the `workflow` helpers through the Kit's governed primitives; refuse evidence uploads that would carry staged changes or unpublished commits, keep remote-only evidence branches of other checkouts, and reject option-like branch names in work orders (command usage audit F4).
- Derive the handoff-state release block from post-release DOI closeout evidence during the administrative handoff refresh, so successor chat handoffs no longer report version 0.4.13 (self-hosting audit HD-08).
- Print the text summary of `agentic-kit release run` without `--json` instead of raising `KeyError: 'returncode'` on blocked or awaiting runs (command usage audit F1).
- Record DOI for release 1.0.25
- Archive release 1.0.25 evidence
- Add command usage audit
- Archive self-hosting history and drift audit
- Sync handoff release block from release evidence; fix release run text output
- Plan Kit control-effectiveness measurement
- Route workflow helper git mutations through Kit primitives (F4)
- Review the work-order trust boundary with negative tests
- Confine work-order paths and take command authority from the manifest
- Bind transfer order freshness to the commit the order was written on
- Retire the unrestricted work-order lanes
- Add a local invocation ledger for Kit commands
- Measure known drift classes and detect repeated failures
- Add an offline gate benchmark and fix ACK-headed transfer orders
- docs: Plan website quickstart, shared task navigation and held-out gate review
- Measure the context baseline and prepare the context benchmark
- Fix rebase conflict reports, repeated Git config keys and DPA ACK sync
- Prepare the changelog for release 1.1.0

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.1.0 DOI `10.5281/zenodo.23440577`.

Zenodo v1.1.0 DOI: 10.5281/zenodo.23440577

## v1.0.25 - 2026-10-13

- Bootstrap external rule inventories with signed writes and applicability diagnostics (KIT-GF-RULE-REGISTRY-BOOTSTRAP).
- Export schema-versioned external findings and archive signed completed release evidence through Kit workflows (KIT-GF-066).
- Retest external workspace initialization, canonical handoff, first work start, repair escalation and contract-first execution with installed-wheel regression tests (KIT-GF-001, KIT-GF-003, KIT-GF-005, KIT-GF-013, KIT-GF-016).
- Expose conservative runtime plans for custom CI and document tested refresh-only light jobs (KIT-GF-063).
- Resolve workspace-owned Kit executables across release, transfer, GUI and successor handoff adapters with external regression tests (KIT-GF-067).
- Honor authoritative publish verdicts including external SKIP checks and resume C1 with recorded B4 consent (KIT-GF-069).
- Declare external legacy-audit evidence paths and verify undeclared compatibility against released-wheel tests (KIT-GF-068).
- Record DOI for release 1.0.24
- Add signed external rule-registry bootstrap (KIT-GF-RULE-REGISTRY-BOOTSTRAP)
- Export external finding status and archive completed release evidence (KIT-GF-066)
- Retest external lifecycle, handoff and governed execution (KIT-GF-001/003/005/013/016)
- Expose conservative runtime plans for custom CI (KIT-GF-063)
- Resolve owned Kit executables across diagnostics and adapters (KIT-GF-067)
- Honor authoritative publish verdict and resume C1 (KIT-GF-069)
- Declare external evidence contexts for legacy audit (KIT-GF-068)

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.25 DOI `10.5281/zenodo.23346451`.

Zenodo v1.0.25 DOI: 10.5281/zenodo.23346451

## v1.0.24 - 2026-10-13

- Add an optional guided Kit GUI with task-oriented tabs, shared guarded actions, persistent activity output and background execution feedback; preserve the original GUI.
- Harden GUI command discovery and result handling, preserve task drafts across view changes and keep task/approval context separate when switching projects.
- Explain Kit purpose, target audience, architecture and bounded practice evidence through generated website pages; keep Guided GUI operational and Windows/Linux acceptance open.
- Record DOI for release 1.0.23
- docs: reconcile release planning, integrate PAA and restore DPA evidence
- Explain Kit purpose, architecture and bounded practice evidence on website
- Add optional guided Kit GUI over shared guarded workflows

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.24 DOI `10.5281/zenodo.23336642`.

Zenodo v1.0.24 DOI: 10.5281/zenodo.23336642

## v1.0.23 - 2026-10-10

- Verify automatic context-carrier recovery for external safe merges with released Kit 1.0.21 and add regressions preserving CI, head and worktree guards (KIT-GF-017).
- Fix consumer refresh PR CI with manifest-derived state paths, conservative full-suite fallback and protected target-version managed CI adoption (KIT-GF-063).
- Add signed workspace Kit updates with verified release wheels, preserved CI customization, target-version entrypoints and check/doctor validation (KIT-GF-051).
- Fix workspace-owned Kit discovery without global PATH assumptions and expose shared installation diagnostics (KIT-GF-021).
- Add signed reruns for never-started failed PR checks with current-head guards and durable receipts (KIT-GF-062).
- Fix PR orchestration with bounded summary output, full file evidence and structured CI findings distinct from execution errors (KIT-GF-027).
- Fix bounded GitHub readiness read retries, precise lookup diagnostics and signed original DOI PR resumption, with regeneration only for confirmed conflicts and no duplicate publication.
- Fix release API failure recovery and original DOI PR resume
- Fix confirmed DOI PR conflict recovery
- Fix DOI closeout for release 1.0.22
- Fix signed CI recovery and compact PR findings
- Add signed workspace Kit updates
- Fix consumer workspace refresh CI
- Fix external safe-merge context regression coverage

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.23 DOI `10.5281/zenodo.23276222`.

Zenodo v1.0.23 DOI: 10.5281/zenodo.23276222

## v1.0.22 - 2026-10-09

- Fix Kit release preparation to consume only carried Unreleased entries, preserve unmatched changes and keep reruns stable (KIT-GF-064).
- Fix release-run steps and consent to follow publication targets, require the package workflow and support a configured branch prefix (KIT-GF-065).
- Fix pure JSON stdout for transfer capability blockers and early input/runtime failures without changing exit codes or actions (KIT-GF-023).
- Fix external workspace documentation audits to use declared documents, version anchors, registry classes and lifecycle policy; discover release authority evidence under workspace report paths (KIT-GF-035).
- Record DOI for release 1.0.21
- Fix external workspace documentation audits
- Fix pure JSON transfer output
- Fix release publication policy steps
- Fix Kit release changelog consumption

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.22 DOI `10.5281/zenodo.23265257`.

Zenodo v1.0.22 DOI: 10.5281/zenodo.23265257

## v1.0.21 - 2026-10-09

- Fix external GitHub publication checks with generated command references (KIT-GF-049).
- Fix precise changelog layout diagnostics and reject lossy release preparation (KIT-GF-052).
- Fix package-index workflow visibility retries and resumable dispatch identification (KIT-GF-055).
- Fix external release preparation consuming released Unreleased entries (KIT-GF-060).
- Add attributed release consent with per-gate or upfront approval and drift checks (KIT-GF-061).
- Validate release regression coverage with 3235 passing tests, Ruff, documentation gates and doctor checks.
- Record DOI for release 1.0.20
- Fix release consent, changelog consumption and dispatch recovery
- Fix precise release changelog layout diagnostics

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.21 DOI `10.5281/zenodo.23256016`.

Zenodo v1.0.21 DOI: 10.5281/zenodo.23256016

## v1.0.20 - 2026-10-08

- Fix packaged command-reference refresh in external workspaces (KIT-GF-022).
- Fix PR release-note classification through work finish metadata (KIT-GF-048).
- Fix GitHub release checks for external workspaces without Kit documentation systems (KIT-GF-049).
- Fix recovery deleting the local rule acknowledgement required for commits (KIT-GF-053).
- Fix release audits scanning Git-ignored runtime folders (KIT-GF-054).
- Fix package-index publication inputs and dispatched workflow identification (KIT-GF-055).
- Fix post-release-check JSON support used by release run (KIT-GF-056).
- Fix implementation-backed remote-effect declarations in the command manifest (KIT-GF-057).
- Fix DOI closeout facts landing outside the matching release section (KIT-GF-058).
- Fix blocked DOI closeout recovery through a signed resumable Kit gate (KIT-GF-059).
- Record the verified Zenodo DOI for release 1.0.19.
- Fix packaged reference refresh and ignored audit scans
- Fix release run package publication checks
- Fix external release publish checks
- Fix DOI closeout changelog section
- Fix blocked DOI closeout recovery
- Fix command manifest remote effects
- Fix work finish metadata and recovery acknowledgement
- Fix unreleased changelog list formatting
- Fix DOI closeout for release 1.0.19

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.20 DOI `10.5281/zenodo.23239560`.

Zenodo v1.0.20 DOI: 10.5281/zenodo.23239560

## v1.0.19 - 2026-10-06

- Add the governed release run orchestrator `agentic-kit release run` with resumable, signature-bound approval gates (KIT-GF-047).
- Add the read-only `agentic-kit ci status` verdict for commits and branches without a pull request, and remote-effect metadata for every command in the manifest (KIT-GF-024/025).
- Repair post-merge-complete: the caller's CI budget reaches the follow-up wait, and a pending follow-up CI is reported as PENDING without starting a fallback (KIT-GF-050 A).
- Repair admin-refresh-pr in external workspaces: the handoff state is read from the workspace layout, a missing state file is skipped before any branch exists, and a failed fallback returns to main (KIT-GF-050 B).
- Harden Kit temp artifacts to respect TMPDIR (KIT-GF-028).
- Record the verified Zenodo DOI for release 1.0.18.
- Record verified DOI for release 1.0.18
- Fix TMPDIR-aware Kit temp artifacts
- Add release run orchestrator
- Add CI status command
- Fix post-merge follow-up CI wait (KIT-GF-050 A)
- Fix post-merge fallback in external workspaces (KIT-GF-050 B)

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.19 DOI `10.5281/zenodo.23196055`.

Zenodo v1.0.19 DOI: 10.5281/zenodo.23196055

## v1.0.18 - 2026-10-05

- Scope: fixes the agp-Cockpit greenfield findings KIT-GF-042 and KIT-GF-046
- Record verified DOI for release 1.0.17
- Fix ci-update overwriting customized CI templates (KIT-GF-042)
- Fix work finish rule acknowledgement before the handoff commit (KIT-GF-046)

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.18 DOI `10.5281/zenodo.23166532`.

Zenodo v1.0.18 DOI: 10.5281/zenodo.23166532
## v1.0.17 - 2026-10-05

- Scope: fixes the agp-Cockpit greenfield findings KIT-GF-030, KIT-GF-031 and KIT-GF-039 to KIT-GF-045
- Record verified DOI for release 1.0.16
- Fix work finish PR flow findings
- Protect modified managed CI workflows
- Let communication refresh travel with work branch
- Harden PR lifecycle completion
- Fix release publish tags and lifecycle headers
- Let release orchestrators pass explicit changelog summary lines (KIT-GF-045)

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.17 DOI `10.5281/zenodo.23161697`.

Zenodo v1.0.17 DOI: 10.5281/zenodo.23161697
## v1.0.16 - 2026-10-04

- Record release 1.0.15 DOI closeout
- Fix managed workspace CI template
- Add release button foundation
- Fix release closeout quality gates
- Harden successor final head identity

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.16 DOI `10.5281/zenodo.23137179`.

Zenodo v1.0.16 DOI: 10.5281/zenodo.23137179
## v1.0.15 - 2026-10-03

- Record release 1.0.14 DOI closeout evidence for the verified GitHub Release and Zenodo archive
- Add workspace-derived release version anchors for external workspaces (KIT-GF-032 slice A)
- Add release-prep, release-status and release scan support for external workspaces (KIT-GF-032 slice B)
- Scope documentation readiness to external workspaces: Kit self-hosting audits are skipped and doc_lifecycle warn stays non-blocking (KIT-GF-032 slice C)
- Add a private tag release-publish route for publication none: annotated tag and tag push without GitHub Release, PyPI or Zenodo (KIT-GF-032 slice D)
- Let release ready pass in external workspaces with publication none: refreshed LLM-context carriers, workspace temp root and private release-notes fallback (KIT-GF-032 slice E)

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.15 DOI `10.5281/zenodo.23126837`.

Zenodo v1.0.15 DOI: 10.5281/zenodo.23126837
## v1.0.14 - 2026-10-03

- Remove temporary live publication marker
- Record GF-009 private released-package retest
- Document standing PR and handoff authorization
- Add lossless main rescue workflow
- Add private publication-none release policy

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.14 DOI `10.5281/zenodo.23120536`.

Zenodo v1.0.14 DOI: 10.5281/zenodo.23120536
## v1.0.13 - 2026-09-16

- Zenodo DOI verification pending for v1.0.13.
- Fail closed before release side effects
- Require verifiable slice closeout proof
- Accept verified closeout recovery proof
- Recognize verified outer closeout follow-up
- Close GF-007 provenance with external fixture evidence
- Close remaining Greenfield implementation findings
- Fix generated-project context gate and release tag validation

## v1.0.12 - 2026-09-15

- Zenodo DOI verification pending for v1.0.12.
- Harden release publishing to fail closed on mismatched release commits.
- Verify release metadata and tag identity before live publication.
- Preserve deterministic release evidence and post-merge handoff checks.

## v1.0.11 - 2026-09-15

- Zenodo DOI verification pending for v1.0.11.
- Fail closed on stale continuation authority
- Persist generated transfer inbox carrier
- Preserve workspace-init provenance during adoption
- Restore volatile handoff files before PR closeout
- Classify provenance adoption in release notes

## v1.0.10 - 2026-09-13

- Zenodo DOI verification pending for v1.0.10.
- Record release 1.0.9 DOI closeout
- Plan context budgets and structural evidence evaluation
- Harden patch recurrence workflow guard
- Skip self-hosting workflow guard checks externally
- Treat external transfer dirs as local workspace state
- Harden external transfer target branch closeout
- Allow admin refresh from remote base refs
- Close greenfield branch cleanup idempotence
- Classify admin refresh release notes

## v1.0.9 - 2026-09-06

- Record release 1.0.8 DOI and PyPI closeout
- Add document headroom warning budgets
- Fix external workspace first-cycle gates
- Fix work start from integration refs
- Harden greenfield workflow closeout routing
- Harden external PR lifecycle context
- Keep command-for JSON warning-free
- Treat successor projections as recoverable volatile state

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.9 DOI `10.5281/zenodo.22541661`.

Zenodo v1.0.9 DOI: 10.5281/zenodo.22541661
## v1.0.8 - 2026-08-31

- Record release 1.0.7 DOI closeout
- Preserve substantive anchor across refresh-only handoff
- Record B1 cycle 006 merge wrapper retest
- Refresh chat-switch handoff package
- Treat external rule ack as volatile carrier
- Resolve wrapper entrypoint for external workspaces
- Expand untracked dirs in PR create preflight
- Propagate PR base branch through completion wrappers
- Resolve sync-main wrapper entrypoint
- Normalize sync-main volatile session state
- Accept volatile ack in post-merge preflight
- Use workspace paths for post-merge reports
- Handle external successor post-merge refresh
- Close out Comm-SCI cycle 007 evidence
- Handle committed CURRENT_HANDOFF drift in admin refresh
- Refresh status post-merge field as multiline
- Mark status projection retest pass
- Prepare release 1.0.8
- Handle release status HTTP timeouts

Post-release verification complete: GitHub Release exists, PyPI publishes `agentic-project-kit==1.0.8`, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.8 DOI `10.5281/zenodo.22213857`.

Zenodo v1.0.8 DOI: 10.5281/zenodo.22213857
## v1.0.7 - 2026-08-29

- Record v1.0.6 DOI closeout
- Finalize B1 community post evidence
- Fix public site pre-post details
- Assess refresh receipt feasibility
- Harden deterministic CI runtime policy
- Keep admin refresh light CI diagnostic-only
- Accept combined post-merge refresh as light CI
- Fix admin refresh light push diff evidence
- Optimize deterministic CI runtime
- Handle optional skipped shadow check in merge gates
- Fix pr-merge-safe self-hosting context
- Classify post-v1.0.6 release note items
- Harden status admin refresh descendant projection

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.7 DOI `10.5281/zenodo.22159845`.

Zenodo v1.0.7 DOI: 10.5281/zenodo.22159845
## v1.0.6 - 2026-08-26

- Record v1.0.5 DOI closeout
- Record B1 Comm-SCI cycle 003 results
- Record B1 Comm-SCI cycles 004 and 005
- Support external workspace rule acknowledgement
- Complete B1 evidence closeout and website projection
- Harden GitHub Actions closeout loop handling

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.6 DOI `10.5281/zenodo.22116691`.

Zenodo v1.0.6 DOI: 10.5281/zenodo.22116691
## v1.0.5 - 2026-08-25

- Close out release v1.0.4 DOI metadata
- Reconcile planning after v1.0.4
- Record release-environment gate findings
- Classify remote hygiene state
- Revalidate Hermes executor boundary
- Define B1 refresh metric
- Prepare B1 Comm-SCI realbetrieb
- Freeze B3 safety audit baseline
- Audit B3 workspace command safety batch
- Audit B3 boot and cockpit command safety batch
- Record B1 Comm-SCI cycle results
- Fix external command manifest fallback
- Record B1 Comm-SCI cycle 002 results
- Record B1 closeout settle observation
- Fix external context merge preflight
- Fix external post-merge base branch checks
- Classify B1 release note titles

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.5 DOI `10.5281/zenodo.22090891`.

Zenodo v1.0.5 DOI: 10.5281/zenodo.22090891
## v1.0.4 - 2026-08-23

- Close out v1.0.3 DOI metadata with preserved release evidence.
- Add governed Planner-Kit-Executor surface with dry-run defaults, bounded action guards, and command-manifest governance.
- Add measured first-chat onboarding with route-selection documentation, workspace-detection scope anchors, and regression coverage.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.4 DOI `10.5281/zenodo.22072575`.

Zenodo v1.0.4 DOI: 10.5281/zenodo.22072575
## v1.0.3 - 2026-08-23

- Close out v1.0.2 DOI metadata
- Harden PR lifecycle settle cleanup
- Preserve release evidence, handoff continuity, and bounded PR lifecycle cleanup governance.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.3 DOI `10.5281/zenodo.22071671`.

Zenodo v1.0.3 DOI: 10.5281/zenodo.22071671
## v1.0.2 - 2026-08-20

- Harden local Docker usage with bounded container smoke evidence and explicit scope boundaries.
- Harden first-contact validation and PR closeout with regression coverage for clean installs, Git prerequisites, and the four-step handoff lifecycle.
- Harden workspace remove and site fallback checks with guarded mutation planning and deterministic projection drift tests.
- Add decomplexification audit roadmap while preserving governance gates and compatibility-safe facade planning.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.2 DOI `10.5281/zenodo.22032882`.

Zenodo v1.0.2 DOI: 10.5281/zenodo.22032882
## v1.0.1 - 2026-08-14

- Zenodo DOI verification pending for v1.0.1.
- Record v1.0.1 after public installation, Trusted Publishing, update-path, and local Docker readiness work.
- Harden direct PyPI public docs so TestPyPI smoke evidence cannot satisfy pypi.org install claims.
- Preserve the Docker path as a local source image only; no official registry image is claimed.

## v1.0.0 - 2026-08-13

- Close out release 0.5.0 DOI metadata
- Analyze status direction drift after 0.5.0
- Fix post release status next step drift
- Record command surface evidence
- Classify command manifest surfaces
- Document command surface compatibility contract
- Prefer command surfaces in command-for
- Project GUI commands from manifest surfaces
- Accept handoff state refresh merge subjects
- Record Block A consolidation report
- Refine intent-oriented command surfaces
- Harden freshness and guided diagnostics
- Refresh Block A consolidation report
- Add generated site foundation
- Generate site repository content
- Bind site claims to executable evidence
- Add generated site Pages workflow
- Guard Pages deploy until Actions source is enabled
- Build generated site presentation layer
- Record post-0.5 generated site closeout
- Clarify DPA stable closeout boundary
- Add docs-source Pages fallback for generated site
- Stabilize docs-source Pages fallback projection
- Record Brownfield DPA read-only probe
- Record Greenfield B2 probe
- Consolidate post-0.5.0 planning surface
- Record external adoption and friction evidence
- Enable external workspace health checks
- Enable external successor handoff packages
- Relax external workspace version drift doctor check
- Recover PR merge wrappers after remote merge
- Verify Comm-SCI external workspace mode
- Document C4 refresh chain decision
- Improve generated site onboarding entry
- Exclude generated Pages fallback from packages
- Document post-0.5.0 phase closeout
- Close v1 schema readiness
- Record v1 schema readiness PR
- Update project direction meta after PR2082
- Classify release 1.0 notes

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v1.0.0 DOI `10.5281/zenodo.21925421`.

Zenodo v1.0.0 DOI: 10.5281/zenodo.21925421
## v0.5.0 - 2026-08-08

- Close out v0.4.13 DOI metadata
- Stage DPA architecture import index
- Add deterministic post-merge settle wrapper
- Handle legacy post-merge refresh state
- Extend README word limit
- Import DPA architecture package
- Import DPA probe package
- Record DPA read-only probe refresh
- Add DPA readiness check
- Add DPA registry contract validation
- Record DPA PROBE-001 readiness evidence
- Add DPA PROBE-002 lifecycle readiness preflight
- Record DPA WRT-CH-001 handoff refresh observation
- Add DPA PROBE-003 workflow readiness preflight
- Add DPA Renderer Probe readiness preflight
- Add DPA PROBE-004 migration readiness preflight
- Add DPA DP2 decision readiness preflight
- Add DPA DP2 maintainer record check
- Refresh DPA readiness evidence for current main
- Add DPA read-only probe execution wrapper
- Record DPA DP2 blocked maintainer assessment
- Record DPA fixture evidence readiness
- Sanitize DPA fixture evidence paths
- Authorize DPA DP2 entry
- Route WRT-CH001 through generated handoff block
- Avoid self-stale post-PR handoff prompts
- Record current WRT-CH001 refresh evidence
- Avoid extra handoff prompt trailing newline
- Authorize DPA WRT-CH-002 scope
- Authorize DPA WRT-CH-003 scope
- Authorize DPA WRT-CH-004 scope
- Route current handoff refresh through DPA lifecycle
- Allow DPA acceptance state in refresh-only checks
- Route release-prep handoff writes through DPA
- Route DOI closeout handoff writes through DPA
- Guard DPA action-surface handoff routing
- Classify workspace init handoff templates for DPA
- Classify successor handoff projections for DPA
- Add DPA post-DP2 scope assessment
- Record DPA DP3 DP4 adjudication
- Adopt DPA DP5 observe stage
- Adopt DPA DP5 warn stage
- Adopt DPA DP5 block-new stage
- Adopt DPA DP5 strict stage
- Record DPA final closeout
- Harden DPA final closeout refs
- Promote DPA stable readiness
- Add DPA repo adoption assessment
- Add workspace DPA intake orchestrator
- Refresh handoff before PR 1983 closeout
- Refresh final handoff before PR 1983 closeout
- Harden transfer push safety
- Allow DPA state in admin refresh
- Gate command authority surfaces
- Add remote-next order contract commands
- Classify DPA release-note titles
- Apply Claude release-prep hardening
- Complete Claude follow-up hardening
- Harden release prepare workflow evidence

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.5.0 DOI `10.5281/zenodo.21850952`.

Zenodo v0.5.0 DOI: 10.5281/zenodo.21850952
## v0.4.13 - 2026-07-27

- Close out v0.4.12 DOI metadata
- Add kit operating-layer master plan
- Add idempotent PR closeout wrapper
- Fix pr-closeout-complete PR state lookup
- Block post-merge-complete on failing noop check
- Add composed wrapper pass invariant
- Add composite short-circuit invariant
- Harden refresh-only handoff bootstrap evidence
- Fix stale pending-DOI line and gate CHANGELOG/STATUS consistency
- Remove unreachable release publish core body
- Add declarative registry scope and decision template for docs coverage
- Add machine-generated path-literal evidence report for workspace migration
- Retire if-False contract sentinels in deprecated transfer alias
- Split transfer CLI monolith into focused command modules
- Add post-S6 path literal audit evidence
- Register kit OS architecture and refresh path literal evidence
- Add workspace resolver foundation and mutation lock
- Resolve successor handoff paths through the workspace resolver
- Resolve transfer repo action paths through the workspace resolver
- Resolve documentation audit paths through the workspace resolver
- Record P1 path literal migration evidence
- Mark OS architecture accepted
- Parse workspace manifests with schema gate
- Add canonical project direction schema
- Add project direction validation and drift audit commands
- Migrate active planning content into project direction
- Remove obsolete scattered planning documents
- Enforce documentation registry scope after direction cleanup
- Add project direction validation to standard gates
- Refresh project direction after P2 and planning consolidation
- Add read-only workspace adopt analysis
- Add bounded workspace init
- Add workspace upgrade skeleton with stepwise schema migration frame
- Add strict documentation scope to standard gates
- Centralize migrated planning and handoff remnants
- Clean up planning documentation taxonomy
- Add doc registry reconcile dry-run command
- Complete documentation taxonomy cleanup
- Add docs lifecycle triage command
- Add docs lifecycle plan command
- Enrich docs lifecycle reports with registry metadata
- Integrate doc registry reconcile findings into docs lifecycle
- Add safe docs lifecycle apply command
- Add docs lifecycle evidence report command
- Add handoff context to docs lifecycle reports
- Add K3 remote branch hygiene dry-run command
- Add K3 remote branch hygiene evidence report
- Add K3 remote branch hygiene safe apply
- Document K3 remote branch hygiene closeout
- Record Master Implementation Q planning sequence
- Materialize Masterplan Q full text
- Harden command manifest contract
- Add command selector support for CM2
- Add instruction lint gate for transfer apply
- Add chat entrypoint command reference contract
- Add mutation lock coverage audit
- Automate PR preflight context refresh
- Enforce mutation lock core contract
- Classify mutation lock audit findings
- Classify mutation lock audit findings
- Add namespace defaults for manifest workspaces
- Complete P4b resolver sweep
- Add self-hosting workspace manifest
- Update Q2 master implementation plan
- Close command-for selector direction item
- Add instruction lint gate
- Close CM3 direction item
- Add chat entrypoint manifest contract
- Gate transfer apply with instruction lint
- Close transfer apply lint gate tests
- Add mutation lock coverage evidence
- Document mutation lock reentrancy policy
- Derive successor handoff repo identity
- Classify repository identity literals
- Record remote branch hygiene evidence
- P5b: Enforce active path literal classes
- P5d: Deprecate implicit legacy profile
- P5c: Add physical migration plan
- Add GUI project root selection
- Add operating-layer quickstart and template checks
- LC3: Remediate mutation lock coverage
- TH1: Harden negative paths
- L0: Add lifecycle direction items
- L1: Add doc lifecycle metadata audit
- L2: Add documentation lifecycle signals
- Add documentation lifecycle sweep workflows
- Adopt lifecycle strict gate staging
- L5: add workspace hygiene baseline
- Add post-L5 lifecycle audit evidence
- Track AGF DPA adoption evaluation
- Stabilize Ruff gate defaults
- Harden release notes PR evidence classification

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.4.13 DOI `10.5281/zenodo.21631484`.

Zenodo v0.4.13 DOI: 10.5281/zenodo.21631484
## v0.4.12 - 2026-07-02

- Close out v0.4.11 DOI release state
- Plan pre-GUI hardening tasks
- Move and harden pre-GUI planning target
- Finalize pre-GUI planning authority shift
- Build basic cockpit GUI state surface
- Allow generated handoff projection refresh bundle
- Refine basic cockpit GUI controls
- Resolve cockpit agentic-kit commands from GUI
- Harden communication rule refresh handshake
- Recheck published communication rule pending state
- Add file-transfer task editor and harden d2 GUI state
- Harden GUI initial prompt and task editor cycle
- Add cockpit visual hierarchy, recommended-action zone, and theme constants
- Publish GUI task carrier to dedicated transfer branch
- Add safe GUI volatile restore action
- Harden GUI transfer files and PR remote head checks
- Add cockpit access-level visibility policy
- Fix GUI file-transfer carrier contract
- Refine cockpit GUI visual hierarchy
- Harden GUI prompt contract and compact cockpit layout
- Guide cockpit actions with grouped recommendations
- Harden GUI transfer communication contract
- Add guided work-cycle bar to cockpit
- Plan v0.4.12 pre-OS roadmap
- Add transfer test plan
- Add status current-state audit
- Sync STATUS current state during handoff refresh
- Centralize GUI transfer carrier contract
- Make GUI tooltip attachment idempotent
- Extract cockpit action view logic
- Harden guided work cycle availability
- Add shared communication mode examples
- Add pr-create-complete live status
- Harden governance planning helpers
- Split cockpit GUI into focused modules
- Add local artifact GC cockpit button
- Separate communication mode examples in cockpit
- Harden wrapper live-status interrupt policy
- Add reviewed documentation registry registration command
- Add register subcommand to rule-registry
- Add release and branch picker to guided work start
- Add explicit destructive discard changes workflow
- Detect conflicting verified-main HEAD lines
- Add guided create-release cockpit flow
- Keep GUI tooltips onscreen and maximize cockpit window
- Add central next-step guidance to cockpit
- Compact cockpit layout and local tmp cleanup
- Fix cockpit Tk frame parent crash
- Simplify cockpit into a guided beginner-first layout with progressive disclosure
- Add GUI visibility matrix tests
- Add collapsible GUI control groups
- Render cockpit output as activity log
- Compact cockpit primary layout
- Fix cockpit action visibility and card alignment
- Make cockpit action list separately scrollable
- Add workspace hygiene manifest defaults; `hygiene` requires kit >= 0.4.12

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.4.12 DOI `10.5281/zenodo.21135030`.

Zenodo v0.4.12 DOI: 10.5281/zenodo.21135030
## v0.4.11 - 2026-06-21

- Zenodo DOI verification pending for v0.4.11.
- Record v0.4.10 DOI closeout metadata
- Add GUI reference analysis and transfer concept
- Add patch cycle workflow status renderer
- Add release lifecycle status model
- Add deterministic release notes generator
- Harden release prep current-state currency
- Harden current-state doc currency audit
- Harden release status remote checks
- Harden release notes evidence and drift checks
- Harden patch cycle status evidence
- Refresh transfer report carrier after PR1530
- Use release notes as release-prep summary evidence
- Guard command composition before release
- Harden fresh-context carrier staleness handling
- Add standard error scan before release
- Add human workflow meta commands
- Enforce meta-command and Python work-order contracts

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.4.11 DOI `10.5281/zenodo.20917074`.

Zenodo v0.4.11 DOI: 10.5281/zenodo.20917074
## v0.4.10 - 2026-06-20

- Release metadata prepared for v0.4.10; Zenodo DOI verification pending until the GitHub release is created.
- Hardened release route governance by removing the unfinished grouped `agentic-kit release prepare/check` route so release work uses the documented `release-plan`, `release-preflight`, `release-check`, and `post-release-check` path.
- Recorded deterministic release-prep evidence by routing `./ns release-prep` through guarded metadata updates with no tag or publication side effects.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.4.10 DOI `10.5281/zenodo.20767675`.

Zenodo v0.4.10 DOI: 10.5281/zenodo.20767675
## v0.4.9 - 2026-06-17

- Safety release after completing the legacy `ns`/`ns-menu` migration to `agentic-kit` and Python-core command surfaces.
- Removed tracked shell entrypoints and shell adapter scripts from the repository release line.
- Ported `agentic-kit transfer protected-diff-plan` away from `./ns protected-change-plan` to the Python protected-change-planner module.
- Updated governance registry, migration evidence, command reference, and regression tests so release-critical surfaces no longer depend on `./ns`.
- Verified on `main`: no tracked `ns`, `ns-menu`, or `*.sh` files remain; critical governance and transfer surfaces no longer reference the removed `ns` route.

Zenodo verification pending until GitHub Release publication and archive processing.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.4.9 DOI `10.5281/zenodo.20738074`.

Zenodo v0.4.9 DOI: 10.5281/zenodo.20738074
## v0.4.8 - 2026-06-17

- Release metadata prepared for v0.4.8; Zenodo DOI verification pending until the GitHub release is created.
- Hardened release route governance by removing the unfinished grouped `agentic-kit release prepare/check` route so release work uses the documented `release-plan`, `release-preflight`, `release-check`, and `post-release-check` path.
- Recorded deterministic release-prep evidence by routing `./ns release-prep` through guarded metadata updates with no tag or publication side effects.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.4.8 DOI `10.5281/zenodo.20727067`.

Zenodo v0.4.8 DOI: 10.5281/zenodo.20727067
## v0.4.7 - 2026-06-12

Pending Zenodo version DOI verification after GitHub Release publication.

### Safety release

- Harden successor handoff package freshness checks.
- Include successor execution contract as a required generated package artifact.
- Preserve bootstrap acceptance gate in generated successor packages.
- Treat refresh-only handoff/package commits as fresh when only allowed refresh artifacts changed.

## v0.4.6 - 2026-06-08

- Release safety: block implicit `release-plan` output for already published package versions so release preparation must name the next target version explicitly.
- Transfer workflow: complete the pre-GUI wrapper, output-discipline, GUI wrapper-gating, and PR branch diagnostic hardening line.
- Evidence: GitHub Release publication and post-release Zenodo verification are complete for v0.4.6 with version DOI `10.5281/zenodo.20593293`.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.4.6 DOI `10.5281/zenodo.20593293`.

Zenodo v0.4.6 DOI: 10.5281/zenodo.20593293

## v0.4.5 - 2026-05-30

Safety release after transfer-wrapper hardening and safe post-merge admin-refresh flow.

- Added `agentic-kit transfer head-sha` for guarded SHA anchoring.
- Hardened transfer/admin refresh workflow to avoid accidental direct commits on `main`.
- Added `agentic-kit transfer admin-refresh-pr` for branch-based handoff refresh PRs.
- Reduced duplicate CI trigger noise while preserving PR CI and main CI safety anchors.
- Validated post-merge handoff refresh flow through PR #962.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.4.5 DOI `10.5281/zenodo.20467371`.

Zenodo v0.4.5 DOI: 10.5281/zenodo.20467371
Zenodo Concept DOI: 10.5281/zenodo.20101359

## v0.4.4 - 2026-05-28

- Release: prepare a safety baseline after PR #874 so the post-PR873 GUI upload-strip state and the deterministic gatekeeper migration plan are frozen before implementation work starts.
- Planning: preserve `docs/planning/GUI_DETERMINISTIC_GATEKEEPER_PLAN.md` as the migration roadmap for classifier, summary validation, upload preflight, next-action derivation, shell-route inventory, and handoff freshness gates.
- Governance: carry forward the required sequence: finish the planning release checkpoint, publish v0.4.4, generate a fresh successor-chat handoff, then start the gatekeeper migration series in small reversible PRs.
- Safety: no gatekeeper implementation, GUI feature expansion, remote-mutation enablement, or release-publication side effects belong in the release-prep PR.
- Evidence: release-check, full tests, documentation gates, doctor, package build, and twine validation are required before tag publication.

Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.4.4 DOI `10.5281/zenodo.20431326`.

Zenodo v0.4.4 DOI: 10.5281/zenodo.20431326
Zenodo Concept DOI: 10.5281/zenodo.20101359

## v0.4.3 - 2026-05-26

- Release: publish a safety baseline after PR #812 so the merged PR811 closeout, evidence logs, protected-diff hardening, and Tk window-smoke guard are included in the rollback point.
- Governance: refresh status and handoff state after PR811/PR812, preserve the canonical PR811 finalize evidence at `docs/reports/terminal/pr811-merge-finalize.log`, and keep the failed GUI-smoke precursor log visible as repair evidence.
- Safety: require explicit `AGENTIC_KIT_ALLOW_TK_WINDOW_SMOKE=1` before a real Tk window-smoke opens, preventing local gates from aborting the Python process in non-window-safe sessions.
- Testing: keep the successor-handoff YAML/YML freshness regression, protected YAML anchor matching regression, handoff-state preservation tests, and GUI window guard regression in the release line.
- Evidence: GitHub Release publication and post-release Zenodo verification are complete for v0.4.3 with version DOI `10.5281/zenodo.20393329`.

Zenodo v0.4.3 DOI: 10.5281/zenodo.20393329
Zenodo Concept DOI: 10.5281/zenodo.20101359

## v0.4.2 - 2026-05-25

- Release: prepare a safety release after the governed rule-registry completion baseline and before successor-chat/documentation-management continuation.
- Governance: preserve the completed rule-registry baseline, including mechanism inventory, migration map, coverage map, direct-test plan, validator, CLI check/report, workflow-guard integration, and patch-preflight integration.
- Planning: carry forward the accepted rule-registry improvement backlog without blocking the next documentation-registry/projection slices.
- Evidence: release-check, documentation gates, registry checks, tests, linting, and package build are expected before tag publication.

Zenodo verification pending until GitHub Release publication and archive processing.
Zenodo Concept DOI: 10.5281/zenodo.20101359

## v0.4.1 - 2026-05-23

- Release: freeze the current functioning documentation-governance baseline before the Document and Artifact Governance OS rebuild.
- Governance: carry forward the release-before-rebuild rule, additive migration strategy, guard-preservation requirement, and parity-proof policy for future registry work.
- Documentation: preserve the hardened CHANGELOG quality guard, active-document language cleanup, local-path protection, terminal-safety rules, and PR CI readiness checks as the stable pre-rebuild baseline.
- Evidence: release metadata, GitHub Release publication, and post-release Zenodo verification are complete for v0.4.1 with version DOI `10.5281/zenodo.20357657`.

Zenodo v0.4.1 DOI: 10.5281/zenodo.20357657
Zenodo Concept DOI: 10.5281/zenodo.20101359

## v0.4.0 - 2026-05-20

Zenodo v0.4.0 DOI: 10.5281/zenodo.20348382
Zenodo Concept DOI: 10.5281/zenodo.20101359

- Released and post-release verified the first bounded GUI MVP line.
- Closed the GUI MVP baseline with three bounded read-only actions visually verified on `main`: `cockpit-readiness`, `doctor`, and `check-docs`.
- Kept `agent-run`, remote mutation, destructive actions, tag creation, release publication, and cleanup actions disabled in the GUI MVP.
- Added and hardened communication, portable execution, bootstrap/drift, terminal safety, and final-summary governance contracts so successor chats must read canonical repo sources before mutation.
- Hardened terminal safety after recurring workflow errors: Ruff is scoped to Python sources, shell files use shell checks, heredocs and risky multiline `python -c` snippets are forbidden in generated terminal blocks, and quote-safety is covered by tests.
- Preserved v0.4.0 release and DOI evidence through `agentic-kit post-release-check --version 0.4.0`, the verified Zenodo version DOI, and committed release metadata.
- Recorded the post-release successor-handoff state so future chats start from repository evidence rather than chat memory.

## v0.3.37 - 2026-05-20

Zenodo v0.3.37 DOI: 10.5281/zenodo.20329450
Zenodo Concept DOI: 10.5281/zenodo.20101359

- Prepared the final GUI-preparation closeout line before the v0.4.0 bounded GUI MVP.
- Preserved documentation-order and status-boundary hardening by keeping `CHANGELOG.md` as the long-term project protocol and `docs/STATUS.md` as the concise live dashboard.
- Preserved release, GUI, no-copy, remote evidence, evidence guard, typed work order, Zenodo, and handoff-prompt history in long-term release/history files instead of expanding current-state docs.
- Kept v0.3.36 current-state cleanup historically visible because it exposed the status-boundary failure mode.
- Closed the pre-v0.4.0 documentation-state line without changing GUI behavior, release automation, or action execution semantics.

## v0.3.36 - 2026-05-21

Zenodo v0.3.36 DOI: 10.5281/zenodo.20329180
Zenodo Concept DOI: 10.5281/zenodo.20101359

- Cleaned up README and CHANGELOG current-state wording before the first bounded Tkinter cockpit MVP slice.
- Re-established the documentation boundary between concise live state and long-term history: `docs/STATUS.md` remains the current dashboard, while `CHANGELOG.md` carries durable release narrative.
- Kept the release line documentation-only and avoided GUI behavior changes, action execution changes, tag creation, and release publication outside the explicit release workflow.
- Preserved the current-state cleanup as a historical regression anchor because it exposed how status-boundary drift can hide release and GUI-readiness history.
- Verified and recorded the v0.3.36 Zenodo version DOI after release closeout.

## v0.3.35 - 2026-05-20

- Released the pre-GUI core and CLI consolidation line with verified Zenodo version DOI `10.5281/zenodo.20316280`.
- Expanded regression coverage for finalize-guard, local-feature-gate, and release-DOI safety behavior.
- Wired finalize-guard shell classification to the tested Python decision core.
- Treated already-merged PR closeout as an idempotent completion state instead of a false failure.
- Extracted release-gate behavior into the tested Python `release_gate_core`, leaving `tools/ns_release_gate.sh` as a thin adapter.

## v0.3.34 - 2026-05-20

- Added a tested finalize-guard decision core with module CLI/render contract and reachable superseded-branch handling.
- Recorded remote terminal evidence for the v0.3.34 hardening slices before the Tkinter cockpit work starts.

## v0.3.33 - 2026-05-20

- Prepare release metadata for v0.3.33.
- Extract verified release DOI archive from README into docs/releases/VERIFIED_RELEASES.md.
- Keep README within documentation gate limits while preserving DOI history.
- Keep Tkinter explicitly deferred until after this release is verified.

## v0.3.32 - 2026-05-20

Zenodo v0.3.32 DOI: 10.5281/zenodo.20314341

- Prepare release metadata for v0.3.32.
- Add release-preflight for before-metadata release phase validation.
- Add evidence clean-check to prevent self-dirty terminal log false failures.
- Keep Tkinter explicitly deferred until after this release is verified.

## v0.3.31 - 2026-05-20

Zenodo v0.3.31 DOI: 10.5281/zenodo.20313834

- Prepare release metadata for v0.3.31.
- Close out pre-GUI execution hardening with terminal evidence guard support.
- Add typed Work Order evidence contract and runtime validation.
- Keep Tkinter explicitly deferred until after this release is verified.

## v0.3.30 - 2026-05-20

Zenodo v0.3.30 DOI: 10.5281/zenodo.20308526
Zenodo Concept DOI: 10.5281/zenodo.20101359

- Prepare release metadata for v0.3.30.
- GUI readiness hardening closeout: ActionResult core contract, `cockpit run --json`, registry-only action contract, Queue-State contract, and Evidence-State contract.
- Tkinter implementation remains explicitly deferred until after this contract baseline is released and post-release verified.
- Zenodo verification pending until the GitHub Release exists and the version-specific DOI is recorded.

## v0.3.29 - 2026-05-20

- Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.3.29 DOI `10.5281/zenodo.20303218`.

Zenodo v0.3.29 DOI: 10.5281/zenodo.20303218
Zenodo Concept DOI: 10.5281/zenodo.20101359

- Hardened communication artifact GC before GUI readiness: symlink rejection, protected evidence coverage, TTL-based local tmp-log cleanup, and GC closeout documentation.
- Added a safe file replacement helper to prevent malformed generated Python replacements from corrupting source files.
- Recorded quote-guard hardening for nested shell/Python quote-layer failures.

## v0.3.28

- Prepare release metadata for v0.3.28.
- Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.3.28 DOI `10.5281/zenodo.20286394`.

Zenodo v0.3.28 DOI: 10.5281/zenodo.20286394
Zenodo Concept DOI: 10.5281/zenodo.20101359

## v0.3.27

- Prepare release metadata for v0.3.27.

## v0.3.26

- Prepare release metadata for v0.3.26.

## v0.3.25
- Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.3.25 DOI `10.5281/zenodo.20273989`.

- Prepare release metadata for v0.3.25.

## v0.3.24
- Post-release verification complete: GitHub Release exists, Zenodo concept DOI `10.5281/zenodo.20101359`, verified v0.3.24 DOI `10.5281/zenodo.20270197`.

- Prepare release metadata for v0.3.24.

## v0.3.23
Zenodo v0.3.23 DOI: 10.5281/zenodo.20261956
Zenodo Concept DOI: 10.5281/zenodo.20101359

- Prepare release metadata for v0.3.23.

# Changelog

## v0.3.22

- Continue hardening deterministic no-copy release and finalization workflows.
- Add safeguards for recurring non-semantic release-cycle failure modes.

## v0.3.21 DOI: 10.5281/zenodo.20258057

- Add no-copy release shortcut commands for release preparation, release gating, and confirmation-gated release publishing.

## v0.3.20 - 2026-05-17

Zenodo v0.3.20 DOI: 10.5281/zenodo.20256637

Release focus: experimental local Tkinter GUI cockpit.

- Add the experimental `agentic-kit-gui` entry point.
- Reuse the existing cockpit action registry instead of creating a second GUI command system.
- Show registered cockpit actions with action details, safety status, and command metadata.
- Add a persistent GUI output widget for command output and blocked-action messages.
- Keep the GUI read-only by default: bounded and destructive actions remain blocked by the shared cockpit action layer.
- Document Tk setup requirements for macOS/Homebrew, including `python-tk@3.13`.
- Add GUI/Tk smoke expectations to the test gates.

## v0.3.19 - 2026-05-16

Zenodo v0.3.19 DOI: 10.5281/zenodo.20246121
Zenodo Concept DOI: 10.5281/zenodo.20101359

- Added `agentic-kit cockpit select` as an inspect-only numbered action-selection view backed by the cockpit action registry.
- Added repo-local `./ns select` as a thin adapter to `agentic-kit cockpit select`.
- Added a numbered `./ns select` entry to `./ns-menu` without adding new shell execution logic.
- Kept bounded and destructive execution semantics unchanged: `select` lists actions only, while `cockpit run` remains the only execution path.
- Added regression coverage for the selection renderer, CLI command, and `ns` / `ns-menu` adapters.

## v0.3.18 - 2026-05-16

Zenodo v0.3.18 DOI: 10.5281/zenodo.20245754
Zenodo Concept DOI: 10.5281/zenodo.20101359

- Updated `./ns-menu` so it no longer clears the terminal by default; screen clearing is now opt-in via `NS_MENU_CLEAR=1`.
- Added a numbered `./ns actions --json` entry so the menu can consume the schema-versioned cockpit action inventory.
- Added regression coverage for non-clearing menu behavior and the cockpit JSON menu entry, raising the suite to 217 tests.

## v0.3.17 - 2026-05-16

Zenodo v0.3.17 DOI: 10.5281/zenodo.20245113
Zenodo Concept DOI: 10.5281/zenodo.20101359

- Added `agentic-kit cockpit actions --json` for schema-versioned machine-readable cockpit action inventory output.
- Kept human `agentic-kit cockpit actions` output unchanged.
- Used raw Typer output for JSON so consumers can parse it without Rich rendering artifacts.
- Added regression coverage for JSON schema stability, CLI parseability, and non-execution of inventory listing.

## v0.3.16 - 2026-05-16

Zenodo v0.3.16 DOI: 10.5281/zenodo.20244944
Zenodo Concept DOI: 10.5281/zenodo.20101359

- Added `./ns cockpit-run <action-id>` as a conservative repo-local shortcut to the existing cockpit action layer.
- Added a read-only `./ns cockpit-run git.status` entry to `./ns-menu`.
- Kept bounded and destructive cockpit actions out of the menu path; safety decisions remain centralized in `run_cockpit_action(...)`.
- Added regression coverage for shortcut routing, menu visibility, and shell-safety constraints.

## v0.3.15 - 2026-05-16

Zenodo v0.3.15 DOI: 10.5281/zenodo.20244397
Zenodo Concept DOI: 10.5281/zenodo.20101359

- Added `agentic-kit cockpit run <action-id>` for registered read-only cockpit actions.
- Added a structured cockpit action result and execution layer with argument-vector command execution.
- Kept bounded cockpit actions blocked without explicit allow and destructive cockpit actions blocked.
- Updated cockpit safety documentation and gate expectations for the action execution layer.

## v0.3.14 - 2026-05-16

Zenodo v0.3.14 DOI: 10.5281/zenodo.20242582
Zenodo Concept DOI: 10.5281/zenodo.20101359

- Added the Local Cockpit Foundation with read-only `agentic-kit cockpit status` and `agentic-kit cockpit actions` commands.
- Added a structured cockpit action inventory with explicit safety classification for read-only and bounded actions.
- Added repo-local `./ns cockpit` and `./ns actions` shortcuts plus matching `./ns-menu` entries.
- Documented the future shared action-layer direction for CLI, shell/menu adapters, and a later Tkinter cockpit without shell-quoting based command synthesis.
- Refreshed README, documentation coverage, TEST_GATES, STATUS, and CURRENT_HANDOFF after the Local Cockpit Foundation merge.

## v0.3.13 - 2026-05-16

Zenodo v0.3.13 DOI: 10.5281/zenodo.20241908

- Integrated document lifecycle auditing into `agentic-kit doctor`.
- Updated state and handoff documentation after the doctor lifecycle integration.
- Kept `doc-lifecycle-audit` available as a direct read-only smoke check while making lifecycle findings part of the standard doctor gate.

## v0.3.12 - 2026-05-15

Zenodo v0.3.12 DOI: 10.5281/zenodo.20218213

- Added the read-only Pattern Advisor catalog with stable local pattern IDs.
- Added advisory-only `agentic-kit patterns list` and `agentic-kit patterns show <id>` commands.
- Documented Pattern Advisor MVP boundaries: no gates, no automatic architecture decisions, no workflow-state mutation, and no candidate capture or promotion.

## v0.3.11 - 2026-05-15

- Added repo-local workflow-item shortcuts for listing, showing, running, uploading, and status checks through `./ns` aliases.
- Added stored workflow-item support for the Pattern Advisor read-only catalog MVP preparation path.
- Fixed named workflow-item runs so temporary item selection does not permanently replace `.agentic/current_work.yaml`.
- Refreshed state and handoff documentation after the workflow-item shortcut and current-work isolation slices.

Zenodo v0.3.11 DOI: 10.5281/zenodo.20215460

## v0.3.10 - 2026-05-15

Release candidate for the workflow shortcut and Pattern Advisor contract line.
