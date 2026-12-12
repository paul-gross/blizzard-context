# Delivery

How a chunk's work lands, and why landing is not itself the end. A spoke of the [artifacts hub](../artifacts.md).

Delivery is graph-authored content, not built-in engine machinery: a hub node (`executor: hub` plus `action:`,
[nodes](../graphs/nodes.md)) whose declared action is the delivery policy, authoring its outcome choices exactly like a
worker node's judgement ([edges](../graphs/edges.md)).

- **Resources and flows.** A hub step holds the resources it acts on — for a landing, each target branch it lands on —
  and each resource has one flow: an arrival-ordered line of the visits that hold it. A visit is submitted to its flows
  when its chunk reaches the hub node, and runs as a turn once it is the earliest eligible visit on every flow it holds.
  Steps on different branches run side by side, and a step holding no branch waits on none. A `pending` answer ends the
  turn and yields the branch until its poll is due, so a later visit can land before it. A parked `awaiting-merge` visit
  also yields the branch while waiting for a person's merge and is polled no more often than every two minutes. A visit
  takes one turn at a time, and a turn starts only while its chunk still stands at the node, so a re-submitted
  completion or a hub-advance never starts a second run, nor re-runs a node the chunk has left. A stop arriving mid-turn
  stops the chunk and releases its route immediately; the running turn may finish and record any landing it makes,
  closing its submission as stopped when the turn ends.
- **Only a `delivering` chunk starts a turn.** A chunk standing at a hub node is submitted to its flows and starts turns
  there only while it is `delivering` ([../work/statuses.md](../work/statuses.md)): a paused chunk waits for its resume,
  and one escalated, stopped, or done starts no turn.
- **Per-repository landing, with reconciliation.** A delivery action that lands a multi-repository chunk serially per
  repository records its own `merged/<repo>` marker immediately after each push; a re-run — after a crash, or a
  kicked-back redelivery — skips every repository whose marker is already durable. The engine imposes no per-repository
  landing shape of its own, but reconciles landed and matching no-code resolutions to distinguish finished work from
  incomplete delivery ([outcome protocol](../../standards/hub-nodes/outcome-protocol.md)). Even chunk-atomicity —
  checking every repository merges before pushing any — is one action's construction, not a property of delivery: a
  policy could advance repositories one at a time and accept a partial land, recovered the same way, per repository.
- **Delivery references.** A policy that opens a PR records it as a `delivery-pr/<repo>/<number>` marker — durable,
  idempotent, written mid-run as soon as the PR is known, before any wait or merge; it is a review reference, not a
  signal that a person must merge. A replacement PR gets its own marker, so the latest recorded reference for a repo —
  latest in the order the references were durably written — is open and superseded references remain closed history; a
  reference recorded under the bare `delivery-pr/<repo>` name is read the same way. Where two references' write order
  was never recorded and they share one write instant, which one is latest cannot be known; the read's deterministic
  pick is not evidence of the later write. The repo's `merged/<repo>` marker records a real landed revision, not the
  submitted branch tip. A delivery that cannot establish its landed revision records no landing for that repository. A
  policy that deliberately parks for a person's merge may author an `awaiting-external-merge` marker in the same or a
  later delivery epoch than its PR reference; a reference-specific wait identifies the PR a person must merge. Only a
  wait marker signals a human merge wait. The hub projects these markers alongside per-repo landing facts: closed PRs
  stay in history, while landed rows name only repos with a landed revision. What each marker's content carries is the
  hub node standards' to state ([delivery markers](../../standards/hub-nodes/delivery-markers.md)).
- **One record per visit.** A landing visit records its findings and its log once, at its end: each repository's checks
  in the state the ending pass saw them, one not concluded marked unfinished, and each landed revision. A waiting pass,
  `awaiting-merge` included, records neither, so what a reader finds is never an earlier poll's state. Every visit that
  returns the chunk to an agent records its own findings, so a re-entered agent never reads an earlier attempt's; where
  the action cannot write them — a forge silent while the final pass's visit is built, an overrun or raised pass, a
  refused visit — the turn that routes the bounce writes them. Each repository that did not land has a section opening
  with one line, `` Cause: `<slug>` ``, then the forge's sanitized answer and links; an error's section carries the
  exception's last line and points at the log, never a traceback.
- **Causes are a closed vocabulary.** `merge-conflict`, `unrebaseable`, `non-linear`, `multi-commit`, `method-refused`,
  `branch-rule/linear-history`, `branch-rule/signatures`, `branch-rule/review`, `branch-rule/required-check`,
  `branch-rule/other`, `behind-base`, `check-failed`, `check-inherited`, `checks-pending`, `forge-silent`, `credential`,
  `land-error`, `foreign-head`, `merge-undecided`, `visit-refused`, and `held` — another repository decided the outcome,
  or the repository's own escalation has no cause here (a closed or timed-out park, forge configuration or capability,
  missing checks), its section naming the escalation. A repository whose pass asks for a person gets a section too:
  `credential` for a refused credential, `branch-rule/other` for a protected branch, otherwise `held`. A credential
  refused or a capability missing while the visit is built escalates with no findings. A cause one repository owns is
  never another's: a repository the ending pass did not reach is `held`, naming what decided, unless the visit ended for
  a reason no one repository owns — a silent forge, a land error, a refused visit. A poll timeout's findings open with
  the time waited, then say no check failed only when that is what the pass read, else which checks are red or that no
  check state was read.
- **No code to land.** An empty commit set completes without a landing. A submitted repository resolves without a merge
  only when its submitted commit is proven contained in the intended base and its current branch and head are safe; an
  unreadable or refused comparison is not proof. Its durable no-code evidence matches the current declaration, so replay
  skips that work but a changed declaration does not. Resolved repositories need no flow resource and count as finished
  for reconciliation, not as landings. Fast-forward containment resolves the same way: nothing advances, so nothing
  lands. A park applies this proof to fresh work only where its forge offers the reads the proof needs; otherwise it
  opens its change and waits as usual. An already-merged change associated with a park is recovered before no-code is
  considered. A PR reference for a no-code resolution is history, not an open landing wait. Mixed delivery records
  landing facts, revisions, events, and traces only for repositories actually merged.
- **Conflict is a judged, authored outcome**, not an engine special case: a dirty repository, or one whose head its
  landing method cannot land, is one of the action's own outcome choices, routed to whatever edge the graph authors — a
  node that resolves the conflict, one that rebuilds, or any other — and the markers already recorded stay durable,
  outliving the conflict for a later attempt to reconcile against.
- **Checks and empty results.** `merge-on-checks` and `fast-forward` check the actual candidate revision. A successful
  empty check read is not green by default: the first observation waits, and an empty read of the same revision after
  ten minutes escalates as missing checks. A different revision starts its own observation. A repository may explicitly
  opt in to landing with no CI; that permits an empty result, not a failed, pending, or unreadable check result. A later
  read finding checks on the repository supersedes the observation. If the overall delivery deadline expires with an
  observation still standing, it escalates as missing checks without claiming a later read confirmed the absence. A
  parked change remains a person's merge decision.
- **Required history.** Each repository specifies the history required of work delivered by `merge-on-checks`: `any`
  (the default), `linear` (no merge commits), or `single-commit` (one non-merge change commit). The rule applies to
  commits reachable from the submitted head but not its observed base, so a conforming head may be behind. It changes no
  forge setting and does not govern a person's merge, `fast-forward`, or `park`. A proven violation bounces immediately
  with `multi-commit` for more than one commit under `single-commit`, otherwise `non-linear` for merge commits; findings
  name the rule, count, and forge-allowed methods. Incomplete evidence waits rather than establishing conformance,
  though a proven excess count is enough to bounce. For a worker repairing a bounce, the
  [feature delivery workflow](../../workflows/feature-delivery.md) routes to the node's repair instructions.
- **Automatic method choice.** For GitHub `merge-on-checks` with `any`, the forge offers allowed methods in preference
  order: merge commit, rebase-merge, then squash. `linear` uses only rebase-merge and `single-commit` only squash; if
  the required method is disabled, delivery escalates as `forge-config`, naming the configured methods, without
  fallback. Before a strict-history merge, the base is rechecked; a moved base waits for a fresh comparison. Already
  merged changes can still be recovered. With `any`, a method-specific incompatibility permits trying the next allowed
  method — never for an unlandable head, which bounces (below); exhaustion, or no allowed method, answers `failure` at
  once with the cause `method-refused`, the allowed set and reasons. A behind change uses a rebase update under strict
  history or when merge commits are disabled. The updated head must be admitted and checked independently before
  landing: its checks must pass or be neutral, or its successful empty check read must be permitted by `allow_no_ci`.
  Results from the prior head are not reused. Rebase-merge and squash can produce a different landed revision, which is
  recorded without another post-landing check. Repository method settings are distinct from adapter and credential
  capabilities.
- **An unlandable head bounces at once.** The first effective method is the one the repository lands by, and no later
  method stands in for it on a head it cannot land. When that method is rebase-merge and the forge reads the change as
  not rebaseable — typically a head carrying merge commits — `merge-on-checks` answers `conflict` as soon as it reads
  the change, without reading checks or waiting out the poll timeout; an unknown answer never bounces. A rebase-merge
  the forge refuses as unrebaseable, the read having raced it, bounces the same way, after any repository already landed
  in that pass. Both name the cause `unrebaseable`, the change, and the allowed methods in the findings. The findings of
  a `merge-on-checks` bounce it judged — a dirty or unlandable head, a foreign head, failing checks — and of a poll
  timeout whose final pass read the change name the repository's allowed merge methods, so a repair brings the branch up
  to date by a method that lands; findings without them leave the repair to rebase, which every method lands.
- **A refusal only the branch or settings can clear ends the attempt.** A merge refused by a linear-history rule on a
  branch carrying merge commits, or whose commits cannot be read in full, answers `conflict` at once; with no merge
  commit it is a refusal of that method, and under `any` the next allowed method is tried; a forge that does not answer
  that read leaves the attempt waiting as `forge-silent`. A signature rule, or any other or unrecognised protection
  rule, answers `failure` at once; when the refusal names no rule, its cause names one only where the branch's rules say
  it could have refused — linear history on a branch carrying a merge commit, else signatures — and is
  `branch-rule/other` otherwise. A refusal naming only required checks or review, a stale head or base, or one the
  forge's answer cannot classify waits, since the next poll can see something different; its cause is named if the poll
  times out. A refusal naming several rules ends the attempt if any one would. Repositories already landed stay landed.
- **The policy is the repository's.** How a change lands is a fact about the repository it lands in: each repository
  record carries a landing policy, and the `land` action runs each repository's own. A policy is accepted only on a
  forge that offers its required capabilities. The policies are:

  | Policy            | Landing behavior                                                                                      |
  | ----------------- | ----------------------------------------------------------------------------------------------------- |
  | `merge-on-checks` | Default; opens a change, updates it from the base, and merges when its checks and history permit.     |
  | `fast-forward`    | Checks the work revision, or a proven merge candidate when the base diverged, then advances the base. |
  | `park`            | Opens a change for a person to merge; their merge is authoritative, at its actual revision.           |

  The graph still decides where landing happens, by declaring its action in `deliver`;
  [feature delivery](../../workflows/feature-delivery.md) describes the shipped graph. Each commit pointer is resolved
  to its own repository record, which names the forge record it lands on, so a chunk may mix forges, owners, base
  branches and credentials. A landing refuses a visit where one `owner/repo` resolves to two repository records, since
  both would write the one merged marker.
- **Landing follows the project's order.** [../projects.md](../projects.md) §Where a chunk may land owns the landing
  order and the visit's terms.
- **A chunk delivers one project's work.** [../projects.md](../projects.md) §Where a chunk may land owns repository
  eligibility.
- **Environment retention.** The holding runner keeps the chunk's environments throughout delivery, until the outcome is
  known.

## Landing is not necessarily terminal

Landing is informational, not itself a terminal condition — only the graph's reserved terminal (`done`,
[statuses](../work/statuses.md)) is. The choice a delivery action answers on a clean landing may route straight to the
graph's reserved terminal or into a further node — the routing is authored, not fixed. A runner node routed after
landing runs in the holding runner's still-held environment; the terminal is reached by whatever choice the authored
routing eventually carries the chunk to.
