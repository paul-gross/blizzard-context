# A hub action is pure of the hub's data

What a hub action may touch while it takes a pass.

Parent: [../hub-nodes.md](../hub-nodes.md).

## An action reads only what it is handed and writes only through its sink (`bzh:hub-action-purity`)

**Rule.** An action under `blizzard/src/blizzard/hub/delivery/actions/` reads only its three inputs — the frozen
`Visit`, the forge handles it is handed, and its effect sink — and writes only by handing an effect to the sink and
waiting for it to be durable. An action that needs more declares it as an input the executor reads into the `Visit`
before the pass begins; it never reaches for it inside the pass. Every module under `hub/delivery/actions/` imports only
the allowlist, which the import gate in `blizzard/tests/guards/test_layering.py` owns as its own literal: the
standard-library modules that reach neither the environment, a process, nor a socket; the named `blizzard.foundation`
modules; the named pure modules of the hub's domain and its landing seam; and the action's own package. Every blizzard
module an action reaches, directly or through another, imports nothing that reaches a process or the network, and
touches no part of `os` but `os.urandom`. Each `Visit` is immutable all the way down, and each action is constructed
with no arguments.

A delivery marker a pass records takes the one `content` shape its name fixes: a PR reference,
`delivery-pr/<repo>/<number>` or the bare `delivery-pr/<repo>`, carries the JSON object
`{ "repo": "<repo>", "number": <integer>, "url": "<forge web PR URL>" }` whose `repo`, and `number` where the name
carries one, match the name; `merged/<repo>` carries the landed revision, and blank content records no landing;
`awaiting-external-merge` and `awaiting-external-merge/<repo>/<number>` carry no read content; the latter names the
parked PR. A no-code resolution uses a distinct durable marker whose key and content bind the repository record, base,
submitted branch, and commit; pure domain matching accepts it only for that same declaration. The marker is node-local,
while reconciliation considers resolved facts across the chunk. It is never a blank or fabricated `merged/<repo>`
revision. The chunk-artifacts store's delivery read, which feeds the hub's projection of these markers, skips a PR
reference of any other shape without error. What each marker means is [delivery](../../domain/artifacts/delivery.md)'s.

A rebase intent is named `rewrite-intent/<repo>/<number>/<digest>`, where the digest is SHA-256 of its canonical JSON
content. It binds the chunk, node, repository and repository record, forge, branch, base branch, submission and PR, plus
the admitted source, source base, pinned base and ordered source commits. It is durable before the update; matching
identity and content authorize proof of a replay, not the resulting head by themselves. Repeated rewrites require an
already-admitted source.

An empty-check observation is named `empty-checks/<repository-record-id>/<sha>` and carries a JSON object with `repo`
(the forge owner and repository), `policy`, `sha`, and `at` (the observation time as an ISO timestamp). It is scoped to
the node and epoch; its identity includes the repository record and candidate revision. A read that finds checks on a
repository supersedes each such observation of it with a marker named
`empty-checks-superseded/<repository-record-id>/<sha>`, whose content is that observation's `<sha>`.

A parked change merged at a head other than the submitted commit records `delivery-findings/merged-head/<repo>`, a JSON
object with `repo`, `submitted`, `merged_head`, and, where the forge could compare them, `compared_commits` (the
revisions between the two). Its neighbours `delivery-findings` and `delivery-findings/foreign-head` are markdown. Each
repository section of `delivery-findings` that did not land carries one fixed-form line, `` Cause: `<slug>` ``, naming a
delivery cause, then the forge's sanitized answer and links; a reader parses that line, never the prose around it.

**Why.** A pass runs on a thread shared by every tenant's passes, beside the process environment that holds the key
sealing every tenant's secrets. An action that could read the environment, open a process or a socket, write the store,
or take a collaborator through its constructor could leak a secret or decide an effect the executor never sees made
durable. Holding it to its inputs and its sink keeps every external effect it makes recorded before the next one
happens, and keeps the action testable from a fixture visit alone.

**Detect.** An import under `hub/delivery/actions/` outside the allowlist — the store, `os`, `sys`, `time`, `threading`,
an HTTP client, or a `blizzard.foundation` module the allowlist does not name; an attribute of `asyncio` that starts a
process or opens a connection; an allowlisted module that reaches a process or the network, or any of `os` but
`os.urandom`, behind it; a `Visit` holding a `list`, `dict`, `set`, `bytearray`, a mapping that is not a
`MappingProxyType`, or a dataclass that is not frozen; an action whose constructor takes an argument; a delivery marker
whose content departs from the shapes above. `blizzard/tests/guards/test_layering.py` fails the unit tier on each import
and the transitive reach, and `blizzard/tests/unit/hub/delivery/test_action_registry.py` on the visit's runtime values
and the constructions; planted cases in both prove each check fires. The allowlist is the test's own literal: a later
change that widens it names the module in its own spec.

**Do.** `garden-deliver` (`hub/delivery/actions/garden_deliver.py`) reads its `delta` and `proposals` from the visit's
node arguments, hands a `RecordGardenDelivery` to the sink, and answers from the `EffectResult` it gets back; the
executor runs the garden delivery recorder when it writes the effect, with the run context the action cannot hold. A
forge's client stays outside the package, behind the landing seam's role Protocols in `hub/forge/landing.py`.

**Don't.** An action reading `os.environ` for a token, building its own HTTP client, or importing a store adapter to
check a marker; an action taking a recorder in its constructor; a visit carrying the domain's `Chunk` or `Node`, whose
lists make it mutable through them.

**See also.** `bzh:domain-package-layers` in
[../../architecture/clean-architecture.md](../../architecture/clean-architecture.md) orders `hub/domain/actions/`;
`bzh:data-roles` governs the visit's types as domain models; the hub node's `action:` contract is
[action-shape.md](./action-shape.md).
