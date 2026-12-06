# Acquisition

How a chunk is granted to a runner, what the route locates, and which writes give tenure back. Spoke of the
[execution hub](../execution.md).

Acquisition is the hub granting a ready chunk to exactly one runner able to run it — the one point of cross-runner
contention, where fleet exactly-once is upheld. The claim is claim-by-route: the runner peeks the ready queue in claim
order — urgency before rank ([../work/urgency.md](../work/urgency.md#claim-order)) — acquires the environments, and
posts the complete route; the hub accepts exactly one claim per chunk. A peek never raises a prerequisite: an urgent
chunk behind an unfinished one is passed over or held at as its marking says. The environment identifier is opaque to
the hub — it knows which environment, never what an environment is. What the grant obliges of the claimant's leases is
owned by [./fencing.md](./fencing.md).

Which entry a runner claims out of a peek carrying a [blocked marking](../work/statuses.md#the-blocked-marking) is that
runner's own choice on the unfiltered peek: by default it reaches past a marked entry for the first unmarked one in the
list it already holds, rather than spending an attempt on one it already knows is not yet claimable. A runner peeking
matched to its own capability snapshot instead has that choice made for it: the hub applies the same hold-or-pass-over
policy before ever handing back an entry, spanning both the blocked marking and the runner's own capability eligibility
together, so there is nothing left to reach past locally. Either way an operator's own runner config sets the policy —
hold at the first unusable entry and claim nothing that tick, or pass over it — strictness the runner chooses, not a
fleet-wide rule. The matched peek considers only chunks of the projects the runner serves, as the hub holds its
declaration: a chunk of any other project is skipped under either policy, never held at, and a runner serving nothing is
offered nothing ([../projects.md](../projects.md)) — nor through a binding the hub flags against its host
([./hosts.md](./hosts.md) §Bindings). A matched peek that names the projects it is asking for holds per project: an
unusable entry holds only its own project's later entries, and the scan goes on to the other named projects' chunks, so
one blocked project never stands in front of another's work.

An entry whose environment demand exceeds the bound workspace's per-claim limit is skipped under either policy, even
hold: it can never fit this workspace. The hub resolves the limit from the runner's project binding and the host's
latest report; without that evidence it admits demand one only. This is a per-claim limit, not available pool capacity.

A claim is refused first on the runner, before any race, on the first of these that holds:

1. It is not registered at the hub.
2. It is retired.
3. The hub's compatibility window refused the version it last registered with
   ([./responsibilities.md](./responsibilities.md)).
4. The hub has paused it.

Under the claim lock the runner is judged again before anything else — unregistered, then retired, then refused on its
version, so a runner whose standing changed since is refused as such, never on the chunk. The pause is not judged again
there. Then the claim is refused on the first of these that holds:

1. The chunk has ended (`stopped` or `done`).
2. Its route is held.
3. It is not `ready` ([../work/statuses.md](../work/statuses.md)).
4. A prerequisite is unmet — of any project, since a chunk may wait on another project's chunk
   ([../projects.md](../projects.md)).
5. The runner does not serve the chunk's project. The claim rechecks what the peek offered, and the refusal names the
   project.
6. The runner serves the project, but its bindings and its host do not admit the claim through the workspace it claims
   with: the binding is flagged against the host's latest report, the runner binds the project to another workspace, or
   the runner's subscription is outside its host's roster. The claim judges this against the host as it stands now, not
   as the peek saw it. The refusal names the project and says the runner is not admitted to it through the claimed
   workspace; it never names the workspace submitted. A runner registered with no bindings at all — which is not an
   empty set of them — is not judged on its workspace ([./hosts.md](./hosts.md) §Bindings).
7. The chunk's current environment demand exceeds that limit, or the route does not name exactly that many distinct,
   nonempty opaque environment identifiers. The hub rechecks demand and the latest host report under the claim lock.
8. The runner's capabilities do not fit the chunk. A runner reporting no capabilities fits no chunk: it is eligible for
   nothing, so the matched peek hands it no entry and a claim by it is refused, the same answer at both places.
9. The runner prepared the chunk at repository targets that are not the chunk's — it started work on branches the chunk
   no longer targets ([../projects.md](../projects.md#where-a-chunk-may-land)). It is refused and tries again.

Rekeying a route token is refused once the chunk has ended, as a claim on it is.

Tenure is sticky: consecutive node-steps of a chunk run on the holding runner, never re-queued between nodes.

## The route

The route is the locator fact making every held chunk findable: chunk to runner to workspace to environment, the
workspace being the one the runner binds the chunk's project to ([./hosts.md](./hosts.md) §Bindings). Route liveness is
not a proxy for being worked: a consumer folding routes into live occupancy must key on status.

## Giving tenure back

Four writes release a route by giving tenure back: detach, the hub's requeue of an escalated chunk, a migration that
re-queues the chunk onto another graph, and the holding runner's own release. After each the route is free and the next
claim fences the old runner out; what the chunk derives then rests on its remaining facts, and neither detach nor a
release supersedes any of them. What detach, the requeue, and the release each are is owned by
[./recovery.md](./recovery.md), which also distinguishes the hub's requeue from the holding runner's own.

Two gate waits give tenure back rather than keeping it: a transition-born cross-graph migration landing on a
human-judged runner node, which releases the departing claim and opens the destination visit's decision in the same
write, and a hub requeue that leaves a human-judged node's decision waiting ([../humans/gates.md](../humans/gates.md)).
Either way the chunk waits `waiting_on_human` with no live claim. It is not claimable until the decision resolves, and
then takes a fresh claim; meanwhile it reserves no runner or environment, and the release promises no filesystem
cleanup. Every other gate wait keeps the claim. Which decision the next claimant carries is
[../humans/gates.md](../humans/gates.md)'s.

Stop releases the route terminally — no next claim to fence — and a hub node landing the chunk's terminal releases it
too.

What does not release:

- A restart ([../work/restart.md](../work/restart.md)) keeps route, tenure, and environments, giving up only lease,
  epoch, and session: the holding runner re-enters the node in the same environments rather than the chunk re-queuing.
- A cross-graph restart records a migration that re-pins the chunk without re-queuing it — not one of the releasing
  writes.
- A migration landing on a hub-executed node re-pins the chunk without re-queuing it either: the chunk stays in the
  hub's hands ([../work/migration.md#landing](../work/migration.md#landing)), its route unreleased.
- A terminal chunk can still hold a live route: a terminal transition authored by a runner node (the done shape
  [../work/statuses.md](../work/statuses.md) allows) releases nothing, so a done chunk may keep its finisher's route —
  harmless, because the claim path refuses a terminal chunk outright, so the route confers no tenure.
