# Nodes

A node is one station in one graph, in the definition routed from [../graphs.md](../graphs.md); same-named nodes in
different graphs are distinct, correlated only by name. This file states the node's facets and what each governs. Part
of the [domain model](../index.md). There is no node type — the distinctions are structural: a gate is a node with a
human-judged judgement, a hub-executed node one whose executor is the hub.

The facets:

- **`name`** — the cross-graph correlator: migration landing, artifact series, and runner-side gate configuration key on
  it.
- **`emoji`** or **`icon`** — the node's optional mark, at most one of the two; the graph takes the same pair beside its
  own name. `icon` names an image file by its path from the definition, and submitting the definition sends the image
  itself in place of the path, so a definition still naming only a file when it reaches the hub is refused. Mint refuses
  a mark [../marks.md](../marks.md) does not admit. Nothing about how the node runs reads it.
- **`prompt`** — the node's invariant identity: what a worker at this station is asked to do. The arriving edge adds
  arrival context.
- **`session`** — how the worker's session starts on entry: `fresh` spawns a new session every time, and `resume` (the
  default) resumes the chunk's most-recent session on this runner. Either token may carry a name — `fresh:<name>`
  references a declared session, and `resume:<name>` names a declared session or a node, continuing the declared lineage
  or resuming the named node's most-recent leased session ([./declared-sessions.md](./declared-sessions.md) owns how the
  name resolves), and validation rejects a `<node>` the graph does not carry or a `<session>` naming no declaration. Any
  resume form falls back to spawning fresh when no matching session exists — never an error or stall. `session` governs
  entry only: a within-node retry always spawns fresh, and an operator restart forces a fresh session for the visit it
  lands ([../work/restart.md](../work/restart.md)).
- **`executor`** — names who runs the steps: a runner (the default) or the hub. A hub-executed node names an `action:`,
  one of the hub's own catalogued actions, and passes it arguments through `with:`, each one value or a list. It takes
  no agent turn, and a delivery node is just this shape. A hub-executed node may set `stuck_after`,
  `park_poll_floor_seconds`, and `action_timeout_seconds`, each a positive number winning over the hub setting it stands
  in for; a runner node may set none of them. `bzh:hub-node-action-shape`
  ([../../standards/hub-nodes/action-shape.md](../../standards/hub-nodes/action-shape.md)) owns how validation holds
  such a node's `action:`, `with:`, worker-only fields, and answers.
- **`mode`** — runner only. Omission and `agent` mean the same thing, including for graph identity. `shell` runs
  [named checks](#shell-checks) directly. An explicit null or unknown mode is invalid.
- **`checks` in agent mode** — inline commands the runner runs at worker exit and injects into the exit judgement as
  durable facts, so the worker judges against mechanical truth; a `requires_checks` choice may gate on them.
  `checks_cwd` (where checks run, relative to the provider's nonempty spawn root, or otherwise the single binding's
  workdir — mint refuses an absolute path or one escaping that root) and `checks_timeout` (per-check seconds) configure
  checks and are legal only on a node declaring `checks:`. An omitted `checks_timeout` takes the runner's check timeout
  setting (default 600 seconds per check) at lease mint. A check that overruns its bound is a red check, never an error
  — so a hung check reads as red to a `requires_checks` choice ([./edges.md](./edges.md) §Failure, not judgement)
  instead of wedging the exit. Authoring inline commands makes a graph application-specific by design
  (`bzh:app-agnostic-graphs` in [../../architecture/system-shape/graphs.md](../../architecture/system-shape/graphs.md)).
- **`produces`** — names the artifacts the node must submit ([../artifacts.md](../artifacts.md)); a worker node's prompt
  must instruct submitting each by name
  ([../../standards/worker-nodes/declarations.md](../../standards/worker-nodes/declarations.md)).
- **`nudges`** — runner agent nodes only. An exit that leaves a `produces:` name unsubmitted is resumed with a reminder
  instead of judged, up to the node's count per attempt, and each exited worker spends at most one. An omitted `nudges`
  takes the runner's nudge setting (default one) at lease mint; `0` judges such an exit at once, and so does an exit
  past the attempt's time limit.
- **`acts_on_hub`** — true or false, default false: marks a step whose agent acts on the hub rather than only on its
  chunk's work. Mint refuses it on a hub-executed node, a shell node and a gate, and refuses a graph where a marked node
  can share a session with an unmarked one ([./declared-sessions.md](./declared-sessions.md#sharing-and-acts_on_hub)).
  While the `agent-access` flag is off, such a graph mints with a warning naming the flag, and the envelope serves the
  node as unmarked; the graph read still shows the authored value. The runner resumes no session opened by a step whose
  value differs.
- **`retries`** — the bounded failure budget — crashes, verdict-less exits, reaps — and where exhaustion escalates; a
  judged failure edge never consumes it, the budget is per visit — a node re-entered through an edge starts it afresh —
  and neither does a verdict-less exit the runner classifies as its harness hitting a usage limit — that one parks the
  lease behind its subscription's floor instead ([../execution/throttling.md](../execution/throttling.md)). Omitting
  `retries:` does not lift the bound: the runner takes its retry budget setting (default two retries) at lease mint, so
  every other failure is budgeted whether or not the graph authored one. Mint refuses a retry maximum it cannot read as
  a number, naming the node.
- **`time_limit_seconds`** — a runner node's bound, in positive whole seconds, on how long one attempt may run on the
  wall clock from its lease mint. An attempt past its bound fails and spends the node's `retries` budget like any other
  failure. The clock runs on while the attempt waits — on an open ask, a takeover or pause, a usage limit, an overload
  backoff, or runner downtime — so a session resumed or found running past its bound fails on the runner's next pass,
  even where the wait itself consumed no budget. Omitting it takes the runner's time limit setting at lease mint, and
  with that unset an attempt has no bound. Mint refuses it on a hub-executed node, on a shell node, and at zero or
  below.
- **`judgement`** — how the exit is judged and the choices it produces — owned by [./edges.md](./edges.md).

## Shell checks

`mode: shell` requires `checks:` as a list of [named checks](../projects.md#named-checks), never inline commands. Each
entry is a mapping with a required `slug` and an optional `timeout`, or a bare slug shorthand: `lint` means
`{slug: lint}`. Both `timeout` and the node's `checks_timeout` take positive whole seconds. Each matching command gets
the entry's limit, else the node's, else 1800 seconds (30 minutes). A repeated slug takes its first entry's position and
limit. Minting needs neither a matching definition nor an available runner. The node may set `retries` and must declare
the [two outcomes](./edges.md#shell-outcomes). Its sole output is the implicit
[check report](../artifacts/series.md#shell-reports).

The node accepts no `prompt`, `session`, `checks_cwd`, `produces`, `nudges` or `acts_on_hub`, no judgement prompt or
`requires_checks`, no `time_limit_seconds`, and no hub fields (`action`, `with`, `run`, `poll_interval`, `poll_timeout`,
`stuck_after`, `park_poll_floor_seconds`, `action_timeout_seconds`). An edge cannot add an arrival prompt to it, and no
session may resume from it.

The runner checks the chunk's actual edits in its first held environment. Repository commands start at their worktree
roots and workspace commands at the environment root. The runner determines eligibility before any command runs:

- `always` needs no change comparison.
- `changed` qualifies a repository with a commit on HEAD absent from the local `origin` tracking branch for its captured
  base, or with staged, unstaged or non-ignored untracked changes. Being behind alone or having only ignored files does
  not qualify. The runner neither fetches nor resets the worktree.

Commands run one at a time. Files a command creates cannot change that attempt's selection. An unmatched slug is
skipped. With `[]`, no matches or every match filtered out, nothing launches and the node passes with `No checks run`.
