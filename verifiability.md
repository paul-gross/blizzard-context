# Verifiability matrix — blizzard-context

This file inventories the verification methods a change to blizzard-context's own conventions, routing, or prose is
verified by. This document's shape conforms to `winter-canon:/verifiability-matrix.md` (`canon:verifiability-matrix`).

## Commands

Every command method below runs from the repo root.

| Method                                  | Command                                                                                                  |
| --------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| `blizzard-context:markdown-format`      | `dprint check`                                                                                           |
| `blizzard-context:markdown-lint`        | `rumdl check .`                                                                                          |
| `blizzard-context:markdown-prose-lint`  | `mise x vale@3.22.0 -- vale --output=line .`                                                             |
| `blizzard-context:registry-drift`       | `python3 scripts/check-registry-drift.py --blizzard ../blizzard --blizzard-mock ../blizzard-mock --gate` |
| `blizzard-context:registry-drift-tests` | `python3 tests/test_check_registry_drift.py`                                                             |
| `blizzard-context:lint-script-tests`    | `python3 tests/test_lint_markdown_style.py`                                                              |
| `blizzard-context:reference-lint`       | `WINTER_WORKSPACE_DIR=<workspace-root> python3 scripts/lint-references.py --gate .`                      |
| `blizzard-context:reference-lint-tests` | `python3 tests/test_lint_references.py`                                                                  |
| `blizzard-context:ci-workflows`         | `mise x actionlint@1.7.12 -- actionlint`                                                                 |

`blizzard-context:markdown-format` is the format gate `dprint.json` declares; `dprint fmt` writes the fix, and both
forms need the `dprint` binary on `PATH`. `blizzard-context:markdown-lint` is the structural markdown lint `.rumdl.toml`
declares; `rumdl check . --fix` applies the autofixable subset, and both need the `rumdl` binary on `PATH`.
`blizzard-context:markdown-prose-lint` checks process references (errors) and narrow change-history phrases (warnings)
through `.vale.ini` and `styles/Blizzard/`; it needs the `vale` binary on `PATH` (`mise use -g vale`). A document whose
subject is the reference notation itself (`canon:no-process-refs`'s Exception) exempts a site with Vale's own inline
marker, `<!-- vale Blizzard.ProcessReference = NO -->` before the exhibited example and `= YES` after it, rather than a
repo-wide `TokenIgnores` entry.

`.github/workflows/{pr,push}.yml` run `blizzard-context:markdown-format`, `:markdown-lint`, `:markdown-prose-lint`,
`:registry-drift-tests`, `:lint-script-tests`, `:reference-lint`, and `:reference-lint-tests` as the
`gate / dprint + rumdl + vale`, `gate / registry-drift + lint-markdown-style script tests`, and `gate / reference lint`
checks, each tool pinned to an exact version inline in the workflow rather than declared in a `mise.toml`
(`blizzard-context:ci-workflows` below states why this repo carries none). They also run `blizzard:restatement-sweep`,
over sibling checkouts of `blizzard` and `blizzard-mock`, as the `gate / restatement sweep (blizzard:restatement-sweep)`
check. Passing `--gate` to the registry-drift check refuses a green on any skipped check, not only on a `fail`.
`blizzard-context:registry-drift` is local-only and **deliberately excluded from the PR gate**: neither sibling repo's
gate runs it, so drift that merges there would redden a later, unrelated PR here. Running it needs the sibling
`blizzard` checkout with its `.venv` and the sibling `blizzard-mock` checkout, which a feature env supplies.
`blizzard-context:registry-drift-tests` exercises every check against stdlib-only fixtures and needs no blizzard
checkout, so it runs in CI even though `registry-drift` itself does not.

`blizzard-context:lint-script-tests` exercises the `winter lint` check this extension contributes
(`scripts/lint-markdown-style.py`, wired through `winter-ext.toml`'s `lint` field) against stubbed binaries, so none of
the three tools need be installed.

`blizzard-context:reference-lint` is the reference-integrity lint (`scripts/lint-references.py`, wired through
`winter-ext.toml`'s `lint` field beside the style gate). It checks five things over every Markdown file outside fenced
code: each `bzh:` citation resolves to exactly one defining heading (`bzh-id-integrity`); each relative link,
`#fragment`, and `§Heading` after a link or path-notation path reaches an existing path and a whole heading
(`reference-links`); each leaf is linked from its nearest hub (`hub-routing`); each `<module>:/path` notation reaches an
existing file (`path-notation-targets`); no `Detect` paragraph under `architecture/` names a test function
(`detect-cites-modules`). `--gate` exits 1 on any `fail`; without it the script always exits 0, per the lint contract.
The command sets `WINTER_WORKSPACE_DIR` to the workspace root — the directory holding `.winter/`, two levels above a
feature env's worktree of this repo — so `workspace:` and installed-extension paths are resolved and a dangling one is a
`fail`. Without the variable each such module is one `warn`, never a `fail`, and the command exits 0 without checking
them: that weaker mode is the one the CI runner is in, having no workspace, and never the one a local run uses.
`blizzard-context:reference-lint-tests` exercises each check against fixture repos through the `winter lint` env
contract, one seeded violation per check, and needs nothing installed.

`blizzard-context:ci-workflows` is this repo's own workflow-lint method: `actionlint`, run from the repo root, scans
`.github/workflows/` by default. It is local-only — [CONTRIBUTING.md](./CONTRIBUTING.md) §Pre-release expectations owns
when it is owed; it is not wired into `gate.yml` itself, so its pin lives only in the Commands table row above, not in
any workflow file. This repo carries no `mise.toml`: it installs into a workspace as `.winter/ext/context/`, where a
mise config would trip the workspace's per-worktree trust prompts, so `dprint`, `rumdl`, and `vale` — the tools
`gate.yml` actually runs — are each installed and pinned inline in the workflow (`mise x <tool>@<version> --`) rather
than declared as `[tools]`.

**Required checks on `master`.** The `pr.yml`/`push.yml` checks below are the set an operator applies and verifies via
`blizzard:manual-branch-protection`. This repo's `pr.yml` has no `hotfix/` lane: every check is cheap, so a `hotfix/`
pull request runs them all. The protection binds admins and requires a pull request, with no approving review:

```bash
gh api -X PUT repos/paul-gross/blizzard-context/branches/master/protection --input - <<'EOF'
{
  "required_status_checks": {
    "strict": false,
    "checks": [
      {"context": "gate / dprint + rumdl + vale"},
      {"context": "gate / registry-drift + lint-markdown-style script tests"},
      {"context": "gate / reference lint"},
      {"context": "gate / restatement sweep (blizzard:restatement-sweep)"}
    ]
  },
  "enforce_admins": true,
  "required_pull_request_reviews": {"required_approving_review_count": 0},
  "restrictions": null
}
EOF
```

## Manual testing

### `blizzard-context:manual-reference-check`

A by-hand reference pass over the changed files, covering what `blizzard-context:reference-lint` does not reach: every
code pointer in `bzh:one-prose-home`'s Pointer forms, including a `§` after a code path, a rule id, or a bare file name;
every inbound public URL naming a file here; every registry count or enumeration the changed files state; and the
precision of each hub row's trigger. The inbound URLs are on that list because a published surface points at this repo
by URL, so renaming a heading here breaks a document this repo cannot see.

It passes when each code pointer resolves to a file with the claimed shape and anchor, each new or moved leaf's hub row
names a trigger that routes to it and every repointed or deleted row lands in the same change
(`winter-canon:/progressive-disclosure.md`, `canon:index-scrutiny`), and each stated registry count or enumeration is
either reached by check F or dispositioned by hand against its named owner.

**Gap.** Check F's residual classes, enumerated by `scripts/check-registry-drift.py`'s own Declared limitations block,
reach into the `blizzard/` and `blizzard-mock/` trees no method covers and this by-hand pass does not open.

**Gap.** No check reaching into the sibling trees has a trigger where its sites live — check F's census declares sites
in `blizzard/` and `blizzard-mock/`, and check C2's spec roster is bidirectional against `blizzard/`, so a spec added
there owes an edit here, and check I holds `domain/humans/escalation.md`'s cause table against blizzard's
`EscalationCause`, so a cause added there owes an edit here too. Neither sibling repo runs the check, so those sites are
swept only when blizzard-context itself changes.

### `blizzard-context:manual-cold-eval`

The cold-spawn behavioral eval `canon:cold-eval` describes; [CONTRIBUTING.md](./CONTRIBUTING.md) §Pre-release
expectations owns which changes owe it.

Set the eval up by giving a fresh subagent only the cue and the production discovery chain. It declares each behavioral
expectation as a scenario, spawns, and records `reached` and `behaved` per scenario; it passes when every expectation is
both. An agent whose session cannot spawn cold subagents hands this method up rather than running it.

## Tools

### `tool:eval-fixture`

Create a scratch directory under the session scratchpad and write into it fresh fixture prose exhibiting the
anti-pattern under test — never a copy of a convention's own examples.
