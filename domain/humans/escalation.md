# Escalation

A chunk parks `needs_human` when the system runs out of moves; the escalation stands until something supersedes it.
Spoke of the human-entry hub, [../humans.md](../humans.md).

## What raises an escalation

A runner escalates when a worker's retries are exhausted, when it dies without a verdict past the retry cap, when its
spend cap is reached, or when an existing session's recorded harness owner is unknown or unavailable to it — no other
runner can resume that exact session, so nothing substitutes a different harness for it. It also escalates when no
acceptable harness can serve a mint: a fresh mint exhausts harness selection, or a retry's or an interrupted-claim
recovery's prior owner is outside the current acceptable set, so the fresh session refuses to switch owners. It also
escalates when a changed harness version refuses a launch and its one relaunch, spending no retry, since no launch can
succeed until the runner restarts. The hub itself escalates when a migrating choice's target graph fails to resolve,
when a node's bounce cap is crossed, or when a worker's taken choice or a gate's resolved choice targets the reserved
`escalate` ([../graphs/edges.md](../graphs/edges.md) §Escalation choices), when a step is stuck, when a hub node names
no action its hub knows — a stored `run:` no migration could translate — or when a node's outcome has no edge its graph
authors. A hub node naming an action its hub's catalogue lacks does not escalate: it routes the node's `failure` choice.
The hub also escalates when delivery's action is refused by its forge or landing: the repository's credential is
rejected, its repository is unknown to that credential, the forge lacks a capability the landing needs, a parked change
is closed or times out, or branch protection refuses a write to a branch ref (a refused merge does not escalate).
Exhausted merge methods, including none allowed, do not escalate: they bounce. Delivery also escalates when its
candidate has no CI checks under the repository's landing terms ([delivery](../artifacts/delivery.md)).

## Why it escalated

Every escalation records its cause, from a closed vocabulary, and a short detail, at the moment it is written:

| Origin                                                                                                                                                        | Cause                           |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| a worker's retries exhausted, or death without a verdict past the cap                                                                                         | `retries-exhausted`             |
| an existing session's recorded harness owner is unknown or unavailable                                                                                        | `owner-unresolvable`            |
| no acceptable harness can serve a mint                                                                                                                        | `no-acceptable-harness`         |
| a changed harness version refused a launch and its one relaunch                                                                                               | `harness-version-changed`       |
| the chunk's spend cap is reached                                                                                                                              | `spend-cap`                     |
| a node's bounce cap is crossed (hub-authored)                                                                                                                 | `bounce-cap`                    |
| a migrating choice's target graph fails to resolve (hub-authored)                                                                                             | `migration-target-unresolvable` |
| a worker's taken choice or a gate's resolved choice targets the reserved `escalate` (hub-authored)                                                            | `escalate-choice`               |
| a hub step's last three turns were all cut off at their deadline (hub-authored)                                                                               | `hub-action-stuck`              |
| a hub node names no action its hub knows — a stored `run:` no migration could translate (hub-authored)                                                        | `hub-action-missing`            |
| a hub node's outcome has no edge its graph authors (hub-authored)                                                                                             | `unroutable-outcome`            |
| a repository's forge refuses its credential, diagnosed by `forge-auth-refused` and [recovered by a check and a requeue](#a-refused-credential) (hub-authored) | `forge-auth`                    |
| a repository is unknown to its credential's forge, or the forge does not offer the capability a merge method needs (hub-authored)                             | `forge-config`                  |
| the forge lacks a capability a landing needs (hub-authored)                                                                                                   | `forge-capability-missing`      |
| a parked change was closed without merging (hub-authored)                                                                                                     | `change-closed`                 |
| a parked change exceeded its review timeout (hub-authored)                                                                                                    | `park-timeout`                  |
| branch protection refused the required branch operation (hub-authored)                                                                                        | `branch-protected`              |
| the allowed merge methods were exhausted, history only: delivery now bounces this as `method-refused` (hub-authored)                                          | `merge-method-refused`          |
| a landing candidate has no CI checks (hub-authored)                                                                                                           | `missing-checks`                |

A missing cause means the cause was not recorded, never that the escalation had none. A worker's ask is never an
escalation: it parks the chunk waiting on a human through a question, so no cause names it.

## A refused credential

A `forge-auth` escalation is written at a `deliver` step when the forge refuses the credential a landing acts with —
whether on obtaining the access the landing will use or on a landing call
([the credential](../projects.md#the-credential-a-source-or-repository-acts-with)). The hub settles why from the forge's
answer, as one refusal of a closed vocabulary: the token invalid, a permission missing, the kind of token unable to make
the call, an organization's authorization missing, or the managed identity or its grant refused.

The diagnostic is in two places, and neither ever carries the token. The escalation's detail names the repository and
its forge, the call that was refused, the refusal, the forge's own words, the credential the call carried, and the
remedy for that refusal. The `forge-auth-refused` event recorded with the escalation carries the same refusal and the
forge's sanitized answer ([../operations.md](../operations.md)).

Nothing the chunk did is undone: a change it opened stays open, and every repository it already landed stays landed.
Recovery is a loop a person drives:

1. **Fix the credential** as the remedy says.
2. **Check it** for the repository ([the check](../projects.md#the-credential-a-source-or-repository-acts-with)), which
   asks the forge read-only whether the credential can now do what the repository's landing needs.
3. **Requeue the chunk** at the hub ([../execution/recovery.md](../execution/recovery.md#requeue)). The requeue
   supersedes the escalation and the hub takes the `deliver` step again, reusing the open change and skipping every
   repository already landed, so each landing is recorded once.

The detail's last line carries the check and the requeue as two commands, with the credential, the repository, and the
chunk filled in. A refused call that carried only a secret, naming no credential, has no such line.

A requeue is never refused for want of a check. A step refused again writes a new escalation naming what is still
missing.

Three things near a refused credential are not this escalation:

- **Access the hub renews itself.** A managed token the forge rejects as invalid is obtained afresh and the call sent
  once more; only a rejection of the fresh one escalates. Every other refusal escalates at once. The exception to both
  is the forge refusing the one re-run of a check failure inherited from the base branch: even a rejected fresh token
  escalates nothing there. The hub logs the refusal and the step routes `failure`.
- **A credential the forge accepts but that cannot do the work.** A repository the credential cannot see escalates
  `forge-config`, and access lacking a capability the landing needs escalates `forge-capability-missing`.
- **A work source's refused credential.** It escalates no chunk: a refused read leaves the remedy in the item's error,
  and the forge-status pass records `forge-auth-refused` ([../operations.md](../operations.md)).

## The commands an escalation carries

A present wrapped takeover verb guarantees the raw resume command is present as well; the converse does not hold — the
raw command can appear alone, and either or both can be missing. The wrapped verb exists only when a runner composed the
escalation while holding a resumable session for the parked lease and still committed to its working environment(s). A
hub-authored escalation always lacks the wrapped verb: the hub has no runner runtime to compose one from. Composing the
wrapped verb also needs the runner's own location, but any runner new enough to compose it always knows that, so
location is never a distinct reason the verb is missing.

When the wrapped verb is absent but the raw command is present, the hub board renders the raw command as the primary
copyable command; the runner board shows it as plain text with no copy control.

## What the commands resume

Either command resumes the parked session itself, under the model and effort it actually ran with, read back from the
runner's record of that session, never re-derived — so the operator lands in the configuration the fleet was using. A
session predating that record gets a bare command rather than a guessed one.

## What each origin carries

- **Escalated before any worker session existed** — retries exhausted, or death with no session recorded: the escalation
  carries neither command and there is nothing for a takeover to enter.
- **Environments released while the session survived** — neither command exists, both being composed from a held
  workdir, and with the hold released there is nothing for a takeover to enter, even though a real session still stands
  behind the lease.
- **The recorded owner is unknown or unavailable** — the runner cannot dispatch to it at all right now, so there is
  nothing to compose a takeover from; the accompanying `owner-unresolvable` event names the recorded harness id and
  whether it is unknown or merely unavailable ([../operations.md](../operations.md)).
- **No acceptable harness can serve the mint** — the lease was never spawned and has no owner, so the escalation carries
  neither command; the accompanying `no-acceptable-harness` event records the selection, retry, or recovery refusal
  ([../operations.md](../operations.md)).
- **A changed harness version refused the launch** — a refused fresh spawn has no session, so its escalation carries
  neither command; a refused resume or judgement composes its session's takeover as any runner-composed escalation does.
  The accompanying `harness-version-changed` event names the harness and the refusal
  ([../operations.md](../operations.md)).
- **Bounce cap crossed** — the escalation carries neither command but never releases the runner's hold on the chunk, so
  any existing session carries over unchanged, and that prior state, not the escalation, decides whether takeover is
  possible.
- **Cross-graph target unresolvable** — reached through a worker's own live transition, the escalation carries operator
  guidance in place of the raw command — which graph to mint before requeuing, not how to resume — and the session
  behind it is real and reachable through the ordinary takeover check; reached instead through a human gate's resolved
  choice, no worker ran ([./gates.md](./gates.md)), so no such session guarantee holds.
- **Forge credential refused** — the hub writes the escalation, so it carries neither the wrapped verb nor the raw
  command; its recovery is [§A refused credential](#a-refused-credential)'s.

- **Escalate choice taken** — the hub writes the escalation, so it carries operator guidance in place of the raw
  command. Reached through a worker's own live transition, the session behind it is real and reachable through the
  ordinary takeover check; reached through a gate's resolved choice, no such session guarantee holds
  ([./gates.md](./gates.md)). No transition is recorded, and a requeue re-runs the node — or, at a human-judged node,
  opens its decision again ([./gates.md](./gates.md)).

## Whether a takeover can enter

A present wrapped verb is the supported takeover entry point ([./takeover.md](./takeover.md)). But whether takeover is
possible is independent of what commands the escalation carries: entering a session checks directly whether a runner
still holds the chunk with a session behind its active lease, or otherwise its most recent lease with a session, never
the escalation's contents — an escalation carrying nothing can still be takeable. The reference session must also meet
the harness-owner entry condition in [takeover's Entering section](./takeover.md#entering), whatever parked the chunk.

## Supersession

An escalation closes by supersession, never resolution — no resolved fact exists to write. What supersedes one:

- a requeue, which makes the chunk leasable again or, at a human-judged node, returns it to waiting on its decision
  ([./gates.md](./gates.md));
- the next attempt's lease minted on the chunk;
- an operator's restart ([../work/restart.md](../work/restart.md)) handing the work back at its own fresh epoch;
- the chunk ending, stopped or done.

The chunk-ending arm exists because an ended chunk never mints another lease on the escalating runner — without it such
escalations would stand forever. The runner-side close lags the hub's: the escalating runner learns of the supersession
on its next reconciliation — after a redeploy, if it is too old to sweep — and only then drops the chunk from its own
list and panel.

## Projection into the operational event log

An open escalation also appears as one `needs-human` event in the unified operational event log
([../operations.md](../operations.md)), projected at read time.
