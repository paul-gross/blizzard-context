# Contributing

`blizzard-context` is a conventions repo — it contains the rules, exemplars, and routing the rest of the blizzard
ecosystem reads. Changes target a convention file directly.

## Commit messages

Conventional Commits with a scope:

    <type>(<scope>): <description>

    [optional body]

    Co-Authored-By: Claude <noreply@anthropic.com>

- Types: `feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `perf`, `style`, `ai`. `docs` is the common case here.
- Scope: the subsystem the change touches (`architecture`, `standards`, `verification`, …). Use the bare repo name
  `blizzard-context` only for a change that genuinely spans the whole harness and fits no subsystem.
- Use `Closes #N` for a GitHub issue this commit finishes; the workspace-level rules are
  `workspace:/context/project/contributing.md`.
- The `/wf-commit` skill (from the `winter-workflow` extension) generates commits in this exact format — prefer it over
  hand-writing messages.

## Authoring conventions

Every rule and convention, and none of `domain/`'s model files, follows the canon slot skeleton, and every `bzh:` id the
stable-id scheme:

- Write rules in the `Rule` / `Why` / `Detect` / `Do` / `Don't` / `See also` skeleton owned by
  `winter-canon:/rule-shape.md`; keep hubs pure routers and let spokes own content
  (`winter-canon:/progressive-disclosure.md`). A `Detect` paragraph under `architecture/` cites the gate by its test
  module or method id, never by a test function name; the function names live in the code, and the reference lint fails
  one that appears there.
- Write `domain/`'s model files as plain prose describing the product model, never in the skeleton:
  `winter-canon:/harness-structure.md` leaves each domain's content to the consuming harness, and a reader of the model
  has no use for slots. `bzh:domain-no-technical-detail` in
  [domain/no-technical-detail.md](./domain/no-technical-detail.md) owns how a domain section is written; it is the
  tree's authoring convention rather than part of the model, so it is itself a rule in the skeleton.
- Give every rule its stable id, per the scheme `winter-canon:/rule-shape.md` owns — with two differences here: the
  prefix is `bzh:`, held stable because blizzard's and blizzard-mock's code cite it; and the rule's heading is the id's
  only home — this harness keeps no id registry to re-sync, so an id resolves by grepping the tree for its slug, a
  deliberate trade while the rule count stays greppable and revisited if resolution ever misses. Adding or renaming an
  id updates every citation in the same change. A ``(`bzh:<slug>`)`` on a `domain/` heading is a citation anchor — code
  and other files cite it — not a declaration that the section is a skeleton rule, and the scheme binds it as it binds a
  rule's id.
- List a known code site that violates a rule in its file's `## Known debt` section, after the rules, naming the rule's
  id and the code path — never as a slot or paragraph inside the rule: `**Known gap.**` is not a skeleton slot
  (`canon:rule-shape`). An entry states what the code does today, not the plan for changing it.
- Never name a store migration revision or its colocated test here — a fold deletes it; `bzh:no-revision-citations` in
  [standards/persistence.md](./standards/persistence.md) owns what to point at instead.
- Read `winter-canon:/principles.md` before authoring or editing any file here, and follow every principle it states —
  the canon owns that list, so this is a read-trigger rather than a copy to re-sync.
- A new rule or routing change is a harness change: run what [Pre-release expectations](#pre-release-expectations) says
  it owes before pushing.

## Pre-release expectations

Run this repo's own declared methods before pushing. [verifiability.md](./verifiability.md) owns each one's surface and
pass criteria; what belongs here is only *which* a change owes:

- `blizzard-context:registry-drift` and `blizzard-context:registry-drift-tests` — every change.
- `blizzard-context:markdown-format`, `blizzard-context:markdown-lint`, and `blizzard-context:markdown-prose-lint` —
  every change: the mechanical style gates every markdown file here is held to.
- `blizzard-context:reference-lint` and `blizzard-context:reference-lint-tests` — every change.
- `blizzard-context:lint-script-tests` — every change, as CI already runs it.
- `blizzard-context:ci-workflows` — a change to a workflow file.
- A change to a standard an exemplar instantiates owes its companion change to `blizzard/exemplars/`
  (`bzh:exemplar-conformance`), proven there by blizzard's own gates.
- `blizzard-context:manual-reference-check` — every change: the by-hand pass covering what no tool here runs.
- `blizzard-context:manual-cold-eval` — a rule addition, a trigger broadening, or a routing change (`canon:cold-eval`);
  a copyedit that changes no claim owes none.

## Delivery

- Default branch: `master`.
- How work lands here, by hand or by the fleet, is owned by `workspace:/context/project/contributing.md` §Delivery.
  `.github/workflows/pr.yml` and `push.yml` ([verifiability.md](./verifiability.md) owns what they run) are the gate a
  PR here waits on.
- See `workspace:/context/winter/worktree-ops.md` for the exact git commands per worktree.
