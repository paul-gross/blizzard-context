# Seeding a store to develop against (`bzh:store-seeding-guide`)

Develop and demo the board against a local store seeded directly by `blizzard-mock-data` (`tool:mock-data`); never point
`blizzard-mock-data`, `ng serve`, or any other dev surface at the hosted deployment, whose standing rule
`workspace:/context/project/hub-data-modes.md` owns.

Reach for the real wire path — a work source record, a minted forge fixture, and a real `POST /api/chunks` ingest — only
when the ingest path itself, rather than the data it produces, is what is under test. The sequence that path rides is
owned by `blizzard:manual-hub` in [`../verification/blizzard.md`](../verification/blizzard.md). Create the source with
`blizzard hub source create`; the hub reads its records on every call, so a created or edited source takes effect on the
next ingest with no restart. A source or repository created this way is the tenant's and linked to no project
([`../domain/projects.md`](../domain/projects.md) §What a project owns, and what it links), and an ingest refuses a
source its project does not link rather than linking it ([`../domain/projects.md`](../domain/projects.md) §Which project
an ingest goes into). So link the created source to the project the ingest goes into before the ingest —
`blizzard hub project link`, or a configuration document's `projects` entry (`bzh:config-apply`,
[`../architecture/system-shape/configuration.md`](../architecture/system-shape/configuration.md)).

## Running it

Every seeding command assumes a provisioned env whose shell vars have been sourced with `source <(winter env <env>)`,
and runs from the sibling `blizzard-mock` worktree under its own venv, as `uv run blizzard-mock-data …`.
`$BZ_HUB_RUNTIME` and `$BZ_RUNNER_RUNTIME` are winter-injected service vars declared in
`workspace:/.winter/config.toml`, not plain environment variables.

The direct store-seeding verbs except `scenario fleet` name their target store either as `--url <DSN>` (or
`$DATABASE_URL`) or as `--dir <runtime dir>`, the sugar that reads the runtime config's `db_url`, defaulting to the
directory's `data/hub.db` or `data/host.db`.

Run `uv run blizzard-mock-data reset --store hub --dir "$BZ_HUB_RUNTIME"` first whenever the store is not already
known-clean. When the goal is a clean env rather than one clean store, run `uv run blizzard-mock-data reset --env <env>`
instead: it resets the hub store, the fixture ledger, the fixture's origins, and the forge, applies the env shell, and
re-joins the env's runner itself, which `reset --store hub` leaves stranded.

## Seeding a board

`scenario board` seeds a whole board in one command and writes only the hub store:

```sh
uv run blizzard-mock-data scenario board --chunks 6 --stress --dir "$BZ_HUB_RUNTIME"
```

Reach for the per-concept `create` verbs individually when a scenario needs one hand-placed concept rather than a whole
board. `create chunk` prints the minted chunk id, so its output pipes into the sibling verbs that take the chunk as an
argument.

## Seeding both stores together

`scenario fleet` composes a second, runner-store half from the same chunk ids mirrored under one pinned runner id, so
the runner's own local panel renders leases, asks, escalations, takeovers, environments, and facts alongside the seeded
board:

```sh
uv run blizzard-mock-data scenario fleet --chunks 6 --seed 1 --hub-dir "$BZ_HUB_RUNTIME" --runner-dir "$BZ_RUNNER_RUNTIME"
```

It names its two stores explicitly and separately, and neither half falls back to `$DATABASE_URL`. A `--dir`-family flag
resolves only after `winter service up <env>` has brought that daemon up at least once, because the daemon's first start
is what writes the `blizzard-hub.toml` or `blizzard-host.toml` the flag reads `db_url` from. `--runner-dir` pins the
runner's id from the host file's one `[[runner]] id`, which only `runner init`'s join with that hub writes, and refuses
a host file with no runner, a runner with no `id`, or several runners. A `reset --store hub` strands the runner, and
`winter service restart <env>/runner` re-joins it under a new id — `workspace:/context/project/hub-data-modes.md` owns
why — so seed once the restarted runner's log shows a `tick end`.

Every row seeded into a runner store is stamped with its runner, as the runner's own writes are
(`bzh:runner-scoped-store`). A row of a table carrying `runner_id`, `runner_identity` aside, takes the id
`scenario fleet` pins or a `--dir` host file names, else the id the store's own identity row names; the store's required
`runner_id` refuses a seeded row with none of those. Each outbox row takes its `seq` from the runner's lane in
`outbox_counters`, advancing it in the same transaction. Each row of a sequenced fact table (leases, env bindings and
their releases, pause parks and their resumes, requeues) takes its `seq` from `fact_counters` the same way, without
which the runner's own release never closes a seeded binding. A hub store's `runner_id` columns are data, never stamped.

`fixture apply` is not a general whole-world seeding surface: it supports a subset of shell, runners, codebase, backlog,
graphs, gardening, and activity chunks. It uses service APIs for configuration and graphs and direct hub-store writes
for people, invitations, hosts, runners, chunks with their leases, questions, decisions, escalations, artifacts,
landings, bounces and usage, the event log, and historical garden proposals; a chunk's pull requests go to the mock
forge with their branches. An activity chunk's `runner: self` also writes the env runner's store and session files and
leaves its local pause engaged; an event naming `self` engages the pause too. The `blizzard-mock` repo's
`fixtures/guide.md` owns the supported fields and reconciliation behavior. `scenario board` and `scenario fleet` remain
the one-command preset surfaces for seeded worlds.

## Seeding an env whose daemons are up

A running runner daemon rewrites its store every tick, so `scenario fleet`'s mirrored chunks are composed dormant rather
than as live running leases — an active lease with no worker process behind it is reaped as a stalled attempt within one
tick. Leave the seeded runner's own local pause engaged and do not clear it from the panel: one click unbrakes FILL,
which claims the board's `ready` chunks and spawns real workers.

A seed made once the runner has registered survives every later restart or shutdown, daemon up or down: the runner's
token survives sealed in its host store, so it registers under the same id on every start, and the runner store is never
cleared. A reset of the hub store ends that, since the runner comes back under a new id the seed never pinned.

## When a write meets a moved schema

Every write is preceded by a drift guard: when the live store's schema no longer carries a table or column a composer
expects, the command fails loud and names the table and column rather than landing a silently-wrong row. The guard's
home is `blizzard-mock/src/blizzard_mock/mock_data/domain/schema_contract.py`.

Do not hand-edit a store's rows with raw SQL to work around a `SchemaDriftError` — fix the composer, or, if the schema
itself moved, treat the drift as the actionable signal it is.

## See also

- The `blizzard-mock` repo's `src/blizzard_mock/mock_data/README.md` — every verb's exact flags and defaults, and what
  `scenario board` and `--stress` seed.
- [`../verification/blizzard/tools.md`](../verification/blizzard/tools.md) — what `tool:mock-data`'s verb surface makes
  available for verification setup.
- `blizzard-mock:manual-seeded-board` and `blizzard-mock:manual-seeded-fleet` in
  [`../verification/blizzard.md`](../verification/blizzard.md) — the manual methods that exercise this guide's direct
  path on a live env, board alone and board plus mirrored runner.
- [`../domain/execution/fencing.md`](../domain/execution/fencing.md) (`bzh:epoch-fencing`) — the epoch a fresh claim or
  lease carries; [`../architecture/crash-correctness.md`](../architecture/crash-correctness.md) — the gapless
  outbound-buffer sequence invariant governing how the runner's outbound buffer sequences its facts.
