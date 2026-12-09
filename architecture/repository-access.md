# Repository access

These rules refine the dependency-inversion seam [`./clean-architecture.md`](./clean-architecture.md) owns
(`bzh:dependency-inversion`): they govern who may hold which repository and what crosses the domain boundary. For read
cost, see [`./read-cost.md`](./read-cost.md); for periodic-pass cadence, see [`./lanes.md`](./lanes.md). Each rule below
uses the slot skeleton `winter-canon:/rule-shape.md` owns (`canon:rule-shape`), with its `bzh:` id carried in its
heading. [Known debt](#known-debt) lists the code these rules do not yet hold.

## Split every repository seam (`bzh:repository-split`)

**Rule.** Every repository seam splits into a read-only Protocol and a write Protocol, and a collaborator depends on the
narrowest one its job needs.

**Why.** The Protocol a service depends on makes its intent enforceable at type-check time, and is what the layer gate
`bzh:controller-read-only` keys on.

**Scope.** A seam whose reads only project other concepts' own fact tables, with no mutation of its own, stays read-only
rather than pairing with an empty write half: `blizzard/src/blizzard/hub/domain/chunk/ports/facts.py`'s
`IReadChunkFactsRepository` has no write counterpart because `load_facts`/`load_all_facts` project the union of the
other seams' own writes, and splitting that projection per concept would turn one bounded read into one per seam. A hub
Protocol carries no tenant in its signatures: the tenant is the instance's, opened per tenant
(`bzh:tenant-scoped-store`, [./system-shape/tenancy.md](./system-shape/tenancy.md)), so the read half a controller holds
cannot widen to another tenant either.

**Detect.** One repository Protocol exposing both queries and mutations, or a read-path service holding a write-capable
one.

**Do.** `blizzard/src/blizzard/hub/domain/chunk/ports/record.py` pairs `IReadChunkRecordRepository` with
`IWriteChunkRecordRepository`, the write variant extending the read one; the composition root binds the write variant
only where mutation is required.

**Don't.** One combined repository injected everywhere, handing a controller that only lists chunks the power to delete
them.

**See also.** `blizzard/exemplars/python/exemplar/hub/domain/permits/model.py`
([../exemplars/index.md](../exemplars/index.md)) — a read/write Protocol pair, implemented by the exemplar `PermitStore`
and aliased onto it in the exemplar area's `permits/wiring.py`.
[`./system-shape/exclusive-writes.md`](./system-shape/exclusive-writes.md) `bzh:store-exclusive-write` — the one seam
where a write Protocol splits further than read and write, by lock.

## Controllers hold read repositories only (`bzh:controller-read-only`)

**Rule.** Access is layer-gated — controllers at the API and CLI edges hold read-only repositories only, and write
repositories belong to the domain layer alone.

**Why.** A controller able to write around the domain can violate an invariant the domain exists to protect.

**Scope.** A controller answering a query straight from a read model is fine: reads bypass no invariant.

**Detect.** A router or CLI handler injecting a write repository, or a mutation performed in an edge handler instead of
delegated. `tests/guards/test_layering.py` fails the unit tier on `IWriteSessionStore` named anywhere other than
`foundation/operator_sessions/` (the Protocol's own package) and the composition roots — `login`/`logout` take the
`SessionService` application service instead, never the raw seam.

**Do.** `blizzard/src/blizzard/hub/api/queue.py` stays read-only over the store and delegates its writes to the queue
domain services, which hold the write chunk repository.

**Don't.** An API route that constructs a chunk and saves it through a write repository.

## Name the unit of work at the domain seam (`bzh:unit-of-work`)

**Rule.** When one domain operation must commit work across repositories together, let the domain orchestrator open a
named unit of work and pass its opaque transaction to each participant.

**Why.** The domain names the atomic operation without acquiring a database connection or making one repository own
another's behavior. One transaction makes its participating reads and writes share visibility and commit or roll back
together.

**Scope.** The hub's tenant-scoped seam is `IHubTransactions` and `Transaction` in
`blizzard/src/blizzard/hub/domain/kernel/transactions.py`. The identity unit has its own seam in
`blizzard/src/blizzard/hub/auth/identity_transaction.py`; its tenant participation is described in
[./crash-correctness/hub.md](./crash-correctness/hub.md). A single repository's self-contained write need not open a
domain unit. The domain service opens a write unit, never the edge; an entity the edge resolved enters its decision only
through a version-conditioned write or a re-read under the unit's token (`bzh:write-reestablishes-read`,
[./system-shape/exclusive-writes.md](./system-shape/exclusive-writes.md)). A read-only unit makes no write, so no
decision derived inside it commits; it is the cross-repository snapshot `bzh:pass-reads-one-snapshot` names, and a
read-only request's loader may open it at the edge.

**Detect.** A multi-repository atomic operation hidden in one adapter, or a domain service carrying a SQLAlchemy
connection. Review the transaction boundary and each participant; no general mechanical gate enforces this rule.

**Do.** `DeleteService.delete` opens `IHubTransactions.begin` and coordinates chunk, dependency, and item repositories
with the resulting token.

**Don't.** Make the item adapter delete a chunk and release another repository's dependencies to manufacture atomicity.

**See also.** `bzh:transaction-participation`, `bzh:transaction-graduation`, `bzh:short-locked-unit`,
`bzh:publish-after-commit`, `bzh:tenant-scoped-store` ([./system-shape/tenancy.md](./system-shape/tenancy.md)).

## Participate through the supplied transaction (`bzh:transaction-participation`)

**Rule.** A repository participating in a unit of work uses the supplied transaction for every participating read and
write, without opening or committing an independent transaction. A method that may join a unit takes
`transaction: Transaction | None = None`, joining when one is supplied and opening its own short scoped write when not;
a method correct only inside a unit takes it required, with no default. A read that a read-only unit joins types it
`ReadTransaction | None = None` — the read token's Protocol, which `Transaction` extends — so it joins a write unit or a
read-only one alike, while a write method's `Transaction` keeps a read-only token from reaching it.

**Why.** A separate connection can miss earlier writes or commit even when the unit rolls back, and a token its store
validates keeps its authority confined to that store, tenant, and lifetime. One parameter keeps the standalone and the
joined call on one method, where a twin method or a handle type duplicates it per lock shape.

**Scope.** Connections and token resolution stay in the store layer; `connection_for` in
`blizzard/src/blizzard/hub/store/transactions.py` validates the token and any required lock coverage, and
`connection_in` beside it resolves the optional form. The hub's repositories are the rule's scope; the runner store has
no unit-of-work seam and is outside it. A chunk-locked decision opens its unit with `IHubTransactions.begin` and
`lock_chunks` (or `lock_set`) directly, and hands the unit's `transaction` to every participant.

**Detect.** A participant ignores its token, opens a second write, accepts a token from another scope or after its
lifetime, or resolves a connection in domain code; a `*_locked` twin or per-area handle type; a method correct only
inside a unit whose `transaction` defaults to `None`. Review the adapter and callers; no general mechanical gate
enforces this rule.

**Do.** `ChunkQuestionsStore.record_answer_delivered` joins a supplied transaction or opens its own scoped write when
called alone. `IWriteChunkRecordRepository.record_deleted` (`blizzard/src/blizzard/hub/domain/chunk/ports/record.py`)
takes `transaction: LockedTransaction` with no default: a delete is correct only under its chunk's lock.

**Don't.** Call a standalone committing repository method from inside a unit expecting rollback to undo it, or add
`withdraw_open_locked(handle, …)` beside `withdraw_open` to join a locked decision.

**See also.** `bzh:unit-of-work`, `bzh:transaction-graduation`.

## Declare locks before participating (`bzh:transaction-graduation`)

**Rule.** Graduate a hub unit requiring exclusive resources once, before any repository statement, by declaring its
complete lock set; pass the resulting locked token to its participants.

**Why.** Taking a partial set and later acquiring more can invert another writer's order and deadlock. The locked token
lets adapters verify authority over each resource they mutate.

**Scope.** `lock_chunks`, `lock_keys`, and `lock_set` graduate the unit; the store sorts chunk ids and then
namespace-key pairs. The original token is superseded, and a graduated token cannot acquire further locks. The scoped
tenant opener precedes graduation; lock ordering is owned by
[./system-shape/exclusive-writes.md](./system-shape/exclusive-writes.md) `bzh:store-exclusive-write`.

**Detect.** A repository statement before graduation, a second graduation, use of the superseded token, or a locked
mutation without coverage of its resource. `blizzard/tests/component/hub/store/test_transactions.py` exercises token
lifetime, scope, graduation, and coverage.

**Do.** `DeleteService.delete` calls `transaction.lock_set` with the chunk, dependency lock, and work-item keys before
reading fresh facts, then passes the locked token to the repositories. If the re-read finds an uncovered work item, it
retries in a new unit with the expanded set, without writing in the first.

**Don't.** Lock one chunk, read a repository, then attempt to add another chunk to the lock set.

**See also.** `bzh:transaction-participation`, `bzh:short-locked-unit`, `bzh:store-exclusive-write`.

## Keep locked units short and local (`bzh:short-locked-unit`)

**Rule.** Keep a locked unit of work short and perform no network I/O while it is open; do external calls outside the
transaction, then re-read and validate any race-sensitive facts under its locks.

**Why.** A remote call can wait indefinitely while holding locks needed by other writers. Moving it outside the unit
requires a fresh guard because state can change before the lock is acquired.

**Scope.** This applies to the entire locked scope, including calls made through collaborators, not just repository
methods. The ordinary tenant unit opens through the tenant-open guard and holds the tenant row lock until commit or
rollback. A closed tenant refuses an ordinary write on both dialects: the guard locks the tenant row, then reads the
deletion fact in a statement of its own, so a write that waited on a close sees the close's commit. Only tenant
teardown's drain and completion use the teardown opener for a closed tenant; an ordinary unit must not bypass the guard
or use that opener. The scoped store contract is owned by `bzh:tenant-scoped-store`
([./system-shape/tenancy.md](./system-shape/tenancy.md)).

**Detect.** A network client call inside a locked transaction, or an ordinary unit opened without the tenant-open guard
or through the teardown opener. Review the full scope and its collaborators; no general mechanical gate checks network
calls inside a unit.

**Do.** `DeleteService.delete` reads fresh facts and performs its local repository writes inside the locked unit.

**Don't.** Hold a chunk lock while waiting for a forge API response, or use teardown's opener to write to a closed
tenant.

**See also.** `bzh:unit-of-work`, `bzh:transaction-graduation`, `bzh:publish-after-commit`, `bzh:store-exclusive-write`.

## Publish after the unit commits (`bzh:publish-after-commit`)

**Rule.** Emit an event or broadcast for a unit's writes only after the unit commits; the domain operation returns what
changed, and its caller publishes from that.

**Why.** An event published inside the unit announces a write that may still roll back, and a subscriber reading the
store on it sees the state from before that write commits. Publishing from the returned change also keeps the broker out
of the domain's atomic operation.

**Detect.** A broker or event-port call inside an open unit — within a `with … begin()` block, a locked handle's scope,
or a store write method. `blizzard/contracts/ast-grep/rules/publish-after-commit.yml` flags a broker call or import in
the store; a publish inside a domain unit's `with … begin()` block is judged at review.

**Do.** `delete_chunk` (`blizzard/src/blizzard/hub/api/chunks.py`) publishes the `deleted` frame from the fact id
`DeleteService.delete` returns, after its unit has committed.

**Don't.** Publish `chunk.deleted` from inside `DeleteService.delete`'s unit before the withdrawals run — a failed
withdrawal rolls the delete back after subscribers have already dropped the chunk.

**See also.** `bzh:unit-of-work`, `bzh:short-locked-unit`.

## Take a pass's or a request's deciding reads from one snapshot (`bzh:pass-reads-one-snapshot`)

**Rule.** When a pass or a read-only request derives exported or decided state from several reads, open one read
snapshot — the domain for a pass, the request's loader for a request — and take every read the decision relies on inside
it or before it opens; never take one after the snapshot opens and outside it.

**Why.** Outside a read transaction each statement sees the store at its own moment — pysqlite issues no `BEGIN` before
a `SELECT`, and Postgres under `READ COMMITTED` takes a snapshot per statement — so two reads can straddle one commit
and the pass decides on a state that never existed. A read taken before the snapshot opens is contained in it; one taken
after the snapshot opens, outside it, can see a row the snapshot cannot, and the pass moves its cursor past a row its
decision never saw.

**Scope.** The form is per Protocol: `IReadTraceSteps.snapshot` and `IReadStepCorpus.snapshot`
(`blizzard/src/blizzard/hub/domain/observability/tracing/repository.py`) yield the same reads pinned to one
`HubStoreConnections.read_transaction` (`blizzard/src/blizzard/hub/store/errors.py`), and a snapshot of a snapshot is
the same transaction. That per-Protocol form cannot span repositories: a read through another seam runs on its own
connection even inside the block, so the pass orders that read before the snapshot opens. The cross-repository form is a
read-only unit, `IHubReadUnits.read` (`blizzard/src/blizzard/hub/domain/kernel/transactions.py`), whose token each
repository's read joins through `transaction=` (`bzh:transaction-participation`), which `ChunkDetailLoader`
(`blizzard/src/blizzard/hub/api/chunk_detail.py`) opens for a request. A read that only labels or looks up what the
snapshot's rows already decide — graphs, runner names, project and work-source labels, a tenant's name — may sit outside
it. A single-statement read is already one moment, and a write decision is governed by `bzh:write-reestablishes-read`
([./system-shape/exclusive-writes.md](./system-shape/exclusive-writes.md)), not here.

**Detect.** A pass that reads candidates, facts, or a row set its cursor moves past through separate repository calls
with no `snapshot()` around them; a read through a sibling seam placed after the snapshot opens; a multi-statement
corpus read on a bare connection. `blizzard/tests/component/hub/store/internal/test_trace_store.py` and
`blizzard/tests/component/hub/domain/observability/egress/test_sweep.py` commit a fact between two of a pass's reads and
fail on a straddled read; a new pass is judged at review.

**Do.** `EgressSweep._steps_pass` (`blizzard/src/blizzard/hub/domain/observability/egress/sweep.py`) reads the usage
page through `IReadEgress`, then opens `IReadTraceSteps.snapshot` and reads the window and the late chunks' facts inside
it; `read_window` (`blizzard/src/blizzard/hub/domain/observability/tracing/window.py`) reads its candidates and their
facts in one snapshot.

**Don't.** Open the snapshot for the window, then read the usage page through `IReadEgress` before the late chunks'
facts: a late usage row committed between the two is read, and the usage cursor passes it, while the facts the step is
rewritten from lack it, so the step's totals miss it for good.

**See also.** `bzh:unit-of-work`, `bzh:write-reestablishes-read`, `bzh:probe-gated-pass` ([./lanes.md](./lanes.md)).

## Keep sibling adapters independent (`bzh:sibling-adapter-independence`)

**Rule.** Coordinate distinct repositories through their domain-facing seams, not by importing or invoking a sibling's
adapter implementation or private helpers.

**Why.** Adapter-to-adapter dependencies hide the domain operation and couple persistence implementations. A shared
transaction lets each repository own its own facts without sacrificing atomicity.

**Scope.** Three adapters are declared exceptions of this rule: `ConfigApplyStore`, `ConfigImportStore`, and
`TenantAdminStore` each write their siblings' facts in one transaction. They are not a pattern for new cross-repository
operations.

**Detect.** An adapter imports a sibling adapter or its private write helper to perform another repository's mutation.
The `hub-store-adapter-imports` ast-grep rule (`blizzard:structural-gate`) gates the import of any `*_store` module
under `hub/store/internal/`. A remaining import carries a reasoned ignore naming it a read, a shared helper, or a
declared exception; whether an import mutates another repository's facts is judged by review. Move coordination to the
domain seam.

**Do.** `DeleteService.delete` invokes each repository's own write under one transaction.

**Don't.** Put chunk deletion, dependency release, and item withdrawal in the item adapter.

**See also.** `bzh:unit-of-work`, `bzh:transaction-participation`.

## Domain operations take objects (`bzh:domain-takes-objects`)

**Rule.** Domain operations receive already-loaded, typed domain objects, never raw identifiers; resolving an identifier
to its object is an edge concern, done before the domain is invoked.

**Why.** A domain that takes objects cannot fail on a missing or malformed id mid-rule, and its signatures state exactly
which entities a rule operates on.

**Exception.** A parameter that resolves not to the entity the operation is about, but to a guard the domain must itself
evaluate as part of its own business rule. `ClaimService.claim`'s `runner_id: str` resolves a paused-runner denial check
inline — a claim-denial rule that belongs in the domain, not at the edge — so it stays a raw id, reasoned and registered
at its own site with `# ast-grep-ignore: bzh:domain-takes-objects`.

**Scope.** A layer that holds no entity type for the identifier at all — the runner's chunk-keyed operations, where no
`Chunk` type exists locally (`bzh:facts-not-status` keeps each per-concept table independent) — still resolves at the
edge: it mints a typed scope naming exactly the facts the rule reads, rather than loading an aggregate that does not
exist. The scope is data, not behavior, and never grows into one. The edge still resolves the objects, but they are
decision inputs only through a write conditioned on their version or a re-read inside the unit
(`bzh:write-reestablishes-read`, [./system-shape/exclusive-writes.md](./system-shape/exclusive-writes.md)).

**Detect.** A domain signature typed `chunk_id: str` rather than `chunk: Chunk`, or a domain method loading an entity
from an id it was passed. `bzh:domain-takes-objects` is tooled by `blizzard:structural-gate`'s ast-grep scan
([`../verification/blizzard.md`](../verification/blizzard.md)), scoped to `hub/domain/` and the runner's domain core
(`bzh:domain-core`): one glob per top-level `bzh:domain-package-layers` runner node, with `**/internal/**` ignored.
`blizzard/tests/guards/test_layering.py` holds those globs equal to the runner layer table, so a new node is in scope
with no edit to the rule.

**Do.** `blizzard/src/blizzard/hub/domain/operations/complete.py` declares `complete(self, chunk: Chunk, *, by: str)`;
the controller resolves that chunk through a read repository first. Where no aggregate exists,
`blizzard/src/blizzard/runner/api/chunk_scope.py` mints the typed scope instead — `TakeoverService.open` takes a
`TakeoverOpenScope` resolved there, never a bare `chunk_id`.

**Don't.** `advance(chunk_id: str)`, loading the chunk inside the domain.

## Known debt

Each is a site a rule above names as a violation, standing until a change brings it under the rule:

- **Hub read routes take their reads outside a snapshot** (`bzh:pass-reads-one-snapshot`). `ChunkDetailLoader` is the
  only caller of `IHubReadUnits.read`, so no other read-only hub route opens a read unit: `list_chunks`
  (`blizzard/src/blizzard/hub/api/chunks.py`), which serves the board list, reads its page of chunks and then their
  facts through separate repository calls.
