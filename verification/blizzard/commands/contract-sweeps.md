# Contract and restatement sweep detail (`bzh:matrix-command-contracts`)

<!-- the `###` sections below are machine-parsed by `blizzard-context:/scripts/check-registry-drift.py`'s `_sections(text, "###")` — at `##` it reads no sections at all. -->
<!-- rumdl-disable MD001 -->
<!-- The `###` headings, test-filename code spans, and `mise run` task names are machine-checked — keep them verbatim, in their sections. -->

These sweeps gate a shape rather than a behavior. Read [`../../blizzard.md`](../../blizzard.md) first for the short
command and the method-id inventory; [`../commands.md`](../commands.md) routes to the other methods' detail.

### blizzard:sse-contract

`mise run sse-contract` gates the SSE frame shape against the golden corpus `contracts/sse/`: `manifest.json`, the
`README.md` frame semantics, and one `<kind>.json` per frame kind. Each kind's golden cases carry between them every
field of its wire model, and every entry in a manifest's optional `deprecated` list resolves to a kind or a field a case
carries. The corpus is two self-contained scopes — hub at `contracts/sse/`'s top level (`blizzard.hub.events.broker`),
runner at `contracts/sse/runner/` (`blizzard.runner.events.broker`) — each with its own `manifest.json`, framing
constants, and reserved open-of-stream comment. Each scope asserts its own closure: the on-disk kind set, the
`manifest.json` kind list, that daemon's Python `EVENT_TYPES` tuple, and its TS event-type tuple must all be equal.

Both suites read the same physical goldens — no per-side copy — so moving a golden reddens the side that has not caught
up, and changing a side's shape without moving the golden reddens that side. Each drives both scopes; no runner-only
test module or spec basename exists — the method's surface is exactly these two files:

- The Python half, `tests/component/wire/test_sse_contract.py` (`blizzard:component-test`), drives the real
  `EventBroker.publish_*` helper per case and asserts `json.loads(event.data) == payload`, then validates the same
  golden against its `blizzard.wire.sse` model (`extra="forbid"`) and round-trips it losslessly.
- The board half, `web/projects/fleet/src/lib/sse/sse-contract.spec.ts` (`web:unit-test`), feeds every golden — framed
  exactly as its owning daemon frames it — through a stubbed `fetch` into the real `SseService`/`FetchEventSource`
  byte-stream reader and asserts on what reaches `SseHandle.events`.

Per-scope compile-time frame-field-spec descriptors — `HUB_FRAME_FIELD_SPECS` off `hub-events.ts`'s exported per-kind
interfaces, `RUNNER_FRAME_FIELD_SPECS` off `runner-events.ts`'s — stop compiling when an interface field is renamed or
dropped, and at runtime cross-check each golden's key set against its scope's spec. The compile-time half holds only
because each slot is authored through the spec's own exactness helper: a bare `Record<Keys<T>, true>` degrades to `{}`
when a kind has no fields in that slot, and TypeScript excess-property-checks nothing against `{}`, so a stale key there
would otherwise compile clean.

The runner scope carries a third assertion the hub scope has no counterpart for: each case of a kind that carries a
`cause` is named for that cause and must actually carry it. Four runner kinds' cases are key-set-identical, so the
key-set check alone cannot tell one from another and the case name would pin nothing
([`../evidence.md`](../evidence.md), `bzh:case-pins-its-own-name`).

`blizzard:manual-sse-probe` remains the method for what only a live socket proves — framing and timing, not field shape
— over either daemon's stream.

### blizzard:cli-contract

`uv run pytest tests/guards/test_cli_surface_contract.py` gates the `blizzard hub` and `blizzard runner` command trees
against the golden corpus `contracts/cli/`: one `<root>.json` per root group, each holding every command node
recursively reached from it — its full path, help text, short help, and its parameters' spellings, kinds, types, and
required/hidden flags, and each option's `help=` text, in declaration order.

Both the corpus and the live tree the test diffs it against are built by the same walker, `blizzard.tools.cli_surface`,
over plain `click` introspection (`click.Group.commands`, `click.Command.params`) — no invocation, no I/O. `build()`
recurses a root group into a nested `path`/`help`/`short_help`/`params`/`commands` shape; `export()` writes `hub.json`
and `runner.json` from it, and `uv run python -m blizzard.tools.cli_surface` is the regeneration entry point after a
deliberate CLI change. A command's raw `.help` is `inspect.cleandoc`'d the same way click's own renderer does, so the
corpus is not the interpreter-version-dependent artifact a docstring literal's compile-time dedent (3.13+) versus its
absence (earlier) would otherwise make it.

The guard is a pure equality check: an unknown field or a reordered parameter is exactly the drift this method exists to
catch. It holds the live tree to the golden, and `blizzard:compat` holds the golden to the supported releases, so
regenerating the golden clears this guard but not that one. The golden pins the rendered CLI surface across internal
restructuring.

### blizzard:config-contract

`uv run pytest tests/guards/test_config_contract.py` (`blizzard:unit-test`, so inside `blizzard:gate`) holds each
daemon's config document, `contracts/config/hub.json` and `host.json`, to the registry that renders it
(`blizzard.hub.config_keys`, `blizzard.runner.config_keys`) through `blizzard.tools.config_contract`. It fails when a
document is missing, when a registry changed without a regenerated document, when `flags` is anything but one open
table, and when a `replaced_by` names no home it admits. A home is a declared key, a `<path> in <file>.toml` key in a
named file, or a record kind the check lists explicitly; any other text fails. `blizzard:gate`'s drift step holds the
exporter's output to the committed files and to the tree: an exported document nobody committed reddens it. The
registries are held to the code from the other side by the suite itself, which runs with strict config reads on, and by
the per-daemon tests that load a file carrying every declared key.

Falsify it by adding a `ConfigKey` to a registry and regenerating nothing: the test reddens on the stale document.

### blizzard:store-contract

`uv run pytest tests/component/tools/test_store_contract.py` (`blizzard:component-test`, so inside `blizzard:gate`)
gates each store's schema document, `contracts/store/hub.json` and `runner.json`, against a head-migrated store. The
document is built from `schema.py` and the tree's head revision by `blizzard-export-contracts`, whose output
`blizzard:gate`'s drift step holds to the committed files; the test reflects a store taken from
`tests/support/scaffolding.py::migrated_hub_at` or `tests/support/runner_fakes.py::migrated_store_at` through
`blizzard.tools.store_contract.document_from_engine` and requires equality, `deprecated` marks excepted since reflection
cannot see them, with the applied revision standing for `head_revision`. The two checks close a pair: a `schema.py`
change without regenerating reddens the drift step, and regenerating without a revision reddens this test.

Its reach is SQLite only. Server defaults compare by presence, constraints by columns and referents, check constraints
by name, and indexes and column order not at all. The Postgres comparison, an empty hub store migrated to head and
reflected through the same producer, is `blizzard:rehearsal`'s Postgres leg ([`./rehearsal.md`](./rehearsal.md)).

Falsify it with a scratch revision that adds a column `schema.py` lacks, then regenerate nothing: the test reddens on
the reflected-only column. Delete the revision afterwards.

### blizzard:trace-contract

`uv run pytest tests/guards/test_trace_contract.py` (`blizzard:unit-test`, so inside `blizzard:gate`) gates the span
shape the hub assembles for a step, and a runner for a lease, against the corpus `contracts/traces/`: `dictionary.json`,
authored by hand, and one `golden/<scenario>.json` per seeded scenario, written only by regeneration —
`BLIZZARD_REGEN_TRACE_CONTRACT=1` on the same command, which rewrites the golden and never the dictionary. The seeds are
built from `tests/support/trace_fixtures.py` and `tests/support/runner_trace_fixtures.py` with no store and no
OpenTelemetry import.

The dictionary binds to the code and to the docs from both sides: its attribute names equal the declared sets of
`blizzard.hub.domain.observability.tracing.attributes` and `blizzard.runner.tracing.attributes` plus the resource keys;
its event names equal both modules' `EVENT_*` constants; its roles equal `SpanRole` and `RunnerSpanRole`, each bound to
its daemon's scope; its scope and version constants equal the code's; and its id vectors, a runner `worker` vector among
them, reproduce through `blizzard.foundation.trace_ids`. The golden's span names, event names, link reasons and
attribute keys equal the dictionary's — a newly declared attribute no seed emits fails the test rather than going
unpinned — and every value has its dictionary type. The live assembly must equal the golden byte for byte. The tables in
`docs/deployment/tracing.md` must equal the dictionary, and `docs/versioning.md` must name
`blizzard.trace.schema_version`.

The dictionary's `platform` section binds the same way: its scopes equal the hub's and the runner's
`PLATFORM_INSTRUMENTATION_SCOPE` constants, its HTTP and database semconv versions equal
`blizzard.foundation.platform_tracing.semconv`, and its attribute names equal the daemon-side platform keys, with the
`### Platform attributes` table in `docs/deployment/tracing.md` equal to them. Platform spans are not assembled, so no
golden covers them.

Falsify it by renaming one attribute constant, or one runner event name, in either `attributes.py` locally and observing
red, then reverting (`bzh:case-pins-its-own-name`). The change policy lives in `docs/versioning.md`.

### blizzard:egress-contract

`uv run pytest tests/unit/hub/egress/test_contract.py` (`blizzard:unit-test`, so inside `blizzard:gate`) gates the
`steps`, `invocations` and `events` datasets the hub exports against the corpus `contracts/egress/`: `dictionary.json`
and the view `.sql` files each dataset declares (`<dataset>_newest`, and for `events` `events_current` and
`events_by_version`), authored by hand, and the generated `_schema/*.v1.json` and `golden/<scenario>/` —
`BLIZZARD_REGEN_EGRESS_CONTRACT=1` on the same command rewrites those and the generated dictionary block of
`docs/deployment/egress.md`, never the dictionary or the views. The contract is authoritative and the code is checked
against it: the `DatasetSchema` built from the dictionary must equal `STEPS_SCHEMA`, `INVOCATIONS_SCHEMA` and
`EVENTS_SCHEMA` in column order, type, nullability and meaning, and its closed enumerated values must equal `StepKind`,
`StepOutcome`, `PrecededBy` and the `RECORD_*` constants. Each events column names the record types it appears on, and a
golden row fills only those.

The golden is the real `DirectoryEgressWriter` run over the shared tracing scenarios, exported in a first pass and a
second that repeats one step and one invocation, with the token, pass stamps and `exported_at` fixed; it holds
decompressed NDJSON files and manifests without digests. The NDJSON output must equal it, the Parquet output decoded
must equal its rows, and the Parquet Arrow schema must equal the one `ColumnType` maps the contract to. `_schema/` must
equal the contract rendered by the writer's own serializer and the bytes the writer places. The dictionary block in
`docs/deployment/egress.md` must equal the contract rendered, and the page's published newest-copy views run in DuckDB
over the golden, returning one row per identity at its latest `exported_at`; the two events views run there too, and the
test states each golden segment's expected outcome (upgraded, old-version-only, emptied, dropped, revived, exported
twice, two kinds at one place, a depth-two sidechain). `docs/versioning.md` must name the egress contract. `duckdb` is a
dev dependency, never an optional import, so the view check cannot skip.

Falsify it by changing one `meaning` in `hub/domain/observability/egress/schema.py`, a value in `step_row`'s output, one
`StepOutcome` value in the dictionary, or the view's `exported_at DESC` ordering followed by regeneration, observing red
for each, then reverting (`bzh:case-pins-its-own-name`). The change policy lives in `docs/versioning.md`.

### blizzard:restatement-sweep

The check fails on a census fact (`scripts/restated-invariants.json`) stated at an undeclared site (`new`), a declared
site no longer observed (`stale`), a declared non-owner site carrying no reason, or a designated owner not stating its
fact ([`../../../standards/one-prose-home.md`](../../../standards/one-prose-home.md)). The full command —
`mise run restatement-check` for short:

```bash
uv run python scripts/restated_invariants.py check --strict --owners --context-root ../blizzard-context src tests docs README.md web/projects ../blizzard-mock/src ../blizzard-context/verification/blizzard/gaps.md ../blizzard-context/verification/blizzard/manual.md ../blizzard-context/verification/blizzard.md
```

CI runs it as `gate / restatement sweep (blizzard:restatement-sweep)` in both repositories, from
[blizzard's `gate.yml`](https://github.com/paul-gross/blizzard/blob/master/.github/workflows/gate.yml) and
[this repo's](https://github.com/paul-gross/blizzard-context/blob/master/.github/workflows/gate.yml), over `blizzard`,
`blizzard-mock` and `blizzard-context` checked out side by side. Each sibling of the repository under test is checked
out at the pull request's same-named branch if it has one, else `master`. An unresolved `--context-root` refuses a green
rather than skipping silently. When one change spans two of these repositories, any run that reads one half beside the
other repository's `master` can be red until both halves are there: every pull request in either repository with no
same-named sibling branch, and the push-to-`master` run of the half merged first (in `blizzard` that also holds back
`push.yml`'s `dev-image`). Once the second half lands, update each stuck pull request's branch (merge or rebase onto
`master`): a re-run keeps the original merge SHA, so it still reads the second-half repository's old `master`.

Refresh a `new`/`stale` finding with `measure --write-sites`, which rewrites `sites[]` to the observed tree — never by
hand — plus a `reason` on any new non-owner site. `measure --write-sites` refuses a partial scan (a file skipped as
unreadable or unparsable) unless `--force`; `check` instead reports a skipped file as an informational `skipped` finding
without failing, so a clean verdict claims only the scanned files.

### blizzard:openapi-drift

`mise run export-openapi && git diff --exit-code -- openapi/` regenerates the committed hub and runner OpenAPI specs and
fails on any difference. The diff is working tree against index, so stage a regenerated spec before running it
(`bzh:drift-stage-not-route-around`). It is the Python half of `bzh:generated-client`; `web:client-drift` is the other
half. `blizzard:gate` runs it as its spec-drift step.

### blizzard:contract-drift

`mise run export-contracts && git diff --exit-code -- contracts/` regenerates the committed store schema and daemon
config documents and fails on any difference, working tree against index. `blizzard:gate`'s step also fails on a
document the exporter wrote that is not tracked, which `git diff` does not see: check
`git ls-files --others --exclude-standard -- contracts/` prints nothing.

### blizzard:docs-references

`uv run pytest tests/guards/test_operator_docs.py` asserts that every relative link and `#anchor` under `docs/`
resolves, and that every `blizzard hub` invocation in `docs/deployment/` walks to a command and its options in
`contracts/cli/hub.json`.
