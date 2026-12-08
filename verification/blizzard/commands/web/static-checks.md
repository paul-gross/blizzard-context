# Angular static-check command detail (`bzh:matrix-command-web-static`)

<!-- the `###` sections below are machine-parsed by `blizzard-context:/scripts/check-registry-drift.py`'s `_sections(text, "###")` — at `##` it reads no sections at all. -->
<!-- rumdl-disable MD001 -->
<!-- The `###` headings, test/spec-filename code spans, and `npm run` script names are machine-checked — keep each verbatim, inside its own section. -->

The detail spoke for the Angular checks that need no browser — the AOT compile, generated-client drift, the structural
gate, the bundle-composition check, and the vitest unit tier — under the Angular workspace hub,
[`../web.md`](../web.md). Read [`../../../blizzard.md`](../../../blizzard.md) first for the short command and the
method-id inventory; [`../../commands.md`](../../commands.md) routes to the other methods' detail.

### web:lint

`npm run lint` in `web/` (`ng lint`, eslint over all three Angular projects). Carries a `max-lines` ceiling — the
~400-line cap, `skipBlankLines`/`skipComments` both off — over every `.ts` file each project's own config reads (spec
files at an 800-line ceiling instead, a runaway guard rather than design pressure). No architecture doc declares the
number itself. An oversized component can signal merged container/presentational concerns
[`../../../../architecture/frontend-structure/containers.md`](../../../../architecture/frontend-structure/containers.md)
(`bzh:frontend-container-presentational`). Also carries a `no-restricted-syntax` rule over a bare `export *` in
`fleet/src/entries/**`, `shell-api.ts`, and `runner-shell-api.ts` —
[`../../../../architecture/frontend-structure/disjoint-diffs.md`](../../../../architecture/frontend-structure/disjoint-diffs.md)
`bzh:frontend-disjoint-diffs`'s ban, scoped so the `hubApi`/`runnerApi` namespace re-exports and `public-api.ts` stay
legal. The same rule bans a zero-arg `new Date()` and `Date.now()` in non-spec `projects/**/*.ts`
([`../../../../standards/frontend.md`](../../../../standards/frontend.md) `bzh:frontend-formatters`), exempting only
`fleet/lib/core/now-signal/`; the entry-file block restates both selector sets, since flat config replaces a rule's
options per matching block.

The `fleet-root/no-root-import` rule (`web/eslint.fleet-root.js`) refuses `'fleet'` in an import or re-export, a dynamic
`import()`, and an `import('fleet')` type
([`../../../../architecture/frontend-structure/eager-shell.md`](../../../../architecture/frontend-structure/eager-shell.md)
`bzh:frontend-weight-class-entries`). It is the built-in `no-restricted-syntax` registered under its own name, so it
replaces no other block's options. `web/scripts/fleet-root-lint-probe.js` checks that each form is refused and an entry
import passes, under the hub, runner, fleet, and exemplar configs, when run with Node from `web/`.

The `open-unknown/no-hand-spelled-member` rule (`web/eslint.open-unknown.js`) refuses a type or object literal whose
only members are `kind: 'unknown'` and `raw`, in either order, `as const` included
([`../../../../architecture/frontend-structure/wire.md`](../../../../architecture/frontend-structure/wire.md)
`bzh:frontend-domain-boundary`). It is registered under its own name the same way, and exempts specs and
`open-vocabulary.domain.ts`, not stories. `web/scripts/open-unknown-lint-probe.js` checks the refused forms, that a
frame with a third member, a `rawKind` arm, another discriminant key or word, and the exempt files pass, and that
`open-vocabulary.domain.ts` keeps the clock ban, under the hub, runner, fleet, and exemplar configs, when run with Node
from `web/`.

The HTML template `no-restricted-syntax` selector rejects native `<button>`, `<select>`, and `<input>` outside
`fleet/src/lib/kit/` (`bzh:frontend-kit-floor`), including a control with fresh CSS classes. A genuinely distinct native
interaction uses a reasoned, element-level ESLint suppression; `web/scripts/kit-control-lint-probe.js` checks the AST
gate's must-fail and must-pass cases. Run it with Node from `web/`.

The same block's selectors reject a raw `*_at` interpolation and a `[title]` bound to a raw `*_at` read
(`bzh:frontend-formatters`); a call, a comparison or `<fleet-when [iso]>` passes.
`web/scripts/raw-instant-lint-probe.js` checks their must-fail and must-pass cases when run with Node from `web/`.

The `default-case` rule fails a TypeScript `switch` with no `default` branch
([`../../../../architecture/frontend-structure/wire.md`](../../../../architecture/frontend-structure/wire.md)
`bzh:frontend-open-vocabulary`): a newer server may send a value the generated client does not list. Lint is not
type-aware, so the rule holds every switch, a local union's included. `web/scripts/default-case-lint-probe.js` checks a
bare switch is refused and a defaulted one passes, in an app file and a `fleet` file when run with Node from `web/`.
`web/scripts/open-lookup-type-probe.js` compiles fixtures against the real helpers under `web/tsconfig.json` and checks
an `openLookup` table or a `switch` defaulting to `unlisted` fails to compile when missing a declared value while the
complete forms compile, proving `bzh:frontend-open-vocabulary`'s exhaustiveness requirement when run with Node from
`web/` — `web:unit-test` never type-checks.

A `@typescript-eslint/no-restricted-imports` rule over `**/*.model.ts` refuses any import from the `@angular/*` or
`@tanstack/*` family, `import type` included
([`../../../../architecture/frontend-structure/containers.md`](../../../../architecture/frontend-structure/containers.md)
`bzh:frontend-containers-compose`: a model is pure). It lives once in the root `web/eslint.config.js`, and no project
config restates it, since flat config replaces a rule's options per matching block.
`web/scripts/model-imports-lint-probe.js` lints under each of the hub, runner, and fleet configs, as `ng lint` does, and
checks a runtime or type-only import from `@angular/core`, `@angular/cdk/drag-drop`, or
`@tanstack/angular-query-experimental` is refused in a model while a pure model and a non-model file importing Angular
pass when run with Node from `web/`.

The same rule carries the concept-file blocks
([`../../../../architecture/frontend-structure/wire.md`](../../../../architecture/frontend-structure/wire.md)
`bzh:frontend-domain-boundary`): a `**/*.domain.ts` or `**/*.translate.ts` refuses any `@angular/*` or `@tanstack/*`
import, `import type` included, as a model does, and a `**/*.form.ts` refuses every `@angular/*` import but
`@angular/forms/signals`, and any `@tanstack/*` import. Every `.ts` outside `fleet/src/lib/kit/` refuses `@angular/aria`
and its subpaths
([`../../../../architecture/frontend-structure/kit.md`](../../../../architecture/frontend-structure/kit.md)
`bzh:frontend-kit-floor`); each suffix block that sets the rule restates that pattern, since flat config replaces a
rule's options per matching block. `web/scripts/boundary-imports-lint-probe.js` lints under each of the hub, runner, and
fleet configs and checks Angular and the query library, runtime or type-only, are refused in a domain file and a
translator, a non-Signal-Forms Angular import is refused in a form file, and Aria is refused outside the kit, while a
pure domain file, a translator importing a wire type, a Signal Forms form file, and a kit file importing Aria pass when
run with Node from `web/`.

### web:typecheck

`npm run typecheck` in `web/` — `npm run build`, a real AOT compile of both Angular apps, then
`npm run typecheck:fleet`, `tsc --noEmit` over `fleet`'s library and spec configs. This is the type check
`web:unit-test`'s esbuild-based vitest never performs. The second half exists because the build compiles only what the
two apps reach, so shared code no app imports yet is otherwise never type-checked. Run it after adding or narrowing a
required field on a shared interface, or changing an exported signature: the construction sites such a change breaks
stay green under every other web tier.

### web:client-drift

`npm run generate:client` in `web/` — openapi-ts codegen from `openapi/{hub,runner}.openapi.json` — then failing on any
unstaged diff in `web/`; owner [`../../../../standards/frontend.md`](../../../../standards/frontend.md), rule
`bzh:generated-client`. The Python half regenerates the specs via `uv run blizzard-export-openapi --out-dir openapi` and
fails the same way on an unstaged diff in `openapi/`. The diff is working tree against index, not `HEAD` — a
regeneration already `git add`ed passes.

### web:structural-gate

`npm run structural-gate` in `web/` (`web/scripts/structural-gate.js`) — a real-timer sweep over the specs the `test`
script (`npm run test`) actually runs, failing any `setTimeout`/`setInterval` whose delay is a non-zero integer literal
— a literal delay is a real second spent inside the merge gate, and a window guessed rather than chosen. A delay held in
a variable or expression is outside the pattern; `setTimeout(…, 0)` is the macrotask-flush idiom, deliberately
unmatched; and `*.shell-sweep.spec.ts` specs are out of scope — a real-Chromium frame wait is `web:shell-sweep`'s
method. A genuinely time-driven spec is named with its reason in `REAL_TIMER_EXEMPT_FILES`, empty today. Because the
tree is clean of the real-timer shape today, the gate first runs a fixture self-test — `assertRealTimerDetectorWorks`,
must-catch and must-pass shapes — and refuses to run if the detector stops classifying (rule
`bzh:case-pins-its-own-name`).

The same script also sweeps the kit floor
([`../../../../architecture/frontend-structure/kit.md`](../../../../architecture/frontend-structure/kit.md)
`bzh:frontend-kit-floor`): a component `.css` outside `fleet/lib/kit/` declaring one of the kit's own retired chrome
classes (`KitPanel`'s `.panel`/`.p-hdr`/`.p-body`/`.lbl`, `KitAsyncState`'s `.status` and its hand-rolled precursors
`.none`/`.hint`/`.rest`, `KitButton`'s `.act`, `KitSectionHead`'s `.s-head`) as a standalone rule, or a component
`.html` outside the kit hand-rolling `KitFactList`'s own `<dl class="kv">` grid. A site that should not convert is named
with its reason in `KIT_FLOOR_EXEMPT_SITES`, the `REAL_TIMER_EXEMPT_FILES` idiom. Its own fixture self-test,
`assertKitFloorDetectorWorks`, runs alongside `assertRealTimerDetectorWorks` before either sweep does.

The same script also runs the deep-selector sweep (`web/scripts/deep-selector-sweep.js`;
[`../../../../architecture/frontend-structure/kit.md`](../../../../architecture/frontend-structure/kit.md)
`bzh:frontend-own-styles`): every `.css` under `web/projects/`, the kit's included, fails on a selector holding
`::ng-deep`, `>>>`, or `/deep/`, reported with its file and line; CSS comments and quoted strings are ignored, and an
inline `styles:` in a `.ts` file is not read. The only exemption is the `[fleetKitDialogHeader]` slot selectors in
`kit-dialog.css`, listed with their reason in `DEEP_SELECTOR_EXEMPT`; an entry that matches nothing fails as stale. Its
fixture self-test, `assertDeepSelectorDetectorWorks`, must-catch an app file, a non-exempt kit file, each alias, and a
stale entry, and must-pass a comment mention and the dialog slot; it runs before any sweep does.

The same script also sweeps the kit's stories
([`../../../../architecture/frontend-structure/kit.md`](../../../../architecture/frontend-structure/kit.md)
`bzh:frontend-kit-stories`): every class a kit entry (`fleet/src/entries/kit.ts` and `entries/kit/*.ts`) exports as a
`@Component` or `@Directive` needs a `*.stories.ts` in the kit whose default-exported meta names that class as
`component`. The sweep parses with TypeScript but uses its own limited resolver: named relative exports and story
imports, including aliases and named re-export chains, resolved to immediate `.ts` files in the kit directory, not
general compiler symbol resolution. It reads immediate `.ts` files of the kit directory only, excluding specs, and
requires named exports from each entry; it fails when a `fleet/kit` path in `tsconfig.json` has no entry file, or no
entry names a part. A part no meta names is reported as its class and file. A part that genuinely cannot be shown alone
is named with its reason in `KIT_STORIES_EXEMPT`, the `KIT_FLOOR_EXEMPT_SITES` idiom, empty today; an entry naming a
class the kit no longer exports, or one a meta now names, fails as stale. Its fixture self-test,
`assertKitStoriesDetectorWorks`, plants a kit across two entries with a storied component, a storied directive, an
unstoried component, a stale exemption, a missing entry, and a kit with no part, and runs alongside
`assertKitFloorDetectorWorks`.

The same script also runs the placement sweep (`web/scripts/placement-sweep.js`, over the TypeScript compiler API;
[`../../../../architecture/frontend-structure/placement.md`](../../../../architecture/frontend-structure/placement.md)
`bzh:frontend-placement`, whose Rule and Scope own which units of `fleet/src/lib/` it binds and which are exempt), with
reach resolved to the symbol through the `fleet/*` entries `tsconfig.json` declares (the program reads its `paths`) and
through `fleet`-internal imports. A violation names the unit and the single app that reaches it, or no app when the unit
is dead, or the `fleet` file that imports an app. An exempt unit is named with its reason in `PLACEMENT_EXEMPT_UNITS`,
the `REAL_TIMER_EXEMPT_FILES` idiom. A story, like a spec, ships in no bundle, so its imports are not reach. Its
self-test, `assertPlacementDetectorWorks` — must-catch a single-app unit and a `fleet`→app import, must-pass a both-app
unit and a hub story whose `fleet/*` import adds no hub reach; must-catch an unreached `core/` child and an unreached
top-level `forms` unit — runs first.

The same script also runs the disjoint-diffs sweep (`web/scripts/disjoint-diffs-sweep.js`, reusing the placement sweep's
compiler-API program;
[`../../../../architecture/frontend-structure/disjoint-diffs.md`](../../../../architecture/frontend-structure/disjoint-diffs.md)
`bzh:frontend-disjoint-diffs`): every export of a `fleet` entry — each file under `fleet/src/entries/` — needs a
consumer outside `projects/fleet/`, judged per symbol through any alias chain, where a re-export is not consumption, a
spec counts as a consumer, an `import()` type consumes its name, and a namespace or dynamic `import()` consumes a
module's every export; a name the generated `lib/api/` declares is not judged. Each `public-api.ts` statement re-exports
only an entry; `shell-api.ts` is not read. A violation prints under
`fleet entry exports outside the disjoint-diffs rule` with file, line, and symbol or source. Its self-test,
`assertDisjointDiffsDetectorWorks`, runs first.

The same script also runs the domain-boundary sweeps (`web/scripts/domain-boundary-sweep.js`;
[`../../../../architecture/frontend-structure/wire.md`](../../../../architecture/frontend-structure/wire.md)
`bzh:frontend-domain-boundary`):

- The symbol-origin sweep reuses the placement sweep's compiler-API program and resolves every symbol a file references
  — named, renamed, and default imports, `ns.Member` access, and `import("…").T` type nodes — through the full alias
  chain to its declaration. Over every `.ts` below `web/projects`, `.storybook/` included and `.d.ts` excluded, it fails
  a file that consumes a symbol declared in `fleet/src/lib/api/{hub,runner}/types.gen.ts`, except under
  `fleet/src/lib/api/` and `fleet/src/lib/testing/transport/`, and in a `*.query.ts`, `*.mutations.ts`, or
  `*.translate.ts` file and its own focused spec. A re-export is not consumption: a barrel is never judged, its importer
  is. Each site prints under `wire types consumed outside the domain boundary`. `DOMAIN_BOUNDARY_EXEMPT` is empty.
  Ordinary specs and stories are checked, while focused boundary specs retain their boundary allowance. Separately, a
  production file or a story whose consumed symbol is declared under `testing/transport/` prints under
  `production files or stories reaching the test transport`; specs and test helpers may reach it. Its self-test,
  `assertDomainBoundaryDetectorWorks`, must-catches direct, aliased, namespace, `import()`-type, and transitive barrel
  imports of a generated type, `fleet` included, a component or model spec, story, or ordinary test helper consuming
  one, transport reach from production or a story, and a stale entry, and must-passes a same-named domain declaration, a
  data-access file, translator, or focused spec, a transport module, and an exempt unit in its controlled fixture.

- The backend-citation sweep, with no exemption list, over every `.ts` below `web/projects` except specs, stories, and
  the generated `fleet/src/lib/api/`, fails a backend Python module cited in a comment or string, by `.py` path or by
  dotted `blizzard.<package>` module path for `auth_core`, `cli`, `foundation`, `hub`, `runner`, `tools`, or `wire`,
  printing each site under `backend .py citations in hand-written TS`. Its self-test,
  `assertBackendCitationDetectorWorks`, must-catches path, bare-file, and dotted citations and the reported line, and
  must-passes `.pyc`, `numpy`, `mypy.ini`, and a `blizzard.`-prefixed storage key.
- The client-call placement sweep, with no exemption list and the same scope, reads every `export const` of
  `fleet/src/lib/api/{hub,runner}/sdk.gen.ts` at run time and fails a whole-word use of one outside a `*.query.ts` or
  `*.mutations.ts` file, after stripping comments and plain `export … from` re-exports but not a renaming one, printing
  each site under `generated client functions outside *.query.ts / *.mutations.ts`. Its self-test,
  `assertClientCallPlacementDetectorWorks`, must-catches a named import, an aliased import, a namespace access, a value
  reference, and a renaming re-export, and must-passes a comment, a plain or type-only re-export, and a generated type
  name.

The same script also runs the package-layers sweep
([`../../../../architecture/frontend-structure/placement.md`](../../../../architecture/frontend-structure/placement.md)
`bzh:frontend-package-layers`, which owns the `fleet` and `runner` layer tables (`HUB_LAYERS` owns the hub roster) the
sweep declares as data and the files and edge kinds it binds), with no exemption list. It resolves each edge to a file
and its unit, and fails on an import its table does not allow, a file in no unit, a table unit with no folder or an edge
naming an undeclared one, a cycle in a table counting the implicit kernel edges, a relative import that leaves its
project, and a file below a source root importing its own project's package entry, save a spec or a story taking the
spec-support entry. Its self-test, `assertPackageLayersDetectorWorks` — must-catch an undeclared feature-to-feature
import, an undeclared stylesheet or template edge, a stray app-root file, a file reaching its own package entry, and a
planted table cycle; must-pass a declared edge, a kernel import, and a spec or a story importing `testing` — runs before
the sweep is trusted.

The same script also runs the containers-compose sweep (`web/scripts/containers-compose-sweep.js`, over the TypeScript
and Angular template compilers;
[`../../../../architecture/frontend-structure/containers.md`](../../../../architecture/frontend-structure/containers.md)
`bzh:frontend-containers-compose`, whose Exception, Scope, and Detect own what the sweep treats as a container, which
roots it reads, and what each may hold; a story is out of scope, as a spec is), with no exemption list. Each site prints
one line — file, line, the root kind (`computed`, `effect`, `template`, or `query-option`) with its field, member, or
helper, and the deriving kinds — under `deriving code in containers (bzh:frontend-containers-compose)`. Its self-test,
`assertContainersComposeDetectorWorks`, also refuses a site reported twice and runs before the sweep is trusted:

- must-catch each deriving node kind in a `computed()`; a ternary and a transform reached through a same-class member; a
  component injecting only through a project-local wrapper; an aliased `effect` and each `afterRenderEffect` phase; a
  member named by an inline template, a `templateUrl` template, or a two-way binding; an `if` in a member named from a
  value position and an event binding both; a function passed to a query-bearing helper; a callback named rather than
  written in place, a shorthand phase included; a setter; and a member behind a `this.` read that a template local
  shares a name with;
- must-pass `??` and comparison composition, a bare-`return` guard, an `if` or `switch` in an effect or an event-only
  member, a member no template names or only a template local shadows, a presentational component, a non-component
  class, a spec, a story, a generated client, and a local or foreign `computed`.

The same script also runs the two open-vocabulary sweeps (`web/scripts/open-vocabulary-sweep.js`;
[`../../../../architecture/frontend-structure/wire.md`](../../../../architecture/frontend-structure/wire.md)
`bzh:frontend-open-vocabulary`), neither with an exemption list of its own:

- The template-switch sweep fails an `@switch` block in any `.html` below `web/projects` with no `@default` of its own —
  a nested block's `@default` does not count for its parent — printing each site under
  `template @switch blocks with no @default`. Its self-test, `assertTemplateSwitchDetectorWorks`, must-catches a bare
  block, a bare block nested in a defaulted one, and a bare parent of a defaulted one, and must-passes a defaulted
  block.
- The vocabulary-record sweep reads every generated vocabulary, and every generated type's vocabulary field, from
  `fleet/src/lib/api/{hub,runner}/types.gen.ts` at run time, and fails any table keyed by one — a `Record`, or a mapped
  type over it (`{ [K in RunnerEventType]: … }`), `Partial` and optional included — outside an `openLookup(…)` call,
  over every `*.translate.ts`, `*.query.ts`, and `*.mutations.ts`, except specs, stories, and the generated
  `fleet/src/lib/api/`. A table declared by an unexported `const` that its file reads only inside `openLookup(…)` calls
  is the helper's own and passes. Lint is not type-aware, so it matches the key's written form: the vocabulary named
  directly or through its namespace (`hubApi.EventLogSeverity`), a field's type (`HostRegistrationView['state']`), or a
  type alias declared in the same file as either. It prints each site under
  `tables keyed by a generated vocabulary outside openLookup`. Its self-test, `assertVocabularyRecordDetectorWorks`,
  must-catches each written form, an alias of an alias, a type assertion, a mapped type, a `Partial` or optional one,
  and a table also read outside the helper or exported, and must-passes the helper's own form, a table inside an
  `openLookup` call or read only through one, a non-vocabulary key, and a field that is not a vocabulary.

The script also censuses every TypeScript, template, and stylesheet below `web/projects` for the retired board Top/group
contract: its type, inputs, handlers, grouping mutation facade, and test handles. Generated grouping-client symbols are
deliberately outside that census: API and CLI grouping remain supported. `assertBoardControlDetectorWorks` first
exercises each retired shape and an allowed grouping-client shape, so a clean result cannot silently be a detector that
stopped classifying (`bzh:case-pins-its-own-name`).

A separate census over the same three extensions covers the chunk detail dock's retired dependency-management UI: the
free-text prerequisite input, the Declare/Release testids, the `DependencyEvent` type, the `declareDependency`/
`releaseDependency` outputs, and the `dependency.mutations.ts` mutation wrapper's own exports
(`injectDeclareDependencyMutation`, `injectReleaseDependencyMutation`, `DependencyVars`). The generated hub API client
and the hub CLI's `chunk depend`/`chunk release-dependency` commands stay outside it — only the frontend affordance
retired, not the surface it called. `assertDockControlDetectorWorks` runs the same must-catch/must-not-false-positive
proof against every retired shape before the sweep trusts it, the same `bzh:case-pins-its-own-name` guard the
board-control census follows.

The script also sweeps every mutation hook for the two shapes
[`../../../../architecture/frontend-structure/mutations.md`](../../../../architecture/frontend-structure/mutations.md)
declares tooled. `bzh:frontend-mutation-settles-on-refresh`'s half: in any file calling `injectMutation(`, an
`invalidateQueries(...)` call on any receiver that is `void`-discarded or a bare discarded statement, anywhere in the
file rather than only in `onSuccess` or `onSettled`. Returned, awaited, assigned, or consumed calls, including calls
inside `Promise.all`, pass. `INVALIDATE_RETURNED_EXEMPT_FILES` is empty. Its own fixture self-test,
`assertInvalidateReturnedDetectorWorks`, runs alongside the other detectors' self-tests before the sweep trusts it
(`bzh:case-pins-its-own-name`).

`bzh:frontend-pending-override`'s half: `setQueryData` anywhere in a non-spec file under `projects/`, and `onMutate`
anywhere in a file calling `injectMutation(`, except files in `NO_CACHE_WRITE_EXEMPT_FILES`, which bypass both checks.
The rule's Detect owns why `setQueryData` is scanned beyond the defining file. `onMutate` stays scoped to a defining
file; a site that keeps `onMutate` for a non-cache side effect is named in that list with a one-line reason, the same
reasoned-exemption idiom the real-timer and kit-floor sweeps use. Its own fixture self-test,
`assertNoCacheWriteDetectorWorks`, proves the exemption does real work — an exempted fixture would still be caught
without it — alongside the other detectors' self-tests before the sweep trusts it (`bzh:case-pins-its-own-name`).

The wire-projection retirement census (`web/scripts/retirement-census.js`) runs in `web:structural-gate` after its
self-test and reports each retired reference with file and line under `retired wire-projection references`. Run
`node web/scripts/retirement-census.js` from the app root for its self-test alone, or add `--check` to run the census
independently; the latter exits nonzero for hits.

The declaration inventory covers the projects, forges, board chunks, questions, decisions, spend, and runners
compatibility observers and the retired board and runner chunk query options; the projects query-options primitive may
remain private, and `boardChunksReadOptions` and `BoardChunksRead` remain legal cache primitives. It checks TypeScript
under `web/projects`, including `.storybook/`, by declaration identity and follows named, aliased, nested,
local-reexport, and wildcard barrels, even when the original declaration is missing. Namespace imports and namespace
re-exports follow the same chains, including property, string-literal index, and qualified-type references. The
retired-rule citation and API-name prose scans cover `README.md`, `SECURITY.md`, and the `docs/`, `exemplars/`, `src/`,
`scripts/`, `tests/`, and `web/` trees: TypeScript comments and text in JavaScript, Markdown, HTML, CSS, Python, shell,
YAML, and TOML. The scan ignores generated `.gen.ts`/`.gen.js`, the generated `src/blizzard/static/hub/` and
`src/blizzard/static/runner/` build outputs, build, dependency, cache, and environment directories, and the detector's
own controlled self-test literals; other `src/` content remains in scope. Prose has no compiler identity: a bare
inventoried name is reported, while a name qualified with a `.domain.ts#` or `.gen.ts#` source is not. A bare same-named
domain or generated symbol in prose needs manual disambiguation. Legal generated exports, fixture translators,
transport, and same-named domain symbols in TypeScript are not retired by name.

The self-test exercises Storybook enumeration, ignored dependency directories, generated static-output exclusions and
handwritten source siblings, resolved and dangling aliased barrel chains and consumers, a wildcard, local and namespace
re-exports, namespace consumers, same-named domain declarations, translators, transport, every inventoried prose name,
and retired-rule citations. The production check is deliberately separate: a passing self-test does not assert that the
inventory is absent.

### web:bundle-composition

`npm run bundle-check` in `web/` (`web/scripts/bundle-check.js`) — the tooled half of
[`../../../../architecture/frontend-structure/eager-shell.md`](../../../../architecture/frontend-structure/eager-shell.md)
`bzh:frontend-eager-shell-entry` and `bzh:frontend-weight-class-entries`. Builds each app — the hub, then the runner —
with esbuild's own metafile (`ng build <app> --stats-json`, into a temp directory) and resolves its initial chunk from
it twice. At output granularity — the output whose entry point is `main.ts`, plus every output it reaches over a static
`import-statement` edge, a `dynamic-import` edge starting a lazy chunk instead — it prints the per-area byte breakdown
(framework, CDK, each fleet area) that a bundle-size change records. At source-file granularity, over the same
metafile's module graph, it enforces the gate: a source file reachable eagerly that matches a forbidden pattern fails
the run, named together with the file that imports it. Both apps forbid files throughout the fleet `chunk-detail/`,
`awaiting-human/`, and `transcripts/` directories, any `fleet` entry file under `entries/` and `public-api.ts`, and
`@angular/cdk`'s `menu`/`overlay`/`listbox` bundles; the hub also forbids its `garden/`, `graphs/`, and
`board/chunk-dock/` folders and `@dagrejs/*`. It also fails when the source closure of the light `fleet/kit` entry
(`fleet/src/entries/kit.ts`) reaches `@angular/cdk`, `@angular/aria`, or `@angular/forms`, skipping type-only edges,
naming the file that imports the heavy module — and when the hub build holds no such entry — and when any lazy entry's
source closure reaches `fleet/src/public-api.ts`.

It prints, per app, every dynamic-import target's static output closure beyond the initial chunk (routes and `@defer`
blocks alike) with the `fleet` areas and heavy packages it reaches, their median, and each `fleet` entry file's bundled
closure beyond the initial chunk (`web/scripts/bundle-closure.js`).

Its own fixture self-test, `assertBundleCompositionDetectorWorks` — one eager import matching a forbidden pattern, one
eager import that does not, and a forbidden pattern reached only through a dynamic import; an eager value import of an
entry or the root caught while a type-only one and `fleet/shell` pass; the forbidden CDK bundles and `@dagrejs/*` caught
under a `node_modules` inside or outside `web/` while another CDK module passes; each heavy package caught in the light
kit, a type-only, lazy, or core import passing, and an absent entry failing where required; a lazy entry reaching the
root caught and one reaching only an entry passing — runs before the walk is trusted (`bzh:case-pins-its-own-name`), as
does `assertLazyClosureReportWorks` over the closure walk and median. The `initial` budget in `angular.json` is the size
backstop each app's build enforces. Wired into `gate.yml`'s `frontend` job and `scripts/ci-gate.sh` beside
`web:structural-gate`.

### web:unit-test

`npm run test` in `web/` — vitest, the frontend unit and component tier, over the `hub`, `runner`, and `fleet` projects
in turn. [`../../../../standards/frontend.md`](../../../../standards/frontend.md) governs it. The whole tier finishes in
a minute or two, so a fleet node may run it whole; `web:unit-test-scoped` is the narrower row for a change to one
project.

### web:unit-test-scoped

`npx ng test <project> --include='<spec glob>'` in `web/` runs one project's specs matching the glob only. A plan that
binds a change to this row names the project and the glob beside the id.

The project is the one that owns the changed file: `hub`, `runner`, or `fleet`, by its folder under `web/projects/`. The
glob names the spec beside the changed file, `--include='**/chunk-page.spec.ts'`, or a feature folder's specs,
`--include='**/chunk/**/*.spec.ts'`. `npx ng test <project>` with no `--include` runs the whole project.

A scoped green claims only the specs it ran, and like the full tier it type-checks nothing: `web:typecheck` is the row
for a changed shared interface or exported signature.
