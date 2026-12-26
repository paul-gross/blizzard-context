# `blizzard:postgres-uow-concurrency` detail

<!-- rumdl-disable MD001 -->

The focused Postgres concurrency proof spoke of [`../test-tiers.md`](../test-tiers.md). Read
[`../../../blizzard.md`](../../../blizzard.md) first for the command inventory.

### blizzard:postgres-uow-concurrency

`uv run --extra postgres python scripts/check_hub_uow_postgres.py` includes the optional Postgres driver and requires
`BLIZZARD_UOW_POSTGRES_URL` naming a Postgres server whose user may create and drop databases. The command creates and
force-drops a uniquely named scratch database through `tests/support/migrations/store_backends.py`; do not point it at a
server on which that privilege is inappropriate. Missing prerequisites fail, never skip.

Two independent database connections request the same chunk rows in opposite order, then the same keyed locks in
opposite order. A test-only tenant-open guard allows concurrent writers; the proof observes the second backend blocked
by the first at the decision lock and checks both complete in canonical order. A separate run checks contention with the
production tenant guard. Scratch tables on this first database contain only the guard and locking columns.

The decision-lock cases include disjoint dependency declarations and declare, group, delete, and release pairings in
both relevant orders. They prove the shared dependency key contends even when chunk rows are disjoint; a production
tenant-guard run also covers group against release. These lock-set proofs do not execute the domain operations.

A second scratch database is migrated to the head revision, so foreign keys are enforced and the production teardown and
guard are the code under test. Cases run on it, each reporting `PASS` or `FAIL` and failing the run if any fails:

- **Egress cursor authority**: a pass followed by a reset, and two queued resets, use independent connections. The
  waiting reset captures the committed predecessor; a stale pass append is refused without moving the cursor.
- **The closed-tenant check**, in both orders: a write holds its tenant's row while a close waits (the write commits,
  then the close closes), and a close holds it while a write waits (the write refuses `TenantClosed` and leaves no row).
- **Two closes of the last two open tenants**: exactly one commits and the other refuses `LastTenant`.
- **The drain under foreign keys**: a tenant seeded, from the schema, with a row in every table of `DRAIN_ORDER` drains
  and completes with no foreign-key failure, and every table it owned is empty. A table added later seeds itself; one
  that cannot is named and fails the case.
- **Write races**: two production verbs overlap on one record. The first pauses as it commits, and the second, its
  unlocked reads done, must be seen blocked by the first's backend at a statement writing the table whose lock orders
  them; then the first commits. Each pair has one allowed outcome:

  | Verbs                                                      | Allowed outcome                                                                                                        |
  | ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
  | A claim and a submission's target capture, either order    | Both complete on the first's one captured target.                                                                      |
  | Two adoptions of one runner                                | The first host holds it; the second is refused `RunnerAlreadyHosted`.                                                  |
  | Two adds of one host name                                  | One host; the second is refused `HostNameTaken`.                                                                       |
  | Two pushes of one host's usage samples, or misses          | One row and the mark, both at the highest seq: a waiting newer seq refreshes the row, an older one is already applied. |
  | An ingest and its source's unlink, either order            | Ingest first, both land; unlink first, the ingest is refused `IngestSourceNotLinked` and mints nothing.                |
  | Two base-branch edits of one link                          | The first lands; the second is refused `ConfigRevisionConflict`.                                                       |
  | One decision submitted twice                               | Both park on the first's one decision.                                                                                 |
  | A tenant's two admins, each removing the other             | The first removal lands; the second is refused `LastAdmin`, and one admin is left.                                     |
  | A question and its chunk's stop, either order              | Ask first, both land; stop first, the question is rejected and not written.                                            |
  | Two slug moves onto one slug, of projects and work sources | The first takes it; the second is refused as slug-taken, and no former-slug row holds the slug.                        |
  | A slug move onto a slug being left, of both kinds          | Both land; the slug names its new holder alone.                                                                        |
  | Two projects reversing their interleaved queue entries     | Both reversals persist in the original project slots, including on the ranking key alone.                              |

  The two admins' removals meet at the identity lock, which an identity unit takes before its tenant's row. Every other
  scoped write locks its tenant's row first, so under the production guard that row orders each pair. Where a narrower
  mechanism also orders one — the chunk row, the source-links key, a conditional update, a unique key — the pair runs
  again under the test-only guard, on that mechanism alone. The host-name adds, the usage pushes, and the move onto a
  slug being left have only the tenant row. Admission never lets one chunk be claimable and in the delivery line at
  once, so the submission side of the first pair runs `FlowLineReconciler.submit`'s capture step, not the whole verb.
- **Keyed locks of different keys**: with a guard that takes no tenant-row lock, two units of one tenant declaring
  different keys do not wait on each other.

Database lock and statement timeouts and a process deadline make stalled writers fail. This is not a migration-history
test; the migration only builds the schema.

Run by hand as above, and nightly and on demand by `.github/workflows/postgres-uow-concurrency.yml`, which supplies a
`postgres:16` service as `BLIZZARD_UOW_POSTGRES_URL`; it never runs on a pull request or a `master` push.
