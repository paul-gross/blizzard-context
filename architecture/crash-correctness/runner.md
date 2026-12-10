# Crash-correctness exemptions — runner writes (`bzh:crash-exemptions-runner`)

This register records, for each of the runner's own durable writes outside the transcript lane, which of the two grounds
[`../crash-correctness.md`](../crash-correctness.md) admits — no window at all, or a real window whose whole loss is
accepted and named — exempts it from `bzh:crash-point-registry`, and what stands in for a sweep point instead. That file
owns the registry, the invariant checker, and the obligation to record a decision here; a runner write inside the
transcript lane is recorded in [`./transcripts.md`](./transcripts.md) instead.

## Acquired environment bindings

`EnvironmentStore.record_bindings` records every acquired environment and its prepared repository targets in one
runner-store transaction while the workspace acquisition lock is held. A crash commits the complete set and its targets
or none of them; there is no partial-write window to arm. The existing `fill.after-env-acquire.before-bind` and
`fill.after-bind.before-claim` points bracket that transaction.

## The jti replay cache

The runner store's `jwt_jti_seen(jti PK, aud, expires_at)` table (`blizzard/src/blizzard/runner/store/schema.py`) keeps
a hub-signed federation JWT single-use across a runner restart inside the token's 60-second validity window. Its
check-and-insert is one transaction under the `jti` primary key, so no interleaving admits a replay. Session minting
follows that transaction.

A crash after the jti row commits but before the session is minted loses only the runner-domain session: the row that
rejects a replay is already durable, so the forced re-bounce through the hub is harmless. The write owes the invariant
checker nothing, because uniqueness there is a primary-key constraint the engine enforces rather than a cross-fact
invariant to recompute.

## Git-commit verify

ADVANCE's git surface only re-derives, read-only, what the worker already made durable: the worker pushes its branch and
declares it into `git_commit_declarations` (`blizzard/src/blizzard/runner/store/schema.py`), and ADVANCE runs
`git ls-remote` against the origin the environment's repo manifest names. ADVANCE never pushes, because git mutation
belongs to the worker seam (`bzh:git-write-in-worker-seam`,
[`../system-shape/worker-boundary.md`](../system-shape/worker-boundary.md)).

Verification failures also enqueue durable command-failure events. A crash can cause a later ADVANCE pass to re-read and
re-verify the declaration and emit another failure event; the git verification itself writes nothing to git.

## Event emission

The runner surfaces its operationally-significant failures as `event.recorded` facts riding the outbound buffer that
already exists. An event riding that buffer inherits exactly-once delivery from the buffer's gapless-sequence invariant
and the hub's per-runner high-water mark, machinery the sweep and the checker already cover.

`Attempt.fail`'s retry event is enqueued in the same transaction as the closure it describes, on the atomic
local-plus-outbound precedent of `record_local_pause` and `record_usage`, so that branch opens no partial-write window.
The reassign-abandon branch is deliberately non-atomic: it enqueues its informational event before calling the shared
`Attempt.abandon` to close the lease. A crash between those writes leaves the event buffered and the lease open.
Recovery can abandon the lease without another event, or re-enter `Attempt.fail` and enqueue a duplicate; event emission
is not guaranteed exactly once. The closure and the already-buffered event are not lost.

Every escalating close runs through one shared close in `Attempt` (`blizzard/src/blizzard/runner/lifecycle/attempt.py`),
which composes the escalation before it closes. The escalation payload depends only on reads still valid before the
close, so composing first lets one transaction carry the `ESCALATED` closure, its optional `event.recorded` row and its
`escalation.recorded` fact, buffered event-then-escalation when an event is supplied. Five sites reach that close: the
retries-exhausted branch of `Attempt.fail`, `_escalate_owner_unresolvable`, `escalate_no_acceptable_harness`,
`_escalate_harness_version_refused`, and drain's spend-cap escalation. None of them can leave a closed `ESCALATED` lease
with no escalation buffered, or an escalation buffered for a lease still open.

`Attempt.escalate_owner_unresolvable`'s own `owner-unresolvable` event rides that same shared close, so it inherits the
same atomic guarantee and needs no entry of its own beyond this one. Two registry points cover the close's two windows.
`escalate.after-compose.before-close` sits after the escalation is composed and before the transaction opens; a crash
there leaves nothing durable, and the next tick's REAP or node entry reaches the same escalation again.
`escalate.after-close.before-resume-clear` sits after the escalated closure commits and before the local resume intent
is cleared (`record_resume_clear`); a crash there leaves the escalation already buffered and the lease already closed,
so recovery only finishes the clear. The other four sites are covered structurally by the shared close, on the same
precedent as `_CP_AFTER_MINT`'s reuse below.

## SSE announcement after commit

The detached record-then-announce shape used by `park_on_ask` and `_wake` commits the durable write first, then calls
`publish_*`. A crash after commit can lose all live SSE announcements not yet published for that transaction: the next
read derives from durable state. That bounded loss is accepted, so this shape needs no sweep point.

## The preamble fingerprint

The runner store's `session_preamble_facts` table (`blizzard/src/blizzard/runner/store/schema.py`) holds, per harness
session, a digest of the standing spawn-preamble prose that session was last sent, so a resumed spawn can skip an
unchanged layer and announce a changed one. `Spawner.spawn` (`blizzard/src/blizzard/runner/lifecycle/spawn.py`) is the
only caller: the fingerprint write sits inside the SPAWN step immediately after `record_identified_spawn`, once the
launched process's identity is durable, but lands only after the spawn call itself returns, so a durable fingerprint
always implies the prose actually reached the process. A dormant session's own wake
(`blizzard/src/blizzard/runner/lifecycle/dormant.py`) resumes the same session through `record_spawn` instead,
delivering a short wake message rather than a re-rendered preamble, so that path never reads or writes this table at
all.

A crash that loses the fingerprint leaves the prior fingerprint, if any, standing; otherwise the next resume reads
`None` and renders all three preamble layers in full. A stale fingerprint causes the next render to compare against the
older prose.

## The escalation and takeover closures

`OwnershipReconcile._reconcile_escalations` (`blizzard/src/blizzard/runner/lifecycle/ownership_reconcile.py`) appends
one `escalation_closures` row per open local escalation superseded by its chunk's hub view.
`OwnershipReconcile._reconcile_takeovers` (same module) appends one `takeover_ends` row per open takeover whose chunk
the hub reports terminal. `Pull` runs both ahead of `pull.before-flush`. Each of the two closure writes is a lone insert
in its own transaction, with nothing to pair it with atomically.

A crash before either closure commits leaves the escalation or takeover open, and the next tick re-reads the chunk's
view and writes the same mark if it still supersedes the escalation or ends the takeover; a crash after it commits is
already at the intended state. The closure affects `open_escalations`, which is used by the display, the
`runner requeue` guard, and guards against minting another escalation. It is a local mirror of supersession derived from
the hub's chunk view.

The takeover closure rests on narrower ground, because its correctness matters rather than its freshness: the
open-takeover fact gates REAP's and ADVANCE's per-tick skip of a taken-over chunk, and a resumed session's worker-verb
reach through the worker-authorization resolver. `record_takeover_end` is the same call the CLI's end-PATCH already
makes on the ordinary hand-back path, so the loop's closure is a second caller of an existing idempotent write. A
takeover closure row admitted twice is harmless: `_OPEN_TAKEOVER` reads through an `Unclosed` plain `NOT IN`, so N marks
read as one. Escalation closures instead use their timestamps to supersede escalations; a later duplicate can also
supersede a newer escalation, so duplicate escalation closures are not equivalent in general.

Neither closure table owes the invariant checker anything: supersession is an ordering comparison and
closure-by-`NOT IN` an existence comparison, both over append-only rows, not derived cross-fact invariants.

## Context samples

`ContextSample` (`blizzard/src/blizzard/runner/loop/steps.py`) appends one `context_samples` row per sampled reading of
a running lease's session context, and on a first crossing of the configured `[context] warn_tokens` enqueues an
`event.recorded` fact in the same transaction as the row (`record_context_sample`). Pairing the sample row with its
warning atomically is what makes the crossing report correct rather than merely cheap: a warning buffered without its
row would re-fire every tick, and a row without its warning would suppress the warning permanently.

`context_samples` is append-only and observational: the sampler reads it for cadence and dedupe
(`context_sample_state`), and trace assembly reads it for exported spans. No spawn is gated on it; a lost row costs one
sample and its trace evidence.

## Execution observations

`ExecutionObserve` (`blizzard/src/blizzard/runner/loop/steps.py`) appends one `execution_observations` row per sample of
a live lease's current execution, and when the sample raises the no-progress warning enqueues an `event.recorded` fact
in the same transaction as the row (`record_execution_observation`), the row carrying the progress anchor the warning
fired on. The exemption is on the **no-window** ground: one transaction, so there is nothing for the sweep to arm. A
warning buffered without its row would re-fire on the next sample, and a row marked warned without its warning would
suppress that stall's warning — the single transaction admits neither.

REAP reads the rows as liveness evidence, but only through the lease's current generation and only by the evidence's own
time, so a lost row costs at most one minute of renewal the next sample re-supplies. No derived cross-fact invariant is
introduced, so no invariant-checker assertion is owed.

## Retention pruning

`Retention` (`blizzard/src/blizzard/runner/loop/steps.py`) runs the store prunes below plus the worker-stdout file
sweep, on a one-hour floor rather than every tick: `prune_outbound` deletes an acked `outbound_buffer` row past its
window but only below the lowest still-pending seq, and `prune_heartbeats` / `prune_external_usage_samples` each compact
their table to every lease's or slug's newest row past a shorter window, as `prune_execution_observations` does to each
lease's newest row and its newest warning row. Credential-renewal pruning removes superseded old claims and their
outcomes, retaining the newest claims per slug; subscription and runner usage-limit prunes retain the newest marks and
clears per slug or runner. The last-pass instant lives in memory, on a long-lived holder the loop's composition root
builds once, and is recorded once every lane has been attempted whatever each one's outcome. A restart forgets it, so
the first tick after one runs a full pass. Each store prune runs in its own transaction, so a `kill -9` anywhere around
it leaves its tables as they were before the transaction or as they would be after — never a partially-applied prune.
That is a **no-window** write: there is no second half a crash could separate it from, and so no
`bzh:crash-point-registry` entry is owed.

None of the store prunes can delete a row a live reader still depends on. The outbound prune's pending-floor check keeps
every row a still-open fact might need, and it also keeps an acked `completion.submitted` or `decision.submitted` row
whose lease has no closure: declaration admission reads such a row as "the outcome is settled", so a runner restarted
after the retention window would otherwise reopen an acked-but-unclosed lease to declarations nothing would carry; the
heartbeat and usage-sample prunes keep each lease's or slug's newest row unconditionally, which is the only row
`latest_heartbeat` and `last_external_usage_attempt_at` ever read; the execution-observation prune keeps each lease's
newest row and newest warning row — the cadence anchor and the warning dedupe — and drops only evidence far older than
the liveness window — so a crash losing the retried prune's effect costs nothing beyond a few more rows lingering until
the next pass, never a wrong answer from either read. `Retention.run` also isolates each lane's own prune in its own
`try`/`except`, so one lane raising costs that lane's pass, not the others, and it retries at the next floor.

## The lease mint

`Spawner._mint` (`blizzard/src/blizzard/runner/lifecycle/spawn.py`) writes four things for a new lease: the `leases` and
`lease_context` rows, the mint owner (`leases.harness_id`, set only when one is chosen), the hash of the lease's
capability token, and the `lease.minted` outbound row. `LeaseRecordStore.record_mint` commits all four in one
transaction, with the payload and token hash rendered before it opens, so a lease never exists without the owner, token
and fence fact a retry or the hub's completion check relies on. The `lease.minted` row goes through `insert_outbox_row`;
SSE publishes follow the commit ([§SSE announcement after commit](#sse-announcement-after-commit)).

With no intermediate state to cross, the mint needs no point of its own. The boundary after the transaction is the armed
`spawn.after-lease-mint.before-spawn`, where a lease is minted and no worker is spawned. REAP's orphan sweep recovers it
when eligible after registration and the takeover, park, and binding-recovery guards, as
[§The unresolvable-pool-owner escalation mint](#the-unresolvable-pool-owner-escalation-mint) describes. The sweep
asserts, on the killed store, that the newest lease carries its owner, its token hash and its buffered `lease.minted`
fact. `Spawner.preamble` re-mints a token and the session store sets owners through `record_lease_token` and
`record_mint_owner`, which stay for those callers.

## The takeover entry

`TakeoverService.open` (`blizzard/src/blizzard/runner/lifecycle/takeover.py`) over a live worker is three steps, each
durable before the next:

1. **The decision transaction.** `record_takeover` commits the `takeovers` row, the fence `lease.minted` outbound row
   and the reference lease's re-minted token hash together. It keeps fact-before-command: nothing is killed before it
   commits. Rotating the token here is deliberate, because the displaced worker loses runner-verb authority at the same
   moment the takeover holds its lease.
2. **The commands.** Kill the worker, then kill and clear any in-flight elicitation. Both go through liveness- and
   identity-checked kills, so a repeat is safe.
3. **The entry fact.** `record_takeover_entry` appends a `takeover_entries` row (runner-scoped, append-only, keyed by
   the takeover; `bzh:facts-not-status`) and only then returns the token plaintext. An entry with nothing to kill writes
   its entry fact inside the decision transaction and has no window.

Two points arm the live entry: `takeover.after-open.before-kill` after the decision, and
`takeover.after-kill.before-entry` after the commands. The CI subset sweeps the first.

An open takeover with no entry fact was interrupted (`OpenTakeover.interrupted`). `TakeoverRecovery` finishes it once at
startup, per runner, after `ResumeMarking.on_startup` so the crash-orphan marking still skips the held lease, and before
any runner thread, the host tick or the server runs. Entries open only through the daemon's HTTP route, so none can be
mid-flight then; a per-tick sweep would race a live `open`. For each interrupted takeover it re-drives the kill of the
recorded worker and the elicitation kill and clear, then appends a `takeover_ends` row. The token plaintext died with
the crashed request, so no person holds the session. Ending gives the state of "entered, then left": the fence stands at
the hub, the lease stays open, the worker is dead, and the operator's retry is admitted as a fresh entry. A crash during
the recovery re-runs at the next startup, each half independently harmless — the kill is idempotent and the end a lone
idempotent insert — so it earns no point.

The window after the entry fact commits and before the HTTP response is the ordinary lost-response case, accepted and
named: the response is all it loses, the takeover stays open and entered, and the retry is refused naming
`blizzard runner takeover <chunk> --end` as the remedy.

## The graph-artifact mirror

`Spawner._mint` (`blizzard/src/blizzard/runner/lifecycle/spawn.py`) records a pinned mint's graph-scope declarations
into the host store's `graph_artifacts` table, using a graph-level presence check, immediately before the mint
transaction (see [§The lease mint](#the-lease-mint)) — ahead of the lease those rows exist to serve. The presence check
and every insert behind it are one transaction, so a mint's declarations land all or none and the `graph_id`-granular
check can never mistake a half-written set for a complete one and skip the remainder for that mint's life. A crash
between the artifact write and the mint transaction leaves at most a complete orphan set keyed to an immutable mint, and
the retried mint writes identical rows, the presence check making the retry a no-op past the first success. A
`graph_artifacts` row owes the checker nothing because it is a durable fact about an immutable mint, never revised once
written, so agreement between readers after a crash is structural.

The pin guarantee reaches exactly as far as the mint, and the window past it is accepted rather than repaired. A lease
already in flight resumes through `Spawner.preamble`, which re-mints only the capability token and never re-enters
`_mint`, so a lease whose mint predates any recorded rows resumes on an empty pin — the emptiness
`IReadGraphArtifactRepository.graph_artifacts_for_graph` (`blizzard/src/blizzard/runner/lifecycle/artifacts.py`) reports
from the read side. No engine code path reads a graph declaration at all — the runner's only reader is that
worker-facing route — so no admission, routing, epoch, or completion decision can observe the window. An empty pin fails
by name rather than answering emptily: `artifact get <name> --scope graph` is a `404` naming the pinned mint, which the
worker CLI raises as a non-zero `ClickException` (`blizzard/src/blizzard/runner/api/artifacts.py`,
`blizzard/src/blizzard/runner/cli/artifact.py`). What carries a worker through an empty pin is the fallback every prompt
pointing at a graph declaration owes (`bzh:graph-artifact-pointer-fallback`,
[`../../standards/worker-nodes/graph-artifact-pointers.md`](../../standards/worker-nodes/graph-artifact-pointers.md)),
which is written against a failed read and not only an empty one.

Should a graph-scope read ever become something the engine gates on, this accepted window turns into a repair owed,
because no fallback in authored prose can stand in for a decision the engine makes for itself.

## The elicitation relaunch record-before-launch gap

`Judgement._relaunch` (`blizzard/src/blizzard/runner/lifecycle/judgement/judgement.py`) re-launches a detached verdict
elicitation whose prior attempt exited without writing anything readable — the loss-recovery counterpart to the ordinary
first launch, whose own record-before-launch gap earns the `advance.after-elicit-record.before-launch` /
`advance.after-elicit-launch` registry points because the generic sweep scenario reaches it on every ordinary judgement.
A relaunch's own gap does not: it opens only once a prior elicitation has already been launched, exited, and left an
unreadable output file — a condition the generic scenario never creates, so `bzh:crash-point-registry`'s family-coverage
concern applies and this write earns a recorded decision instead of a dedicated family.

A `kill -9` between `record_elicitation_relaunch` (pid cleared, a fresh `output_path`, `relaunch_count` incremented) and
the new process actually starting leaves the in-flight record with `pid` unset — the same shape `Judgement.collect`
already reads as "not running" on every ordinary poll. The next `Judgement.collect` pass classifies the exit, including
usage-limit and overload checks, before it can treat empty output as lost and relaunch under the staleness bound, or
fail the attempt if past it. The write earns **no window at all**: its halves are independently harmless, because the
record's own read path already treats an unset pid as "not yet running" rather than as evidence a process must exist, so
nothing downstream needs the two writes to have landed atomically. The one cost a crash in this gap can add is one extra
wasted relaunch attempt should the killed process have actually started before the crash — bounded by the same staleness
threshold (`ELICITATION_STALENESS_THRESHOLD`, 15 minutes) every ordinary relaunch already accepts, and never durable in
consequence since the orphaned attempt's own output file is simply never read once a newer `output_path` supersedes it.

## The elicitation-clear-after-collect ordering

`Judgement.collect` (`blizzard/src/blizzard/runner/lifecycle/judgement/judgement.py`) clears the in-flight elicitation
record, and sweeps its output files, only AFTER a collected reply is fully processed — never before. Clearing first
would open two windows. A crash between the clear and `_judged` completing would leave a lease with no elicitation
record and no buffered outcome, re-entering the ordinary judge path and launching a **second, redundant** elicitation —
a second model turn spent on a verdict already in hand, and one the usage ledger cannot show, since `judge` usage is
keyed `(lease, generation, kind)` and a judge elicitation opens no new generation, so the ledger ends with one `judge`
fact either way. And a staleness-exceeded branch that cleared the record before calling `Attempt.fail` would let a crash
in that gap silently reset the never-resettable staleness baseline on the next pass's fresh `_launch`.

The first window is closed by ordering, not by a registry point: `collect` clears the record and sweeps the files only
once `_judged` returns. The second is narrowed rather than closed: the staleness-exceeded branch calls `Attempt.fail`
directly, which kills and clears the record itself as one link in its own closing sequence — no separate write of
`collect`'s own precedes it — so the only span left is inside `Attempt.fail`
(`blizzard/src/blizzard/runner/lifecycle/attempt.py`), from the elicitation record's clear to the lease's closure — a
span the locally-paused escalation deferral, which returns without closing, never ends at all. A crash in that span, or
that deferral lifting, lands the lease back in the ordinary judge path with no elicitation record, so an elicitation can
be spent again on a fresh baseline from a point the staleness bound was already past. Repeated interruptions or
deferrals can repeat that cost. The loss is accepted, and the failing pass logs the
`elicitation past its staleness bound — failing attempt` warning — the usage ledger cannot show it, because a killed
elicitation books no `judge` fact and the fresh one records the generation's only `judge` sample. It is not a fresh
window `bzh:crash-point-registry` owes a point to.

## The pause-park teardown

`Attempt.park_paused` (`blizzard/src/blizzard/runner/lifecycle/attempt.py`) only signals: a SIGINT to the worker's group
and to any in-flight elicitation's, then the durable park, which names that elicitation by record id. The registry point
`pause.after-interrupt.before-park` covers the one window there; recovery re-runs `park_paused`, whose guarded interrupt
re-signals only a still-live owned group. Completing the teardown is `DormantSession.on_unpause`'s first act
(`blizzard/src/blizzard/runner/lifecycle/dormant.py`), on every tick the park is open: a group still alive within
`SHUTDOWN_DRAIN_DEADLINE` of `parked_at` is left alone, one alive past it is SIGKILLed, and a named elicitation that has
exited has usage recorded when its harness resolves, then is cleared and its files swept. The recorder can book both
worker and judge usage, each replaying under its `(lease, generation, kind)` key. A crash before the clear leaves the
record standing for the next tick to replay the usage and clear it. The deadline is read off the durable `parked_at`, so
a runner restart resumes the countdown rather than restarting it. This is the no-window ground; no registry point is
owed.

The park's named-elicitation column is what the teardown reads to tell two standing records apart. An in-flight
elicitation record still standing under an open pause park is one of exactly two things: the park's own interrupted
record, which the park names, and which the teardown books and clears; or a usage-limit judge park's deliberately
standing record, which no park names, and which `on_unpause` answers with a fresh elicitation once the floor opens. A
named record that has since vanished, or a park naming none, leaves the teardown nothing to do.

## The usage-limit mark

`_mark` (`blizzard/src/blizzard/runner/lifecycle/usage_limit.py`) writes one row — a `subscription_usage_limits` row for
the subscription the runner spends, or a `runner_usage_limits` row for a runner spending none — in one transaction,
unique on the invocation it was classified from. A `kill -9` commits the mark or nothing, so it is a **no-window** write
and owes no registry point. The park stays after it, and the points `usagelimit.worker-after-mark.before-park` and
`usagelimit.judge-after-mark.before-park` cover the gap between mark and park: a crash there leaves the floor marked and
the lease unparked, and the next pass classifies the exit again, replays the mark as a no-op under its invocation key,
and completes the park. No brake is engaged on either side of the gap.

## The identity-failure-mark-before-close gap

`ReapSweep.run`'s provisional-generation branch and `Spawner.spawn`'s `WorkerIdentityError` handler
(`blizzard/src/blizzard/runner/lifecycle/reap.py`, `blizzard/src/blizzard/runner/lifecycle/spawn.py`) both call
`record_identity_failed` to close a durably-provisional generation as unidentified — the first ahead of `Attempt.fail`'s
own kill-then-close, the second ahead of re-raising `HarnessSpawnError` with the lease left open for REAP's next pass.
`record_identity_failed` is its own transaction, so in either caller a `kill -9` right after it commits, and before what
follows it completes, is a real span.

Both halves are independently harmless. `record_identity_failed` finds the lease's newest still-open `lease_spawns` row
(`session_id IS NULL`) and stamps `identity_failed_at`; re-running it after a crash re-stamps the same row with a later
timestamp, never a second row. The lease itself sits open with `pid` set and `session_id` still `NULL` in the interim —
the shape `ReapSweep.run`'s provisional-generation branch re-scans when eligible, and the loop module's contract already
promises to recover: "every step is idempotent... a crash mid-tick and a restart re-run the tick harmlessly; startup
recovery is REAP running first." A crash before `Attempt.fail` closes the lease leaves a later eligible REAP pass
re-entering the identical branch, re-marking (harmlessly) and completing the close; a crash inside the spawn handler
leaves the same reapable shape, which REAP's ordinary sweep reaches on its own schedule whether or not the handler's own
marking landed first. `NoUnownedLiveLeaseProcess` inspects only CLOSED leases, so the open-but-marked or
open-and-unmarked interim never violates it — the invariant is owed only at the moment `Attempt.fail`'s own close lands,
by which point `record_identity_failed` has always already run at least once. The write earns no window at all: its
halves are independently harmless, and the existing REAP re-scan is the recovery, not a new registry point.

## The unresolvable-pool-owner escalation mint

`Spawner._escalate_unresolvable_resume_owner` (`blizzard/src/blizzard/runner/lifecycle/spawn.py`) mints a zero-budget,
never-spawned lease purely to give `Attempt.escalate_owner_unresolvable`
(`blizzard/src/blizzard/runner/lifecycle/attempt.py`) an existing lease to close, when an existing recorded session's
owner cannot be dispatched to at node entry — a named pool's head, or a plain, un-pooled resume's own latest session
alike; `SessionResolver.resolve_resume` surfaces both shapes through the same `ResumeTarget.owner_unresolvable`, so
`enter_node` routes both through this one mint. Between that mint's own transaction and the escalation's own closure
landing, the lease sits exactly as any other post-mint, pre-spawn lease does, so `_CP_AFTER_MINT`
(`spawn.after-lease-mint.before-spawn`) is reused rather than duplicated: a `kill -9` here leaves the identical "lease
minted; worker not spawned" shape a `HarnessSpawnError`'d ordinary mint already leaves, which the sweep's generic
`spawn.` family coverage already exercises structurally. No distinct crash point is warranted — this mint is one more
caller of a window already armed.

A crash in that window is recovered by REAP's ordinary orphan sweep (`ReapSweep.run`,
`blizzard/src/blizzard/runner/lifecycle/reap.py`), after registration and when the lease is not held by a takeover,
parked, or under binding recovery. This lease's session is `None` (never spawned), so `_owner_block` finds nothing to
short-circuit the retry check on; its `retries_max` is pinned to `0`, so the prior retry count is not less than it and
the retry branch never fires; the ordinary exhausted-retries path runs through the shared escalating close, composing
the escalation and committing it with the `ESCALATED` closure in one transaction — composing no takeover, the same
"escalated before any worker session existed" shape any other never-spawned lease reaches. A later re-entry of the same
node — this same `enter_node` call replayed, or a genuine post-recovery retry — costs nothing beyond
`open_escalation_for_chunk`'s own read: an already-open escalation short-circuits `_escalate_unresolvable_resume_owner`
before it mints again. A later lease or an escalation-closure mark can supersede the escalation.

The synchronous, no-crash path closes this same mint through `escalate_owner_unresolvable` directly rather than through
`fail`, so it takes that method's own detached/paused precedence (mirroring `fail`'s) instead: a chunk the hub no longer
routes here abandons the mint in place rather than escalating it, and a runner paused between the mint above and this
close leaves the lease open for REAP's same orphan sweep to resolve, exactly as the crash case above already does.

This same pattern has a second entry point: `Spawner.escalate_no_acceptable_harness` /
`Attempt.escalate_no_acceptable_harness`, reached when a fresh mint's `HarnessSelector` exhausts the node's acceptable
harness set with nothing servable, and from `Attempt.requeue`'s own membership guard — a retry whose lease's owner has
fallen out of a since-edited acceptable set, never a candidate to resume under. Its `_mint` call passes
`harness_id=None`, the same escalation-only mode `_escalate_unresolvable_resume_owner`'s call never needs: no owner is
chosen, so no stamps resolve (model, effort, and compaction window all land `None`) and the mint transaction records no
owner, leaving `leases.harness_id` at its already-nullable unset value. It shares this section's whole crash-correctness
account otherwise: the same `_CP_AFTER_MINT` window, the same REAP recovery through the ordinary exhausted-retries path
(a zero-budget lease with no session composes no takeover, same as any other never-spawned lease), and the same
`open_escalation_for_chunk` guard ahead of the mint, so a chunk already escalated this way cannot loop a second mint on
top of the first.

## The version-refused launch escalation

`Spawner.launching` (`blizzard/src/blizzard/runner/lifecycle/spawn.py`) relaunches a launch the harness refused for a
changed version once, and raises `LaunchVersionRefusedError` when the relaunch is refused too; each launch entry point
then closes the lease through `Attempt.escalate_harness_version_refused`
(`blizzard/src/blizzard/runner/lifecycle/attempt.py`), under the unspent `harness-version-refused` reason. No durable
launch request or process sits between the refusal and that close, though earlier prelaunch records may already be
durable; the close is the shared escalating close the `escalate.*` family already arms, so the window earns no crash
point of its own. A `kill -9` in it leaves one of two states. A fresh spawn leaves the minted, never-spawned lease
REAP's ordinary orphan sweep already recovers; that costs a retry, the only residue that does, and the relaunch after
the reap is refused and escalates. A resume or judgement leaves its pending state unchanged, and the next tick drives it
again and escalates.

## The answer-delivered mark

`DormantSession.on_answer` (`blizzard/src/blizzard/runner/lifecycle/dormant.py`) wakes a parked session with its answer
through `_wake`, and records the park's resume in the same transaction as the woken pid (`record_spawn`), so the park
reads resumed exactly when the woken generation is owned. The points `answer.wake.after-boundary-record.before-launch`,
`answer.wake.after-launch.before-record` and `answer.wake.after-record` cover that sequence: a crash before the record
leaves the park open and the trampoline kills the launch, so `ON_ANSWER` re-wakes once; a crash after it leaves an
ordinary recorded generation that REAP and RESUME own, never a second `ON_ANSWER`.

The `answer.delivered` receipt rides the same `record_spawn` transaction: the park resume and the receipt travel as one
value, so the receipt is buffered exactly when the woken generation is owned, and a wake that resumes no park carries
none. It is published to the event stream only after the commit and after `confirm_durable`. A crash at
`answer.wake.after-record` leaves the receipt durable for a generation that REAP and RESUME own, and the trampoline
kills the launch that was not yet disarmed; the answer stays readable to later sessions. "Delivered" therefore means the
runner durably recorded the resume carrying the answer, not that the launch survived; the launch is not exactly-once.

## The operator requeue

`record_requeue` (`IWriteRequeueRepository`, `blizzard/src/blizzard/runner/leases/operator_requests.py`) is a
**no-window** write: the `requeues` fact and its sequence-counter advance commit in one transaction, before anything
else the requeue drives runs, so the hold-clearing fact is durable before claim or spawn reads it. Its consumption
writes nothing of its own: `_UNCONSUMED_REQUEUE` (`blizzard/src/blizzard/runner/store/internal/requeue_store.py`)
derives a mark as consumed once a later lease mint for the chunk supersedes it, so there is no second half a crash could
separate from the insert. A crash before the insert leaves the chunk held and the operator re-runs the requeue; a crash
after it is already at the intended state.

## The selftest result

`SelfTestService._finish` (`blizzard/src/blizzard/runner/selftest/service.py`) writes a completed selftest run's
terminal outcome — status and error only — as one `selftest_results` row when a result repository is wired and the write
succeeds (`blizzard/src/blizzard/runner/store/schema.py`), read back by `harness_id`, newest row wins. Run *state*,
per-check results included, is a process-local, restart-erased resource (`SelfTestRun`, held only in `SelfTestService`'s
own in-memory dict); nothing durable reads a run's own checks back, so they ride no further than that. Only the
*terminal outcome* of a completed run is eligible for durable recording, so the harness-health evaluator's daemon-start
recalculation can see the last recorded result across a restart. A failed write still resolves the run in memory.

The write is one insert (`SelfTestResultStore.record_selftest_result`), so a `kill -9` either leaves the previous
recorded result standing or the new one complete — never a half-written row. This is a **no-window** write: there is no
second half a crash could separate it from, the same ground `Retention.run`'s prunes above rest on.

The write owes the invariant checker nothing: `latest_selftest_result` reads the newest row by primary key per
`harness_id`, an ordering comparison over append-only rows, never a derived cross-fact invariant. A run still
`"running"` when the daemon crashes is never recorded at all — `_finish` is the only write site, reached only once a run
resolves to `"passed"` or `"failed"` — so the table only ever holds terminal outcomes, and a lost in-flight run simply
leaves the prior harness's last completed result standing until the next one supersedes it.

## The provider-overload backoff facts

`OverloadStore.record_overload` and `.record_reset` (`blizzard/src/blizzard/runner/store/internal/overload_store.py`)
append to `overload_facts` / `overload_resets` (`blizzard/src/blizzard/runner/store/schema.py`), mirroring
`nudge_facts`'s own shape: `record_overload` is a check-then-insert keyed on
`(lease_id, epoch, invocation_kind,
invocation_identity)` inside one transaction, and `record_reset` is a lone insert in
its own transaction. Both are **no-window** writes: a `kill -9` on either commits the whole row or none of it, and
re-classifying the same exit on a later pass re-checks and writes nothing past the first success.

The fact these rows feed — whether a lease is currently backing off — is derived at read time (`backing_off_facts`,
`blizzard/src/blizzard/runner/leases/overload.py`), never stored: an open fact closes by the lease's own current
generation (worker) or elicitation launch instant (judge) no longer matching the identity the fact recorded, not by a
separate closing write. A lease that closes without ever recording a later generation or elicitation launch closes the
fact a second way (`bzh:open-facts-declare-closure`): `OverloadStore.open_overload_facts` anti-joins `lease_closures`
directly, the same shape `ask_store.py` already uses, rather than leaning on every caller scoping its own read to
`list_active_leases()`. A crash between `record_overload` committing and the caller's own
`publish_lease_changed(cause="dormant")` takes the accepted loss in
[§SSE announcement after commit](#sse-announcement-after-commit): the next read of `backing_off_facts` (or
`LeaseActivity.state`) derives `"backing-off"` from the durable row.

The write owes the invariant checker nothing: `backing_off_facts`'s own closure is an identity comparison over
append-only rows and existing repository reads (`lease_generations`, `in_flight_elicitations`), never a derived
cross-fact invariant a second writer could disagree with.

## The external-usage sampling pass

`ExternalUsageSamplePass` (`blizzard/src/blizzard/runner/usage/external_usage_sample.py`) runs on the host tick in
`runner host`, never in a runner's tick, over every `[[subscription]]` the host declares. Per slug with a sampler it
gates on the newest attempt's cadence or an early trigger, samples, and records the attempt with its report in one
transaction. Which lane is `ExternalUsageAttemptLane`'s rule, beside the pass in `runner/usage/`. An unregistered host
records through its first registered runner with an open scope's attempt handle — `record_external_usage_attempt` over
that runner's bound connections — whose report lands in that runner's `outbound_buffer`. If no such runner exists it
records no attempt; a registered host records through `HostLaneStore.record_host_external_usage_attempt`, whose report
lands in `host_outbound_buffer`. Both are **no-window** writes: a `kill -9` commits the attempt and its report or
neither, and the next pass re-samples a slug whose attempt did not commit.

## The host's lane

`HostLaneDrain` (`blizzard/src/blizzard/runner/lifecycle/host_lane_drain.py`) is a host-tick step on a registered host —
one holding a host token — and a lane (`bzh:lane-contract`) whose only sink is the hub. It pushes at most a fixed number
of the oldest `host_outbound_buffer` rows to `POST /api/fleet/host/events`, then records the maximum of the hub's
high-water mark and its rejected sequence numbers through `HostLaneStore.record_host_high_water`
(`blizzard/src/blizzard/runner/store/internal/host_lane_store.py`), which writes `host_high_water_seen` and deletes
every buffered row at or below the mark in one transaction. It drains only while the host's latest report was answered
with the host's own identity, so against a hub that refuses the host, predates hosts, or answers as another host, the
facts wait in the buffer and never ride a runner's lane.

The window between the hub applying a push and the mark landing is a **real window**, registered as
`hostlane.after-push.before-mark` and swept by `tests/crash/test_kill9_sweep.py`. A crash there leaves the pushed rows
buffered and no mark recorded; the next pass re-pushes them, the hub answers them already applied against its own
per-host mark, and the host clears them then. The mark write itself is a **no-window** write: the mark and the clearing
commit together, and a mark below the recorded one moves nothing back. A failed push leaves everything buffered for the
next pass, with no backoff and no latch, the shape the hub-as-sink class names.

The lane owes the invariant checker nothing: its rows carry the host's own `seq`, never a runner's, and the hub's mark
is what de-duplicates a replay.

## The host identity row

`HostRegistration` (`blizzard/src/blizzard/runner/hub/host_registration.py`), the host tick's first step on a registered
host, records the store's single `host_identity` row from the hub's first answered report, through
`HostIdentityStore.record_host_identity` (`blizzard/src/blizzard/runner/store/internal/host_identity_store.py`): the row
first, then the in-process holder, so a crash between them leaves the holder to be rebuilt from the row at the next
boot. The write is one transaction that inserts the row only when none exists, so a `kill -9` leaves no row or the whole
one. The row is never edited: offering the identity it holds writes nothing, and a later answer naming another host or
tenant is refused, held as a refusal of the host's credential, not an update. This is a **no-window** write.

The step's other outputs are held only in the process — its latest outcome and each runner's standing under the host,
folded into that runner's identity verdict — and are re-derived by the next report after a restart. The host reports
once before any runner ticks, but an unanswered report does not establish that a runner is no longer held. The row owes
the invariant checker nothing: it is the hub's own answer about the token.

## The credential-renewal window

`CredentialRenewalPass` (`blizzard/src/blizzard/runner/usage/credential_renewal.py`) runs on the host tick in
`runner host` (`HostTick`, `blizzard/src/blizzard/runner/loop/host_tick.py`), first after the host's report and ahead of
the usage sampling, so a slow vendor endpoint never delays it. It never runs in a runner's tick. Per slug it gates on
the newest claim's cadence, asks the renewer binding whether a renewal is due, then writes three steps in order: it
commits a claim through `ExternalUsageStore.claim_credential_renewal`, fires the renewal, and commits the outcome
through `ExternalUsageStore.record_credential_renewal_outcome`
(`blizzard/src/blizzard/runner/store/internal/host_external_usage_store.py`). The claim and the outcome are separate
append-only facts, and the claim is never updated. The renewal itself is the vendor CLI's own rewrite of its credential
file, driven as a bounded one-shot subprocess
(`blizzard/src/blizzard/runner/subscriptions/internal/openai_credential_renewer.py`): blizzard never opens that file for
writing (`bzh:subscriptions-no-write`).

The window runs from the claim, through the vendor's rewrite, to the outcome. It is a **real window**, and its loss is
**accepted**, an exemption rather than a crash point. A `kill -9` inside it loses the outcome row and may also leave the
credential unrenewed, including when it falls after the claim and before renewal starts. The claim is already durable,
so the slug's newest renewal reads as *unrecorded* in the runner-local diagnostics. The claim also anchors the slug's
renewal cadence, so the renewal is never repeated within that cadence. A claim that fails to commit fires no renewal at
all, and an outcome write that fails leaves the same standing claim a crash does. The credential file is the vendor's
own atomic, lock-guarded write; the slug's next sample reads whatever credential is on disk.

A renewal still in flight when `runner host` shuts down is the same case. The driver's `stop()` waits a bounded time,
then abandons the pass. The vendor child leads its own session; if the pass does not finish before shutdown, its outcome
is lost, reading as unrecorded. The child may finish its write, but a successful renewal is not guaranteed.

The writes owe the invariant checker nothing: both are append-only facts, and the outcome is never cross-checked against
the credential file it describes.

## The per-lease scratch directory

`IWorkerScratchDirs` (`blizzard/src/blizzard/runner/process/worker_scratch.py`), driven by `WorkerScratchDirs`
(`blizzard/src/blizzard/runner/process/internal/worker_scratch_dirs.py`), is filesystem state, not a store write:
`Spawner.preamble` and `Spawner._worker_preamble` (`blizzard/src/blizzard/runner/lifecycle/spawn.py`) call `ensure`
ahead of every resume and fresh spawn respectively, and `Attempt.close`
(`blizzard/src/blizzard/runner/lifecycle/attempt.py`) calls `remove` after `record_closure` commits, never before.

Compact path components are allocation keys, not identity evidence. The adapter records full runner and lease ownership
outside the payload, under root-local synchronization, and publishes ownership records atomically. A reservation gives
`path` a stable answer before payload creation; a crash during creation leaves either no published ownership or a
recoverable reservation, and a retry uses that reservation rather than recomputing a suffix. Unknown, malformed, and
foreign entries are not adopted or deleted, and symlinks are not followed.

`remove` runs only after closure is durable and retains ownership until payload deletion finishes. A crash during
deletion therefore leaves a closed allocation whose remaining payload and record can be retried, never an active lease
stripped of its scratch or an unowned payload mistaken for another lease's. Startup reconciliation precedes served,
manual, and periodic ticks; it uses runner-scoped active identities and recorded full ownership to preserve active
compact paths and remove owned orphans. Both legacy `worker-tmp/<runner-id>/<lease-id>/` and flat
`worker-tmp/<lease-id>/` payloads for active leases are reused; legacy cleanup requires positive ownership and
closed-lease evidence. Unknown entries and other runners' data survive.

The effective-root binding under the host's `data/` is also published atomically. A changed root is refused while leases
are active; after drain, reconciliation of the previous root precedes publishing the replacement. An interruption leaves
the previous binding available for another reconciliation or the new binding in place after reconciliation. These
ordered, recoverable operations earn **no window at all** for scratch ownership; they introduce no new cross-store
invariant. The startup sweep is not a candidate for `bzh:probe-gated-pass` or `Retention`.

## The trace export sweep

`LeaseTraceSweep.sweep` (`blizzard/src/blizzard/runner/tracing/sweep.py`) tells closed leases to the configured
exporter, then appends a runner `trace_cursor` row recording how far it told. Its one dangerous window is registered:
`leasetrace.after-export.before-cursor` (the exporter accepted the batch; the cursor row that records it is not yet
appended), swept by one dedicated scenario against an in-test OTLP sink (`tests/crash/test_kill9_sweep.py`). A crash
there leaves the cursor unmoved, so the next pass re-reads and re-sends the same leases under the same span ids —
delivery is at-least-once, and stable span ids enable a backend to deduplicate. A crash before the exporter accepts
loses nothing durable.

Its other writes earn **no window at all**:

- **The failure latch.** A `trace-export-failed` or `trace-export-recovered` announcement appends its
  `trace_export_latch` row and enqueues its `event.recorded` fact in one transaction, on the `record_local_pause`
  precedent, so a crash leaves both or neither. Losing both re-announces on the next state change. The restart behavior
  belongs to `bzh:lane-contract` ([../lanes.md](../lanes.md)).
- **Jump rows.** A cursor jump — on enable after a gap or at the lag cap — is one cursor-row append. A crash before it
  commits leaves the cursor where it was, and the next pass re-derives the same jump from a fresh read.
- **The window-skipped event.** It is enqueued before its jump row, so a crash between the two re-derives the jump and
  enqueues the note again — a duplicate informational event, never a lost cursor move.
- **The config-rejected event.** One enqueue per `runner host` start with no partner write; a crash before it commits is
  followed by a start that announces it again.

The sweep owes no probe or floor under `bzh:probe-gated-pass`: each pass reads only the closed leases past its own
cursor, never a corpus it would rescan to find nothing changed.

## The identity row

The store's `runner_identity` row records a runner the store hosts: the name and tenant the hub last answered for it. A
runner's admission writes it with its hosting on one transaction — the full add, and `init`'s join, recorded under the
`cli` door and the `init` actor (`blizzard/src/blizzard/runner/store/internal/runner_admission_store.py`): `runner init`
writes it through `RunnerAdmissionStore.record_joined`. Two callers refresh it, both through
`RunnerIdentityStore.record_runner_identity` (`blizzard/src/blizzard/runner/store/internal/identity_store.py`):
`Registration.run` (`blizzard/src/blizzard/runner/lifecycle/registration.py`) and `IdentityCheck.run`
(`blizzard/src/blizzard/runner/lifecycle/identity_check.py`). None adopts an id: the store is bound to the hosted
runner's id before anything runs, and the write refuses an identity naming another runner (`RunnerAlreadyBound`).
Registration refreshes the name and tenant under the configured id, and a reply naming another runner writes nothing and
turns the verdict to a mismatch. The check judges the token's runner against the configured id, never against the row,
and writes only to fill in the tenant a matching answer names. `init` writes the row from the hub's answer whether it
added the runner or kept it, so a configured runner has its row before it writes anything. Nothing ever overwrites the
id: `init` writes the host file's `id` only into an entry that has none, or over a stale one under `--allow-readd` with
a store that is fresh (set aside for the re-add) or names only the joined runner; without `--allow-readd`, a held token
naming another runner than the configured id stops `init` before it writes a token, host-file id or identity row (the
store itself may already have been adopted or migrated by then). A start, `host --check` or `tick` over a store
`host_store_verdict` judges foreign refuses that runner untouched. A store with hosted runners is foreign if an identity
names a runner it never hosted, or a nonempty file roster shares no id with the hosted roster; a store with no hosted
runners is judged against the file roster. The bound runner's row is updated in place, or inserted when none exists, in
one transaction, so a `kill -9` leaves the previous row or the new one, never neither and never both. The in-process
identity holder is updated only after the row commits, and is restart-erased and reseeded from the row at boot. This is
a **no-window** write: a lost write is made again by the next registration or matching check.

`Registration.run` follows the row with the runner's settings seed, a second transaction through `RunnerSettingsSeed`
(`blizzard/src/blizzard/runner/settings/seed.py`), on every registration that records the identity; the check seeds
nothing. The halves are independently harmless: while the settings record is unwritten, a read previews it from the
runner's file entry without writing, and an admitted runner's record already holds the entries it was admitted with.
Either way the next registration or start runs the seed again. It is a **no-window** write, with no armed crash point.

Retirement keeps the row: nothing forgets it. A retired runner's identity, settings and history stay in the store, and
what retires it is the `retired` fact in `hosted_runner_facts`. Two writers append it. `HostedRunnerService.retire`
(`blizzard/src/blizzard/runner/hosting/service.py`) appends it after the hub's retire, on a running host through the
host's route and on a stopped one through `runner retire` under `store_write_guard`'s hold
([The hosted-runner retirement](#the-hosted-runner-retirement)). The running host's registration step appends it
(`RetiredRunnerWatch`, `blizzard/src/blizzard/runner/hub/identity_service.py`, door and actor `hub`) for a runner it
judges not held, and only when the runner's own token is refused as `retired` naming that runner: not held alone also
describes a runner moved to another host and awaiting adoption. The append is one transaction, and a retired runner's
retire writes nothing, so it is a **no-window** write. A retired runner's identity row is the host's, since its hosted
row accounts for it, so it never trips the wrong-store guard, and a `[[runner]]` still naming it is warned of and not
read.

The verdict the row is checked against is held only in the process: `IdentityVerdictHolder`
(`blizzard/src/blizzard/runner/hub/identity.py`) holds an `IdentityState`: `UNCHECKED`, `MATCHED`, `MISMATCHED`,
`REFUSED`, `NOT_HELD`, `TENANT_DIFFERS`, or `VERSION_REFUSED`. It starts every process `UNCHECKED`. A crash therefore
loses it, and the restart re-derives it from a fresh check. The check is the head of every tick
(`blizzard/src/blizzard/runner/loop/tick.py`): it asks the hub which runner the token belongs to and compares that id
with the configured id, before any other hub call. One function, `tick_scope`
(`blizzard/src/blizzard/runner/lifecycle/identity_check.py`), then decides from the verdict whether the rest of the tick
runs every step, the registration alone beside the local steps, or the local steps alone. Until the verdict is
`MATCHED`, calls through `VerifiedHubClient` (`blizzard/src/blizzard/runner/hub/verified.py`) answer a `HubClientError`,
except registration, which forwards when registration itself checks identity or the verdict is `VERSION_REFUSED`. The
transcript operator verbs, backfill and reship, open a runner child of their own and run the same check once before
their first hub call (`backfill_transcripts` and `reship_transcript` in `blizzard/src/blizzard/runner/loop_wiring.py`).

The runner's hub proxy (`blizzard/src/blizzard/runner/api/hub_proxy.py`) is a first contact of its own. While the loop
has not checked, `ProxyIdentityCheck` (`blizzard/src/blizzard/runner/lifecycle/identity_check.py`) has the proxy ask the
hub which runner the token belongs to through the runner's own token-identity reader — retrying a silent hub within the
forward's own budget — and judges the answer against the configured id. It remembers a match for the process, so the
proxy asks once. A hub that does not answer — an outage, or a `401` that is not the hub's typed refusal — fails a
proxied read with a 503 naming the outage; a refused token, a hub without the identity read, or a mismatch forwards
nothing and answers 503 naming the reason. The proxy writes neither the row nor the verdict: once the loop has checked,
its verdict prevails, and a `MISMATCHED` one answers 503 without contacting the hub.

A `MISMATCHED` runner also skips the steps that drive leases or deliver facts until a check matches again, and a hub
that does not answer leaves the verdict as it stood. Nothing durable is lost to any of this: restoring the right token
or hub resumes the runner from what its store already holds.

Every check first compares the revision of the runner's `runner_hub_tokens` row with the one it holds, through
`HubTokenHolder.refresh` (`blizzard/src/blizzard/runner/hub/held_token.py`). It opens the row when the revision has
moved or the held row was unreadable, retrying an unreadable row even at the same revision. A token set again takes
effect at the next check without a restart. Refresh reads the store and swaps in memory; it writes nothing. A row that
does not open clears the held token and leaves the runner refusing, with no bearer token presented.

The write owes the invariant checker nothing: the row is the hub's own answer about the token, never derived from other
facts.

### Binding at the hosted runner

The binding contract belongs to `bzh:runner-scoped-store`'s Scope
([../system-shape/runner-scoping.md](../system-shape/runner-scoping.md#adapters-hold-the-bound-seam-bzhrunner-scoped-store)).
The binding is made from the runner's `hosted_runners` row, never from the host file's `id`, so a `kill -9` leaves
nothing to reconcile: each boot binds every runner the store hosts and has not retired again from its row.

The runner store's baseline revision creates every runner-scoped table with `runner_id` `NOT NULL`, so a row naming no
runner cannot exist; `blizzard/contracts/store/runner.json` records each column's nullability. A store below the
baseline is refused rather than keyed in place, so no upgrade stamps a runner onto a row, and the key owes no registry
point.

## The `init` id write

`runner init` writes the joined runner's id into the host file between the token and the identity row
(`write_runner_id`, `blizzard/src/blizzard/runner/host_file.py`). Each file write is atomic: the token's `.env` and the
host file are each written whole to a temporary file and renamed over the original, so a crash leaves the old file or
the new one. A crash between any two steps leaves a state running `init` again completes, keeping the runner the token
names; a stale configured id is rewritten only under `--allow-readd`, with a store that is fresh or names only that
runner. Without that flag a held-token mismatch is refused. This is a **no-window** write.

## The host store adoption

`blizzard runner migrate` adopts a pre-host `data/runner.db` as `data/host.db` (`Runtime._upgrade`,
`blizzard/src/blizzard/runner/runtime.py`) under the directory's lock: it folds the write-ahead log into the database
and renames the database and each sibling through `move_sqlite`, then applies the pending revisions. This is a
**no-window** write. The presence of `host.db` decides the outcome: before the rename the pre-host store is whole under
its old name, and after it the host store is whole under the new one, so a re-run either adopts again or migrates in
place. A directory holding a pre-host `blizzard-runner.toml` and no `blizzard-host.toml` is refused untouched.

A crash cannot leave both files. The database moves in one rename after the checkpoint, so `runner.db` is gone the
moment `host.db` exists; what a crash can leave behind is an empty `-wal` or `-shm` sibling, which a re-run migrates
past, since adoption needs `runner.db` to exist. A populated `host.db` beside a `runner.db` is therefore never a crash
state: `_upgrade` refuses it, naming both files, and touches nothing, because only an operator can decide which one is
the runner's store. `store reset` and `migrate --down` refuse a directory whose `host.db` is absent while `runner.db`
exists, so neither can create the second file.

## The outbox counter advance

Every outbox `seq` is allocated by the one seam, `insert_outbox_rows`
(`blizzard/src/blizzard/runner/store/internal/base.py`), which advances the bound runner's lane in `outbox_counters`
once, by the number of rows, and inserts the rows under that contiguous run of `seq`s, in bounded batches, in the same
transaction; `insert_outbox_row` is its one-row wrapper. This is a **no-window** write: a crash leaves all of the rows
and their advance or none of them, so a rolled-back run of `seq`s is returned and a counter that never moves backwards
never reissues a pruned row's. The invariant checker's `runner:outbox-counter-above-seq` asserts that no retained row
sits above its counter.

## Held-binding completion

`CompleteHeldBindings` (`blizzard/src/blizzard/runner/loop/steps.py`), a step ahead of FILL that runs
`HeldBindingCompletion` (`blizzard/src/blizzard/runner/lifecycle/held_binding_completion.py`), gives each held
`env_bindings` row lacking them its workspace and its chunk's project. One probe finds the incomplete held rows, and
with none nothing else runs. Every completion is one update over the rows in a single transaction, and each column it
sets is guarded by `COALESCE`, so it fills only an empty column. This is a **no-window** write: a crash leaves each row
either completed or still incomplete, and the next tick completes it. A row the hub cannot answer yet, or whose
`workdir` matches no listed workspace, keeps its gap and its lease, so it still counts against bindings: an unknown
project against every binding on its workspace, an unknown workspace against every binding of the runner.

## The store reset

`blizzard runner store reset` (`blizzard/src/blizzard/runner/cli/store.py`) runs while the daemon is down, refused while
anything answers on the runtime's socket. It moves the store aside through `set_aside_sqlite`
(`blizzard/src/blizzard/runner/runtime.py`) and never deletes. It first checkpoints the write-ahead log into the
database (`PRAGMA wal_checkpoint(TRUNCATE)`), so the database holds the whole store. Then it renames the database
(`data/host.db` by default) and each present `-wal`, `-shm` and `-journal` sibling to the same `<name>.<UTC stamp>`
name, refusing up front when any target is taken. Last, `Runtime.reset_store` migrates a fresh store to head under the
old name.

This is a **no-window** write. Each rename is atomic, and after the checkpoint the database moves whole in its one
rename, so a crash between renames leaves a sibling behind that holds nothing a fresh store at the old name would
replay. A crash before the fresh store is migrated leaves a store the daemon's startup revision guard refuses, naming
the migrate command. Before the database rename, the old store remains under its original name; after it, the old store
is whole under its stamped name. Re-running the reset, or the migrate it names, completes the job.

`store reset --runner <name|id>` resets one runner alone through `Runtime.reset_runner`
(`blizzard/src/blizzard/runner/runtime.py`). It migrates a new archive store under a temporary name beside the host's,
copies the runner's rows into it in one transaction, folds the archive into one file, and renames it to
`<store>.<runner>.<UTC stamp>`. Only then does it delete the runner's rows from the host store, in one transaction that
keeps its outbox counters. This is a **no-window** write. Before the rename no archive name exists; the temporary name
includes the timestamp, so a later run may leave the earlier temporary file behind. After the rename and before the
delete, the archive is complete and the rows are still in place; a run with a new timestamp writes another archive and
deletes them, while one with the same timestamp refuses the existing archive.

## The ingest

`blizzard runner ingest` (`blizzard/src/blizzard/runner/transfer/ingest.py`) moves one runner between stores and host
files that share no transaction, holding this host's lock for the whole run, and the source's when the source is a host
directory; a runner directory that has not graduated takes no lock, so it is held only by probing its `runner.sock`. It
reads the source only through a backup copy, so the source is written by the last step alone. The steps run in this
order:

1. Copy the runner's rows into this host's store in one transaction that also appends its `host_ingests` row — the
   runner, the source, and the source's last `daemon_liveness` stamp — and seals its token under this host's key as its
   `runner_hub_tokens` row, insert-where-absent. The token is the source's row opened under the source's key, or the
   source `.env`'s when the source holds no row.
2. Append the runner's `[[workspace]]`.
3. Append its `[[subscription]]`.
4. Copy the path files under `ingested/<runner-id>/`, keyed by the runner's hub-minted id, and append its `[[runner]]`.
5. Remove its token from the source's `.env`, when it holds one.
6. Delete its rows from the source — its `runner_hub_tokens` row and its hosting with them, in one transaction — only
   from the tables the source's schema has, and move a source left with no runner aside whole. A runner directory that
   has not graduated holds that one runner in a store at the schema it ran, so its store is moved aside whole, unedited.

Each edit from 2 to 5 is skipped when the file already holds it, so a re-run completes whatever an interrupted run left.
The re-run is keyed on the record, not on the files: a runner whose identity row this host holds, with a newest
`host_ingests` row from the same source and an unchanged source stamp, skips step 1. A source that no longer holds the
runner gets only its move-aside. A moved stamp refuses, naming both stores, since the source ran after the copy. Two
windows are **real windows**, each an armed crash point. `ingest.after-copy.before-config` falls after step 1, with the
rows in both stores and no configuration here yet. `ingest.after-config.before-removal` falls after step 5, with the
token sealed here, and the rows, the source's token row among them, still in the source. Removing the source `.env`
token does not remove its sealed token row, so the source may still be able to run the runner. A source host serving
other runners can also move its host-wide stamp, and the re-run then refuses; the recovery is `store reset --runner`
here, then a fresh ingest.

## The seed's token import

Each host start and offline `tick` seeds its runners through the `HostedRunnerSeeder`
(`blizzard/src/blizzard/runner/host_seeding.py`) it resolves from its own root, after the store write guard: a host
start from its hosted root, an offline `tick` from its host of one. For each kept runner with an id, `import_hub_token`
(`blizzard/src/blizzard/runner/hub/token_seed.py`) seals the token its deprecated sources hold — `BZ_HUB_TOKEN_<NAME>`,
`[hub_tokens]`, then `.env` — at revision 1 in one transaction, insert-where-absent, so it never overwrites a row, one
that does not open included. Then the runner's settings are seeded and it is projected over its stored token. Two
windows are **real windows**, each an armed crash point. `seed.after-token.before-settings` falls after a runner's row
is written and before its settings seed. `seed.after-runner.before-next-runner` falls after one runner is seeded whole
and before the next one's import. A `kill -9` at either leaves each runner with its row or none, never a half row, and
the next start completes the import: an imported runner keeps its row, and the deprecated source still holds the token
of one not yet imported. A token row derives no cross-fact invariant, so it owes the invariant checker no assertion.

Before that import, `HostFileRunners.host` (`blizzard/src/blizzard/runner/host_file_runners.py`) hosts every identified
`[[runner]]` of the file that the store does not yet host — its hosted row and `added` fact — in one transaction, under
the `seed` door, so a `kill -9` leaves every file runner hosted or none, and the next start writes the same transaction
again. A `[[runner]]` naming a retired runner is not hosted again: the seed warns of it and skips it. It is a
**no-window** write.

## The add-then-write-token window

`runner init` joins a runner that holds no token, or one holding a token its hub does not know under `--allow-readd`.
`RunnerBootstrap.join` (`blizzard/src/blizzard/runner/hub/bootstrap.py`) adds the runner at the hub, which commits the
new registration and its token hash before answering. It then writes the token the hub returns to the runtime dir's
`.env`, the seed's import source, through `HubTokenFile.write`
(`blizzard/src/blizzard/runner/hub/internal/token_file.py`). The token write itself is atomic, a fsynced temp file
renamed over the original, so the file holds the old token or the new one, never half of either.

A store belongs to the runner that wrote it, so a runner added in place of another never inherits its store. Under
`--allow-readd` with a token the hub does not know, `join` sets the store aside through `IRunnerStoreAside.set_aside`
before adding the runner, never after; that is the store reset's own move, described above. The same applies to a runner
holding no token over a store whose identity row names a runner: init stops and names that runner, unless
`--allow-readd` is given, which sets the store aside first. A crash between the set-aside and the add leaves the unknown
token, or no token, over a fresh store, and re-running init adds the runner afresh. The other order could leave a token
the hub knows over a store naming another runner, which the identity check refuses until the store is reset.

The window between the add and the write is a **real window**, and its loss is **accepted** and named. A `kill -9` or a
failed write inside it leaves the hub holding a runner as never connected, under a token nobody holds, while `.env`
keeps what it had. A failed write exits naming `blizzard hub runner retire <id> --hub-url <hub>`; after a crash the same
runner shows as never connected in `hub runner list`, and retiring it by its id is the recovery either way. The loss is
one inert registry row: it holds no route and claims nothing, and re-running init adds the runner afresh over the
already fresh store. No crash point stands in for it.

## The hosted-runner add

`HostedRunnerService.add` (`blizzard/src/blizzard/runner/hosting/service.py`) judges the runner's name, projects and
settings before the hub is asked, then readies the host's sealing key, so a key that cannot seal refuses the add with
nothing minted, then mints the runner at the hub under the host's token, then writes its identity, first settings
revision, hosted row, `added` fact and sealed token in one admission transaction
(`blizzard/src/blizzard/runner/store/internal/runner_admission_store.py`); a running host starts it at its next tick.
Two armed crash points bracket the rows. `hostrunner.add.after-mint.before-rows` falls after the hub's mint and before
the transaction. `hostrunner.add.after-rows.before-start` falls after it commits and before the host starts the runner:
a `kill -9` there leaves the runner hosted, and the next boot or tick starts it.

The window between the mint and the rows is a **real window**, and its loss is **accepted** and named. The hub mints the
runner's id, so the mint and the rows cannot share a transaction. A `kill -9` inside it leaves the hub holding a runner
as never connected and the host holding no row and no token for it. The runner is inert: nothing connects as it, it
holds no route and claims nothing. Recovery is to retire it at the hub with `blizzard hub runner retire <id>` and add it
again.

## The hosted-runner retirement

`HostedRunnerService.retire` asks the hub to retire the runner, with `force` when given, then appends the `retired`
fact; the running host drains the runner at its next reconcile and deletes its sealed token. Two armed crash points
bracket the fact. `hostrunner.retire.after-hub.before-fact` falls after the hub's retire and before the fact: a
`kill -9` there leaves the runner retired at the hub and active in the store, and the next `retire` finishes, since the
hub's retire of a retired runner is idempotent, as does the registration step's `RetiredRunnerWatch` once the hub
refuses the runner's token as retired. `hostrunner.retire.after-fact.before-drain` falls after the fact commits and
before the drain: the restart never starts a retired runner, and the next reconcile deletes a retired runner's leftover
token, idempotently.

## Runner settings and launch metadata

Runner settings writes commit their entries, revision compare-and-set and change history in one transaction through
`blizzard/src/blizzard/runner/store/internal/settings_store.py`, and the host's through
`blizzard/src/blizzard/runner/store/internal/host_settings_store.py`, serialized on its single `host_settings` row; seed
writes use the same atomic record machinery. A crash commits the whole change or none, and a repeated seed does not
overwrite a stored entry or unset. These are **no-window** writes, not an armed crash proof. Fresh launches put the host
and runner settings revisions and transcript root in the `record_provisional_spawn` transaction with the provisional
process and spawn row; `record_identified_spawn` later fills its session identity. Resumes put them in the
`record_spawn` transaction with the identified spawn row. Both writers live in
`blizzard/src/blizzard/runner/store/internal/lease_liveness_store.py`; their arguments permit null metadata. Old spawn
rows may lack those fields and use the existing fallback. Identity is retained while settings or settings-change history
remain; the per-runner reset above copies the identity and scoped settings/history into the archive before removing live
rows.

## The host's workspace and subscription records

Each write of a workspace or subscription record — create, edit, retire, enable or seed — commits in one transaction
through `_HostRecordStore.apply` (`blizzard/src/blizzard/runner/store/internal/host_record_store.py`): the
`host_workspaces` or `host_subscriptions` row at its new revision under a compare-and-set on the revision it was decided
against, its `host_workspace_facts` or `host_subscription_facts` lifecycle fact when it retires or enables, and its
`host_setting_changes` row. A crash commits the whole write or none of it. These are **no-window** writes.

The start's seed of the host file's `[[workspace]]` and `[[subscription]]` tables (`HostRecordSeed`,
`blizzard/src/blizzard/runner/host_record_seed.py`) writes one such transaction per table, under the store guard and
before any runner is built. Its parts are independently harmless, so it too is **no-window**. A crash between two tables
leaves some records seeded and the rest absent. The next start seeds only the ones still absent, since a seed skips any
key the store holds, retired or not. No derived cross-fact invariant is introduced: a record's state is its newest fact,
read with the row. So no invariant-checker assertion is owed.
