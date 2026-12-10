# The markers a delivery pass records

The name and `content` shape of each marker and observation a delivery pass records.

Parent: [../hub-nodes.md](../hub-nodes.md).

## A delivery marker's name fixes its content (`bzh:delivery-marker-shapes`)

**Rule.** Record each delivery marker and observation under its name below, with the one `content` shape that name
fixes. Every `<repo>` in a name is the forge owner and repository, as in `paul-gross/blizzard`.

| Name                                                            | Content                                                                                                                                                                                                                             |
| --------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `delivery-pr/<repo>/<number>`, or the bare `delivery-pr/<repo>` | The JSON object `{ "repo": "<repo>", "number": <integer>, "url": "<forge web PR URL>" }`, whose `repo`, and `number` where the name carries one, match the name                                                                     |
| `merged/<repo>`                                                 | The landed revision; blank content records no landing                                                                                                                                                                               |
| `awaiting-external-merge`                                       | No read content                                                                                                                                                                                                                     |
| `awaiting-external-merge/<repo>/<number>`                       | No read content; the name identifies the parked PR                                                                                                                                                                                  |
| `rewrite-intent/<repo>/<number>/<digest>`                       | Canonical JSON binding the chunk, node, repository and repository record, forge, branch, base branch, submission and PR, plus the admitted source, source base, pinned base and ordered source commits; `<digest>` is its SHA-256   |
| `empty-checks/<repository-record-id>/<sha>`                     | A JSON object with `repo` (the forge owner and repository), `policy`, `sha`, and `at` (the observation time as an ISO timestamp)                                                                                                    |
| `empty-checks-superseded/<repository-record-id>/<sha>`          | The superseded observation's `<sha>`                                                                                                                                                                                                |
| `delivery-findings/merged-head/<repo>`                          | A JSON object with `repo`, `submitted`, `merged_head`, and, where the forge could compare them, `compared_commits` (the revisions between the two)                                                                                  |
| `delivery-findings`                                             | Markdown; each repository section that did not land carries one fixed-form line, `` Cause: `<slug>` ``, naming a delivery cause, then the forge's sanitized answer and links — a reader parses that line, never the prose around it |
| `delivery-findings/foreign-head`                                | Markdown                                                                                                                                                                                                                            |
| `park-reopen/<repo>/<number>`                                   | Blank; the name records that a person closed that parked PR and a fresh review is owed                                                                                                                                              |
| `ci-rerun/<repo>/<check name>/<head sha>`                       | The `<head sha>` the inherited failure was re-run on                                                                                                                                                                                |
| `fast-forward-candidate/<repo>/<candidate sha>`                 | The `<candidate sha>`, recorded before the base branch is advanced to it                                                                                                                                                            |
| `no-code/<digest>`                                              | Canonical JSON of the declaration's `repo`, `record`, `base_branch`, `branch` and `commit`; `<digest>` is its SHA-256                                                                                                               |

What each row is scoped to and when it is written:

- **No-code resolution.** A no-code resolution uses a distinct durable marker whose key and content bind the repository
  record, base, submitted branch, and commit; pure domain matching accepts it only for that same declaration. The marker
  is node-local, while reconciliation considers resolved facts across the chunk. It is never a blank or fabricated
  `merged/<repo>` revision.
- **Rebase intent.** A `rewrite-intent` marker is durable before the update. Matching identity and content authorize
  proof of a replay, not the resulting head by themselves, and repeated rewrites require an already-admitted source.
- **Empty-check observation.** An `empty-checks` marker is scoped to the node and epoch, and its identity includes the
  repository record and candidate revision. A read that finds checks on a repository supersedes each such observation of
  it with the `empty-checks-superseded` marker.
- **Merged at another head.** `delivery-findings/merged-head/<repo>` is recorded for a parked change merged at a head
  other than the submitted commit.
- **A PR reference of any other shape.** The chunk-artifacts store's delivery read, which feeds the hub's projection of
  these markers, skips it without error.

**Why.** A marker is written by one pass and read later by another pass, the store's delivery read, and the hub's
projection, none of which can ask the writer what it meant: the name is all a reader has to choose a parser by.

**Detect.** These tests pin the rows below; for every other row it is a review question: does the content a pass hands
its sink under this name match the row?

- `blizzard/tests/unit/hub/domain/chunk/test_pr_markers.py` pins the `delivery-pr/` names, encode and decode, and the
  `park-reopen/` name and blank content.
- `blizzard/tests/component/hub/delivery/actions/test_land.py` pins the `empty-checks/` name, the
  `empty-checks-superseded/` name and its `<sha>` content, and the `ci-rerun/` name and its `<head sha>` content.
- `blizzard/tests/component/hub/delivery/actions/test_park_action.py` pins the `delivery-findings/merged-head/<repo>`
  name and its `submitted` and `merged_head` fields.

**Do.** A pass that opened PR 412 on `paul-gross/blizzard` records `delivery-pr/paul-gross/blizzard/412` carrying
`{ "repo": "paul-gross/blizzard", "number": 412, "url": "<forge web PR URL>" }`.

**Don't.** `merged/<repo>` written with the submitted branch tip, or with blank content standing in for a no-code
resolution; a `delivery-pr/<repo>/<number>` whose JSON `number` differs from the name's.

**See also.** What each marker means is [delivery](../../domain/artifacts/delivery.md)'s; that a pass writes one only
through its sink is `bzh:hub-action-purity`'s ([action-purity.md](./action-purity.md)).
