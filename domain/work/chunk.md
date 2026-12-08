# Chunk

A chunk is the hub's unit of orchestrated work: it wraps one or more backlog items by work ref, travels a workflow
graph, and accumulates artifacts, questions, and decisions as it goes. Spoke of the [work hub](../work.md).

At most one runner holds a chunk at a time; [../execution.md](../execution.md) owns acquisition, tenure, and fencing. A
chunk stores no status: the current node derives from the newest movement fact — a transition, a migration's landing, or
a restart's target — and status derives from recorded facts (`bzh:facts-not-status`,
[../../architecture/system-shape/store-facts.md](../../architecture/system-shape/store-facts.md)).

A chunk belongs to exactly one project of its tenant, set by the ingest that mints it and never changed; what the chunk
accumulates belongs to that project through it, and [../projects.md](../projects.md) §A chunk belongs to exactly one
project owns what else about a chunk may cross projects. Which project an ingest goes into, and when it is refused
instead, is owned by [../projects.md](../projects.md) §Which project an ingest goes into.

## Work refs

A chunk never stores item contents: it holds work refs, and reads are answered from the backing work source. That source
is the hub itself for an item authored at the hub — the hub owns such an item outright and holds its title and body as
its own authored record — and is foreign for an item the hub ingested from elsewhere, whose contents it never persists.
A read of a foreign item may be answered from a recent successful read rather than a fresh one: for up to five minutes,
until the hub itself writes to the item or the source's configuration changes. A failed read is never reused, and a
hub-authored item is always read as it stands. The work item is the durable referent and the chunk is ephemeral — an
unacquired chunk may be grouped away or deleted, and re-ingesting the same item mints a fresh chunk. An item already
wrapped by a live chunk cannot be ingested again, and an ingest naming one item twice wraps it once, in first-seen
order.

A chunk's work refs are closed at their own source through its binding once the chunk lands, reaches the reserved `done`
terminal, or an operator marks it done by hand. Close intents commit atomically with the triggering fact; source closure
is best-effort. With a closer bound, failures retry and rate-limited attempts wait for the reset. With no closer bound,
closure is terminally skipped with reason `no closer bound for source`; no intent remains pending, and binding a closer
later does not resurrect it. A landing can close refs while the chunk keeps running; a chunk that lands and is only
later abandoned still triggers closure, because it was in fact delivered. A partial no-code resolution or nonterminal
success alone does not close refs. Intent deduplication excludes ephemeral chunks and terminal refs. Closing a delivered
item leaves a note naming what landed it only at a source with its own comment surface, once per chunk however often the
close is retried; a hub-authored item records nothing about its landing beyond its `delivered` closure and its work ref.

A hub item is `open`, `delivered`, or `withdrawn`, and both closures are terminal. Its title and body are never blank,
whichever door writes them. Editing and withdrawing apply to an open item only, and an edit naming no field still stamps
the item's last-edit instant. Delivery, and the withdrawal deleting its chunk cascades, apply to an open item and are
no-ops on a closed one; a withdrawal racing a delivery is refused, the item no longer editable — even when the
withdrawal has already deleted the item's unacquired holder chunk, which stays deleted. A withdrawn item no longer reads
through its source; a delivered one still does.

## Grouping

Grouping folds unacquired chunks into a survivor, which absorbs their work refs, gated on the same unacquired predicate
as deletion below. It is not a reorder: a `ready` and a `not_ready` chunk may fold together, the survivor keeps the
status it derives, and a folded chunk's promotion and queue position vanish with it. The survivor keeps its own urgency;
a folded chunk's urgency vanishes with it. Grouping never crosses projects: folding in a chunk of another project than
the survivor's is refused. How grouping carries or releases dependency edges is
[The blocked marking](./statuses.md#the-blocked-marking)'s.

## Deletion

Deletion is gated on the same unacquired predicate as grouping — `not_ready` or unclaimed `ready` — so a chunk any
runner holds, a chunk parked on human input, or a chunk at a terminal status all refuse it alike; a deleted chunk is
ephemeral exactly as a grouped one is, leaving every read the moment the fact lands — the same vanishing Work refs
describes for a grouped chunk.

A hub item and its chunk live and die together, in both directions. Deleting a chunk withdraws every open `hub:`-source
pointer it holds — any `forge:`-source pointer on the same chunk survives untouched, since a chunk can carry pointers
from more than one source — and withdrawing a hub item deletes its holder chunk in the same stroke wherever the deletion
above would be admitted, and is refused wherever the deletion would be: a holder past the unacquired predicate, or an
unacquired one that stands as another chunk's prerequisite ([./statuses.md](./statuses.md) §The blocked marking). A
terminal holder is the one exception: withdrawal neither deletes it nor refuses, so the item withdraws and the chunk
stands.

## Operator-editable properties

The graph pin, the model/effort/harness defaults, demand, the intended migration, and the urgency are plain mutable
properties, not fact logs.

### Demand

Every chunk carries a positive integer demand, defaulting to one at mint. The operator can edit it while the chunk is
unclaimed and `not_ready` or `ready`, including a chunk detached back to `ready` mid-graph. Grouping retains the
survivor's demand.

### Graph pin

A chunk is pinned to exactly one immutable graph, set at mint from a default. While the chunk is unclaimed and has never
moved — `not_ready` or unclaimed `ready` — the pin is a plain editable selection, the operator's pre-flight repin
window, and editing the pin to its current value is an idempotent no-op. Even inside that window the edit refuses a
retired target ([../graphs/identity.md](../graphs/identity.md) §Operational surfaces). Once the chunk has moved, the pin
is immutable and changes only when a migration ([./migration.md](./migration.md)) applies. A chunk detached back to
`ready` mid-graph is past that window: it stands on a node another graph need not contain, so only a migration can move
it.

### Model, effort, and harness defaults

The default model preference, default effort, and default harness set are chunk properties beside the graph pin. A
routine-run chunk inherits the routine's defaults at mint; other chunks mint them empty — no preference expressed, so
the runner's own default applies. They share the session declaration's vocabulary: a prioritized preference list of
capability tiers or harness-native names, one effort value, and an ordered acceptable harness set
([../graphs/declared-sessions.md](../graphs/declared-sessions.md) §Harness set); a graph's declared session
([../graphs/declared-sessions.md](../graphs/declared-sessions.md)) outranks the chunk defaults field by field. The
defaults are editable while the chunk is `not_ready` or `ready` — a wider window than the pin's, but excluding a paused,
never-claimed chunk. Outside that window they are immutable except when a migration's authored choice names a model,
replacing the default model preference ([./migration.md](./migration.md#authored-choice)).

### Intended migration

The intended migration property is null when no migration is queued, else an intent naming a mode (`auto` or `forced`),
a target graph, and, for `forced`, a target node. The operator can set, overwrite, or clear it at any non-terminal
status. Applying it re-pins the chunk and clears the intent in one atomic write; an eager cross-graph restart
([./restart.md](./restart.md)) clears it in its own write, superseding rather than firing it.

### Urgency

Every chunk carries exactly one urgency ([./urgency.md](./urgency.md)), never none. At mint it takes the first urgency
its chain names: the one the mint states, then — for a chunk a cadence mints — its chore's override
([../cadences.md](../cadences.md)), then — for a routine's run — the routine's default urgency
([../routines-and-scopes.md](../routines-and-scopes.md)), then the tenant's default. A stated urgency must be live, or
the mint is refused; a chore's or routine's urgency that is retired names none, and the chain falls through to the next
link.

The operator can change the urgency at any non-terminal status, claimed or not — the same window as the intended
migration — to any live urgency of the tenant; it can never be cleared. Changing it leaves the chunk's rank where it
stood ([./ranking.md](./ranking.md)). A finished chunk keeps the urgency it ran under.
