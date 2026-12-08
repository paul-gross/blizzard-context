# Gate decisions

A gate's decision is a durable multiple-choice ask written where a worker-judged node would have written its transition;
it is the gate's parking row — the chunk parks `waiting_on_human` until a person resolves it. A runner-configured gate's
decision opens at the step's exit and carries the step's artifacts for the deciding human; a graph gate's opens on the
chunk's arrival at the human-judged node, before any step has run there, or on a requeue there that finds none
unconsumed, so it carries none. Spoke of the human-entry hub, [../humans.md](../humans.md).

A decision's choices are exactly the node's judgement choices, owned by [../graphs/edges.md](../graphs/edges.md). A
runner-configured gate on a node declaring `checks:` runs them at the step's exit, so the decision carries the step's
check results beside its artifacts and the person decides with them in view.

## How a gate arises

Gates arrive structurally, as a human-judged node, or by runner configuration selecting node names — human sign-off
added without editing any graph. At a human-judged node a runner-submitted transition naming no decision is rejected; of
a runner's submissions, only the holding runner's transition naming the resolved decision leaves it, as Resolution below
describes.

Each arrival at a human-judged node opens one decision for that visit's epoch, whether a transition, migration, or
operator restart landed it, including a restart back onto the same node. The arrival and decision commit together; a
replayed arrival opens no second decision. This does not impose a graph gate on a worker-judged runner node.

A hub requeue ([../execution/recovery.md](../execution/recovery.md#requeue)) of a chunk standing at a human-judged node
opens a new decision in the same visit, since no step there is a worker's to re-run. The requeue and the decision commit
together. A visit still holding an unconsumed decision gets no second one: a waiting one keeps waiting, and a resolved
one is carried by the next claimant. The decision an escalation closed authorizes nothing further.

A decision belongs to its node visit, not to the claim or lease that opened it. A visit's lifetime does not make the
decision's stamp equal the arrival's: a graph gate's decision is stamped at the arrival's epoch, one a requeue opens at
the chunk's latest epoch, and a runner-configured gate's at its producing attempt's exit; the last two can be later. A
visit holds at most one unconsumed decision: a fresh gate submission while the visit already holds one is refused and
appends nothing — no decision, no artifacts. A visit found holding more than one refuses every exit and gate, naming
them, rather than choosing between them.

A decision records whether the graph declared its gate or a named runner's configuration imposed it. A runner declares
its gate set to the hub, which reports it and never enforces it.

A runner-configured gate covers only the nodes the runner executes. The hub reports a gate that names a hub-executed
node, or a node no non-retired graph has, as not enforceable, with the reason. The report is derived from the tenant's
current graphs on every read, so a graph that gains the node as a runner node clears it. It refuses nothing: the runner
still holds its configured gate set.

## Resolution

A decision passes through two states, each derived and never stored. It is *waiting* while no resolution references it,
and the chunk derives `waiting_on_human` from a waiting one; the wait ends at the person's resolution. It is *closed*
once a fact consumes it, which can come later than the resolution. Resolution is recorded once — first write wins, like
an answer ([./asks.md](./asks.md)) — and the holding runner then writes the ordinary transition
([../work/transitions.md](../work/transitions.md)) referencing the decision: the runner still advances the chunk. Until
a closing fact references a runner-configured gate, a plain completion out of that node visit — one naming no decision —
is refused, whether the gate is still waiting or already resolved: only the transition naming the decision moves on, and
only to the resolved choice of the current visit's decision. The current holder carries that decision at its own fence —
the same claim at a later lease, or a new claimant after a detach or release: its completion must clear the current
lease fence, while the decision still belongs to the visit. The holder of the live route may also carry the decision of
a visit a restart opened at the restart's own epoch, with no lease, on the terms
[../execution/fencing.md](../execution/fencing.md) owns. A new claimant consumes a resolved decision with that
transition rather than rerunning the worker. Approval is the visit's, never the claim's. A return to the gate through
another transition, migration, or restart is a new visit, and the earlier visit's decision cannot authorize it. A
resolution to a `requires_checks` choice over a red check is accepted — a human's judgement is not bound by the gate
that binds an agent — and is recorded as an override with the resolution. The resolution records who chose what, and may
carry the resolver's note ([./asks.md#a-persons-note](./asks.md#a-persons-note)); a losing resolution's note is dropped
with its choice. A decision closes by one of:

- the holding runner's transition — the ordinary case;
- a migration record, when the chosen choice migrates cross-graph — a migration writes no transition
  ([../work/migration.md](../work/migration.md));
- an escalation, when that migration's target is unresolvable;
- an escalation, when the chosen choice targets the reserved `escalate` ([../graphs/edges.md](../graphs/edges.md)
  §Escalation choices) — it writes no transition;
- an operator's restart, whose move off the gate closes it — no choice is invented for the runner to transition along. A
  restart closes a decision a person already resolved but the runner has not yet moved on, so no runner later acts on
  that resolution.

The chunk ending — `stopped` or `done` — closes a decision too. A decision closed undecided, by a restart or by the
chunk ending, leaves the open list, and resolving it is refused.
