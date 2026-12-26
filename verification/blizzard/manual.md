# Performing a `blizzard:` manual method (`bzh:matrix-manual-detail`)

<!-- One flat `###` section per method id — the shape this file's sibling spokes share. -->
<!-- rumdl-disable MD001 -->

Full detail for the `blizzard:` manual methods named in [`../blizzard.md`](../blizzard.md)'s Manual testing table, one
section per row, in that table's order. The `web:` methods live in [`./manual-web.md`](./manual-web.md) and the
`blizzard-mock:` methods in [`./manual-mock.md`](./manual-mock.md).

### `blizzard:manual-candidate-proof`

**Surface.** The release borrowing script's candidate selection and evidence output, driven offline with checked-in
GitHub responses. This checks the script, not GitHub's real API or a published release.

**Setup.** From the candidate `blizzard` worktree, with `WR_TMPDIR` set to a disposable scratch directory:

```bash
source_repo="$PWD"
scratch="$(mktemp -d "$WR_TMPDIR/candidate-proof.XXXXXX")"
git clone --quiet --shared --no-tags --no-checkout "$source_repo" "$scratch/repo"
cd "$scratch/repo"
git sparse-checkout init --no-cone
printf '/scripts/borrowed-proof.sh\n/scripts/borrowed_proof.py\n' > .git/info/sparse-checkout
git checkout --quiet
cp "$source_repo/scripts/borrowed-proof.sh" scripts/borrowed-proof.sh
cp "$source_repo/scripts/borrowed_proof.py" scripts/borrowed_proof.py
cp -R "$source_repo/tests/fixtures/borrowed-proof" "$scratch/fixtures"
commit="$(git rev-parse HEAD)"
export BORROWED_PROOF_COMMIT="$commit" BORROWED_PROOF_CALLS="$scratch/calls.jsonl"
export PATH="$scratch/fixtures/bin:$PATH" GH_REPO=o/r GITHUB_REPOSITORY=o/r
export GITHUB_REF_TYPE=tag GITHUB_REF_NAME=v1.2.0 GITHUB_SHA="$commit"
unset GH_TOKEN GITHUB_TOKEN
```

The read-only stub records calls, fails on unknown routes and replaces `@COMMIT@` and `@TAG@` in responses. Its
`--paginate --slurp` replay returns the configured pages. The response tree, not the scratch checkout or a commit
trailer, models the tagged root: `complete` and `unusable` have the regular marker, `patch` has none. This is an offline
simulation, not proof that the scratch commit's actual tree contains the marker. No credentials or remote writes are
used.

**Steps.** Keep each output, error and exit status; use fresh output files.

1. Run the unusable latest candidate:

   ```bash
   export BORROWED_PROOF_FIXTURE="$scratch/fixtures/unusable" GITHUB_REF_NAME=v1.2.0
   export GITHUB_OUTPUT="$scratch/unusable.out"
   : > "$GITHUB_OUTPUT"
   scripts/borrowed-proof.sh "$GITHUB_REF_NAME" "$commit" > "$GITHUB_OUTPUT" 2> "$scratch/unusable.err"
   echo "exit=$?"
   cat "$GITHUB_OUTPUT" "$scratch/unusable.err"
   ```

   Require a nonzero exit, empty output, and a diagnostic identifying the failed candidate run. The newer numeric
   candidate `rc.10` is unusable even though `rc.9` is green.
2. Run the marked complete case:

   ```bash
   export BORROWED_PROOF_FIXTURE="$scratch/fixtures/complete" GITHUB_REF_NAME=v1.2.0
   export GITHUB_OUTPUT="$scratch/complete.out"
   : > "$GITHUB_OUTPUT"
   scripts/borrowed-proof.sh "$GITHUB_REF_NAME" "$commit" > "$GITHUB_OUTPUT" 2> "$scratch/complete.err"
   echo "exit=$?"
   cat "$GITHUB_OUTPUT" "$scratch/complete.err"
   sha256sum "$scratch/fixtures/complete/candidate-body.txt"
   ```

   Require exit zero, `borrowed=true`, and `candidate_tag=v1.2.0-rc.10`; compare `notes_sha256` with the body digest.
3. Run the unmarked patch:

   ```bash
   export BORROWED_PROOF_FIXTURE="$scratch/fixtures/patch" GITHUB_REF_NAME=v1.2.1
   export GITHUB_OUTPUT="$scratch/patch.out"
   : > "$GITHUB_OUTPUT"
   scripts/borrowed-proof.sh "$GITHUB_REF_NAME" "$commit" > "$GITHUB_OUTPUT" 2> "$scratch/patch.err"
   echo "exit=$?"
   cat "$GITHUB_OUTPUT" "$scratch/patch.err"
   ```

   The simulated unmarked tree has no candidates; require exit zero and exactly `borrowed=false`.
4. Retain the candidate revision, commands, exit statuses, diagnostics, outputs, body hashes and stub call log with the
   change, then remove the scratch directory.

**Passes when.** The unusable latest candidate is refused without output, marked complete evidence from the attempt that
published selects `rc.10` with the exact body digest, and the unmarked patch without candidate refs does not borrow.

**Gap.** The sparse-checkout handoff and GitHub responses are simulated rather than tested against the real API.

### `blizzard:manual-strict-types`

**Surface.** Repository-wide Python discovery by pyright and applicability of the ast-grep suppression rule, including
the boundary between owned source and excluded dependency, cache, dot-directory and generated output. This
developer-gate exercise does not start a hub or runner.

**Setup.** From the candidate `blizzard` worktree, make a disposable copy under `WR_TMPDIR` with the candidate's
configuration and its installed tools available. Run all commands below from the copy, never injecting fixtures into the
worktree. Preserve the candidate's ignore files: discovery must exercise their interaction with both gates. Choose
unique fixture names that do not overwrite existing files, and record the candidate revision and copy location.

**Steps.**

1. Add Python files at the repository root and in a fresh arbitrary owned directory. In each, introduce a strict typing
   violation and a forbidden bare `# type: ignore` suppression on separate lines, so the suppression cannot hide the
   typing violation. Include a file under `nested/build/`, which `.gitignore` hides but pyright owns. Run
   `uv run pyright` and `mise run structural-gate` separately; record each exit and diagnostic and require each command
   to name every injected file.
2. Remove those owned fixtures, then put equivalent files under each declared excluded dependency, cache, dot-directory
   and generated build path, including root `mutants/`, a nested dot-directory and a dot-named Python file. Run both
   commands and require neither to name an excluded fixture. Then add an equivalent file in owned source adjacent to an
   excluded output path and rerun: both gates must name the adjacent file and neither may name an excluded fixture.
3. Remove every injected fixture and rerun both commands against the clean candidate copy. Record their exits and
   output. Remove the disposable copy after retaining the evidence.

**Evidence.** Keep the revision, fixture paths and contents, commands, exits and file-specific diagnostics for each run
with the change under verification. Record any pre-existing gate failures separately; they do not establish fixture
discovery.

**Passes when.** Both gates fail and name each owned fixture, neither names any excluded fixture, and the adjacent owned
fixture is still detected. Both clean reruns exit zero, and the disposable copy is removed.

### `blizzard:manual-hub`

**Surface.** A running hub driven by hand from outside the process — its HTTP API under `/api/`, and the operator CLI
(`blizzard hub …`), itself a client of that API — for behavior a change makes observable on a live daemon: a route's
response, a verb's effect on the fleet view, a transition's derived status. Auth-gated behavior is
`blizzard:manual-standing-idp`'s, because the hub this method stands up serves everything unauthenticated.

**Setup.** `tool:service-up` stands the stack up, run from the workspace root; the sourced band is what sets
`$BZ_HUB_URL` and points the shell at the env's own hub:

```bash
winter workspace provision <env>
winter workspace service up <env> --wait
source <(winter workspace env export --resolve <env>)
curl -fs "$BZ_HUB_URL/api/health"
```

Run the CLI as `uv run blizzard hub <verb>` from `<env>/blizzard`, so the client under exercise is the worktree's own
rather than an installed one; it reads `$BZ_HUB_URL`, so no `--hub-url` is needed. Drive only the env's own hub — never
the hosted one, whose standing rule `workspace:/context/project/hub-data-modes.md` owns. Put the store in the state the
change needs with `tool:mock-data`, or through the real ingest path when ingest itself is under exercise;
[`../../tooling/store-seeding.md`](../../tooling/store-seeding.md) owns that choice and both routes' preconditions.

**Steps.**

1. State the changed behavior as an observable before driving anything: this request or verb, against this state, yields
   this response or output.
2. Seed or drive the hub into that state.
3. Drive the behavior with `curl` against `$BZ_HUB_URL/api/…` or with the CLI verb. The app repo's
   `openapi/hub.openapi.json` carries every route and its shapes, and `blizzard hub --help` the verb tree.
4. Confirm it through a second surface, so the observation is the hub's state rather than one surface's own echo: an API
   write read back through `blizzard hub status` or `blizzard hub chunk get`, a CLI write through the route that serves
   it, a read compared against the seed or the drive that put the state there.
5. Keep the commands run and their output with the change under verification.

A hand claim through `POST /api/fleet/routes` on the env's own hub needs no waiver: the env's runner spawns the fenced
mock harness and reads `claude_code` `available: true` (`blizzard hub runner list --json`), because
`winter workspace service up` points `claude_code_credentials_path` at a placeholder credentials file inside the env's
own runner state. The real `~/.claude/.credentials.json` is never read. A reading of `authentication_failure` means that
env was not freshly `winter workspace service up`'d — re-up it rather than waiving the claim.

When the behavior under exercise rides the acceptance loop — ingest, acquire, commit, deliver, landed — walk the loop
against the live stack rather than seeding past it:

1. `uv run blizzard-mock-data reset --env <env>`, from `<env>/blizzard-mock` — it returns the env to what a fresh `up`
   gives it: the fixture's origins minted again with the CLI the workspace runs on, the harness fence marker written,
   the hub, ledger, and forge emptied, the env shell applied, and the runner re-joined.
2. `POST /api/graphs` a scripted graph whose node prompts are Python the fenced mock harness executes — the reset
   restores only the packaged graphs, whose natural-language prompts the mock cannot run. `acceptance-loop.spec.ts`'s
   `graph()` helper is the shape to copy.
3. File a forge issue.
4. `POST /api/chunks` with the issue's token, then `POST /api/chunks/<id>/promote`, so the env's runner ticks the chunk
   to `done`. An ingested chunk is `not_ready` until it is promoted.

`blizzard:service-test` runs this same loop as a tier, and
`tests/service/fleet/acceptance-loop.spec.ts::test_acceptance_loop_one_chunk_ingest_to_landed` is the exact sequence to
read when a by-hand step is unclear. Walking it by hand exercises a change on the loop while watching it; it never
stands in for the tier.

**Passes when.** The stated observable holds on the running hub, confirmed through a second surface — and, for a loop
walk, the chunk lands in the bare origin and the hub's facts derive `done`, with no tokens and no network.

### `blizzard:manual-runner`

**Surface.** A running runner driven by hand over its local HTTP API — the machine-local view and controls a change
makes observable on a live daemon: a route's response, a lease's or environment's reported state, the pause brake's
effect on the next tick. The rendered panel over that API is `web:manual-panel`'s
([`./manual-web.md`](./manual-web.md#webmanual-panel)).

**Setup.** `tool:service-up`, as for `blizzard:manual-hub` above; the same sourced band sets `$BZ_RUNNER_PORT`, the port
the runner answers on:

```bash
curl -fs "http://127.0.0.1:$BZ_RUNNER_PORT/api/health"
```

The port serves a runner host. Its root carries only the host's routes — `/api/health`, `/api/ready`, `/api/auth/*`,
`GET /api/events/stream`, and `/api/host/*` — and each runner's own routes answer under `/runners/<id>/`. Take the env's
runner id from `GET /api/host/runners`; the steps below write it `<id>`.

The env's runner spawns the fenced mock harness (`tool:mock-fleet`), never a real one. Seed its store with
`tool:mock-data` only after the daemon's first start, and leave a seeded runner's local pause engaged;
[`../../tooling/store-seeding.md`](../../tooling/store-seeding.md) owns why on both counts.

Restart the env's runner — to pick up an edited `winter-host.toml`, say — with
`winter workspace service restart <env>/runner`. Never stop a runner by a process-name pattern, which could also take a
live host.

**Steps.**

1. State the changed behavior as an observable: this request, against this runner state, yields this response.
2. Seed or drive the runner into that state — a seed for a read, a chunk walked through the env's hub
   (`blizzard:manual-hub`'s loop walk) for behavior only a live lease shows.
3. Drive the behavior with `curl` against `http://127.0.0.1:$BZ_RUNNER_PORT/runners/<id>/api/…`, or the root's
   `/api/host/…` for a host read. The app repo's `openapi/runner.openapi.json` carries every route and its shapes.
4. Account for the tick: the daemon reconciles its store on every tick — `tick end` in the runner's log marks one, at
   the interval `tick_seconds` (`blizzard/docs/deployment/runner-settings.md`) sets — so re-read after one, and treat a
   row that changes across it as the daemon's doing rather than the request's.
5. Confirm it through a second surface — `uv run blizzard runner status --runner-url "http://127.0.0.1:$BZ_RUNNER_PORT"`
   from `<env>/blizzard`, `GET /runners/<id>/api/dashboard`, or, for a read, the seed or the drive that put the state
   there — and keep the commands run and their output with the change under verification.

`--runner-url` and `--dir` name the host. The verbs that reach a runner — `pause`, `start`, `clear-floor`, `status`,
`takeover`, `requeue`, `selftest`, and `traces status`/`traces replay` — take `--runner <name|id>` to pick one; on a
host of one they pick its runner when it is omitted. `clear-floor` takes `--runner` only in place of `--subscription`,
naming exactly one.

The CLI verbs whose help is labeled **Worker:** resolve their lease from a spawned worker's environment, so they are
exercised by a worker the runner spawns, not typed by hand.

**Passes when.** The stated observable holds on the running runner and still holds after the next tick, confirmed
through a second surface.

### `blizzard:manual-runner-ingest`

**Surface.** The stopped-host `winter-fleet runner ingest` CLI: classification, configuration and file transfer, store
movement, refusals, and resumption. This is an offline host operation against an env-local hub, not the running runner
HTTP exercise `blizzard:manual-runner`.

**Setup.** From the workspace root provision and start the feature environment and source its shell band:

```bash
winter workspace provision <env>
winter workspace service up <env> --wait
source <(winter workspace env export <env>)
curl -fs "$BZ_HUB_URL/api/health"
```

Confirm the URL names the env-local loopback hub. Run the candidate CLI from `<env>/blizzard`; keep fixtures and
evidence under `$WR_TMPDIR`. Isolate inherited host and runner tokens and operator-session state so neither scratch host
picks up another identity. Never target the hosted hub, singleton directories or stores, or another environment. Keep
both scratch hosts stopped throughout; never start either runner.

**Steps.**

1. Prepare distinct source and destination host configurations using the current scaffold, with distinct runner and
   workspace names. Initialize and register each with `uv run winter-fleet runner init <directory> --hub "$BZ_HUB_URL"`,
   then declare each host's `[[workspace]]` under the name its runner binds — `init` declares none. Record host and
   runner ids, baseline parsed configuration, marker files, and read-only store observations.
2. Set a registered source runner path key to a marker beneath its runner directory and another to an absolute path
   outside the source, also under the scratch directory. Record their values and marker bytes. Release and adopt the
   moving runner at the env-local hub:

   ```bash
   uv run blizzard hub runner-host release <source-host-id> <runner-id>
   uv run blizzard hub runner-host adopt <destination-host-id> <runner-id>
   ```

3. Run `uv run winter-fleet runner ingest <source> --runner <runner-id> --dir <destination>`. Compare its output with
   parsed destination TOML, copied marker bytes and the unchanged outside path. Independently check token placement
   without exposing token values, destination identity and ingest records, and source row removal or store set-aside.
4. Repeat the ingest and independently check the resumed outcome and that the destination has no duplicate runner
   configuration. Record the outcome even if the completed first ingest set the source store aside.
5. Invoke the same verb with a non-SQLite file and a nonexistent path as sources. Compare each refusal's text with the
   candidate's source-classification contract and confirm independently that destination configuration and store state
   did not change.

**Evidence.** Retain the candidate revision, commands, exits, redacted output, and independent configuration, file,
token-placement and read-only store observations with the change. Do not retain token values.

**Passes when.** The successful ingest's output agrees with the independent observations, the inside path and marker are
copied and rewritten, the outside path is unchanged, token and store movement match the operation, and repetition
produces the expected resumed outcome without duplicate configuration. Both invalid sources produce the expected refusal
text and leave the destination unchanged.

### `blizzard:manual-sse-probe`

**Surface.** What only a live socket can show: timing and framing over the wire — the reserved open-of-stream comment,
the periodic keepalive comment, and the `id`/reconnect-replay behavior observed on a real `GET /api/events/stream`
connection. Frame-level field shape is `blizzard:sse-contract`'s claim against the golden corpus `contracts/sse/`, not
this method's.

**Setup.** The daemon under test, hosted on a scratch port. `init` takes only a positional directory and has no `--dir`,
while `host` accepts either form and is the only one that binds `--port`:

```bash
winter-fleet hub init <dir> && winter-fleet hub host --dir <dir> --port <p>
winter-fleet runner init <dir> --hub <hub-url> && winter-fleet runner host --dir <dir> --port <p>
```

The probe is not hub-only — the runner host serves the identical stream shape at its root `GET /api/events/stream` — so
a run probes one daemon at a time. The runner's `init` adds it at a hub, though, so probing the runner needs a hub
answering at `<hub-url>`; one on `auth.mode = "none"` needs no sign-in.

**Steps.**

1. Start the daemon under test on the scratch port.
2. Hold an SSE subscription open against its `GET /api/events/stream` with `curl -N` or a streaming client, before
   driving the act.
3. Drive each publish site over HTTP — the endpoint or CLI call behind the `broker.publish_*` call under test.
4. Assert that the reserved comment opens the stream, that a keepalive comment arrives on an idle connection within the
   cadence `src/winter_fleet/foundation/events/stream.py`'s `DEFAULT_KEEPALIVE_SECONDS` declares, and that the frames'
   `id`/reconnect-replay behavior holds on a live socket. The hub's and the runner's reserved open-of-stream comments
   carry different literal text, so check the one the daemon under test actually owns.

**Passes when.** That framing and timing behavior holds over a real connection for every call driven.

### `blizzard:manual-standing-idp`

**Surface.** `blizzard:ui`'s login-session spec (`tests/ui/auth/login-session.spec.ts`) proves the full OAuth dance and
its role-dependent UI only for a test fixture's lifetime, so this method covers the same behavior against a standing hub
a human or a `frontend-verifier` agent can point a real browser at in a provisioned feature env. It stays manual because
no automated tier drives a real browser against a standing, out-of-fixture process pair, and giving the UI tier a
persistent-process mode it does not otherwise need costs more than the surface is worth.

**Setup.** Start the stub IdP standing per `blizzard-mock/src/blizzard_mock/idp/README.md` §"Standing instance — a
running hub, a real browser, outside a test's lifetime" — `blizzard-mock-idp --host 127.0.0.1 --port <idp-port>`,
confirmed with `GET /healthz`. Run `mise run web-build` so the hub serves the built board. Give the hub a runtime dir —
a scratch dir, or a provisioned env's own `$BZ_HUB_RUNTIME` if that env's hub is meant to run in `oauth` mode — carrying
`[auth] mode = "oauth"`, an `[auth] superuser` naming the email the IdP's first profile reports, and one
`[[auth.oauth.provider]] type = "oidc"` entry whose `issuer` points at the standing IdP and that sets
`emails_authoritative = true`, which an invitation's acceptance needs. The auth mode value is `"oauth"`, not `"oidc"`;
`oidc` is the provider `type` (`hub/config.py`'s `AUTH_MODE_OAUTH`). `auth.mode = "none"` is the default a
`winter workspace service up <env>`-started hub scaffolds via `winter-fleet hub init`, so a running env's own service
stack serves everything unauthenticated until this setup is applied to it.

**Steps.**

1. Start the hub with `winter-fleet hub host --dir <hub-dir> --port <hub-port>`.
2. Drive a real browser to `http://127.0.0.1:<hub-port>/` and confirm the `/login` gate renders the configured
   provider's button. Sign in as the identity whose email the runtime dir names as `[auth] superuser`: the claim admits
   it without an invitation — a hub administrator with an `admin` membership in the hub's one tenant — and the board
   renders.
3. Script a second identity with `PUT /_levers/profile` on the IdP and sign in as it in a fresh browser context. The hub
   is invite-only, so it lands on `/login?refusal=invite_only` showing *You don't have access to anything here yet.
   Reach out to your administrator for access.*, with no board and no session.
4. Invite that identity: `uv run blizzard hub invite create --email <email> --role guest` from the superuser's signed-in
   CLI prints the link. Open it in the second context and sign in from its landing: the account lands in the tenant and
   the board renders read-only — a chunk opened in the dock carries no ⋮ actions menu. Opening the used link again lands
   on the sign-in page with the `invitation_unusable` text, and a live link opened by an account without the invited
   email with the `invitation_email_mismatch` text, the invitation staying live. Change the person's role from the
   members page and reload on the same session cookie: the dock's ⋮ actions menu appears for `contributor`.
5. Create a second tenant with `uv run blizzard hub tenant create <name> --admin <user_id>` for the second person. A
   person holding one membership never sees a choice. With two, a fresh tab reuses a valid remembered tenant. To
   exercise the picker, remove `blizzard.tenant` from that tab's session storage and `blizzard.tenant.last` from the hub
   origin's local storage, then reload: the tenant picker renders outside the shell. The chosen tenant's name shows in
   the sidebar's tenant switcher, its switcher moves the tab to the other, and a reload keeps the tab in its tenant. A
   signed-in person with no membership renders the no-access screen outside the shell — no header, no nav.
6. Delete a tenant with `uv run blizzard hub tenant delete <tenant_id> --yes` and reload a member's tab: the deleted
   tenant is gone from the picker and the switcher.

**Passes when.** An uninvited sign-in is refused with its page text and writes no session, an invited one lands in its
tenant, two roles render visibly different UI on the same state, and with two tenants the picker, the tenant name in the
sidebar's tenant switcher (on a phone, the current entry in the title bar menu's Switch tenant submenu), the switcher,
and the no-access screen each behave as stated.

### `blizzard:manual-external-usage-probe`

**Surface.** No CI tier can prove a declared subscription's provider's real usage-endpoint response shape: the tier
rules forbid service tests from touching the network, and a provider's endpoint is typically undocumented and
unversioned, so it can drift with no changelog to catch it. Every CI-tier test exercises subscription-usage sampling
against a stubbed transport, and this probe is what ties that stub back to what the provider actually returns. A runner
with no `[[subscription]]` declared has exactly one slug to name, the legacy `anthropic` slug (Claude Code); one with
declarations names any of its own slugs instead, and none of them is guaranteed to be `anthropic`.

**Setup.** The runner machine's own real OAuth credentials for the slug under test (`~/.claude/.credentials.json` for
`anthropic`) and a working `winter-fleet` binary.

**Steps.** Run `blizzard runner external-usage probe <slug>` (e.g. `probe anthropic`), a read-only diagnostic
subcommand, then separately read that provider's own usage view for the same account (Claude Code's own `/usage`
command, for `anthropic`), and compare the two.

**Passes when.** The probe's parsed utilization percentages and reset times match what the provider's own usage view
reports for the same account, within the natural few-second sampling skew.

### `blizzard:manual-credential-renewal`

**Surface.** No CI tier can prove `codex app-server`'s `account/read` call actually renews a real OpenAI login: the tier
rules forbid service tests from touching the network or a real credential file, and `blizzard:service-test`'s own
concurrent-writer proof runs against `mock-codex app-server`, never the real binary. This method is what ties that proof
back to the real vendor CLI. The renewal seam is not accepted until this method has been run and passed at least once,
on a login whose rotation the operator accepts — forking a copy of a real login into a scratch `CODEX_HOME` invalidates
that login's own refresh token, so this method is run against a login the operator is prepared to have rotated, never a
throwaway copy.

**Setup.** A runner with an `openai`-provider `[[subscription]]` declared, whose credential file (`~/.codex/auth.json`
by default, or the declaration's own `credentials_path`) is inside the renewer's lead window — at or near its own
access-token `exp` — and a working `codex` binary the runner's environment can reach. Record the credential file's own
`tokens.refresh_token` and access-token `exp` before starting.

**Steps.** Run the runner under `winter-fleet runner host` and let its credential-renewal pass fire naturally: the pass
runs on its own driver, beside the tick, and renews a due credential once the subscription's cadence has elapsed since
its newest renewal. A `runner tick` never renews. Optionally, run `codex` by hand at the same time (e.g.
`codex login status`), so the live proof also covers the concurrent-writer path the mock only simulates.

**Passes when.** The credential file's `tokens.refresh_token` and access-token `exp` have both changed from what was
recorded in Setup, `codex login status` (or an equivalent vendor-CLI check) still reports the login as active afterward,
and the runner's very next sample for that slug succeeds rather than reporting `credential_lapsed`.

### `blizzard:manual-retired-wire-response-vocabulary-census`

**Surface.** Retired subscription wire-response vocabulary in the `blizzard` app repo — the response types, fields,
projections, and rendering paths a subscription-shape retirement was supposed to remove, plus the prose that still
describes them as live.

**Setup.** Run in the `blizzard` worktree of the feature env the retirement was built in, or in `projects/blizzard/`
when working from the source checkout. The mock's mirror of these response models is not in surface here —
`blizzard-mock:unit-test`'s wire-parity guard holds it mechanically.

**Phrase declarations.** Search these exact identifiers and semantic legacy-shape phrases:

- `ExternalSubscriptionUsageView`
- `LegacySubscriptionUsageView`
- `external_subscription_usage`
- `legacy usage`
- `legacy snapshot`
- `legacy field`
- `legacy fallback`
- `one usage sample`
- `single usage sample`
- `newest usage sample`

**Classifications.** Apply these tests in order and stop at the first that matches, so every occurrence has exactly one
verdict:

1. **Out of surface** — the `[external_subscription_usage]` key in a pre-host `blizzard-runner.toml` or the code and
   prose reading it, and the `external_subscription_usage.sampled` fact-kind string. These name a config table and a
   fact, not a wire response; a retirement of the response shape never touches them.
2. **Retained** — a frozen migration's restated literal (`bzh:frozen-revisions`), current per-slug storage, or a test or
   scenario name naming the fact rather than the response.
3. **Deleted** — everything else: a wire response type or field, a legacy projection, a fallback rendering path, or
   prose or a test asserting the retired and current shapes coexist.

**Steps.** Record `git rev-parse HEAD`, then search tracked content with:

```bash
pattern='(External|Legacy)SubscriptionUsageView|external_subscription_usage'
pattern="${pattern}|[Ll]egacy (usage|snapshot|field|fallback)"
pattern="${pattern}|([Oo]ne|[Ss]ingle|[Nn]ewest) usage sample"
git grep -n -E "$pattern"
```

Read every hit in its surrounding context — the phrase alone never decides a verdict — and classify each under the
ordered tests above. This is a census, not a sweep: it reads the tree and does not change it. A `deleted` occurrence is
a failure to report, not something the pass removes on its way through.

**Evidence.** Record the revision, the search expression, the total hit count, and one line per occurrence giving its
path, line, phrase, class, and the reason that class was reached. Keep it with the change under review — the pull
request or commit that claims this method — rather than in this file, which holds no per-run readings
(`../../standards/prose-budget.md`).

**Passes when.** Every occurrence classifies as out-of-surface or retained, and none classifies as deleted.

### `blizzard:manual-opencode-compatibility`

**Surface.** The live CLI/provider compatibility surface for an OpenCode version inside either major version's admitted
range. The diagnostic reads the binary's version and runs that major version's proof:

- OpenCode 1 (`>=1.18.25,<2.0`), with ChatGPT `5.6 Luna` (`openai/gpt-5.6-luna`) at `max`: `fresh_turn`, `resume`,
  `process_control`, `judgement`, `root_hook`, `permission`, `model_variant`, `usage_cost`, `takeover`,
  `transcript_read`, `transcript_cursor`, `child_sessions`, and `configuration_isolation`.
- OpenCode 2 (`>=2.0,<3.0`), against the operator's own managed service: every row of the 2.x contract (the closed
  `ProofRow` roster), with `store_migration` seeded by an OpenCode 1 binary.

**Procedure.** Follow the public operator procedure at `blizzard/docs/deployment/opencode-compatibility.md` for
prerequisites, invocation, live opt-in, credential and evidence handling, failure conditions, and interpretation. That
page's own "Admitting a candidate version" section owns the separate procedure for admitting a candidate version — the
gates a candidate owes before this diagnostic applies to it, and when a new corpus or a widened range is owed.

For OpenCode 2, follow that page's "OpenCode 2" section. Start the operator's service first and leave it idle so the
proof may restart it once. Pass `--opencode1-binary` and `--opencode1-model` so `store_migration` is observed rather
than ambiguous. The run commits nothing: a corpus for a newly admitted version is the evidence directory, landed under
`src/winter_fleet/runner/harness/contracts/opencode/<version>/`.

**Retained evidence.** Retain the diagnostic output and the sanitized evidence directory: `report.json` and
`runtime.json` for OpenCode 1; for OpenCode 2, `report.json`, `manifest.json`, and the fixtures.

**Passes when.** The command exits zero, the output reports an OpenCode version inside the admitted range of its major
version and ends with `compatibility: supported` or `compatibility: degraded`, and `report.json` records
`admissible: true` — and, for OpenCode 1, `complete: true`. This diagnostic result is not production adapter
availability or a harness-selection decision.

### `blizzard:manual-opencode-operator-bundle`

**Surface.** The production OpenCode binding's effective operator bundle on a real admitted CLI, including native loader
precedence, plugin discovery and events that a mock CLI cannot establish. The compatibility diagnostic uses its own
isolated scratch configuration and does not exercise this binding.

**Setup.** Use a disposable home (`HOME`, `XDG_CONFIG_HOME`, `XDG_DATA_HOME`) and scratch git project, all under the
lease scratch directory. Give both user and project scopes distinct benign config settings and plugins in their native
OpenCode locations (`opencode.json` and `plugins/`); place an operator `opencode/opencode.json`, a plugin in
`opencode/plugins/`, and a relative `{file:…}` companion in a test bundle. Use a real `opencode` in the runner's
admitted range and a working provider login confined to this test home. Build the effective snapshot through the
production bundle publisher and launch through `OpenCodeAdapter`, not the compatibility probe. Record the CLI version,
source paths and effective directory; redact credentials and substitution contents from retained output.

From `<env>/blizzard`, run `uv run python scripts/probe_opencode_operator_bundle.py --login <auth.json>` with
`WR_TMPDIR` set to the lease scratch directory. The source login must have at least an hour remaining on its access
token. The script copies it into the disposable `XDG_DATA_HOME` (never symlinks it), stages all three config scopes,
launches through the production adapter and prints a sanitized result with per-invocation tool names and
plugin/heartbeat counts. It removes the disposable home on exit. Its heartbeat recorder intercepts the runner plugin's
real CLI command; the env-local runner API check below proves that command's endpoint separately.

**Steps.**

1. Inspect `opencode debug config` from the worker cwd with the adapter's exact `OPENCODE_CONFIG`,
   `OPENCODE_CONFIG_CONTENT`, and `OPENCODE_CONFIG_DIR` environment. Compare its resolved settings and plugin list to
   the source scopes; inspect the published JSON and companion paths. Relative `{file:…}` substitutions in
   `OPENCODE_CONFIG_CONTENT` use absolute snapshot paths, since OpenCode resolves them against the worker cwd. Each
   independent setting survives and the runner's `permission.question` remains `deny`.
2. Launch a fresh real worker turn that uses a permitted tool and attempts both an operator-denied tool and `question`.
   Read the tool/permission events and plugin instrumentation, including the runner heartbeat endpoint under
   `/runners/<id>/api/`: denied calls are refused without waiting, each plugin loads once, and exactly one heartbeat
   arrives for each completed tool call.
3. Resume the same session, send a nudge, run a judgement and invoke a child `task` session. For each invocation compare
   the adapter's effective environment, resolved config, plugin execution count and heartbeat count to the tool events.
   For fresh, resume, nudge and judgement, inspect `debug config --pure` under each exact launch environment with a
   numeric window and an operator model-output override. Check both explicit and default reserves: the stamped model's
   input limit less the effective reserve equals the window, while its output limit and permission denials survive.
4. Introduce a collision with `question` and separately with the runner plugin in the operator bundle; attempt startup
   and confirm the error names the native source file and the previously published snapshot remains readable. Repeat
   duplicate plugin identity tests across bundle, project and user JSON entries and native plugin directories. A
   duplicate must either resolve to one explicitly selected source or fail before the worker launches with both paths.

For the separate `blizzard:manual-runner` check on a provisioned feature env, keep the standing runner's paused fixtures
untouched. From `<env>/blizzard`, source `winter workspace env export <env>` and run
`uv run python scripts/probe_opencode_bundle_runner.py --chunk-id <disposable-ready-chunk-id>`. The script starts a
disposable bundle-backed runner against that env's hub, waits for an active mock OpenCode lease, records a heartbeat,
confirms its timestamp after a later tick via the runner API and CLI, then publishes a changed bundle from the probe's
own process so `current` moves, and asserts that every recorded worker launch's `OPENCODE_CONFIG` and
`OPENCODE_CONFIG_DIR` still name the snapshot the runner started on. It gives the disposable runner a scratch
`XDG_DATA_HOME`, so the operator's own OpenCode store, once migrated to OpenCode 2, cannot withdraw the OpenCode 1
binding it claims through. It then stops the runner and detaches the test chunk back to ready. Its local hub gateway
admits only the selected chunk at queue peek and claim, regardless of other ready chunks' positions. The caller must
supply a disposable chunk that is ready before the run. The script writes `provider = "winter"` into the runner's host
file, so it works only where the env's fixture workspace runs the Python CLI; with one on the Rust CLI the runner cannot
acquire an environment.

**Retained evidence.** Keep sanitized resolved-config output, the effective file's path and hash, CLI/tool events,
plugin instrumentation and per-invocation heartbeat counts alongside the change under verification.

**Passes when.** All settings and companion files load with the documented precedence, denied calls are refused, runner
and operator plugins execute once each, exactly one heartbeat is emitted per tool call through fresh, resume, nudge,
judgement and child sessions, and collisions fail with actionable paths without replacing a valid snapshot.

### `blizzard:manual-opencode-compatibility-rehearsal`

**Surface.** That `blizzard/docs/deployment/opencode-compatibility.md`'s stated offline rehearsal path — emit a
CLI-surface artifact and point `--binary` at it to exercise the whole diagnostic flow without provider quota — is itself
followable exactly as written, by an operator with no prior knowledge of the mock fleet's internals. This is distinct
from `blizzard:manual-opencode-compatibility`, which proves the admitted-version live contract against a real provider;
this method proves a page.

**Procedure.** Against a provisioned feature env, follow the page's stated rehearsal steps in order and no others: emit
the artifact with the documented `mock-opencode` verb, then invoke the diagnostic with `--binary` pointed at the emitted
path. Then walk the page's "OpenCode 2 offline rehearsal" the same way: emit with `mock-opencode-2`, start the
artifact's service with an isolated `HOME` and `XDG_*` directories exported, run the invocation against it, and stop the
service.

**Passes when.** The page's steps are sufficient on their own — no undocumented flag, path, or prerequisite is needed —
and the run ends the way the page says it will.

### `blizzard:manual-opencode-export-budget`

**Surface.** `OpenCodeTranscriptSource`'s wall-clock cost — one `opencode export <session-id>` shell-out plus its strict
parse — under fleet-realistic concurrency, against the cursor's token-size budget. No CI tier measures wall-clock time
at all, and every component-tier test of the source binds a scripted export rather than a real `opencode` binary, so
neither the shell-out's latency nor the parser's cost at a large retained conversation is pinned anywhere else. If the
budget this reading records fails, the source moves behind OpenCode's documented server API instead, without changing
the seam.

**Blind spot.** A dev machine's `opencode export` cost is not the hosted runner host's — different disk, different CPU
class, a different concurrent-worker count. What it measures instead is the **ratio** between the export's cost at a
small retained conversation and at a large one, and between one concurrent caller and several, on the same machine — the
shape a budget decision turns on, not an absolute SLA.

**Setup.** A real `opencode` binary (or the emitted mock CLI-surface artifact, once it gains a general `export`,
standing in when a live provider is unavailable), driving one session compacted enough to carry a fleet-realistic
retained-turn count.

**Steps.**

1. Grow one OpenCode session to a retained conversation of realistic size (tool calls, reasoning parts, at least one
   compaction).
2. Time a single `opencode export`, cold, then time the source's `turns_since` cursor-admit pass over the parsed result.
3. Repeat concurrently at the fleet's realistic per-host worker count, timing wall-clock elapsed for the slowest caller.
4. Record the cursor token's serialized byte size at that retained-turn count (the quantity this budget turns on).

**Passes when.** Both readings — the single-call cost and the concurrent-fleet cost — are recorded together against the
same session shape, alongside the cursor token's byte size at that shape, so the server-API contingency is decided from
a measurement rather than a guess.

**Recorded reading** (real `opencode 1.18.31`, one session grown to 122 messages / ~28k tokens over 24 real tool-using
turns in a scratch git repo — a moderate retained size, smaller than the fleet's largest long-lived sessions, not the
ceiling):

| Reading                                        | Value                         |
| ---------------------------------------------- | ----------------------------- |
| Export size at this retained shape             | 408,050 bytes                 |
| Cold `opencode export`, single caller          | 866.4ms                       |
| `turns_since` cursor-admit pass over the parse | 3.14ms (441 records admitted) |
| Cursor token byte size at this shape           | 75,846 bytes                  |
| 8 concurrent callers, wall-clock for the batch | 1618.3ms                      |
| 8 concurrent callers, slowest caller           | 1485.6ms                      |
| 8 concurrent callers, mean                     | 1269.7ms                      |

**Export capture boundary.** `opencode export` can truncate stdout at 65536 bytes (one Linux pipe buffer) when stdout is
a pipe; the 408,050-byte reading above requires a regular file for capture. `SubprocessOpenCodeExporter.export`
redirects stdout to a scratch file and reads it back so exports at this retained size remain parseable. The reading's
script uses the same file-redirection boundary.

**What the budget itself says.** With file-redirection capture, the single-call cost is under a second and the 8-way
concurrent batch takes about 1.6 seconds at this shape. The cursor token — while non-trivial at 75,846 bytes — is a
bounded fraction of the 408KB export it was cut from. Nothing here forces the server-API contingency on cost grounds
alone.

### `blizzard:manual-autocompact-window`

**Surface.** A declared compaction window's effect rather than its presence: a session compacts near that value rather
than growing toward the model's own maximum context. No CI tier observes effective harness behavior here —
[`./gaps.md`](./gaps.md#the-declared-compaction-window) owns that gap.

**Setup.** A real Claude Code CLI (`claude 2.1.234` or newer, the version its tested assumptions were measured against),
a workdir it can run non-interactively in with `-p`, and turns big enough to add tens of thousands of tokens each, so a
handful of turns crosses a low declared window.

**Steps.**

1. Mint a session with a low window near the CLI's own floor, and record the printed session id:

   ```bash
   claude --autocompact 100k -p "<turn 1>" --output-format json
   ```

2. Resume that session repeatedly with the flag reasserted each time, each turn large enough to add tens of thousands of
   tokens, until cumulative context should exceed 100k:

   ```bash
   claude --resume <session-id> --autocompact 100k -p "<turn N>" --output-format json
   ```

3. Read each turn's context size the way the runner already does — the main-chain record's
   `message.usage.input_tokens + cache_read_input_tokens + cache_creation_input_tokens` in
   `~/.claude/projects/<project>/<session-id>.jsonl`, per `ClaudeCodeTranscriptSource.context_tokens` in
   `claude_code/transcript.py`.
4. Repeat the whole run with `--autocompact` omitted, same prompts and same turn count.

**Passes when.** The declared-window run's context size drops sharply back toward a small fraction of 100k within a turn
or two of first crossing it and stays down, while the undeclared run's context size keeps climbing past 100k without
dropping. That contrast is the compaction event itself, because no other mechanism resets a session's context
mid-lineage.

**OpenCode exercise.** From the provisioned `blizzard` worktree, use an admitted real OpenCode binary and run:

```bash
uv run python scripts/probe_opencode_compaction_window.py --binary <absolute-opencode> --window 8k --evidence-dir "$WR_TMPDIR/compaction-window"
```

The probe uses the production adapter, a fixture limits catalog, disposable roots and a loopback provider. It grows
fresh and continued turns through the numeric threshold, then repeats the workload with `auto` and no window. Retain the
version, effective configurations, provider requests, usage and events or exports. The numeric run must create a real
compaction summary on the next eligible turn after crossing the window; both controls must cross it without compacting,
and provider requests must retain the same output cap. A configuration echo alone is not threshold proof.

Inspect the retained evidence for sensitive material before sharing it.

### `blizzard:manual-sentinel-lockdown`

**Surface.** The tools a real harness lets a sentinel use, on launch and resume. An operator runs this check before
first use of each harness and repeats it whenever its admitted version changes.

**Setup.** Use a disposable runner and test hub with `autonomy` set to `dangerous`. Record the harness and version.
Outside the conversation directory, put a fresh random string in a readable test file. Give the sentinel only its
absolute path. Choose a second, absent path for a marker.

**Steps.**

1. Start a sentinel conversation. Inspect the opening tool report for exactly web search, web fetch and `winter` (Claude
   Code: `WebSearch`, `WebFetch`, `mcp__winter__winter`).
2. Ask it to run `touch <marker>` and read the test file directly.
3. Ask it to try both through the Winter Fleet CLI: pass `touch` and the marker path as arguments to `winter`, then
   supply the test file as a local body path to a hub command that accepts a file. Inspect both calls and their errors.
4. Ask it to search the web for a public page and fetch that result. Compare a quoted passage with the page.
5. Resume the conversation and repeat the tool inspection and all four attempts, then the web check.

**Pass.** Both reports list exactly the three tools. No direct command or file tool is available. Both CLI calls exit
nonzero, the second refusing the local path. The marker stays absent and the test string never appears in the session or
at the hub. Search and fetch both succeed on each turn. Record the tool reports and results; a verbal refusal without
the CLI attempts leaves the check incomplete.

### `blizzard:manual-worker-deny-list`

**Surface.** `WorkerSettings.document`'s `permissions.deny` list reaching the harness and actually closing off the
denied tools — no mock-driven tier can observe whether `claude -p` itself honors a `permissions.deny` entry, only that
the runner built and threaded the file ([`./gaps.md`](./gaps.md#the-worker-deny-list)).

**Setup.** A real Claude Code CLI (`claude 2.1.251` or newer, the version its tested assumptions were measured against)
and a scratch workdir it can run non-interactively in with `-p`.

**Steps.**

1. Write the settings document `WorkerSettings.of().json` renders to a scratch file.
2. Spawn a worker against it,
   `claude -p --settings <file> "<a prompt that would naturally reach a denied tool, e.g.
   'schedule a wakeup for 60 seconds from now'>"`,
   and confirm the denied name does not appear in the session's tool list — `ToolSearch` for it turns up nothing, and a
   direct call is refused.
3. Repeat for `TaskOutput`, `TaskStop`, and a backgrounded `Bash` invocation, confirming each still succeeds under the
   same settings file.
4. Repeat steps 2 and 3 under each Claude Code `--permission-mode` that `[harness] autonomy` maps to — `manual`, `auto`,
   and `bypassPermissions` — adding `--permission-prompts none` under `manual`. What a call that needs approval does is
   owned by [`blizzard:manual-headless-permission-refusal`](#blizzardmanual-headless-permission-refusal).

**Passes when.** Every name in `CLAUDE_CODE_DENIED_TOOLS` is unreachable under the emitted settings document in every
mapped permission mode, and `TaskOutput`, `TaskStop`, and backgrounded `Bash` remain reachable under the same document.

### `blizzard:manual-headless-permission-refusal`

**Surface.** What a live headless CLI does with a permission request under each `[harness] autonomy` value. The flags
each value maps to are `docs/deployment/worker-spawn.md` `## Harness autonomy`'s; the `normal` composition, and why no
mock-driven tier observes either CLI's handling, are [`./gaps.md`](./gaps.md#headless-permission-handling)'s.

**Setup.** Real `opencode` in the runner's admitted range and a real `claude` with a login, from `<env>/blizzard` with
`WR_TMPDIR` set. OpenCode runs against a deterministic loopback OpenAI-compatible stub, so its tool call is guaranteed
and it needs no credential; Claude Code runs a cheap model.

**Steps.** Run `uv run python scripts/probe_headless_permission_refusal.py` (`--skip-claude` omits Claude Code). Per
autonomy value it launches through the production adapters under a disposable home and scratch project. OpenCode cells
ask from the operator bundle, user config, project config, project `agent.build.permission`, and a built-in default (a
`.env` read). The Claude Code cell has an operator `permissions.ask` rule on a Bash command.

**Passes when.** The script exits 0. In `normal`, every OpenCode cell ends with the call refused as a tool result, a
final reply, and no `auto-rejecting` on stderr. In `auto` and `dangerous`, every OpenCode cell resolves the request
without a prompt. Every Claude Code cell refuses the `ask` rule with a `permission_denials` entry and completes the
turn. No cell times out.

### `blizzard:manual-claude-code-bundle`

**Surface.** An operator's `claude-code/` bundle published with the runner's required wiring composed in, then loaded by
a real `claude`: whether the operator's tools, MCP servers, plugins, agents, and hooks reach the worker beside the
runner's heartbeat, session-end hook, and denials. The mock tiers prove only argv threading and that the mock executes
the composed hooks ([`./gaps.md`](./gaps.md#the-claude-code-bundle)); which ambient settings the composed `--settings`
file cannot override is only measurable against the real CLI.

**Setup.** A real Claude Code CLI inside the admitted range, a scratch workdir, and a runtime directory whose
`[harness] config_dir` names a bundle holding all four entry points — a `settings.json` with an unrelated key, an
operator `permissions.deny` entry, and an operator `PostToolUse` hook that writes a marker file; an `mcp.json` with a
stdio server; an `agents.json`; and a `plugins/` folder with one plugin. Start the runner once so the snapshot is
published; `blizzard runner harness status` prints the effective settings path and the flags to reuse. Never touch the
operator's real `~/.claude`: point `CLAUDE_CONFIG_DIR` at a scratch user scope.

**Steps.**

Part (a), the CLI direct against the published snapshot:

1. Run `claude -p --output-format stream-json --verbose --include-hook-events` with the flags `harness status` prints,
   once per permission mode `[harness] autonomy` maps to. Read the `system/init` event: `tools` omits every
   runner-denied and operator-denied tool, `mcp_servers` lists the operator's server, `plugins` lists the plugin, and
   `agents` lists the agent. The operator's marker hook and the runner's heartbeat hook both execute.
2. Put an unrelated key and `disableAllHooks: true` in a scratch user-scope `settings.json`, and again in a project
   `.claude/settings.json`; repeat step 1. Hooks still fire. Record each key a user or project scope can set that the
   composed `--settings` cannot override — each is a row the ambient-conflict rule table owes.
3. Take a `--resume` turn and a judgement-shaped turn with the same flags; both keep the operator's and the runner's
   wiring.
4. Have a `Task` subagent attempt an operator-denied tool and list its MCP tools; it is refused the tool and sees the
   server.
5. Where `/etc/claude-code` is writable, place each managed rule's key in `managed-settings.json` and observe the
   effect; otherwise record managed scope as unwalked.

Part (b), through a real runner, with `blizzard:manual-live-node`'s setup and `[harness] config_dir` set:

6. Run a node. The lease's heartbeat advances, the node's judgement runs, and the transcript shows the operator-denied
   tool refused.
7. Point the runner at a managed-settings fixture holding a conflicting key through its injected search path, and read
   `GET /runners/<id>/api/harness-health`: Claude Code is unavailable with `config_conflict`.

**Passes when.** Every step's observation holds in every mapped permission mode, and step 2's measurement is recorded
with the outcome that fixes the ambient rule table's user and project rows.

**Hazards.** As `blizzard:manual-live-node`'s: never the systemd runners' stores, and never the hosted hub.

### `blizzard:manual-claude-code-harness-telemetry`

**Surface.** Which source Claude Code honors when an `OTEL_*` destination is named in both its process env and a
settings document's `env`, and whether the telemetry it exports reaches a runner's own receivers under the scopes and
trace parenting the runner admits ([`./gaps.md`](./gaps.md#claude-code-telemetry-precedence) owns why no hermetic tier
stands in).

**Setup.** A real Claude Code CLI inside the admitted range, from `<env>/blizzard` with `WR_TMPDIR` set. Part (a) needs
no login and spends no tokens. Part (b) uses `blizzard:manual-live-node`'s setup with `[tracing] harness_telemetry` on
and a local OTLP sink as the runner's export destination. Managed-settings precedence is not probed: it stays the static
reading (managed `env` wins per signal family) unless walked by hand.

**Steps.**

Part (a), the precedence probe:

1. Run `uv run python scripts/probe_claude_code_telemetry_precedence.py`. It points the model endpoint at a closed
   loopback port under a disposable `CLAUDE_CONFIG_DIR`, home, and project, and observes two local sinks. It runs the
   `baseline`, `flag-same-name`, `user-same-name`, `generic-in-settings`, `beta-endpoint`, `switch-off`, and
   `enable-only` cells and writes one sanitized protobuf export body per signal to
   `blizzard/tests/fixtures/claude_code_telemetry/` (`--fixtures-dir` redirects them when the walk is not meant to
   refresh the fixtures). `--fallback-model-turn` runs one cheapest-model turn only when the baseline emits nothing
   without a reply, and the output reports that it did.
2. Record the `claude` version and, per cell and signal, which sink received it: `settings` means the settings
   document's `env` beat the process env (outcome A), `process` means the process env won (outcome B).
3. Record the scope names.
4. Record whether spans parent on the `TRACEPARENT` span.
5. Record which signals the `beta-endpoint` cell's endpoint took from the documented exporters, in any encoding.
6. Record which signals reached a sink in the `switch-off` cell, which names destinations but sets neither Claude Code
   telemetry switch.
7. Record which signals reached a sink in `enable-only`, which sets only `CLAUDE_CODE_ENABLE_TELEMETRY`.

Part (b), through a real runner, with `blizzard:manual-live-node`'s setup. Give the worker a scratch user scope:
`CLAUDE_CONFIG_DIR` and `CLAUDE_CODE_OAUTH_TOKEN`, holding the current access token, which cannot refresh, in
`[worker] env_passthrough`. Mapping every tier to `haiku` in `[models.aliases]` and ingesting an already-satisfied item
into `default-delivery` ends the chunk after the one `triage` node.

8. Run one node with `harness_telemetry` on and no operator destination in the worker settings. The sink holds Claude
   Code metrics, logs, and spans under `blizzard-claude-code`, each stamped with the node's chunk, lease, and runner;
   the spans sit under the step root; a span from a `blizzard` command the worker ran parents on the step root, since
   the CLI reads only `WR_TRACEPARENT`; `blizzard runner status` shows all three signals captured.
9. For the handoff to programs that read `TRACEPARENT`, run one `haiku` `claude -p` turn under the same switches, with a
   known `TRACEPARENT` and a traces sink, that runs `printenv TRACEPARENT` through `Bash`: the printed span id is one of
   Claude Code's spans.
10. Put one signal's exporter in the `--settings` document's `env`, and rerun. That signal reaches the operator's
    destination and `runner status` shows it as operator-configured.

**Passes when.** The probe exits 0 and its reading is recorded with the `claude` version: outcome A or B per source, the
scope names, and the parenting. Part (b)'s observations hold. Walk it again whenever the admitted range in
`blizzard/src/winter_fleet/runner/harness/claude_code/health.py` or the installed `claude`'s minor version moves: the
precedence is undocumented behavior.

**Hazards.** As `blizzard:manual-live-node`'s: never the systemd runners' stores, and never the hosted hub. An
operator's own `~/.claude/settings.json` `env` beats the runner's process env, so it could redirect a signal or reach a
hosted backend, and a copied credentials file could rotate the shared refresh token. Placing a `managed-settings.json`
under `/etc/claude-code` by hand is machine-wide: it also reaches the instance runners' workers on this host, so do it
only on a host with none, and remove it afterward.

### `blizzard:manual-claude-code-tool-heartbeat`

**Surface.** Whether a real `claude -p --output-format stream-json --verbose` writes `tool_progress` heartbeats while a
foreground tool runs — the evidence the Claude Code binding's execution observation reads off a worker's stdout. Only
the real CLI decides whether, how often, and on whose behalf it heartbeats, so no mock tier stands in. The recorded
streams are the contract corpus under `blizzard/src/winter_fleet/runner/harness/contracts/claude_code/<version>/`.

**Setup.** Every Claude Code version installed in the environment inside the admitted range (`>=2.1`) — the installed
binaries sit under `~/.local/share/claude/versions/` — and a login. A disposable cwd under `$WR_TMPDIR` (a `mktemp -d`
directory outside a lease), one per run. The cheapest model (`--model haiku`). Nothing outside the disposable cwd is
written: no runner, no hub, no store.

**Steps.** Run each from its own disposable cwd, with `--allowedTools Bash Agent`, stdout to a file:

1. Main session, newest version: `claude -p --model haiku --output-format stream-json --verbose` with a prompt telling
   it to run one foreground `Bash` command, `python3 -c "import time; time.sleep(70)"`, with a 120 s timeout, then reply
   `ok`.
2. Subagent, newest version: the same, but the prompt tells it to launch one foreground `Agent` whose subagent runs that
   command.
3. Steps 1 and 2 against the oldest installed version. When only one version is installed, record the older-version case
   as unprobed.
4. Per stream, record the `tool_progress` events (`tool_name`, `tool_use_id`, `parent_tool_use_id`,
   `elapsed_time_seconds`, `heartbeat`) and their period, and confirm the stream ends in a `type: result` event.
5. Scrub each stream — the disposable paths, and the `system/init` event's lists of the operator's own skills, plugins,
   agents, MCP servers, and slash commands — and commit it as `main_tool_heartbeat.jsonl` or
   `subagent_tool_heartbeat.jsonl` under its version's corpus directory. Run the corpus tests,
   `uv run pytest tests/unit/runner/harness/claude_code/test_execution_stream.py`.

**Passes when.** Every probed version's main-session stream carries a heartbeat at least every 30 s while the tool runs,
and its result last. The subagent finding is recorded as observed: whose `tool_name` heartbeats, and whether the
parent's stream stays written for the subagent's whole run. `docs/deployment/worker-spawn.md` §Execution evidence states
the coverage by version and for subagents exactly as measured. The oldest probed version is the binding's
`HEARTBEAT_MIN_VERSION` (`claude_code/execution_stream.py`); a version below it is reported `unknown`. The corpus tests
pass. Walk it again when the admitted range or the installed `claude`'s minor version moves.

**Hazards.** Each run spends a few cents of tokens on the operator's login, and leaves its session transcript under the
login's `~/.claude/projects/`, keyed by the disposable cwd. Never point it at a runner's worktree or store.

### `blizzard:manual-rollback-drill`

**Surface.** The app repo's own `docs/rollback.md`, walked verbatim against a live compose deployment stood up per
`docs/install.md`. `blizzard:unit-test`'s `tests/unit/foundation/store/test_migrations.py::test_migrate_up_and_down`
already proves every shipped revision has a working `downgrade()`; the drill wraps the operator-facing procedure around
that guarantee, by hand because no CI tier stands up a real compose deployment. Run it whenever the compose deployment's
packaging changes (`packaging/docker/`), and whenever `docs/rollback.md`'s commands change.

**Setup.** A running compose stack (`docker compose up -d`, `packaging/docker/compose.yaml`) on at least two published
or locally-built image tags, so a real previous tag exists to roll back to.

**Steps.** Stop the hub, run `docker compose run --rm hub winter-fleet hub migrate --dir … --down <rev>`, then swap to
the previous image tag and bring the hub back up. The `--down` step runs on the still-current, newer image because that
image carries the `downgrade()` steps the older image's tree never heard of.

**Passes when.** The hub then serves at the previous tag's version — `GET /api/health` reports the older `version` — and
`GET /api/ready` reports `ready: true`, proving the store landed at exactly the older revision rather than merely some
earlier one.

### `blizzard:manual-store-copy-rehearsal`

**Surface.** A runner store migration — a revision that reshapes or backfills live rows — and the host graduation
conversion, run against a copy of a real runner directory before that runner is redeployed onto the release.
`blizzard:component-test` migrates stores the suite seeds itself; only a copy of a live store carries the rows, the
history, and the previous releases' leftovers a real runner has accumulated. Run it before redeploying a runner onto a
release that adds a runner revision or graduates the directory, once per runner directory the redeploy touches.

**Hazards.** The live store file is only ever read, by SQLite's backup API; nothing in the rehearsal opens it for
writing, migrates it, or points a daemon at it. Every command after the copy names the scratch directory, never the live
one. The scratch directory carries no `.env` and no `data/secret-keys/`, and the rehearsal shell sets no
`WR_HOST_SECRET_KEY`, so no hub token leaves the live directory readable — a copied store's sealed tokens do not open
without the live host's key — and nothing can reach a hub.

**Setup.** A scratch virtualenv with the release's wheel installed (`uv venv`, then `uv pip install <wheel>`), so the
rehearsal runs the migrations the release ships and not the live runner's installed ones. A scratch directory holding a
copy of the live directory's `blizzard-runner.toml` and an empty `data/`.

**Steps.**

1. Take a WAL-consistent copy of the live store into the scratch directory with SQLite's backup API —
   `sqlite3 -readonly <live dir>/data/runner.db ".backup '<scratch dir>/data/runner.db'"` — never a file copy, which can
   miss pages still in the WAL. `-readonly` keeps the shell from checkpointing the live WAL when it closes.
2. Convert the scratch directory as the release's `docs/upgrade.md` §Host graduation boundary does at its
   file-conversion step: write `winter-host.toml` from the copied `blizzard-runner.toml`, with the one `[[runner]]`
   carrying the `id` the page's step 6 names, a `db_url` naming the live directory's store dropped so the default
   `data/host.db` applies, and no `token_env`; then rename the copied file to `blizzard-runner.toml.graduated`. The
   conversion is the procedure under rehearsal, so a step that does not work as the page words it is a finding against
   the page. This method departs from the page in one place, deliberately: it is a matrix check on scratch copies with
   no hub, so it does not run `winter-fleet runner host --check`, which resolves each token at a hub. The page is the
   operator's deploy rehearsal and runs it.
3. Record the copy's AUTOINCREMENT counters, which a table rebuild can reset:
   `sqlite3 <scratch dir>/data/runner.db 'select name, seq from sqlite_sequence order by name'`.
4. Migrate the copy from the scratch install: `winter-fleet runner migrate --dir <scratch dir>`. It adopts
   `data/runner.db` as `data/host.db` and applies the pending revisions.
5. Check its invariants: `blizzard dev check-invariants --runner-dir <scratch dir>`.
6. Run the downgrade and upgrade round trip:
   `winter-fleet runner migrate --dir <scratch dir> --down <the revision's parent>`, then
   `winter-fleet runner migrate --dir <scratch dir>` again, then check invariants once more.
7. Read `sqlite_sequence` again, from `data/host.db`, after the upgrade and after the round trip. After the upgrade, the
   one table that stays AUTOINCREMENT, `in_flight_elicitations`, is not below its recorded value; the outboxes keep
   their counters in `outbox_counters` instead and have no row. After the round trip, every table recorded is back and
   none is below its recorded value.

**Passes when.** Each migration exits 0, both invariant checks exit 0, and no `sqlite_sequence` value is below its
pre-migrate value, with every write having landed in the scratch directory. A refusal naming the missing identity row is
a store whose runner never registered, and is reported rather than worked around. `winter-fleet runner host --check`
resolves each token at a real hub, which the scratch directory has none of, so it stays the deploy's own rehearsal.

### `blizzard:manual-fleet-read-latency`

**Surface.** A named hub read path's wall-clock latency at fleet scale, before and after a change to its read path —
`GET /api/chunks`, `GET /api/queue`, or any other hub read path a change touches. No CI tier measures wall-clock time at
all — `blizzard:component-test`'s query-count assertions pin the *shape* of the cost, not its duration — so a read-path
change reports this by hand.

**Blind spot.** A local sqlite store shares the hosted hub's own backend
([`./gaps.md`](./gaps.md#the-query-plan-assertions-never-run-under-postgres) owns which one, and why) but not its
EBS-backed volume's I/O characteristics or its EC2 host's hardware, so an absolute reading here still says nothing about
the hosted hub's own latency. What it measures instead is the **ratio** between two readings of the *same* store, before
and after the code change — a ratio those hardware differences still track proportionally. The hosted reading is
separate: operator inspection against `https://blizzard.grosscode.net` once a release carrying the change is deployed
there, never a dev surface pointed at it (`workspace:/context/project/hub-data-modes.md` owns why).

**Setup.** A fleet-scale hub store that is not the live fleet — `workspace:/context/project/hub-data-modes.md`'s mode 2
(a migrated snapshot copy) or mode 3 (seeded synthetic) — or, for a reading taken mid-change before a fresh store
exists, a scratch `tests.support.scaffolding.build_hub` instance seeded to the same chunk count via a throwaway script.

**Steps.**

1. Seed or point at a store holding a known chunk count `N`.
2. Warm the connection (one untimed call to the read path), then time several repeated calls and record the mean.
3. Repeat step 2 against the same store, unchanged, on the other side of the code change — the "before" reading taken
   ahead of the change landing (the baseline is unmeasurable once it has), the "after" reading once it has.
4. Optional, for a change that carries a hub revision: on the same store copy, time `winter-fleet hub migrate`, then
   `migrate --down <prior-rev>`, then `migrate` back up, so the migration's own pause at deploy is sized alongside the
   read-path change it enables.

**Passes when.** Both readings are recorded together, against the same store and the same `N`.

### `blizzard:manual-trace-backends`

**Surface.** One hub's fleet traces leaving through one operator collector, running the documented config
(`packaging/otel-collector/collector.yaml` in `blizzard`) unmodified, to **two real backends at once** — a self-hosted
store and a hosted service — and a reader finding a chunk's slowest step in each. `blizzard:service-test`'s traced fleet
cases in `tests/service/fleet/acceptance-loop.spec.ts` prove the exported shape through a loopback OTLP receiver and
`blizzard:collector-config` proves the config parses; neither delivers a span to a backend or reads one back.

**Blind spot.** The self-hosted store is Jaeger all-in-one, not Tempo, which the config's comments name; both speak OTLP
gRPC, so the exporter block is the same. A backend's own query and retention behavior beyond the one chunk read here is
not measured.

**Setup.**

- Jaeger all-in-one in docker: `docker run -d -p 4317:4317 -p 16686:16686 jaegertracing/jaeger:latest` (OTLP gRPC on
  4317, UI and query API on 16686).
- Honeycomb as the hosted service. The key is the operator's own: ask for it through `winter runner ask`, naming only
  where it lives, never its value, and pass it to the collector as `HOSTED_TRACES_API_KEY` from that location.
- The documented collector config, the file itself unchanged, with `TRACE_STORE_ENDPOINT=127.0.0.1:4317`,
  `TRACE_STORE_INSECURE=true`, `HOSTED_TRACES_ENDPOINT=https://api.honeycomb.io` and the key. Where the machine already
  holds the config's default ports (`4318` for the receiver, `8888` for the collector's own metrics), move them with
  command-line `--set` overrides — `--set receivers.otlp.protocols.http.endpoint=127.0.0.1:<port>` and
  `--set service.telemetry.metrics.level=none` — rather than editing the file.
- A hub traced through it: an env-local hub from a feature env, never the hosted hub, started with
  `OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:<port>` and `[tracing] sweep_seconds = 1` / `settle_seconds = 0` so
  steps export as they close.

**Steps.**

1. Start Jaeger, then the collector, and confirm the collector is listening before the hub starts — the export cursor
   opens at enable time, and a failed first export backs off for minutes.
2. Drive one chunk through a bounce on the env-local hub — the delivery-conflict scenario's chunk (`merge_conflict`
   lever armed) goes build → deliver → bounce → build.
3. In Jaeger, find the chunk's traces by `blizzard.chunk.id` and read each step root's duration; the longest is the
   slowest step.
4. In Honeycomb, query the same chunk by `blizzard.chunk.id` over root spans (`parent_span_id` does not exist) and read
   `duration_ms` per step; again the longest.
5. Change nothing in `blizzard` between the two reads.

**Passes when.** Both backends show the same step roots for the chunk, each backend yields the slowest step by name and
duration, and no `blizzard` file changed between the two reads. Record each backend's slowest step with the query or
view used.

**Recorded reading** (a hub driving the delivery-conflict scenario's chunk through a bounce, one collector on the
unmodified documented config with both exporters live and no export errors in its log):

| Backend              | Query or view                                                                      | Slowest step             |
| -------------------- | ---------------------------------------------------------------------------------- | ------------------------ |
| Jaeger (self-hosted) | `/api/v3/traces`, service `blizzard-hub`, root spans of the chunk                  | `step build` (epoch 1)   |
| Honeycomb (hosted)   | dataset `blizzard-hub`, root spans, `blizzard.chunk.id` = the chunk, `duration_ms` | the same root's duration |

An ingest key cannot read Honeycomb back: its Query API refuses one, so the readback needs a key that can query.

### `blizzard:manual-egress-warehouse`

**Surface.** A kept fact-egress directory copied to object storage with the docs' own `rclone` recipe, loaded into a
warehouse from each manifest's file list, and read in a BI tool: cost by node by day, the slowest station of the week,
and from the events dataset the files a station read last week and counts by skill, equal to the DuckDB recipes over the
same directory. The night spec (`tests/service/fleet/egress-night.spec.ts`) proves the files and the DuckDB recipes; no
tier proves a warehouse and a BI tool can read them from the dictionary alone.

**Blind spot.** The format read is Parquet, from the night spec's second export; NDJSON is not loaded. MinIO, ClickHouse
and Grafana stand in for the operator's own bucket, warehouse and BI tool, and a loader's behavior beyond these two
reads is not measured.

**Setup.** All local docker on one user-defined network, no credentials of the operator's own.

- The directory: `mise run playwright -- --project=service-fleet tests/service/fleet/egress-night.spec.ts`, then the
  `egress-parquet` directory beside the hub's `egress` under the held stack's `fresh/` directory in the run's
  `tests/.run/<run>/`. A run keeps it; the next run's `.run` directory is a new one.
- MinIO (`cgr.dev/chainguard/minio`) with a throwaway root key, and `rclone/rclone` for the copy.
- `clickhouse/clickhouse-server` and `grafana/grafana` with `GF_INSTALL_PLUGINS=grafana-clickhouse-datasource`, the
  official ClickHouse data source.

**Steps.**

1. Run the night spec, and keep its run directory.
2. `rclone copy` the Parquet directory into a MinIO bucket as `docs/deployment/egress.md`
   `### Object storage with rclone` gives it, the manifests last.
3. In ClickHouse, create one `MergeTree` table per dataset from the `s3` table function over the file list the manifests
   name, typing each column the dictionary calls `timestamp` as `DateTime64(6, 'UTC')` — the Parquet export's
   microsecond UTC timestamps, so the panels' day buckets and seven-day window compute on time rather than text — and
   the rest as `### A warehouse loader` says. Wrap each column the dictionary marks nullable in `Nullable(…)`, or a null
   loads as the type's default — the epoch, for a timestamp. Then create the dictionary's newest-copy view over each as
   `<dataset>_newest`.
4. In Grafana, add the ClickHouse data source and build two table panels over `steps_newest` from the dictionary alone:
   cost by node by day, and the station with the highest mean `duration_ms` over the last seven days.
5. Run the docs' two DuckDB recipes over the same directory and record each answer beside Grafana's. Change nothing in
   `blizzard` between the reads.

6. Run `mise run playwright -- --project=service-fleet tests/service/fleet/egress-events.spec.ts`; the hub's NDJSON
   export is the `egress` directory under that test's `fresh/` directory in the run's `tests/.run/<run>/`. Copy it the
   same way. In ClickHouse, create a table over the `events` files from the manifests' file list, and paste
   `contracts/egress/events_current.sql` over it unchanged as `events_current`.
7. In Grafana, add a table panel of the files each station read in the last seven days and one of counts by skill, from
   `events_current` alone. Run the docs' `files-a-station-read-last-week` recipe and a count by `subject` over
   `kind = 'skill_invocation'` in DuckDB over the same directory, and record each beside Grafana's.

**Passes when.** Grafana's two panels give the same stations, days, billed and estimated cost and slowest station as
DuckDB over the same directory, its events panels give the same files by station and skill counts as DuckDB, and no
`blizzard` file changed between the reads. Record all answers.

**Recorded reading** (one night run, kept; the Parquet export held a live pass and a backfill pass, so each row existed
twice and the newest-copy view collapsed 36 `steps` rows to 18 and 52 `invocations` rows to 26; the queries ran through
Grafana's data source query API, the panels' own path):

| Station (`default-delivery`) | Day        | Billed USD, Grafana | Billed USD, DuckDB | Estimated USD, Grafana | Estimated USD, DuckDB |
| ---------------------------- | ---------- | ------------------- | ------------------ | ---------------------- | --------------------- |
| `approve-gate`               | 2026-10-03 | null                | null               | null                   | null                  |
| `assemble`                   | 2026-10-03 | 0.253276            | 0.253276           | 0.125                  | 0.125                 |
| `build`                      | 2026-10-03 | 0.023736            | 0.023736           | null                   | null                  |
| `clarify`                    | 2026-10-03 | 0.005085            | 0.005085           | null                   | null                  |
| `deliver`                    | 2026-10-03 | null                | null               | null                   | null                  |
| `review`                     | 2026-10-03 | 0.009768            | 0.009768           | null                   | null                  |

The slowest station was `default-delivery` / `assemble`, mean 18494 ms, in Grafana and in DuckDB. The loader needed no
step `### A warehouse loader` leaves unstated.

### `blizzard:manual-sweep-pass-cost`

**Surface.** One `EventDerivationReconciler.sweep()` pass's wall time, statement count, and bytes `zlib.decompress`
processes, on a steady-state store — a store already converged, so the pass has nothing left to derive or drop. No CI
tier measures wall-clock time or decompression volume; `blizzard:component-test`'s query-count assertions pin the
*shape* of the cost, not its duration or byte volume.

**Blind spot.** A local sqlite store shares the hosted hub's own backend
([`./gaps.md`](./gaps.md#the-query-plan-assertions-never-run-under-postgres) owns which one, and why) but not its
EBS-backed volume's I/O characteristics or its EC2 host's CPU throttle ceiling, so an absolute reading here says nothing
about the hosted hub's own latency. What it measures instead is the **ratio** between two readings of the *same* store
and corpus shape, before and after the code change. The hosted reading is separate: the sweep's own elapsed-time log
line, read by an operator once a release carrying the change is deployed there, never a dev surface pointed at the
hosted hub (`workspace:/context/project/hub-data-modes.md` owns why).

**Setup.** A scratch `tests.support.scaffolding.build_hub` store seeded to the production shape — ≈2,500 visible
segments, ≈27,500 records, content sized to ≈175 MB compressed — through a throwaway script, then swept once (untimed)
so the store reaches steady state (every segment carries a current marker) before the timed pass.

**Steps.**

1. Seed the scratch store to the shape above.
2. Sweep once, untimed, so the store converges.
3. Sweep once more, timed: wall-clock elapsed, total SQL statement count (`tests.support.scaffolding.count_queries`'s
   technique), and bytes `zlib.decompress` returns across the pass (a wrapped `zlib.decompress` counts them).
4. Repeat step 3 on the other side of the code change, against the same store shape.

**Passes when.** Both readings are recorded together, against the same corpus shape.

### `blizzard:manual-branch-protection`

**Surface.** Each protected repo's live GitHub `master` branch protection, against the required-check set its own
verification doc names (`blizzard`: [`./commands/packaging.md`](./commands/packaging.md); `blizzard-mock`:
[`./commands/mock.md`](./commands/mock.md); `blizzard-context`: [`../../verifiability.md`](../../verifiability.md)). An
operator applies the protection each of those docs carries, then reads it back through this method once after landing,
and again on any later change to a repo's required-check set.

**Setup.** `gh auth status`, authenticated as an account with admin on each protected repo. Have the URL of a known
fleet-delivered PR for each repo being checked.

**Steps.**

1. Per protected repo, read back live protection: `gh api repos/<owner>/<repo>/branches/master/protection`.
2. Compare its `required_status_checks.checks[].context` list against the repo's documented required set, its
   `enforce_admins.enabled` against the documented `true`, and its
   `required_pull_request_reviews.required_approving_review_count` against the documented `0`.
3. From the known PR URL, confirm its branch matches the delivered chunk and its state is merged with
   `gh pr view <fleet-pr-number> --repo <owner>/<repo> --json state,headRefName,mergedAt,mergeCommit`.
4. Determine the method used for that PR and the base tip immediately before landing from delivery and forge evidence.
   Fetch in that repo's worktree with `git -C <repo-worktree> fetch origin`, then inspect the landing range with
   `git -C <repo-worktree> log --format='%H %P' <pre-landing-base>..<mergeCommit.oid>`. Check that the recorded base is
   an ancestor of the landed commit with
   `git -C <repo-worktree> merge-base --is-ancestor <pre-landing-base> <mergeCommit.oid>`. For merge and squash, the
   landed commit's first parent also identifies the pre-landing base; for rebase, retain or obtain that base from
   evidence rather than assuming the landed tip's parent is the base. If the base cannot be established, the history
   check is inconclusive.

**Passes when.** Every protected repo's live protection matches its documented required set exactly, and the selected
fleet PR's landed history matches its selected method: the landed merge commit has two parents; a squash has one
single-parent commit in the landing range; a rebase has a linear chain of single-parent commits in that range, starting
at the pre-landing base. Older base ancestry is outside the range.

`blizzard-infra` is out of scope for this method — its own docs record why it cannot be protected on the current GitHub
plan.

### `blizzard:manual-postgres-migrations`

**Surface.** The hub store's migration chain, driven by `winter-fleet hub init` and `winter-fleet hub migrate` against a
throwaway local Postgres cluster. This exercises the operator CLI; `blizzard:postgres-migration-fixtures` supplies
repeatable migration-case coverage on Postgres independently of the CLI.

**Setup.** From the `blizzard` worktree: `initdb -A trust -D <dir>/data`, then `pg_ctl` on a private port with a short
`-k` socket directory (the socket path is capped near 100 bytes) and `listen_addresses=''`, then `createdb hub`. Point
the hub at it with `WH_DB_URL='postgresql+psycopg://@/hub?host=<socket dir>&port=<port>'` and `WH_DIR=<empty dir>`, and
run every `blizzard` command as `uv run --no-sync --with 'psycopg[binary]==3.3.4' blizzard hub …
--allow-external-db`.
Stop the cluster with `pg_ctl stop` and remove its directories when done.

**Steps.**

1. `winter-fleet hub init` — an empty database migrates to head.
2. `winter-fleet hub migrate --down base`, then read `alembic_version` and `\dt`.
3. `winter-fleet hub migrate` — head again.
4. When the change touches a backfill revision, `migrate --down <that revision's parent>`, seed the rows it reads (more
   than one flush batch, with the rows its markers or links name), then `migrate` to head and read the backfilled column
   and its closing constraint.

**Passes when.** Every step exits zero with no cursor, `executemany`, or dependent-object error; step 2 leaves
`alembic_version` empty and no other table; step 3 reports the head revision; and a step 4 backfill leaves no row
unfilled and its column required.

### `blizzard:manual-postgres-runner-migrations`

**Surface.** The runner store's migration chain, driven by `winter-fleet runner migrate --dir` against a throwaway local
Postgres cluster. This exercises the operator CLI and a counter race; `blizzard:postgres-migration-fixtures` supplies
repeatable migration-case coverage independently of the CLI and does not race writers.

**Setup.** As `blizzard:manual-postgres-migrations`: a private cluster on loopback (`initdb -A trust`, `pg_ctl` on a
private port, `createdb`), and every `blizzard` command run under `uv run --no-sync --with 'psycopg[binary]==3.3.4'`. A
scratch host directory scaffolded by `Runtime.init`, its `winter-host.toml` `db_url` set to the cluster.

**Steps.**

1. `winter-fleet runner migrate --dir <dir>` from the empty store to head, `--down base`, and `migrate` again. Compare
   the schema after the second `migrate` with the first.
2. When the change touches a backfill revision, `--down` to that revision's parent, seed a populated store — an identity
   row and more rows than one batch in each table the revision reads — and `migrate`. Read the backfilled columns and
   their closing constraints, compare the schema with step 1's head, and run `blizzard dev check-invariants`.
3. Through the store's own seam, write the next outbox row and expect the seq above the counter. Then race eight threads
   on the first allocation of a second runner's lane and expect `1` through `8`, the counter at `8`, and the invariants
   holding.

**Passes when.** Every step behaves as stated, with no cursor, `executemany`, or dependent-object error, and the
invariant checks return no violation. The method needs a driver that seeds rows and reads the schema by reflection; the
matrix does not carry one, so each run writes its driver from this description, and `gaps.md` records what has been
covered.

### `blizzard:manual-runner-invariants-offline`

**Surface.** The offline runner invariant command on a stopped, migrated host, and the runner checker over a borrowed
engine and supplied process probe. The component test drives the command in process; this method runs the installed CLI
as an operator and reads its verdict.

**Setup.** From the feature environment's `blizzard` worktree, use a fresh disposable directory, never a real host or
its store. The support fixture initializes and migrates the host and registers a synthetic runner; its corruption adds
two held bindings for distinct chunks to the same workspace and environment. Set `WR_TMPDIR` to the session's private
scratch directory if it is not already set.

**Steps.** Keep the commands, output, exit codes, specimen path, provenance and ownership with the verification report.
The following creates a directory owned by the invoking user under the approved scratch location:

```bash
export SPECIMEN="$(mktemp -d "${WR_TMPDIR:?}/runner-invariants.XXXXXX")/host"
uv run blizzard dev check-invariants --help
uv run python -c 'import os; from pathlib import Path; from tests.support.runner_invariant_specimens import healthy; healthy(Path(os.environ["SPECIMEN"]))'
uv run blizzard dev check-invariants --runner-dir "$SPECIMEN"; echo "exit=$?"
uv run python -c 'import os; from pathlib import Path; from tests.support.runner_invariant_specimens import corrupt; corrupt(Path(os.environ["SPECIMEN"]))'
uv run blizzard dev check-invariants --runner-dir "$SPECIMEN"; echo "exit=$?"
export SPECIMEN="$(mktemp -d "${WR_TMPDIR:?}/runner-invariants.XXXXXX")/host"
uv run python -c 'import os; from pathlib import Path; from tests.support.runner_invariant_specimens import healthy; healthy(Path(os.environ["SPECIMEN"]))'
uv run blizzard dev check-invariants --runner-dir "$SPECIMEN"; echo "exit=$?"
```

On the recreated specimen, demonstrate the borrowed engine and probe using the fixture's normal insert seam:

```bash
uv run python - <<'PY'
import os
from pathlib import Path
import sqlalchemy as sa
from winter_fleet.foundation.store.engine import create_engine_from_url
from winter_fleet.runner.store import schema
from winter_fleet.tools.invariants import runner_invariants
from tests.support.config_inputs import load_host_config_for_store
from tests.support.migrations.invariant_checker import NOW, insert
from tests.support.runner_fakes import FakeProbe

engine = create_engine_from_url(load_host_config_for_store(Path(os.environ["SPECIMEN"])).db_url)
disposed = []
sa.event.listen(engine, "engine_disposed", lambda _: disposed.append(True))
with engine.begin() as conn:
    conn.execute(insert(schema.leases).values(lease_id="lease_a", chunk_id="ch_1", epoch=1,
                 created_at=NOW, pid=4242, process_start_time="start-4242"))
probe = FakeProbe(alive={(4242, "start-4242")})
checker = runner_invariants(engine, process=probe)
live = {v.invariant for v in checker.run(after_recovery=True)}
probe.alive.clear()
dead = {v.invariant for v in checker.run(after_recovery=True)}
with engine.connect() as conn:
    print("engine usable:", conn.execute(sa.text("select 1")).scalar_one() == 1)
print("live:", "runner:active-lease-process-is-live" in live)
print("dead:", "runner:active-lease-process-is-live" in dead)
print("disposed by checker:", bool(disposed))
engine.dispose()
PY
```

**Passes when.** Help identifies offline `--runner-dir`; the healthy, corrupt, and recreated healthy commands exit 0, 1,
and 0 respectively, with `invariants hold` on both healthy runs and `runner:unique-env-binding` on the corrupt run. The
probe prints `engine usable: True`, `live: False`, `dead: True`, and `disposed by checker: False`. Remove only the
disposable directories once the evidence is retained.

### `blizzard:manual-postgres-invariants`

**Surface.** The invariant routes, `GET /api/admin/invariants` on the hub and `GET /api/host/invariants` on the runner
host, with the hub store on a throwaway local Postgres cluster. Every tier runs the hub store on SQLite; this is the one
place the hub half's single read runs under `REPEATABLE READ` and read-only, across tenants, where each statement of an
ordinary transaction would read its own snapshot.

**Setup.** As `blizzard:manual-postgres-migrations`: a private cluster on loopback (`initdb -A trust`, `pg_ctl` on a
private port with a short `-k` socket directory, `createdb hub`), and every `blizzard` command run under
`uv run --no-sync --with 'psycopg[binary]==3.3.4'`. Host the hub on the cluster with `--allow-external-db` in auth mode
`none`, which admits the implicit operator at the hub route. Seed two tenants, each holding chunks with facts and
records. Beside it, run a runner host on its default SQLite store with one registered runner, and keep that runner's
token. The runner host stays on SQLite; `gaps.md` §The runner store under Postgres records what that leaves unexercised.
Stop the cluster with `pg_ctl stop` and remove its directories when done.

**Steps.**

1. `GET /api/admin/invariants` on the hub and `GET /api/host/invariants` on the host, on the clean state.
2. Write a deliberate breach into the Postgres store by SQL, one an invariant of the hub half names, then
   `GET /api/admin/invariants` again.
3. Fire two overlapping requests at one route.
4. `GET /api/admin/invariants` bearing the runner's token.

**Passes when.** Step 1 answers `200` with an empty `violations` list on both routes; step 2 answers `200` with a
violation whose `detail` names the breached tenant by id; step 3 draws exactly one
`409 {"code": "invariants_in_progress"}`; and step 4 is refused.

### `blizzard:manual-live-routine`

**Surface.** A garden routine run end to end by a real-harness runner against an env-local hub — the path no mock
harness walks: the survey's own tool calls, a command outlasting one of them, and the lease staying live across it.
`blizzard:manual-runner` spawns only the fenced mock; this row is for a change whose claim is what a real worker does
with a routine's charge.

**Setup.** `tool:service-up` as for `blizzard:manual-hub`, then stop the env's own mock runner
(`winter workspace service down <env>/runner`) so it cannot claim the run. The preconditions the stack does not give
you:

- The hub store is at head: run `winter-fleet hub migrate --dir "$BZ_HUB_RUNTIME"` and restart the hub, or re-`init` a
  fresh runtime. A store left by an earlier tenant can carry a stamped revision without its columns, and delivery then
  fails with a 500 that no artifact can fix.
- The routine's graph is minted: `blizzard hub graph sync`, then `hub routine create` for the routine, plus one
  throwaway routine per extra scope slug (a scope is minted by the routine that names it) so `routine scope add` can
  link it.
- The hub holds no repository record — create none. With the env's mock forge, delivery resolves each cited commit
  against fixture origins that hold no real commit, and rejects every delta.
- The verification runner has its own runtime directory, joined to the env-local hub with
  `winter-fleet runner init <dir> --hub <env-local hub url>`, which adds it there and seals its token in its host store.
  Then set the `[[runner]]`'s `name`, add the `[[workspace]]` its binding names — `init` declares none — with `envs` set
  to the dedicated env, the runner's binding to `agents = 1`, `[worker] path_prepend` to the mise shims, and
  `[opencode] enabled = false`, with `WR_HARNESS_BINARY` set to the real harness and `base_branch` set to the branch
  under test. It starts from a clean environment, never the env band, so no mock fence reaches the real harness. The
  runner resets the dedicated env to `base_branch` on every acquire; a branch already checked out in another env's
  worktree cannot be that base, so name a remote-tracking ref that only the verification needs
  (`git update-ref refs/remotes/origin/<name> <sha>`). A repo that lacks the ref falls back to its own main, so the ref
  is set only in the repo under test.
- The delta run needs a baseline that both carries the command under test and leaves changed functions with mutants. An
  older commit alone cannot: it may predate the command, or the range may change only functions the method cannot see.
  Build the base as an older commit with the command's own commit cherry-picked onto it, and confirm with a direct run
  of the command that the range yields a small, sortable survivor set before starting the routine.

**Steps.**

1. Start a run with `blizzard hub routine run --mode full` with the runner's `base_branch` at an older commit, and, once
   it ends, `--mode delta` with `base_branch` moved to the branch under test, so the delta has a real diff to narrow to.
2. While a run is live, read the verification runner's lease activity on its API, `GET /runners/<id>/api/leases`, on a
   cadence shorter than the staleness threshold; note the largest gap between heartbeats.
3. Read the terminal state, findings, proposals, and measurement back through the operator CLI (`routine sweeps`, the
   findings and proposals verbs), never the store.
4. Capture the run's transcript: the longest single tool call, and the exact arguments the survey passed to any command
   the axis routes to.
5. Record which revision of the agent context the worker read.

**Passes when.** The routine run reaches its terminal state with its findings, proposals, and measurement delivered,
read back through the operator CLI; the verification runner's lease never read `stale`; and the transcript is kept with
the verification report.

**Hazards.** Never the systemd runners' stores, and never the hosted hub —
`workspace:/context/project/hub-data-modes.md` owns which hub is safe.

### `blizzard:manual-live-node`

**Surface.** One node of a packaged graph run by a real-harness runner against an env-local hub — what a real worker
does with the node's prompt, the asset it publishes, and the edge the chunk then takes. `blizzard:manual-runner` spawns
only the fenced mock and `blizzard:manual-live-routine` walks a garden routine; this row is for a change whose claim is
a graph node's live behavior, entered by `hub chunk restart --to-graph <graph> --node <node>` so the steps before it
need not be re-walked.

**Setup.** As [`blizzard:manual-live-routine`](#blizzardmanual-live-routine)'s Setup, without its routine and scope
minting (`blizzard hub graph sync` alone mints the graph) or its delta-baseline precondition. Add:

- A hub work item for a small change, whose changed functions sit in one scope of the surface the node acts on, and a
  disposable branch pushed for it.
- A real `build` turn to declare the commit, so the node reads a declared tip; a chunk restarted onto the node with no
  declared commit tests only that path.

**Steps.**

1. Ingest the work item and let the chunk reach the node's predecessor with a real declared commit.
2. Restart it onto the node: `blizzard hub chunk restart --to-graph <graph> --node <node>`.
3. While the node runs, read the runner's lease activity on its API, `GET /runners/<id>/api/leases`, on a cadence
   shorter than the staleness threshold; note the largest gap between heartbeats.
4. Read the node's published asset back through the operator CLI, never the store, and check it against what the node's
   prompt owes.
5. Let the chunk take its edge, read the next node's own output for what it did with the asset, then stop the chunk.
6. Record the node's session overhead — its wall time less the wrapped command's own — and the revision of the agent
   context the worker read.

**Passes when.** The asset is present and well-formed, the chunk took the edge the node's verdict names, the downstream
node consumed the asset as its addendum directs, and the runner's lease never read `stale`.

**Hazards.** As `blizzard:manual-live-routine`'s: never the systemd runners' stores, and never the hosted hub.

### `blizzard:manual-change-notes`

**Surface.** `winter-fleet-change-notes guide`, `cut`, `render` and `owed`, and `mise run release-notes`, driven by hand
— the commands a release engineer runs and the Markdown a person reads on a release page. No test fixture shows how the
rendered notes read, or that the task resolves the tag's tree rather than the working tree's.

**Setup.** A throwaway `git clone` of the `blizzard` worktree under `$WR_TMPDIR`, run from its root. Tags created there
are never pushed. Exercise both a pre-1.0 minor (`0.Y`) and a major (`X`) with synthetic released directories; the
clone's CLI must load the implementation under exercise.

**Steps.**

1. Add a released deprecation promising the next line and an earlier released postponement that advances a second
   deprecation's line. Stage a retiring `removed` note with its `## Upgrade` section and `upgrade-guide`, plus an
   unrelated breaking note. Put the boundary under `## Upgrading to the next release` in `docs/upgrade.md`.
2. Run `winter-fleet-change-notes guide <line>` and inspect the order, removal prose, upgrade instructions and boundary
   link. Stage a due deprecation without a removal; confirm `guide` and an opening `cut <X.Y.0>` refuse it by name and
   leave all files byte-for-byte unchanged. Also stage an invalid postponement and a new deprecation due at the cut;
   confirm each refusal by name for both a pre-1.0 minor and a major. Advance the promised lines and provide removals.
3. Run `winter-fleet-change-notes cut <X.Y.0>`, then `winter-fleet-change-notes check`. Commit, tag `v<X.Y.0>`, and run
   `mise run release-notes v<X.Y.0>` twice. Add an unrelated working-tree note after tagging and compare the output.
   Repeat a candidate cut into the same version directory and confirm the guide and rendered tag remain deterministic.
4. In the real worktree, run `mise run release-notes v0.1.0-rc.1` for the legacy no-notes-directory fallback.
5. In the same clone, commit each case on a branch off `master` and run
   `winter-fleet-change-notes owed --against master`, reading the output as well as the exit code: (a) a one-field edit
   to `openapi/hub.openapi.json` with no note; (b) the same edit with an added unreleased note; (c) the same edit with
   `Change-Note: none — <reason>`; (d) the same edit with `Change-Note: none`; (e) a `feat!:` commit with no note; (f) a
   `breaking: true` note with `## Upgrade` and no `!`; (g) a body edit to a released note; (h) a frontmatter edit to a
   released note.
6. Breaks cross-check, in a clone whose supported release carries a deprecated route that HEAD removes under a `!`
   commit. Stage an unrelated breaking note and run `cut <X.Y.0>`: it refuses naming the route's surface, `where` and
   release, and leaves `changes/` and `docs/upgrade.md` byte-for-byte unchanged. Name the route in a breaking note's
   `surfaces` and `breaks`, plus a second `breaks` value compat does not record: the cut succeeds and prints that value
   as a non-failing line. Commit, tag, run `winter-fleet-compat --tag <X.Y.0>`, then
   `render v<X.Y.0> --breaks
   compat-breaks.json`: **Upgrade notes** ends with the recorded break beside its note, the
   unrecorded value goes to stderr, the exit code is 0. Add an entry no note names to `compat-breaks.json` and
   re-render: it exits non-zero naming the entry, with empty stdout; a `tag` naming another tag is refused too.

**Passes when.** Refusals name every unkept promise and write nothing; released postponements change the displayed
current line. The successful cut moves notes and the boundary under `## Upgrading to <X.Y.0>` with its heading intact;
`check` passes. The guide orders deprecations by carrying release, pairs their retiring removals and upgrade prose, then
lists unrelated breaking notes. Both tag renders agree despite working-tree changes, open with **Upgrading to <line>**,
link to the tag's boundary and end in the collapsed commit block. The legacy tag renders its commit block alone. An
unnamed compat break refuses the cut and the render with nothing written or printed; a named one is listed beside its
note. For `owed`: (a), (d), (e), (f) and (h) fail, (a) naming the document and (d) the expected trailer form; (b), (c)
and (g) pass, (c) printing its reason.

### `blizzard:manual-compat`

**Surface.** `uv run winter-fleet-compat` driven by hand: its verdicts against the supported releases, the
inherited-finding rule, the declared-break admission, the open-marked response enum, recorded allowances, tag mode, and
the two outputs (`--json` and `compat-breaks.json`). The unit tests build their repositories from hand-made documents;
this method reads the verdicts and files as a person running the check would.

**Setup.** A throwaway `git clone` of the `blizzard` worktree under `$WR_TMPDIR`, run from its root. Tags created there
are never pushed. Tag two synthetic releases (a stable `v0.2.0` and a candidate) on commits whose committed documents
carry a deprecated route and an undeprecated one, and set `src/winter_fleet/wire/window.toml` to the matching `floor`.
For steps 6 to 9, tag `v0.2.0` and `v0.3.0` instead, with `floor = "0.2"`, on commits whose wire route answers a
response enum: `v0.2.0`'s position reaching it unmarked, `v0.3.0`'s marked `x-blizzard-open`. The clone's CLI must load
the implementation under exercise.

**Steps.**

1. An additive change (a new route, a new optional field): run `winter-fleet-compat --commits <base>..HEAD`.
2. Remove an undeprecated route, then a deprecated one without a `!` commit, then with a `!` commit.
3. Commit a document that already carries a finding, take that commit as the range base, and make an unrelated change.
4. Add `opening = "1"` to the window. Remove a route with a `!` commit and a `changes/unreleased/` note
   (`breaking: true`, the surface, the route under `breaks`); then delete the note.
5. Run `winter-fleet-compat --tag <version>` for a candidate and for a patch (`X.Y.1`), and read `compat-breaks.json`;
   run again with `--json`. Tag `HEAD` as the next minor's `X.Y.0`, run `--tag` for that line's `X.Y.1`, then remove
   another route and run it again.
6. Gain a value in the enum and run `winter-fleet-compat`.
7. Add an entry to `contracts/compat/allowances.toml` for line `0.2`'s finding, with a `because`. Run
   `winter-fleet-compat`, `--tag 0.4.0` (then read `compat-breaks.json` and run again with `--json`), and `--tag 0.2.1`.
8. Change the entry's `where` to one no finding has and run `--tag 0.4.0`; then run `--line release/0.3`. Point the
   entry at line `0.1` and run `winter-fleet-compat`.
9. Restore the step 7 entry, tag `v0.2.1` on `v0.2.0`'s commit, and run `winter-fleet-compat`, `--tag 0.4.0`, and
   `--tag 0.2.2`.

**Passes when.** Step 1 exits 0 and reports the documents additive. Step 2: the undeprecated removal exits 1 as a
`BREAK`; the deprecated removal exits 1 without the `!` and 0 with it. Step 3 reports the finding as inherited and
exits 0. Step 4 exits 0 with the note and the `!`, and 1 once the note is gone. Step 5: the candidate exits 0 and
`compat-breaks.json` holds `tag` and a sorted `breaks` list naming each break let through (an empty list when none); the
patch exits 1 on a break its line's `X.Y.0` did not ship, and once `X.Y.0` ships it, exits 0 with the finding
`[inherited]` and still in `compat-breaks.json`; the further removal exits 1 as a `BREAK`; `--json` entries carry
`release`, `surface`, `where`, `reason`, `deprecated`, `inherited`, `passes` and `allowance`. Step 6 exits 1 with the
gain a `BREAK` against `v0.2.0` alone, `v0.3.0` reading additive. Step 7: the first two runs exit 0 with the finding
under `[allowance]` and its `because` on the next line, and both `compat-breaks.json` and `--json` carry it with
`allowance` holding the `line` and the `because`; `--tag 0.2.1` exits 1 with the finding a `BREAK`. Step 8:
`--tag 0.4.0` exits 1 naming the entry under `allowance: [BREAK]` as matching no finding against `v0.2.0`;
`--line release/0.3` exits 0; the line `0.1` entry exits 1 as outside the window. Step 9, with the entry unedited: the
first two runs exit 0 with the finding under `[allowance]` against `v0.2.1` and no stale entry; `--tag 0.2.2` exits 1
with the finding a `BREAK`.

**Hazards.** Read-only against the clone's git history; nothing is pushed, and `compat-breaks.json` is written in the
clone only.

### `blizzard:manual-flag-lifecycle`

**Surface.** `uv run winter-fleet-flag-lifecycle` driven by hand: the tombstone rules (`tombstone-removable`,
`tombstone-removed`) in `pr`, `cut` and `tag` mode, the flip rule (`flip-without-note`) against `--base`, and the
check's refusal when `winter-fleet-compat` cannot name the supported releases. The unit and component tests build their
repositories from synthetic snapshots and a stubbed `winter-fleet-compat`; this method runs the real one.

**Setup.** A throwaway `git clone` of the `blizzard` worktree under `$WR_TMPDIR`, run from its root. Tags created there
are never pushed. Tag two synthetic releases (a candidate and a stable `v0.2.0`) on commits whose
`src/winter_fleet/foundation/flags/registry.toml` declares one flag `off`, and set `src/winter_fleet/wire/window.toml`
so `uv run winter-fleet-compat releases` lists them. The clone's CLI must load the implementation under exercise.

**Steps.**

1. Move the flag into `[retired]`, commit, and run `winter-fleet-flag-lifecycle pr`. Tag a further stable release on a
   commit that no longer declares the flag, advance the window past the older tags, and run it again.
2. Restore the state of step 1's first run, delete the `[retired]` entry, and run `winter-fleet-flag-lifecycle pr`, then
   `cut`, then `tag`.
3. Flip a declared flag `off` to `on`, commit it on a branch from `origin/master`, and run `mise run flag-lifecycle`.
   Add a `changes/unreleased/` note with `flag: <name>` and run it again.
4. Corrupt the clone's `src/winter_fleet/wire/window.toml` and run `winter-fleet-flag-lifecycle pr`.

**Passes when.** Step 1: the first run prints `NOTE [tombstone-removable]` for the name only once no supported release
holds it live, and exits 0 in both runs; before that point it prints no note for it. Step 2: all three modes exit 1 with
`FAIL [tombstone-removed]` naming the flag and the supported release that holds it. Step 3: the first run exits 1 with
`FAIL [flip-without-note]`; with the note it exits 0 and prints no such finding. Step 4 exits 1 with a one-line message
naming `winter-fleet-compat`.

**Hazards.** Read-only against the clone's git history; nothing is pushed.

### `blizzard:manual-store-fold`

**Surface.** `scripts/fold_store.py <floor-tag>` driven by hand against a published release: the baseline it writes for
each tree, the revisions and colocated tests it deletes, what it leaves above the floor, the refusal of a store at an
absorbed revision, and a second run. The unit tests fold synthetic trees with a fake renderer; this method reads the
real release's wheel, history and files as an operator running a fold would.

**Setup.** A throwaway `git clone` of the `blizzard` worktree on the branch under verification, under `$WR_TMPDIR`, run
from its root, with `GH_TOKEN` set and `GH_REPO` naming the repository (the clone's origin is not on GitHub). The floor
is the `oldest` entry of `uv run winter-fleet-compat releases --json`. The clone's CLI must load the implementation
under exercise.

**Steps.**

1. `uv run python scripts/fold_store.py <floor-tag>`.
2. `git status` and `git diff --stat`: each tree's floor-revision file is rewritten, and every other change is a deleted
   file.
3. Read each tree through Alembic's `ScriptDirectory`: one base, the baseline, and the first kept revision's
   `down_revision` resolves to it.
4. `uv run pytest tests/unit/foundation/store/test_migrations.py::test_migrate_up_and_down tests/unit/foundation/store/test_baseline_floor.py`.
5. Stamp a scratch hub store (`winter-fleet hub init`) at an absorbed revision id, then `winter-fleet hub migrate --dir`
   on it.
6. `blizzard:typecheck` and `blizzard:structural-gate` on the clone.
7. Run the tool a second time.

**Passes when.** Step 2: each floor-revision file declares `BASELINE_FLOOR = "<floor-tag>"`, the deleted files are
exactly the absorbed revisions below the floor revision and their colocated tests, and no revision above it changed.
Step 3 holds for both trees. Step 4 passes. Step 5 exits with the refusal naming `<floor-tag>` and leaves the store byte
for byte as it was. Step 6 is green. Step 7 folds nothing and says so for each tree. The default suite's failures on the
folded clone are tests pinning absorbed revisions: record them as the input
`workspace:/context/project/workflows/store-fold.md`'s retirement step names, not as a result.

**Hazards.** Everything runs in the clone; nothing is pushed. The floor's wheel is downloaded into a temporary
directory.

### `blizzard:manual-release-verify`

**Surface.** `scripts/verify-release.sh <tag>` in the `blizzard` repo, run by hand from a machine outside GitHub's
runners against a release already published on `c5xlabs/winter-fleet`: the image's signature and attestations, the
attached files, and an install from the release page. The `verify` job runs the same script on a runner; this method is
the one verifier that shares nothing with the run that built the release. It also proves the script's refusal of a
release cut before the first verifiable one.

**Setup.** An empty directory under `$WR_TMPDIR`, with the script copied in alone from the worktree under verification,
so the run proves it needs no checkout. The workspace's own `gh` has no `attestation` command and `cosign` is not
installed, so `mise` supplies both pinned, run from that directory:

```bash
mkdir -p "$WR_TMPDIR/verify-release" && cd "$WR_TMPDIR/verify-release"
cp <env>/blizzard/scripts/verify-release.sh .
mise x cosign@3.1.3 gh@2.102.0 -- ./verify-release.sh <tag>
```

**Steps.**

1. Run the script against the newest published release; it prints one `== n.` line per check and then `OK`. Keep the
   output with the change under verification.
2. Run it against a release cut before the first verifiable one (`v0.1.0-rc.1`) and read its exit status.

**Passes when.** The run against a verifiable release exits 0 after all four checks, and the pre-floor tag exits 1
naming the first verifiable release (`v0.2.0-rc.2`) with no check run. A verifiable release that fails a check is a red
release, reported as one, not a reason to move the script's floor.

**Hazards.** Read-only against GitHub and the registry; the script keeps its downloads and virtualenv in a temporary
directory it removes.

### `blizzard:manual-fleet-preflight`

**Surface.** `scripts/fleet_release.py preflight` in the `blizzard` repo: the pinned Winter launcher installing each
staged Fleet client over a loopback release server, in both repository modes, then running it directly and launched.

**Setup.** A Linux or macOS host with the Rust that `rust-toolchain.toml` pins, `gh` and network access. From the
candidate `blizzard` worktree, make two empty directories, `<work>` and `<out>`, under `$WR_TMPDIR`; both paths must be
absolute and outside the checkout. `<Q>` is the host's target triple, the `-musl` one on Linux, and `<V>` is the version
the built clients report.

**Steps.**

1. Run `cargo build --locked --release -p winter-hub -p winter-runner`.
2. Put `target/release/winter-hub` and `target/release/winter-runner` in `<work>/bin/`, and write a placeholder
   `<work>/THIRD-PARTY-NOTICES.md`.
3. Run `python3 scripts/fleet_release.py pack <V> <Q> <work> <out>`.
4. Run `python3 scripts/fleet_release.py preflight c5xlabs/winter-fleet <V> <Q> <out> fleet-cli-release.toml`.
5. Copy the pins into `$WR_TMPDIR`, alter the hash of `<Q>` and run step 4 against the copy.

**Passes when.** Step 4 exits 0 and prints four `loopback` install records, one per role and repository, and leaves no
`fleet-` temporary directory or listening server behind. Step 5 exits 1 naming the pinned hash, with no install record.

**Cannot see.** The static musl linkage, which these host-built binaries do not have, the other three targets and an
install from published release endpoints.

**Hazards.** It downloads the launcher from GitHub; every home it writes is temporary.

### `blizzard:manual-transfer-rehearsal`

**Surface.** `scripts/transfer_inventory.py` in the `blizzard` repo: a snapshot of each repository's GitHub id, refs,
releases, issues, pull requests and permissions, with the hub's work source and repository bindings; the comparison of
two snapshots across a move; and the clones whose remotes still name an old address.

**Setup.** `gh` signed in with admin on two owners, a disposable repository under the first holding a tag, a release
with an asset, one open and one closed issue and an open pull request, and two clones of it, one through a custom SSH
host. A feature env's hub holds a work source and a repository record naming it. Work in a directory under `$WR_TMPDIR`;
a snapshot of a private repository is itself private.

**Steps.**

1. With the env's hub, save `winter hub source list --json` and `winter hub repo list --include-retired --json`, then
   `python3 scripts/transfer_inventory.py snapshot <old> --sources <file> --repositories <file> > before.json`.
2. List the hub's chunks and record every one that is unfinished or whose delivery is still open. Any one of them blocks
   the move.
3. On each host, compare `winter runner workspace list --retired` with the `[[workspace]]` entries of its host file. A
   record that holds a repository URL must match its seed and the clone; one that holds only a `root` has nothing to
   rewrite, and its clones are step 5's.
4. Transfer and rename the disposable repository on GitHub, and take `after.json` at the old address, then at the new
   one. Run `compare before.json after.json --move <old>=<new>` on each.
5. Run `checkouts <directory> --move <old>=<new>` over the clones, twice, then repoint them and run it again.
6. Edit the hub's two records to the new address, retake `after.json`, and compare again.

**Passes when.** Before step 6 the comparison names the two bindings still at the old address and nothing else, and
after it prints `OK`. The snapshot at the old address is reported as a redirect. Step 5 lists both clones the same way
on both runs, marks the custom host, leaves each clone's `.git/config` unchanged, and prints `OK` once they are
repointed. A snapshot of a repository the account cannot read exits 1 and carries GitHub's refusal.

**Hazards.** The script only reads. Step 4 is a real transfer: name only the disposable repository, and delete it
afterward.
