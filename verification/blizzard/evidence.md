# Whether a green run proves anything (`bzh:matrix-evidence`)

The suite is green. This file owns the separate question of whether it actually pins the behavior its name claims — and,
since a claim is what evidence is measured against, the planning question beside it: which claims a change makes false,
and which it newly owes.

What follows binds the evidence a verification claim rests on, not the inner loop: a dev-test iteration may run narrower
checks or defer a gate entirely, so long as the full declared method runs green before the work is called verified, and
a narrowed run is a convenience rather than claim evidence.

## An assertion is worth only what it observes (`bzh:assertion-observes-its-claim`)

**Rule.** Claim from an assertion only what its body observed: a negative assertion proves absence only over the window
it watched, so a fixed sleep shorter than the subject's own cadence proves nothing, and a write that looks idempotent
from the code alone is provably idempotent only once the suite performs it twice and re-reads the resulting state.

**Why.** A green assertion is evidence of the observation it made, not of the property its author had in mind, and the
distance between the two is where a regression stays green.

**Detect.** A negative assertion whose only barrier is a delay shorter than the subject's cadence, or none; an
idempotency, convergence, or no-duplicate claim whose case performs the operation once. Whether a service spec's wait is
a barrier at all is `bzh:service-waits-on-the-system`'s ([`./service-tests/time.md`](./service-tests/time.md)).

**Do.** Perform the land twice against the same chunk, then read the forge's merge list and assert one entry.

**Don't.** Sleep 100 ms, then assert that no second merge was recorded, on a lane whose pass runs every second.

## Choosing a mutation, and when its claim is admissible (`bzh:mutation-review-selection`)

**Rule.** Mutate a candidate line — flip a condition, drop a guard, invert a comparison — and re-run the suite; reading
a diff line by line cannot tell you which lines the suite would catch a regression on. A guard test that passes with its
guard deleted is not a guard, so mutate it to find out. Choose the candidate by who authored the load-bearing decision:
when the change authored it, mutate the change's own new branch or predicate — the one the acceptance criteria turn on,
defended by the plan; when it pre-exists the change, reach first for a decision defended by a comment long enough to
argue for itself, which is the decision easiest to silently revert. Justify the mutation against the symbol you actually
mutated, whichever you picked.

**Why.** The same litmus generalizes to any verification check — a runbook step, a CI gate, a deploy health probe: ask
whether it would still pass had the change never happened, and if it would, it is a surviving mutant rather than
evidence.

**Detect.** `blizzard:mutation` is the mechanical detector — `mise run mutation <scope>` runs this litmus over every
mutable line of a garden scope at once and writes each mutant the selected tests stay green on, with its diff, to
`mutants/report.json`; `bzh:mutation-survivor-classification` in [`./mutation-survivors.md`](./mutation-survivors.md)
sorts what it reports. By hand, the signature is a mutation whose stated justification names a different symbol than the
line mutated — a defect in the plan, not a stylistic quibble.

**Do.** Make the claim per-assertion, naming the assertion that fired.

**Don't.** Rest the claim on the suite's exit status. "The suite fails against the pre-fix code" is a claim about the
aggregate exit code, and an aggregate red can be true because an unrelated assertion tripped while the one that matters
kept passing — leaving the claim vacuous for the case it was meant to cover.

**See also.** `bzh:test-earns-its-place` in [`./test-weight.md`](./test-weight.md) — the Assert-nothing class a test
failing this litmus falls in, and when it is pruned rather than strengthened.

## A case pins what its own name claims (`bzh:case-pins-its-own-name`)

**Rule.** Write each case so its own body observes what its own name claims.

**Why.** A test whose body matches a sibling's asserts only what the sibling already asserts, so its name is a claim
nothing observes, and the behavior that name promises goes unpinned while both cases read as covered.

**Detect.** `tests/guards/test_no_duplicate_test_bodies.py` fails on any two cases sharing a body; a deliberate
cross-tier re-run is declared in that file rather than tolerated.

**Do.** `test_reap_expires_a_stale_lease` ages its lease past the timeout, runs the reap, and asserts that lease is
gone, beside a `test_reap_skips_a_fresh_lease` that asserts a fresh lease still stands.

**Don't.** `test_reap_expires_a_stale_lease` written by copying `test_reap_skips_a_fresh_lease` and changing only the
name — the guard fails on the shared body, and past it the stale-lease behavior the name promises stays unobserved.

## A gating tier pins the production path (`bzh:gating-tier-pins-production-paths`)

**Rule.** Pin every production path at a gating tier — a tier whose run is a check a pull request into `master` must
pass, which the required-checks list under [`blizzard:ci`](./commands/packaging.md#blizzardci) names. A required check a
pull request skips by condition passes without running, so a tier that runs only on some pull requests — the store
baseline, the upgrade rehearsal — gates only those. A path only a method no pull request requires drives is unpinned,
whatever that method shows. This rule is the one home of the term *gating tier*; every other use cites it.

**Why.** A manual exercise, the local-only `blizzard:winter-binding`, and a scheduled-only run such as
`blizzard:postgres-uow-concurrency` gate no pull request, so a path covered only there can be deleted with every
required check green.

**Detect.** A config key read from the operator's toml and dropped before its consumer changes nothing any tier can see.
`tests/guards/test_config_keys_reach_a_gating_tier.py` is the floor for the config-key half — every key of every
operator-written config dataclass, nested blocks included, must be named by a gating-tier test, and the guard's own
inventory is at [`./commands/test-tiers/unit.md`](./commands/test-tiers/unit.md#blizzardunit-test). Naming a key is
weaker than pinning its threading, which `tests/unit/runner/test_loop_build.py` does case by case for the keys it
covers.

**Do.** Where production takes one route and the gating tests drive a test-convenient other route, extend a gating case
onto the production route rather than trusting a method no pull request requires.

**Don't.** A config key — say a new `[queue]` knob — whose only proof is a `blizzard:manual-hub` exercise of the running
hub: no pull request runs it, so the key can stop reaching FILL with every required check green.

## Plan against the claims a change falsifies (`bzh:falsified-claims-grep`)

**Rule.** Plan against the claims a change falsifies, not only the files it touches: enumerate the claims the change
invalidates, then grep each phrasing across both the app and the harness, opening every hit rather than stopping at the
first.

**Why.** A plan's surface inventory answers which files a change touches, a different question from which existing
claims the change makes false — a doc statement, a comment, a field name, or a test's premise can go stale in a file the
change never opens.

**Detect.** A plan whose inventory lists files and no claim, or a change to a default, a name, or a behavior whose plan
carries no grep for the phrasing it retires.

**Do.** Sweep the app side, then the harness side, whose path resolves through `AGENTS.winter.md`'s `# Path notation resolution` list:

```bash
grep -rn '<falsified phrasing>' src/ docs/ openapi/ web/
grep -rn '<falsified phrasing>' <blizzard-context worktree>
```

**Don't.** Plan from `git diff --stat` alone — a docstring in a module the change never opens still asserts the old
default, lands with the change, and lies from its first read.

## Plan against the claims a change owes (`bzh:owed-claims-landed`)

**Rule.** Plan against the claims a change newly owes, not only the claims it falsifies: a change that grows a surface a
graph author meets, or changes execution policy an operator or a worker can observe, names the domain statement it now
owes and lands the statement in the same change. The home is the `blizzard-context:/domain/` file modeling the concept —
the home `bzh:one-prose-home` assigns a domain concept — with two placements the domain tree's own shape decides:

- A key inside a contract the domain file has delegated to a standard is placed by `bzh:domain-no-technical-detail`'s
  Exception in [`../../domain/no-technical-detail.md`](../../domain/no-technical-detail.md), which owns the spoke that
  takes the key and what the domain file keeps.
- A mint-time outcome that judges the graph as a whole, whose domain file is a router, joins the part whose file already
  states the aspect the outcome judges — the entry node and cycles with edges, the artifact map with declared artifacts.
  An aspect no part yet states is the author's to place, in one part, whose row in the graph hub then widens its read
  trigger so a reader with that need descends there.

The same change also owes the pin: a newly declared behavior is a production path, and
`bzh:gating-tier-pins-production-paths` already obliges every production path onto a gating tier. This rule adds only
that the planning line below carries the pin alongside the statement's home — the claim a gating-tier test must observe
and the tier it lands at, or the existing case when one already pins it. Which new cases observe the claim is the
builder's to choose; the standard itself stays owned where it is.

**Why.** The domain hub concedes that code is current where the two disagree, so absent this rule a surface the code
grows and the model never claims trips no check and is found only by a standing sweep, a year late and without the
author's intent — the change that grew it is the one moment its author knows what it means. An operator setting a
default and a worker handed changed instructions read the same model a graph author does, so behavior either one meets
goes missing from it in exactly the same way.

**Scope.** Binds two families of surface, each surface owing its own statement.

The surfaces a graph author meets:

- A key an author writes — a node facet, a declaration field, a choice attribute the parser reads — owes the entry
  naming it and what it governs.
- A default an omitted declaration resolves to owes the statement of what omission resolves to.
- A rejection or warning an author sees at mint owes the statement that the outcome exists and what triggers it.

Execution policy an operator or a worker can observe:

- A default an operator's omitted setting resolves to owes the statement of what omission resolves to.
- A refusal of an operator's configuration, or a halt it causes, owes the statement that it exists and what triggers it.
- An admission decision — whether a runner is registered, offered work, or granted a claim, including an exception made
  for compatibility — owes the statement of who is admitted and on what terms.
- Instruction delivery — what a worker session is primed with, and how a changed or withdrawn instruction reaches it —
  owes the statement of what the worker is told.

What is owed is the consequence at the level of the model: what an operator, an author, or a worker can now expect.
`bzh:domain-no-technical-detail` still bounds the statement, so the setting's meaning lands in `domain/` while its wire
spelling and the service that enforces it do not. A parser field or an implementation branch that changes no such
expectation owes nothing, and neither does a refactor that moves behavior without changing it.

**Detect.** A `blizzard` hunk that reads a new literal key an author writes, resolves an omitted value against a
configured or constant default, or raises a parse rejection or appends a validator error or warning at mint, while the
home the Rule names states nothing of it — neither already, nor in a companion `blizzard-context` hunk of the same
change. The common tells sit under `blizzard/src/blizzard/hub/domain/` and the runner's concept packages
(`runner/lifecycle/`, `runner/leases/`, …), but the trigger is the author-facing surface wherever it is parsed or
resolved, not those trees. The question to ask of the hunk: could a graph author, reading only
`blizzard-context:/domain/` and the standards it delegates to, predict what it does?

The execution-policy signature is the same hunk on the operator's side: one that resolves an operator's omitted setting,
records a configuration error or halts a runner on one, adds or loosens a condition on registering a runner, offering it
work, or granting its claim, or changes what a spawn or a resumed session is sent — while the home states nothing of it.
The question there: could an operator configuring a host, or a worker reading what it was sent, predict the outcome from
`blizzard-context:/domain/` alone?

A second signature, once the statement itself lands: the branch, default, or warning it names carries no gating-tier
assertion that would fail were the branch deleted or the warning's trigger inverted — `bzh:mutation-review-selection`'s
own litmus, applied to this rule's obligation rather than assumed satisfied by the statement's presence.

**Do.** One planning line per surface, naming the statement, its home, and its pin — the existing case where one already
pins it, as in each line below, else the claim and tier a new case owes — so the harness hunk is planned rather than
remembered:

```text
owes: `retries:` omitted → blizzard-context:/domain/graphs/nodes.md's retries facet states the runner's own default
      applies; pinned by
      tests/unit/runner/loop/test_loop.py::test_fill_spawns_a_node_with_no_authored_retry_budget_at_the_configured_default
      and,
      for the default's own value, tests/unit/runner/test_pin_loop.py::test_default_retries_max_is_two
owes: an entry reaching no terminal → blizzard-context:/domain/graphs/edges.md's reachability warning states the
      second arm; pinned by tests/unit/hub/domain/graph/test_validation.py::test_entry_reaching_no_terminal_is_a_warning_not_an_error
owes: hub-node key `poll_jitter:` omitted → blizzard-context:/standards/hub-nodes/outcome-protocol.md, the delegate
      spoke that states the other polling defaults; nodes.md gains no hunk; pinned by a case in
      tests/unit/hub/test_command_node.py asserting the delegate default applies
owes: clearing a workspace's prompt leaves it no standing prompt → blizzard-context:/domain/execution/envelope.md's
      standing instructions; pinned by
      tests/component/runner/api/test_host_records.py::test_the_prompt_routes_write_the_workspace_record
owes: a runner registering no bindings is admitted through whichever workspace it claims with →
      blizzard-context:/domain/execution/hosts.md's bindings; pinned by
      tests/component/hub/api/test_claim_binding_recheck.py::test_a_legacy_registration_is_judged_by_its_served_declaration_alone
```

**Don't.** A `blizzard` commit that parses, stores, serves, and tests a new node key, with this message and no companion
`blizzard-context` change under `domain/graphs/`:

```text
feat(hub): accept an `on_reap:` node key

The nodes.md facet entry can follow once the runner side settles what omission means.
```

An author cannot learn the key exists, the omission already resolves to something, and absent this rule nothing at
landing time would report that either should be stated.

Nor an operator-side change with no companion `blizzard-context` change under `domain/execution/`:

```text
feat(runner): halt a runner whose host config omits `claim_backoff:`

Not graph authoring, so no domain hunk.
```

**See also.**

- `bzh:falsified-claims-grep` above — the mirror sweep, over the claims a change makes false.
- `bzh:one-prose-home` in [`../../standards/one-prose-home.md`](../../standards/one-prose-home.md) — the home table that
  assigns a domain concept its `domain/` file, and the pointer the code site keeps.
- `bzh:gating-tier-pins-production-paths` above — owns the pin standard this rule's `Do` line names a case against;
  restated nowhere here.
- `bzh:matrix-companion-changes` in [`./companion-changes.md`](./companion-changes.md) — the precedent shape for a
  companion landing across the two repos: a `blizzard` commit owing a `blizzard-context` hunk.
