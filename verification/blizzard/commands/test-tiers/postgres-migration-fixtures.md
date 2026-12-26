# `blizzard:postgres-migration-fixtures` detail

<!-- rumdl-disable MD001 -->

The migration-fixtures proof spoke of [`../test-tiers.md`](../test-tiers.md). Read
[`../../../blizzard.md`](../../../blizzard.md) first for the command inventory.

### blizzard:postgres-migration-fixtures

`mise run postgres-migration-fixtures` runs the complete shipped hub and runner migration test trees with both backends
and retired revisions included. A census reconciles collected cases and their expected backend executions, including
explicitly classified exceptions, and tallies the passed cases per store and backend. The second pass runs only
`store_backends` cases outside those trees. Both passes refuse skipped backend cases and run even when the first fails.
The census requires both complete trees without selection. `BLIZZARD_TEST_POSTGRES_URL` names a disposable Postgres
server whose role may create and drop databases; `blizzard/docs/ci.md` carries the local procedure. Missing
prerequisites end the session with a usage error, never a skip.

The fixture proofs check database isolation, requested revision stamps and cleanup after a case raises. Migration cases
exercise their own seeded scenarios subject to their census classifications. The command does not prove invariant routes
or concurrent writers.

**Where it runs.** `.github/workflows/migration-backends.yml` runs both passes against a `postgres:16` service: on a
pull request that changes a path `scripts/migration-paths-changed.sh` identifies, enforced by the required
`store baseline (blizzard:store-baseline)` check; daily; and on demand. It is not in `blizzard:gate`. The default suite
runs on SQLite; other Postgres proofs have their own CI triggers and scope. For timing evidence, see
`blizzard/docs/ci.md` §Migration fixtures on SQLite and PostgreSQL.
