# `blizzard:crash-sweep` detail (`bzh:matrix-tier-crash-sweep`)

<!-- the `###` section below is machine-parsed by `blizzard-context:/scripts/check-registry-drift.py`'s `_sections(text, "###")` — at `##` it reads no sections at all. -->
<!-- rumdl-disable MD001 -->
<!-- The `###` heading, every test-filename code span, and each `mise run` name with its paired command span are machine-checked registrations — keep them verbatim, inside the section. -->

The crash-sweep spoke of the test-tier hub [`../test-tiers.md`](../test-tiers.md). Read
[`../../../blizzard.md`](../../../blizzard.md) first for the short command and the method-id inventory;
[`../../commands.md`](../../commands.md) routes to the other methods' detail.

### blizzard:crash-sweep

The tier command is `BLIZZARD_CRASH_SWEEP=1 uv run pytest -n auto -m crash_sweep tests/crash/` (`mise run crash-sweep`)
— the FULL kill-9 sweep; the crash-correctness contract it enforces is owned by
[`../../../../architecture/crash-correctness.md`](../../../../architecture/crash-correctness.md). The sweep enumerates
the crash-point registry (`tests.support.crash_points.discover_crash_points`). Its generic scenario runs the hub and
runner as real subprocesses over the mock fleet, arms the owning daemon to `SIGKILL` itself, then checks both offline
halves of `dev check-invariants` (`blizzard.runner.cli.invariants` and `blizzard.hub.cli.invariants`) over their stores
and convergence after an unarmed restart — startup is REAP. The work file lands exactly once, except at `spawn.` points,
where delivery matches surviving declarations: exactly once if declared, absent otherwise. Dedicated scenarios use the
setup and recovery assertions appropriate to their boundaries, as described below. The sweep needs the sibling
`blizzard-mock` worktree and no winter source — its runners use the built-in `basic` provider. It is skipped without
`BLIZZARD_CRASH_SWEEP=1`.

In CI the `push` workflow runs the bounded CI profile —
`BLIZZARD_CRASH_SWEEP=1 BLIZZARD_CRASH_SWEEP_CI=1 uv run pytest -n auto -m crash_sweep tests/crash/`
(`mise run crash-sweep-ci`) — one representative point per boundary family plus the whole-process cases and the
recovery-critical windows, about five minutes of wall time on a GitHub runner, under the ceiling the sweep step's own
`timeout-minutes` declares. Bounded, but not a fast check. The bounded subset is intersected with the live registry and
asserts each named subset point still exists (`bzh:crash-point-registry`), so a subset-point rename fails loudly; the
FULL sweep stays the documented local command above. Ordinary `pr` runs and candidate tag `release` runs gate on the
full sweep; a qualifying `hotfix/` PR into `master` skips it for the lint-only lane. A stable tag, including a patch,
borrows a green same-version candidate's proof when available; without one, a patch runs the sweep and a `.0` promotion
is refused. The sweep jobs use a two-repo checkout — `blizzard` and `blizzard-mock` as siblings.

The registry groups its points into boundary families by name prefix (`bzh:crash-point-registry`). A family with a
scenario of its own is named in `_DEDICATED_PREFIXES` in `blizzard/tests/crash/test_kill9_sweep.py`, which owns that
roster; read the families there, never from a list kept here. Every other point is generic, in `_GENERIC_POINTS` beside
it, and the generic scenario sweeps them; its OpenCode twin sweeps the generic `spawn.` and `advance.` points again, off
`_OPENCODE_GENERIC_POINTS`. No case count is kept — the predicate is the membership test, not a number that drifts.

`claim.` — the route-claim boundary between persisting the route with its capability-token fact and the runner reading
the plaintext token back — is the first generic family armed on the hub, recovered generically by the runner's
interrupted-claim adoption rather than a dedicated scenario. The dedicated scenarios whose setup or recovery this file
explains:

- `rebase.after-update.before-record` is swept by `test_kill9_at_rebase_crash_point`: a behind PR is rewritten by the
  forge before the armed hub dies. The test checks invariants immediately and after restart, then asserts convergence,
  one landed repository and merge marker, one PR, and one work-file commit in the origin history.
- `migrate.`, the cross-graph migration window armed on the hub, is swept by `test_kill9_at_migrate_crash_point`: a kill
  right after the atomic re-pin loses only the `MIGRATED` response, the runner's replay re-derives it via the
  `accepted_migration` probe, and the migration invariants come back green.
  `test_kill9_at_migrate_crash_point_landing_on_a_hub_node` drives a migration onto a hub-executed node, where the route
  is retained, not released: the replay returns `HUB_NODE_TAKEN`, the holding runner keeps its envs, and its ADVANCE
  poll drives the landed hub node to `done` instead of the chunk wedging at `delivering`. The per-chunk intended
  migration is swept on the same point by `test_kill9_at_migrate_crash_point_for_an_intended_migration`; its unit-tier
  coverage is `tests/unit/hub/cli/test_chunk.py` and its component-tier coverage is
  `tests/component/hub/api/test_intended_migration_apply.py` and `tests/component/hub/api/test_chunk_edit.py`, since the
  fleet service migration exercises only the authored-choice route.
- `attach.`, the worker artifact-attach durability window armed on the runner, is swept by
  `test_kill9_at_attach_crash_point`: the runner's local `POST /runners/{runner_id}/api/leases/{id}/attachments` records
  the attachment in one committed txn, the kill lands in the after-record-before-response window, and the durable row
  with full provenance is still readable via `attachments_for_lease` after an unarmed restart. `attach.` is an
  out-of-band HTTP write no loop step drives, so its scenario stands up a real runner daemon alone — no hub, no forge —
  seeding a parked lease and its capability token, the invariant checker running over the runner store only.
- `takeover.`, the forced takeover entry's windows armed on the runner, is swept by
  `test_kill9_at_takeover_crash_point`: a seeded lease with a real worker process is force-taken-over through the
  runner's HTTP route, the kill lands after the decision transaction or after the commands, and an unarmed restart ends
  the interrupted entry. The scenario asserts the worker is dead, the takeover ended, a fresh forced entry admitted and
  the invariant checker green.
- `binding-recovery.`, the runner's mismatched-binding recovery windows, is swept by
  `test_kill9_at_binding_recovery_crash_point` over `binding-recovery.after-intent`,
  `binding-recovery.after-hub-release`, and `binding-recovery.after-binding-release`. The scenario replaces a running
  chunk's local bindings with stale allocations while leaving its hub route intact, kills the runner at each boundary,
  and checks the captured recovery intent. After an unarmed restart it checks completion, one lease closure, release of
  the stale bindings without releasing the original route allocation, no duplicate lease or invocation, and invariants
  at the kill and after recovery. The `after-hub-release` case also exercises a replacement route claimed before replay,
  checking that the replacement route and its allocation survive. It is the bounded-CI representative.
- `release.`, the throttle-release windows armed on the runner, is swept by `test_kill9_at_release_crash_point`. For
  `release.binding-after-release`, the basic provider admits only one environment per claim, so the fixture explicitly
  creates a second basic allocation and seeds it into the running chunk's local bindings and hub route. The kill lands
  after the first binding's release: the test checks the other binding and its active allocation survive, with the
  release intent incomplete. An unarmed restart releases the survivor and completes the intent while the gate remains
  closed; reopening it lets the chunk land once. Invariants are checked at the kill, after recovery and after
  convergence.
- `declare-commit.`, the worker git-commit declaration's record-before-response window armed on the runner, is swept by
  `test_kill9_at_declare_commit_crash_point`: `attach.`'s sibling on the runner's out-of-band declare endpoint, standing
  up a real runner daemon alone the same way, the kill landing right after the declaration is recorded, the declaration
  read back with full provenance straight after the kill, and still readable against the same store after an unarmed
  restart.
- `nudge.`, the produces-unmet resume-once window armed on the runner, is swept by `test_kill9_at_nudge_crash_point`: an
  exit with a `produces:` name covered by neither commit nor attachment is resumed rather than judged — no verdict
  elicited, no `checks:` run — gated on a durable `(lease, epoch)` fact recorded before the resume it guards, so
  at-most-once is structural — recovery consults the fact, never the resume's outcome; the window fires inside
  `Judgement.run`, ahead of `checks()`, so a real hub stands up too.
- `checks.`, the checks-at-exit windows armed on the runner, is swept by `test_kill9_at_checks_crash_point` over both of
  its members: the runner runs a node's `checks:` at worker exit, recording each result row then a `checks_ran` marker;
  a kill before the marker leaves it unset and recovery re-runs the checks with latest-wins overwrite, while after the
  marker recovery reads the recorded results back and judges. The bounded-CI representative is the recovery-critical
  `checks.after-results.before-marker`.
- `close.`, the close-intent outbox's enqueue-then-drain windows armed on the hub, is swept by
  `test_kill9_at_close_crash_point` over both of its members — `close.after-enqueue.before-drain` and
  `close.after-close.before-record` — using the built-in `hub` work source and landing through the mock forge: the
  pending intent survives either kill and the item closes exactly once after convergence.
  `blizzard-context/architecture/crash-correctness/hub.md` owns both windows' own ground.
- `teardown.`, a tenant deletion's windows armed on the hub, is swept by `test_kill9_at_teardown_crash_point` over all
  three of its members — `teardown.after-close.before-drain`, `teardown.after-batch.before-next`, and
  `teardown.after-drain.before-complete`. A hub holding two tenants, the doomed one filled past one drain batch, is
  killed at the point by the delete request's own inline drain; the restarted hub's `tenant_teardown` sweep finishes the
  deletion. Nothing of the tenant is left, its `rows_removed` counts every row it held exactly once, the other tenant
  keeps every row, and the invariants are green at the kill and after. The bounded-CI representative is
  `teardown.after-batch.before-next`. `blizzard-context/architecture/crash-correctness/hub.md` owns the windows' ground.
- `trace.`, the trace export sweep's after-export, before-cursor window armed on the hub, is swept by
  `test_kill9_at_trace_crash_point` over its lone member, `trace.after-export.before-cursor`: tracing is enabled against
  an in-test OTLP sink before any step closes, since the cursor opens at enable time, with a zero settle window. After
  the kill and an unarmed restart the sink holds the killed batch's span ids twice, one cursor row covers the re-sent
  batch, and the invariants come back green. `blizzard-context/architecture/crash-correctness/hub.md` owns the window's
  ground.
- `leasetrace.`, the runner's lease trace sweep's after-export, before-cursor window armed on the runner, is swept by
  `test_kill9_at_lease_trace_crash_point` over its lone member, `leasetrace.after-export.before-cursor`: the runner
  starts with tracing on against an in-test OTLP sink and a zero settle window, before any lease closes. After the kill
  and an unarmed restart the sink holds the killed batch's span ids twice, one runner cursor row covers the re-sent
  batch, and the invariants come back green. `blizzard-context/architecture/crash-correctness/runner.md` owns the
  window's ground.
- `hostlane.`, a registered host's own fact lane's after-push, before-mark window armed on the runner host, is swept by
  `test_kill9_at_host_lane_crash_point` over its lone member, `hostlane.after-push.before-mark`: the joined runner is
  adopted by a host added at the hub, the host directory's `.env` takes its `BZ_HOST_TOKEN`, and the host's sampling
  pass buffers a miss for the scaffolded subscription. After the kill the facts stay buffered with no mark recorded
  while the hub's own per-host mark already covers them; after an unarmed restart the host records a mark at or past
  them, clears them, and the invariants come back green. `blizzard-context/architecture/crash-correctness/runner.md`
  owns the window's ground.
- `ingest.`, `blizzard runner ingest`'s two cross-file windows, is swept by `test_kill9_at_ingest_crash_point` over both
  of its members — `ingest.after-copy.before-config` and `ingest.after-config.before-removal`. It is armed in a CLI verb
  rather than a daemon, so the armed process is the ingest itself, run against a real hub holding two registered hosts,
  the moving runner adopted under the destination. After the kill the copy is whole and the source keeps every row; an
  unarmed re-run completes the ingest to the end state an uninterrupted one leaves, and the invariants are green on both
  stores. The bounded-CI representative is `ingest.after-config.before-removal`. The refusal of a re-run after the
  source ran in between is pinned at the component tier by `tests/component/runner/test_ingest.py`.
  `blizzard-context/architecture/crash-correctness/runner.md` owns the windows' ground.
- `seed.`, a start's token import, is swept by `test_kill9_at_seed_crash_point` over both of its members —
  `seed.after-token.before-settings` and `seed.after-runner.before-next-runner`. It is armed in an offline
  `blizzard runner tick`, which runs the same import a start does, over a host of two runners added at a real hub, one
  token in `.env` and one in `[hub_tokens]`. After the kill the first runner holds its one row, at revision 1, opening
  to its source's token, and the second holds none; an unarmed tick of each completes the import, each runner holding
  exactly one row at revision 1, and the invariants are green. The bounded-CI representative is
  `seed.after-runner.before-next-runner`. `blizzard-context/architecture/crash-correctness/runner.md` owns the windows'
  ground.
- `hostrunner.`, a running host's add and retire of a runner, is swept by `test_kill9_at_hostrunner_crash_point` over
  all four of its members — `hostrunner.add.after-mint.before-rows`, `hostrunner.add.after-rows.before-start`,
  `hostrunner.retire.after-hub.before-fact` and `hostrunner.retire.after-fact.before-drain`. A host serving one runner,
  and for a retire a second added while it was stopped, is killed at the point by `blizzard runner add` or
  `retire --force` reaching it over its socket. The invariants are green at the kill and after an unarmed restart: a
  runner minted with no row here is never started, one in the store is served beside its neighbour, and one retired at
  the hub ends retired in the store with its sealed token deleted. The bounded-CI representative is
  `hostrunner.add.after-rows.before-start`. `blizzard-context/architecture/crash-correctness/runner.md` owns the
  windows' ground.
- `preempt.`, the operator-restart teardown window armed on the runner, is swept by `test_kill9_at_preempt_crash_point`:
  an operator restarts a running chunk and the runner dies between killing the displaced worker and recording the
  `preempted` closure; recovery re-derives the same preempt off the hub's still-standing fence — the lease closes
  `preempted`, never `reaped` or `failed`, which would spend the retry budget the move exists to protect.

Whole-process cases round out the sweep: `tests/crash/test_kill9_sweep.py` drives daemon, driver and service lifecycles,
including:

- an external runner kill mid-flight, both before and after the worker's commit is durably declared;
- daemon restarts re-attaching an in-flight session in place;
- an armed hub kill at `close.after-enqueue.before-drain` between two repository landings, followed by recovery without
  duplicating either landing;
- an OpenCode 2 daemon kill between the invocation boundary write and driver launch;
- OpenCode 2 driver kills mid-turn, and forced takeover keeping the attended session running;
- an OpenCode 2 daemon and driver restart mid-turn, and a service restart mid-turn.

`tests/crash/test_basic_workspace_crash.py` drives the built-in folder provider without a winter fixture or CLI. It arms
`fill.after-env-acquire.before-bind`, `fill.after-bind.before-claim`, and `abandon.after-release.before-closure` on a
real runner subprocess; each restart lands the chunk exactly once with both-store invariants green. The release case
also checks the released worktree's repo manifest is empty before restart.

### blizzard:crash-sweep-ci

`mise run crash-sweep-ci` runs the bounded profile the `blizzard:crash-sweep` section above describes: one
representative point per boundary family, the whole-process cases, and the recovery-critical windows. It is the row a
fleet node binds for a change to crash recovery; CI runs the full sweep subject to the PR and release conditions above
(`bzh:ci-job-local-command`).

A green here claims the bounded subset only. A change that adds or moves a crash point outside that subset is proven by
the full sweep on an ordinary pull request, or by a local full sweep when the PR takes the hotfix lane.
