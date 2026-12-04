#!/usr/bin/env python3
"""Registry-drift check for blizzard-context's verifiability matrix.

Joins the citations in ``verification/**/*.md`` (paths, test files, tier
attributions, the shell-sweep spec roster, `mise
run`/`npm run` task names, and paired command text) against the real
`blizzard` and `blizzard-mock` checkouts, and sweeps the whole repo for
dangling ordinal/cardinal scenario or spec identification. Stdlib-only,
Python 3.11+.

Check F (issue blizzard#274) adds the registry-count half, and this docstring is the
one home for its contract — the census, `check_F`, and `bzh:one-prose-home` §Detect all
point here rather than restating it.

`scripts/registry-copies.json` declares, per owned registry: a **probe** recomputing the
owner's true cardinality from the owner itself, the **noun** whose count is at stake, an
optional **line_requires** narrowing where that noun reads as a registry count, and the
**sites** allowed to state it (each `role: owner|allowed` with a `reason`). A count is
matched when a numeral or number-word precedes the noun within `_COPY_GAP_WORDS`
intervening words, outside fenced blocks.

F sweeps all of this repo's markdown, plus each sibling checkout's bound markdown as
`SWEPT_CHECKOUT_GLOBS` and `SWEPT_EXCLUDED_PREFIXES` below declare it — those constants
govern the siblings only. `bzh:one-prose-home` §Scope owns the swept surface as a whole
and is the place to read it. Three failure classes: a declared site disagreeing with its probe,
an undeclared site stating the count, and a declared site whose prose is gone.

Check G asserts the process-reference Vale rule stays byte-identical across blizzard,
blizzard-mock, and blizzard-context (`styles/Blizzard/ProcessReference.yml`, written once
here and copied into the siblings), and that all three repos pin the same Vale version —
blizzard's and blizzard-mock's `mise.toml` `[tools]` entries against blizzard-context's own
inline `vale@` pin in `.github/workflows/gate.yml`, since this repo carries no `mise.toml`
(`blizzard-context:ci-workflows`). A sibling checkout that is absent is a skip for G, the
same shape check A's missing-checkout case uses.

Check H compares the `fleet` and `runner` layer tables in the docs
(`architecture/frontend-structure/placement.md`) against the data its gate holds
(`web/scripts/structural-gate.js`): the same units and the same edges per unit. The Python
layer data has one home, `tests/guards/test_layering.py`, and the hub roster has one home,
`HUB_LAYERS` in the gate; the docs point at both and carry no table for either. A missing table or gate name is a fail, since the comparison cannot be made
without it. An absent blizzard checkout is a skip for H, the caller's, the same shape as A
and G.

Check I compares the Cause column of the first table under `## Why it escalated` in
`domain/humans/escalation.md` against the string-literal members of class `EscalationCause`
in blizzard's `src/blizzard/foundation/escalation_causes.py`, read with `ast.parse` and
never imported: the same set of causes on both sides. Input the comparison cannot use with
the checkout present — a missing doc, section, table, or Cause column; a Cause cell that is
not exactly one backticked value; a missing or unparsable enum file or a missing class; a
class member whose value is not a string literal; zero values on either side — is a fail
naming that input. An absent blizzard checkout is a skip for I, the caller's, as for H.
Like every sibling-reaching check, I runs only where `blizzard-context:registry-drift` is
run by hand: CI runs the fixture tests alone, so a cause added in blizzard is seen only by
a local run.

Emits NDJSON findings on stdout, one object per line, following the
`winter lint` finding contract (`check`, `status` in {pass, warn, fail},
optional `message`/`file`/`line`/`remediation`). Exits 0 by default; with
`--gate`, exits 1 on any `fail` finding, on any registry input missing
(`blizzard.md`, `commands.md` and its `commands/` spokes, `registry-copies.json`,
or an empty `verification/` sweep), or on any check that did not actually run to
completion against its full required inputs — an unresolved interpreter, a
marker whose `pytest --collect-only` failed, a failed or malformed Playwright
JSON listing, or an unreadable `mise.toml`/
`package.json` all count as *not run*, never as a silent pass. A check
degraded by a partial input never gates green just because its own findings
list came back empty.

Declared limitations (stated here rather than discovered later):

- Tier association is read from the `### <method-id>` sections under
  `verification/blizzard/commands/` only. A test file cited in the free-prose
  rule spokes under `verification/blizzard/` gets checks A and B1 but not B2 —
  associating a tier from running prose is not
  mechanizable; that half stays a `blizzard-context:manual-reference-check`
  item.
- B1 and B2 run against the **blizzard checkout only**. `blizzard-mock`
  registers pytest markers (`e2e`, `needs_blizzard`) for orthogonal reasons —
  neither names a tier — and its `blizzard-mock:unit-test` method is bare
  `uv run pytest` by design, so "which tier does this file live in" has no
  answer there. Blizzard-mock-scoped citations get check A and nothing more.
- Playwright attribution reads only `service-*` projects (tier `service`),
  `ui`/`ui-*` projects (tier `ui`) and the `journey` project (tier `journey`) in the
  JSON listing, and tells them apart by the spec's folder (`tests/service/`,
  `tests/ui/`, `tests/journey/`); the journey has no pytest marker, so a
  `tests/journey/*.spec.ts` citation is attributed through Playwright alone; setup, teardown, and
  harness projects cannot establish a tier. A cited `.spec.ts` file may exist
  yet have no listed title, and an empty listing is valid before specs are
  ported.
- Check A answers existence, not attribution: scope sets search order, and a
  citation resolving in the sibling checkout passes.
- Angle-bracket placeholder literals and rootless wildcards are excluded
  from check A — neither has an on-disk referent.
- B2's cross-tier classifier and D2's pairing rule are documented heuristics
  with auditable output, not parsers. Their skip lists are reviewed by hand
  whenever the relevant sections are edited.
- F's `line_requires` is a third heuristic of that kind: English reuses
  `verbs`, `tiers`, `checks`, and `spokes` freely, and the corpus carries an
  operator doc's work-stopping "four verbs", a model-tier "three tiers", and a
  brand doc's "six snow-white spokes" on a wheel — none of them copies. Because
  it narrows on the phrasing that exists today, a site reworded past it reads as
  a vanished registration, and a new copy phrased outside it is not seen at all.
  Review each entry's expression by hand whenever its owner or any site's
  sentence is reworded, not only when its sites change.
- F proves cardinality, never membership. A site stating the right count and
  then naming the wrong members passes; that half stays a
  `blizzard-context:manual-reference-check` item.
- F enforces only registries someone entered in the census. Nothing detects an
  owned registry that has copies and no entry — the census's coverage is a
  deliberate, reviewed list, not a discovered one.
- F reads markdown only. A count restated in a `.py` docstring or a `.ts`
  comment inside a `bzh:one-prose-home`-bound tree is outside every sweep:
  `blizzard:restatement-sweep` matches marker phrases and a bare count carries
  none. Two live instances: `blizzard-mock/src/blizzard_mock/mock_data/cli.py`'s
  "all nine derived statuses", and `blizzard/web/scripts/shell-sweep.js`'s own
  "The thirteen specs" (restating its `SWEEPS` array's own length) — the latter
  in a `.js` file, which `blizzard:restatement-sweep` does not read either (its
  `_EXTS` is `.py`/`.ts`/`.md`).
- The number vocabulary is `two` through `twenty` plus digits. A registry of one
  member, one above twenty, or a copy written as a hyphenated compound
  ("twenty-two scenarios") is not matched — the compound is refused outright
  rather than read as its tail word, so a 22-member registry's correct copy is
  a miss and never a wrong-value failure. `one` is excluded deliberately: no
  census entry has cardinality 1, while ordinary prose ("one tier", "one
  scenario") is everywhere, so admitting it would trade a real miss for many
  false fails.
- A count stated in a heading is never matched. `_prose_units` ends a unit at a
  heading and does not emit the heading itself, so `## Three checks, in order`
  is invisible to every entry — a live instance sits in the swept set at
  `blizzard/src/blizzard/hub/graphs/default/prompts/triage.md`. Headings are
  where a registry's size is most tempting to state, so read a green run with
  that in mind.
- A count is matched within one prose unit — contiguous prose lines joined, per
  `_prose_units`, which breaks at a blank line, a fenced block, and a heading. A
  count separated from its noun by one of those is not matched. Consecutive
  table rows are contiguous non-blank lines, so a whole table joins into **one**
  unit rather than one unit per row: a `line_requires` cue in any row admits a
  count in any other, per the bullet below. What a table does stop is a count
  split across two cells, because the `|` between them fails the gap
  sub-pattern — not because units know about cells.
- `line_requires` gates the whole prose unit, not one physical line, so a cue
  anywhere in a joined paragraph admits a count elsewhere in it. Its name is
  historical; the unit is the gate.
- The script proves *agreement*, never *adequacy*. A registry entry that
  describes a real test inaccurately passes every check. Prose accuracy is a
  human read.
"""

from __future__ import annotations

import argparse
import ast
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

# --------------------------------------------------------------------------
# Finding shape
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Finding:
    check: str
    status: str
    message: str = ""
    file: str | None = None
    line: int | None = None
    remediation: str = ""

    def to_json(self) -> str:
        obj: dict[str, object] = {"check": self.check, "status": self.status}
        if self.message:
            obj["message"] = self.message
        if self.file is not None:
            obj["file"] = self.file
        if self.line is not None:
            obj["line"] = self.line
        if self.remediation:
            obj["remediation"] = self.remediation
        return json.dumps(obj)


# --------------------------------------------------------------------------
# Exemptions
# --------------------------------------------------------------------------

# D4 (blizzard#272 Phase 1). Each entry: relative-to-blizzard-checkout path ->
# one-line reason naming the tracking issue. An exempted file emits a `warn`
# in check B1, never a silent `pass`.
KNOWN_UNMARKED: dict[str, str] = {}

# The blizzard tier markers check B1/B2/C draw from, in the order the matrix
# lists them.
MARKERS = ("unit", "component", "service", "crash_sweep", "rehearsal", "store_baseline", "winter_binding")

# ### <method-id> sections in commands.md that are themselves a test tier —
# check B2's own-tier agreement is scoped to exactly these.
TIER_METHODS = {
    "blizzard:unit-test": "unit",
    "blizzard:component-test": "component",
    "blizzard:service-test": "service",
    "blizzard:ui": "ui",
    "blizzard:crash-sweep": "crash_sweep",
    "blizzard:journey": "journey",
    "blizzard:rehearsal": "rehearsal",
    "blizzard:store-baseline": "store_baseline",
    "blizzard:winter-binding": "winter_binding",
}

CANDIDATE_ROOTS = (
    "tests/",
    "src/",
    "web/",
    "scripts/",
    "contracts/",
    "openapi/",
    "packaging/",
    "blizzard/",
    "blizzard-mock/",
)

PRUNE_DIRS = frozenset({".git", ".venv", "node_modules", "__pycache__", ".mypy_cache", ".ruff_cache"})

NUMERAL_WORDS = (
    "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen", "twenty",
)

UNIT_SUFFIXES = ("px", "%", "ms", "KiB", "s")

# --------------------------------------------------------------------------
# Regexes
# --------------------------------------------------------------------------

_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
_HEADING_RE = re.compile(r"^(#{2,3}) (.+?)\s*$", re.MULTILINE)
_TEST_FILE_RE = re.compile(r"^(?:.*/)?test_[A-Za-z0-9_]+\.py$")
_SPEC_BARE_RE = re.compile(r"^[A-Za-z0-9_.-]+\.spec\.ts$")
_MISE_RUN_RE = re.compile(r"^mise run ([A-Za-z][A-Za-z0-9_-]*)$")
_MISE_RUN_ANY_RE = re.compile(r"\bmise run ([A-Za-z][A-Za-z0-9_-]*)\b")
_NPM_RUN_ANY_RE = re.compile(r"\bnpm run ([A-Za-z][A-Za-z0-9:_-]*)\b")
_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")

_E1A_WORD_DIGIT_RE = re.compile(r"\b(?:scenarios?|specs?)\b[^.;,)\n]{0,20}?(?P<digit>[0-9])", re.IGNORECASE)
_E1A_HYPHEN_RE = re.compile(r"\bscenario-(?P<digit>[0-9]+)", re.IGNORECASE)
_NUMERAL_RE = re.compile(r"\b(" + "|".join(NUMERAL_WORDS) + r")\b", re.IGNORECASE)
_SCENARIO_SPEC_WORD_RE = re.compile(r"\b(?:scenarios?|specs?)\b", re.IGNORECASE)
_PAREN_INT_RE = re.compile(r"\((\d+)\)")

_TIER_WORD_RE = re.compile(r"\b(unit|component|service|crash[ _-]?sweep|journey|rehearsal|store[ _-]?baseline|winter[ _-]?binding)\b", re.IGNORECASE)
_TIER_MENTION_RE = re.compile(r"\btiers?\b", re.IGNORECASE)
_METHOD_ID_RE = re.compile(r"blizzard:(unit-test|component-test|service-test|crash-sweep|journey|rehearsal|store-baseline|ui|winter-binding)")


def _normalize_tier_word(word: str) -> str:
    return re.sub(r"[ -]", "_", word.lower())


# --------------------------------------------------------------------------
# Small generic helpers
# --------------------------------------------------------------------------


def _relpath(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def _md_files(root: Path) -> list[Path]:
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in PRUNE_DIRS)
        for name in sorted(filenames):
            if name.endswith(".md"):
                found.append(Path(dirpath) / name)
    return found


def _safe_shlex_split(s: str) -> list[str]:
    try:
        return shlex.split(s)
    except ValueError:
        return s.split()


def _expand_braces(s: str) -> list[str]:
    m = re.search(r"\{([^{}]+)\}", s)
    if not m:
        return [s]
    options = m.group(1).split(",")
    results: list[str] = []
    for opt in options:
        results.extend(_expand_braces(s[: m.start()] + opt + s[m.end() :]))
    return results


def _iter_candidate_tokens(text: str) -> list[tuple[int, str]]:
    """(line_no, token) pairs from inline-code spans and fenced lines, tokenized on whitespace."""
    results: list[tuple[int, str]] = []
    in_fence = False
    fence_marker: tuple[str, int] | None = None
    for i, line in enumerate(text.splitlines(), start=1):
        fm = _FENCE_RE.match(line)
        if in_fence:
            assert fence_marker is not None
            if fm and fm.group(1)[0] == fence_marker[0] and len(fm.group(1)) >= fence_marker[1]:
                in_fence = False
            else:
                for tok in _safe_shlex_split(line):
                    results.append((i, tok))
            continue
        if fm:
            in_fence = True
            fence_marker = (fm.group(1)[0], len(fm.group(1)))
            continue
        for span in _CODE_SPAN_RE.finditer(line):
            if "::" in span.group(1) and _is_playwright_spec(span.group(1).split("::", 1)[0]):
                results.append((i, span.group(1)))
                continue
            for tok in _safe_shlex_split(span.group(1)):
                results.append((i, tok))
    return results


def _is_candidate_path(token: str) -> bool:
    token = token.split("::", 1)[0]
    if "<" in token or ">" in token:
        return False
    if token.startswith(CANDIDATE_ROOTS):
        return True
    if _TEST_FILE_RE.fullmatch(token):
        return True
    if _SPEC_BARE_RE.fullmatch(token) and "/" not in token:
        return True
    return False


def _is_playwright_spec(path: str) -> bool:
    return path.endswith(".spec.ts") and (path.startswith(("tests/service/", "tests/ui/", "tests/journey/")) or "/" not in path)


def _playwright_tier(path: str) -> str:
    """The tier a Playwright spec's folder puts it in: `ui` under `tests/ui/`, `journey` under `tests/journey/`, else `service`."""
    if path.startswith("tests/ui/"):
        return "ui"
    return "journey" if path.startswith("tests/journey/") else "service"


def _sections(text: str, level_prefix: str = "###") -> list[tuple[str, int, str]]:
    """(heading, body_start_line, body_text) for every heading at the given level."""
    all_headings = list(_HEADING_RE.finditer(text))
    out: list[tuple[str, int, str]] = []
    for idx, m in enumerate(all_headings):
        if m.group(1) != level_prefix:
            continue
        start = m.end()
        end = all_headings[idx + 1].start() if idx + 1 < len(all_headings) else len(text)
        body_start_line = text.count("\n", 0, start) + 1
        out.append((m.group(2).strip(), body_start_line, text[start:end]))
    return out


# --------------------------------------------------------------------------
# Checkout resolution
# --------------------------------------------------------------------------


def _resolve_in_root(path_str: str, root: Path) -> bool:
    if "{" in path_str:
        expansions = _expand_braces(path_str)
        return all(_resolve_in_root(e, root) for e in expansions)
    if any(c in path_str for c in "*?["):
        return len(glob.glob(str(root / path_str))) > 0
    if "/" in path_str:
        return (root / path_str).exists()
    matches = glob.glob(str(root / "**" / path_str), recursive=True)
    matches = [m for m in matches if not any(part in PRUNE_DIRS for part in Path(m).parts)]
    return len(matches) > 0


def _resolve_token(token: str, checkouts: dict[str, Path]) -> bool | None:
    """True/False if resolvable at all; None if a needed checkout is unresolved."""
    for prefix, name in (("blizzard-mock/", "blizzard-mock"), ("blizzard/", "blizzard")):
        if token.startswith(prefix):
            root = checkouts.get(name)
            if root is None:
                return None
            return _resolve_in_root(token[len(prefix) :], root)
    tried_any = False
    for name in ("blizzard", "blizzard-mock"):
        root = checkouts.get(name)
        if root is None:
            continue
        tried_any = True
        if _resolve_in_root(token, root):
            return True
    return False if tried_any else None


def _resolve_test_file(token: str, blizzard_root: Path) -> Path | None:
    token = token.split("::", 1)[0]
    if token.startswith("blizzard/"):
        token = token[len("blizzard/") :]
    if "/" in token:
        candidate = blizzard_root / token
        return candidate if candidate.is_file() else None
    if _SPEC_BARE_RE.fullmatch(token):
        # A bare service citation must not bind a same-named harness spec.
        service_matches = sorted((blizzard_root / "tests" / "service").rglob(token))
        service_files = [p for p in service_matches if p.is_file()]
        if service_files:
            return service_files[0]
        ui_files = [p for p in sorted((blizzard_root / "tests" / "ui").rglob(token)) if p.is_file()]
        if ui_files:
            return ui_files[0]
    matches = glob.glob(str(blizzard_root / "**" / token), recursive=True)
    matches = [m for m in matches if not any(part in PRUNE_DIRS for part in Path(m).parts)]
    matches = [m for m in matches if os.path.isfile(m)]
    return Path(matches[0]) if matches else None


# --------------------------------------------------------------------------
# Check A — cited-path existence
# --------------------------------------------------------------------------


def check_A(md_files: list[tuple[str, str]], checkouts: dict[str, Path], collect_cache: dict[str, list[str] | None], playwright: dict[str, set[str]] | None = None) -> list[Finding]:
    findings: list[Finding] = []
    # The node-id function-half assert below draws on every marker's collected
    # nodes; a marker whose collection was attempted and failed (an explicit
    # `None` entry — distinct from a marker simply absent from a canned test
    # fixture) must not invent a fail for a function that only lives there.
    collection_degraded = any(v is None for k, v in collect_cache.items() if k in MARKERS)
    for relfile, text in md_files:
        for line_no, token in _iter_candidate_tokens(text):
            if not _is_candidate_path(token):
                continue
            path_part, sep, func_part = token.partition("::")
            resolved = _resolve_token(path_part, checkouts)
            if resolved is None:
                findings.append(
                    Finding(
                        "A",
                        "warn",
                        f"could not resolve `{token}` — an unresolvable checkout",
                        relfile,
                        line_no,
                    )
                )
                continue
            if not resolved:
                findings.append(
                    Finding(
                        "A",
                        "fail",
                        f"`{token}` does not resolve in either checkout",
                        relfile,
                        line_no,
                        "Fix or remove the citation.",
                    )
                )
                continue
            if sep and "blizzard" in checkouts:
                test_path = _resolve_test_file(path_part, checkouts["blizzard"])
                if test_path is not None and _is_playwright_spec(path_part) and playwright is not None:
                    relpath = test_path.relative_to(checkouts["blizzard"]).as_posix()
                    if func_part not in playwright.get(relpath, set()):
                        findings.append(Finding("A", "fail", f"`{token}` — title `{func_part}` not listed for {relpath}", relfile, line_no, "Fix the title or remove the citation."))
                if test_path is not None and _TEST_FILE_RE.fullmatch(test_path.name):
                    all_nodes: set[str] = set()
                    for marker in MARKERS:
                        nodes = collect_cache.get(marker)
                        if nodes:
                            all_nodes.update(nodes)
                    relpath = test_path.relative_to(checkouts["blizzard"]).as_posix()
                    prefix = f"{relpath}::{func_part}"
                    if not collection_degraded and all_nodes and not any(n == prefix or n.startswith(prefix + "[") for n in all_nodes):
                        findings.append(
                            Finding(
                                "A",
                                "fail",
                                f"`{token}` — function half `{func_part}` not found among {relpath}'s collected nodes",
                                relfile,
                                line_no,
                                "Fix the function name or remove the citation.",
                            )
                        )
    return findings


# --------------------------------------------------------------------------
# Check B1 — every cited test file lives in some tier (blizzard checkout only)
# --------------------------------------------------------------------------


def check_B1(
    md_files: list[tuple[str, str]],
    blizzard_root: Path,
    collect_cache: dict[str, list[str] | None],
    playwright: dict[str, set[str]] | None = None,
) -> list[Finding]:
    findings: list[Finding] = []
    seen: dict[str, tuple[str, int]] = {}
    files_for_marker: dict[str, set[str]] = {}
    for marker, nodes in collect_cache.items():
        if nodes is None:
            continue
        files_for_marker[marker] = {n.split("::", 1)[0] for n in nodes}
    # A marker whose collection was attempted and failed (an explicit `None`
    # entry — distinct from a marker simply absent from a canned test
    # fixture) must not invent a "collects 0 nodes anywhere" fail for a file
    # that only lives under the missing marker.
    collection_degraded = any(v is None for k, v in collect_cache.items() if k in MARKERS)

    for relfile, text in md_files:
        for line_no, token in _iter_candidate_tokens(text):
            path_part = token.split("::", 1)[0]
            if not (_TEST_FILE_RE.fullmatch(path_part.rsplit("/", 1)[-1]) or _is_playwright_spec(path_part)):
                continue
            resolved = _resolve_test_file(path_part, blizzard_root)
            if resolved is None:
                continue
            relpath = resolved.relative_to(blizzard_root).as_posix()
            if relpath in seen:
                continue
            seen[relpath] = (relfile, line_no)

    for relpath, (relfile, line_no) in seen.items():
        if relpath.rsplit("/", 1)[-1] == "conftest.py" or not relpath.endswith(".py") or "test_" not in relpath.rsplit("/", 1)[-1]:
            if _is_playwright_spec(relpath) and playwright is not None and relpath not in playwright:
                findings.append(Finding("B1", "fail", f"{relpath} collects 0 tests under any service or ui project", relfile, line_no, "Put the spec in a service or ui project or remove the citation."))
            continue
        if relpath in KNOWN_UNMARKED:
            findings.append(
                Finding(
                    "B1",
                    "warn",
                    f"{relpath} {KNOWN_UNMARKED[relpath]}",
                    relfile,
                    line_no,
                    "Land the tracked marker fix, then delete this KNOWN_UNMARKED entry.",
                )
            )
            continue
        collects_somewhere = any(relpath in files for files in files_for_marker.values())
        if not collects_somewhere and files_for_marker and not collection_degraded:
            findings.append(
                Finding(
                    "B1",
                    "fail",
                    f"{relpath} collects 0 nodes under any of {MARKERS}",
                    relfile,
                    line_no,
                    "Add a pytestmark or per-test marker selecting a tier.",
                )
            )
    return findings


# --------------------------------------------------------------------------
# Check B2 — own-tier agreement (commands.md ### <tier-method> sections only)
# --------------------------------------------------------------------------


# A named-tier attribution is read from a *local* window immediately before
# the citation, not the whole (often multi-hundred-character) run-on
# sentence this prose is written in — otherwise a section-lead boilerplate
# link or an unrelated citation's own tier word bleeds across.
_NAMED_TIER_WINDOW = 110

_MD_LINK_RE = re.compile(r"\[[^\]\n]*\]\([^)\n]*\)")


def _mask_markdown_links(text: str) -> str:
    """Blank out `[text](url)` spans (same length) so link boilerplate — e.g.
    the section-lead `([tiers](../blizzard.md#test-tiers))` — never reads as
    a tier attribution."""
    return _MD_LINK_RE.sub(lambda m: " " * len(m.group(0)), text)


def _named_tiers(window: str) -> set[str]:
    tiers: set[str] = set()
    if _TIER_MENTION_RE.search(window):
        for m in _TIER_WORD_RE.finditer(window):
            tiers.add(_normalize_tier_word(m.group(1)))
    for m in _METHOD_ID_RE.finditer(window):
        method = m.group(1)
        if method == "crash-sweep":
            tiers.add("crash_sweep")
        elif method == "winter-binding":
            tiers.add("winter_binding")
        elif method == "store-baseline":
            tiers.add("store_baseline")
        elif method in ("journey", "rehearsal"):
            tiers.add(method)
        else:
            tiers.add(method.split("-")[0])
    return tiers


def check_B2(
    commands_relfile: str,
    commands_text: str,
    blizzard_root: Path,
    collect_cache: dict[str, list[str] | None],
    playwright: dict[str, set[str]] | None = None,
) -> list[Finding]:
    findings: list[Finding] = []
    files_for_marker: dict[str, set[str]] = {}
    for marker, nodes in collect_cache.items():
        if nodes is None:
            continue
        files_for_marker[marker] = {n.split("::", 1)[0] for n in nodes}

    for heading, body_start_line, body in _sections(commands_text, "###"):
        section_tier = TIER_METHODS.get(heading)
        if section_tier is None:
            continue
        masked_body = _mask_markdown_links(body)
        for m in _CODE_SPAN_RE.finditer(body):
            content = m.group(1)
            path_part = content.split("::", 1)[0]
            base = path_part.rsplit("/", 1)[-1]
            if not (_TEST_FILE_RE.fullmatch(base) or _is_playwright_spec(path_part)):
                continue
            resolved = _resolve_test_file(path_part, blizzard_root)
            if resolved is None:
                continue
            relpath = resolved.relative_to(blizzard_root).as_posix()
            abs_line = body.count("\n", 0, m.start()) + body_start_line
            radius_start = max(0, m.start() - _NAMED_TIER_WINDOW)
            sentence_boundary = masked_body.rfind(". ", radius_start, m.start())
            window_start = sentence_boundary + 2 if sentence_boundary != -1 else radius_start
            window = masked_body[window_start : m.start()]
            named = _named_tiers(window) - {section_tier}
            if named:
                findings.append(
                    Finding(
                        "B2",
                        "pass",
                        f"{relpath} cited under ### {heading} names tier(s) {sorted(named)} — cross-tier, classified",
                        commands_relfile,
                        abs_line,
                    )
                )
                continue
            if _is_playwright_spec(relpath):
                if playwright is not None and (section_tier != _playwright_tier(relpath) or relpath not in playwright):
                    findings.append(Finding("B2", "fail", f"{relpath} cited under ### {heading} but does not collect in that tier's Playwright project", commands_relfile, abs_line, "Move the citation to its tier's section or fix its Playwright project."))
                continue
            if not files_for_marker:
                continue
            actual = {marker for marker, files in files_for_marker.items() if relpath in files}
            if section_tier not in actual:
                findings.append(
                    Finding(
                        "B2",
                        "fail",
                        f"{relpath} cited under ### {heading} (`-m {section_tier}`) but collects 0 nodes there — actually {sorted(actual) or 'nothing'}",
                        commands_relfile,
                        abs_line,
                        f"Move the citation to its real tier's section, or name the real tier in the sentence.",
                    )
                )
    return findings


# --------------------------------------------------------------------------
# Check C2 — shell-sweep roster
# --------------------------------------------------------------------------


def check_C2(commands_relfile: str, commands_text: str, blizzard_root: Path) -> list[Finding]:
    findings: list[Finding] = []
    sections = _sections(commands_text, "###")
    body = ""
    body_start_line = 1
    for heading, start_line, text in sections:
        if heading == "web:shell-sweep":
            body = text
            body_start_line = start_line
            break
    else:
        return findings

    doc_names: dict[str, int] = {}
    for m in re.finditer(r"`([A-Za-z0-9_.-]*\.shell-sweep\.spec\.ts)`", body):
        name = m.group(1)
        if "*" in name:
            continue
        line = body.count("\n", 0, m.start()) + body_start_line
        doc_names.setdefault(name, line)

    doc_paths: set[str] = set()
    for name, line in doc_names.items():
        matches = glob.glob(str(blizzard_root / "web" / "projects" / "**" / name), recursive=True)
        matches = [m for m in matches if os.path.isfile(m)]
        if matches:
            doc_paths.add(Path(matches[0]).relative_to(blizzard_root).as_posix())
        else:
            findings.append(
                Finding(
                    "C2",
                    "fail",
                    f"`{name}` cited under ### web:shell-sweep but not found on disk",
                    commands_relfile,
                    line,
                    "Fix the filename or remove the citation.",
                )
            )

    disk_matches = glob.glob(str(blizzard_root / "web" / "projects" / "**" / "*.shell-sweep.spec.ts"), recursive=True)
    disk_paths = {Path(m).relative_to(blizzard_root).as_posix() for m in disk_matches if os.path.isfile(m)}

    for p in sorted(disk_paths - doc_paths):
        findings.append(
            Finding(
                "C2",
                "fail",
                f"{p} exists on disk but is not cited under ### web:shell-sweep",
                commands_relfile,
                body_start_line,
                "Add its filename to ### web:shell-sweep.",
            )
        )
    return findings


# --------------------------------------------------------------------------
# Check D — task-name resolution
# --------------------------------------------------------------------------


def _load_mise_tasks(blizzard_root: Path) -> dict[str, dict] | None:
    path = blizzard_root / "mise.toml"
    if not path.is_file():
        return None
    try:
        with path.open("rb") as fh:
            data = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        return None
    return data.get("tasks", {})


def _load_npm_scripts(blizzard_root: Path) -> dict[str, str] | None:
    path = blizzard_root / "web" / "package.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    return data.get("scripts", {})


def check_D(md_files: list[tuple[str, str]], blizzard_root: Path) -> list[Finding]:
    findings: list[Finding] = []
    mise_tasks = _load_mise_tasks(blizzard_root)
    npm_scripts = _load_npm_scripts(blizzard_root)
    if mise_tasks is None:
        findings.append(Finding("D", "warn", "could not read blizzard/mise.toml — task-name resolution skipped"))
    if npm_scripts is None:
        findings.append(Finding("D", "warn", "could not read blizzard/web/package.json — npm-script resolution skipped"))

    for relfile, text in md_files:
        if mise_tasks is not None:
            for m in _MISE_RUN_ANY_RE.finditer(text):
                task = m.group(1)
                if task not in mise_tasks:
                    line = text.count("\n", 0, m.start()) + 1
                    findings.append(
                        Finding(
                            "D",
                            "fail",
                            f"`mise run {task}` does not resolve to a [tasks.{task}] in mise.toml",
                            relfile,
                            line,
                            "Fix the task name or add it to mise.toml.",
                        )
                    )
        if npm_scripts is not None:
            for m in _NPM_RUN_ANY_RE.finditer(text):
                script = m.group(1)
                if script not in npm_scripts:
                    line = text.count("\n", 0, m.start()) + 1
                    findings.append(
                        Finding(
                            "D",
                            "fail",
                            f"`npm run {script}` does not resolve to a scripts entry in web/package.json",
                            relfile,
                            line,
                            "Fix the script name or add it to web/package.json.",
                        )
                    )
    return findings


# --------------------------------------------------------------------------
# Check D2 — task-command agreement
# --------------------------------------------------------------------------


def _looks_like_command(text: str) -> bool:
    tokens = _safe_shlex_split(text)
    i = 0
    while i < len(tokens) and _ASSIGN_RE.match(tokens[i]):
        i += 1
    if i >= len(tokens):
        return False
    first = tokens[i]
    if "/" in first:
        return True
    return first in {"uv", "npm", "npx", "python", "pytest"}


def _split_assigns(text: str) -> tuple[frozenset[str], list[str]]:
    tokens = _safe_shlex_split(text)
    tokens = [t[2:] if t.startswith("./") else t for t in tokens]
    i = 0
    while i < len(tokens) and _ASSIGN_RE.match(tokens[i]):
        i += 1
    return frozenset(tokens[:i]), tokens[i:]


def _compare_commands(doc_text: str, task_text: str) -> str:
    doc_assigns, doc_rest = _split_assigns(doc_text)
    task_assigns, task_rest = _split_assigns(task_text)
    if doc_assigns != task_assigns:
        return "mismatch"
    if doc_rest == task_rest:
        return "exact"
    n = len(doc_rest)
    if 0 < n < len(task_rest) and task_rest[:n] == doc_rest:
        return "prefix"
    if 0 < n < len(task_rest) and task_rest[-n:] == doc_rest:
        return "missing-runner-prefix"
    return "mismatch"


def check_D2(md_files: list[tuple[str, str]], blizzard_root: Path) -> list[Finding]:
    findings: list[Finding] = []
    mise_tasks = _load_mise_tasks(blizzard_root)
    if mise_tasks is None:
        findings.append(
            Finding("D2", "warn", "could not read blizzard/mise.toml — task-command agreement skipped")
        )
        return findings

    for relfile, text in md_files:
        for line_no, line in enumerate(text.splitlines(), start=1):
            spans = list(_CODE_SPAN_RE.finditer(line))
            for idx, sp in enumerate(spans):
                mm = _MISE_RUN_RE.fullmatch(sp.group(1).strip())
                if not mm:
                    continue
                task = mm.group(1)
                paired = None
                if idx + 1 < len(spans):
                    gap = line[sp.end() : spans[idx + 1].start()]
                    if re.fullmatch(r"[\s()]{0,4}", gap):
                        paired = spans[idx + 1]
                if paired is None and idx - 1 >= 0:
                    gap = line[spans[idx - 1].end() : sp.start()]
                    if re.fullmatch(r"[\s()]{0,4}", gap):
                        paired = spans[idx - 1]
                if paired is None:
                    continue
                candidate_text = paired.group(1)
                if not _looks_like_command(candidate_text):
                    continue
                if task not in mise_tasks:
                    continue
                task_run = mise_tasks[task].get("run", "")
                if not isinstance(task_run, str):
                    continue
                relation = _compare_commands(candidate_text, task_run)
                if relation == "exact":
                    continue
                if relation == "prefix":
                    findings.append(
                        Finding(
                            "D2",
                            "warn",
                            f"`mise run {task}` documents `{candidate_text}`, a strict prefix of the task's `{task_run}`",
                            relfile,
                            line_no,
                            f"Bring the documented form to `{task_run}`.",
                        )
                    )
                elif relation == "missing-runner-prefix":
                    findings.append(
                        Finding(
                            "D2",
                            "fail",
                            f"`mise run {task}` documents `{candidate_text}`, missing the task's runner prefix — the task actually runs `{task_run}`",
                            relfile,
                            line_no,
                            f"Bring the documented form to `{task_run}`.",
                        )
                    )
                else:
                    findings.append(
                        Finding(
                            "D2",
                            "fail",
                            f"`mise run {task}` documents `{candidate_text}`, which does not match the task's `{task_run}`",
                            relfile,
                            line_no,
                            f"Bring the documented form to `{task_run}`.",
                        )
                    )
    return findings


# --------------------------------------------------------------------------
# Check E — no ordinal or cardinal spec identification (repo-wide)
# --------------------------------------------------------------------------


def _lines_excluding_fences(text: str) -> list[tuple[int, str, list[tuple[int, int]]]]:
    out: list[tuple[int, str, list[tuple[int, int]]]] = []
    in_fence = False
    fence_marker: tuple[str, int] | None = None
    for i, line in enumerate(text.splitlines(), start=1):
        fm = _FENCE_RE.match(line)
        if in_fence:
            assert fence_marker is not None
            if fm and fm.group(1)[0] == fence_marker[0] and len(fm.group(1)) >= fence_marker[1]:
                in_fence = False
            continue
        if fm:
            in_fence = True
            fence_marker = (fm.group(1)[0], len(fm.group(1)))
            continue
        spans = [(m.start(), m.end()) for m in _CODE_SPAN_RE.finditer(line)]
        out.append((i, line, spans))
    return out


def _in_span(pos: int, spans: list[tuple[int, int]]) -> bool:
    return any(s <= pos < e for s, e in spans)


def _e1a_hits(line: str, spans: list[tuple[int, int]]) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    seen: set[int] = set()
    for regex in (_E1A_WORD_DIGIT_RE, _E1A_HYPHEN_RE):
        for m in regex.finditer(line):
            dpos = m.start("digit")
            if dpos in seen:
                continue
            run_start = dpos
            while run_start > 0 and line[run_start - 1].isdigit():
                run_start -= 1
            run_end = dpos
            while run_end < len(line) and line[run_end].isdigit():
                run_end += 1
            for p in range(run_start, run_end):
                seen.add(p)
            if _in_span(run_start, spans):
                continue
            prev_char = line[run_start - 1] if run_start > 0 else ""
            if prev_char and re.match(r"[A-Za-z0-9_]", prev_char):
                continue
            suffix = line[run_end : run_end + 3]
            if any(suffix.startswith(s) for s in UNIT_SUFFIXES):
                continue
            hits.append((run_start, line[run_start:run_end]))
    return hits


def _e1b_hits(line: str, spans: list[tuple[int, int]]) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    numerals = [(m.start(), m.end()) for m in _NUMERAL_RE.finditer(line) if not _in_span(m.start(), spans)]
    words = [(m.start(), m.end()) for m in _SCENARIO_SPEC_WORD_RE.finditer(line) if not _in_span(m.start(), spans)]
    reported: set[int] = set()
    for ns, ne in numerals:
        for ws, we in words:
            gap = max(ns, ws) - min(ne, we)
            if gap <= 20 and ns not in reported:
                hits.append((min(ns, ws), line[min(ns, ws) : max(ne, we)]))
                reported.add(ns)
                break
    return hits


def _e2_hits(line: str, spans: list[tuple[int, int]]) -> list[tuple[int, str]]:
    matches = [
        (int(m.group(1)), m.start())
        for m in _PAREN_INT_RE.finditer(line)
        if not _in_span(m.start(), spans)
    ]
    hits: list[tuple[int, str]] = []
    expected = 1
    for value, start in matches:
        if value == expected:
            expected += 1
        elif value == 1:
            expected = 2
        else:
            hits.append((start, f"({value})"))
    return hits


def check_E(md_files: list[tuple[str, str]]) -> list[Finding]:
    findings: list[Finding] = []
    for relfile, text in md_files:
        for line_no, line, spans in _lines_excluding_fences(text):
            for _pos, snippet in _e1a_hits(line, spans):
                findings.append(
                    Finding(
                        "E1a",
                        "fail",
                        f"standalone ordinal digit `{snippet}` near scenario/spec — {line.strip()}",
                        relfile,
                        line_no,
                        "Name the test/module instead of an ordinal.",
                    )
                )
            for _pos, snippet in _e1b_hits(line, spans):
                findings.append(
                    Finding(
                        "E1b",
                        "fail",
                        f"cardinal numeral `{snippet}` near scenario/spec — {line.strip()}",
                        relfile,
                        line_no,
                        "Name the test/module instead of a count.",
                    )
                )
            for _pos, snippet in _e2_hits(line, spans):
                findings.append(
                    Finding(
                        "E2",
                        "fail",
                        f"orphan parenthesized integer `{snippet}` — {line.strip()}",
                        relfile,
                        line_no,
                        "Name the test/module instead of a back-reference.",
                    )
                )
    return findings

# --------------------------------------------------------------------------
# Check F — registered counts of an owned registry's cardinality
# --------------------------------------------------------------------------

REGISTRY_COPIES = Path(__file__).with_name("registry-copies.json")

# How many words may sit between the number and the noun for the pair to read as a
# stated count (see the module docstring's check-F contract).
_COPY_GAP_WORDS = 2

# F's own word->value map. Deliberately not derived from NUMERAL_WORDS, which exists
# for check E's "is this a numeral word" test and carries no numeric contract — a word
# appended there for E would otherwise silently mint a wrong value here.
_WORD_TO_INT = {
    "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20,
}
_COPY_NUMBER_WORDS = tuple(_WORD_TO_INT)

# Inline-markup characters dropped before matching, per `_strip_code_ticks`. Removing a
# marker only ever rejoins characters the reader already sees as one word, so it can
# destroy a spurious match but never mint one: the pattern still needs real whitespace
# between the number and its noun.
_MARKUP_CHARS = str.maketrans("", "", "`*_")


class CopyRegistryError(Exception):
    """A malformed registry-copies.json, or a probe that cannot resolve against a
    checkout that IS present — a config error the gate refuses on. A probe naming a
    checkout that is simply absent is not this: it is a skip, raised as
    `ProbeRepoUnavailable` below."""


class ProbeRepoUnavailable(Exception):
    """A probe naming a sibling checkout that is not present. An environment condition,
    not a census defect — the entry is skipped and check F stays out of `executed`, the
    same shape every other check uses for a missing checkout."""


def _strip_code_ticks(line: str) -> str:
    """Inline markup hides a number or a noun behind punctuation (`nine per-concept
    ``create`` verbs`, `the **four** test tiers`) — drop the markers but keep the words,
    so the gap counts real words either way.

    Emphasis matters as much as backticks here: `**` abuts the word it wraps, so a
    bolded number or noun fails the `\\b`-anchored number token and the `\\s+`-anchored
    gap alike, and the copy reads as absent. A registry count is emphasized often
    enough — the corpus writes `**two**` in bound markdown today — that leaving it
    matched only when written plainly would report a green the sweep never earned.
    """
    return line.translate(_MARKUP_CHARS)


def _prose_units(text: str) -> list[tuple[int, str, list[int]]]:
    """Contiguous prose lines joined into one matching unit, as (first-line-no, joined
    text, per-character source line numbers).

    A count and its noun are one phrase to a reader and must be one to the matcher:
    hard-wrapped prose splits them across a line break ("one of the nine\nderived
    statuses"), and matching per physical line reads such a copy as absent, which makes
    a green run indistinguishable from full coverage.

    A unit ends at a blank line, a fenced block, or a heading — each is a boundary a
    sentence does not cross, so joining past one would invent a phrase no reader sees.
    Backticks are stripped as the unit is built, keeping `owners` aligned with the text
    the matcher searches so a finding's line number names the prose it found.
    """
    units: list[tuple[int, str, list[int]]] = []
    buf: list[tuple[int, str]] = []

    def flush() -> None:
        if not buf:
            return
        parts: list[str] = []
        owners: list[int] = []
        for idx, (line_no, line) in enumerate(buf):
            piece = _strip_code_ticks(line.strip())
            if idx:
                parts.append(" ")
                owners.append(line_no)
            parts.append(piece)
            owners.extend([line_no] * len(piece))
        units.append((buf[0][0], "".join(parts), owners))
        buf.clear()

    in_fence = False
    fence_marker: tuple[str, int] | None = None
    for line_no, line in enumerate(text.splitlines(), start=1):
        fm = _FENCE_RE.match(line)
        if in_fence:
            assert fence_marker is not None
            if fm and fm.group(1)[0] == fence_marker[0] and len(fm.group(1)) >= fence_marker[1]:
                in_fence = False
            continue
        if fm:
            flush()
            in_fence = True
            fence_marker = (fm.group(1)[0], len(fm.group(1)))
            continue
        if not line.strip() or line.lstrip().startswith("#"):
            flush()
            continue
        buf.append((line_no, line))
    flush()
    return units


def _stated_counts(line: str, noun: str) -> list[tuple[int, str]]:
    """Every `<number> [word]{0,gap} <noun>` in `line`, as (value, matched text)."""
    try:
        pattern = re.compile(
            # `(?<!-)` refuses the tail of a hyphenated compound: `\b` treats the hyphen
            # in "twenty-two" as a boundary, so the bare token would match and report the
            # value 2 for a site that says 22 — a *false* drift failure telling a correct
            # author to correct correct prose, which is worse than the miss below it.
            r"(?<!-)\b(?P<num>[0-9]+|" + "|".join(_COPY_NUMBER_WORDS) + r")\b"
            r"(?P<mid>(?:\s+[A-Za-z][A-Za-z0-9-]*){0," + str(_COPY_GAP_WORDS) + r"})"
            r"\s+(?P<noun>" + noun + r")\b",
            re.IGNORECASE,
        )
    except re.error as exc:
        raise CopyRegistryError(f"noun {noun!r} is not a valid regex: {exc}") from exc
    out: list[tuple[int, str]] = []
    for m in pattern.finditer(_strip_code_ticks(line)):
        raw = m.group("num").lower()
        value = int(raw) if raw.isdigit() else _WORD_TO_INT.get(raw)
        if value is None:
            continue
        out.append((value, m.group(0).strip()))
    return out


def _stated_counts_located(unit: str, owners: list[int], fallback: int, noun: str) -> list[tuple[int, int, str]]:
    """`_stated_counts` over a joined prose unit, each hit carrying the source line the
    match starts on so a finding still points at real prose."""
    located: list[tuple[int, int, str]] = []
    cursor = 0
    for value, snippet in _stated_counts(unit, noun):
        pos = unit.find(snippet, cursor)
        if pos < 0:
            pos = unit.find(snippet)
        cursor = pos + len(snippet) if pos >= 0 else cursor
        line_no = owners[pos] if 0 <= pos < len(owners) else fallback
        located.append((value, line_no, snippet))
    return located


def _probe_file(root: Path, rel: str) -> Path:
    """Every probe resolves its owner through here, so an owner that moved lands as a
    finding with a remediation rather than an OSError out of `run()` — and a moved owner
    is exactly the drift check F exists to catch."""
    path = root / rel
    if not path.is_file():
        raise CopyRegistryError(f"probe owner file not found: {path}")
    return path


def _probe_md_table_rows(path: Path, section: str) -> int:
    """Body rows of the first table under `section`, which ends at the next heading of
    the same or a shallower level."""
    text = path.read_text(errors="replace")
    lines = text.splitlines()
    start = None
    depth = 0
    for i, line in enumerate(lines):
        m = re.match(r"^(#{1,6}) (.+?)\s*$", line)
        if m and m.group(2).strip() == section:
            start = i + 1
            depth = len(m.group(1))
            break
    if start is None:
        raise CopyRegistryError(f"section {section!r} not found in {path}")

    rows = 0
    seen_header = False
    for line in lines[start:]:
        m = re.match(r"^(#{1,6}) ", line)
        if m and len(m.group(1)) <= depth:
            break
        stripped = line.strip()
        if not stripped.startswith("|"):
            if seen_header and rows:
                break
            continue
        if re.match(r"^\|[\s:|-]+\|$", stripped):
            seen_header = True
            continue
        if not seen_header:
            continue
        rows += 1
    if not seen_header:
        raise CopyRegistryError(f"no table under section {section!r} in {path}")
    return rows


def _count_md_headings(path: Path, level: int, exclude: list[str]) -> int:
    text = path.read_text(errors="replace")
    marker = "#" * level + " "
    count = 0
    for _line_no, line, _spans in _lines_excluding_fences(text):
        if not line.startswith(marker):
            continue
        title = line[len(marker) :].strip()
        # A heading carries its rule id in backticks; compare on the prose half.
        bare = re.sub(r"\s*\(`[^`]+`\)\s*$", "", title).strip()
        if bare in exclude or title in exclude:
            continue
        count += 1
    return count


def _probe_md_heading_count(path: Path, level: int, exclude: list[str]) -> int:
    count = _count_md_headings(path, level, exclude)
    if count == 0:
        raise CopyRegistryError(f"no level-{level} headings found in {path}")
    return count


def _probe_md_heading_count_glob(root: Path, glob: str, level: int, exclude: list[str]) -> int:
    """A registry spread across a hub's spokes: the cardinality is the sum over the set,
    which no single-file probe can reach."""
    paths = sorted(p for p in root.glob(glob) if p.is_file() and not any(d in p.parts for d in PRUNE_DIRS))
    if not paths:
        raise CopyRegistryError(f"probe glob {glob!r} matched no file under {root}")
    count = sum(_count_md_headings(path, level, exclude) for path in paths)
    if count == 0:
        raise CopyRegistryError(f"no level-{level} headings found under {root}/{glob}")
    return count


def _probe_regex_count(path: Path, pattern: str) -> int:
    try:
        hits = len(re.findall(pattern, path.read_text(errors="replace")))
    except re.error as exc:
        raise CopyRegistryError(f"probe pattern {pattern!r} is not a valid regex: {exc}") from exc
    if hits == 0:
        raise CopyRegistryError(f"probe pattern {pattern!r} matched nothing in {path}")
    return hits


def _probe_py_tuple_len(path: Path, name: str) -> int:
    try:
        tree = ast.parse(path.read_text(errors="replace"))
    except SyntaxError as exc:
        raise CopyRegistryError(f"probe file {path} does not parse: {exc}") from exc
    for node in tree.body:
        targets = (
            [node.target] if isinstance(node, ast.AnnAssign) else node.targets if isinstance(node, ast.Assign) else []
        )
        for target in targets:
            if isinstance(target, ast.Name) and target.id == name:
                value = node.value
                if isinstance(value, (ast.Tuple, ast.List, ast.Set)):
                    return len(value.elts)
                raise CopyRegistryError(f"{name} in {path} is not a tuple/list/set literal")
    raise CopyRegistryError(f"{name} not found at module level in {path}")


def _probe_dir_file_count(root: Path, glob: str) -> int:
    if not root.is_dir():
        raise CopyRegistryError(f"probe dir {root} does not exist")
    hits = len([p for p in root.glob(glob) if p.is_file()])
    if hits == 0:
        raise CopyRegistryError(f"probe glob {glob!r} matched no file in {root}")
    return hits


def _probe_glob_count(root: Path, glob: str) -> int:
    hits = len([p for p in root.glob(glob) if p.is_file() and not any(d in p.parts for d in PRUNE_DIRS)])
    if hits == 0:
        raise CopyRegistryError(f"probe glob {glob!r} matched no file under {root}")
    return hits


def _resolve_probe(probe: dict, roots: dict[str, Path]) -> int:
    kind = probe.get("kind")
    repo = probe.get("repo")
    if repo not in KNOWN_PROBE_REPOS:
        raise CopyRegistryError(f"probe names repo {repo!r}, not one of {sorted(KNOWN_PROBE_REPOS)}")
    root = roots.get(repo)
    if root is None:
        raise ProbeRepoUnavailable(repo)
    if kind == "md-table-rows":
        return _probe_md_table_rows(_probe_file(root, probe["file"]), probe["section"])
    if kind == "md-heading-count":
        return _probe_md_heading_count(
            _probe_file(root, probe["file"]), int(probe.get("level", 2)), probe.get("exclude", [])
        )
    if kind == "md-heading-count-glob":
        return _probe_md_heading_count_glob(
            root, probe["glob"], int(probe.get("level", 2)), probe.get("exclude", [])
        )
    if kind == "regex-count":
        return _probe_regex_count(_probe_file(root, probe["file"]), probe["pattern"])
    if kind == "py-tuple-len":
        return _probe_py_tuple_len(_probe_file(root, probe["file"]), probe["name"])
    if kind == "dir-file-count":
        return _probe_dir_file_count(root / probe["dir"], probe.get("glob", "*.md"))
    if kind == "glob-count":
        return _probe_glob_count(root, probe["glob"])
    raise CopyRegistryError(f"unknown probe kind {kind!r}")


# The repos a census may probe or site: this harness plus the checkouts it reads.
KNOWN_PROBE_REPOS = frozenset({"blizzard-context", "blizzard", "blizzard-mock"})

_SITE_ROLES = {"owner", "allowed"}

# Each probe kind and the keys `_resolve_probe` indexes for it. Validated at load so a
# hand-edited census fails as a census error rather than a KeyError out of `run()`.
_PROBE_REQUIRED_KEYS = {
    "md-table-rows": ("repo", "file", "section"),
    "md-heading-count": ("repo", "file"),
    "md-heading-count-glob": ("repo", "glob"),
    "regex-count": ("repo", "file", "pattern"),
    "py-tuple-len": ("repo", "file", "name"),
    "dir-file-count": ("repo", "dir"),
    "glob-count": ("repo", "glob"),
}


def load_copy_registry(path: Path = REGISTRY_COPIES) -> list[dict]:
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise CopyRegistryError(f"cannot read {path}: {exc}") from exc
    entries = data.get("registries")
    if not isinstance(entries, list) or not entries:
        raise CopyRegistryError(f"{path} declares no registries")
    for entry in entries:
        for field in ("id", "what", "noun", "owner", "probe", "sites"):
            if field not in entry:
                raise CopyRegistryError(f"registry {entry.get('id', '?')!r} is missing {field!r}")
        probe = entry["probe"]
        kind = probe.get("kind") if isinstance(probe, dict) else None
        if kind not in _PROBE_REQUIRED_KEYS:
            raise CopyRegistryError(
                f"registry {entry['id']!r} has probe kind {kind!r}, not one of {sorted(_PROBE_REQUIRED_KEYS)}"
            )
        for key in _PROBE_REQUIRED_KEYS[kind]:
            if key not in probe:
                raise CopyRegistryError(f"registry {entry['id']!r}'s {kind} probe is missing {key!r}")
            if not isinstance(probe[key], str):
                raise CopyRegistryError(f"registry {entry['id']!r}'s probe {key!r} must be a string")
        if "level" in probe and not isinstance(probe["level"], int):
            raise CopyRegistryError(f"registry {entry['id']!r}'s probe 'level' must be an integer")
        for field in ("noun", "line_requires"):
            expr = entry.get(field)
            if expr is None:
                continue
            try:
                re.compile(expr)
            except (re.error, TypeError) as exc:
                raise CopyRegistryError(f"registry {entry['id']!r}'s {field} is not a valid regex: {exc}") from exc
        for site in entry["sites"]:
            for field in ("repo", "file", "role", "reason"):
                if field not in site:
                    raise CopyRegistryError(f"a site of {entry['id']!r} is missing {field!r}")
            if site["repo"] not in KNOWN_PROBE_REPOS:
                raise CopyRegistryError(
                    f"a site of {entry['id']!r} names repo {site['repo']!r}, not one of {sorted(KNOWN_PROBE_REPOS)}"
                )
            if site["role"] not in _SITE_ROLES:
                raise CopyRegistryError(
                    f"a site of {entry['id']!r} has role {site['role']!r}, not one of {sorted(_SITE_ROLES)}"
                )
            if not str(site["reason"]).strip():
                raise CopyRegistryError(f"a site of {entry['id']!r} carries an empty reason")
    return entries


def check_F(
    swept: list[tuple[str, str, str]],
    entries: list[dict],
    roots: dict[str, Path],
) -> list[Finding]:
    """`swept` is (repo, relfile, text); the contract this implements is the module
    docstring's. An entry whose probe repo is absent is skipped with a `warn` and does
    not discard the findings of the entries around it."""
    findings: list[Finding] = []
    swept_files = {(repo, relfile) for repo, relfile, _text in swept}
    for entry in entries:
        try:
            actual = _resolve_probe(entry["probe"], roots)
        except ProbeRepoUnavailable as exc:
            findings.append(
                Finding("F", "warn", f"{entry['what']}: probe needs the {exc} checkout, which is absent — entry skipped")
            )
            continue
        except CopyRegistryError as exc:
            # Scoped to this entry so one unresolvable probe leaves every other
            # registry's verdict intact and still reaches the reader.
            findings.append(
                Finding(
                    "F",
                    "fail",
                    f"{entry['what']}: probe cannot resolve — {exc}",
                    f"scripts/{REGISTRY_COPIES.name}",
                    None,
                    "Fix the probe, or the owner it names if that owner moved.",
                )
            )
            continue

        try:
            declared = {(s["repo"], s["file"]) for s in entry["sites"]}
            absent_repos = {repo for repo, _f in declared if repo not in roots}
            if absent_repos:
                findings.append(
                    Finding(
                        "F",
                        "warn",
                        f"{entry['what']}: site(s) live in the {', '.join(sorted(absent_repos))} checkout, "
                        f"which is absent — entry skipped",
                    )
                )
                continue
            unreachable = declared - swept_files
            if unreachable:
                # A site the sweep never reads could only ever report "no longer observed",
                # sending the author to delete a registration that is correct. Every repo
                # involved is present here, so this really is a census defect.
                raise CopyRegistryError(
                    f"registry {entry['id']!r} declares site(s) outside check F's swept set: "
                    + ", ".join(f"{r}/{f}" for r, f in sorted(unreachable))
                )

            requires = None
            if entry.get("line_requires"):
                try:
                    requires = re.compile(entry["line_requires"])
                except re.error as exc:
                    raise CopyRegistryError(f"registry {entry['id']!r} has an invalid line_requires: {exc}") from exc

            entry_findings: list[Finding] = []
            seen: set[tuple[str, str]] = set()
            for repo, relfile, text in swept:
                for first_line, unit, owners in _prose_units(text):
                    if requires is not None and not requires.search(unit):
                        continue
                    for value, line_no, snippet in _stated_counts_located(unit, owners, first_line, entry["noun"]):
                        key = (repo, relfile)
                        if key not in declared:
                            entry_findings.append(
                                Finding(
                                    "F",
                                    "fail",
                                    f"unregistered count of {entry['what']}: `{snippet}` — owner is {entry['owner']}",
                                    f"{repo}/{relfile}",
                                    line_no,
                                    "Reduce it to a pointer at the owner; or, if the phrase is unrelated to that "
                                    "registry, narrow the entry's `line_requires`; or register the site in "
                                    "scripts/registry-copies.json with the reason it survives.",
                                )
                            )
                            continue
                        seen.add(key)
                        if value != actual:
                            entry_findings.append(
                                Finding(
                                    "F",
                                    "fail",
                                    f"{entry['what']} drifted: this site states {value}, {entry['owner']} has {actual} — `{snippet}`",
                                    f"{repo}/{relfile}",
                                    line_no,
                                    f"Update the copy to {actual}, or reduce it to a pointer at the owner.",
                                )
                            )
            for site in entry["sites"]:
                key = (site["repo"], site["file"])
                if key not in seen:
                    entry_findings.append(
                        Finding(
                            "F",
                            "fail",
                            f"registered count of {entry['what']} is no longer observed at this site — "
                            f"the registration outlived the prose it exempts",
                            f"{site['repo']}/{site['file']}",
                            None,
                            "Delete the site from scripts/registry-copies.json, or restore the count if its "
                            "sentence was reworded past the entry's `line_requires`.",
                        )
                    )
        except CopyRegistryError as exc:
            # Same isolation as the probe above: a defect in one entry's own
            # declaration must not take the other entries' verdicts with it.
            findings.append(
                Finding(
                    "F",
                    "fail",
                    f"{entry['what']}: census entry unusable — {exc}",
                    f"scripts/{REGISTRY_COPIES.name}",
                    None,
                    "Fix this entry in scripts/registry-copies.json.",
                )
            )
            continue
        findings += entry_findings
        if not entry_findings:
            findings.append(
                Finding("F", "pass", f"{entry['what']}: {actual}, {len(entry['sites'])} registered site(s)")
            )
    return findings


# --------------------------------------------------------------------------
# Check G — the shared Vale rule and its pin stay identical across blizzard,
# blizzard-mock, and blizzard-context
# --------------------------------------------------------------------------

PROCESS_REFERENCE_RULE_REL = "styles/Blizzard/ProcessReference.yml"

_VALE_PIN_RE = re.compile(r"vale@([0-9]+(?:\.[0-9]+){1,2})")


def _load_mise_tool_pin(root: Path, tool: str) -> str | None:
    path = root / "mise.toml"
    if not path.is_file():
        return None
    try:
        with path.open("rb") as fh:
            data = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        return None
    value = data.get("tools", {}).get(tool)
    return value if isinstance(value, str) else None


def _inline_vale_pin(path: Path) -> str | None:
    if not path.is_file():
        return None
    m = _VALE_PIN_RE.search(path.read_text(errors="replace"))
    return m.group(1) if m else None


def check_G(repo_root: Path, checkouts: dict[str, Path]) -> list[Finding]:
    """The rule is written once, in blizzard-context, and copied byte-for-byte into
    blizzard and blizzard-mock; a sibling checkout that is simply absent is a skip, the
    same shape check A's missing-checkout case uses, never a fail invented from a
    comparison that never had both sides."""
    findings: list[Finding] = []
    own_rule = repo_root / PROCESS_REFERENCE_RULE_REL
    if not own_rule.is_file():
        findings.append(
            Finding(
                "G",
                "fail",
                f"{PROCESS_REFERENCE_RULE_REL} not found in blizzard-context",
                PROCESS_REFERENCE_RULE_REL,
                None,
                "Add the shared rule.",
            )
        )
        return findings
    own_bytes = own_rule.read_bytes()

    for repo in ("blizzard", "blizzard-mock"):
        root = checkouts.get(repo)
        if root is None:
            findings.append(
                Finding("G", "warn", f"{repo} checkout not found — byte-identity and pin checks skipped for it")
            )
            continue
        sibling_rule = root / PROCESS_REFERENCE_RULE_REL
        sibling_relfile = f"{repo}/{PROCESS_REFERENCE_RULE_REL}"
        if not sibling_rule.is_file():
            findings.append(
                Finding(
                    "G",
                    "fail",
                    f"{sibling_relfile} not found",
                    sibling_relfile,
                    None,
                    "Copy the rule from blizzard-context byte-for-byte.",
                )
            )
        elif sibling_rule.read_bytes() != own_bytes:
            findings.append(
                Finding(
                    "G",
                    "fail",
                    f"{sibling_relfile} is not byte-identical to blizzard-context's copy",
                    sibling_relfile,
                    None,
                    "Copy blizzard-context's styles/Blizzard/ProcessReference.yml byte-for-byte.",
                )
            )
        else:
            findings.append(Finding("G", "pass", f"{sibling_relfile} is byte-identical to blizzard-context's copy"))

    own_pin_sources = {
        "blizzard-context/.github/workflows/gate.yml": _inline_vale_pin(
            repo_root / ".github" / "workflows" / "gate.yml"
        ),
        "blizzard-context/verifiability.md": _inline_vale_pin(repo_root / "verifiability.md"),
    }
    for source, pin in own_pin_sources.items():
        if pin is None:
            findings.append(
                Finding("G", "fail", f"{source}'s vale pin could not be resolved", remediation="Pin `vale@<version>` there.")
            )
    resolved_own = {pin for pin in own_pin_sources.values() if pin is not None}
    if len(resolved_own) > 1:
        findings.append(
            Finding(
                "G",
                "fail",
                f"blizzard-context's own vale pins disagree across gate.yml/verifiability.md: "
                f"{sorted(resolved_own)}",
                remediation="Bring every in-repo mention of the vale pin to the same version.",
            )
        )

    pins: dict[str, str | None] = {"blizzard-context": sorted(resolved_own)[0] if resolved_own else None}
    for repo in ("blizzard", "blizzard-mock"):
        root = checkouts.get(repo)
        if root is not None:
            pins[repo] = _load_mise_tool_pin(root, "vale")

    for repo, pin in pins.items():
        if pin is None:
            findings.append(Finding("G", "fail", f"{repo}'s vale pin could not be resolved"))
    resolved = {repo: pin for repo, pin in pins.items() if pin is not None}
    if len(set(resolved.values())) > 1:
        findings.append(
            Finding(
                "G",
                "fail",
                f"vale pin disagreement: {', '.join(f'{r}={p}' for r, p in sorted(resolved.items()))}",
                remediation="Bring every repo's vale pin to the same version.",
            )
        )
    elif len(resolved) == 3:
        findings.append(Finding("G", "pass", f"vale pinned at {next(iter(resolved.values()))} in all three repos"))
    return findings


# --------------------------------------------------------------------------
# Check H — layer tables against their gate data
# --------------------------------------------------------------------------

# Each layer table in the docs mirrors data a gate holds: where the table lives, which
# section it sits under, how it is picked out, and the
# gate file and name holding its edges.
LAYER_TABLES_DOC_FRONTEND = "architecture/frontend-structure/placement.md"
LAYER_GATE_JS = "web/scripts/structural-gate.js"

# (doc file, section marker, how the table is picked out, gate file, gate name)
# The frontend tables all share one header and are told apart by the project name opening
# the paragraph above.
LAYER_TABLES = (
    (LAYER_TABLES_DOC_FRONTEND, "bzh:frontend-package-layers", ("lead", "fleet"), LAYER_GATE_JS, "FLEET_LAYERS"),
    (LAYER_TABLES_DOC_FRONTEND, "bzh:frontend-package-layers", ("lead", "runner"), LAYER_GATE_JS, "RUNNER_LAYERS"),
)


def _doc_layer_tables(text: str, marker: str) -> list[tuple[str, int, list[str], list[tuple[int, list[str]]]]]:
    """Every table in the ``## `` section whose heading carries ``marker``: the paragraph
    opening just above it, the table's first line, its header cells, and its body rows as
    (line, cells)."""
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("## ") and marker in ln), None)
    if start is None:
        return []
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    tables = []
    i = start + 1
    while i < end:
        if not lines[i].startswith("|"):
            i += 1
            continue
        first = i
        block = []
        while i < end and lines[i].startswith("|"):
            block.append((i + 1, [c.strip() for c in lines[i].strip().strip("|").split("|")]))
            i += 1
        j = first - 1
        while j > start and not lines[j].strip():
            j -= 1
        k = j
        while k > start and lines[k - 1].strip():
            k -= 1
        lead = " ".join(lines[k : j + 1])
        tables.append((lead, first + 1, block[0][1], block[2:]))
    return tables


def _doc_layer_edges(header: list[str], rows: list[tuple[int, list[str]]]) -> dict[str, frozenset[str]]:
    """Unit -> its "May import" edges; the unit column is the header named Package, Node, or Unit."""
    unit_col = next(i for i, h in enumerate(header) if h in ("Package", "Node", "Unit"))
    edges: dict[str, frozenset[str]] = {}
    for _line, cells in rows:
        unit = re.search(r"`([^`]+)`", cells[unit_col])
        if unit is None:
            continue
        edges[unit.group(1)] = frozenset(re.findall(r"`([^`]+)`", cells[-1]))
    return edges


def _js_layer_edges(path: Path, name: str) -> dict[str, frozenset[str]] | None:
    """The object literal assigned to ``const name``, its values arrays of string literals."""
    match = re.search(r"^const " + re.escape(name) + r" = \{(.*?)^\};", path.read_text(), re.MULTILINE | re.DOTALL)
    if match is None:
        return None
    entry = re.compile(r"(?:'([^']+)'|([A-Za-z_]\w*))\s*:\s*\[(.*?)\]", re.DOTALL)
    return {
        (quoted or bare): frozenset(re.findall(r"'([^']+)'", members))
        for quoted, bare, members in entry.findall(match.group(1))
    }


def check_H(repo_root: Path, checkouts: dict[str, Path]) -> list[Finding]:
    """A doc layer table and the gate data it mirrors must hold the same units and the same
    edges per unit; a missing table or gate name is a fail, since the comparison cannot
    be made without it. An absent blizzard checkout is the caller's skip."""
    findings: list[Finding] = []
    blizzard = checkouts["blizzard"]
    docs: dict[str, str] = {}
    for doc_rel, marker, pick, gate_rel, gate_name in LAYER_TABLES:
        if doc_rel not in docs:
            doc_path = repo_root / doc_rel
            docs[doc_rel] = doc_path.read_text(errors="replace") if doc_path.is_file() else ""
        kind, wanted = pick
        table = next(
            (
                t
                for t in _doc_layer_tables(docs[doc_rel], marker)
                if (kind == "header" and wanted in t[2]) or (kind == "lead" and t[0].startswith(f"`{wanted}`"))
            ),
            None,
        )
        if table is None:
            findings.append(
                Finding(
                    "H",
                    "fail",
                    f"no layer table for {gate_name} under {marker} in {doc_rel}",
                    doc_rel,
                    None,
                    f"Restore the table the gate's {gate_name} mirrors.",
                )
            )
            continue
        gate_path = blizzard / gate_rel
        gate = None
        if gate_path.is_file():
            gate = _js_layer_edges(gate_path, gate_name)
        if gate is None:
            findings.append(
                Finding(
                    "H",
                    "fail",
                    f"{gate_name} not found in blizzard {gate_rel}",
                    doc_rel,
                    table[1],
                    f"Restore {gate_name}, or update LAYER_TABLES if the gate data moved.",
                )
            )
            continue
        doc = _doc_layer_edges(table[2], table[3])
        problems = []
        for unit in sorted(doc.keys() - gate.keys()):
            problems.append(f"unit `{unit}` is only in the doc table")
        for unit in sorted(gate.keys() - doc.keys()):
            problems.append(f"unit `{unit}` is only in {gate_name}")
        for unit in sorted(doc.keys() & gate.keys()):
            if doc[unit] != gate[unit]:
                only_doc = sorted(doc[unit] - gate[unit])
                only_gate = sorted(gate[unit] - doc[unit])
                problems.append(f"`{unit}` edges differ (doc only: {only_doc}, gate only: {only_gate})")
        if problems:
            findings.append(
                Finding(
                    "H",
                    "fail",
                    f"layer table drifted from {gate_name} in blizzard {gate_rel}: " + "; ".join(problems),
                    doc_rel,
                    table[1],
                    f"Change the doc table and {gate_name} together so they list the same edges.",
                )
            )
        else:
            findings.append(Finding("H", "pass", f"{gate_name} matches its doc table ({len(doc)} units)"))
    return findings


# --------------------------------------------------------------------------
# Check I — escalation causes against their enum
# --------------------------------------------------------------------------

# The doc's closed cause vocabulary mirrors blizzard's enum: where the table lives, the
# section it opens, the column holding the causes, and the enum file and class.
ESCALATION_DOC = "domain/humans/escalation.md"
ESCALATION_SECTION = "## Why it escalated"
ESCALATION_COLUMN = "Cause"
ESCALATION_ENUM_PY = "src/blizzard/foundation/escalation_causes.py"
ESCALATION_ENUM_CLASS = "EscalationCause"


def _doc_escalation_causes(text: str) -> tuple[int | None, set[str] | str]:
    """(table line, causes) from the first table under ``ESCALATION_SECTION``, or
    (line or None, the reason the table cannot be read)."""
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.strip() == ESCALATION_SECTION), None)
    if start is None:
        return None, f"no `{ESCALATION_SECTION}` section"
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    first = next((i for i in range(start + 1, end) if lines[i].startswith("|")), None)
    if first is None:
        return None, f"no table under `{ESCALATION_SECTION}`"
    rows = []
    i = first
    while i < end and lines[i].startswith("|"):
        rows.append((i + 1, [c.strip() for c in lines[i].strip().strip("|").split("|")]))
        i += 1
    header = rows[0][1]
    if ESCALATION_COLUMN not in header:
        return first + 1, f"the table under `{ESCALATION_SECTION}` has no {ESCALATION_COLUMN} column"
    col = header.index(ESCALATION_COLUMN)
    causes: set[str] = set()
    for line, cells in rows[2:]:
        cell = cells[col] if col < len(cells) else ""
        match = re.fullmatch(r"`([^`]+)`", cell)
        if match is None:
            return line, f"{ESCALATION_COLUMN} cell on line {line} is not exactly one backticked value: {cell!r}"
        causes.add(match.group(1))
    if not causes:
        return first + 1, f"the table under `{ESCALATION_SECTION}` lists no causes"
    return first + 1, causes


def _enum_escalation_causes(path: Path) -> set[str] | str:
    """The string-literal members of ``ESCALATION_ENUM_CLASS``, or the reason they cannot be read."""
    if not path.is_file():
        return "file not found"
    try:
        tree = ast.parse(path.read_text(errors="replace"))
    except SyntaxError as exc:
        return f"unparsable: {exc.msg} (line {exc.lineno})"
    cls = next(
        (n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == ESCALATION_ENUM_CLASS),
        None,
    )
    if cls is None:
        return f"no class {ESCALATION_ENUM_CLASS}"
    values: set[str] = set()
    for node in cls.body:
        if isinstance(node, ast.Assign):
            names, value = [t.id for t in node.targets if isinstance(t, ast.Name)], node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None and isinstance(node.target, ast.Name):
            names, value = [node.target.id], node.value
        else:
            continue
        if not (isinstance(value, ast.Constant) and isinstance(value.value, str)):
            return f"member {', '.join(names) or '?'} of {ESCALATION_ENUM_CLASS} is not a string literal"
        values.add(value.value)
    if not values:
        return f"class {ESCALATION_ENUM_CLASS} has no members"
    return values


def check_I(repo_root: Path, checkouts: dict[str, Path]) -> list[Finding]:
    """The doc's escalation-cause table and blizzard's ``EscalationCause`` must hold the same
    causes; input the comparison cannot use is a fail naming it. An absent blizzard checkout
    is the caller's skip."""
    doc_path = repo_root / ESCALATION_DOC
    if not doc_path.is_file():
        return [Finding("I", "fail", f"escalation doc not found: {ESCALATION_DOC}", ESCALATION_DOC, None, "Restore the doc, or update ESCALATION_DOC if it moved.")]
    line, doc = _doc_escalation_causes(doc_path.read_text(errors="replace"))
    if isinstance(doc, str):
        return [Finding("I", "fail", f"{ESCALATION_DOC}: {doc}", ESCALATION_DOC, line, "Restore the cause table, one backticked cause per row.")]
    enum = _enum_escalation_causes(checkouts["blizzard"] / ESCALATION_ENUM_PY)
    if isinstance(enum, str):
        return [
            Finding(
                "I",
                "fail",
                f"blizzard {ESCALATION_ENUM_PY}: {enum}",
                ESCALATION_DOC,
                line,
                f"Restore {ESCALATION_ENUM_CLASS} as string-literal members, or update ESCALATION_ENUM_PY if it moved.",
            )
        ]
    problems = []
    if doc - enum:
        problems.append(f"only in the doc table: {', '.join(sorted(doc - enum))}")
    if enum - doc:
        problems.append(f"only in {ESCALATION_ENUM_CLASS}: {', '.join(sorted(enum - doc))}")
    if problems:
        return [
            Finding(
                "I",
                "fail",
                f"escalation causes drifted from {ESCALATION_ENUM_CLASS} in blizzard {ESCALATION_ENUM_PY}: " + "; ".join(problems),
                ESCALATION_DOC,
                line,
                f"Change the doc table and {ESCALATION_ENUM_CLASS} together so they list the same causes.",
            )
        ]
    return [Finding("I", "pass", f"{ESCALATION_ENUM_CLASS} matches its doc table ({len(doc)} causes)")]


# --------------------------------------------------------------------------
# Interpreter / collection
# --------------------------------------------------------------------------


#: The exemplar suite collects beside ``tests/``, so a citation of an exemplar test resolves like any other.
EXEMPLAR_TEST_ROOTS = ("exemplars/python/tests/",)


def _resolve_interpreter(blizzard_root: Path) -> list[str] | None:
    venv_python = blizzard_root / ".venv" / "bin" / "python"
    if venv_python.is_file():
        return [str(venv_python), "-m", "pytest"]
    if shutil.which("uv"):
        return ["uv", "run", "--project", str(blizzard_root), "python", "-m", "pytest"]
    return None


def _collect(cmd_prefix: list[str], blizzard_root: Path, marker: str) -> list[str] | None:
    roots = ["tests/"] + [root for root in EXEMPLAR_TEST_ROOTS if (blizzard_root / root).is_dir()]
    cmd = cmd_prefix + ["-m", marker, *roots, "--collect-only", "-q"]
    try:
        result = subprocess.run(cmd, cwd=blizzard_root, capture_output=True, text=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode not in (0, 5):
        return None
    nodes = [ln.strip() for ln in result.stdout.splitlines() if "::" in ln]
    return nodes


def _collect_playwright(blizzard_root: Path) -> dict[str, set[str]] | None:
    """Collect service-, ui- and journey-project file/title pairs; an empty mapping is a valid listing."""
    tests_root = blizzard_root / "tests"
    try:
        result = subprocess.run(["npx", "playwright", "test", "--list", "--reporter=json"], cwd=tests_root, capture_output=True, text=True, timeout=180)
        if result.returncode != 0:
            return None
        listing = json.loads(result.stdout)
        root_dir = Path(listing["config"]["rootDir"])
        suites = listing["suites"]
        if not isinstance(suites, list) or not isinstance(listing["errors"], list) or listing["errors"]:
            return None
        collected: dict[str, set[str]] = {}

        def visit(suite: dict, parents: list[str], *, root: bool = False, source: str | None = None) -> None:
            title = suite["title"]
            if not isinstance(title, str):
                raise ValueError("invalid suite title")
            if root:
                source = suite.get("file")
            names = parents + ([] if root else [title])
            for spec in suite["specs"]:
                for test in spec["tests"]:
                    if test["projectName"].startswith("service-") or test["projectName"] == "journey" or re.fullmatch(r"ui(-.+)?", test["projectName"]):
                        # A helper may register a test from another file (e.g. traced()); the root
                        # suite names the spec that owns it, while spec.file names the helper.
                        path = (root_dir / (source or spec["file"])).resolve().relative_to(blizzard_root.resolve()).as_posix()
                        collected.setdefault(path, set()).add(" ".join(names + [spec["title"]]))
                        collected[path].add(spec["title"])
            for child in suite.get("suites", []):
                visit(child, names, source=source)

        for suite in suites:
            visit(suite, [], root=True)
        return collected
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError, AttributeError):
        return None


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

# Every check `run()` may execute — the set `--gate` compares its actually-run
# checks against, so a check dropped by a missing checkout, interpreter, or
# registry input (rather than run and passing) is caught explicitly instead
# of inferred from warn text.
ALL_CHECKS = ("A", "B1", "B2", "C2", "D", "D2", "E", "F", "G", "H", "I")

# Check F's swept markdown inside each sibling checkout. This dict instantiates
# `bzh:one-prose-home` §Scope's Binds list, one glob per bound tree that can hold
# markdown, so the census cannot probe a repo whose prose the check never reads. The
# rule's Scope slot points here rather than restating the patterns.
SWEPT_CHECKOUT_GLOBS = {
    "blizzard": ("README.md", "docs/**/*.md", "src/**/*.md", "tests/**/*.md", "web/projects/**/*.md"),
    "blizzard-mock": ("src/**/*.md",),
}

# §Scope's generated-output exclusions, as path prefixes relative to their checkout.
# Generated trees are mirrors of an owner, never independent sites, so a count in one
# is not a copy to dispose of.
SWEPT_EXCLUDED_PREFIXES = {
    "blizzard": (
        ("src", "blizzard", "static"),
        ("web", "projects", "fleet", "src", "lib", "api"),
        ("tests", "harness", "client", "wire"),
    ),
    "blizzard-mock": (),
}


def _swept_excluded(repo: str, rel_parts: tuple[str, ...]) -> bool:
    return any(rel_parts[: len(prefix)] == prefix for prefix in SWEPT_EXCLUDED_PREFIXES.get(repo, ()))


def run(repo_root: Path, blizzard_root: Path, blizzard_mock_root: Path, gate: bool) -> tuple[list[Finding], int]:
    findings: list[Finding] = []
    executed: set[str] = set()
    registry_input_missing = False

    checkouts: dict[str, Path] = {}
    if blizzard_root.is_dir():
        checkouts["blizzard"] = blizzard_root
    else:
        findings.append(
            Finding(
                "A",
                "warn",
                f"blizzard checkout not found at {blizzard_root} — checks A, B1, B2, C2, D, D2 skipped for blizzard-scoped citations",
            )
        )
    if blizzard_mock_root.is_dir():
        checkouts["blizzard-mock"] = blizzard_mock_root
    else:
        findings.append(
            Finding(
                "A",
                "warn",
                f"blizzard-mock checkout not found at {blizzard_mock_root} — check A skipped for blizzard-mock-scoped citations",
            )
        )

    collect_cache: dict[str, list[str] | None] = {}
    playwright: dict[str, set[str]] | None = None
    if "blizzard" in checkouts:
        playwright = _collect_playwright(checkouts["blizzard"])
        if playwright is None:
            findings.append(Finding("B1", "warn", "Playwright JSON listing failed or was malformed — checks A, B1, B2 incomplete"))
        interpreter = _resolve_interpreter(checkouts["blizzard"])
        if interpreter is None:
            findings.append(
                Finding("B1", "warn", "no python interpreter resolvable (.venv or uv) — checks B1, B2 skipped")
            )
        else:
            for marker in MARKERS:
                nodes = _collect(interpreter, checkouts["blizzard"], marker)
                collect_cache[marker] = nodes
                if nodes is None:
                    findings.append(
                        Finding(
                            "B1",
                            "warn",
                            f"pytest collection failed for `-m {marker}` — checks needing it are incomplete for this marker",
                        )
                    )

    verification_dir = repo_root / "verification"
    verification_files: list[tuple[str, str]] = []
    for path in _md_files(verification_dir):
        verification_files.append((_relpath(path, repo_root), path.read_text(errors="replace")))
    if not verification_files:
        findings.append(
            Finding(
                "A",
                "warn",
                f"no markdown files found under {_relpath(verification_dir, repo_root)} — the registry sweep is empty",
            )
        )
        registry_input_missing = True

    all_md_files: list[tuple[str, str]] = []
    for path in _md_files(repo_root):
        all_md_files.append((_relpath(path, repo_root), path.read_text(errors="replace")))

    blizzard_md_path = verification_dir / "blizzard.md"
    if not blizzard_md_path.is_file():
        findings.append(
            Finding("A", "warn", f"expected registry input not found: {_relpath(blizzard_md_path, repo_root)}")
        )
        registry_input_missing = True

    # The command detail is a routing hub plus a spoke tree — a group's spoke may
    # itself be a hub over per-method spokes a directory down — and the
    # `### <method-id>` sections B2/C2 parse live in the leaves. The walk is
    # recursive for that reason. Both checks run per file, so a finding keeps the
    # spoke's own path and line.
    commands_path = verification_dir / "blizzard" / "commands.md"
    commands_relfile = _relpath(commands_path, repo_root)
    commands_text = commands_path.read_text(errors="replace") if commands_path.is_file() else ""
    if not commands_text:
        findings.append(
            Finding("A", "warn", f"expected registry input not found: {commands_relfile} — checks B2, C2 skipped")
        )
        registry_input_missing = True

    command_docs: list[tuple[str, str]] = []
    for spoke in _md_files(verification_dir / "blizzard" / "commands"):
        spoke_text = spoke.read_text(errors="replace")
        if spoke_text:
            command_docs.append((_relpath(spoke, repo_root), spoke_text))
    if commands_text and not any(_sections(text, "###") for _, text in command_docs):
        # The hub carries no sections of its own, so an empty spoke directory
        # leaves B2/C2 with nothing to read while every input still "exists".
        findings.append(
            Finding(
                "A",
                "warn",
                "expected registry input not found: verification/blizzard/commands/**/*.md "
                "`### <method-id>` sections — checks B2, C2 skipped",
            )
        )
        registry_input_missing = True
        command_docs = []

    # Effectiveness, not attempt: a check enters `executed` only when the
    # inputs it draws on were actually present, so a check that ran against
    # an empty/partial `collect_cache` (an unresolved interpreter, or one
    # marker's collection failing) lands in `skipped` exactly like a check
    # that never ran at all — `--gate` does not distinguish the two.
    markers_ok = {m: collect_cache.get(m) is not None for m in MARKERS}
    all_markers_ok = all(markers_ok.values()) and playwright is not None
    tier_markers_ok = all(markers_ok[m] for m in TIER_METHODS.values() if m in markers_ok) and playwright is not None

    findings += check_A(verification_files, checkouts, collect_cache, playwright)
    # Check A's own node-id function-half assert (the `::func` half of a
    # citation) draws on every marker's collected nodes, same as B1 below.
    # A missing blizzard-mock checkout leaves blizzard-mock-scoped citations
    # unresolvable (downgraded to warn, never a fail), so A never actually
    # ran to completion against its full required inputs either.
    if all_markers_ok and "blizzard-mock" in checkouts:
        executed.add("A")

    if "blizzard" in checkouts:
        findings += check_B1(verification_files, checkouts["blizzard"], collect_cache, playwright)
        if all_markers_ok:
            executed.add("B1")
        if command_docs:
            for relfile, text in command_docs:
                findings += check_B2(relfile, text, checkouts["blizzard"], collect_cache, playwright)
            if tier_markers_ok:
                executed.add("B2")
        if command_docs:
            for relfile, text in command_docs:
                findings += check_C2(relfile, text, checkouts["blizzard"])
            executed.add("C2")

        mise_tasks_readable = _load_mise_tasks(checkouts["blizzard"]) is not None
        npm_scripts_readable = _load_npm_scripts(checkouts["blizzard"]) is not None
        findings += check_D(verification_files, checkouts["blizzard"])
        if mise_tasks_readable and npm_scripts_readable:
            executed.add("D")
        findings += check_D2(verification_files, checkouts["blizzard"])
        if mise_tasks_readable:
            executed.add("D2")

    findings += check_E(all_md_files)
    executed.add("E")

    # Check F sweeps this repo's markdown *and* each sibling checkout's bound markdown,
    # so a count copied into a README is caught by the same census as one copied into a
    # spoke. A checkout that is absent leaves the sweep partial — a skip, never a green.
    swept: list[tuple[str, str, str]] = [("blizzard-context", relfile, text) for relfile, text in all_md_files]
    for repo, patterns in SWEPT_CHECKOUT_GLOBS.items():
        root = checkouts.get(repo)
        if root is None:
            continue
        for pattern in patterns:
            for path in sorted(root.glob(pattern)):
                if not path.is_file() or any(d in path.parts for d in PRUNE_DIRS):
                    continue
                if _swept_excluded(repo, path.relative_to(root).parts):
                    continue
                swept.append((repo, _relpath(path, root), path.read_text(errors="replace")))
    try:
        # Read the census from the repo under check, not from beside this script:
        # `run()` is pointed at a fixture root by its own tests, and a census whose
        # probes name the real tree would be measuring a repo nobody asked about.
        copy_entries = load_copy_registry(repo_root / "scripts" / REGISTRY_COPIES.name)
        probe_roots = {"blizzard-context": repo_root, **checkouts}
        findings += check_F(swept, copy_entries, probe_roots)
        # F ran to completion only when every checkout its census probes was present;
        # a skipped entry (ProbeRepoUnavailable) leaves it out, exactly like a marker
        # whose collection failed leaves B1 out.
        needed = {e["probe"].get("repo") for e in copy_entries} - {"blizzard-context"}
        if needed <= set(checkouts) and set(SWEPT_CHECKOUT_GLOBS) <= set(checkouts):
            executed.add("F")
    except CopyRegistryError as exc:
        findings.append(
            Finding(
                "F",
                "fail",
                f"registry-count census unusable: {exc}",
                f"scripts/{REGISTRY_COPIES.name}",
                None,
                "Fix scripts/registry-copies.json, or the owner the failing probe names.",
            )
        )
        registry_input_missing = True

    findings += check_G(repo_root, checkouts)
    if {"blizzard", "blizzard-mock"} <= set(checkouts):
        executed.add("G")

    if "blizzard" in checkouts:
        findings += check_H(repo_root, checkouts)
        executed.add("H")
        findings += check_I(repo_root, checkouts)
        executed.add("I")

    fail_count = sum(1 for f in findings if f.status == "fail")
    skipped = set(ALL_CHECKS) - executed
    if skipped:
        # Name them: `--gate` refuses a green on a skipped check, and a reader (or a
        # test) needs to know *which* check did not run without inferring it from
        # whichever warn happened to cause it.
        findings.append(
            Finding(
                "skipped",
                "warn",
                f"checks that did not run to completion against their full inputs: {', '.join(sorted(skipped))}",
            )
        )
    if gate and (fail_count or skipped or registry_input_missing):
        return findings, 1
    return findings, 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blizzard", default=None)
    parser.add_argument("--blizzard-mock", default=None)
    parser.add_argument("--gate", action="store_true")
    args = parser.parse_args(argv)

    repo_root = Path(__file__).resolve().parent.parent
    blizzard_root = Path(args.blizzard).resolve() if args.blizzard else (repo_root.parent / "blizzard").resolve()
    blizzard_mock_root = (
        Path(args.blizzard_mock).resolve() if args.blizzard_mock else (repo_root.parent / "blizzard-mock").resolve()
    )

    findings, exit_code = run(repo_root, blizzard_root, blizzard_mock_root, args.gate)
    for finding in findings:
        print(finding.to_json())
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
