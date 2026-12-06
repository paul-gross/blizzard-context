# A deprecation names its removal line (`bzh:deprecation-note`)

Slot skeleton: `canon:rule-shape` (`winter-canon:/rule-shape.md`), at file-per-rule granularity.

## Rule

A deprecation is a note of kind `deprecated` whose `removes-in` names the line that will remove the surface: a major
from 1.0 on, a minor before it. A released deprecation's `removes-in` is never edited; moving it to a later line is a
new `changed` note that `postpones` the deprecation and names the new line in its own `removes-in`, so a moved date is
itself announced. The change that deprecates a surface also makes every consumer it ships tolerate the surface's
absence: a field a runner's model requires becomes optional there, and a refusal it reads by a deprecated member is read
by its replacement. The change that removes a deprecated surface writes a `removed` note with `breaking: true`, an
upgrade section ([./upgrade-note.md](./upgrade-note.md)), and `retires` naming the deprecation's id. A break with no
prior deprecation is a `changed` or `removed` breaking note naming what breaks in `breaks`, with a `!` commit subject.
Fields and their validation are `blizzard`'s `changes/README.md`; whether a break is allowed at all is
`bzh:released-surface-additive`
([../../architecture/system-shape/released-surfaces.md](../../architecture/system-shape/released-surfaces.md)).

## Why

An operator plans around a removal only if the release that announced it named when it would land, and the release that
delivers it can be traced to that announcement. Before 1.0 the `floor` rises only to the line that deprecated the
surface (`blizzard`'s `docs/versioning.md`), so that line's own runner is still in the window when the removal lands; a
runner that still requires the surface would fail its parse against the removing hub.

## Detect

A `deprecated` note with no removal line; an edit to a released deprecation's `removes-in`; a postponement that is not a
note; a removal that retires nothing and was not a declared break; a removal or breaking commit whose subject lacks the
`!`; a deprecated field that a model the runner parses still declares with no default.

## Do

*"The `[legacy]` section of the hub configuration is deprecated; use `[hub]`."* with `removes-in: "2"`; later, *"Removes
the `[legacy]` section"* with `retires` naming that note and an `## Upgrade` section moving each setting.

## Don't

Rewriting a released note's `removes-in` to push the date out, or dropping a deprecated field with no `retires` note.
Deprecating a field as `Field(deprecated=True)` with no default on a model the runner parses, so the deprecating
release's own runner still requires it.

## See also

- [./change-note.md](./change-note.md) — the judgement every note shares.
- [../../workflows/judging-a-break.md](../../workflows/judging-a-break.md) — `bzh:judging-a-break`, which serves an
  older runner that still requires the surface the old form, rather than postponing the removal.
- [../persistence.md](../persistence.md) — `bzh:store-expand-contract`, the same break discipline for stores.
