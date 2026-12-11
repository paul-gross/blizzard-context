# blizzard-mock command detail (`bzh:matrix-command-mock`)

<!-- the `###` sections below are machine-parsed by `blizzard-context:/scripts/check-registry-drift.py`'s `_sections(text, "###")` — at `##` it reads no sections at all. -->
<!-- rumdl-disable MD001 -->
<!-- The `### blizzard-mock:unit-test` heading and its test-filename code spans are machine-parsed registrations — keep them verbatim. -->

Read [`../../blizzard.md`](../../blizzard.md) first for the short command and the method-id inventory;
[`../commands.md`](../commands.md) routes to the other methods' detail.

### blizzard-mock:unit-test

Bare `uv run pytest` — the default suite: unit plus component coverage of the mock forge (issues, PRs, real-git merges,
every lever), the fixture-workspace scaffold, the mock coding-harness engine and façades, the CLI-surface harness mode
and its own lever roster, the mock-data CLI, and the stub OAuth IdP (`test_idp.py` — the `blizzard-mock-idp` oidc and
github surfaces plus its `/_levers` control plane). `.github/workflows/{pr,push}.yml` run this same method, minus the
`needs_blizzard`-marked wire-parity and real-runner tests (`mise run test -- -m "not needs_blizzard"`, check name
`gate / pytest (sans needs_blizzard)`). The separate `gate / wire parity (needs_blizzard)` job checks out the resolved
blizzard commit and runs every `needs_blizzard`-marked module. The bare local command stays unmarked and fail-closed.

The wire-parity guard (`tests/test_wire_parity.py`), the mock side of `bzh:wire-change-extends-mock`, maps every
mock-hub response model to the hub schema it mirrors and diffs field sets against the committed
`blizzard/openapi/hub.openapi.json`; deliberate omissions are declared inline, so a new real field fails. Every mirror
model must be mapped or explicitly declared unschemaed — `RouteClaimConflict` is the one unschemaed entry. The guard
separately maps the transcript lane's request-body mirrors in `mock_hub.api.deps`, which are invisible to the
response-model sweep. It also diffs the batched `/events` fact vocabulary against
`blizzard/src/blizzard/foundation/fact_kinds.py`'s constants — a kind the mock never learned fails here, not silently at
runtime — and sweeps the mirror service entry points for two adjacent same-typed positional parameters, which transpose
silently.

The fixture contract guard (`tests/test_fixture_contract.py`), also marked `needs_blizzard`, compares the fixture
vocabularies and event severity mapping with the sibling's authoritative symbols. It covers the existing seed statuses
and escalation causes, and checks the fixture role subset against the sibling's roles. It inspects the sibling through
its interpreter without importing blizzard into production mock code.

`tests/test_fixture_persistence.py` exercises the fixture store persistence API: prepared reflection, latest
tenant-scoped memberships, one read per table, multi-row inserts respecting the connection's parameter limit,
transactional counter reservation and rollback, and pending-ledger recovery at both sides of the store commit.
`tests/support/round_trips.py` supplies `SQLObserver` and `HTTPObserver`, which record executed SQL and HTTP requests
respectively; `tests/support/fixture_apply_environment.py` supplies the lease-private real-service harness. The
observers make round-trip assertions against executed operations, not a mock's count of intended writes.

The guard is fail-closed: it reads the sibling `blizzard` worktree (`$BLIZZARD_SOURCE` overrides the default path) and
fails rather than skips when it cannot resolve one — parity never checked is not a green. The real-runner module also
uses `$BLIZZARD_RUNNER_BIN` from that checkout. `.github/actions/resolve-blizzard-ref/` selects a same-named `v*` tag,
the PR head's matching branch or its `master`/`release/X.Y` base, or `master` on a master push; other implicit events
fail. `.github/workflows/nightly.yml` passes an explicit `master` ref to the reusable gate on a schedule. The resolver
logs the selected ref and commit, and checkout pins that commit.

### blizzard-mock:e2e

`uv run pytest -m e2e` — the fleet acceptance proof: a scripted prompt lands a commit the mock forge merges to bare
`main`. It also runs env-shaped fixture apply checks against a provisioned scratch workspace, real sibling hub and mock
forge: check/apply, adoption, reruns, differences, prefixes, tenant isolation, applying into a named tenant and
partial-failure retry. The fixture modules are also marked `needs_blizzard`; a green run must execute them, not skip
them. Shell people and invitations are read back through the real hub's member and invitation APIs; coverage also
exercises username adoption, role differences, email conflicts, and retry after pending-ledger and store-commit failure
boundaries. The backlog cases (`tests/test_fixture_backlog_e2e.py`) read labels, issues and threads back through the
forge's REST routes, ingest an issue into a chunk's work items, apply prefixed copies, report an unreconciled title,
refuse an undeclared label, finish a multi-request apply stopped after one write, and recover a hub item after a crash
between its POST and its `done` row. Graph and gardening coverage reads real graph, configuration and proposal APIs,
checks same-apply relationships, closure actors and proposal states, prefixed copies, reconciliation and the invariant
CLI. Runners-kind hosts and runners, applied beside a shell, are read back through the real hub's runner and host lists:
each presence and brake, a host's runners under it, and the declared-roster distinction. Coverage also exercises refusal
before writes of a too-recent offline `last_seen` against a raised cutoff, a subscription outside the host's roster, and
a host-less runner's `bindings`; unreconciled presence and brake differences; and an unchanged rerun. Activity chunks
(`tests/test_fixture_activity_e2e.py`) in each status are read back through the chunks API with their node, runner and
issue thread, pass the invariant CLI, keep a ready chunk ready in a tenant the env's runner does not serve, report a
changed status unreconciled, finish an interrupted hub-item adoption, and apply a second time with no writes. A delivery
world in a tenant no runner serves reads a two-repository `delivering` chunk back with one repository landed at its pull
request's merge commit and one pull request open, each branch on its origin at the pull request's head, held in place
across hub polls; a `done` chunk's landing on the base branch; bounces in one chunk's history; and a `bounce-cap`
escalation past the cap, with one at the cap refused. It passes the invariant CLI before and after the polls, applies a
second time with no writes beside a codebase fixture for a repository holding a merged pull request, and reports a pull
request declared in another state unreconciled without writing. The `self` cases
(`tests/test_fixture_activity_self_e2e.py`) step a live runner around an apply: every `self` chunk keeps its status, no
ready chunk is claimed, the dashboard and transcript reads serve what was declared, both invariant checks pass, a second
apply writes nothing, the hub learns of the local pause, the pause is engaged before `config apply`, and a stop on
either side of each store commit is finished by a rerun. An event naming `self` reads back under the env runner's id
through the events API and is written once. The scale script (`tests/test_fixture_scale_e2e.py`) builds ten copies, each
with its own project and issues, in a run killed partway and finished by a rerun, and one generated world of 1,000
chunks each on its own forge issue; a further rerun of either writes nothing. Usage and the event log are read back as a
generated week of hourly usage rows with costs in range, a chunk reading cost-partial through the chunks API, and
written-out and generated events through the events API, told apart by `detail`, with an empty message reading its
kind's phrase. The same cases cover an unchanged rerun, a changed `message` reported unreconciled, events inserted and
appended around a keyed one, a copy per prefix, another seed into a fresh tenant, a rerun finishing an apply stopped on
either side of the store commit without doubling a row, and the invariant CLI. A world setting every field of the
fixture models (`tests/test_fixture_full_format_e2e.py`) applies beside a live runner and its rerun writes nothing.
`starter` (`tests/test_fixture_starter_e2e.py`) runs against a scratch env it can reset, with the runner a winter
service: a census finds each edge state of the starter world through the hub API, the forge and the runner, before and
after runner ticks and hub polls; a rerun over a changed env repeats the generated text; with the hub, forge or runner
down it exits 2 naming the service and changes nothing; and the library's files apply one by one.

### blizzard-mock:gate

`mise run gate` (`[tasks.gate]`) runs the ordinary checks locally: ruff format --check, ruff check, pyright,
`uv run pytest -m "not needs_blizzard"`, and the process-reference Vale rule. Run
`mise run test -- -m needs_blizzard -n auto` with a synced sibling blizzard checkout for the separate parity proof; it
is the command `gate.yml` runs, spread over one xdist worker per CPU (`-n 4` pins four). `gate.yml` runs the Vale rule
as its own dedicated job, installing it through `jdx/mise-action` the same way the `quality` job already installs mise
to run `mise run lint`/`typecheck`.

### blizzard-mock:process-ref-lint

`mise exec -- vale --output=line .` from the repo root — `styles/Blizzard/ProcessReference.yml` against `.vale.ini`'s
`[*.md]` and `[{src,tests}/**/*.py]` sections. Same token set and no-exemption-list rule as `blizzard:process-ref-lint`.

### blizzard-mock:ci

`gh run watch --repo paul-gross/blizzard-mock <run-id> --exit-status` — watch a GitHub Actions run, the `push`
merge-gate on master or the `pr` gate, to completion, exiting non-zero on failure. Both include the parity job; the
scheduled `nightly` caller proves against blizzard's `master`. The real-to-mock parity guard covers `IHubClient` routes,
and the mock-to-real guard covers declared response and event shapes; the mock runner's `/_drive/*` contract and
`IHubGateway` still have no independent cross-repo diff.

**Required checks on `master`.** The four `pr.yml` checks below are the set an operator applies and verifies via
`blizzard:manual-branch-protection`. A `hotfix/` pull request into `master` skips the two test jobs by condition, which
pass their required checks skipped. The protection binds admins and requires a pull request, with no approving review:

```bash
gh api -X PUT repos/paul-gross/blizzard-mock/branches/master/protection --input - <<'EOF'
{
  "required_status_checks": {
    "strict": false,
    "checks": [
      {"context": "gate / ruff + pyright"},
      {"context": "gate / pytest (sans needs_blizzard)"},
      {"context": "gate / process-reference lint"},
      {"context": "gate / wire parity (needs_blizzard)"}
    ]
  },
  "enforce_admins": true,
  "required_pull_request_reviews": {"required_approving_review_count": 0},
  "restrictions": null
}
EOF
```

### blizzard-mock:unit-test-scoped

`uv run pytest <test paths>` from the `blizzard-mock` repo root runs the named test files only, for a change that
touches one part of the mock fleet. The whole suite takes a few minutes on an idle host; a scoped green claims only the
files it ran, and `gate.yml` runs the whole suite on every pull request.

### blizzard-mock:build

`uv sync` in the `blizzard-mock` repo.

### blizzard-mock:lint

`uv run ruff check .` from the `blizzard-mock` repo root, governed by
[`../../../standards/python.md`](../../../standards/python.md) like the two rows below.

### blizzard-mock:format

`uv run ruff format --check .` from the `blizzard-mock` repo root.

### blizzard-mock:typecheck

`uv run pyright` from the `blizzard-mock` repo root — strict over repository-owned Python, excluding dependency, cache,
and dot-directory output (`bzh:strict-types`).

### blizzard-mock:ci-workflows

`mise x actionlint@1.7.12 -- actionlint` from the `blizzard-mock` repo root scans `.github/workflows/` by default. It is
local-only: that repo's `gate.yml` does not run it.
