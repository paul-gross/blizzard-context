# Performing a `blizzard-mock:` manual method (`bzh:matrix-manual-mock-detail`)

<!-- One flat `###` section per method id — the shape this file's sibling spokes share. -->
<!-- rumdl-disable MD001 -->

Full detail for the `blizzard-mock:` manual methods named in [`../blizzard.md`](../blizzard.md)'s Manual testing table;
the `blizzard:` manual methods live in [`./manual.md`](./manual.md).

The seeded-store methods, `blizzard-mock:manual-seeded-board` and `blizzard-mock:manual-seeded-fleet`, are driven by a
human, or a `frontend-verifier` agent, in a real browser — the pass condition is a rendered view. Both start from a
freshly provisioned env with its shell vars sourced and its daemons up; for the seeded board, an env never yet seeded:

```bash
winter provision alpha
winter service up alpha --wait
source <(winter env alpha)
```

A plain shell needs that `source <(winter env <env>)` before `$BZ_HUB_RUNTIME` and `$BZ_HUB_WEB_PORT` resolve —
[`../../tooling/store-seeding.md`](../../tooling/store-seeding.md) §Running it owns why.

### `blizzard-mock:manual`

**Surface.** The winter-wired mock forge (`tool:service-up`) fronting a fixture workspace's per-env bare origins — the
daemons' own git truth, exercised out of process.

**Setup.** Mint a fixture at the path the forge reads,
`$BZ_FORGE_REPOS_DIR = ${BLIZZARD_MOCK_SCRATCH_ROOT}/${WINTER_ENV}/origins`, then bring the stack up, running from the
workspace root:

```bash
BLIZZARD_MOCK_SCRATCH_ROOT=/tmp/blizzard-mock/fixtures WINTER_ENV=alpha BLIZZARD_MOCK_WINTER_SOURCE="$PWD" sh -c 'cd alpha/blizzard-mock && uv run blizzard-mock-fixture mint --env alpha'
winter service up alpha --wait
```

The mint names its winter source explicitly — `$BLIZZARD_MOCK_WINTER_SOURCE`, set to the workspace root — because the
fixture never discovers one: without it the mint is winter-free (origins and an empty `workspace/`). Set it in the
environment, as above, rather than passing `--winter-source $PWD` inside the `cd … && …` subshell, where `$PWD` expands
after the `cd` and names the `blizzard-mock` checkout, which has no `tools/winter-cli`.

**Passes when.** `curl -fs localhost:${BZ_FORGE_PORT:-4421}/healthz` returns `ok` and
`curl -fs localhost:${BZ_FORGE_PORT:-4421}/repos/blizzard/toy-api` returns `200` with `"default_branch": "main"`.

**Teardown.** Leave services down afterwards with `winter service down alpha`, and remove the fixture with
`blizzard-mock-fixture destroy --env alpha`.

### `blizzard-mock:manual-fixture-schema`

**Surface.** The offline fixture schema CLI and its checked-in schema, without target selection or initialization.

**Setup.** From a provisioned env's `blizzard-mock` worktree, use a shell without `DATABASE_URL`, `BZ_HUB_URL`,
`BZ_HUB_RUNTIME`, `BZ_RUNNER_RUNTIME`, or `WINTER_ENV`. Do not resolve a target or start services for this method. Set
`BLIZZARD_TMPDIR` to a scratch directory.

**Steps.**

1. Run `uv run blizzard-mock-data fixture --help` and `uv run blizzard-mock-data fixture schema --help`. Confirm the
   fixture and schema commands are discoverable and neither requires a target.
2. Capture and check the schema:

   ```bash
   uv run blizzard-mock-data fixture schema > "$BLIZZARD_TMPDIR/fixture-schema.json"
   cmp "$BLIZZARD_TMPDIR/fixture-schema.json" fixtures/schema.json
   uv run python -m json.tool "$BLIZZARD_TMPDIR/fixture-schema.json" > /dev/null
   ```

**Passes when.** Every command exits successfully, the schema stdout is JSON only and matches `fixtures/schema.json`
byte for byte, and no target is selected or initialized.

### `blizzard-mock:manual-fixture-apply`

**Surface.** File-based shell fixture check and apply against a real hub and mock forge, without a runner. This is not
whole-world seeding. Secret values are write-only: existing names can be adopted, but their plaintext cannot be
compared.

**Setup.** Use the lease's private `$BLIZZARD_TMPDIR`, never a hosted hub, another env, or a host runtime. From the
feature env's `blizzard-mock` worktree, with its dependencies and sibling `blizzard` synced, set `WINTER_SOURCE` to the
workspace root containing the committed winter CLI and installed process-compose extension. The harness mints and
provisions its own workspace, initializes its hub, starts only `work/forge` and `work/hub`, waits for their health, and
publishes their ephemeral ports to `winter env work --resolve`. It tears down its own services when the subshell exits:

```bash
export WINTER_SOURCE=/absolute/path/to/workspace
cat > "$BLIZZARD_TMPDIR/fixture-apply-manual.py" <<'PY'
import os
import shutil
import subprocess
from pathlib import Path
from tests.support.fixture_apply_environment import FixtureApplyEnvironment

mock = Path.cwd()
scratch = Path(os.environ["BLIZZARD_TMPDIR"]) / "fixture-apply-manual"
with FixtureApplyEnvironment(
    scratch, Path(os.environ["WINTER_SOURCE"]),
    mock.parent / "blizzard" / ".venv" / "bin" / "blizzard-hub",
    mock / ".venv/bin/blizzard-mock-forge",
) as f:
    with (f.layout.workspace / ".winter/config.toml").open("a") as config:
        config.write('BZ_BASE_BRANCH = "main"\n')
    shutil.copy(mock / "fixtures/env/shell.yaml", scratch / "shell.yaml")
    env = {**f.env, "MOCK": str(mock), "SCRATCH": str(scratch)}
    subprocess.run(["bash", "--noprofile", "--norc"], cwd=f.layout.workspace, env=env, check=True)
PY
PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}" uv run python "$BLIZZARD_TMPDIR/fixture-apply-manual.py"
```

Inside that shell, all fixture commands must run from the scratch workspace so `winter` resolves `work`, not the feature
env. The Python script is a file rather than stdin, so the shell inherits the terminal. For a headless run, feed a
prepared command script to the same invocation with `< "$BLIZZARD_TMPDIR/commands.sh"`; the harness remains active until
that shell exits. Invoke the worktree CLI as `uv run --project "$MOCK" blizzard-mock-data`. Confirm both
`curl --noproxy '*' -fsS "$BZ_HUB_URL/api/health"` and `curl --noproxy '*' -fsS "$BZ_FORGE_URL/healthz"` succeed, the
runner runtime does not exist, and `$BZ_HUB_RUNTIME/fixtures/ledger.db` is absent.

**Steps.** Retain commands, exit codes and sanitized observations. Read `/api/me` and use its first tenant's id in
`X-Blizzard-Tenant` for independent `/api/config/export` reads. For example:

```bash
TENANT=$(curl --noproxy '*' -fsS "$BZ_HUB_URL/api/me" | python3 -c 'import json,sys; print(json.load(sys.stdin)["tenants"][0]["tenant_id"])')
curl --noproxy '*' -fsS -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/config/export?version=3"
"$MOCK/../blizzard/.venv/bin/blizzard" hub source list --hub-url "$BZ_HUB_URL" --tenant "$TENANT"
"$MOCK/../blizzard/.venv/bin/blizzard" hub source get toy-api --hub-url "$BZ_HUB_URL" --tenant "$TENANT"
"$MOCK/../blizzard/.venv/bin/blizzard" hub project get default --hub-url "$BZ_HUB_URL" --tenant "$TENANT"
```

The `get` calls apply after the first apply. Record the v3 export, the forge origins inventory under
`$BZ_FORGE_REPOS_DIR`, and ledger absence or logical contents; do not retain secret values. Use the operator CLI reads
to independently confirm source records and project links, including on the unchanged rerun.

1. Run `uv run --project "$MOCK" blizzard-mock-data fixture --help`, then
   `uv run --project "$MOCK" blizzard-mock-data fixture check "$SCRATCH/shell.yaml" --env work --report json`.
   Independently reread all three state surfaces and confirm check changed none.
2. Run `uv run --project "$MOCK" blizzard-mock-data fixture apply "$SCRATCH/shell.yaml" --env work`. Read the state
   surfaces again, then repeat apply and confirm no writes or state changes.
3. Change a declared work source `locator` in the scratch copy only. Run check and apply, using text and JSON reports;
   each exits 3 and identifies `locator` as unreconciled. Independently confirm the held source was not changed.
4. Restore the scratch copy from `"$MOCK/fixtures/env/shell.yaml"`. Apply it with `--prefix p1-`, then `--prefix p2-`,
   both with `--env work`. Inspect the forge origins and hub export to confirm distinct prefixed repositories and links.
   Confirm the runner runtime is still absent.

**Passes when.** All checks above hold, first apply creates or adopts the declared shell, the second is unchanged, and
the differing source remains untouched. Report any refusal or skipped observation rather than treating it as a pass.

**Teardown.** Exit the subshell to stop only the harness-owned services. Remove only
`"$BLIZZARD_TMPDIR/fixture-apply-manual"` and the setup script after retaining sanitized evidence.

### `blizzard-mock:manual-seeded-board`

**Surface.** `blizzard-mock-data scenario board` (`tool:mock-data`, owned by
[`../../tooling/store-seeding.md`](../../tooling/store-seeding.md)) — a fresh env's hub serving a fully populated board
from data written straight into its store, with no work source ever configured and the hub daemon never restarted
between seed and view. `blizzard:service-test`'s `test_mock_data_seeding_service.py` already proves the claim's
machine-checkable halves — seeder per-chunk status agrees with the hub's own `derive_chunk_status`, and the hub reads
the seeded rows with no restart — leaving this method only the human-eye half: whether the board renders the seeded
facts correctly.

**Setup.** Before seeding, confirm the env's hub holds zero work source records — `blizzard hub source list` shows only
the built-in `hub` source — and that no forge fixture has been minted for the env: `blizzard-mock-fixture` was never run
against it, so `tool:mock-fleet`'s forge is up but fronts no origins. Confirm too that the tenant holds only its
`default` project — `blizzard hub project list` shows it alone: the seeder stamps every row whose table requires a
project with the tenant's only project, so every seeded chunk belongs to `default`, and it refuses a tenant holding
several, listing them, rather than guess among them.

**Steps.**

1. Seed straight into the running env's own hub store:

   ```bash
   cd alpha/blizzard-mock && uv run blizzard-mock-data scenario board --chunks 9 --stress --dir "$BZ_HUB_RUNTIME"
   ```

   `--chunks 9` rather than the `--chunks 6` default is deliberate: fewer than nine covers only a prefix of
   `blizzard-mock/src/blizzard_mock/mock_data/domain/hub/scenario_seed.py`'s `STATUS_ORDER`, and the render check needs
   every derived status actually seeded.

2. Without restarting the hub, open the board at `http://localhost:${BZ_HUB_WEB_PORT}/` and confirm the seeded chunk
   cards render across all nine derived statuses.

3. Confirm the cost column shows the cost-partial chunk `scenario board` always seeds — a `NULL cost_usd` usage fact —
   as partial rather than as `$0.00`.

4. Open the Events tab and confirm the seeded mixed-severity rows render.

5. Open the `ready` chunk's chunk page, census index 0, at `http://localhost:${BZ_HUB_WEB_PORT}/board/chunk/<chunk-id>`
   and confirm its Artifacts tab shows the seeded artifact; do the same for the `waiting_on_human` chunk, census index
   3, confirming the spread reaches more than one chunk. The Artifacts and Node history tabs live on the chunk page, not
   the board's desktop dock — the dock renders one flat Artifacts section and a non-activatable timeline with no
   per-step panel, while the chunk page is the mobile drill-down whose URL resolves from any viewport.

6. Open the `done` chunk's chunk page, census index 4, and confirm its Artifacts tab shows both seeded artifacts, its
   Node history tab shows two node-steps, and picking each step in turn shows that step's own artifact —
   `build.build-log.1` under the `build` step, `deliver.release-commit.1` under the `deliver` step — in the per-step
   Artifacts panel beside the timeline.

7. Open the multi-question `--stress` chunk's detail dock and confirm its two extra independent question trails render
   in the dock's trail.

**Passes when.** Every rendered check holds against the same hub process `service up` started, with no restart, reset,
or re-init between the seed command and the view.

### `blizzard-mock:manual-seeded-fleet`

**Surface.** `blizzard-mock-data scenario fleet` (`tool:mock-data`, owned by
[`../../tooling/store-seeding.md`](../../tooling/store-seeding.md) §Seeding both stores together) — a fresh env's runner
panel rendering the leases, asks, escalations, takeovers, environments, and facts written straight into the runner
store, coherent with a hub board seeded in the same invocation, the runner daemon already up. No automated tier covers
this claim: `blizzard:service-test`'s `test_mock_data_seeding_service.py` exercises only unpinned `scenario board`,
never `scenario fleet`'s pinned mode — the path where seeder belief and hub derivation can part ways — and the mock's
own composer tests restate the seeder's belief rather than check it against a live hub; this rendered check is the
claim's sole check against reality. And there is no never-restarted variant: `blizzard runner host` is the only serve
mode — reconciliation loop and local API are one process — so the daemon reconciles against exactly this seed every
tick.

**Setup.** Only the provisioned, daemons-up env of the shared preamble. The seed stamps both halves with the tenant's
only project, as `blizzard-mock:manual-seeded-board`'s Setup describes: every seeded chunk belongs to it, and the seeded
runner's registration declares it, so the runner serves the chunks the board shows.

**Steps.**

1. From `alpha/blizzard-mock`, reset both stores, then restart the runner so it joins the reset hub:

   ```bash
   uv run blizzard-mock-data reset --store hub --dir "$BZ_HUB_RUNTIME"
   uv run blizzard-mock-data reset --store runner --dir "$BZ_RUNNER_RUNTIME"
   winter service restart alpha/runner
   ```

   Wait for one `tick end` in the runner's log, then seed one coherent fleet:

   ```bash
   uv run blizzard-mock-data scenario fleet --chunks 6 --seed 1 --hub-dir "$BZ_HUB_RUNTIME" --runner-dir "$BZ_RUNNER_RUNTIME"
   ```

   Seed only after the restarted runner has re-joined the reset hub —
   [`../../tooling/store-seeding.md`](../../tooling/store-seeding.md) §Seeding both stores together owns why.

2. Open the board at `http://localhost:${BZ_HUB_WEB_PORT}/`, confirm the six seeded chunks render with their statuses,
   and note the census.

3. On the runner panel's host page at `http://localhost:${BZ_RUNNER_WEB_PORT}/host`, the environments grouped by
   workspace show the two held bindings, each naming its runner and project, beside the env's own unheld workspace
   environment. On the panel's board at `/board`, filtered to the runner with the Runner filter, both mirrored chunks
   show as `WAITING · ASK` and `HUMAN IN SESSION`, the one parked lease's worker reads `PARKED` — the closed, escalated
   lease is deliberately absent — and the rail's open-asks panel shows the open ask with its question text.

4. Select the `HUMAN IN SESSION` chunk and confirm the detail pane renders the mirrored escalation — the closed lease
   and its session id, then an ESCALATED — RESUME SESSION block whose resume command is built from the escalation's own
   lease session id and the chunk's bound workdir. The mirrored takeover has no rendering of its own in the detail pane;
   its only rendered trace is the `HUMAN IN SESSION` header label, because the derived status folds an open takeover
   ahead of the escalation.

5. Open the EVENTS tab and confirm its LOCAL FACT LOG shows the two seeded facts, `question.asked` and
   `escalation.recorded`, each against its mirrored chunk and ticked as acked.

6. The seeded runner-store `usage_facts` and `transcript_segments` rows have no panel surface —
   `/runners/<id>/api/dashboard` carries neither, and the per-lease transcript route never reads `transcript_segments` —
   so check those two tables in the store instead, expecting the same two mirrored chunk ids from both:

   ```bash
   sqlite3 "$BZ_RUNNER_RUNTIME/data/host.db" 'select chunk_id from usage_facts; select chunk_id from transcript_segments;'
   ```

7. Wait at least one tick after the seed — watching the runner's log for `tick end` — then re-check every panel, now
   including the HUB panel: `link` `CONNECTED` and `loop` `PAUSED`, the seeded local brake.

8. Expect the LOCAL FACT LOG to hold more than the two seeded facts: the reset emptied `external_usage_samples`, so on
   the restarted host's first tick the cadence anchor `max(sampled_at)` was `None` and the interval gate did not apply —
   the host's usage sampling pass ran unconditionally, landing an `external_subscription_usage.sampled` fact only if a
   readable access token let it return a snapshot. The two seeded facts must still be there and still ticked.

9. Re-open the board and confirm every chunk's status and the overall census are unchanged.

Do not clear the local pause from the panel: one click unbrakes FILL, which claims the board's `ready` chunk and spawns
real workers.

**Passes when.** Every checked panel renders populated, every seeded row still renders unchanged after the first tick
apart from the fact log's daemon-appended rows, and the board's statuses and census are unchanged.
