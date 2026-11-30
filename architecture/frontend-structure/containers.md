# Containers and async state

Where a component's logic goes, and what a data-backed view may render before its read resolves. A spoke of the
[frontend structure hub](../frontend-structure.md); each rule follows the slot skeleton owned by
`winter-canon:/rule-shape.md` (`canon:rule-shape`), rule-per-section.

## Container/presentational split (`bzh:frontend-container-presentational`)

**Rule.** A component that injects a query or mutation (a container) renders no inline domain markup of its own — it
maps loading/error state and forwards data down to a presentational sibling (inputs/outputs only, no injection) that
owns the template.

**Why.** A presentational component is testable with plain inputs and no client stub, and reusable between a live-data
container and a fixture-driven spec; a merged component forces every markup test through a query/mutation double.

**Exception.** A header-slot mini-container — projected into a shared header's `[header-trailing]`-style slot, the
composition boundary `BoardHeader` already exposes, its template entirely kit primitives (`fleet-kit-badge`,
`fleet-kit-button`, …) with no bespoke domain markup (rows, cards, forms) — may inject its own query/mutation without a
presentational sibling. The exception is narrow: the moment such a component grows a row, card, or form, it re-enters
the rule.

**Detect.** A component file that both calls an `inject*Query`/`inject*Mutation` and whose sibling `.html` template
carries domain markup (rows, cards, forms) rather than delegating to a child; a presentational component itself calling
`inject*Query`.

**Do.**

- `chunk-detail.ts` (the container — owns the query, maps `actionError` and the derived async state, forwards `detail`)
  renders the presentational `chunk-detail-panel.ts`, passing data down and re-emitting its outputs unchanged.

**Don't.** A single component both injecting a runners query and rendering the registry table inline — testing the table
then needs a stubbed client even when only row markup changed.

## Containers compose; models derive (`bzh:frontend-containers-compose`)

**Rule.** Keep a container's code to composition — read signals and query results, combine them with `&&`, `||`, `??`,
`?.`, and comparisons, and call imported functions — in every `computed()`, `effect()`, and `afterRenderEffect()`
callback, every member its template names, and every function it hands a query-bearing helper. Branching, loops, and
collection transforms live in a pure `*.model.ts` beside the feature: it takes plain values (a `now: number`, never a
clock), imports no Angular, query, or `inject`, and is pinned by a sibling `*.model.spec.ts` that needs no `TestBed`. A
structural query-handle interface the model declares or imports, such as `AsyncStateQuery` or `WorkItemsQuery`, counts
as a plain value: the container passes its live query, and the spec passes a literal. An effect or an event handler
still decides whether to act: its `if` and `switch` statements are control flow, and what they choose between is not.
For domain judgments, follow `bzh:frontend-domain-boundary` ([wire.md](./wire.md)).

**Why.** A branch inside a container is reachable only through a component fixture with stubbed queries, so it goes
untested or gets tested through markup; a pure function over plain values is tested case by case, and a restated backend
judgment shows up there as a function with no frontend reason to exist.

**Exception.** No exception applies to `computed()`:

- An `if` with no `else` whose consequent is only a bare `return` passes in every other root.
- Every `if` and `switch` passes in an effect, and in a member the template names only from event bindings. A member a
  value position also names keeps only the bare-`return` guard, and every root that reaches a member judges it under
  that root's own exceptions.

**Scope.** A container is a `@Component` class calling a query-bearing inject helper — a TanStack `inject*` function, or
any `inject*` function whose body calls one, transitively — header-slot mini-containers included. In such a class the
rule binds these roots:

- each `computed()` callback;
- each `effect()` and `afterRenderEffect()` callback, every phase of the latter's object form included;
- each method, getter, setter, or function-valued property its template names, in a binding or an event handler, where
  no template local shadows the name;
- each function passed as an argument to a query-bearing helper.

A callback or function argument counts whether written in place or named, as a `this.<member>` or a function declared in
the same file. Each root carries with it every same-class method, accessor, or function-valued property it reaches
through `this`. Presentational components and non-component `inject*` helpers are outside the rule, and so is an
`@Injectable` class that holds a query, even one a container provides and reads: the rule binds only the container's own
class.

**Detect.** Tooled by `web:structural-gate`'s containers-compose sweep, proven first by
`assertContainersComposeDetectorWorks`: an `if`, `switch`, `?:`, loop, or collection-transform call (`.filter`, `.map`,
`.reduce`, `.sort`, `.slice`, `.find`, `.some`, and their kin, plus `Array.from` and `Object.entries`, `.keys`,
`.values`, and `.fromEntries`) anywhere in a root, nested arrows and followed `this.<member>` reaches included, less
what Exception passes. It reads templates with the Angular compiler, `template` and `templateUrl` alike, and `computed`,
`effect`, and `afterRenderEffect` only as imported from `@angular/core`. The sweep has no exemption list. The fix keeps
the member, its name, and its type, and replaces its deriving code with a call into the model, so specs keep reaching
the same member. `web:lint`'s `no-restricted-imports` rule refuses any `*.model.ts` import from `@angular/*` or
`@tanstack/*`, a type-only import included, proven by `web/scripts/model-imports-lint-probe.js`. Outside the sweep,
review asks:

- Does a `host` binding, a `@HostListener` method, or a subscription callback derive what a model should own?
- Does an `if` or `switch` the sweep passes in an effect or event handler compute a value a model should return?
- Does a moved derivation compute a domain judgment that belongs in a `*.domain.ts`, or re-derive one the wire already
  carries (`bzh:frontend-domain-boundary` Rule)?

**Do.** `board-page.ts` composes `boardChunks` with `withPendingBoardChanges` over chunks, pending promotes, deletes,
and demotes, then `withPendingUrgencies` over that result, pending urgencies, and urgency data. The board-change
derivations live in `board-page.model.ts` and are pinned by `board-page.model.spec.ts` without a fixture; urgency
derivation lives in `urgency.model.ts` and is pinned by `urgency.model.spec.ts`.

**Don't.** `rows = computed(() => (this.rowsQuery.data() ?? []).filter((r) => r.active).map(toRowVm))` in a container —
the filter's edge cases are now testable only by stubbing `rowsQuery` and rendering the component.

**See also.** `bzh:frontend-container-presentational`, `bzh:frontend-domain-boundary`, `bzh:frontend-pending-override`.

## Empty state is gated on the read (`bzh:frontend-empty-state-gated`)

**Rule.** A view's empty-state copy renders only once the read backing it has resolved — never from a bare
`data().length === 0` check. The container maps its query's `isPending()`/`isError()` (never `isFetching()`) through
`query-state.ts`'s `asyncState`/`asyncStateOf` onto a `KitAsyncStateValue`, which the presentational view renders
through `KitAsyncState` rather than inferring `'empty'` from an array that reads `[]` during the first fetch just as
when genuinely empty. A disabled query (`enabled: false` — a conditional read with nothing selected yet) reports
`isPending()` permanently true, so its own "nothing selected" rest state is answered before the pending/error/empty
triad is consulted, or that rest state renders as an endless spinner.

**Why.** During the first fetch `data() ?? []` is indistinguishable from a settled empty read, so a length check shows
the empty state over a read still in flight. Why `isPending()` is read rather than `isFetching()` is owned by
`query-state.ts`'s own doc comment: a background refetch (a poll, an SSE-driven invalidation) must not regress an
already-rendered view to loading.

**Detect.** A component rendering a `data-testid` matching `*-empty` without referencing `fleet-kit-async-state` in the
same file — caught in review, not by a tool; a container reading `query.isFetching()` where `isPending()` belongs; a
conditional query's "nothing selected" state branched after rather than before the triad.

**Do.**

- `board-page.ts` derives `asyncState(chunksQuery, chunks().length === 0)` and hands it to `board-shell.ts`'s `state`
  input, which renders `fleet-kit-async-state` in place of a bare length check.
- `chunk-detail.model.ts`'s `openWorkItems(chunkId, query)` returns the dock's own rest state for a `null` chunk id
  before ever consulting `deriveWorkItemsState`, since the dock's queries are `enabled: false` while nothing is
  selected. A selection-gated panel elsewhere composes `query-state.ts`'s
  `restingAsyncState(nothingSelected, query, isEmpty)`, which answers `'empty'` while resting and `asyncState`
  otherwise.

**Don't.** `@if (rows().length === 0) { <p>NO RUNNERS REGISTERED</p> }` off a query's `data() ?? []` with no
`isPending()`/`isError()` check anywhere in the component.
