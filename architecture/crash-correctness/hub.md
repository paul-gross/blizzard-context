# Crash-correctness exemptions — hub writes (`bzh:crash-exemptions-hub`)

This register records, for each of the hub's own durable writes outside the transcript lane, which of the two grounds
[`../crash-correctness.md`](../crash-correctness.md) admits — no window at all, or a real window whose whole loss is
accepted and named — exempts it from `bzh:crash-point-registry`, and what stands in for a sweep point instead. That file
owns the registry, the invariant checker, and the obligation to record a decision here; a hub write inside the
transcript lane is recorded in [`./transcripts.md`](./transcripts.md) instead.

## A transition's judgement reason

`ChunkMovementStore.record_transition` (`blizzard/src/winter_fleet/hub/store/internal/chunk_movement_store.py`) writes
an optional reason on the transition row in the same transaction as the transition and its artifacts. No window: a crash
before commit leaves none of that write durable; after commit the reason, when supplied, is durable with the transition.
The reason adds no separate write or crash point.

## Promote or demote, then stamp the position

`PromoteService.promote` (`blizzard/src/winter_fleet/hub/domain/operations/promote.py`) calls
`ChunkQueueStore.record_promote_with_position` (`blizzard/src/winter_fleet/hub/store/internal/chunk_queue_store.py`),
which inserts the `chunk_promoted.promoted_at` fact and an explicit `queue_positions` fact — the queue head, tail, or
the slot after a named anchor — in the one unit the promote opens, beside any renormalization its landing needs
(`insert_promote_rows`, `blizzard/src/winter_fleet/hub/store/internal/chunk_rows.py`). `DemoteService.demote`
(`blizzard/src/winter_fleet/hub/domain/operations/demote.py`) is the same shape through `record_demote_with_position`
and `insert_demote_rows`: the `chunk_demoted.demoted_at` fact and an explicit backlog position. No window: a crash ahead
of either unit's commit loses every fact it wrote together, and a retry derives its landing from a fresh read;
intervening queue changes can give it a different position. `queue_positions` is shared by both lists and newest-wins,
so a demote that landed its fact without its position would leave the chunk ranked by its stale ready-queue position.

`QueueRanking.effective_position`'s (`blizzard/src/winter_fleet/hub/domain/operations/queue.py`) fallback — an
un-positioned chunk sorts by its latest promotion timestamp if currently promoted, or its mint timestamp otherwise —
applies when no explicit position exists. Explicit positions can themselves be based on timestamp-valued fallbacks. This
handles a chunk with no position, not a crash inside this one transaction.

## The close-intent drain sweep

`CloseDrainSweep.sweep()` delegates to `CloseIntentDrainer.drain()`
(`blizzard/src/winter_fleet/hub/domain/work_items/closure.py`) to retire pending `close_intents` rows a landing or
completion transaction enqueued. Its two windows are both registered: `close.after-enqueue.before-drain` (the landing
record call has returned inside the effect writer; a new landing can have enqueued intents before their drain) and
`close.after-close.before-record` (a close attempt returned; the outcome-and-retirement write has not landed yet), swept
by one dedicated scenario driving the built-in `hub` work source and a mock forge (`tests/crash/test_kill9_sweep.py`).

`enqueue_close_intents` (`blizzard/src/winter_fleet/hub/store/internal/chunk_rows.py`) is called from multiple stores
and rides each caller's transaction, so none has a window of its own — each leaves its intents or terminal no-closer
skip facts durable together with the triggering fact. The callers are:

- a landing-marker artifact write, in whichever store records it;
- the `delivery_repo_landed` write, on the hub node's landing step and in a hub action's landing record;
- an admitted transition to the reserved `done` terminal, on the same tenant-scoped locked transaction as its intents;
- the `delivery_landed` write and the `finalize_delivery` terminal transition — seam methods no live path calls;
- an operator's hand-completion.

The span open past any of them is the window between that commit and the intents' drain. The point
`close.after-enqueue.before-drain` is reached inside `write_effect` after `_record_landing` returns, including a replay
or refusal, and before the effect writer returns; it can exercise that window for a new landing, but an independent
sweep may already have drained its intents. It is not reached separately for every enqueuing caller.

A terminal transition and its intents commit or roll back together, whether the transition comes from a hub node or a
later graph node. A no-code marker alone and a nonterminal transition without a landing-marker artifact enqueue nothing.
Retried enqueues deduplicate, and ephemeral chunks and already-terminal refs remain excluded.

Within one intent's own attempt, past `close.after-close.before-record`, one transaction — `record_work_item_closure` —
writes the outcome fact and, for a `closed`/`gone`/`skipped` outcome, retires the intent together; a second, separate
write follows for the outcome's dedupe-gated `event_log` row. Folding the outcome and the retirement into one
transaction is what keeps a second dangerous window closed here: written separately, a crash between them could leave
the intent transiently pending against an already-terminal ref, the exact shape
`hub:no-pending-intent-against-terminal-ref` flags — and the armed crash point is checked for invariants immediately
after the kill, before any recovery pass runs, so that shape would be a guaranteed trip, not a rare race. A crash before
the folded transaction commits loses nothing (the closer's own contract is idempotent, so the next pass's re-attempt is
a clean no-op — the GitHub closer's trace comment is deduped by a hidden per-chunk marker read before posting, so a
re-attempt after a posted comment, a failed close, or a crash here never double-posts); a crash after it, before the
event write, loses only the informational, append-only event, never the fact or the retirement.

The sweep's per-intent backoff (`close_intent_attempts`) opens no window of its own. A `failed` outcome's attempt row
rides `record_work_item_closure`'s own transaction above. The first failed outcome fact and its attempt commit together;
later failures append attempts even when the outcome fact is deduplicated. A due intent with no bound closer records a
terminal `skipped` outcome and retires in one transaction; a crash before commit leaves the intent pending for another
pass. A `deferred` attempt (the forge's rate budget turned the close away, so the row carries the `resume_at` the intent
waits for) is the same shape: `record_close_attempt_deferred` is its own single-statement transaction, with no outcome
fact, no retirement and no event beside it, so a crash before it commits loses nothing durable — the next pass
re-attempts the intent, and the budget turns it away again until its reset. Either way the ledger is append-only
(`bzh:facts-not-status`): a crash mid-sweep leaves some intents' backoff clocks ticked and others not, and the next pass
reads each one's own history fresh.

Per-ref close-once is `record_work_item_closure`'s own store-level uniqueness constraint on
`(chunk_id, source, ref, outcome)`, mirroring `record_hub_artifact`'s own idempotent-bool contract; retirement rides the
same transaction, so it carries no separate once-only claim of its own. `hub:no-double-terminal-closure` and
`hub:no-pending-intent-against-terminal-ref` are both legal-history invariants, not accepted false positives: the first
catches a broken idempotency guard letting a ref carry multiple terminal outcomes, the second a stuck retirement past
the point the folded transaction ever leaves one standing alone.

## A hub action pass's effect writes

`ActionPassDriver.drive` (`blizzard/src/winter_fleet/hub/delivery/action_pass.py`) sends each effect a pass records off
the action loop to the turn's task, one at a time, and releases its result back to the action after the writer returns.
Three points name the spans around the write:

| Point                              | Window                                                                                                                                          |
| ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `action.after-effect.before-write` | The action has submitted an effect; its writer has not run                                                                                      |
| `action.after-write.before-resume` | The effect writer has returned; the action has not resumed                                                                                      |
| `close.after-enqueue.before-drain` | `_record_landing` has returned inside the `LandingRecord` writer, including on replay or refusal; an independent sweep may have drained intents |

The action points surround every submitted effect, whether or not it follows a forge write; the writer can also return
`INVALID` or `FENCED` without a durable success. For an admitted effect, a crash loses only the pass in flight: the next
pass reads the forge and the node's markers and converges, re-taking an unwritten effect and counting a written one
past. The kill-9 sweep (`tests/crash/test_kill9_sweep.py`) reaches the `action.` family through `test.sequence` and
through a two-repository `land` against the mock forge. Every landing record reaches `close.after-enqueue.before-drain`,
so the sweep opens the window between `land`'s two repositories there: killed with the first landing durable and the
second repository not yet merged, the restarted hub lands the second without merging the first twice.

Landing recovery re-reads forge state and durable markers; a candidate is proven before reuse and cleanup follows a
durable landing record. The external rebase update has its own registered window, `rebase.after-update.before-record`,
after the forge accepts the update and before recovery polls. A durable rewrite intent precedes the mutation; a later
pass re-reads the PR and proves its immutable head against that intent before checking or landing it. The PR identity
locates even a deleted branch but is not proof. The dedicated kill-9 scenario exercises this boundary; an unprovable or
raced head is not authorized by the mutation response.

## The trace export sweep

`TraceExportSweep.sweep` (`blizzard/src/winter_fleet/hub/domain/observability/tracing/sweep.py`) tells closed node steps
to the configured exporter, then appends a `trace_cursor` row recording how far it told. Its one dangerous window is
registered: `trace.after-export.before-cursor` (the exporter accepted the batch; the cursor row that records it is not
yet appended), swept by one dedicated scenario against an in-test OTLP sink (`tests/crash/test_kill9_sweep.py`). A crash
there leaves the cursor unmoved. Ordinarily the next pass re-reads and re-sends the same steps under the same span ids:
delivery replays within the retained window, and a backend can deduplicate on span id. After a restart, however,
`first_pass_jump` moves a cursor older than `max_lag_seconds` to now before reading the window; the skipped window is
not automatically re-sent. A later pass can likewise jump to the lag boundary when its oldest unsent step exceeds the
cap. An operator must replay the skipped window to tell it; that replay can duplicate spans already accepted before the
crash. A crash before the exporter accepts loses nothing durable.

Its other writes are exempt:

- **Event-log rows.** The `trace-export-failed`, `trace-export-recovered`, and `trace-window-skipped` rows are
  informational, append-only, and each a single-statement write. A crash before one commits can permanently lose that
  note: the outage latch is restored from committed failure and recovery rows, not from the lost observation. In
  particular, a healthy restart after a lost first failure row has no failure latch to recover and records neither row.
  A lost recovery leaves a committed failure latched; a later successful export can record recovery, but a pass with
  nothing to export does not. A skip row follows the cursor jump: a crash after the jump commits but before the skip row
  commits leaves the cursor advanced and can permanently lose the note.
- **Jump rows.** A cursor jump — on enable after a gap or at the lag cap — is one cursor-row append, followed by a skip
  event when the skipped window contains unsent steps. A crash before the cursor append commits leaves the cursor where
  it was, and the next pass derives its jump from a fresh read and time; the destination can differ.
- **Idle-advance rows.** A pass that read closing facts but told nothing appends one cursor row moving past the newest
  instant it read, or to the frontier. It is a single-statement write with no partner. A crash before it commits leaves
  the cursor where it was, and the next pass reads facts and time afresh, potentially deriving a different row.

The sweep owes no probe or floor under `bzh:probe-gated-pass`: each pass selects closed steps past its own cursor — the
rows it has not yet told — rather than rescanning a corpus to find changes. It hydrates whole-chunk facts for
closing-fact candidate chunks before selecting the steps and finished chunks to tell.

## The forge-status annotation sweep

`AnnotationReconciler.sweep` (`blizzard/src/winter_fleet/hub/domain/observability/forge_status.py`) writes forge labels
and keeps a durable memory of the sources it annotates. It has no registered crash point: replay closes the windows
between effects and memory writes, subject to the unavailable-clearer loss below.

- **Label writes on an annotating source** have no hub record. The forge's own markers are the record, and every full
  pass re-reads them, so a crash between two writes leaves a gap the next full pass closes.
- **A departure with a clearer** is forgotten after a successful clear. A failed build, marker read, or clear leaves it
  remembered for retry. A crash after clearing but before forgetting likewise leaves it remembered; the next pass
  re-reads its markers and clears any remainder before forgetting it, if a clearer is still available.
- **A departure without a clearer** is logged and forgotten even if labels remain. Those labels can remain orphaned:
  later passes do not retry the clear once the source is forgotten. This loss is accepted independently of a crash.
- **An entrant is remembered before its first label write.** A crash after the entry write leaves the source remembered
  before this pass writes labels. The source can still have orphaned labels from an earlier departure without a clearer.

Each tenant's probe and last-pass instant live in memory only. A restart runs a full pass, so no durable probe state is
owed under `bzh:probe-gated-pass`'s floor.

## The egress export sweep

`EgressSweep.sweep` (`blizzard/src/winter_fleet/hub/domain/observability/egress/sweep.py`) writes closed steps, usage,
and the events dataset's derivations and drops as immutable files, commits a manifest naming them, then appends an
`egress_cursor` row recording how far it wrote. Its two dangerous windows are registered, both swept by one dedicated
scenario against a real temporary directory (`tests/crash/test_kill9_sweep.py`):

- `egress.after-write.before-commit`: the pass's files are placed; the manifest that lists them is not.
- `egress.after-commit.before-cursor`: the files and the manifest are placed; the cursor row that records them is not.

A crash at either leaves the cursor unmoved, so the next pass reads again from that cursor and writes to new file names
— delivery is at-least-once, and a reader keeps the copy with the latest `exported_at`. The next pass takes a fresh
snapshot and a later time boundary, so intervening facts can change the rows it writes. The killed pass's files are
never opened or replaced again; a loader that reads only files a manifest names never sees the first pass's unlisted
files. With fixed input, the scenario asserts the re-written rows equal the killed pass's rows apart from `exported_at`,
that empty cursor rows name no files, and that populated cursor rows name existing data files and a manifest that agree.

A pass whose cursor append loses to a concurrent cursor move likewise leaves its committed files and manifest intact;
the next pass reads the authoritative cursor and replays from there. The cursor transaction's predecessor check and
append order are owned by [`../system-shape/exclusive-writes.md`](../system-shape/exclusive-writes.md)
`bzh:store-exclusive-write`.

The events dataset keeps the no-probe claim: it reads derivation markers and drops past its cursor through their
time-leading indexes, never a corpus it would rescan to find nothing changed.

Its other writes are exempt:

- **Event-log rows.** The `egress-write-failed`, `egress-write-recovered`, and `egress-config-rejected` rows are
  informational, append-only, and each a single-statement write. A crash before one commits can permanently lose that
  note: the outage latch is restored from committed failure and recovery rows, not from the lost observation. In
  particular, a healthy restart after a lost first failure row has no failure latch to recover and records neither row.
  A lost recovery leaves a committed failure latched; a later pass that writes data can record recovery, but an idle
  pass does not. A rejection is recorded on a later start only if the configuration is still rejected then.
- **Operator reset.** `EgressReset` appends one cursor row and captures its predecessor atomically, then computes the
  reported window and records its `egress-cursor-reset` event after commit. A crash between the two writes keeps the
  move and loses only the informational event row; the cursor is a fact, and `status` shows it.
- **Anchor and idle rows.** The first pass's anchor row, and an advance that wrote no rows, are each one cursor-row
  append with no partner write. A crash before one commits leaves the cursor where it was. The next pass derives a new
  anchor at its own `now - settle` for each still-unanchored dataset, or re-derives an idle advance from a fresh read.
  The later anchor can pass over facts that arrived between the uncommitted anchor and the new boundary; those facts are
  not exported by the ordinary cursor-based pass.
- **Schema widening.** When the current schema widens a dataset's existing `_schema/` document with nullable columns,
  `DirectoryEgressWriter` (`blizzard/src/winter_fleet/hub/egress/internal/files.py`) swaps the document whole for the
  wider one in one atomic `os.replace`, with no partner write. A crash before the swap leaves the narrower document,
  which the next pass that writes the dataset swaps again.

The sweep owes no probe or floor under `bzh:probe-gated-pass`: each pass selects closed steps and usage past its own
cursors — the rows it has not yet written — rather than rescanning a corpus to find changes. It also hydrates
whole-chunk facts for selected and late chunks.

## A turn on a flow

`FlowDriver.tick` (`blizzard/src/winter_fleet/hub/delivery/flow_driver.py`) submits each chunk standing at a hub node
while `delivering` to its flows and starts the turns its submissions may take; the turn's task
(`blizzard/src/winter_fleet/hub/delivery/flow_turn.py`) runs the pass and ends the turn in the transaction that routes
its answer. A verdict's transition — or, on a cross-graph choice, the migration it records, with any gate it opens — and
its turn's end are one transaction. An admitted landing's `merged/<repo>` marker, `delivery_repo_landed` row and close
intents share another transaction; when the submission holds a flow for the repository, its `landed` fact and
`flow-landed` event row join it. Otherwise the landing is recorded on the chunk alone. Neither transaction opens a
window. The windows that remain are the `flow.` family:

| Point                               | Durable                                     | Not yet                                                 | Recovered by                                                                         |
| ----------------------------------- | ------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| `flow.after-submit.before-turn`     | The submission, its flow rows, `submitted`  | Any turn                                                | The next tick takes the turn; the reconcile never submits it twice                   |
| `flow.after-turn-start.before-pass` | The turn and its `turn-started` facts       | The pass                                                | Boot recovery ends the turn `interrupted`; the next turn takes a fresh pass          |
| `flow.after-poll.before-turn-end`   | The turn and its `turn-started` facts       | The poll row and the turn's end, one transaction        | Boot recovery ends the turn `interrupted`; the next turn polls afresh                |
| `flow.boot.after-interrupt`         | One tenant's open turns ended `interrupted` | That tenant's reconciliation, later tenants, the driver | The next boot reconciles and ends remaining turns; already-ended turns write nothing |

The windows inside a pass stay the `action.` family's above, with the turn's task as the writer. The full kill-9 sweep
(`tests/crash/test_kill9_sweep.py`) arms each `flow.` point and asserts the restarted hub reaches `done`, leaves no open
turns, and records the two expected sequence artifacts.

An empty-check observation is a marker effect written by the turn's `write_effect` through `record_hub_artifact` during
the pass, before the pending answer and turn end, not in their transaction. The sink waits for the marker to be durable;
a crash after that write replays against the node and epoch's existing marker and retains its first observation time. A
crash before the write leaves no observation and the next pass reads the forge again. The marker's shape is owned by
[delivery markers](../../standards/hub-nodes/delivery-markers.md).

The marker superseding such an observation is the same kind of effect, written during the pass whose read found checks,
and takes the accepted-loss ground. A crash between that read and the write loses the supersession; the next pass that
reads checks writes it again. If none does before the poll deadline, as when the forge is silent at the final build, the
timeout escalates `missing-checks` although checks had appeared. Nothing lands and no durable fact is contradicted: the
escalation names the revision, so an operator reads its checks on the forge and requeues the chunk.

The `delivery-findings` a landing visit's action could not write — a silent forge at the final build, an overrun final
pass, a build or pass that raised, a refused visit — are written by `HubNodeRouter`
(`blizzard/src/winter_fleet/hub/delivery/hub_node.py`) in the transaction that routes the bounce and ends the turn, or,
for a visit refused at submit, the one that routes its failure choice. No window: a crash before commit leaves neither
the findings nor the routing durable, so a re-run turn routes from the same state and writes them then. A hub artifact
keeps its first write per epoch, so findings a pass already wrote stand.

## The boot recovery of open turns

The hub daemon's startup attempts `FlowDriver.recover_turns` once in each open tenant before serving and before the
driver's first tick. A tenant's failure is logged and does not prevent startup; later ticks can end unanswered turns.
Every turn with no end belongs to the process that ran it, which crashed or shut down, since one hub process serves the
store ([`../system-shape/exclusive-writes.md`](../system-shape/exclusive-writes.md) §What stays single-process). It ends
each one `interrupted`, with a `turn-ended` fact on each flow it held, a `turn-interrupted` event, and any withdrawal a
lever deferred to it, then reconciles the tenant's lines in full. A submission still current keeps its place, and its
next turn takes a fresh pass that skips whatever its markers say is done.

Its one window is `flow.boot.after-interrupt`, after interrupting one tenant's turns and before reconciling that same
tenant. Both steps are idempotent, so a boot that dies midway is finished by the next. Composition never calls it, so a
CLI or test build over shared stores cannot end a live daemon's turn.

## Tenant creation, one identity unit of work

`TenantAdministration.create` (`blizzard/src/winter_fleet/hub/domain/tenancy/administration.py`) writes a tenant's
`tenants` row, its packaged graphs, its `hub` work-ref sequence, its default project, its `standard` urgency with its
position, the tenant's settings naming `standard` as the default urgency and `default` as the default graph, and, when
one is named, its first admin's membership, inside one identity unit of work
(`blizzard/src/winter_fleet/hub/auth/identity_transaction.py`). The tenant's writes join the unit's own connection
through `ScopedConnections.founding` (`blizzard/src/winter_fleet/hub/store/scoped.py`), which opens by inserting the
scope's `tenants` row where every other scoped write locks it, so each later write in the unit locks the row just
inserted. No window: a crash ahead of the commit loses the tenant and everything minted into it together, and the
in-memory open-tenant set is refreshed only after the commit.

## Mark icons: graph mint, report, and upload

A mark's icon is a row of one content-addressed table keyed by tenant and digest, and a host, a runner, a graph, and a
graph node each carry only the digest. Inserting a digest already held is a no-op, and only a tenant's drain removes an
icon. A drain may remove an icon ahead of an owner naming it, but the tenant is closed by then, so the checker, which
judges open tenants alone, never sees the gap. Every write that makes an owner name a digest takes the no-window ground:

- **Graph mint.** `GraphMintService` and `DefaultGraphService`
  (`blizzard/src/winter_fleet/hub/domain/graph/authoring.py`) write a definition's icons and its graph and node rows in
  one unit. A crash before commit loses the icons and the graph together.
- **Report.** A host report or a runner registration names a digest on its owner only when the icon is already held, in
  the write that records the report. Naming one the hub lacks writes no mark: the reply asks for the icon, and that ask
  is not durable. A crash before the upload leaves the owner's earlier mark standing, and the next report asks again.
- **Upload.** The uploaded icon and the uploader's mark commit in one unit, and the change is published after it. A
  crash before commit loses both, and the next report asks again; a crash after it loses only the live announcement, and
  any later read shows the mark.

None earns a `bzh:crash-point-registry` entry. Together they do introduce a derived cross-fact invariant: no owner names
a digest its tenant's icon table lacks. SQLite runs with foreign keys off, so the engine does not hold it on every
store, and it earns a `bzh:invariant-checker` assertion over all four owners
(`blizzard/src/winter_fleet/hub/store/internal/invariants.py`). An urgency keeps its icon on its own row and is outside
both the table and the assertion.

## Hub-wide settings: seed entries, edit, and apply

Hub-wide settings are a singleton separate from tenant settings (`bzh:configured-record`,
[`../system-shape/configuration.md`](../system-shape/configuration.md)). `HubSettingsStore` in
`blizzard/src/winter_fleet/hub/store/internal/hub_settings_store.py` commits each changed write with its revision and
`hub_setting_changes` audit row. Seed entries, edits, and declarative apply take the no-window ground:

- **Seed entries.** Each stated file key is seeded in its own transaction, with its revision and audit row. A crash
  loses that key's whole write or commits it whole; the next boot seeds any missing keys without overwriting existing
  entries. The seed as a whole can therefore be partially complete.
- **Edit.** A settings edit and its change row share one transaction, including the revision compare-and-set. A crash
  before commit leaves neither the edit nor its change durable.
- **Apply.** A hub settings document apply writes its changes in one transaction; a dry run rolls it back. A crash
  before commit loses all of that apply's writes together.

None has a partial-commit window to arm, so these writes add no crash point. The transaction boundary is the exemption,
not a claim that a kill-9 sweep exercises it.

## Invitation acceptance, one identity unit of work

`AuthService.accept_invitation` (`blizzard/src/winter_fleet/hub/auth/service.py`) resolves or creates the person, grants
the invitation's role unless they already hold a membership in its tenant, records the invitation accepted, and mints
their session, all in one identity unit of work; the tenant-owned invitation fact joins it through
`IdentityWrites.tenant_connections`. No window: a crash ahead of the commit leaves the invitation live and nothing of
the sign-in written, and a retried sign-in accepts it afresh. The claim of a configured superuser that follows is a unit
of work of its own, opened after this one commits: a crash between them leaves the target unclaimed, and the person's
next sign-in claims it.

## Tenant deletion: close, drain, complete

Deleting a tenant (`blizzard/src/winter_fleet/hub/domain/tenancy/teardown.py`) runs three phases, each committing on its
own: the close records the tenant's deletion fact, the drain removes the tenant's rows a bounded batch per transaction,
and the completion removes the `tenants` row and the tenant's memberships and stamps `deleted_at`. The deletion fact is
the resume marker: while it stands without `deleted_at`, the `tenant_teardown` sweep carries the drain on from wherever
the tables stand, so a crash in any of the three windows is finished after restart — after the close and before any
drain (`teardown.after-close.before-drain`), between two batches (`teardown.after-batch.before-next`), and after the
drain and before the completion (`teardown.after-drain.before-complete`). A batch and its addition to the fact's
`rows_removed` commit together, and every batch walks the tables from the top, so a re-walk neither redoes a committed
batch nor counts a row twice. The `tenant-closed` and `tenant-deleted` hub events are recorded after their phase
commits, so a crash between a phase and its event loses only that event row. The close's in-memory effects need no
recovery: a restarted hub opens only the tenants with no deletion fact.

## The item-creation chunk mint

`POST /api/work-sources/hub/items` writes the item's `work_items` row and its resting `not_ready` chunk's rows —
`chunks` plus `chunk_work_refs` — together. `WorkItemEditService.create`
(`blizzard/src/winter_fleet/hub/domain/work_items/editing.py`) opens one tenant unit of work that locks the chunk's
`WORK_REF` keys, and `mint_item` writes the item through the work-item repository, then the chunk through the chunk
record repository's own `mint`, both joining that unit ([`../repository-access.md`](../repository-access.md)
`bzh:unit-of-work`).

One narrower window is named and accepted here: `WorkItemEditService.create` allocates the item's `ref` through
`WorkItemStore.allocate_ref` before that unit opens, under the allocator's own already-accepted gap-tolerant contract,
so a crash in between burns that one `ref`, never reused — the same price a bare `allocate_ref` call already pays with
no chunk attached.

The pairing owes the checker nothing because it is a single-transaction insert, not a derived cross-fact invariant to
recompute.

## The routine-run mint

`POST /api/routines/{routine_id}/run` writes the run item's `work_items` row, its resting chunk's rows — `chunks` plus
one `chunk_work_refs` row per work ref — and the run's own identity row (`work_item_runs`), together: four tables owned
across three repositories. `RunService.run` opens one tenant unit of work that locks the chunk's `WORK_REF` key, and
`mint_run` (`blizzard/src/winter_fleet/hub/domain/garden/run_mint.py`) writes the item and chunk through `mint_item`,
then the run identity through the run-context repository's own `record`, each repository joining that unit — the same
domain composition §The item-creation chunk mint takes, with all four tables in one transaction. `work_item_runs` is
what garden delivery's own read (`blizzard/src/winter_fleet/hub/domain/garden/run_context.py`) resolves a chunk's run
identity through; landing it outside this transaction would reopen exactly the window this section exists to close.

The chunk is written with no promote fact and no queue position: it rests `not_ready` until the standalone promote.

One narrower window is named and accepted here. `RunService.run`
(`blizzard/src/winter_fleet/hub/domain/garden/runs/run.py`) allocates the run's `ref` through
`WorkItemStore.allocate_ref` before this unit opens, identical in shape to §The item-creation chunk mint's own: under
the allocator's own already-accepted gap-tolerant contract, a crash in between burns that one `ref`, never reused. The
run's effective scope carries no write of its own to window: the API edge resolves it to an already-existing,
already-related `Scope` — a read, refusing rather than minting one — before `RunService.run` is ever called, so the
domain layer opens no second write ahead of the unit.

The composite owes the checker nothing because it is a single-transaction insert, not a derived cross-fact invariant to
recompute.

## The cadence mint

The cadence sweep mints a due errand's run through `CadenceMint.mint`
(`blizzard/src/winter_fleet/hub/domain/cadence/mint.py`), a domain unit of work over `IHubTransactions.begin()`. It
writes the same four tables §The routine-run mint writes, through the same `mint_run`, here joining the cadence unit's
locked transaction, and the run's identity row carries the errand's mark in that same write. For a promoting chore the
unit also writes the promote fact and the chunk's ready-list position, landed at the tail through the queue's own
landing, so a run minted promoted is never seen resting `not_ready`. Every write commits or none does: the same
single-transaction exemption §The routine-run mint takes, and the composite owes the checker nothing for the same
reason.

The one window is the routine-run mint's own: the run's `ref` is allocated through `prepare_mint` before the transaction
opens, so a crash between them burns that one `ref`, never reused. A mint that loses its re-read inside the transaction,
the errand's last run moved since the pass judged it, writes nothing and burns its `ref` the same way. Planning refuses
before anything is allocated. The crash-point registry gains no point. A crash after the commit loses only the board's
push, which the board's next read recovers, and a hub restarted mid-pass judges every errand again on its first pass: a
minted errand's live run keeps it from being due (`bzh:errand-one-live-run`).

## Chunk delete, then hub-item withdrawal

`DeleteService.delete` (`blizzard/src/winter_fleet/hub/domain/operations/delete.py`) records `chunk_deleted`, releases
the chunk's outgoing dependency edges, and withdraws its open `hub:`-source items through their own repositories in one
tenant unit of work. A `forge:`-sourced pointer on the same chunk is left untouched — only `hub:`-source items close.

Both a direct delete and `WorkItemEditService.withdraw`'s cascade use this operation. The scoped tenant opener precedes
the chunk lock, and the fresh guard reads and writes follow on the same transaction (`bzh:store-exclusive-write`,
[`../system-shape/exclusive-writes.md`](../system-shape/exclusive-writes.md)); a claim cannot land during the delete.
The transaction seam and participation contract are owned by [`../repository-access.md`](../repository-access.md)
`bzh:unit-of-work`. There is no partial-write window within this unit to arm; this exemption does not claim a kill-9
test of the transaction.

The dependency key shared with declare, release, and fold guards the edge releases against concurrent rewrites;
[`../system-shape/exclusive-writes.md`](../system-shape/exclusive-writes.md) owns that exclusion. It is a concurrency
guard, not a crash guard.

The pairing owes the checker nothing because it is a single-transaction insert-plus-update(s), not a derived cross-fact
invariant to recompute.

## Garden delivery, marker folded into its own transaction

`GardenDelivery.deliver` (`blizzard/src/winter_fleet/hub/domain/garden/delivery/materialize.py`) writes a garden run's
whole delta in one locked unit: `write_delivery_plan` writes the run's new `findings`, `finding_facts`, `finding_sets`,
`garden_proposals`, and `garden_proposal_findings` rows through their own repositories, then the delivery's own
`garden-delivered` marker artifact row through the delivery repository, every write joining the unit — five candidate
tables and the marker land together or not at all.

Unlike a marker an action records after its effect lands, the marker here is checked for existence and, if absent,
inserted as this same transaction's last statement. That is what makes a replay safe on either side of the commit: a
crash before commit loses the whole write, findings and marker alike, with nothing yet durable for a re-run to collide
with; a crash after commit leaves the marker already present, so the next `garden-deliver` pass
(`bzh:hub-node-step-idempotence`,
[`../../standards/hub-nodes/step-idempotence.md`](../../standards/hub-nodes/step-idempotence.md)) finds it on its own
idempotence check and mints nothing a second time. `GardenDeliveryRecorder.record` selects required artifacts before
that check, so missing artifacts can still refuse a replay. Otherwise the recorder returns `ALREADY_RECORDED`, the
effect writer maps it to `EffectStatus.RECORDED`, and the action returns `Pass(choice="recorded")`.

The window between `deliver`'s commit and the action's resuming is named by `action.after-write.before-resume` in
`bzh:crash-point-registry`. The kill sweep exercises that boundary with another action; garden delivery's marker replay
is covered by component tests. The next turn re-runs the pass, and the in-transaction marker absorbs the re-run.

The write owes the checker nothing because it is a single-transaction, multi-table insert, not a derived cross-fact
invariant to recompute — and, unlike most of this register's writes, whose idempotence marker an action records after
its effect lands, this one's marker is folded into its own transaction, which is what gives its replay idempotence in
the first place.

## Review findings delivery, marker folded into its own transaction

`ReviewFindingsMaterialize.deliver` (`blizzard/src/winter_fleet/hub/domain/garden/review/materialize.py`) mirrors the
garden delivery entry above: `write_review_plan` writes a review round's whole plan — the new `findings` and
`finding_facts` rows the round's `deferred` entries mint — through the finding repository, plus its own
`review-findings-delivered` marker artifact row through the delivery repository, all joining one locked unit. The
idempotence check (`already_delivered`, keyed on `chunk_id` alone, not `(chunk_id, node_id, epoch)`, since a chunk owes
at most one review-findings delivery) reads for the marker before writing, exactly as garden delivery's does, giving the
same before/after-commit replay safety: nothing durable on a pre-commit crash, and the next `record-findings` pass
finding its own marker and minting nothing further on one after.

This entry deviates from the garden precedent on one point: a scope a `deferred` entry names that does not yet exist is
minted inside this same unit through the scope repository (`domain/routines-and-scopes.md`'s own mint-on-name path for
review delivery). Garden delivery validates the scope slug against the run instead of minting a scope. A crash before
the review transaction commits leaves neither the findings, the marker, nor any scope and configuration-change row it
would have minted — the same all-or-nothing shape.

The write owes the checker nothing for the same reason garden delivery's does: a single-transaction, multi-table insert
with its own in-transaction marker, not a derived cross-fact invariant to recompute.

## Garden proposal closure: pass, and accept-with-mint

`GardenProposalClosureStore.record_pass`/`record_accept_decline`
(`blizzard/src/winter_fleet/hub/store/internal/garden_proposal_closure_store.py`) each write one
`garden_proposal_closures` row on the connection of the unit the garden service opens, which declares the proposal's
`GARDEN_PROPOSAL` key and re-reads its closure under it before the domain decides. A crash before commit loses the whole
write, with nothing yet durable for a retried close to collide with; a crash after it leaves the closure already
recorded, and a re-attempted close re-reads it under the key and refuses as already-closed, exactly as a live race
would.

The accept-with-mint path is a second writer of the same table: `GardenProposalClosureService.accept`
(`blizzard/src/winter_fleet/hub/domain/garden/proposals/closure.py`) opens one unit that writes the accepted-and-minted
`garden_proposal_closures` row through the closure repository, then the item's `work_items` row and its resting
`not_ready` chunk's rows through `WorkItemEditService.mint_drafted` — the same composition §The item-creation chunk mint
uses, plus the closure row folded into the same unit. The domain first reads the closure before opening the unit. The
unit declares the proposal's `GARDEN_PROPOSAL` key and conditionally inserts the closure; if it already exists, the
domain re-reads it under the key and refuses, so an already-closed proposal mints nothing. It inherits §The
item-creation chunk mint's one named gap unchanged: `prepare_mint`'s `allocate_ref` still runs in its own transaction
before this one opens, so a crash in between still burns one `ref`, never reused.

`GardenProposalClosureStore` is the one adapter that writes the closure table, for every close path; the
accept-with-mint unit composes its closure write with the item and chunk writes in the domain.

Both write paths owe the checker nothing because each is a single-transaction insert (plus, for accept-with-mint, the
item and chunk inserts), not a derived cross-fact invariant to recompute.

## Dependency edge declare and release

`ChunkDependenciesStore.declare`/`.release` (`blizzard/src/winter_fleet/hub/store/internal/chunk_dependencies_store.py`)
each write `chunk_dependencies` in one transaction — `declare` a single insert of the fresh edge row, on the connection
of the locked unit `DependencyService` opens through `IHubTransactions.begin` and hands over as its `transaction`;
`release` a read of the standing row followed by its `released_at`/`released_by` update on the same connection, on the
connection of the locked unit `DependencyService` opens. Neither has a partial-write span for a crash to land inside:
`declare`'s insert either lands whole or not at all, and `release`'s read-then-write has nothing outside the transaction
observing the read before the write commits.

`DependencyService` (`blizzard/src/winter_fleet/hub/domain/chunk/dependencies.py`) runs `declare` and `release` under
locks [`../system-shape/exclusive-writes.md`](../system-shape/exclusive-writes.md) (`bzh:store-exclusive-write`) owns —
which each holds, and why. None is a crash guard. `declare`'s guards wrap the same not-a-crash-window shape §Chunk
delete, then hub-item withdrawal already takes for its own composite write: its own re-derived reads — the dependent's
status, the prerequisite's ephemerality, the standing set the cycle check walks — all run inside the locked transaction
before the write, guarding against concurrent decisions rather than a crash mid-transaction. Those same locks serialize
the ephemerality read against every writer that can make a prerequisite ephemeral, grouping included, so
`NoStandingDependencyOntoEphemeralChunk` (`hub:no-standing-dependency-onto-ephemeral-chunk`) is a
`bzh:invariant-checker` assertion as a backstop against a regression in that serialization, not a guard against a live
gap.

Neither `declare` nor `release` earns a `bzh:crash-point-registry` entry — the "no window at all" ground: `declare`'s
insert and `release`'s read-then-write are each whole inside their own single transaction. `declare` alone introduces
two derived cross-fact invariants the engine enforces no constraint behind: a standing edge could close a cycle in the
dependency graph, or duplicate an already-standing ordered pair, with no schema-level constraint stopping either — so it
earns two `bzh:invariant-checker` assertions: `NoStandingDependencyCycle` (`hub:no-standing-dependency-cycle`) and
`NoDuplicateStandingDependency` (`hub:no-duplicate-standing-dependency`),
`blizzard/src/winter_fleet/hub/store/internal/invariants.py`. `release` only sets `released_at`/`released_by` on an
already-standing row, inside that same single transaction: it adds no standing edge, so it introduces no derived
invariant of its own.

### A fold's edge rewrite, riding its own `chunk_grouped` write

`ChunkDependenciesStore.record_fold` (`blizzard/src/winter_fleet/hub/store/internal/chunk_dependencies_store.py`) takes
every target a fold carries and records each one's `chunk_grouped` row — via `record_grouped_row_conn`
(`blizzard/src/winter_fleet/hub/store/internal/chunk_rows.py`) — plus its own release/mint edge rewrite, on the fold's
already-locked connection (`bzh:store-exclusive-write`). `GroupService.group`
(`blizzard/src/winter_fleet/hub/domain/operations/queue.py`) opens that one locked transaction for the whole fold and
calls `record_fold` once inside it when targets are nonempty, covering every target the fold carries, so no target's
`chunk_grouped` row can ever commit ahead of a sibling target's own edge release/mint — the condition
`hub:no-standing-dependency-onto-ephemeral-chunk` forbids: a standing edge naming an already-grouped-away chunk.
`add_work_refs` runs in the same unit too, ahead of `record_fold` in the same loop-then-once shape, so the fold's
work-ref merges and its edge rewrite share one transaction: no crash can leave some targets' work refs merged with none
of them grouped. The whole fold earns no `bzh:crash-point-registry` entry on the "no window at all" ground: there is
nothing for a crash to land partway through, across the whole fold, work refs included.

## Delivery-triggered finding closure, riding the close-intent drain

`HubWorkSource.close` (`blizzard/src/winter_fleet/hub/work_sources/internal/hub_work_source.py`) is `IWorkCloser`'s own
hub-native implementation, reached by §The close-intent drain sweep the same way any other closer is:
`WorkItemEditService.deliver` writes the item's `closed_at`/`closure` first, then, as a second write,
`GardenProposalDeliveryResolution.resolve_for_item` appends the accepted proposal's `delivered` `finding_facts` rows, if
the delivered item minted from one.

A crash between those two writes leaves the item delivered with its proposal's findings still live — an interval before
§The close-intent drain sweep's `close.after-close.before-record` point: that point is reached only after `closer.close`
returns. The intent's retirement fact has not landed, so the sweep retries `close` for the same ref; `deliver` returns
early as `NOOP` when given an already-terminal item (otherwise it re-reads under its `WORK_ITEM` key), and
`resolve_for_item` runs again. Its own gate is `has_delivery_for_proposal` (a `finding_facts` row already carrying the
proposal's id), not any one finding's current state, so a retry can complete an interrupted closure. Once a delivery
fact exists, a finding a person reopens afterward is not silently re-closed by a later repeat of the same close. If the
first resolution finds no live finding, it writes no such gate; a later retry can close a finding reopened in the
meantime.

## Runner and host fact ingest: each fact and its high-water mark in one unit

`FactIngestService.ingest` (`blizzard/src/winter_fleet/hub/domain/execution/facts.py`) walks a runner's pushed batch in
seq order. Each fact that applies lands in its own unit, opened through `IHubTransactions.begin`. The unit performs the
fact's domain write when needed, then advances `runner_high_water` to that fact's seq through `set_runner_high_water`;
any domain write and the advance commit together before the loop moves to the next fact. An `answer.delivered` replay
can need no new domain row but still advance the mark.

No window: a crash ahead of a unit's commit loses any new domain write and its mark advance together. A replay resubmits
every seq the runner's own ack never confirmed. Seqs at or below the mark answer `already_applied`. The rest, the
in-flight fact among them, are judged against the mark the crash left. Committing per fact, not once after the whole
batch, keeps what a push already committed when the crash lands: a crash mid-way through a ten-fact push after the third
fact's unit commits leaves three facts applied, and the replay applies only the other seven if all are admitted. A
rejected fact commits nothing and does not itself advance the mark, but a later accepted fact can advance past it; its
replay then answers `already_applied`.

The advance moves the mark only from the seq the push last read or set (`bzh:write-reestablishes-read`), so an
overlapping push of the same runner's can neither re-apply a seq the other committed nor move the mark back. The write
owes the checker nothing: `runner_high_water` is a per-runner scalar, not a derived cross-fact invariant to recompute.

The host's fact lane holds the same ground. `HostFactIngestService.ingest`
(`blizzard/src/winter_fleet/hub/domain/execution/host_facts.py`) lands each fact that applies in its own unit: the
sample or miss upsert on its `(host_id, slug)` row, then the advance of `host_high_water` through
`HostRegistryStore.set_high_water`, conditioned on the seq the push last read or set. A crash ahead of the unit's commit
loses the upsert and the advance together, and an overlapping push of the same host's can neither overwrite a newer
sample with an older one nor move the mark back.

## Hosts: retire, and add with adopt

`HostRetirementService.retire` (`blizzard/src/winter_fleet/hub/domain/execution/host_retirement.py`) decides the refusal
in the `Host` model over every live runner's holdings before it writes, then writes in two steps. First,
`HostRegistryStore.record_retirement` appends the host's retire fact and revokes its token in one transaction, so the
host can add no runner from that instant. Second, `FleetService.retire` runs once per runner under the host, read after
the first step commits.

The span between the two steps is a real window whose whole loss is accepted and named: a crash inside it leaves a host
retired with runners under it that are not. Those runners can stay live until an operator successfully re-runs `retire`;
a rerun writes no second host fact and retries runner retirement and interrupted chunk release, but can itself refuse or
be interrupted. No sweep point is registered. The rerun finds runners because `runner_registrations.host_id` stays their
durable roster: placement and release check the applicable existing host and runner lifecycle versions and placement
conditions (`bzh:write-reestablishes-read`), and `Host.release` refuses an unretired runner from a retired host.

`HostEnrollmentService.add` with `--adopt` has no window. `HostRegistryStore.add` inserts the host and places every
adopted runner in one scoped write transaction, and a runner that came to stand under a host first rolls the whole write
back, so a crash or a refusal loses the host and its adoptions together.
