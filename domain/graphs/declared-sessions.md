# Declared sessions

A graph may declare named sessions — a top-level sibling of the node set, not a node facet (graph definition:
[../graphs.md](../graphs.md)). A declaration names one shared lineage of agent context and its policy; nodes reference
it via `fresh:<session>` and `resume:<session>`. Every declaration field is optional: model preference, effort,
compaction window, rotation bounds, harness set — and any other key rejects the mint, the error naming the unrecognized
keys, the keys this hub recognizes, and its version, so a misspelled field fails loudly rather than being ignored. This
file states those fields and their resolution. Part of the [domain model](../index.md).

## Resolution and pools

Session and node names share one namespace: `resume:<name>` resolves declared-session first, node second, and a
declaration colliding with a node name is rejected. `fresh:<name>` resolves against declarations only — fresh always
mints, so a node name would name nothing there. `fresh:<session>` is a forced rotation point — it starts a new session
that later `resume:<session>` members continue — so a cycle re-entering it begins each iteration on clean context while
downstream members stay on that lineage.

A pool holds one session at a time, scoped to one chunk on one runner; a chunk picked up elsewhere starts with empty
pools.

## Sharing and `acts_on_hub`

Nodes that can share a session either all set `acts_on_hub` ([./nodes.md](./nodes.md)) or none does; mint refuses the
rest, naming each pair that differs. Two nodes can share one where:

- both name the same declared session, by `fresh:` or `resume:`;
- one names the other, by `resume:<node>`;
- one resumes plainly, which takes the chunk's latest session, and the other runs an agent and has a path to it through
  only nodes that run none: hub-executed nodes, shell nodes and gates.

A longer chain needs no rule of its own, since the link where it changes value is one of these pairs. Mint judges the
graph's own edges, so it cannot see a chunk that arrives from another graph, or one an operator restarts onto a node
that runs no agent.

The runner therefore checks again at entry, for every form of resume: where the session it would resume was opened by a
step with the other value, the node starts a fresh one. It looks only at that session, never past it to an older one, so
a chunk migrated to a marked node and back starts fresh each way.

## Model preference

The model preference is an ordered list of opaque strings — namespaced capability tiers (`blizzard:frontier`,
`blizzard:advanced`, `blizzard:basic`) or harness-native model names. Tiers are unordered roles, not a scale — nothing
substitutes downward — so the list is the only fallback and every degradation is author-written. The graph states a
preference, never a model the fleet must have: tier-to-model mapping is runner configuration, keeping a graph
harness-agnostic (`bzh:app-agnostic-graphs` in
[../../architecture/system-shape/graphs.md](../../architecture/system-shape/graphs.md)).

Model resolution is left-to-right; an unresolvable entry is skipped. With a harness set in effect — authored, or
inherited as [Harness set](#harness-set) states — a wholly unresolvable native-name-only list can fall back to the
runner's default for a sole acceptable harness. A list containing a `blizzard:`-namespaced tier instead requires
resolution of at least one preference: a harness resolving none is skipped, even if it is the only one, in which case
selection fails. Only an empty effective harness set — none authored and none inherited — bypasses selection: the runner
chooses its default harness, whose model resolution falls back to its default even for an entirely unresolvable tier
list.

A non-tier entry resolves first by an exact runner-declared alias — whose key need not itself be among the supported
native names — and then as a native name satisfiable only where that runner declares it supported, as exact names or
patterns; a tier only by a mapping. A pattern never satisfies a tier.

A session's model is resolved once, where a pool starts the session, and is that session's model for its whole lineage;
a resume never re-resolves it. Model changes therefore take effect only where a pool starts a session: a mid-chunk edit
rotates the pool at its next member rather than switching a running session's model.

## Effort

Effort is a single value, not a list — every harness maps an ordinal somewhere — and a list, map, or boolean rejects the
mint. `low|medium|high|max` is the well-known vocabulary, extended by runner configuration.

## Compaction window

The compaction window is a tuning knob, not a preference: a single value hub-checked only for non-emptiness — a list,
map, or boolean rejects the mint — reasserted on every invocation, and declaration-only, with no chunk-level default.
Its vocabulary is the harness adapter's, not the hub's — nothing at mint knows which adapter will serve the session —
and an adapter forwards only a value shaped like its harness's vocabulary, logging and dropping any other, so a
misshapen window surfaces in the runner's log rather than as a mint error.

The Claude Code adapter and both OpenCode major versions accept the same shapes: `auto` or a token count, bare or
`k`-suffixed (`400000`, `400k`). They differ in what they do with an accepted value:

- Claude Code receives it as its `--autocompact`. The count's range is the CLI's own to enforce, so a well-shaped value
  outside it is forwarded and refused by the harness.
- OpenCode 1 leaves native configuration unchanged on `auto`. A numeric window targets the usable input threshold
  through a per-model input limit. Applying it requires the invocation's model, local model limits and effective
  configuration; when these cannot be established the runner logs a warning and launches unchanged. The window does not
  change the model's output cap, and it does not enable compaction the operator has disabled.
- OpenCode 2 leaves native configuration unchanged on `auto`. On a numeric window the runner has the worker's own
  session compacted once that session's context reaches the window, even when the operator has compaction disabled. A
  subagent's session is not compacted by the window. This needs no input limit and has no unchanged-launch fallback, and
  the window does not change the model's output cap.

The window is commensurable only with `rotate.max_context_tokens` (both in tokens, unlike the other bounds): compaction
shrinks context within a step, rotation ends the lineage across steps. A window below `max_context_tokens` means
compaction fires first and keeps firing — the lineage survives, but the worker pays working context mid-task per firing.
A window at or above `max_context_tokens` means rotation ends the lineage first; the window survives only as a ceiling
on the one invocation outgrowing it before the next resume is measured. Their relative order decides which of the pair
bounds an ordinary lineage — declaring both chooses that deliberately, and neither ordering is a default.

## Rotation bounds

Rotation bounds make a lineage finite: a session continues while every measurable declared bound is at or under its
threshold; strictly over one, the next member starts a new session in the same pool. That new session is a fresh mint,
its owner sourced as [Harness set](#harness-set) and [Model preference](#model-preference) state, never carried from the
session it replaces. Bounds cover context size, transcript size, and harness invocations. The invocation bound counts
the spawns, resumes, and judgements whose usage was recorded, and nothing else, so a node-step spends two or three when
each of its invocations records usage. An invocation that ends before its usage is readable does not count: the lineage
rotates later by at most the invocations that went uncounted, which strands nothing. An unmeasurable bound is not a
breach; a missing measurement leaves the session standing. An unrecognized key under `rotate:` rejects the mint as an
unrecognized declaration key does (above).

## Harness set

The harness set is an ordered, unique, nonempty list when authored — unlike model, whose empty list is itself a valid
no-preference declaration, an authored empty harness list is rejected outright. Omitting the key inherits the chunk's
default harness set ([../work/chunk.md](../work/chunk.md) §Model, effort, and harness defaults), and selection walks the
inherited set exactly as it walks an authored one; an empty inherited set is the one case that bypasses selection
([Model preference](#model-preference)). Resolution is harness-primary, model-secondary: a fresh mint walks the set in
declared order, and only for whichever harness can serve does its own model preference resolve, never the reverse — a
later harness's earlier-preferred model still loses to an earlier harness's later one. Two fresh native-session mints
walk nothing: a within-node retry, and the recovery of an interrupted claim at the same node or at a restart entry (an
adopted claim, a resumed requeue, a reclaimed claim). Each stays on the prior lease's harness while the envelope now in
hand still admits it — an empty set admits any — and when that harness has left the set it escalates rather than
switching owners ([../humans/escalation.md](../humans/escalation.md) §What raises an escalation). A chunk with no prior
owner selects as any fresh mint does. Neither is a continuation, which resumes its recorded session, or a node entry,
which resolves its session and harness afresh. An adopted claim is a node entry rather than a recovery when the chunk's
latest attempt ran a different node, or ran the node being adopted and its step transitioned — the chunk moved into this
node, or came back into it, and a pause or a crash held up the entry. Otherwise the adopted claim stays a recovery, as
does every adopted claim at a restart entry. A member the fleet doesn't hold is still valid authored policy: which
harnesses a runner actually binds is a runner-time fact, never a mint-validation concern, so authoring an id no runner
yet binds mints cleanly. A single-harness set follows [Model preference](#model-preference), including its authored-tier
resolution requirement; a multi-harness set requires strict per-harness resolution for any nonempty model preference
list — a harness resolving none of it is skipped rather than falling back within it.
