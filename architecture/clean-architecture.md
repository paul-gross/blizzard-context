# Clean architecture

The layering rules every blizzard daemon, the CLI, and the mock fleet are held to. Each rule below uses the slot
skeleton `winter-canon:/rule-shape.md` owns (`canon:rule-shape`), with its `bzh:` id carried in its heading.

When the behavior you are placing touches persistence or a controller, read
[`./repository-access.md`](./repository-access.md): it owns which repository each layer holds and what a domain call
takes. When a module under `blizzard/src/blizzard/hub/domain/` needs another concept package's types or data, the table
in `bzh:domain-package-layers` below decides whether it may import that package or the code must move.

When you add a runner loop step or give one something new to read, `bzh:narrow-seams` below owns the step's own context
Protocol.

## Domain core (`bzh:domain-core`)

**Rule.** Business rules live in a domain layer that depends on nothing outward — no FastAPI, SQLAlchemy, click, httpx2,
dishka, filesystem, or network — with frameworks, stores, and transports outside it, depending inward. The registry
interface (`blizzard.foundation.registry.interface`) is not a framework: an area's `wiring.py`, under `hub/domain/` or
in a runner concept package, imports it to declare the area's ports and services, and never dishka itself.
`runner/hosting/`, which runs the host's runners, may also hold the registry's `OwnedChild` Protocol, to store and close
a runner's child; it never reads the child's `.resolver`, and takes nothing else of the registry outside its
`wiring.py`.

**Why.** A domain core free of outward dependencies is unit-testable with no store or server, and survives a framework
swap untouched.

**Exception.** A harness binding package (`runner/harness/claude_code/`, `runner/harness/opencode/`,
`runner/harness/opencode_v2/`) is an adapter, not a concept package: it may bind a process or the filesystem, so it is
exempt from `tests/guards/test_layering.py`'s check on the `os`, `shutil`, `subprocess`, and `tempfile` imports and
still held to its check on the framework packages — fastapi, starlette, sqlalchemy, click, and httpx2. The binding set
is named explicitly, so a new binding fails `tests/guards/test_layering.py` until it is named. Any other module's
stdlib-driver import needs a reasoned entry in the per-module exemption map in `tests/guards/test_layering.py`, which
admits only the packages it names; an entry whose module no longer imports a package it admits is stale and fails the
check. Pure path arithmetic (`posixpath`, `PurePosixPath`) needs no exemption. The binding packages sit outside the
disk-call rule (`blizzard/contracts/ast-grep/rules/runner-domain-core-disk-calls.yml`) as they sit outside the driver
check. A read of prose shipped inside the package itself (the harness prompt and workspace-prompt sample files) carries
a per-site `# ast-grep-ignore` with its one-line reason, never a module-level exemption, since those modules also hold
domain code; a suppression whose site no longer matches fails the structural gate.

**Scope.** A runner domain-core module is any module of a `bzh:domain-package-layers` runner node outside an `internal/`
package (`_runner_domain_core_files`): a concept package's public surface holds its models, ports, and the services
carrying its rules, and the adapter binding a framework or driver sits in its `internal/`.

**Detect.** A domain module importing any of those packages, or a business rule reachable only through a store or HTTP
app. `tests/guards/test_layering.py` fails the unit tier on a `hub/domain/` module, or a runner domain-core module,
importing fastapi, starlette, sqlalchemy, click, httpx2, dishka, os, shutil, subprocess, or tempfile. The ast-grep rule
in `blizzard/contracts/ast-grep/rules/runner-domain-core-disk-calls.yml` fails a runner domain-core module calling
`exists`, `is_dir`, `is_file`, `resolve`, or `iterdir` with no argument, or `mkdir`, `read_text`, `write_text`, `glob`,
or `unlink` with any; it reads the call's shape only, with no typing, so a zero-argument call of one of those names on a
non-Path receiver is matched too. It does not see any other pathlib method (`open`, `stat`, `rename`, `touch`,
`read_bytes`, `write_bytes`, …), builtin `open`, or a call through a stored bound method — it narrows disk I/O in the
domain core, it does not prove its absence. The layer gate already keeps every such module off `blizzard.runner.store`
and `blizzard.runner.api`, which no row lists. The same layer walker fails a `hub/domain/` module importing
`blizzard.hub.config` or `blizzard.hub.delivery`, in any import form.

**Do.** `blizzard/src/blizzard/hub/domain/` and the runner's concept packages (`runner/leases/`, `runner/lifecycle/`,
`runner/tracing/`, …) import no web, ORM, or CLI package; `hub/api/`, `hub/store/`, `runner/api/`, and `runner/store/`
depend on them, never the reverse. The hub-JWKS seam `IJwksCache` sits in `runner/auth/jwks_cache.py`; its httpx2
binding sits in `runner/auth/internal/http_jwks_cache.py`, built only in the app composition root. The runner's FastAPI
federation router lives at `runner/api/federation.py`, not under `runner/auth/`. A config value the hub domain reads is
a domain-owned type the config edge builds (`hub/config.py` parses and renders; the domain holds the value). A domain
service types a delivery collaborator by a domain Protocol, as `ApplyService` does with `IHubStepWake`.

**Don't.** A domain function that opens a SQLAlchemy session or reads a request object.

**See also.** `bzh:shared-kernel` owns which business rules leave a daemon's domain for `foundation/` — the ones both
daemons evaluate identically.

## Domain-orchestration split (`bzh:domain-orchestration-split`)

**Rule.** A concept's business rules live on its model — methods on its types, or pure functions in its own module —
taking loaded objects and plain values, the current instant included, and returning a decision: the fact or record to
write, or a refusal. A use-case service only orchestrates: it reads the clock, calls the model, hands the decision to a
port, and absorbs a lost write race. A controller only resolves ids, calls the service, and maps a domain error to its
status.

**Why.** A rule interleaved with ports is testable only through fakes and reusable only by copying, so it drifts outward
into a controller or goes unwritten. On the model it is tested by value, and the concept's legal transitions are
declared in one place.

**Scope.** A decision on a loaded object's state is a rule. Choosing what to load, ordering writes, the post-write
re-check that turns a lost race into the domain error, and the store's own freshness refusal are orchestration and
adapter concerns, not the rule restated — a store never judges the rule itself (`bzh:store-refuses-stale`,
[./system-shape/exclusive-writes.md](./system-shape/exclusive-writes.md)). The rule binds where a decision is made, not
its form: a pure function the service calls already complies.

**Detect.** The anemic domain model — types that carry state while services decide for them. Its tells:

- A `*Service` method raising a domain error from a field of an object it was handed.
- A rule whose branch a test reaches only through a fake repository or clock.
- A controller raising a 4xx for anything but an unknown id or a mapped domain error.
- A concept carrying a state with no declared table of which verbs are legal from which state.

The fix is the pass [`../workflows/domain-orchestration-split.md`](../workflows/domain-orchestration-split.md) owns
(`bzh:domain-orchestration-split-pass`).

**Do.**

```python
class Finding:
    def supersede_into(self, absorber: Finding, *, note: str, actor: str, at: datetime) -> FactEntry:
        if not absorber.live:
            raise AbsorberNotLive(absorber.finding_id)
        return FactEntry(finding_id=self.finding_id, kind="superseded", at=at, note=require_note(note), actor=actor)


class FindingExitService:
    def supersede(self, findings: Sequence[Finding], absorber: Finding, *, note: str, actor: str) -> None:
        at = self._clock.now()
        self._repo.record_facts([f.supersede_into(absorber, note=note, actor=actor, at=at) for f in findings])
```

**Don't.**

```python
class ProposalClosureService:
    def pass_(self, proposal: Proposal, *, reason: str, by: str) -> Closure:
        if not reason.strip():  # a rule, reachable only past the repository and clock this service holds
            raise PassReasonRequired()
        at = self._clock.now()
        ...
```

**See also.** `bzh:domain-core` — what the model may not depend on. `bzh:domain-takes-objects`
([./repository-access.md](./repository-access.md)) — an id a rule needs arrives as its loaded object.
`blizzard/exemplars/python/exemplar/hub/domain/permits/` ([../exemplars/index.md](../exemplars/index.md)) — the split as
reference code: the model deciding, the service orchestrating, and a route mapping each refusal.

## Dependency inversion (`bzh:dependency-inversion`)

**Rule.** The inner layer owns the interface and the outer implements it — the domain declares the Protocol seam, and
the store, forge, harness, or workspace adapter satisfies it.

**Why.** An inner-owned interface makes the outer layer a plug the inner never names: swapping a store or forge
(`bzh:pluggable-seams`) touches only the adapter, and tests substitute fakes by type.

**Detect.** A domain service importing a concrete adapter, or a Protocol defined in the adapter package and imported
inward.

**Do.** `blizzard/src/blizzard/hub/domain/chunk/ports/` declares per-concept read/write Protocol pairs (for example
`IReadChunkRecordRepository` and `IWriteChunkRecordRepository`) alongside read-only seams such as `facts`;
`ChunkRecordStore` in `blizzard/src/blizzard/hub/store/internal/chunk_record_store.py` implements that pair
structurally, one adapter per seam, and the domain never imports any of them.

**Don't.** A domain module that imports `ChunkRecordStore` directly.

**See also.** `blizzard/exemplars/python/exemplar/hub/store/internal/permit_store.py`
([../exemplars/index.md](../exemplars/index.md)) — the reference for this seam: the domain-owned ports in the exemplar
`permits/model.py`, the `internal/` adapter implementing them, registered in the exemplar `store/wiring.py`, and the
area's `permits/wiring.py` aliasing the ports onto it; read it when building a repository.

## Dependency injection (`bzh:dependency-injection`)

**Rule.** Nothing constructs its own collaborators — every dependency is injected. A long-lived process has one
composition graph, a validated container: process-scoped collaborators are registered once in their owning area's
`wiring.py` and injected into both its served app and its driver. A short-lived CLI command opens its own container over
only the areas its verb selects.

A registered provider or a route takes each collaborator it calls as its own key. No other kind of parameter enters the
graph, and each kind keeps its place:

- **Service bags and locators** never: no hub services bag, `RunnerWiring`, `HostedServices`, generic resolver or
  process handle (`Resolver`, `HubProcess`, `TenantContainers`, `OwnedChild`), however wrapped.
- **Lifecycle owners** — `HostProcess`, `RunnerProcess`, `LiveRunner`, `StartingRunner` — are held only by the roots
  that open and close them and, for the last three, by the runner lifecycle in `runner/hosting/`; never taken by a
  provider.
- **Typed driver contexts** — `LoopContext` and the store bundles it is assembled from — are taken only by the loop
  driver's providers (`bzh:narrow-seams`).
- **Borrowed values** are lent into a scope by its opener, which alone closes them: the host config, the carrier's
  clocks and client factory, the operator trace, a `WorkerSession`, and the host-free app's leaf inputs — the store
  engine, clocks, tracing settings and hub clients lent to its process scope, and each runner child's `BuiltRunner`.
- **Plain records** are values a provider reads, not services: `BuiltRunner`, `RunnerConfig`, the `RunnerCompose`
  options.

**Why.** One validated graph refuses a missing dependency, a second owner, or a lifetime off its scope path when it is
built, not when a request first reaches it (`decision:adopt-di/container`). It keeps the app and driver from wiring
diverging copies of a collaborator, and lets tests substitute a fake store, a virtual clock, and a mock forge without
patching module globals.

**Scope.** The injected clock (`bzh:injected-clock`) is a member of this rule, not an exception to it. The CLI-root half
reaches a helper a command's own root calls into rather than repeating, provided the root passes in whatever varies, and
it is wider than the mechanical roster: `tests/guards/test_layering.py::_COMPOSITION_ROOTS` stays the narrower set of
modules that may import `internal/` (`bzh:internal-visibility`) or `blizzard.runner.composition` — `cli/command_root.py`
among them — and a CLI module outside it is not a violation.

**Detect.** A service instantiating a store, client, clock, or subprocess runner in its own body, or a module-level
singleton read directly. `tests/guards/test_recorded_graph_guards.py` runs every check in
`tests/support/container_guards.py` over one enumerator of every recorded graph (`tests/support/recorded_graphs.py`):
each hub shape, each host shape, the host of one, and each selected command graph. Each check fails a planted violation:

- Every graph builds, and declares no second owner, no lifetime off its scope path, no alias onto a doubled owner, no
  two roles over one key, and no defaulted constructor.
- **Bag signature.** No registered constructor, factory or resource, and no route's `FromDishka` parameter, takes a
  retired bag or locator, a lifecycle owner, or a store bundle outside the loop driver's providers.
- **Parameter classification.** Every parameter is a registered or context key, or its type stands in the guard's
  classification table under its class above.
- **Unregistered owned construction.** No module under `blizzard/src/blizzard/` hand-builds a class a graph owns outside
  that class's own provider or the wiring that registers it. A class registered under a generic key, as `HostRunnerSet`
  is, counts as owned, and a subscripted construction of it is judged like a plain one.
- **One adapter instance per port family.** No concrete adapter is the source of two owned registrations in one graph.
- **Root registration.** No root in `PROCESS_ROOTS` but the edge registrar calls a registration verb.
- **Edge-provider admission.** The edge registrar registers only a provider that takes an edge input or joins two areas,
  and refuses a provider defined outside `runner/composition.py` and `runner/loop_wiring.py`, an `unsupplied`
  declaration aside.
- **Service bundle.** No registered or context key is a field-only record holding two or more registered keys unless the
  classification table names it, and no route or gate dependency returns such a record or tuple unless it is an
  `@inject_sync` function whose every parameter is a `FromDishka` key, another such dependency, or a request value.
  `RETIRED_LOCATOR_NAMES` matches the `retired-locators` ast-grep list.
- **App-state slots.** Every `app.state.<slot>` that `runner/app.py` and `hub/app.py` assign, and that the bridge
  modules `runner/api/wiring.py` and `hub/api/resolution.py` read, stands in a classified table of lifecycle and bridge
  slots, and no slot is filled by `resolver.get(...)` of a registered key.
- **Handler locator.** Under `hub/api/` and `runner/api/`, no `.resolver` access, no call to a function returning a
  resolver type or `HubProcess`, and no read or write of the request's dishka container, outside the bridge functions
  `process_request`, `request_scope`, `admit_tenant_scope`, `bind_runner` and `host_request`.
- **Edit locality.** A service planted in an existing hub and runner area's `register`, with a consumer, passes every
  check through the unchanged root.

`tests/guards/test_hub_graph.py`, `test_host_graph.py`, `test_container_boundaries.py`, `test_command_graph.py`,
`test_dev_command_graph.py`, `test_host_command_graph.py` and `test_worker_command_graph.py` hold the per-graph checks
the enumerator does not: every route's `FromDishka` dependency resolves at the lifetime the route runs in (on the host,
an async route takes only `HOST_EAGER` services, and the host-free graph resolves or refuses as absent every one; a
served runner's route dependency stands in `_SERVED`); every registered verb's declared collaborators are registered; a
runner-lifetime provider takes no unbound connections; a wiring module imports no other area's wiring and no adapter,
other than an adapter package's own `wiring.py` naming its `internal/`, and a runner area's wiring only the registry
interface and its own package; under `runner/`, only area wiring and the process roots import a registration name
(`Registry`, `Ref`, `port`) or the registry interface module whole; dishka is imported only under
`foundation/registry/internal/` and, from `dishka.integrations.fastapi`, under `hub/api/`, `runner/api/` and
`runner/app.py`. The `*_imports.py` unit tests under `tests/unit/hub/cli/`, `tests/unit/runner/cli/` and
`tests/unit/cli/` load each verb in a fresh interpreter and fail one that loads another group's module, another area's
wiring, or a store, composition or guard module its path does not need.

`tests/guards/test_layering.py` fails the unit tier on any of:

- `blizzard.runner.composition` imported, in any form, outside the composition roots — fail-closed, with no per-name
  exemption.
- A `hub/` or `runner/` module — outside its own connections seam — acquiring `self._engine` instead of taking the
  injected `HubStoreConnections` / `RunnerStoreConnections` (`bzh:dependency-inversion`'s exemplar).
- `runner_store_bundle`, `build_production_harnesses`, or `HarnessHealthCache` called under `blizzard/src/blizzard/`
  outside `runner/composition.py`, `runner/host_root.py` and a runner area's `wiring.py`; or a concrete runner-store
  adapter named outside `runner/host_root.py` and its own package's `wiring.py`.
- A hub store acquisition inside a registered provider or any wiring module, or outside `hub/cli/local_root.py` for an
  offline hub verb; `host`, `init` and `migrate` acquire it themselves, for the hosted start and the store move.
- An engine opened anywhere under `runner/cli/` or in `runner/runtime.py`: those read the store through a command root's
  registered stores.
- A module under `runner/hosting/`, or `runner/host_seeding.py`, importing `click` or `blizzard.runner.cli`.
- A module anywhere under `runner/api/`, subpackages included, other than `runner/api/wiring.py` reading `app.state`;
  under `hub/api/`, any module other than `hub/api/resolution.py` reading it; or a `runner/` module naming
  `HubProxy.of`.

The ast-grep rules in `blizzard/contracts/ast-grep/rules/` hold the boundary in source (`blizzard:structural-gate`):

- `retired-locators` fails, anywhere under `blizzard/src/blizzard/`, naming a hub services bag, `RunnerWiring`,
  `HostedServices` or the retired registration class, and any `seams` attribute read.
- `registry-child-open-confined` fails `$X.open_child(...)` outside `foundation/registry/` and its unit tests: a child
  scope opens only through the registry's `open_child`.
- `runtime-owner-params` fails a parameter or field typed by `HostProcess` or `RunnerProcess`, bare, wrapped or quoted,
  outside the lifecycle roots and the runner lifecycle's modules; `runtime-owner-params.yml`'s `ignores` owns the list.
- `runner-cli-retired-entrypoints` fails, under `runner/cli/`, a call to or an import of a retired store-factory
  entrypoint, such as `read_stores` or `build_runner_transfer`.
- `cli-httpx-confined` fails any httpx2 import under `cli/`, `hub/cli/` and `runner/cli/` other than
  `cli/collaborators.py`; `cli-patch-not-seam` fails a test's `patcher.setattr(...)` on a `blizzard.` CLI path.
- `cli-refusal-body-confined` and `hub-cli-answer-decoded` hold the CLI's refusal and answer reads
  ([`bzh:clients-read-problem-types`, `bzh:clients-decode-answers`](./system-shape/fleet-wire.md)).

Ruff's `TID251` bans `UrllibServiceTransport` under `runner/cli/`; the adapter area's transport wiring builds it.

**Do.** A new service is born in its area's `wiring.py`, beside the concept it serves: the area aliases its read and
write ports onto the adapter `Ref` its root hands it and registers its services by class, naming no adapter and no other
area's wiring, and declares a port absent through `register_absent` in a graph that lacks it. An adapter is registered
in its own package's `wiring.py`, the one module beside its `internal/` that names it. A root composes areas and
orchestrates lifecycles; it registers nothing itself. When a lower area takes a sequence of collaborators that areas
above it define, the lower area declares the key and the highest such area's wiring provides it, so no import runs
upward (`UrgencyReferenceClearings`, composed in `hub/domain/cadence/wiring.py`).

The hub:

- `hub/process_root.py` is the composition root. `register_hub` declares, over the recording registry, the scope inputs,
  each store adapter, and each area over the `Ref`s the store wiring hands it; `build_store_backed` and
  `build_store_free` open the validated container over the borrowed connections, clock, settings graph, boot config,
  tracing, environment, hub actions and packaged loaders. Registering and building are separate, so a stand-in root
  reuses `register_hub` and adds an area before it builds.
- The store-free or settings-less graph declares each absent port, and a route that reaches one answers the store's
  unavailability. A value the root decides at boot is registered from a `register_hub` switch with `Registry.optional`,
  and its consumers take `T | None`.
- A process-scoped service that reads tenant state takes a typed tenant accessor, a role type the process root binds
  over `TenantContainers` once built (`StepHydrations` is the reference); a tenant's services resolve from that tenant's
  scope, never the unscoped process (`bzh:tenant-scoped-store`, [./system-shape/tenancy.md](./system-shape/tenancy.md)).
- A route takes each service through `FromDishka[...]` under `@inject_sync`: the process scope on every route, and on a
  tenant route a request scope beneath the admitted tenant's (`hub/api/resolution.py`).
- `hub/cli/runtime.py` owns the hosted engine and tracing, acquired through `hub/composition.py`, which builds only the
  borrowed context `hub host` supplies and the flow driver. `build_hosted_app` (`hub/app.py`) opens its process over
  them and resolves every owner it boots and serves; its cleanup is the process close, before `hub host` disposes the
  borrowed engine and tracing.

The runner host:

- `runner/host_root.py` is the host's composition root, and the running host serves from it.
  `register_host_infrastructure` composes the host infrastructure and every area. `HostConfig` is a borrowed host-scope
  value. `HostRoot.serving` attaches the host and the `RunnerCompose` options; `open_host_of_one` opens a host with no
  runner and `open_standalone_runner` a runner's child beneath it, which `runner tick` and the transcript verbs take
  apart to seed between them. The caller closes what it opened; a stand-in root adds its area through the
  infrastructure's `extend` hook.
- Each area's `wiring.py` registers its own host and runner services, and its share of the served graph; the host-free
  graph composes the same area registrations, with `register_store_free` / `register_host_free` declaring what it is
  lent no input for (`runner/hub/wiring.py`, `runner/leases/wiring.py`, `runner/status/wiring.py` among them).
  `runner/throttle/wiring.py` is the reference: it aliases the floor-clear write onto the usage-limit `Ref` and
  registers `SubscriptionFloorClearService`, or declares it absent.
- `runner/edge_wiring.py` is the edge registrar, a permanent composition root: it registers the edge providers through
  the one function each of the production and stand-in host graphs calls. It admits a provider whose signature names an
  edge input — a type of a top-level `runner/` module, as `BuiltRunner`, `RunnerConfig`, `HostConfig` and the
  `RunnerCompose` options are, or of `runner/api/` — or two areas' types; one that takes no parameter, as a provider
  opening a thread pool does; and one narrowing an input every app graph is handed, as `app_controlled_clock` narrows
  the clock. Admission does not claim a provider for the registrar: an area's wiring registers its own service over
  another area's port, as `runner/hosting/wiring.py` does `hub_noticed_retirement` over the hub area's, and
  `runner/wiring.py` reads `HostConfig` for the host infrastructure. An edge provider is defined in
  `runner/composition.py`, or in `runner/loop_wiring.py` when it builds or takes a type that module defines; the
  registrar defines none, and the host's runner reconcile and pass stepper (`runner_reconcile`,
  `registered_host_pass_stepper`) and each child's store binding (`runner_store_binding`) are defined in
  `runner/composition.py`.
- `runner/loop_wiring.py` holds the loop's providers, which the edge registrar registers on each runner child at the
  runner lifetime: `loop_context_factory` builds its `LoopContextFactory`, `resume_marking` its restart-resume hooks and
  `open_runner_stepper` its `RunnerStepper`, each a type the module defines, and `runner_status_service` takes that
  stepper. The module imports `runner/composition.py`, so a provider there cannot name one of its types. The factory
  takes the runner's long-lived capabilities in its constructor and each pass's values as arguments of
  `LoopContextFactory.build`; the stepper is a resource of the child.
- `runner/store/wiring.py` registers each runner child's bound connections and adapters over a bound role of their own,
  so an adapter never resolves the host's unbound connections. A new runner store is born there, through
  `_register_bound` or a factory over the bound connections, and the area owning its ports aliases them onto it in that
  area's `register_runner_store_ports`.
- One `HostRunnerSet` exists per attached root, each opened by the registered `HostRunnerSets` factory
  (`runner/hosting/reconcile.py`); the first root binds the registered process-lifetime set, which the reconcile and the
  per-runner accessors share, and a later root opens its own over the same roster.
- `HostRunnerSet` (`runner/hosting/reconcile.py`) alone opens and closes runner children, one per start attempt, through
  the `IRunnerChildren` its `bind` hands it. `ScopedRunnerChildren` (`runner/composition.py`) implements it: it holds
  the process scope, opens each child, and resolves the child's eager types and its roster entry. The set stores and
  closes a child and resolves nothing through it. It hands a runner's child, through `child_of`, only to the typed
  per-runner accessor `RunnerServices[T]` (`runner/composition.py`), which resolves one fixed key from that child and
  yields `None` for a closing one; a host pass reaches a runner's service only through such an accessor, never through a
  roster entry's fields. A runner's identity client, spawner, harness sets and trace export are resources of its child,
  torn down in reverse order. A child builds its roster entry, `RunnerProcess`, and what it is composed from
  (`RUNNER_EAGER`) as it opens, and a served runner its route services (`_SERVED` in `runner/app.py`) as it is wired, so
  a bad entry fails the start.
- What stays outside the container is lifecycle state: `HostProcess` holds the infrastructure scope and engine it owns;
  `LiveRunner` and `StartingRunner` (`runner/hosting/reconcile.py`) hold a runner's entry, child, resume hooks and
  drivers. The roster `HostRunnerRoster` is the borrowed host-scope value the infrastructure opens with, and
  `HostAttachments` the registered service naming the roots attached to it. A root outside the container resolves a host
  service from the infrastructure scope's resolver.
- A host service that exists only on some hosts is registered as `T | None` on every graph the app serves from, and the
  route that reaches it refuses by name. An app built without a host root serves from `open_host_free`, which opens a
  runner child per served runner over leaf inputs only — the store engine when it has one, clocks, tracing settings and
  hub clients lent to its process scope, and the child's own `BuiltRunner`, from which its store binding is built — and
  composes it from the hosted child's area registrations. Over no engine, each store-backed area declares its keys
  through its own `register_store_free`; an area whose host-only inputs it is not lent declares them through its own
  `register_host_free`, as an owned `unsupplied` factory a test can replace, or registers a default where a route serves
  without the host input (an empty `HarnessRegistry`, a `SelfTestService` reading its results store when it has one). An
  unsupplied service answers `503` through `ServiceAbsent`. A test substitutes a service by registry replacement before
  validation, through the `overrides` hook, never by handing a prebuilt service in.
- A host-root route takes its services through `FromDishka[...]` under `@inject_sync` from the host's process scope
  (`host_request`); a `/runners/{id}` route from its runner's child (`bind_runner`). A host route reporting per runner
  takes `ServedRunners`. `app.state` holds only the classified lifecycle and bridge slots, read only by the bridge
  functions in `runner/api/wiring.py`; a middleware is handed the values it reads when the app is built.

The CLI:

- A hub client verb declares its collaborators by type and takes them from a `COMMAND`-lifetime container
  `cli/command_root.py` builds per invocation over the shared and hub client areas; a verb needing another area passes
  its `register` as `area=`. A hub local verb opens at most one container on the hub's lifetimes through
  `hub/cli/local_root.py`, registering its own services at `PROCESS` in `hub/cli/local_wiring.py`.
- A runner verb opens its graph through its family's root: `runner/cli/daemon_command.py` for a daemon-client verb,
  `runner/cli/local_command.py` for a local verb, `runner/cli/host_command_root.py` for a dual-mode verb's stopped path,
  `runner/cli/local_root.py` for the offline invariant half, `cli/command_root.py`'s `command_scope` for `init`,
  `migrate`, `store reset` and `ingest`. A worker verb borrows the group's `WorkerSession` and never closes it. A verb's
  service arrives as an area passed to the root, never as an edit to it, and each root closes on success and failure.
- The CLI edge resolves what a test may swap from `ctx.find_object(<carrier>)`, defaulting to production; a test hands
  its own through `CliRunner.invoke(obj=...)`, and a command callback takes its collaborators from its container. The
  shared carrier is `CliCollaborators` (`cli/collaborators.py`), the CLI trees' one httpx2 import;
  `runner/cli/children.py` extends it with the launcher and the transports, which their areas' wiring constructs. A
  module-level factory a test patches is not a seam.
- A host start opens a seed root over its store, which judges the store and seeds the host's settings, records and held
  tokens, and closes it before the hosted root composes.

**Don't.** A coordinator that calls `ChunkRecordStore()` or `datetime.now()` inside a method; a module-level
`client_factory` that a test monkeypatches. A services bag brought back to carry a new service; a registered provider
taking a `Resolver`, a `HubProcess` or a store bundle to reach the services it uses; a single-area service registered
from the edge registrar.

## Narrow seams and step context Protocols (`bzh:narrow-seams`)

**Rule.** Type each collaborator's dependencies as the seams it uses, never as a bundle that carries every seam. A
registered provider takes no bundle; only the loop driver's providers do, to assemble `LoopContext`. Adding a runner
loop step, or giving a step something new to read — a probe, a config value, a store — takes three moves:

1. Put the logic in a step module, never inline in a `steps.py` phase: the driver holds `LoopContext` only to hand it to
   step modules. Combining a new check's result with existing ones is step logic too: the phase makes one call into a
   step module and branches on that one result.
2. Add the member to that module's context Protocol and to `LoopContext`. A member that lives as long as the runner is
   also a constructor seam of `LoopContextFactory` (`blizzard/src/blizzard/runner/loop_wiring.py`), which its provider
   supplies.
3. Keep a sentinel for that Protocol in `runner/loop/context.py`: the assignment
   `_<name>_conforms: type[<Protocol>] = LoopContext`.

A pluggable seam such as a probe (`bzh:pluggable-seams` in
[./system-shape/pluggable-seams.md](./system-shape/pluggable-seams.md)) is one member the step's Protocol declares; it
never stands in for that Protocol.

**Why.** A bundle parameter hides what a collaborator touches: a test must build the whole bundle, and a reviewer cannot
tell from the signature which state a change can reach. A narrow seam states the dependency in the type, so pyright
fails any caller that supplies less and any member the collaborator starts reading without declaring it.

**Scope.** The bundles are the runner's store bundles — `RunnerStores`, `RunnerReadStores`, the `IReadRunnerStore` /
`IWriteRunnerStore` Protocols they satisfy, `HostStores` and `HostReadStores`, all in
`blizzard/src/blizzard/runner/stores.py` — and the loop's `LoopContext`. `runner/store/wiring.py` assembles
`RunnerStores` and `HostStores` from the adapters it registers, and `runner/loop_wiring.py`'s loop-context factory and
stepper are the providers that take it. A route names each service it calls. The loop driver is
`runner/loop/context.py`, `runner/loop/tick.py`, and `runner/loop/steps.py`; the edges are everything under
`runner/api/` and `runner/cli/`. On the hub, every module is in scope, with no roster: each takes every service through
the container and holds no bag. Tests are out of scope: they act as their own roots.

**Detect.** A step or domain service typed by a bundle while its body reads a handful of the bundle's members.
`tests/guards/test_layering.py` fails the unit tier on each of these, and plants a temporary tree to prove each check
fires:

- `LoopContext` named, in any form, under `blizzard/src/blizzard/` outside the loop driver and the composition roots.
- A store-bundle name under `runner/` outside `stores.py`, `store/wiring.py`, which assembles the bundles, the loop
  driver, the composition roots, `runner/api/`, and `runner/cli/`.
- A composition root placed under `runner/loop/`, or a `runner/loop/` module importing `blizzard.runner.composition`.
- A `ctx` parameter or `ctx:` field under `runner/`, outside the driver, roots, and edges, not typed by a `Protocol` its
  own module declares; or a parameter or field of any other name typed — bare, module-qualified, or wrapped in a union —
  by `LoopContext` or another module's step context.
- A Protocol used to type a scanned `ctx` with no annotated assignment of `LoopContext` to `type[<Protocol>]` in
  `runner/loop/context.py`. The guard checks the assignment's annotation and value, not its target name; pyright checks
  that `LoopContext` satisfies the Protocol.

`tests/guards/test_recorded_graph_guards.py` fails a registered provider outside the loop driver's that takes a store
bundle, and `retired-locators` any module naming a hub services bag (`bzh:dependency-injection`).

The fix is to declare what the module reads, never to widen an exemption.

**Do.** A loop step module declares its own context Protocol beside its steps, inheriting the Protocol of any step it
hands its context to, and `runner/loop/context.py` proves the driver's bundle satisfies it:

```python
# runner/lifecycle/attempt.py: hands its ctx to a spawn step
class AttemptContext(SpawnContext, Protocol): ...

# runner/loop/context.py
if TYPE_CHECKING:
    from blizzard.runner.lifecycle.attempt import AttemptContext

    _attempt_conforms: type[AttemptContext] = LoopContext
```

A domain service takes one keyword parameter per repository seam:
`TakeoverService(clock, process, *, takeover, elicitations, local_api_url, harnesses_for_lease, workspaces, events=None)`.

**Don't.** A domain service taking `stores: RunnerReadStores` to read seven of its repositories, or a step dataclass
with a `ctx: LoopContext` field. A new gate added inline to a `steps.py` phase, reading a new `LoopContext` member that
no step Protocol declares.

**See also.** `bzh:seam-size-ceiling` ([./system-shape/seam-size.md](./system-shape/seam-size.md)) caps how wide one
Protocol grows; this rule governs which Protocols a collaborator depends on.
`blizzard/exemplars/python/exemplar/runner/disk/floor.py` ([../exemplars/index.md](../exemplars/index.md)) — a loop step
and its own context Protocol as reference code, with its sentinel in the exemplar `runner/loop/context.py`.

## Internal visibility (`bzh:internal-visibility`)

**Rule.** A package's `internal/` is private to that package: only the package that directly contains it, and every
module below that package, may import from it. Composition roots may import any `internal/`.

**Why.** `internal/` holds a package's adapters and helpers; a sibling package importing one couples to a concrete class
instead of the package's public surface, so the adapter can no longer change without breaking its neighbor.

**Scope.** Tests are out of scope: they are white-box and act as their own roots. The composition roots are the modules
`bzh:dependency-injection` names; there is no per-import exemption — a crossing is fixed, or its importer is a root.

**Detect.** A module outside `<pkg>/` importing a module under `<pkg>/internal/`, by absolute, relative, or
`from <pkg> import internal` form. `tests/guards/test_layering.py`'s generic check fails the unit tier on it, over every
`internal/` under `blizzard/src/blizzard/`, naming the owner. Ruff's `PLC0414` refuses an `X as X` re-export outside an
`__init__.py`; no check sees an assignment such as `name = InternalClass`.

**Do.** `blizzard/src/blizzard/foundation/store/batching.py` is the public home of the id-batching both daemons' stores
share.

**Don't.** A store adapter in one package importing an adapter or helper from another package's `internal/`, rather than
taking the seam or a public module.

**See also.** `bzh:sibling-adapter-independence` ([./repository-access.md](./repository-access.md)) applies a narrower
repository boundary even when both adapters are under the same `internal/` and this visibility rule permits the import.

## Shared kernel (`bzh:shared-kernel`)

**Rule.** `blizzard/src/blizzard/wire/`, `foundation/`, and `auth_core/` are the shared kernel both daemons import, and
none of them imports a blizzard package outside it — `hub`, `runner`, `cli`, or `tools` — directly or transitively.
Every vocabulary type a wire model carries has exactly one definition, in the kernel (`foundation/`, one module per
vocabulary); the daemons import it from there, with no re-export, mirror, or mapping layer. The business rules over that
vocabulary stay in each daemon's domain (`bzh:domain-core`), with one carve-out: a rule both daemons must evaluate
identically, so that neither accepts what the other refuses, lives once in `foundation/` as pure functions or methods of
frozen kernel types, with no I/O and no collaborators; a rule only one daemon applies stays in that daemon's domain.
Within a daemon, a `wire/` model is named only at its app boundary, which maps it to domain models (`bzh:data-roles`,
[./data-roles.md](./data-roles.md)).

**Why.** A wire model importing a daemon's domain type makes importing the wire load that daemon, so the hub loads
runner modules and the runner loads hub modules through it. The wire stops being the one place a vocabulary changes, and
a second copy of an enum — or of a predicate both daemons apply — drifts unseen until the runner accepts what the hub
refuses.

**Exception.** Two one-sided names stay in the kernel by decision, and a sweep does not re-raise them:
`Flags.fleet_answer` and `Flags.with_fleet_answer`, the two ends of one hub→runner exchange kept together as one
protocol; and `is_tenant_name`, which restates the wire's `TENANT_NAME_PATTERN` and `TENANT_NAME_MAX_LENGTH` and stays
beside them.

One effectful workflow also stays in the kernel by decision, and a sweep does not re-raise it against the purity clause:
`rotate_keys` in `blizzard/src/blizzard/foundation/secrets/rotation.py`, with that module's `_Target` key view and
`_reseal` step, which serve only it. It is an operational sequence over the key-provider, cipher, and repository seams —
it drives the key source's `mint`, `promote`, and `prune` through `IRotatableKeyProvider` — not a pure business rule;
the kernel owns it so that sequence has one implementation. Its effects run in a fixed order. It reads every supplied
repository's sealed rows and refuses a referenced key generation the key source lacks, before it mints. It takes the
target generation from the provider — freshly minted, or the current one where the source's generations are fixed
outside the process — and re-seals each repository through that repository's own atomic `reseal`. It promotes only once
every repository has succeeded, then re-reads the referenced generations and prunes. Recovery is staged, with no
rollback across tenants and key files: a later repository can fail after an earlier one's re-seals committed, which
leaves the old generation current and the ciphertext already written readable through the target generation. `_reseal`
is effectful as well — the cipher reads key material through its provider and draws a fresh nonce — and the
deterministic parts, `uncovered_key_ids` and `stale_seals`, are pure functions in
`blizzard/src/blizzard/foundation/secrets/sealing.py`. The exception names this workflow alone: it admits no other
`foundation/` I/O, no other effectful shared rule, and no class of workflows. It answers the purity clause only: whether
one daemon alone reaches the module is the layering test's allowlist question, and the entry there stands on its own
reason.

**Detect.** `tests/guards/test_layering.py` fails the unit tier on a kernel module importing a non-kernel blizzard
package, on any kernel module import loading a `hub`, `runner`, `cli`, or `tools` module in a fresh interpreter, and on
a hub or runner composition root loading the other daemon. The same module checks `from` imports of the kernel
vocabulary names explicitly listed in `_MOVED_HOMES` against their defining modules. The ast-grep rule
`bzh:shared-kernel` catches specific vocabulary shapes under `wire/`: classes extending `Enum`, `StrEnum`, or `IntEnum`,
and certain unqualified `Literal` annotations and aliases with two or more values. A closed vocabulary typed as plain
`str` is not seen and stays a judgment call. The layering test also fails a `foundation/` or `auth_core/` module that no
`wire/` module reaches and that only one daemon does. Reach follows imports through the kernel, and a `cli` module
counts as the sides of the daemon modules that reach it; a `tools` module is no side, and `internal/` and docstring-only
`__init__` modules are not judged. The fix moves the module into that daemon's domain, or gives it an allowlist entry
with its reason, which the check drops once the entry is stale. The check sees whole modules only: a one-sided rule
living as a name in a shared module is not caught and stays a judgment call. A business rule in `foundation/` that only
one daemon applies is that daemon's rule placed in the kernel; the fix moves it into that daemon's domain. One both
daemons apply that takes a repository, clock, or client, or performs I/O, is made pure, with the facts and the instant
passed in as values. The rotation workflow the Exception names is not such a rule, and stays effectful.

**Do.** A new enum carried on a `wire/` model that hub domain code also uses is defined once in a `foundation/` module;
`wire/` and `hub/domain/` both import it. A type no wire model carries stays in its daemon's domain.
`foundation/completion_gates.py` holds the node-step completion predicates — `Coverage.unmet`, `ChecksGate.violated` —
the runner judges before it submits and the hub re-checks before it accepts, and `foundation/usage_windows.py` holds
`admit_usage_window`, which the runner applies before it sends a usage window and the hub applies at intake.

**Don't.** A `wire/` module importing from `hub/domain/` or `runner/`, or a daemon-side copy of a wire enum paired with
a function mapping between the two. Two hand-synced copies of a completion predicate, one per daemon; or one daemon
calling the other over the wire for a verdict it can compute from the facts it already holds.

**See also.** `bzh:fleet-wire-additive` ([./system-shape/fleet-wire.md](./system-shape/fleet-wire.md)) governs what may
change on the wire; this rule makes the kernel the only place it can change.

## Screaming architecture (`bzh:screaming-architecture`)

**Rule.** Group functionality by the domain concept it serves and name the grouping for that concept, so the layout
announces what the system does, not what runs it.

**Why.** A domain-named layout lets a cold agent find a behavior's code from the behavior's name alone, without a
framework map.

**Detect.** One feature's code split across several technical buckets, or a package named for a framework or bucket
rather than for the concept it serves.

**Do.** Blizzard's concept packages sit inside each daemon — `blizzard/src/blizzard/hub/auth/`,
`blizzard/src/blizzard/hub/delivery/`, `blizzard/src/blizzard/runner/harness/`, `blizzard/src/blizzard/runner/leases/`,
`blizzard/src/blizzard/runner/lifecycle/`, `blizzard/src/blizzard/runner/transcripts/`. Hub delivery's domain types and
repository seams live in `hub/domain/delivery/`, separate from the delivery adapters. Inside
`blizzard/src/blizzard/hub/domain/`, the hub's business rules split the same way into the concept packages
`bzh:domain-package-layers` orders (`chunk/`, `execution/`, `operations/`, `garden/`, …); the runner's concept packages
sit directly under `blizzard/src/blizzard/runner/`, ordered by the same rule's runner table.

**Don't.** `models/`, `routers/`, and `crud/`, where one chunk change touches three unrelated directories.

## Domain package layers (`bzh:domain-package-layers`)

**Rule.** Put every hub-domain module in one of the concept packages under `blizzard/src/blizzard/hub/domain/`, and
every runner module outside the edges in one of the runner's nodes; import another package only where the importer's
table row allows it. Every hub package may also import `kernel`.

The data lives in the code, not here: the hub domain's table is `_DOMAIN_PACKAGE_LAYERS` and the runner's is
`_RUNNER_PACKAGE_LAYERS`, both in `blizzard/tests/guards/test_layering.py`, each mapping a node to the nodes its row may
import. Every hub package may also import `kernel`; the runner has no shared node. In the runner, each harness binding
package and `harness/wiring` are nodes of their own (the binding ids come from the harness catalog); any other
`runner/<first segment>` is that segment, so `config_table.py`, `route_paths.py`, and `stores.py` are the top-level
modules in the graph.

A row only points down: every node a row may import sits strictly lower in the graph than the row's own node, `kernel`
aside, so the dict is acyclic and no edge runs sideways between two nodes of one level. Declare an edge only when an
import needs it.

Import a module by its full module path, and a name from the module that defines it: a package's surface is its modules
outside `internal/` (`bzh:internal-visibility`), and its `__init__.py` re-exports nothing.

**Why.** Edges that only point down let a package change without breaking any package below it, and leave no
package-level cycle for a `TYPE_CHECKING` guard or a function-level import to hide. One import path per name means a
moved type leaves no second spelling behind.

**Scope.** The table governs imports of `blizzard.hub.domain.*` made by modules under `hub/domain/`; imports inside one
package are free. Adapters — `hub/api/`, `hub/store/`, the composition roots, tests — depend inward on any package
(`bzh:domain-core`), but they too take each name from the module that defines it. The runner table governs imports of
`blizzard.runner.*` made by modules of its nodes; imports inside one node are free. `runner/api/`, `runner/cli/`,
`runner/store/`, the top-level modules `_RUNNER_EDGE_MODULES` names in `blizzard/tests/guards/test_layering.py`, and
tests are edges: they depend inward on any node, and no node imports them — a concept package takes config values by
injection (a settings object or a structural Protocol), never `RunnerConfig`.

**Detect.** A domain module importing a package its row does not list — at module level, inside a function, under
`TYPE_CHECKING`, or by relative import — or importing the bare `blizzard.hub.domain` umbrella; a `.py` directly under
`hub/domain/` other than `__init__.py`, or a package directory the table does not declare; a package `__init__.py` that
imports a name to re-export it; any module under `src/` or `tests/` importing a name from a domain module that only
imports it; a declared edge no import walks. `tests/guards/test_layering.py` fails the unit tier on all of them, for the
hub domain and the runner alike: one checker walks each tree for the crossings, the unused edges, the undeclared
packages and modules, and the second spellings, and a cycle check holds each dict acyclic with every node declared. Both
trees' package `__init__.py` files are held to a docstring and the `__future__` import. Planted-tree cases in the same
module prove each check fires on both tree shapes. On a runner crossing, any import of an edge module or the bare
`blizzard.runner` package fails too. The fix moves the shared type down into the lower package, or the dependent code
up; a new edge is a change to its dict, made only when an import needs it and only when the dict stays acyclic, and an
edge whose last import is removed leaves it.

**Do.** `UNSET` lives in `blizzard/src/blizzard/hub/domain/kernel/unset.py`, so `config`, `garden`, and `work_items`
take it without importing `operations`. The hub action catalogue is `graph`'s (`hub/domain/graph/actions.py`), since
graph validation reads it, while the visit and the effects an action is handed sit in `actions`, a package above `chunk`
and `graph` that the delivery domain and delivery edge import. The requeue and attachment repository seams live in
`blizzard/src/blizzard/runner/leases/operator_requests.py`: the `lifecycle` claim and dormant steps read through
`IReadRequeueRepository` and `IReadAttachmentRepository`, and the `operator` services import the write seams from there.
`WorktreeGitError` sits beside `IWorktreeGit` in `runner/environments/worktree.py`, so
`lifecycle/judgement/git_commits.py` names no `internal/` module.

**Don't.** `runners/registration.py` importing a chunk port under `TYPE_CHECKING` — `runners` reaching up into `chunk` —
or `from blizzard.hub.domain.chunk import Chunk` through a re-exporting `chunk/__init__.py`. `runner/auth/roles.py`
importing `RunnerConfig` — a concept package reaching an edge; it takes a `RolePolicy` instead.

**See also.** `bzh:domain-core` governs what every domain package may not import outward; `bzh:shared-kernel` governs
the `foundation/` vocabulary both daemons' domains share with `wire/`, and the rules both daemons evaluate identically.
