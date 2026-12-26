# Ranking

An operator's explicit order over each of the two lists an unacquired chunk rests in — `not_ready` and `ready`
([./statuses.md](./statuses.md)) — recorded as position facts. Spoke of the [work hub](../work.md).

Ranking exists wherever a chunk can be reordered by hand. Reordering touches neither promotion nor acquisition itself —
it only orders what is already resting in one list or the other.

Each list is the whole tenant's: chunks of every project rest and rank in one `not_ready` list and one `ready` queue
([../projects.md](../projects.md)).

## A chunk's rank

A chunk's position in its list is its newest recorded explicit position, falling back — for a chunk never explicitly
positioned — to the instant it entered that list: the promotion instant for the `ready` queue, the mint instant for the
`not_ready` list, since `not_ready` membership begins at mint. The fallback is a point in real time, so a chunk resting
long unordered still sorts by when it arrived, not arbitrarily.

## Each list ranks within itself (`bzh:ranking-is-per-list`)

The `not_ready` list and the `ready` queue rank independently, never as one interleaved order: an operator's reorder
names chunks from one list only, and one naming a chunk from each is refused. A mint instant and a promotion instant do
not measure the same thing — falling back across lists would sort a chunk that has rested unordered a long time against
one just promoted by two incomparable clocks, an ordering with no meaning to an operator ranking either list.

A reorder of one list never repositions a chunk that belongs to the other.

With tenant-wide `queue:reorder`, an operator arranges the whole list. With that permission in specific projects, the
operator arranges their chunks among the places those projects already hold. Other projects keep their places, even when
positions tie. The placements below apply within that set: two chunks can be neighbours with another project's chunk
between them. A reorder returns the list the operator can view, numbered from zero in that view.

## Placing a chunk within its list

An operator moves one chunk to a new place in the list it rests in by naming that place relative to other chunks of the
same list. The place is judged against the list as it stands with the moving chunk set aside, and the move is decided at
once against that list or not at all. Five placements are named:

- **front** — first in the list.
- **after** a chunk — right after it.
- **before** a chunk — right before it.
- **between** two chunks — somewhere after the first and before the second. The two need not be neighbours: chunks
  ranked between them, including chunks an operator's view hides, stay between them, and the moved chunk lands among
  them.
- **gap** between two neighbours — exactly between them. Either edge may be the list's head or its tail instead of a
  chunk, so a gap can name the very front or the very end.

A placement naming a chunk outside the list, the moving chunk as its own anchor, or one chunk as both bounds is refused.
So is a **between** whose second bound ranks ahead of its first, and a **gap** whose edges are no longer neighbours — a
place chosen from a view of the list that has since changed. A refused placement moves nothing.

The other chunks the operator can reorder keep their order relative to one another.

## Promotion and demotion after rank

Promotion lands a chunk at the tail of the `ready` queue — after every chunk the queue already ranks, however the queue
was last ordered — unless the operator requests the head or names an anchor to land just after. A queue reorder that ran
before a promotion is never undone by it.

Demotion always stamps an explicit position in the backlog — the tail, the requested head, or just after a named anchor
— so the mint-instant fallback never ranks a demoted chunk. Both acts refuse a placement naming an anchor and the head
together.

For both acts, `chunk:control` determines the projects whose places the operator can use. The incoming chunk adds a
place at the tail before the requested placement takes effect. With control in one project, the head is therefore the
first place that project holds, or the tail if it held none.

## Claim order is not a third ranked list

The `ready` queue's rank is not the order a runner is offered work in: that is claim order, which
[./urgency.md](./urgency.md#claim-order) defines. Claim order writes no rank and no reorder writes it, so
`bzh:ranking-is-per-list` still holds: the queue is ranked once, and claim order only reads it.

## See also

- [./statuses.md](./statuses.md) — `not_ready` and `ready`, and what moves a chunk from one to the other.
- [../operations.md](../operations.md) — a reorder produces no activity-feed row, in either list.
