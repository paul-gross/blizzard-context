# Test-placement guide

<!-- This file is an index: one row per tier, what that tier alone can show in a short cell. A row that grows prose widens every row of its table; what a tier runs and cannot see is its command detail under ./commands/test-tiers/. -->

Where a test goes, under `bzh:test-tier-placement` ([`./tier-rules.md`](./tier-rules.md)): start at the bottom rung and
climb only while the assertion needs what the next rung alone can show. Each tier's command, reach, and blind spots are
its detail under [`./commands/test-tiers/`](./commands/test-tiers.md).

## The ladder

| Tier              | Climb here only to show                                                                          |
| ----------------- | ------------------------------------------------------------------------------------------------ |
| Unit              | A rule or computation over values, its ports faked                                               |
| Component         | What no fake can: the SQL a store runs, a route through the app, container wiring, an OS process |
| Service           | A running hub, runner, or fleet driven from outside                                              |
| UI                | What an operator sees in the served board, at a stated viewport                                  |
| `web:unit-test`   | An Angular model's logic, or what a component renders and emits                                  |
| `web:shell-sweep` | Layout and computed style in a real browser                                                      |
| Manual            | What no automated tier reaches                                                                   |

## Off the ladder

- A test whose subject is the repository itself — a workflow, a contract, a script — is a guard under `tests/guards/`
  (`bzh:mirrored-test-layout`).
- A store revision's test sits beside the revision (`bzh:colocated-migration-tests`).
- A spawned fake external-tool CLI is service tier; a generic subprocess stays component
  (`bzh:external-cli-fake-is-service-tier`).
- A service case whose subject is Python itself stays pytest
  ([`./commands/test-tiers/service.md`](./commands/test-tiers/service.md#blizzardservice-test)); a new end-to-end
  scenario is a `tests/service/fleet/` spec, never a case added to the `blizzard:journey` capstone.
- Crash recovery spans tiers ([`./tier-rules.md`](./tier-rules.md#crash-correctness-is-a-dimension-not-a-tier)).
