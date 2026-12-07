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

**Surface.** The winter-wired mock forge (`tool:service-up`) and a separate forge with durable metadata, both fronting
fixture origins and exercised over HTTP and real git.

**Setup.** From the workspace root, provision the assigned environment. The winter-wired smoke needs the fixture at the
path its forge reads. Mint it only if absent; do not reset an existing fixture. Replace `bz3` with the assigned
environment throughout this method if it differs.

```bash
WINTER_WORKSPACE="$PWD"
winter provision bz3
source <(winter env bz3)
if [ ! -e "$BZ_FORGE_REPOS_DIR" ]; then
  (cd bz3/blizzard-mock && BLIZZARD_MOCK_WINTER_SOURCE="$WINTER_WORKSPACE" \
    uv run blizzard-mock-fixture mint --env bz3)
fi
winter service up bz3 --wait
curl -fsS "http://localhost:$BZ_FORGE_PORT/healthz"
curl -fsS "http://localhost:$BZ_FORGE_PORT/repos/blizzard/toy-api" \
  | python3 -c 'import json,sys; assert json.load(sys.stdin)["default_branch"] == "main"'
```

The mint needs the workspace root explicitly: without a winter source it mints origins and an empty workspace. Leave any
pre-existing fixture intact.

**Restart exercise.** From `bz3/blizzard-mock`, set `BLIZZARD_TMPDIR` to the lease's scratch directory. The following
creates a new, winter-free fixture beneath it, launches only its own forge, and records the HTTP and git checks. It
requires a free scratch path, and never sets `BZ_FORGE_RUNTIME` in the feature environment or its hub:

```bash
cd bz3/blizzard-mock
: "${BLIZZARD_TMPDIR:?set BLIZZARD_TMPDIR to the lease scratch directory}"
export PROOF_ROOT
PROOF_ROOT="$(mktemp -d "$BLIZZARD_TMPDIR/forge-proof.XXXXXXXX")"
env -u BLIZZARD_MOCK_WINTER_SOURCE uv run blizzard-mock-fixture mint \
  --env bz3 --scratch-root "$PROOF_ROOT/fixtures"
uv run python - <<'PY'
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import httpx2
import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

root = Path(os.environ["PROOF_ROOT"])
origins = root / "fixtures/bz3/origins"
bare = origins / "toy-api.git"
env = {**os.environ, "BZ_FORGE_RUNTIME": str(root / "forge-runtime"),
       "BZ_FORGE_REPOS_DIR": str(origins)}
repo = "/".join(("blizzard", "toy-api"))
base = f"/repos/{repo}"
at = "2026-01-01T00:00:00Z"
process = None
url = ""
log = (root / "forge.log").open("ab")

def start(name):
    global process, url
    listening = root / name
    process = subprocess.Popen(
        [str(Path(sys.executable).with_name("blizzard-mock-forge")), "--host", "127.0.0.1",
         "--port", "0", "--listening-file", str(listening)],
        env=env, stdout=log, stderr=log,
    )
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"forge exited {process.returncode}; see {root / 'forge.log'}")
        if listening.exists():
            url = listening.read_text().strip()
            try:
                if httpx2.get(url + "/healthz", timeout=1).is_success:
                    print("started", process.pid, url, flush=True)
                    return
            except httpx2.TransportError:
                pass
        time.sleep(0.1)
    raise RuntimeError(f"forge did not become healthy; see {root / 'forge.log'}")

def request(method, path, body=None, status=200, headers=None):
    response = httpx2.request(method, url + path, json=body, headers=headers, timeout=15)
    assert response.status_code == status, (method, path, response.status_code, response.text)
    return response

def get(path, **kwargs):
    return request("GET", path, **kwargs).json()

def post(path, body=None, **kwargs):
    return request("POST", path, body, **kwargs)

def git(*args):
    return subprocess.check_output(["git", "--git-dir", str(bare), *args], text=True).strip()

def stop():
    global process
    process.kill()
    code = process.wait(timeout=10)
    print("killed", process.pid, "exit", code, flush=True)
    assert code < 0
    process = None

def pull(key, branch, state):
    return {"op": "pull", "key": key, "repo": repo, "branch": branch, "base": "main",
            "title": key, "body": "", "author": "alice", "at": at, "state": state,
            "commits": [{"message": key, "author": "alice", "at": at,
                         "files": {key + ".txt": key}}]}

issue = {"op": "issue", "key": "issue", "repo": repo, "title": "Persistent issue",
         "body": "Details", "labels": ["ready"], "author": "alice", "at": at, "state": "open"}
merged = pull("merged", "proof-merged", "merged")
opened = pull("open", "proof-open", "open")

try:
    start("listening-1")
    seeded = post("/_seed/batch", {"items": [
        {"op": "label", "repo": repo, "name": "ready", "color": "abcdef"},
        issue, {"op": "comment", "issue_key": "issue", "author": "alice", "at": at, "body": "Seeded"},
        merged, opened,
    ]}).json()["results"]
    numbers = {item["key"]: item["number"] for item in seeded if "number" in item}
    print("seed results", json.dumps(seeded), flush=True)
    n, m, p = numbers["issue"], numbers["merged"], numbers["open"]
    post(f"{base}/issues/{n}/comments", {"body": "Ordinary comment"}, status=201)
    post("/_levers/checks_pending", {"repo": repo, "number": p})
    post("/_levers/ref_checks", {"repo": repo, "ref": "main",
         "checks": [{"name": "persisted-check", "status": "success"}]})
    post("/_levers/ref_statuses", {"repo": repo, "ref": "main", "statuses": [
        {"context": "ci", "state": "success"}, {"context": "lint", "state": "pending"}]})
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = key.public_key().public_bytes(serialization.Encoding.PEM,
                                           serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    post("/_levers/register_app", {"app_id": 4242, "public_key": public})
    post("/_levers/register_installation", {"app_id": 4242, "installation_id": 77,
         "repositories": [repo], "permissions": {"metadata": "read", "contents": "read"}})
    now = int(time.time())
    app_token = jwt.encode({"iss": "4242", "iat": now - 30, "exp": now + 540}, key, algorithm="RS256")
    app_headers = {"Authorization": f"Bearer {app_token}"}
    installation = get("/app/installations/77", headers=app_headers)
    token = post("/app/installations/77/access_tokens", {}, status=201, headers=app_headers).json()["token"]
    post("/_levers/strict_tokens", {})
    token_headers = {"Authorization": f"Bearer {token}"}
    request("GET", base, headers=token_headers)
    # Use an authenticated token with all route permissions for the comparison reads.
    post("/_levers/register_token", {"token": "proof", "token_kind": "classic", "scopes": []})
    headers = {"Authorization": "token proof"}
    def world():
        issue_view = get(f"{base}/issues/{n}", headers=headers)
        comments = get(f"{base}/issues/{n}/comments", headers=headers)
        open_view = get(f"{base}/pulls/{p}", headers=headers)
        merged_view = get(f"{base}/pulls/{m}", headers=headers)
        checks = get(f"{base}/commits/{open_view['head']['sha']}/check-runs", headers=headers)
        named = get(f"{base}/commits/main/check-runs", headers=headers)
        statuses = get(f"{base}/commits/main/statuses", headers=headers)
        return {
            "issue": {k: issue_view[k] for k in ("number", "title", "body", "state")},
            "labels": [x["name"] for x in issue_view["labels"]],
            "comments": [(x["id"], x["body"]) for x in comments],
            "open": {k: open_view[k] for k in ("number", "title", "state", "merged", "mergeable_state")},
            "open_head": open_view["head"]["sha"],
            "merged": {k: merged_view[k] for k in ("number", "title", "state", "merged")},
            "merged_head": merged_view["head"]["sha"],
            "checks": [(x["name"], x["status"], x["conclusion"]) for x in checks["check_runs"]],
            "named": [(x["id"], x["name"], x["status"]) for x in named["check_runs"]],
            "statuses": [(x["id"], x["context"], x["state"]) for x in statuses],
        }
    before = world()
    assert before["labels"] == ["ready"] and len(before["comments"]) == 2
    assert before["open"]["mergeable_state"] == "blocked" and before["merged"]["merged"]
    assert any(x[1] == "in_progress" for x in before["checks"])
    assert any(x[1] == "persisted-check" for x in before["named"])
    assert len(before["statuses"]) == 2
    assert git("rev-parse", "refs/heads/proof-open") == before["open_head"]
    assert git("rev-parse", "refs/heads/proof-merged") == before["merged_head"]
    subprocess.run(["git", "--git-dir", str(bare), "merge-base", "--is-ancestor",
                    before["merged_head"], "refs/heads/main"], check=True)
    refs = git("show-ref")
    history = git("log", "--all", "--format=%H %P")
    reconciliation = post("/_seed/batch", {"items": [issue, merged, opened], "check": True}).json()
    assert all(not r["created"] for r in reconciliation["results"])
    remaining = int(request("GET", base, headers=headers).headers["x-ratelimit-remaining"])
    assert get("/_journal")["entries"]
    print("before", json.dumps(before), "rate remaining", remaining, flush=True)
    stop()

    start("listening-2")
    assert get("/_journal")["entries"] == []
    fresh = int(request("GET", base, headers=headers).headers["x-ratelimit-remaining"])
    assert fresh > remaining
    assert get("/app/installations/77", headers=app_headers) == installation
    request("GET", base, headers=token_headers)
    after = world()
    assert after == before, (before, after)
    assert post("/_seed/batch", {"items": [issue, merged, opened], "check": True}).json() == reconciliation
    next_issue = post(f"{base}/issues", {"title": "Next"}, status=201, headers=headers).json()
    assert next_issue["number"] == max(n, m, p) + 1
    print("after", json.dumps(after), "fresh rate remaining", fresh,
          "next issue", next_issue["number"], flush=True)

    post("/_seed/reset", status=204)
    assert git("show-ref") == refs and git("log", "--all", "--format=%H %P") == history
    stop()
    start("listening-3")
    assert get("/_journal")["entries"] == []
    assert get(f"{base}/issues?state=all") == []
    assert get(f"{base}/pulls?state=all") == []
    assert get(f"{base}/labels") == []
    assert get(f"{base}/commits/main/statuses") == []
    assert all(x["name"] != "persisted-check" for x in
               get(f"{base}/commits/main/check-runs")["check_runs"])
    assert get("/_levers")["active"] == []
    request("GET", "/app/installations/77", status=401, headers=app_headers)
    post("/_levers/strict_tokens", {})
    request("GET", base, status=401, headers=token_headers)
    request("DELETE", "/_levers/strict_tokens")
    preview = post("/_seed/batch", {"items": [
        {"op": "label", "repo": repo, "name": "ready", "color": "abcdef"}, issue],
        "check": True}).json()
    assert all(result["created"] for result in preview["results"])
    assert post(f"{base}/issues", {"title": "After reset"}, status=201).json()["number"] == 1
    assert git("show-ref") == refs and git("log", "--all", "--format=%H %P") == history
    print("reset: durable state and seed binding absent, numbering reset, git unchanged", flush=True)
finally:
    if process is not None and process.poll() is None:
        process.terminate()
        process.wait(timeout=10)
    log.close()
PY
```

**Passes when.** Both health checks and the winter-wired repository check succeed, and the script exits zero after
printing the seed and world comparisons, both abrupt exits and fresh URLs, fresh accounting, and the reset result. The
script excludes port-derived response URLs from its comparisons.

**Teardown.** The script stops its own forge even on an assertion failure. After saving the output and, if needed,
`$PROOF_ROOT/forge.log` as evidence, remove only that scratch path with `rm -rf -- "$PROOF_ROOT"`. Run
`winter service down bz3` only if this exercise started the services. Destroy the winter-wired fixture only if this
exercise minted it, with `(cd "$WINTER_WORKSPACE/bz3/blizzard-mock" && uv run blizzard-mock-fixture destroy --env bz3)`;
do not destroy a fixture that existed before the exercise.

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

**Surface.** File-based shell, runners, backlog, graph, gardening and activity fixture check and apply against a real
hub and mock forge, without a runner daemon but for step 12, whose `runner: self` needs one. This is not whole-world
seeding. Secret values are write-only: existing names can be adopted, but their plaintext cannot be compared.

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
5. With the scratch copy restored, run `fixture check "$SCRATCH/shell.yaml" --env work --tenant fresh --report json`. It
   exits 0 and counts one prospective `tenant`, and `curl --noproxy '*' -fsS "$BZ_HUB_URL/api/admin/tenants"` lists no
   `fresh`. Run `fixture apply` with the same arguments, read `fresh`'s id from that listing, and confirm its export
   holds the shell; the operator CLI reads `default`'s links under `--tenant <fresh id>`. Rerun the apply: it exits 0
   with nothing created, and the listing still holds exactly one `fresh`. Then apply without `--tenant`: the first
   tenant reports unchanged, with no `409`.
6. Create a separate shell fixture in the scratch directory with a person and an invitation:

   ```bash
   cat > "$SCRATCH/people.yaml" <<'YAML'
   fixture: 1
   kind: shell
   name: people-proof
   people:
     - {key: dana, username: fixture-dana, display_name: Dana, email: fixture-dana@example.test, role: contributor}
   invitations:
     - {key: invite, email: fixture-invite@example.test, role: guest, at: now}
   YAML
   uv run --project "$MOCK" blizzard-mock-data fixture check "$SCRATCH/people.yaml" --env work --report json
   uv run --project "$MOCK" blizzard-mock-data fixture apply "$SCRATCH/people.yaml" --env work --report json
   curl --noproxy '*' -fsS -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/members"
   curl --noproxy '*' -fsS -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/invitations"
   ```

   Check that the member has the declared role and the invitation has the declared email and role. Record the ledger and
   relevant store rows, then apply again and confirm both are unchanged. Change the person's role in the scratch fixture
   and confirm check and apply report it unreconciled without changing the held role. Restore it, then declare another
   username with the same email; confirm refusal before writes names both usernames.
7. With step 6's person `dana` applied, create a backlog fixture in the scratch directory:

   ```bash
   cat > "$SCRATCH/backlog.yaml" <<'YAML'
   fixture: 1
   kind: backlog
   name: backlog-proof
   labels:
     - {repo: toy-api, names: [bug, triage]}
   issues:
     - key: checkout-500
       repo: toy-api
       title: Checkout returns 500
       body: Checkout fails for a signed-in buyer.
       author: dana
       labels: [bug]
       comments: {generate: {comments: 3, authors: [dana]}}
     - key: not-planned
       repo: toy-api
       title: Not planned work
       body: Closed without a fix.
       author: dana
       state: closed
       state_reason: not_planned
   hub_items:
     - {key: intake, source: hub, project: default, title: Intake item, body: Filed from the fixture.}
   YAML
   ```

   1. `fixture check "$SCRATCH/backlog.yaml" --env work --report json` exits 0 and counts `label`, `issue` and
      `hub_item` as created; the forge's `GET /repos/blizzard/toy-api/issues` and the ledger are unchanged.
   2. `fixture apply` exits 0. Read back `/repos/blizzard/toy-api/labels`, `/issues` and `/issues/{n}/comments` (3, in
      order). `POST /api/chunks {"tokens": ["toy-api#<n>"]}` with the tenant header, then
      `GET /api/chunks/{chunk_id}/work-items` shows the issue's title, body and three comments.
      `GET /api/work-sources/hub/items` with the tenant header lists `intake`'s title once. Rerun apply: exit 0, nothing
      created, no new forge issue or hub item.
   3. Apply with `--prefix p1-`, then `--prefix p2-`: two more copies of each issue with distinct numbers; rerun each,
      and nothing is created.
   4. Change `checkout-500`'s title in the scratch copy: check and apply exit 3 naming `title`, and the forge title is
      unchanged. Restore it.
   5. Add label `wontfix` to an issue without declaring it: check and apply exit 2 naming the file and line, and the
      forge and ledger are unchanged.

8. Exercise graphs and gardening together using scratch files, with the headless command-script variant if preferred.
   Build the documents from `"$MOCK/fixtures/starter/graphs.yaml"` and `gardening.yaml`, using their shapes and
   `"$MOCK/fixtures/schema.json"` as references:

   - A shell file declares a new person and a project; use distinct names from the earlier steps.
   - A graphs file declares the human-gated `review-gated` definition and the packaged `garden-routine` reference.
   - A gardening file declares a scope, a routine referencing `review-gated` in the same apply, a cadence and four
     proposals: open, passed, accepted-minted and accepted-declined. Each closure refers to the declared person. Add a
     routine referencing the held packaged graph, which is not declared as a custom graph.
   - Set the cadence schedule outside the proof window, so a hub sweep cannot mint unrelated work during comparisons.

   A fresh isolated hub may have no packaged graphs. Sync them for this tenant before capturing the baseline, and
   confirm the graph inventory includes `garden-routine`:

   ```bash
   curl --noproxy '*' -fsS -X POST -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/graphs/sync"
   curl --noproxy '*' -fsS -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/graphs"
   ```

   Capture graph inventory, v3 export and ledger absence or logical contents before check. The new project is absent
   from the export, and its proposal inventory returns 404; confirm both remain so after check. After apply creates the
   project, read its proposal inventory. Use explicit tenant headers for independent reads; obtain graph and proposal
   IDs from their inventories and the person's user ID from `/api/members`. Detail reads apply after creation:

   ```bash
   curl --noproxy '*' -fsS -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/graphs"
   curl --noproxy '*' -fsS -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/graphs/$GRAPH_ID"
   curl --noproxy '*' -fsS -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/config/export?version=3"
   # Before apply, expect 404; repeat after check.
   curl --noproxy '*' -sS -o /dev/null -w '%{http_code}\n' -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/projects/$PROJECT/garden-proposals"
   # After apply:
   curl --noproxy '*' -fsS -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/projects/$PROJECT/garden-proposals"
   curl --noproxy '*' -fsS -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/garden-proposals/$PROPOSAL_ID"
   ```

   Save these as `"$SCRATCH/graph-shell.yaml"`, `"$SCRATCH/graphs.yaml"` and `"$SCRATCH/gardening.yaml"`. Run:

   ```bash
   uv run --project "$MOCK" blizzard-mock-data fixture check \
     "$SCRATCH/graph-shell.yaml" "$SCRATCH/graphs.yaml" "$SCRATCH/gardening.yaml" --env work --report json
   ```

   Independently reread the surfaces and confirm no change. Apply the same files twice. Read inventory and detail after
   each apply: confirm one effective graph version, the garden relationships and routine-project attribution, all four
   proposal states, and each closure's `closed_by` matching the person's user ID. The second apply and ledger must be
   unchanged.

   Change the graph definition and one proposal closure in scratch copies. Run check and apply with text and JSON
   reports; each exits 3 and identifies `definition_yaml` and `closure`. Confirm held records and graph version count
   are unchanged, then restore the inputs. Apply the files with `--prefix p1-`, then `--prefix p2-`; independently read
   exports and proposal APIs for both projects. Confirm distinct scopes, routines, cadences and proposals, unchanged
   packaged graph IDs, and that the reference to the held packaged graph remains unprefixed.

   Finally, run the live hub invariant check with ambient runner target variables unset:

   ```bash
   env -u BZ_RUNNER_DIR -u BZ_RUNNER_URL -u BZ_RUNNER_RUNTIME \
     "$MOCK/../blizzard/.venv/bin/blizzard" dev check-invariants --hub-url "$BZ_HUB_URL"
   ```

   It exits 0; do not combine this client mode with offline `--hub-dir`.

9. Write a scratch runners fixture beside the step 6 shell, whose person `dana` it names:

   ```bash
   cat > "$SCRATCH/runners.yaml" <<'YAML'
   fixture: 1
   kind: runners
   name: runners-proof
   hosts:
     - key: rack-a
       name: rack-a
       presence: online
       workspaces: [{workspace_id: rack-a-ws, env_capacity: 2}]
       subscriptions: [{slug: team-max, name: Team Max, provider: anthropic}]
   runners:
     - {key: hosted-1, name: hosted-1, host: rack-a, presence: online, subscription: team-max,
        bindings: [{project: default, workspace: rack-a-ws}], agents: 1}
     - {key: hosted-2, name: hosted-2, host: rack-a, presence: offline, last_seen: -8h, subscription: team-max,
        bindings: [{project: default, workspace: rack-a-ws}], agents: 1}
     - {key: spare, name: spare, presence: never-connected}
     - {key: braked, name: braked, presence: online, projects: [default], fleet_paused: {at: -2h, by: dana}}
     - {key: local, name: local, presence: online, projects: [default],
        local_paused: {at: -30m, reason: Spend ceiling reached}}
     - {key: retired, name: retired, presence: offline, last_seen: -30d, projects: [default],
        retired: {at: -21d, by: dana}}
     - {key: empty-roster, name: empty-roster, presence: online, projects: [default], subscriptions: []}
     - {key: no-roster, name: no-roster, presence: online, projects: [default]}
   YAML
   uv run --project "$MOCK" blizzard-mock-data fixture check "$SCRATCH/people.yaml" "$SCRATCH/runners.yaml" --env work --report json
   uv run --project "$MOCK" blizzard-mock-data fixture apply "$SCRATCH/people.yaml" "$SCRATCH/runners.yaml" --env work --report json
   curl --noproxy '*' -fsS -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/runners?include_retired=true"
   curl --noproxy '*' -fsS -H "X-Blizzard-Tenant: $TENANT" "$BZ_HUB_URL/api/hosts"
   "$MOCK/../blizzard/.venv/bin/blizzard" hub runner list --all --json --hub-url "$BZ_HUB_URL" --tenant "$TENANT"
   ```

   Check that each runner reads back as declared: `online` and `connection`, `hub_paused` true for `braked`,
   `locally_paused_reason`, `retired_by`, both hosted runners under `rack-a`, and `declared_subscriptions` as `[]` for
   `empty-roster` and `null` for `no-roster`. Apply again and confirm every record is unchanged. Then change one
   runner's `presence`, and separately add a `fleet_paused` to another; each check and apply exits 3 naming that field,
   and the runners read is unchanged.

10. Apply an activity fixture into `activity-proof`, a tenant no runner serves. It applies with the scratch shell, step
    6's people and step 9's runners as written there, plus one issue for each chunk:

    ```bash
    cat > "$SCRATCH/activity-backlog.yaml" <<'YAML'
    fixture: 1
    kind: backlog
    name: activity-backlog-proof
    issues:
      - {key: queued-work, repo: toy-api, title: Queued work, body: Waiting for a runner., author: dana}
      - {key: live-work, repo: toy-api, title: Live work, body: Being built., author: dana}
      - {key: asked-work, repo: toy-api, title: Asked work, body: Needs an answer., author: dana}
    YAML
    cat > "$SCRATCH/activity.yaml" <<'YAML'
    fixture: 1
    kind: activity
    name: activity-proof
    chunks:
      - {key: queued, work: [queued-work], status: ready}
      - {key: live, work: [live-work], status: running, node: triage, runner: hosted-1}
      - key: asked
        work: [asked-work]
        status: waiting_on_human
        node: triage
        runner: hosted-1
        questions:
          - {text: "Which log level?", options: [info, debug]}
    YAML
    WORLD=("$SCRATCH/shell.yaml" "$SCRATCH/people.yaml" "$SCRATCH/runners.yaml" "$SCRATCH/activity-backlog.yaml"
      "$SCRATCH/activity.yaml")
    uv run --project "$MOCK" blizzard-mock-data fixture check "${WORLD[@]}" --env work --tenant activity-proof --report json
    uv run --project "$MOCK" blizzard-mock-data fixture apply "${WORLD[@]}" --env work --tenant activity-proof --report json
    ACTIVITY=$(curl --noproxy '*' -fsS "$BZ_HUB_URL/api/admin/tenants" | python3 -c 'import json,sys
    d = json.load(sys.stdin)
    print(next(t["tenant_id"] for t in (d if isinstance(d, list) else d["tenants"]) if t["name"] == "activity-proof"))')
    curl --noproxy '*' -fsS -H "X-Blizzard-Tenant: $ACTIVITY" "$BZ_HUB_URL/api/chunks"
    ```

    Each chunk shows its declared status, and the `running` and `waiting_on_human` ones their node and runner. Apply
    again and confirm every record is unchanged. Change `queued`'s `status` to `not_ready`; check and apply exit 3
    naming `status` and the chunks read is unchanged. Restore it, then set `live`'s `runner` to `self`; check exits 2
    naming `runner`. Restore it and run the invariant check of step 8; it exits 0.

    Then add usage and events to `activity.yaml`: give `live`
    `usage: [{kind: spawn, node: triage, model: m, input_tokens: 1000, output_tokens: 100, cost_usd: null}]`, give
    `asked` `usage: {generate: {every: 1h, for: 7d, models: [m], cost_per_call: [0.02, 0.40]}}`, and append:

    ```yaml
    events:
      - {kind: attempt-failed, at: -20m, chunk: live}
      - {key: noted, kind: flow-landed, at: -10m, message: Noted by hand.}
    generate: {count: 30, over: 2d, severities: {info: 0.6, warning: 0.3, critical: 0.1}}
    ```

    Check and apply the same `"${WORLD[@]}"` with `--tenant usage-proof`, a fresh tenant no runner serves, and read its
    id as above. Its `GET /api/chunks` shows `live` cost-partial and `asked` with a cost and not cost-partial. Its
    `GET /api/events?limit=200` holds 32 events whose `detail` has a `fixture_event`, the one on `live` reading
    `Attempt failed.`. Apply again: nothing is created. Change `noted`'s `message`; check and apply exit 3 naming
    `message` and the events read is unchanged. Restore it and run the invariant check of step 8; it exits 0.
11. Apply a delivery world into `delivery-proof`, another tenant no runner serves, with the scratch shell and step 6's
    people. A project's `repositories` stay listed in sorted order, as the scratch shell lists them: a rerun reports one
    listed otherwise unreconciled as `project` `repositories`.

    ```bash
    cat > "$SCRATCH/delivery-graph.yaml" <<'YAML'
    fixture: 1
    kind: graphs
    name: delivery-graph
    graphs:
      - definition:
          name: deliver-proof
          entry: build
          nodes:
            build:
              executor: runner
              prompt: Implement the work item.
              judgement:
                prompt: Is it built?
                choices:
                  built: {description: Built., to: deliver}
            deliver:
              executor: hub
              action: land
              judgement:
                choices:
                  landed: {description: Landed., to: done}
                  conflict: {description: Conflicts with main., to: build}
                  failure: {description: Landing failed., to: build}
                  inherited-failure: {description: Main was already red., to: build}
    YAML
    cat > "$SCRATCH/delivery-runners.yaml" <<'YAML'
    fixture: 1
    kind: runners
    name: delivery-runners
    runners:
      - {key: box, name: box, presence: online, projects: [default], subscriptions: []}
    YAML
    cat > "$SCRATCH/delivery-backlog.yaml" <<'YAML'
    fixture: 1
    kind: backlog
    name: delivery-backlog
    issues:
      - {key: across-work, repo: toy-api, title: Across both, body: Two repositories., author: dana}
      - {key: parked-work, repo: toy-web, title: Parked, body: Escalated at delivery., author: dana}
      - {key: bounced-work, repo: toy-web, title: Bounced, body: Sent back once., author: dana}
    YAML
    cat > "$SCRATCH/delivery.yaml" <<'YAML'
    fixture: 1
    kind: activity
    name: delivery-proof
    defaults: {graph: deliver-proof, project: default}
    chunks:
      - key: across
        work: [across-work]
        repositories: [toy-api, toy-web]
        status: delivering
        node: deliver
        runner: box
        history: [{node: build, at: -3h}]
        pull_requests:
          - {repo: toy-api, branch: across-api, state: merged, at: -30m}
          - {repo: toy-web, branch: across-web, state: open}
      - key: parked
        work: [parked-work]
        status: needs_human
        node: deliver
        runner: box
        history: [{node: build, at: -2h}]
        escalation: {cause: retries-exhausted, at: -10m}
        pull_requests: [{repo: toy-web, branch: parked, state: open}]
      - key: bounced
        work: [bounced-work]
        status: running
        node: build
        runner: box
        history: [{node: build, at: -4h}, {node: deliver, at: -3h, choice: conflict}]
        bounces: [{cause: conflict, at: -2h50m}]
    YAML
    DELIVERY=("$SCRATCH/shell.yaml" "$SCRATCH/people.yaml" "$SCRATCH/delivery-graph.yaml"
      "$SCRATCH/delivery-runners.yaml" "$SCRATCH/delivery-backlog.yaml" "$SCRATCH/delivery.yaml")
    FORGE=(-H "Authorization: token mock-forge-token")
    uv run --project "$MOCK" blizzard-mock-data fixture check "${DELIVERY[@]}" --env work --tenant delivery-proof --report json
    curl --noproxy '*' -fsS "${FORGE[@]}" "$BZ_FORGE_URL/repos/blizzard/toy-web/pulls?state=all"
    uv run --project "$MOCK" blizzard-mock-data fixture apply "${DELIVERY[@]}" --env work --tenant delivery-proof --report json
    curl --noproxy '*' -fsS "${FORGE[@]}" "$BZ_FORGE_URL/repos/blizzard/toy-web/pulls"
    curl --noproxy '*' -fsS "${FORGE[@]}" "$BZ_FORGE_URL/repos/blizzard/toy-api/pulls?state=all"
    ```

    Check creates no pull request on the forge. After apply, `toy-web` lists `across-web` and `parked` open and
    `toy-api` lists `across-api` closed and merged; `git ls-remote` on each origin under `$BZ_FORGE_REPOS_DIR` shows
    each branch at its pull request's `head.sha`. Read the tenant's id from `/api/admin/tenants` as in step 10, then
    `GET /api/chunks` and each chunk's `GET /api/chunks/{chunk_id}`: `across` reads `delivering` at `deliver` with
    `toy-api` in `landed_repos` at its pull request's `merge_commit_sha` and `toy-web`'s pull request in `open_prs`, and
    `bounced` lists one `conflict` bounce. Apply again: every record is unchanged and the forge lists no further pull
    request. In `delivery.yaml`, declare `parked`'s pull request `merged`: check and apply exit 3 naming
    `pull_requests.0.state`, and the forge still holds it open. (The open pull request of `across` cannot be the one: a
    `delivering` chunk with none open is refused, exit 2.) Restore it, then set the bounce's `cause` to `nonsense`:
    check exits 2 at its line. Restore it and run the invariant check of step 8; it exits 0.

12. Exercise `runner: self` in a second harness run, after exiting the first subshell. In a copy of the setup script
    saved as `$BLIZZARD_TMPDIR/fixture-apply-self.py` and run as the first was, set `scratch` to
    `Path(os.environ["BLIZZARD_TMPDIR"]) / "s"` (a runner's socket path is short) and call `host = f.start_runner()`
    before the shell, adding `"RUNNER_HOST": host` to its `env`. Inside that shell:

    ```bash
    BLIZZARD="$MOCK/../blizzard/.venv/bin/blizzard"
    RID=$(python3 -c 'import sys,tomllib; print(tomllib.load(open(sys.argv[1],"rb"))["runner"][0]["id"])' \
      "$BZ_RUNNER_RUNTIME/blizzard-host.toml")
    # The first pass joins and prepares the workspace, which outlasts `runner tick`'s own wait.
    curl --noproxy '*' -fsS --max-time 240 -X POST "$RUNNER_HOST/runners/$RID/api/ticks"
    # The host's own tenant need not hold the packaged graphs the starter file also names.
    grep -v '^packaged:' "$MOCK/fixtures/starter/graphs.yaml" > "$SCRATCH/self-graphs.yaml"
    cat > "$SCRATCH/self.yaml" <<'YAML'
    fixture: 1
    kind: shell
    name: self-people
    people:
      - {key: dana, username: fixture-dana, display_name: Dana, email: fixture-dana@example.test, role: contributor}
    YAML
    cat > "$SCRATCH/self-backlog.yaml" <<'YAML'
    fixture: 1
    kind: backlog
    name: self-backlog
    issues:
      - {key: queued-work, repo: toy-api, title: Queued work, body: Waiting., author: dana}
      - {key: asked-work, repo: toy-api, title: Asked work, body: Needs an answer., author: dana}
      - {key: held-work, repo: toy-api, title: Held work, body: Under a person., author: dana}
    YAML
    cat > "$SCRATCH/self-activity.yaml" <<'YAML'
    fixture: 1
    kind: activity
    name: self-activity
    defaults: {graph: review-gated, project: default, urgency: standard}
    chunks:
      - {key: queued, work: [queued-work], status: ready}
      - key: asked
        work: [asked-work]
        status: waiting_on_human
        node: build
        runner: self
        questions: [{text: "Which log level?", options: [info, debug]}]
        transcript: {generate: {turns: 40}, then: [{role: assistant, text: "Which log level should I use?"}]}
      - key: held
        work: [held-work]
        status: needs_human
        node: build
        runner: self
        escalation: {cause: retries-exhausted, at: -1h}
        takeover: {by: dana, at: -5m}
        transcript: {generate: {turns: 6}, finalized: true}
    events:
      - {key: lost, kind: worker-lost, at: -2m, runner: self}
    YAML
    WORLD=("$SCRATCH"/{shell,self,self-backlog,self-graphs,self-activity}.yaml)
    uv run --project "$MOCK" blizzard-mock-data fixture check "${WORLD[@]}" --env work --report json
    uv run --project "$MOCK" blizzard-mock-data fixture apply "${WORLD[@]}" --env work --report json
    curl --noproxy '*' -fsS --max-time 240 -X POST "$RUNNER_HOST/runners/$RID/api/ticks"
    uv run --project "$MOCK" blizzard-mock-data fixture apply "${WORLD[@]}" --env work --report json
    "$BLIZZARD" dev check-invariants --hub-url "$BZ_HUB_URL"
    "$BLIZZARD" dev check-invariants --runner-url "$RUNNER_HOST"
    ```

    Check writes nothing, including to the runner store and `$BZ_TRANSCRIPTS_ROOT`. The first apply exits 0 and the
    second creates nothing; both invariant checks exit 0. `GET $BZ_HUB_URL/api/chunks` shows `queued` still `ready` and
    the other two as declared. Under `$RUNNER_HOST/runners/$RID/api`, `/dashboard` shows the ask, the escalation and the
    takeover, and each `self` chunk's `/chunks/{chunk_id}/transcripts` names one segment whose content read holds turns
    from both sides. `GET $BZ_HUB_URL/api/events` holds the `lost` event under `$RID`. Change `held`'s `finalized` to
    `false`: check and apply exit 3 naming `transcript.finalized`. Restore it, then change `asked`'s `runner` to `other`
    and check beside a scratch runners fixture declaring
    `{key: other, name: other, presence: online, projects: [default]}`: check exits 2 naming the `transcript` line.

**Passes when.** All checks above hold, including the backlog, runners, activity, `self` and named-tenant exercises;
first apply creates or adopts the declared shell, the second is unchanged, and the differing source and role remain
untouched. The APIs independently expose the person and invitation, the runners and hosts as declared with the two
rosters reading differently, graph and garden records, their relationships and closure actors. Check and unchanged
reruns do not write state or ledger; changed graph and closure declarations leave the held records untouched. The
invariant check exits 0. Report any refusal or skipped observation rather than treating it as a pass.

For the lower-level batching and recovery proof, run `uv run pytest tests/test_fixture_persistence.py` from `$MOCK`
separately. That component test injects failures after the pending ledger write and after the store commit, and observes
actual SQL and HTTP operations; it does not replace the live shell check above.

**Teardown.** Exit each subshell to stop only the harness-owned services. Remove only
`"$BLIZZARD_TMPDIR/fixture-apply-manual"`, step 12's `"$BLIZZARD_TMPDIR/s"` and the two setup scripts after retaining
sanitized evidence.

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
