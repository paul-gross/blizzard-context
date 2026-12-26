# Rust Fleet client checks

<!-- rumdl-disable MD001 -->

From the [matrix](../../blizzard.md), see [commands](../commands.md) for other tiers. Run from Blizzard with rustup on
PATH; `rust-toolchain.toml` pins Rust, rustfmt and Clippy. For comparisons provision the Python CLI and use Node from
mise.toml. `scripts/fleet-cli-setup` builds the Winter launcher from the commit pinned in `scripts/fleet_setup.py`:
point `WINTER_SOURCE` at a local Winter git repository containing it, or let setup fetch it. With
`BLIZZARD_FLEET_PINNED_LAUNCHER=1` it installs the published launcher that the root `fleet-cli-release.toml` pins
instead, which needs network access to GitHub releases and no Winter source. For full checks provision sibling
blizzard-mock too and run `npm ci` under `tests/`. Use only synthetic sessions and disposable loopback fixtures.

### fleet-cli:bootstrap

`cargo test --workspace --all-targets` compiles both role targets and generated bindings and executes Rust unit tests.
Require zero failures. It does not exercise launcher or service behavior. It includes the `context` catalog checks:
source validation over fixtures, rendering, coverage pins and marked command examples validated against each role's
grammar without running them.

Run `cargo test --locked --offline -p fleet-cli-domain` for pure client policies and use cases; the domain/adapter split
is owned by [Rust client homes](../../../architecture/system-shape/fleet-wire.md#rust-client-homes). The full gate
checks Cargo metadata for new dependencies or a domain build script. Test operation ordering with fake ports, including
failures before token rotation or a state change.

### fleet-cli:launcher-pins

`python3 scripts/fleet_release.py launcher-pins fleet-cli-release.toml` checks the root Winter launcher pins against
live GitHub. It needs network access and a `gh` that has `attestation verify`, authenticated through `gh auth login` or
`GH_TOKEN`: that command refuses anonymous calls. `GITHUB_TOKEN`, when set, also raises the REST rate limit.

It requires that the pinned tag peels to the pinned commit and has a published release, that the pinned run is a
successful tag run of `release.yml` at that commit and that for every target the archive's bytes, its `.sha256`,
`sha256.sum` and the pin agree. Build provenance of the archive and both checksum sources must name that run's latest
attempt, the one that pushed and published. Exit zero prints the run URL, the commit and the four archive digests; keep
them with a pin change.

It never extracts or runs a download, so it cannot show that the launcher supports the role overrides. That is
[`blizzard:manual-fleet-preflight`](../manual.md#blizzardmanual-fleet-preflight)'s.

### fleet-cli:release-evidence

The native packaging evidence lives only in GitHub Actions: `.github/workflows/client-packages.yml` on a pull request
that changes a packaging input, and every tag run, whose `release.yml` calls it. No local command substitutes for it.
Each run's install record is
`(run URL, commit, V, Q, role, launcher version, R, mode, archive SHA-256, direct and launched
results)` with mode
`loopback` or `published`, printed as an `install record` JSON line and written to the job summary only after every
check for that role passed.

| Evidence for | Require                                                                                                                                                                                                                                                                                       |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Pull request | Four successful `client-packages (Q)` jobs, a successful `client-packages collect` reporting eight checked pairs and 8 loopback records for each of `paul-gross/blizzard` and `c5xlabs/winter-fleet`                                                                                          |
| Marked tag   | Four successful `client-packages (Q)` jobs with their 8 loopback records per repository, `build` collecting exactly the eight pairs, publication, the verifier, four successful `client-install (Q)` jobs, 8 published records for the tagged repository and `blizzard:manual-release-verify` |
| Unmarked tag | The original release verification only                                                                                                                                                                                                                                                        |

Each expected `(mode, R, Q, role)` has exactly one record whose run, commit, version and archive digest match the run
and its checked bundle. A skipped, cancelled or failed target, a missing record or a rerun that reuses another run's
artifacts is no evidence. Before the repository transfer also require a successful public Blizzard cut and no pending
promotion on any line: record each outstanding candidate's same-commit promotion or the maintainer's decision to set it
aside, keep tag, run URL, commit, verified assets, published records and disposition with the delivery evidence, then
repeat installation from the first official cut without overrides.

### fleet-cli:slice

`./scripts/fleet-cli-check slice` builds locked clients, runs Clippy and Rust tests, runs `c5xlabs/winter`'s
`cli-conformance.py` on each built client with nothing skipped, and compares scripted peers for both roles. The script
is fetched at a pinned commit and refused unless it matches its pinned digest; move both pins together.
`tests/fleet-cli/examples.py` runs every command example through its built client against a closed port; none may
exit 2. Append `hub` or `runner` for a change confined to that role. Shared or uncertain changes need both. Require
matching calls, effects, streams and exits; this omits real servers. With `hub` in scope,
`tests/fleet-cli/fleet_session.py` checks which credential a session the fleet launched sends, and on Linux that it
opens no stored sign-in. `tests/fleet-cli/context.py slice` reads every `context` topic and refusal with service,
tracing and worker variables aimed at a peer that must see no request.

### fleet-cli:full

`./scripts/fleet-cli-check full` adds formatting, independent generation, packaging, handoff and CI routing checks and
real service acceptance. Require 205 Hub and 60 Runner commands, 62 hidden aliases and 22 exclusions. `refusals.py`
compares each non-session spelling with Click on a refused operation or local validation error. `successes.py` checks
467 successful command and output-mode cases. Both run in every slice. `admin_commands.py` checks login and logout with
a synthetic browser callback. The service tests exercise all four Python/Rust client pairings through ingestion, claim,
questions, resumption, artifact staging and completion. Host packages do not establish minimum OS support.
`context.py full` packages each role alone, follows every advertised topic directly and through the launcher outside the
checkout with an empty `PATH`, compares bodies with their Markdown and rebuilds after a source edit. With only the hub
client installed it writes `connection`'s eager entry and binding into a workspace outside the checkout, follows
advertised routes from the root through `connection` and `work/inspect` to `delivery`, then runs the one
`read-only-fixture` example against a controlled hub, which must see a single tenant-scoped `GET` for a chunk of the
bound project. Without a binding it stops at the guide's setup request; a launcher missing either client refuses and
installs nothing. A runner-only host follows `workers` onward with no hub client or lease.

For binding changes, follow `commands` in `projects/{hub,runner}-cli/bindings.json` to the pinned method, path and
operation ID in `operations`. The build generates a port for each concept and a request shape and response contract for
each bound operation. `adapters` records the named convenience calls. `legacy_empty_object` names the bodyless
operations where Click still sends `{}`. `compatible_read_schema` lets the two older config exports use the same decoder
as `/api/config/export/complete`. `older_peer_omits` names, per response model, each field a supported older peer does
not send: the client reads it as absent, while the OpenAPI document keeps it required. Check that only a plain 404
triggers the legacy request. A typed or legacy-coded refusal must stop the export.

Use `Client::with_transport` to exercise command bindings, credentials and decoding in memory. The Hub
`authority_tests.rs` fixture checks that unbound and malformed requests never reach `Transport::send`. Keep URL
encoding, Unix socket and streaming checks on scripted HTTP peers: the in-memory transport bypasses `http.rs`.

Runner enrollment deliberately adds a registration read before the token-rotating POST. `successes.py` compares that
read against `runner get` and the remaining exchange against Python enrollment. `work_commands.py` verifies that refusal
of the read prevents the POST. Host enrollment is POST-only.

Without `--project`, `garden-proposal create`, `routine create` and `scope create|get|edit|enable|retire` deliberately
read the tenant's projects first and call the only one's route, where Python calls the route that names no project.
`successes.py` and `refusals.py` compare those calls through `PROJECT_LOOKUP` in `inventory.py`;
`automation_commands.py` verifies that none or several projects prevent the call.

For manual dispatch, run `./scripts/fleet-cli-setup`, then `target/debug/winter-hub status --help` and
`target/debug/winter-runner start --help`. In a temporary home set `XDG_CACHE_HOME` and `XDG_CONFIG_HOME` to empty
subdirectories. Run `./scripts/fleet-cli-package hub` and `./scripts/fleet-cli-package runner` with that cache. Set
`[versions]` in the temporary working directory's `.winterrc` with each role set to the package version printed by
setup. From there use the absolute path of `target/fleet/launcher/debug/winter` with `hub status --help` and
`runner start --help`. Expect direct and launched usage prefixes respectively, exit zero and no service access.
`--version` names the binary either way. `target/fleet/launcher/debug/target-triple` reads the host triple, and each
package lands under `versions/<role>/<version>/<that triple>/`.

For a change to setup or packaging, repeat this with `BLIZZARD_FLEET_PINNED_LAUNCHER=1`, starting with `target/fleet/`
removed. Expect the triple to be the host's release target (`*-unknown-linux-musl` on Linux, a static binary), no Winter
source under `target/fleet/`, and a second setup that downloads nothing and leaves the launcher unchanged. Then, without
the variable, expect the host triple again, and with `target-triple` deleted expect `fleet-cli-package` to refuse.
`gate.yml`'s `repo-checks` job runs in this released mode on a pull request.

On clean runners follow `upper-tiers.yml`: check out Blizzard and resolve sibling blizzard-mock with `resolve-mock-ref`,
use Python 3.12, uv and Node from mise.toml and configure a synthetic git name and email for fixtures. From Blizzard
run:

```sh
uv sync
(cd ../blizzard-mock && uv sync)
(cd tests && npm ci)
rustup show active-toolchain
./scripts/fleet-cli-setup
```

Repeat per job. From Blizzard, select `service/{hub,runner,fleet}/fleet-cli.spec.ts` individually with
`mise run playwright -- --project=service-ROLE service/ROLE/fleet-cli.spec.ts`. Run for N from 1 through 6:

```sh
mise run playwright-shard -- --project='service-*' --project=harness --project=harness-auth \
  --project=harness-runner --project=harness-actions --shard=N/6
```

Require each case once. For `isolation-cross-check.yml` run:

```sh
export CI=1
report_dir=tests/test-results
report="$report_dir/report.json"
mise run playwright -- --project='service-*' --workers=4
mkdir -p reports/declared reports/raised
cp "$report" reports/declared/
BLIZZARD_ISOLATION_RAISE=1 mise run playwright -- --project='service-*' --workers=4
cp "$report" reports/raised/
node tests/harness/scripts/cross-check.ts reports/declared/report.json reports/raised/report.json
```

Require both suites green and the same passing cases. A missing report fails. For a scoped reproduction append the three
spec paths to each Playwright invocation.
