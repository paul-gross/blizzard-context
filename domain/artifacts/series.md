# Artifact series

What a chunk accumulates across its nodes, and how a later node addresses an earlier one's output. A spoke of the
[artifacts hub](../artifacts.md).

A node-scope artifact accumulates as an append-only, versioned series per node and artifact name:

- **Committed with the step, atomically** — a worker step's artifacts land in the same fenced write as the movement they
  belong to (its transition, its gate decision, or the migration recorded in place of a transition when the step takes
  the chunk off its graph, or the `escalate-choice` escalation recorded in place of a transition), so a rejected step's
  artifacts never exist.
- **Append, never overwrite** — re-running a node adds new entries under the new attempt, and earlier entries remain as
  history.
- **Reads resolve to the newest entry** — a later node fetching a node-scope artifact by name gets the newest entry
  under that name, while the shadowed history stays available. Newest is by epoch, then by when the entry was produced,
  and that orders entries across epochs only: where one node wrote a name more than once within one epoch, the first
  written stands for that epoch and is the one a read serves, never a later one.
- **A name several nodes produced resolves across all of them** — the newest entry wins whichever node wrote it, so a
  node several paths converge on reads the one name each branch publishes and gets whichever branch wrote last. Naming a
  producing node is an optional narrowing: the read then resolves to the newest entry in that node's series alone.
- **A name in more than one scope is refused, never guessed** — a name that resolves in more than one of the node,
  graph, and system scopes is refused until the read names the scope, a producing node, or an epoch, and the refusal
  lists the candidates.
- **Narrowing is the read's to state** — a read narrows by naming the producing node, the scope, or an epoch, and
  [declarations](../../standards/worker-nodes/declarations.md) owns the verbs for each.
- **A read may name a shadowed entry** — naming an epoch reads that one entry of the history instead of the newest, a
  read may also list every entry, and naming an epoch the series does not hold is refused, listing those it holds. Only
  node scope has epochs.
- **The series keys on the node name** — after a migration or a re-published graph, a re-run of `build` keeps appending
  to the same series (`bzh:ids-exact-names-correlate`, [ids and names](../graphs/ids-and-names.md)); the exact producing
  node is on each artifact's provenance.

A hub node is the deliberate exception [delivery](./delivery.md) rests on: it records its own progress and marker
artifacts as it goes, outside any movement, because a partially-landed delivery must leave a durable trace before any
transition exists to carry it.

A graph-scope artifact carries no series: the mint bakes each declared entry once, immutable for that mint's whole life,
superseded only by a fresh mint under a new `graph_id`.
