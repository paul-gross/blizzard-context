# A test earns its place (`bzh:test-earns-its-place`)

Which tests a suite keeps and which are weight. Written at file-per-rule granularity in the slot skeleton
`winter-canon:/rule-shape.md` owns (`canon:rule-shape`): the classes table is the contract the Rule slot requires, not
skeleton drift. Where a test goes is `bzh:test-tier-placement`'s ([`./tier-rules.md`](./tier-rules.md)); whether a green
run is evidence at all is [`./evidence.md`](./evidence.md)'s.

## Rule

Keep a test only while it pins a behavior no other test pins, observes that behavior through its result, and sits at the
tier `bzh:test-tier-placement` assigns it. A kept test pins a branch, refusal, default, or invariant a caller can
observe; its own assertions observe what its name claims (`bzh:case-pins-its-own-name`), and inverting the behavior
turns it red. A call at a boundary is behavior when the call is the effect — the request the CLI sends, the write to the
forge — so asserting a recorded boundary call pins a result; asserting the order or arguments of calls between internal
collaborators does not. A behavior no tier can observe without asserting a double the test itself configured belongs to
a manual method, not to a test that asserts its own mock.

A test that fails the keep-side is weight, sorted into one class below and given that class's remedy — never kept for
the count it adds:

| Class                     | Signature                                                                                                                                                                               | Remedy                                                                                                                                                                                                  |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Assert-nothing**        | The test drives a path and asserts nothing that would fail were the behavior inverted — `bzh:mutation-review-selection`'s litmus, failed                                                | Add the assertion that would fail, per the Weak assertion class of `bzh:mutation-survivor-classification`; delete the test only when another test already pins the behavior, which makes it Duplicative |
| **Duplicative**           | Another test already pins the same claim — at another tier, or as a sibling or parametrized case taking the same branch. Two cases sharing a body are `bzh:case-pins-its-own-name`'s    | Delete the copy at the higher tier, or rewrite it onto what only its tier can show and name it for that                                                                                                 |
| **Implementation-welded** | The test asserts how the code reaches its result — a private attribute, a private method called as the subject, an internal call order — so a refactor that keeps behavior turns it red | Re-assert on the result: the returned value, the stored state, the emitted event, or the boundary call the behavior consists of                                                                         |
| **Ceremony**              | Setup, fixtures, or parametrization whose combinations distinguish no behavior — an argument the body never reads, an axis every value of which takes the same branch                   | Drop the axis or fixture, keeping one case per branch                                                                                                                                                   |

## Why

Every test costs a run on each change and an edit on each refactor, and a test that pins nothing another test does not,
or pins the route instead of the result, pays that cost while catching no regression of its own. Weight also hides gaps:
a suite read by its case count looks covered where a behavior is pinned once, through a private field.

## Scope

Binds every test in `blizzard/tests/`, `blizzard/exemplars/python/tests/`, the Angular `*.spec.ts` under
`blizzard/web/projects/`, and `blizzard-mock/tests/`. A guard under `blizzard/tests/guards/` whose subject is the
repository's own structure asserts that structure by design, and is not implementation-welded for it.

## Detect

Two halves, and a check may take over only the first:

- **Mechanizable.** Two cases sharing a body — `tests/guards/test_no_duplicate_test_bodies.py` already fails them. An
  Assert-nothing case at the unit tier surfaces as a `blizzard:mutation` survivor that a test executes yet stays green
  on. A parametrized argument the body never reads, an assertion reading a name the test suppresses `reportPrivateUsage`
  for, and an assertion over `mock_calls` order are greppable tells a later check can enforce.
- **Judgment.** Whether a recorded call is the behavior or only the route to it; whether two differently written tests
  pin the same claim; whether a parametrize axis reaches a distinct branch. A reviewer asks of each test: what
  regression would this catch that no other test catches, and would a refactor that keeps the behavior leave it green?

## Do

- `tests/unit/runner/loop/test_takeover_closure.py::test_pull_leaves_a_takeover_the_hub_still_holds` fakes only the hub
  boundary, runs the step, and asserts the takeover the store still holds.
- `exemplars/python/tests/unit/runner/test_loop_wiring.py::test_each_build_joins_the_factory_seams_to_that_passes_config`
  proves a wiring through the built context's public fields.

## Don't

- `tests/unit/hub/delivery/test_hub_node_transactions.py::test_bounce_rereads_facts_after_the_write_on_the_locked_token`
  calls the private `_bounce`, reads the private `_escalations`, and asserts call order across `MagicMock`s — a refactor
  that keeps the bounce's outcome turns it red.
- `tests/component/hub/test_export_wiring.py::test_the_roster_and_the_routes_serve_the_containers_export_instances`
  asserts the private `trace_sweep._steps is trace`, where the loop-wiring exemplar above asserts the public fields of
  what the wiring built.
- `tests/component/hub/domain/operations/test_delete_chunk.py::test_delete_refuses_a_chunk_that_is_a_standing_prerequisite`
  restates the refusal
  `tests/unit/hub/domain/operations/test_delete_service.py::test_delete_refuses_a_chunk_that_is_a_standing_prerequisite`
  already pins with its ports faked, while what only the component tier shows — that an edge declared through the store
  is the edge the refusal reads — goes unnamed.

## See also

- `bzh:mutation-review-selection` in [`./evidence.md`](./evidence.md) — the litmus the Assert-nothing class fails, and
  `blizzard:mutation` as its mechanical detector.
- `bzh:mutation-survivor-classification` in [`./mutation-survivors.md`](./mutation-survivors.md) — the Weak assertion
  remedy an Assert-nothing test takes.
- `bzh:case-pins-its-own-name` in [`./evidence.md`](./evidence.md) — the identical-body half of Duplicative.
- `bzh:test-tier-placement` in [`./tier-rules.md`](./tier-rules.md) — the tier a kept test sits at.
