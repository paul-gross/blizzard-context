# Read cost

These rules govern the cost of store reads at seams and on repeated paths. Each rule follows the slot skeleton
`winter-canon:/rule-shape.md` owns (`canon:rule-shape`), with its `bzh:` id in its heading. For who may hold a
repository and what crosses the domain boundary, see [`./repository-access.md`](./repository-access.md).

## Reconstitute in bulk (`bzh:bulk-reconstitution`)

**Rule.** A read seam that reconstitutes domain objects declares a plural counterpart keyed by a caller-supplied id set
beside its singular getter, and a caller holding a set of ids calls that counterpart once instead of the singular form
per id. Every plural answers in a bounded number of queries per id batch and drops an id that does not resolve rather
than raising. A *wide* plural returns exactly what calling the singular form for each id would; a *narrowed* one returns
that restricted to the families it reads, and names that set at the seam so a caller can check its own reaches against
it.

**Why.** `bzh:facts-not-status` makes reconstituting one object cost a fact load and `bzh:domain-takes-objects` puts
that load at the edge before any domain call, so a seam offering only one id and every id leaves a caller holding a
subset with nothing but a fan-out: the bulk strategy has to exist at the seam before a call site can choose it.

**Scope.** This binds seams that reconstitute — a read returning an entity, an aggregate, or a fact projection keyed by
id. A read already set-shaped (a list or page over a filter) and a scalar probe (a count, an existence check) are
outside it, because neither is something a caller iterates ids over. A narrowed plural is the better form wherever the
wide projection's remaining families are dead weight to the caller, but it is never a drop-in for the wide one:
substituting it is safe only where the consumer's reaches sit inside the set it names.

**Detect.** A singular getter called inside a loop, a comprehension, or a per-item resolver; a read Protocol whose only
reads are one id and every id, with nothing keyed by a set between them; a plural form building one unbatched `IN (...)`
over a caller-supplied list, which trades the fan-out for the driver's bind-parameter ceiling; a narrowed plural
substituted for the wide one at a call site whose consumer reaches outside the set the narrowed form names; a plural
form made from a singular newest-fact read by dropping its `LIMIT 1`, which `bzh:newest-per-key-read` judges.

**Do.** `blizzard/src/blizzard/hub/domain/chunk/ports/facts.py`'s `IReadChunkFactsRepository` pairs `load_facts` with
the *wide* plural `load_facts_for`, which returns exactly what calling `load_facts` per id would; `status_facts_for` is
the *narrowed* sibling, reading only the fact families a `ChunkStatusView` reaches and naming that set in its own
docstring rather than every family `load_facts_for` loads. `blizzard/src/blizzard/hub/store/internal/finding_store.py`'s
`FindingStore.get_many` batches both its row read and its bounded `fact_summaries` read through
`blizzard/src/blizzard/foundation/store/batching.py`'s shared `id_batches`.

**Don't.** `{chunk_id: self._facts.load_facts(chunk_id) for chunk_id in chunk_ids}` — and its seam-level cause, a
Protocol declaring no `load_facts_for` for that comprehension to collapse into.

**See also.** [`./system-shape/store-facts.md`](./system-shape/store-facts.md) `bzh:facts-not-status` and
[`./repository-access.md`](./repository-access.md) `bzh:domain-takes-objects` — together the reason reconstitution is
expensive enough to need a plural form. [`../standards/persistence.md`](../standards/persistence.md) `bzh:sql-portable`
— the surface a plural form's batched `IN` stays inside. [`./system-shape/seam-size.md`](./system-shape/seam-size.md)
`bzh:seam-size-ceiling` — a narrowed plural is preferred partly because it lets a seam split along consumer lines rather
than widening one seam toward the cap. `blizzard/tests/support/scaffolding.py`'s `count_queries` is how a call site's
statement count is held flat as the fleet grows. `bzh:page-bounded-read` below — the reads this rule leaves alone, and
the bound they owe instead. `bzh:newest-per-key-read` below — the row bound a plural form owes when the singular it
batches reads a newest fact. [`./lanes.md`](./lanes.md) `bzh:probe-gated-pass` — whether a periodic pass runs at all,
which this rule takes as given. [`./system-shape/store-facts.md`](./system-shape/store-facts.md)
`bzh:fact-families-declared` — the one registry a wide or narrowed fact projection narrows, so a plural form cannot drop
a family.

## Bound a read by its page (`bzh:page-bounded-read`)

**Rule.** A set-shaped read's cost is set by the page its caller asks for — an endpoint's `limit`, a drain's batch — not
by fleet size: its statement count is flat as the fleet grows, and its row volume is bounded by the page. A fleet-sized
read behind a paged caller is allowed only where the call site states, beside the call or in the handler's docstring,
why the page's own ids cannot bound it.

**Why.** A set-shaped read sits on a path that repeats forever — the board polls its endpoints, the runner drains every
tick — so a read whose cost tracks the fleet turns every chunk ever minted into a per-call tax, and a small page hides
that tax behind a small response. A stated reason is what lets a reviewer tell a fleet read the render needs from one
nobody has questioned.

**Scope.** This binds set-shaped reads — a list or page over a filter, and whatever answers from one: an HTTP read
endpoint, or a runner tick step draining an outbound buffer — which is exactly what `bzh:bulk-reconstitution` leaves
alone. A singular read is outside it: its statement count is judged against its own need by reading, not by this rule. A
periodic pass's corpus read is outside it too: the pass has no page to bound it by, and whether that read runs at all is
[`./lanes.md`](./lanes.md) `bzh:probe-gated-pass`'s concern. This rule bounds how many keys a read reaches, not how many
rows it reads per key: a read inside the page fetching each key's whole fact history to answer with the newest fact is
`bzh:newest-per-key-read`'s.

**Detect.** Statement count is measured, not read: `blizzard/tests/support/scaffolding.py`'s `count_queries` at two
fixture sizes, as `blizzard/tests/component/hub/api/test_list_chunks_bulk_reads.py` and
`blizzard/tests/component/hub/api/test_matched_queue_peek.py` do, and a count that grows between the sizes is the
finding. Row volume is judged by reading: a `list_all()` or `load_all_*` call in a handler, a page sliced in Python from
an every-id read, or a per-request fan-out whose row count no `limit` bounds, with no reason beside it or in the
handler's docstring stating why the page's ids would not do; a drain that calls a `limit`-accepting store read with no
`limit`. The fix is the page's own ids through `bzh:bulk-reconstitution`'s plural form, a `limit` on the drain, or the
reason written at the site.

**Do.** `blizzard/src/blizzard/hub/api/chunks.py`'s `list_chunks` is keyset-paged and its statement count is flat across
fixture sizes. Its batched reads resolve off-page prerequisites by id and narrow live holders to the page's pointers.
The comment beside `newest_done` states when the board window's done floor reads past its page: a larger project with
fewer done chunks than the floor, which no index can bound.

**Don't.** A handler that takes `limit` and `cursor`, calls `record.list_all()`, slices the page out of the result, and
loads each page row's facts through the singular getter — bounded in rows returned, fleet-sized in rows read, and
growing in statements per page row.

**See also.** `bzh:bulk-reconstitution` above — the plural form that lets a read stop at the page's ids, and the seam
rule for the per-item reads this rule's measurement exposes. `bzh:newest-per-key-read` below — the row bound per key,
which a page-sized key set does not supply. [`../verification/blizzard.md`](../verification/blizzard.md)
`blizzard:component-test` — the tier the two-fixture-size count lives in.

## Read the live set on a hot path (`bzh:live-set-read`)

**Rule.** A read on a path that repeats forever — a runner tick, a board or runner poll — whose consumer needs only
non-terminal chunks excludes terminal chunks in the store query, by a prefilter over terminal facts, before loading or
deriving anything per chunk. The prefilter is sound, not exact: it may keep a terminal chunk for the derivation to drop,
and never drops a chunk the derivation would call non-terminal. Its cost floor is one indexed probe per `chunks` row;
removing that floor needs a persisted terminal marker, which `bzh:facts-not-status` forbids.

**Why.** Terminal is absorbing and retention keeps a finished chunk's facts forever, so a read that derives every chunk
and then discards the terminal ones charges each finished chunk to every future call. The cost of a hot read should
track the live fleet, not the deployment's age.

**Scope.** A read that renders terminal chunks stays `bzh:page-bounded-read`'s. A terminal status a live chunk needs,
such as a done prerequisite, is resolved by id through `bzh:bulk-reconstitution`'s plural form, not by widening the live
read. A periodic pass's corpus read stays [`./lanes.md`](./lanes.md) `bzh:probe-gated-pass`'s.

**Detect.** Measured: `blizzard/tests/component/hub/test_live_set_read.py` builds two fixtures that differ only in
terminal-chunk count and asserts `count_queries` and `count_rows_read` from `blizzard/tests/support/scaffolding.py` are
flat and the response identical. By reading: a `TERMINAL_STATUSES` filter applied in Python to an every-chunk status
read on such a path.

**Do.** `ChunkFactsStore.load_live_statuses` excludes stopped, completed, PR-closed, and newest-movement-is-done chunks
in its query; the queue reads bound their position and record lookups by the live candidates it names.

**Don't.** Read every chunk's statuses and drop the terminal ones in Python.

**See also.** `domain/work/statuses.md` — terminal chunks never un-stop or un-complete, and restart refuses a terminal
chunk, which is what makes the exclusion sound.

## Read the newest fact per key (`bzh:newest-per-key-read`)

**Rule.** Select only the newest fact per key in the store query when a read answers with the newest fact for each of a
set of keys: the rows it reads are bounded by the key count and stay flat as each key's fact history deepens. A plural
form batching a singular newest read keeps that bound — the singular's `ORDER BY id DESC LIMIT 1` becomes a SQL form,
never the same select with the `LIMIT` dropped and the newest row picked in Python. Pick the form by the order:

- **Group-by-max** when "newest" means the highest `id` within one key column.
- **The anti-join** — the newest row is the one no newer row of its partition beats — when the order is any other total
  order, when the partition spans several columns, or when the newest row is picked from a filtered subset.
- **A plain `EXISTS`** when the consumer only asks whether a newer row exists.

**Why.** Fact tables are append-only and keep every superseded fact (`bzh:facts-not-status`), so a newest read that
fetches the history charges every past write on a key to every future call, behind a statement count that stays flat. A
`LIMIT 1` cannot span keys, so batching loses the singular form's bound unless the query restates it per key.

**Scope.** This binds a read whose consumer uses only the newest fact per key, whether the keys are a caller-supplied
set or every key a filter leaves, the whole table included. A read whose consumer derives from more than the newest fact
— a fact projection reconstituted for the domain to derive from — is outside it: the history is that read's answer.

**Detect.** Measured: `blizzard/tests/support/scaffolding.py`'s `count_rows_read` over the same keys at two history
depths, as `blizzard/tests/component/hub/test_newest_fact_reads.py` does — a row count above the key count, or one that
grows with the depth, is the finding, and a statement count cannot show it. By reading: a select ordered ascending by
`id` with no `limit`, whose rows a loop folds into a dict keyed by the key column so that later rows overwrite earlier
ones; a comment excusing that fold as newest-fact-wins; a `[-1]` or `[0]` taken from a whole-history select fetched for
nothing else; a whole-history select fetched only to test whether any row is newer than a bound. The fix is the form the
rule names, batched through `id_batches` when the keys are caller-supplied; for the newer-row test, an `EXISTS` in the
statement that needs the answer.

**Do.** `blizzard/src/blizzard/hub/store/internal/newest_fact.py`'s `newest_fact_select` joins a fact table to a
`max(id) ... GROUP BY key` subquery over the keys asked for, and the stores' plural newest reads share it.
`blizzard/src/blizzard/hub/store/internal/finding_store.py`'s `FindingSetStore.newest_by_scope_for_routine` is the same
join over every scope one routine has run against — the keys a `where` on the routine slug leaves, not a supplied set.
Beside it, `newer_row_exists` builds the scoped "a newer row exists" `EXISTS` over a competing alias, in the order the
caller names compared as one row value; negated, it keeps the newest row per partition. The competing row carries the
same filter as the outer one, and its subquery is scoped like any other (`bzh:tenant-scoped-store`).

**Don't.**

```python
rows = conn.execute(select(facts.c.key, facts.c.retired).order_by(facts.c.id)).all()
newest: dict[str, bool] = {}
for row in rows:
    newest[row.key] = row.retired  # ascending id order overwrites
```

**See also.** `bzh:bulk-reconstitution` above — the plural form this bound has to survive. `bzh:page-bounded-read` and
`bzh:live-set-read` above — they bound which keys a read reaches; this rule bounds the rows read per key.
[`../standards/persistence.md`](../standards/persistence.md) `bzh:sql-portable` — both forms stay inside the portable
surface, and its ordering clause governs a read that does index into a history.
[`../verification/blizzard.md`](../verification/blizzard.md) `blizzard:component-test` — the tier the two-depth row
count lives in.
