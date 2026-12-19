# `web:shell-sweep` detail (`bzh:matrix-command-web-shell-sweep`)

<!-- the `###` section below is machine-parsed by `blizzard-context:/scripts/check-registry-drift.py`'s `_sections(text, "###")` — at `##` it reads no sections at all. -->
<!-- rumdl-disable MD001 -->
<!-- The `###` heading, spec-filename code spans, and `npm run` script names are machine-checked — keep each verbatim, inside the section. -->

The detail spoke for the real-Chromium sweep and its checked spec roster, under the Angular workspace hub,
[`../web.md`](../web.md). Read [`../../../blizzard.md`](../../../blizzard.md) first for the short command and the
method-id inventory; [`../../commands.md`](../../commands.md) routes to the other methods' detail.

### web:shell-sweep

<!-- The `*.shell-sweep.spec.ts` names cited in this section are a bidirectional machine-checked roster against the on-disk set under `web/projects/` — every cited name must stay cited here, every new spec file must be added, and no numeral or number-word count of the set may be stated anywhere. -->

`npm run shell-sweep` in `web/` (`web/scripts/shell-sweep.js`) — the tooled proof behind the classes of claim jsdom
cannot evaluate. Why jsdom cannot, and when a sweep run is admissible as a visual change's evidence, are
`bzh:visual-change-needs-a-render`'s (owner [`../../tier-rules.md`](../../tier-rules.md)); the classes that route here
are the narrow-viewport tier rule (`bzh:narrow-viewport-tier-rule`, same owner), a computed-style claim no viewport
width changes — most concretely a `:hover`/`:focus-visible` rule, which jsdom parses without resolving against a pointer
— and any other visual change. Every class gets the same fix: shell-sweep specs run under `@angular/build:unit-test`'s
real-browser mode (`--browsers=ChromiumHeadless`, backed by the `@vitest/browser-playwright` and `playwright` dev
dependencies), where layout, container/media collapse, line-clamping, computed style, and hit-testing are genuine.

The job `upper-tiers / shell sweep (web:shell-sweep)` runs the sweep on every pull request's full suite, through
`mise run web-shell-sweep`, which is the same run as `npm run shell-sweep`. It starts one `ng test` per Angular project,
carrying that project's specs, and reports which projects failed. It does not run on `push`, and the sweep is not in
`blizzard:gate`. Run it yourself when a change owes render evidence before a pull request exists.

Each spec is named `*.shell-sweep.spec.ts`, mounts a real component tree, and is excluded from its project's default
`ng test` run via `web/angular.json`'s per-project `test.exclude`, because jsdom cannot run it. The roster:

- `app-boot.shell-sweep.spec.ts` covers the hub's initial shell. At 390px and 320px, while identity is pending,
  non-interactive navigation places the bottom bar at the same top as the settled shell, without horizontal overflow. At
  1280px, expanded and collapsed, the boot sidebar and bar open at the live shell's widths and height, so the settled
  shell does not jump.

- `app-nav-menu.shell-sweep.spec.ts` and `app-header.shell-sweep.spec.ts` cover the shared header shells — `hub`'s
  `BoardHeader` `bar` variant plus `AppNavMenu`, mounted in a content column beside a spacer as wide as the sidebar's
  `--side-nav-width` token, and `runner`'s `AppHeader`. Both sweep widths from 1400px down to 320px, and the runner also
  sweeps the header's one content-dependent width — usernames from authless to 64 characters. At every width the profile
  menu trigger must sit fully inside the viewport, `elementFromPoint` at its center must hit inside it, with no
  horizontal overflow and no page error. The hub fixture's spend cells each carry their own estimate line too, so the
  sweep's widest natural content includes it.
  - On the hub, the `bar` variant has its own collapse tiers (`board-header.css`'s `.bar` container rules): it sheds
    yesterday's spend at a content column of 866px or less, the lane stats at 758px or less, and today's spend at 221px
    or less. The sweep adds a viewport pair straddling each tier once the sidebar's width is added, and at every width
    asserts each of the three cells is shown exactly when the column is wider than its tier.
  - On the runner, `AppHeader`'s default variant drops its stat strip below 1150px and its spend and brand text below
    700px, and the swept widths straddle both. A stat strip and trailing cluster sharing equal flex-shrink priority
    squeeze the menu near the 1150px breakpoint — which is why the already-clipping stat strip carries an outsized
    `flex-shrink` (`board-header.css`'s `.stats` rule). The runner spec is proven able to fail by reverting
    `BoardHeader`'s `.trailing` shrink fix (`flex: 0 1 auto; min-width: 0`, `board-header.css`), which reproduces the
    off-screen-menu symptom. `app-header.shell-sweep.spec.ts` additionally sweeps the connection cell's longest labels,
    `unauthorized` and `reconnecting…`, over the same width range with a fixed username, asserting the cell reads each,
    the profile menu stays on-viewport, and the header itself carries no horizontal overflow. It also sweeps a failed
    logout — the header's own alert beside the profile menu — over the same widths, asserting the alert renders, the
    menu stays on-viewport, and the header carries no horizontal overflow.
- `app-nav.shell-sweep.spec.ts` covers the runner's top tab strip (`AppNav`) with its Runner and Project filters. Its
  `KitTabStrip`/`KitTab` chrome is unclamped flex, so from a wide monitor down to 320px the Board, Events, Host and
  Settings tabs stay on-screen and the filters over a host's worth of long-named, braked runners and several projects
  never force the strip past the viewport — each filter's chips scroll inside it instead. Each chip stays on one line at
  its full content width, and at 390px and 320px each filter has more to scroll to.
- `host-page.shell-sweep.spec.ts` covers the runner panel's host page (`/host`): a host of two runners — one halted with
  a long reason, one serving two long-named bindings and holding a chunk — two workspaces whose held environment names
  its runner and project, and subscriptions naming their spenders. A runner row's facts sit beside its held chunks at
  sampled desktop widths and stack under them at sampled widths at and below 900px (the `@media (max-width: 900px)`
  collapse jsdom cannot evaluate), with no horizontal overflow and every runner row and environment line inside the
  viewport, from 1400px down to 320px. A second case serves a registration state the build's generated vocabulary does
  not list (`bzh:frontend-open-vocabulary`): over the same widths the host title's registration badge reads the raw
  state, with no horizontal overflow and no page error. It is proven able to fail by letting the registration lookup
  answer `undefined` for an unknown state, the destructure that throws.
- `app-panel-layout.shell-sweep.spec.ts` covers the runner's desktop board (`LocalPanelLayout`): the three lanes sit
  beside one another in the center column and the rail's hub, host and open-asks panels stack in their own fixed column
  to the right, with nothing — a long runner name, a two-workspace runner's binding lines, a long-named environment —
  pushing the page sideways, with the chunk dock open or closed.
- `hub-panel.shell-sweep.spec.ts` covers the runner board rail's hub panel: at 390px and 1280px the link, issue rows,
  and fleet strip keep a 6px gap between consecutive rows.
- `glance-view.shell-sweep.spec.ts` covers the mobile glance board at 390px and 320px: the day's spend sits below the
  vitals strip and above its one list of cards — attention and work in flight, READY over the divider over BACKLOG, then
  completed work — which stays ordered vertically; a card's work ref and short id share its head line at opposite ends,
  its long title is at most two line-heights tall, its node and runner hold one meta line without running into its cost
  or past its edge, and the board has no horizontal overflow or page error. A failed work line stays inside its card at
  both widths. A blocked row's marker stays on its meta line and inside its card at both widths.
- `chunk-page-layout.shell-sweep.spec.ts` covers the hub chunk detail page's General and Transcripts tabs, both mounted
  standalone for layout cases, and the routed page under a height-capped stand-in for the app `.layout` for
  composed-chain cases. Its cases:
  - Standalone General tab: at 390px and 320px the work-item, issues, and node-history panels must genuinely stack —
    distinct `top`s at a common `left` — with no horizontal overflow; at 1024px node history's `left` must sit at or
    past the work-item column's `right`, while work item and issues keep distinct `top`s in their shared column. Proven
    able to fail by moving node history's explicit grid placement (`grid-column: 1; grid-row: 3`) into the
    work-item/issues column.
  - General tab, stack gap: with design tokens loaded, the sections of one column — the whole tab below 720px, the
    work-item column at and above it, seen through any `display: contents` wrapper — must sit exactly one 12px stack gap
    apart.
  - General tab, cost figure: at 390px, over a total and its own history step both carrying only a runner-reported
    estimate, the token breakdown's and the timeline's one combined `~$X.XX` figure must each render with no horizontal
    overflow of the tab.
  - Standalone Transcripts-tab stacking: the tab composes `fleet-kit-master-detail`, whose nav-beside-viewer split
    collapses below `@media (min-width: 720px)` — with one stubbed segment open at 390px, the step nav's `top` must sit
    above the segment body's, with no horizontal overflow; proven able to fail by forcing `kit-master-detail.css`'s base
    `:host` `flex-direction` to `row`.
  - Scroll: serves a 60-turn segment at 390×700 — the tab's box must stay bounded by the viewport, and `.tx-view` must
    genuinely scroll (`scrollTop` round-trips past 0); proven able to fail by deleting the transcripts container's
    `:host { display: contents }`, which leaves the tab's box unbounded. This case polls a bounded `pumpUntil` instead
    of the shared `settle()`: under zoneless stability a query enabled after the first stable report makes
    `whenStable()` hang though the DOM rendered, while `pumpUntil` still throws if content never renders.
  - Centering: renders the permission notice — its absolutely-centered status line must center on the tab's box, not the
    browser viewport, measured as closer to the host center than the viewport center; proven able to fail by deleting
    `chunk-transcripts-tab.css`'s `:host { position: relative }`.
  - Routed mobile drill-down: General has no node history at phone widths; Node history, Artifacts, and Transcripts show
    their list or detail in isolation without horizontal overflow, while desktop checks the relevant panes are present.
  - Takeover case mounts a `needs_human` chunk with a wrapped takeover command and raw resume fallback.
    `fleet-kit-panel`'s body clips horizontally (`overflow-x: hidden`), so no takeover CSS can widen the tab; the claim
    is the opposite — at 320px each over-wide command must be reachable by scrolling its own box (`scrollLeft`
    round-trips past 0), or the clip amputates the string the operator must paste whole. Proven able to fail per half by
    dropping `overflow-x: auto` from `.takeover .cmd` and the raw fallback's `[data-testid="takeover-command-raw"]` box.
- `chunk-artifacts-tab-layout.shell-sweep.spec.ts` covers the hub Artifacts tab's composed chain through a real router,
  proving the panel host's `flex: 1; min-height: 0` carries the flex chain to a definite height for the composed
  `fleet-kit-master-detail` split and an overflowing artifact nav list genuinely scrolls; proven able to fail by
  deleting that pair from `chunk-artifacts-panel.css`'s `:host`, which leaves the tab's box unbounded.
- `hover-tint.shell-sweep.spec.ts` covers the `--tint-hover`/`--tint-selected` tokens where they compose — the fleet
  `ChunkCard`, `ChunkTimeline`'s history rows, and `ChunkArtifacts`'s artifact rows — a computed-style proof: a real
  Playwright pointer (`userEvent.hover`) must distinguish hovered from resting `background-color` and, on the board card
  and `ChunkTimeline`'s `selected` row, from a selected-but-unhovered row's. It also pins that hovering an
  `.artifact-link` washes its row. The tokens live in the global stylesheet
  `web/projects/fleet/src/lib/core/design/tokens.css`, loaded by every app build but by no standalone component test, so
  the spec reads the sheet's real text via `commands.readFile` — the vitest browser command exposed for exactly this —
  and injects it as a `<style>` element. Every assertion is proven able to fail by reverting its own rule: the `:hover`
  tint backgrounds in `chunk-card.css` and `chunk-timeline.css`, the selected-row backgrounds pointed at `--tint-hover`
  instead of `--tint-selected`, and the artifact row hover rule.
- `app-panel-mobile.shell-sweep.spec.ts` covers the runner's mobile board — `LocalPanelMobile` and its chunk cards, the
  surface the narrow-viewport tier rule actually names. With five work items on a card, at 390px and 320px the
  `.items .item` lines must genuinely stack — distinct `top`s per line — with no horizontal overflow and no page error,
  and a multi-paragraph ask renders on its own lines without overflowing. At 390px a running worker's state must render
  as a kit badge in `--amber`, and a chunk waiting on an ask in a tone distinct from amber. With a chunk open at 390px
  and 320px, the back row's button spans the screen with no padding, border or background, and keyboard focus draws a
  1px inset `--cyan` ring. The desktop board is `app-panel-layout.shell-sweep.spec.ts`'s.
- `chunk-page-runner-layout.shell-sweep.spec.ts` covers the runner's chunk page (the shared fleet `ChunkPage`): at 390px
  and 320px it walks all four tabs — General, Node history, Artifacts, Transcripts — each checked for no horizontal
  overflow, exercising the General tab's `@media (min-width: 720px)` collapse and a long unbroken artifact key. Only
  General's own sections (`section-`-prefixed testids) are checked for stacking; Node history, Artifacts, and
  Transcripts — the last rendered through the shared `fleet-chunk-transcripts-container` — are each one nav-plus-viewer
  pane rather than a stack of independent panels, so the overflow check alone stands in for that tab. Its fixture holds
  an open question and an open gate, and it asserts the panel renders no editable control and sends no non-GET request.
- `runner-view.shell-sweep.spec.ts` covers the board rail's compact runner panel (`RunnerPanelView`): at 390px and
  1280px the first runner's name line — light, name, pause glyphs and last contact — sits above its agent bar, with its
  name and cells on one line inside the panel with no overflow. A runner both locally and hub paused must render its
  pause and stop glyphs in `--c-warn`, both on the name line, and every runner's light must sit in one fixed-width
  column. At 390px and 320px a long runner name holds to one ellipsised line beside its whole seen tag, and, where the
  phone's Fleet tab offers the hub brake, each runner's pause/resume toggle spans the runner at a finger-sized height.
  Grouped under long-named hosts, the board rail and the phone overview keep every host heading, the phone's host link,
  and each host's environment strip inside the panel with no horizontal overflow at 390px and 320px; proven able to fail
  by dropping `minmax(0, 1fr)` from the overview's runner grid. The hosts form a divided list: no hairline above the
  first host, exactly one between each pair, and no second border on a host group itself. At 1280px the unlinked board
  rail host heading uses `--c-meta`; at 390px the mobile overview heading uses `--c-meta` and its link uses `--c-link`.
- `host-detail.shell-sweep.spec.ts` covers the host detail the phone's Fleet tab opens full-screen: at 390px and 320px
  its `@container fleet-detail` breakpoint stacks the connection facts, keeps each environment line inside its section,
  and sets each runner's facts above its held chunks, every held chunk a finger-sized link, with no horizontal overflow.
  Connection, Subscription usage, Runners and Workspaces stack in that order inside the viewport. The host origin link
  uses the link role and retains a focus-role keyboard outline. At 390px and 1280px online and offline runner names use
  emphasis, held chunk ids use the ref role, and versions use metadata. At both widths last-report, registered, and
  added dates and the last-report secondary text use metadata, and the agents fact uses body.
- `runner-instance-detail.shell-sweep.spec.ts` covers the runner view the phone's Fleet tab opens for a runner under a
  host: at 390px and 320px, with a long runner name, a long host name and the Pause/Resume button, its one-line title
  bar stays inside the viewport, the name truncates, and the button stays whole and clear of the title, for a running
  and a hub-paused runner.
- `fleet-page.shell-sweep.spec.ts` covers the desktop Fleet tab (`FleetView`): at 1280px the host list and the selected
  host's detail sit side by side, the title-bar host actions are on screen and hit-testable, and the detail pane has no
  horizontal overflow; at 1024px nothing overflows horizontally. A selected host-less runner's env slot bar and
  subscription pace bars must stay inside the detail at both widths, their aging and stale "refreshed … ago" labels
  resolving to distinct computed colours, with aging also distinct from the root text colour. A clicked bare card is the
  active one yet draws no outline, an arrow key then rings the newly active card and not the list, and blurring the list
  drops the ring. An idle runner's "holds no chunks" line starts on its own heading's line at 1280px and 390px. Proven
  able to fail by removing the card's focus ring, and by dropping the runner row's status-line padding reset. Online and
  offline hostless runner names use emphasis at 390px and 1280px. At both widths a hostless runner's registered and
  added dates use metadata and its workspace fact uses body.
- `session-recovery-view.shell-sweep.spec.ts` covers `SessionRecoveryView`, which the runner app renders in place of the
  whole panel when a federation bounce could not complete silently: at 390px and 320px the view must have no horizontal
  overflow; proven able to fail by adding `white-space: nowrap` to `.detail`.
- `routine-panel.shell-sweep.spec.ts` covers the gardening tab's routine panel (`FleetRoutinePanel`) — the record,
  strategy, trend, measurement, and last-swept blocks, mounted with a representative view model whose last-swept row
  carries two long per-repository revision hashes. At 1280px, 390px, and 320px every block must genuinely stack —
  distinct `top`s — with no horizontal overflow of the panel itself, and the last-swept table's own `scrollWidth` must
  stay within its `clientWidth` rather than the long hashes forcing it wider. Proven able to fail by dropping
  `table-layout: fixed`/`overflow-wrap: anywhere` from their respective `routine-panel.css` rules, which lets a long
  hash push the table past its section. The record's lifecycle state renders as a kit label — retired in `--red` at
  every swept width, enabled in `--cyan` at 1280px and 390px. Gardening sits in the hub's mobile bottom tab bar, so the
  narrow widths bind (`bzh:narrow-viewport-tier-rule`). On All with several projects the record header leads with its
  project's swatch, named for the project and on screen at 1280px, 390px, and 320px, and no swatch renders without a
  marker. The record, activity, and strategy panels sit in one panel stack, one equal non-zero gap apart, with no panel
  body opening a scrollport of its own and no overflow at 1280px, 390px, and 320px. At 1280px and 390px the last-swept
  and next dates use metadata, while the scope cell uses body and the cadence link remains present.
- `scope-panel.shell-sweep.spec.ts` covers the gardening tab's scope panel (`FleetScopePanel`), stood up alone with
  `canEdit` on so Edit and Retire render, and with a related-routines list whose second entry is a long hyphenated
  routine name. At 1280px, 390px, and 320px the header's slug, state, Edit, and Retire must be on screen, a generated
  `·` must lead the state, and neither the panel's `scrollWidth` nor the related-routines list's may exceed its
  `clientWidth`, with no page error. With the description's edit dialog open, the dialog, its text area, and Save must
  stay on screen at the same widths with no horizontal overflow of the dialog. Gardening sits in the hub's mobile bottom
  tab bar, so the narrow widths bind (`bzh:narrow-viewport-tier-rule`). With a project marker the header leads with the
  project's swatch, named for the project and on screen with no header overflow at 1280px, 390px, and 320px, and none
  without one. At 1280px, 390px, and 320px the sweep date uses metadata and the description uses body.
- `cadence-panel.shell-sweep.spec.ts` covers the gardening tab's cadence panel (`FleetCadencePanel`), stood up alone
  with `canEdit` on and a chore whose routine slug and scope list are long. At 1280px and 390px the facts, the attention
  list, and each chore must genuinely stack — distinct `top`s — with its one next moment listed, no horizontal overflow
  of the panel, a chore, or the attention list, each errands table kept inside the panel, the Retire action on screen,
  and no page error. It also opens the chore edit dialog on the long-routine chore: neither the form nor its urgency
  trigger may overflow the dialog, and at 390px and 320px in "chosen" scopes mode every scope checkbox, long slugs
  included, renders inside the dialog with no overflow. With a project marker the header leads with the project's
  swatch, named for the project, with no header overflow at 1280px, 390px, and 320px, and none without one. Gardening
  sits in the hub's mobile bottom tab bar, so the narrow width binds (`bzh:narrow-viewport-tier-rule`). At 1280px,
  390px, and 320px the cadence and chores panels sit in one panel stack a non-zero gap apart, with no panel body opening
  a scrollport of its own and no overflow; the chores form a divided list — no hairline above the first, one between
  consecutive chores, and none drawn by a chore's own `article`. At 1280px and 390px the unlinked last-run and due dates
  and next moment use metadata, while the errand's first cell uses body and its Run control remains present.
- `setup-config.shell-sweep.spec.ts` covers the Setup config surfaces' two layouts, mounting the presentational
  `ConfigRecordPanel` and `ConfigMaster` directly with the inputs each layout receives. At 1280px the detail must carry
  its write controls and no CLI command, and the list must offer New. At 390px and 320px the detail must render none of
  Edit, Replace, Retire, or Enable and must show the `blizzard hub …` command, and the list must not offer New. At every
  width the detail must stay within its own width; at phone widths the command and list must also stay within theirs,
  with no page error. Which layout a width gets is decided by `configActions`, which `web:unit-test` covers. The phone
  is read-only, so the narrow widths bind (`bzh:narrow-viewport-tier-rule`). It also mounts the secret form with a
  multi-line PEM as its value: at 1280px, 390px, and 320px the value field must be a masked multi-line control that
  keeps the value's line breaks, with no page error. It also mounts the actual urgency list and detail at 390px and
  320px: marked and unmarked rows retain their marks or labels, active and retired details and the list show their CLI
  guidance without write controls, and long names and commands do not cause horizontal overflow.
- `project-link-panel.shell-sweep.spec.ts` covers the Setup project link panel (`ProjectLinkPanel`), mounted with a long
  repository name, detail and branch override, at 390px and 1280px: link names, details, branch overrides, badges, and
  actions stay readable and bounded, link text wraps without horizontal overflow and keeps a readable width, the panel
  stacks on the phone and shares a row with actions on desktop, a long override wraps while its badge stays readable and
  within the row, and the panel never scrolls sideways. The branch override uses the ref role and an ordinary value uses
  the body role.
- `setup-shell.shell-sweep.spec.ts` covers Setup → Projects: the Setup shell's strip is the shorter, cyan-active sub
  strip with its counts in `--snow` — Changes counted by the change log's `total` — and the projects list and the opened
  project sit in two panels with a 6px gap. On All at 1280px the first project opens beside the list; at 390px the page
  stays on the list in its own panel.
- `members-list.shell-sweep.spec.ts` covers the members page's card list (`MembersList`), mounted directly with a member
  whose name and email are one long unbroken string. At 1280px, 768px, 390px, 360px, and 320px neither the page nor the
  list scrolls sideways, the list stays inside the viewport, and each card's role select and revoke button stay on
  screen — with no page error at any width. The same file covers the list's keyboard model in real Chromium, mounted
  with a self card, an assignable card, and a pending card: Tab walks each card's role select and revoke button in order
  and passes over the pending card's disabled controls; choosing a role by keyboard emits `changeRole` once with the
  chosen role; and Enter or Space on revoke emits `revoke` once. It also mounts the routed members page with more
  members than fit a short desktop viewport: the last member scrolls into view, the scroll lands in the members list
  itself, and no clipping (`overflow: hidden`) ancestor is the one that scrolled.
- `gardening-routines-page.shell-sweep.spec.ts` covers the container's `.gr-layout` list-beside-panel split — its
  `fleet-kit-master-detail` host — which `routine-panel.shell-sweep.spec.ts` never mounts since it stands
  `FleetRoutinePanel` up alone. At 1280px the list and panel must sit side by side; at 740px, 700px, 390px, and 320px
  the bare route must show only the list, while a selected route must show only the detail and its Back control, with no
  horizontal overflow. At 1280px after selection the list and the detail column scroll independently within their
  bounded panes. At 1280px, 390px, and 320px a retired and a blocked routine row each carry a `--red` kit label. Proven
  able to fail by dropping the `.kmd-pane--hidden` rule from `kit-master-detail.css`. Gardening sits in the hub's mobile
  bottom tab bar, so the narrow widths bind (`bzh:narrow-viewport-tier-rule`). Mounted as a list, a project-marked
  routine row carries its project's labelled swatch and a tint genuinely different from an unmarked row's, the unmarked
  row neither, and no row overflows, at 1280px, 390px, and 320px.
- `graph-detail.shell-sweep.spec.ts` covers `GraphDetailLifecycle`, mounted directly with plain inputs. Its action-error
  line and entry line must genuinely stack with a real gap, proving `graph-detail-lifecycle.css`'s `:host` flex column
  supplies spacing within the container's single flex slot; proven able to fail by setting that `:host`'s `gap` to `0`.
- `new-hub-item.shell-sweep.spec.ts` mounts the new hub item dialog on stubbed reads at 1280px and 320px. The panel
  stays inside the viewport, its title, body, urgency, and submit controls stay inside the panel, and the urgency
  selection displays the active tenant default.
- `questions-gates.shell-sweep.spec.ts` mounts the questions and gates views with domain inputs at 1280px, 390px, and
  320px, checking a rendered question option and gate origin, that their roots have no horizontal overflow, and that
  each row's right edge stays inside its root.
- `board-dock.shell-sweep.spec.ts` covers the board page's chunk dock, `BoardPage` mounted on stubbed reads in a
  height-bounded column. With nothing selected the dock is mounted but takes no box and the board runs the column's full
  height; selecting a chunk opens the dock beneath the board, which keeps its left, top and width and shortens;
  dismissing the selection restores the board's at-rest box exactly. The open dock's kit panel fills the dock's share,
  and each of its three columns, overfilled, scrolls on its own without moving its siblings or growing the dock. Proven
  able to fail by dropping `.dock.closed`'s `display: none` in `board-page.css`, and, for the open dock, by dropping the
  `height: 100%` of `chunk-detail-panel.css`'s `.d-frame`.
- `graph-diagram.shell-sweep.spec.ts` covers the graph diagram's text-measurer contract (`graph-text-measurer.ts`), with
  `GraphDiagram` mounted on its production layout and canvas measurer over two graphs written in the spec. Node box
  widths and heights and edge label background widths are rebuilt from the rendered SVG's own advance widths
  (`getComputedTextLength()`) and must match within 1.5px; each meta line's SVG bounding-box overhang has an upper bound
  of 1.5px. The spec also requires a wrapped meta line, at least two boxes sized by their name row rather than their
  meta row, and a targeted resume rendered as `resume:<node>`. Proven able to fail by changing `.node-meta`'s font size
  in `graph-diagram-node-shape.css` without changing the measurer. It also covers the graph's colours: a selected node's
  outline, and a selected edge's line, label and arrowhead, compute to `--c-selected`, an edge's end node to
  `--viz-graph-incident` and an unselected retry edge to `--viz-graph-retry`, and the detail panel's node and edge fact
  values to `--c-body`.
- `kit-dialog.shell-sweep.spec.ts` covers `KitDialog`, the workspace's modal shell: the scrim genuinely covers the full
  viewport (`getBoundingClientRect` against `window.inner*`, not merely the panel's own box), the panel centres itself
  (near-equal left/right gaps) and its own `.p-body` scrolls a tall projection while the page behind it does not
  (`scrollTop` becomes positive on the body, stays `0` on `document.scrollingElement`), and
  `CdkTrapFocus`/`cdkTrapFocusAutoCapture` keep focus inside the panel on open and across eight real `Tab` presses —
  layout and real focus-management claims jsdom cannot make. After a refused save that disabled the focused control (a
  `KitForm` Save, or a footer of plain kit buttons, including one left with every action disabled), focus is on the
  ringless panel and a real `Escape` emits `closed`; a field the refusal names, or one clicked during the save, keeps
  focus. Proven able to fail by removing `KitDialog`'s focus restore.
- `kit-dot-join.shell-sweep.spec.ts` covers `KitDotJoin`'s wrap at 390px and 320px, squeezed until it breaks: a run of
  short parts, a long path part that breaks inside itself, and a part whose unbreakable last word fills its line. No
  wrapped line starts with a dot — each dot sits on the line of the last character of the part before it — and the page
  never overflows sideways, layout claims jsdom cannot make.
- `kit-record-head.shell-sweep.spec.ts` covers `KitRecordHead` at set inline sizes: its actions sit beside the name at
  560px and on their own trailing-aligned row at 559px, one hairline spans the head, the lead stays level with the
  name's first line, and a long name, part and action set wrap inside the head — container-query and layout claims jsdom
  cannot make.
- `kit-confirm-dialog.shell-sweep.spec.ts` covers `KitConfirmDialog`: Cancel and confirm controls share the dialog
  footer row, and repeated real `Tab` presses keep focus inside the composed confirmation prompt.
- `kit-tooltip.shell-sweep.spec.ts` covers `KitTooltip`: a real pointer hover and a real keyboard `Tab` focus each open
  the trigger's overlay panel, and `aria-describedby` resolves to that panel's own id in the rendered DOM — real
  pointer, focus, and DOM-relationship claims jsdom cannot make.
- `kit-select.shell-sweep.spec.ts` covers `KitSelect`'s popup: at 390px a long list stays height-capped and scrollable
  without squeezing its options, keyboard focus scrolls the last option into view, and a short list keeps its natural
  height without scrolling. An option carrying a swatch colour draws its labelled swatch in the open list at 390px,
  inside the option's box, and a chosen one draws it on the trigger within the viewport; a swatch-less option draws
  none. Real keys open the popup, move by type-ahead and pick with `Enter`, focus returns to the trigger untouched, and
  one `Tab` away then touches once. A `Tab` from the open popup closes it, moves on past the trigger and touches once,
  with or without a following control.
- `kit-option-group.shell-sweep.spec.ts` covers `KitOptionGroup` as one native same-name radio group: real `ArrowDown`
  and `ArrowUp` move the check and set the bound form value, and a disabled group cannot take focus.
- `kit-form-chrome.shell-sweep.spec.ts` covers `KitForm`, `KitField`, `KitNumberInput`, and `KitOrDefault` composed:
  real `Tab` walks the native controls in source order, Save on an invalid form sends nothing and focuses the first
  field in error, choosing the default makes `Tab` skip the disabled number input, and a long field error and form-line
  error wrap within the form at 390px and 320px with the action row fully visible.
- `kit-accordion-section.shell-sweep.spec.ts` covers `KitAccordionSection`'s keyboard model in real Chromium: `Tab`
  reaches the headers, the arrow keys, `Home`, and `End` move between them, `Enter` and `Space` toggle a header with the
  panel's computed display following, a soft-disabled header is reached but stays shut, and each trigger is paired with
  its panel.
- `kit-swatch.shell-sweep.spec.ts` covers `KitSwatch` across the whole project-color palette, read from the generated
  `ProjectColor` const: every name's swatch resolves a non-empty computed background, no two names resolve the same one,
  and each holds at least 3:1 contrast against `--surface-resting` and `--surface-selected`. It is the guard against
  drift between the generated palette and `tokens.css`'s `--project-<name>` tokens, a computed-style claim jsdom cannot
  make. It also mounts custom `#rrggbb` values — black, a dark blue, a spread of dark hues and one light color — and
  holds each one's resolved `rgb()` background to the same 3:1 after the kit's legibility adjustment.
- `gardening-run-dialog.shell-sweep.spec.ts` covers the gardening run dialog's own three fields, mounted directly with
  plain inputs, at the 390px and 1024px widths the dialog is reachable at: the scope field's radio rows must genuinely
  stack, the form's Run and Cancel buttons must sit side by side, Cancel after Run, with Cancel's right edge staying
  inside the panel's, and at 1024px the delta baseline block's finding-set-id line must sit above its per-repo
  landed-since lines — real CSS layout claims jsdom cannot make. The previously-swept marker renders as an uppercase
  `--cyan` kit label inside its option row. At both widths the baseline date uses metadata, its paragraph uses body, and
  its revision uses the ref role.
- `garden-runs.shell-sweep.spec.ts` covers the gardening runs-and-findings tab's two presentational components, each
  mounted directly with plain inputs. `FleetRunList`'s escalated row, at 390px, must carry a genuinely different
  computed `background-color` from a normal row, while its `border-left-color` must equal the normal row's, since the
  left edge belongs to selection alone — computed-style claims no viewport width changes, since jsdom would accept the
  `rl-body--escalated` class name without ever evaluating it against `run-list.css`; proven able to fail by dropping
  that rule's `background` declaration. `FleetRunDelta`, at 390px, must stack its two finding-set blocks with distinct
  `top`s, and, within the first set, stack its added/observed/gone groups in that order with no overlap and no
  horizontal overflow of the delta itself; proven able to fail by forcing `run-delta.css`'s `.rd-groups`
  `flex-direction` to `row`. It also mounts populated proposal Markdown and finding Note panels at 1800px, 390px, and
  320px, asserting each reading box fills its available width up to 1200px without horizontal overflow. Gardening sits
  in the hub's mobile bottom tab bar, so the narrow widths bind (`bzh:narrow-viewport-tier-rule`). A project-marked
  `FleetRunList` row carries its project's labelled swatch and a tint genuinely different from an unmarked row's, the
  unmarked row neither, with no row overflowing, and `FleetRunDelta` leads its header with the project's swatch while
  given a marker and none without one, at 1280px, 390px, and 320px. At 1280px and 390px run subjects, refs, and
  timestamps use emphasis, ref, and metadata roles respectively.
- `gardening-proposals-page.shell-sweep.spec.ts` covers the garden proposal docket container's `.gp-layout`
  list-beside-panel split — its `fleet-kit-master-detail` host: the list and panel sit side by side at 1280px; at 740px,
  700px, 390px, and 320px the bare route shows only the docket, while a selected route shows only the detail and a
  visible Back control that returns to the docket, with no horizontal overflow. The evidence-row locus
  (`.pp-finding-locus`) has `scrollWidth` within the panel's `clientWidth` for a long, unbroken path at 390px; wrapping
  is not measured and the panel is hidden on that bare route. A selected proposal with no findings has no evidence
  element and `.gp-layout` does not overflow horizontally. Over a tenant of two projects, at 1280px and 390px, each
  proposal row carries its own project's labelled swatch and a tint, the open proposal's header carries its swatch, and
  the routine filter's options each carry their project's swatch; on a tenant of one project none renders. At 1280px and
  390px the closure date uses metadata for passed, unlisted, accepted-minted, and accepted-declined proposals; the
  accompanying paragraph uses dim metadata for unlisted and body for the others.
- `gardening-proposal-pass-dialog.shell-sweep.spec.ts` covers the Pass dialog's own view, mounted directly with plain
  inputs: at 390px and 1024px the footer's Cancel/Pass buttons must genuinely sit side by side, with the submit button's
  right edge inside the dialog panel.
- `gardening-proposal-accept-dialog.shell-sweep.spec.ts` covers the Accept dialog's own view, mounted over a real
  `form()`: at 320px, 390px and 1024px, in both mint and decline modes, the mint/decline option group must genuinely
  stack its two options and the reason field must render below them. The `KitForm` action row's Cancel/Accept buttons
  must sit side by side without overlapping, with both edges inside the dialog panel.
- `gardening-findings-triage.shell-sweep.spec.ts` covers the findings triage list (`FleetFindingList`), mounted directly
  with plain inputs. At 1400px, 390px, and 320px the list itself must carry no horizontal overflow. Separately, a
  `gone`-flagged row at 1400px and 390px must carry a `color-mix` of 10% `--c-warn` and transparent, genuinely different
  from a plain row's computed `background-color`, while its `border-left-color` must equal the plain row's, since the
  left edge belongs to selection alone — computed-style claims jsdom cannot establish by inspecting the `fl-body--gone`
  class alone. A project-marked row carries its project's labelled swatch and a tint genuinely different from an
  unmarked row's, the unmarked row neither, with no row overflowing, at 1280px, 390px, and 320px. Gardening sits in the
  hub's mobile bottom tab bar, so the narrow widths bind (`bzh:narrow-viewport-tier-rule`).
- `gardening-finding-triage-dialog.shell-sweep.spec.ts` covers the findings triage bulk-action dialog's own view,
  mounted over a real form, once per verb that carries a distinct field shape. At 1400px, 390px, and 320px the resolve
  verb's note field must render without overflowing the dialog panel, the `supersede` verb's note field must render
  below or beside the absorbing-finding field with no overlap, the form's action row (Save and Cancel) must sit side by
  side inside the panel, and a form-line error must stay inside the panel — real CSS layout claims jsdom cannot make.
- `board-card-cost.shell-sweep.spec.ts` covers the fleet `ChunkCard`'s right-hand meta group at its fullest: a done-lane
  card carrying its completion stamp and its one combined cost figure, billed, estimated, and partial at once. At 800px
  and at 390px/320px (`bzh:narrow-viewport-tier-rule`) the two must sit side by side on one line, neither overlapping
  the other and neither overflowing the card — a real CSS layout claim jsdom cannot make.
- `board-card-selected.shell-sweep.spec.ts` covers the fleet `ChunkCard`'s selected state through the kit card-open
  part. At 800px and at 390px/320px (`bzh:narrow-viewport-tier-rule`) a selected card's inner button must carry a
  transparent background and no border while the outer card holds the cyan left edge, the PR links must sit inside the
  card's rect, and the content's inset from the card edge must be the card's own border and padding alone — a real CSS
  cascade claim jsdom cannot make.
- `board-card-rows.shell-sweep.spec.ts` covers the fleet `ChunkCard`'s row order at 800px and at 390px/320px
  (`bzh:narrow-viewport-tier-rule`): title, blocked marking, PR links, cost row, and step row stack inside the card; the
  project's color tints the card without a swatch, the step stays left-aligned with the title, and the id stays in the
  step row, clear of the step and flush right with the cost; a multi-prerequisite count stays unclipped at 320px; and
  `elementFromPoint` reaches the PR link and the fold. The project tint is checked at 800px and 390px. A failed work
  line stays inside the card at 390px and 320px.
- `chunk-card-tone.shell-sweep.spec.ts` covers the fleet `ChunkCard`'s and `ChunkListRow`'s status colour with the
  design tokens loaded: in every `Tone`, the left edge resolves to `toneColor`, chunk ids stay gold, and a selected
  card's or row's edge resolves to the selection cyan. A blocked marking resolves to `--c-warn`, its blocker's id to
  gold, and a count of several blockers stays `--c-warn`.
- `kit-select-list.shell-sweep.spec.ts` covers `fleetKitSelectList` with 40 rows in a height-capped scroller in real
  Chromium. Tab from the element before the list lands on the list itself with the selected row as its active
  descendant, and the next Tab leaves it. Up, Down, Home, End and type-ahead move the active descendant without
  emitting, End scrolls the last row into view, and so does Tabbing onto the list while its active row is off-screen.
  Enter emits the active row. An outside value change moves the active row and leaves `scrollTop` and the focused
  element unchanged. A pointer click emits, leaves focus on the list with no outline, and one Shift+Tab then leaves it.
  An arrow key pressed on a link inside a row returns focus to the list and outlines the row it moves to, which Enter
  then emits. A list inside a `fleet-kit-async-state`, filtered to nothing and back after a click, outlines its selected
  row again on Tab. Proven able to fail by reverting the active-row move on an outside value change, by leaving focus on
  the link, and by not restoring the active row when rows return.
- `kit-select-row.shell-sweep.spec.ts` covers `KitSelectRow`'s default chrome and its `bare` opt-out, drawn on the row's
  inner element, at 800px and at 390px/320px (`bzh:narrow-viewport-tier-rule`): the default keeps its panel-inset
  padding, bottom hairline, left edge and `--surface-selected` background, while `bare` draws no padding, border or
  background selected or hovered, and a flex rule on the host lays the projected children on one line with the host's
  gap. The active default row is outlined only while the list has keyboard focus, and an active bare row never is. A row
  given a project colour, default or `bare`, paints the project's tint at each surface state (resting, hovered,
  selected) at 390px. Proven able to fail by deleting the bare rule's layout inheritance, by removing the active row's
  outline, and by dropping the tinted rules.
- `kit-combobox.shell-sweep.spec.ts` covers the zone picker's keyboard model in real Chromium input at 390px, over a
  `[formField]`-bound `KitCombobox`: typing filters the options by label, the arrows move the highlight, Enter picks it
  into the field, and Escape closes with the value unchanged. A stored value no option carries is listed first, marked
  not in list, and kept; Tab away after an edit that matched nothing restores the current value's text.
- `board-column.shell-sweep.spec.ts` covers `BoardColumn`'s decorative reorder grip: READY and BACKLOG each render a
  token-coloured two-wide, six-row dot grid when reordering is armed, while a permission-withheld READY lane and the
  non-ranked RUNNING lane render neither the grip nor a drag wrapper. The card wrapper is the whole-card drag target;
  the grip is no drag handle.
- `board-list.shell-sweep.spec.ts` covers `BoardList`'s full-width rows with reordering armed: one live, two READY, one
  BACKLOG and one DONE row, at a wide centre column and at the narrowest the desktop board renders (a 768px viewport
  less the rail and gutters; below it the hub serves the mobile glance board). Every row and its measured cells
  (excluding the row-open control) stays inside the list, each armed row's reorder grip clears its lane icon, and the
  READY/BACKLOG line sits between the two ranked runs — layout claims jsdom cannot make. A second case seeds a row per
  status and holds each row's left edge to its lane icon's computed color, and a selected row's edge to cyan. A third
  case focuses a row's pull request and commit links and holds each whole focus ring inside every clipping ancestor.
- `board-shell.shell-sweep.spec.ts` covers `BoardShell`'s lane grid under a long current-node name: one running chunk
  whose node name runs to 120 characters, mounted at 1440px, must leave every lane equal-width and inside the viewport,
  with the name clipped inside its card and readable whole from the card's `title` — a layout claim jsdom cannot make,
  since it never lays out the lane grid. A second case adds a chunk whose status the build's generated vocabulary does
  not list (`bzh:frontend-open-vocabulary`), at 1440px and at the narrowest centre column the desktop board renders, as
  `board-list.shell-sweep.spec.ts` frames it: at both, the unknown lane renders headed with the raw status, every lane
  stays equal-width inside the board and the viewport, and the chunk's card sits inside that lane. The viewport-right
  assertion uses 1440px at both widths, so it does not directly establish the narrow viewport bound.
- `step-drawer-view.shell-sweep.spec.ts` mounts `StepDrawerView` with plain inputs and a step whose executor the build's
  generated vocabulary does not list (`bzh:frontend-open-vocabulary`), at 1280px and 1024px: the `executor <raw>` label
  renders inside the Transcript section head, no transcript viewer mounts, and neither the head nor the drawer overflows
  horizontally (`bzh:visual-change-needs-a-render`). The drawer docks under the desktop `BoardPage` alone — the mobile
  shell routes `/board` to the glance board — so no phone width reaches it. Proven able to fail by dropping the
  unlisted-executor branch from `step-drawer-view.html`.
- `gardening-page.shell-sweep.spec.ts` covers a project's garden page: a bare `/p/{project}/gardening` lands on the
  Proposals tab; the gardening strip wears the kit's sub-strip — 30px tall on desktop, on `--panel-deep`, its active tab
  cyan on `--overlay-30` with a `--cyan-dim` underline — beneath the app's own strip; the Proposals count turns
  `--amber-hi` while any proposal waits and stays plain at zero; and at phone widths the tabs wrap within the page with
  44px targets, the active tab still on screen.
- `gardening-page-grids.shell-sweep.spec.ts` covers the gardening sub-tabs that share one claim rather than each
  carrying its own file — Scopes, Cadences, Runs, and Findings — each composing the same `fleet-kit-master-detail` split
  and mobile route-driven drill-down. Table-driven over those pages: at 1280px the list and detail sit side by side; at
  740px, 700px, 390px, and 320px the bare route shows only the list, while a selected route shows only the detail and
  its Back control, with no horizontal overflow. A separate long-list case proves detail opens at its own top with Back
  visible above the detail panel, the list stays mounted but hidden, and Back restores the list's scroll position. A
  retired scope row carries a `--red` kit label inside the list at 1280px and 390px. On Cadences the flag-off line and a
  long-named cadence stay inside the list at 1280px, 390px, and 320px, and the list renders loading, then empty, at
  1280px and 390px. Over a tenant of two projects, at 1280px, 390px, and 320px, each Scopes, Routines, Cadences, Runs,
  and Findings row carries its own project's labelled swatch, differing in colour, and a tint, with no row or list
  overflowing; on a tenant of one project none renders. Proven able to fail by dropping the `.kmd-pane--hidden` rule
  from `kit-master-detail.css`. Gardening sits in the hub's mobile bottom tab bar, so the narrow widths bind
  (`bzh:narrow-viewport-tier-rule`).
- `chunk-detail-header.shell-sweep.spec.ts` covers the dock header's action row, mounted with every control live at once
  — a routed, pausable, deletable chunk with a long runner identity — at 800px (wider than any real dock share) and at
  390px/320px (`bzh:narrow-viewport-tier-rule`): neither the ⋮ `chunk-actions-menu` trigger nor the `detail-close`
  button may overflow the header's own right edge — a real CSS flex-wrap layout claim jsdom cannot make. A second case
  per width opens the ⋮ menu's panel — a real CDK overlay attached to `document.body`, not the header's flex row — and
  sweeps that Pause, Detach, Complete, and Delete each stay on-viewport. Both cases assert their swept selector list
  against an exact count, so the known IDs in each selector list are counted, but an unrelated added control is not
  detected. At 800px and 390px the ⋮ trigger and the close button are 30px squares with a 3px radius.
- `chunk-delivery.shell-sweep.spec.ts` mounts the board, detail dock, and General tab directly with both a PR and a
  landed repository at 1280px and 390px. All outbound anchors stay within the viewport and outside the card's select
  button, while the dock and General tab both show the explicit human-merge wait.
- `delivery-layout.shell-sweep.spec.ts` covers the real routed Delivery drawer and phone full-page composition at
  1280px, 901px, 900px, 390px, and 320px, with 16 repositories and 60 history entries inside a height-bounded app shell.
  It asserts the drawer's repository and history columns split above 900px and stack at 900px and below; the full-page
  composition stacks at every swept width. It checks horizontal bounds, the drawer's bounded height, independent column
  scroll ownership when split, and drawer-owned scrolling when stacked. After scrolling the owning pane, the final
  history entry must be fully visible inside it and the shell, with a non-zero height and a hit-testable center. A
  failed work line stays inside its phone card and its row at 390px and 320px. The full-page screen's header wraps its
  sub-line and a long chunk id with nothing clipped at 390px and 320px, while the 1280px drawer keeps each on one line.
- `machine-detail-header.shell-sweep.spec.ts` covers the machine detail dock's header: clicking Pause opens a
  confirmation dialog, and the identity and action clusters stay inside the header with a long chunk id and runner name
  at 390px, 320px, and a `LocalPanelLayout` desktop width. At 1024px and 390px the status label renders as a kit badge
  in its tone's colour, with node text after it. The ⋯ trigger and the close button are 30px squares with a 3px radius
  at each width.
- `chunk-artifact-structured.shell-sweep.spec.ts` covers the two structured readings of a garden asset artifact —
  `ChunkArtifactDelta` and `ChunkArtifactSurvey` — mounted through `ChunkArtifactBody` inside a height-capped flex
  column. Each must bound itself at the cap and scroll its own overflow (`.rd-body`'s `scrollHeight` exceeding its
  `clientHeight`, its own bottom staying inside the capped page) rather than growing to its content, proving the
  flex/`min-height: 0` chain that runs from the body's host through the renderer's host and `.fd`/`.fs` column to the
  disclosure shell actually resolves. Both shapes are swept, never one: they render in the same slot, and a sizing rule
  naming only one of them is exactly the defect this catches. Proven able to fail by dropping either host tag from
  `chunk-artifact-body.css`'s shared sizing rule.
- `graph-explorer-list.shell-sweep.spec.ts` covers the explorer's two row levels, built on `KitSelectRow` in one
  `fleetKitSelectList`, with the first lineage genuinely expanded so the nested level lays out. At 520px, 390px, and
  320px the version count, its right-anchored short id, the version badge, and the retired filter chip must stay inside
  the list's own right edge; the long graph name itself is not bounded — a real layout claim, since both levels render
  their content projected into another component's row rather than into a box this stylesheet owns.
- `finding-fact-timeline.shell-sweep.spec.ts` covers the finding detail panel's fact-chain timeline, mounted through the
  composed `FleetFindingPanel` because the timeline is never reached bare in the app: at 390px and 320px a genuinely
  unbroken long note (an ordinary-prose fixture wraps at word boundaries regardless of `overflow-wrap: anywhere` and
  proves nothing) must stay in a row with no horizontal overflow (without measuring line wrapping) — gardening sits in
  the hub's mobile bottom tab bar, so the narrow widths bind (`bzh:narrow-viewport-tier-rule`). At 390px an absorbing
  finding id uses the ref role while its label uses dim metadata.
- `finding-panel.shell-sweep.spec.ts` covers the finding detail panel's Summary and Note, each a `fleet-kit-prose-block`
  in its `markdown` format: at 1280px, 390px and 320px the rail and tick must sit beside both blocks, the Markdown
  paragraph's computed `white-space` must be `normal` rather than an inherited `pre-wrap`, the Summary label and the
  Timeline `h4` must share computed `text-transform`, `letter-spacing` and `font-size`, and nothing may overflow
  horizontally. Proven able to fail by nesting the Markdown inside `.tx` in `kit-prose-block.html`. With a project
  marker the header leads with the project's swatch, named for the project, with no header overflow, and none without
  one. At 1280px, 390px, and 320px its three fact dates use metadata, the observed count uses body, and the revision
  uses the ref role.
- `gardening-findings-filters.shell-sweep.spec.ts` covers the findings tab, which spans every routine and every scope:
  at 390px and 320px the four filter dropdowns (routine, scope, class, state) must render with no filter-label column
  and no horizontal overflow of `.gf-filters`, the finding list's first row must start within the first screen, and an
  opened class popup over 50+ distinct classes must stay within the viewport horizontally and scroll vertically; a row
  from a bucket mixing two routines and two scopes must render its own routine and scope with no horizontal overflow of
  the row itself. Also checks a long, unbroken class name and `.fl-ref` share a line within 6px vertically; ellipsis is
  not measured — gardening sits in the hub's mobile bottom tab bar, so the narrow widths bind
  (`bzh:narrow-viewport-tier-rule`). Over a tenant of two projects with same-named routines and scopes, at 1280px and
  390px, each finding row carries its project's swatch and tint, each routine option its own project's swatch, the
  chosen routine's trigger its swatch and a name ending in the project, and the scope filter then lists only that
  project's scopes; on a tenant of one project nothing is marked — no row, no routine or scope option, and no chosen
  routine's trigger.
- `kit-master-detail.shell-sweep.spec.ts` covers the `KitMasterDetail` kit member's own collapse rule: at 1024px the
  detail pane's `left` must sit at or past the list pane's `right`, with the list pane's resolved width matching
  `--master-list-col`; at 390px and 320px the two panes must genuinely stack — a common `left` with distinct `top`s —
  with no horizontal overflow. Proven able to fail by forcing the base `:host` `flex-direction` to `row`. Under
  drill-down at 740px — inside the 720–767px band the media query reads as row — a lone list or detail pane fills the
  host's width, the list case proven able to fail by deleting the `.kmd-list--only` rule inside the media query, and the
  detail case by deleting the `.kmd-pane--hidden` rule, which leaves the inactive list pane mounted but not
  `display: none`; and a projected slot element bounded with `flex: 1; min-height: 0; overflow-y: auto` stays within its
  pane's height and scrolls itself, proven able to fail by making `.kmd-detail` `display: block`.
- `graph-session-table.shell-sweep.spec.ts` covers `GraphSessionTable`'s columns, mounted alone at 800px, on a page the
  hub's mobile bottom tab bar cannot reach, so the narrow-viewport tier rule does not bind here. Every header and data
  cell of a session row with a populated harness set must sit side by side with no column overlap and no overflow of the
  table's own right edge, and the harness list's text must render — a real layout claim jsdom cannot make. Proven able
  to fail by widening the table's cell padding far enough that the row no longer fits inside the table's own full width.
- `events-scroll.shell-sweep.spec.ts` covers the Events page's feed, mounted inside a bounded, clipping stand-in for the
  app shell at 1280px and 390px with more events than the viewport holds. The rows list must overflow its own box and
  scroll to the last event while its closest `.body` ancestor does not scroll, proving the host chain's `min-height: 0`
  / `display: flex` that jsdom never lays out.
- `graph-detail-header.shell-sweep.spec.ts` covers `GraphDetailHeader`'s lifecycle badge, framed in a `KitPanel` header
  bar at 800px for a retired and an enabled graph. The badge must render as a text-variant kit badge — no pill or soft
  class, no border — whose computed colour equals the lifecycle tone's resolved token (`--red` retired, `--cyan`
  enabled), and must lead the bar's right-aligned trailing cluster: well clear of the graph id, followed only by the
  retire/re-enable control flush against the bar's right edge. Proven able to fail by dropping the badge's
  `margin-left: auto`.
- `chunk-transcripts-provenance.shell-sweep.spec.ts` covers the transcripts tab's per-segment harness-provenance badges:
  two segments recording distinct harnesses render two genuinely distinct badges, at the board's own narrow,
  mobile-reachable width, with no page error and no horizontal overflow. An open, truncated segment's `open` and
  `truncated` tags render as kit pills in `--label-dim` and `--amber`, each bordered in its own colour. A segment row
  lays its label and pills on one vertically centred line, the label left of the pills with a positive gap and no
  overlap, and no badge's untrimmed text carries leading or trailing whitespace.
- `mobile-tab-bar.shell-sweep.spec.ts` covers the shared mobile bottom tab bar (`MobileTabBar`) carrying the four-tab
  runner strip with a two-digit Asks count: at 390px and 320px the count renders as the kit's `--amber` count chip,
  inside its own tab and the bar, with no horizontal overflow of the bar.
- `chunk-timeline-provenance.shell-sweep.spec.ts` covers the node-history timeline's harness-provenance badges: two
  steps recording distinct harnesses render two genuinely distinct badges beside their own usage figures, at the same
  narrow width, with no page error and no horizontal overflow. A second case, mounting the timeline over a step carrying
  only a runner-reported estimate, proves the estimate renders on the timeline, folded into the step's one cost figure,
  with no horizontal overflow at the same width.
- `chunk-timeline-forensics.shell-sweep.spec.ts` covers the node-history timeline's bounce and restart rows, mounted as
  both the timeline and the Node history tab's Selection list: at 390px and 320px a bounce carrying a long envelope and
  a restart carrying a long operator name render, the bounce with a non-zero height and above the restart in time order,
  with no page error and no horizontal overflow on the list or the page.
- `chunk-detail-view-provenance.shell-sweep.spec.ts` covers the runner's escalation resume box's harness-provenance
  badge: it renders with the resume command at the runner's own narrow width, with no page error and no horizontal
  overflow.
- `chunk-awaiting-human.shell-sweep.spec.ts` covers the Gate panel's origin line: a long runner id in "gated by runner …
  (runner config)" renders without horizontal scroll at about 390px; actual wrapping is not measured.
- `kit-ref-link.shell-sweep.spec.ts` covers `KitRef` and `KitLink` in real Chromium: each in its own role colour and
  undecorated at rest, an anchor underlined on hover where a span ref is not, and `Tab` passing over the span to draw
  the focus ring on each anchor in `--c-focus`.
- `kit-tabs.shell-sweep.spec.ts` covers `KitTabs`' two tiers mounted together, the top strip over a `variant="sub"`
  strip: at each swept width the sub strip renders shorter than the top strip and its active tab cyan beside the top
  strip's amber, with the kit tokens injected so both strips' colours resolve to real values. The same file covers the
  keyboard model of a `KitTabGroup` holding a strip and its panels in real Chromium: Tab from a prior focusable lands on
  the selected tab and the next Tab leaves the strip, Left/Right/Home/End move focus and selection with `activeChange`
  following, and only the matching panel is visible with its content instantiated.
- `tenant-picker.shell-sweep.spec.ts` covers the hub's tenant picker (`TenantPicker`), mounted with a short, a long, and
  a one-letter tenant name: at 1280px, 390px, and 320px every option must share one width and left edge — rather than
  each its own (the widest name is not measured) — with every option's right edge inside the viewport and no horizontal
  overflow of the page.
- `chip-pointer.shell-sweep.spec.ts` covers real pointer selection in the project color picker after a custom color and
  repeated clicks on an enabled `KitChips` option, asserting one choice per click.
- `projects-table.shell-sweep.spec.ts` covers the Setup projects table, mounted with a project whose name has no break
  opportunity and whose "no runner" badge shows: at 360px, 768px, and 1280px the page never scrolls sideways, the table
  stays inside the viewport, the badge text renders with a width and stays on screen, and the long-name row's project
  swatch sits beside its light. A wired project's light paints the `--green` token and a wanting project's the `--red`
  one.
- `project-detail.shell-sweep.spec.ts` covers the Setup project detail page at 1280px and 390px: the empty pick prompt,
  no queue or empty revisions while their reads are in flight, the empty-revisions state once read, and no sideways
  scroll. It also checks the header swatch beside the name at both widths and, on desktop, the color picker dialog's
  palette chips horizontally bounded inside the dialog. At both widths the unwired project callout uses warning roles
  for its text, border, and background.
- `side-nav.shell-sweep.spec.ts` covers the hub's desktop sidebar: expanded and collapsed it takes its declared widths,
  its brand block ends level with the header bar, the collapsed rail's label flyout shows beside a focused item and
  inside the viewport, and a switcher's panel opens beside the rail rather than over it. The active item's label and
  left edge compute to `--c-selected`.
- `mobile-titlebar.shell-sweep.spec.ts` covers the mobile titlebar under a project lens: at 430px, 390px, 360px, and
  320px a long project name stays inside the bar, the project's name keeping a visible share, with the live dot and the
  menu on screen and hit-testable.
- `hub-setting-field.shell-sweep.spec.ts` covers a hub setting's controls at 1280px, 390px, and 320px: the text, number
  and unit-select controls are 37px tall at `--fs-md` with `8px 12px` padding, the unit text is `--fs-md`, the select's
  trigger button — not only its host — is at least 7rem wide and fills the host, and nothing overflows. With the
  Settings view mounted at 1680px and 390px, default, custom, dirty, and invalid fields use their respective metadata,
  accent, and bad roles. The current TOC link and edge use selection before and after scrolling; the TOC is hidden at
  390px.
- `account-view.shell-sweep.spec.ts` covers the account page's profile values at 1280px and 390px: each computes to the
  `--c-body` colour, never gold.
- `kit-skeleton.shell-sweep.spec.ts` covers `KitSkeleton`'s shimmer: each running animation's keyframes hold only
  `transform`, on a `::before` layer four bars wide that its bar clips.
