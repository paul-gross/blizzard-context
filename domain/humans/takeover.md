# Takeover

A takeover is a person entering a held chunk's session interactively; the entry and exit are recorded facts. Spoke of
the human-entry hub, [../humans.md](../humans.md).

Ordinarily the chunk is already parked `needs_human`, so no live attempt is displaced.

## Entering

The reference session's recorded harness owner must be known and available to the runner. Entry resolves that owner
before recording the takeover fact; an unknown or unavailable owner refuses entry and records nothing, regardless of
what parked the chunk. A chunk carries at most one open takeover, so entry is refused while one is open. Entry is also
refused while a requeue through the holding runner is pending: the next fill would start a fresh attempt in the person's
workdir.

Entering through the wrapped verb ([./escalation.md](./escalation.md)) records the takeover fact with the daemon before
anything resumes, so no loop step can respawn or judge the held session while a person holds it. The same fact
authorizes the resumed session's verbs — `attach`, `ask`, `artifact …` — against the reference lease it names, active or
closed, without minting or reopening one. A closed reference lease rides no further completion, so there the
authorization holds but acceptance does not: an ask is refused, since nothing would forward it, and so is an artifact
submission, since nothing would publish it. A git-commit declaration is accepted, riding no completion.

The person acts on the hub with their own sign-in: a taken-over session, its subagents included, holds neither the
fleet's mark ([../execution/envelope.md](../execution/envelope.md#access-to-the-hub)) nor a hub credential the fleet
handed it.

## Forced entry

A forced entry into a still-worked chunk kills the live worker and fences the attempt's epoch, so the displaced worker's
late submission bounces (`bzh:epoch-fencing`, [../execution/fencing.md](../execution/fencing.md)). After a forced entry
the chunk keeps deriving `running`, not `needs_human` — nothing failed and nothing was invited. Forced entry is refused
once the attempt has already submitted its outcome: a fence minted behind a queued submission would never take effect. A
detach ([../execution/recovery.md](../execution/recovery.md)) of a chunk under a forced-entry takeover is legal, and
releases the environments under the person.

## While a person holds the session

No attempt runs during a takeover while the runner still holds the session's lease — which is why a forced entry leaves
the displaced worker's lease open rather than closing it. Where the escalation already closed the lease, on the ordinary
parked entry, the guarantee lasts exactly as long as the park: supersede that park at the hub and the held workdir goes
to a fresh attempt. The takeover contributes no condition of its own: the chunk goes on deriving from its own facts, and
carries human-in-session detail exactly while the takeover is open. Nor does the runner move the chunk on under the
person: it neither resolves a decided gate nor enters a node the hub advanced the chunk to. It still steps a chunk
parked at a hub node, and gives the environments back once the chunk ends. A runner restarted while holding such a chunk
re-adopts it on the same terms: while a takeover is open at the chunk's latest epoch the re-adopted attempt waits,
proceeding once the takeover ends or a fresh claim mints above the takeover's reach. The open takeover holds back
nothing else: a chunk the restarted runner should release, reclaim, or resume after a requeue is handled as usual.

An operator's restart ([../work/restart.md](../work/restart.md)) recorded against a taken-over chunk lands in full — the
hub keeps no takeover state to refuse it — and supersedes any park with it. Against a still-open lease the runner defers
the teardown indefinitely while the person works at the now-stale epoch, and ending the takeover lets the re-entry
follow; against a lease the escalation already closed, nothing defers the re-entry, so the restarted node's worker may
spawn into the person's workdir — an operator who restarts a chunk they have taken over owns that outcome.

## Ending

A takeover ends when the person leaves the interactive session. A chunk ending — stopped or done — while a takeover is
open closes the takeover fact through the hub's own terminal fact, though nothing infers a person is done. A runner
restarted mid-entry finishes the displacement it began and ends that entry, and the person enters again.

A takeover holds every epoch up to the highest of its reference lease's, its fence's, and the chunk's latest when it
opened — so an escalation's sessionless lease above the reference lease stays the person's — not the chunk for good.
Once the chunk's route is released and the chunk claimed again, the fresh attempt the new claim starts sits above that
reach and is the loop's, though the takeover itself stays open until it is ended.

Hand-back is a separate step, and explicit: the person requeues the chunk through the runner holding it
([../execution/recovery.md](../execution/recovery.md)), clearing the `needs_human` hold — a forced entry, which parks
nothing, has no such hand-back: the verb refuses a chunk that is not `needs_human`. The order is fixed: the holding
runner's requeue is refused while a takeover is open, so the session ends first and the hand-back follows. The hub's
requeue carries no such refusal, and supersedes the park; neither requeue is ever what ends a takeover. An operator can
end a takeover whose session is gone, which clears the runner's requeue refusal.
