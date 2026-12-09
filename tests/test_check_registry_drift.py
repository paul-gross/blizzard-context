#!/usr/bin/env python3
"""Stdlib-only fixture tests for scripts/check-registry-drift.py.

Builds fake registry-markdown trees and fake checkouts under ``tempfile``
directories and asserts each check's finding shape, including one silent
case per exclusion class. Collection-backed checks (A, B1, B2, C) run
against canned pytest nodes and Playwright listings, decoupled from how they
are obtained; dedicated tests prove the stub-interpreter collection and JSON
listing plumbing, so no real test runner is needed anywhere in this suite.
"""

from __future__ import annotations

import importlib.util
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "check-registry-drift.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("check_registry_drift", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


drift = _load_module()


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


def _shape(findings) -> list[tuple[str, str]]:
    return [(f.check, f.status) for f in findings]


def _messages(findings, check=None) -> list[str]:
    return [f.message for f in findings if check is None or f.check == check]


# --------------------------------------------------------------------------
# Check A — cited-path existence
# --------------------------------------------------------------------------


class CheckATests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.blizzard = self.root / "blizzard"
        self.blizzard_mock = self.root / "blizzard-mock"
        (self.blizzard / "tests").mkdir(parents=True)
        (self.blizzard_mock / "src").mkdir(parents=True)
        self.checkouts = {"blizzard": self.blizzard, "blizzard-mock": self.blizzard_mock}

    def _run(self, text: str, collect_cache=None):
        return drift.check_A([("verification/x.md", text)], self.checkouts, collect_cache or {})

    def test_missing_path_fails(self):
        text = "See `tests/test_does_not_exist.py` for detail."
        findings = self._run(text)
        self.assertEqual(_shape(findings), [("A", "fail")])

    def test_repo_prefixed_literals_resolve_in_named_checkout(self):
        _write(self.blizzard / "src" / "blizzard" / "x.py", "# x\n")
        _write(self.blizzard_mock / "src" / "y.py", "# y\n")
        text = (
            "`blizzard/src/blizzard/x.py` and `blizzard-mock/src/y.py` both resolve."
        )
        findings = self._run(text)
        self.assertEqual(findings, [])

    def test_scope_preferred_falls_back_to_sibling_checkout_silently(self):
        # Cited under a blizzard-mock-scoped section but the file only
        # exists in the blizzard checkout — the fallback is load-bearing.
        _write(self.blizzard / "tests" / "test_seed.py", "def test_x(): pass\n")
        text = "### blizzard-mock:manual-seeded-board\ncites `tests/test_seed.py` here."
        findings = self._run(text)
        self.assertEqual(findings, [])

    def test_glob_literal_resolves(self):
        _write(self.blizzard / "src" / "graphs" / "default" / "graph.yaml", "x: 1\n")
        text = "`src/graphs/*/graph.yaml`"
        findings = self._run(text)
        self.assertEqual(findings, [])

    def test_brace_literal_requires_every_expansion(self):
        _write(self.blizzard / "openapi" / "hub.openapi.json", "{}")
        text = "`openapi/{hub,runner}.openapi.json`"
        findings = self._run(text)
        self.assertEqual(_shape(findings), [("A", "fail")])

    def test_node_id_path_resolved_function_matched(self):
        _write(self.blizzard / "tests" / "test_store.py", "def test_migrate(): pass\n")
        collect_cache = {"unit": ["tests/test_store.py::test_migrate"]}
        text = "`tests/test_store.py::test_migrate`"
        findings = self._run(text, collect_cache)
        self.assertEqual(findings, [])

    def test_node_id_function_half_mismatch_fails(self):
        _write(self.blizzard / "tests" / "test_store.py", "def test_migrate(): pass\n")
        collect_cache = {"unit": ["tests/test_store.py::test_migrate"]}
        text = "`tests/test_store.py::test_migrateX`"
        findings = self._run(text, collect_cache)
        self.assertEqual(_shape(findings), [("A", "fail")])

    def test_playwright_file_and_title_are_distinct(self):
        _write(self.blizzard / "tests/service/hub/example.spec.ts", "// spec\n")
        listing = {"tests/service/hub/example.spec.ts": {"creates a chunk"}}
        text = "`tests/service/hub/example.spec.ts` `example.spec.ts::creates a chunk`"
        self.assertEqual(drift.check_A([("x.md", text)], self.checkouts, {}, listing), [])
        self.assertEqual(_shape(drift.check_A([("x.md", "`example.spec.ts::absent`")], self.checkouts, {}, listing)), [("A", "fail")])
        self.assertEqual(_shape(drift.check_A([("x.md", "`tests/service/hub/missing.spec.ts`")], self.checkouts, {}, listing)), [("A", "fail")])

    def test_bare_ui_spec_resolves_and_its_title_is_checked(self):
        _write(self.blizzard / "tests/ui/shell.spec.ts", "// spec\n")
        listing = {"tests/ui/shell.spec.ts": {"renders"}}
        self.assertEqual(drift.check_A([("x.md", "`shell.spec.ts::renders`")], self.checkouts, {}, listing), [])
        self.assertEqual(_shape(drift.check_A([("x.md", "`shell.spec.ts::absent`")], self.checkouts, {}, listing)), [("A", "fail")])

    def test_journey_spec_title_is_checked_by_check_a(self):
        _write(self.blizzard / "tests/journey/journey.spec.ts", "// spec\n")
        listing = {"tests/journey/journey.spec.ts": {"test_the_acceptance_journey_end_to_end"}}
        right = "`tests/journey/journey.spec.ts::test_the_acceptance_journey_end_to_end`"
        self.assertEqual(drift.check_A([("x.md", right)], self.checkouts, {}, listing), [])
        wrong = "`tests/journey/journey.spec.ts::test_the_acceptance_journey_end_to_end_wrong`"
        self.assertEqual(_shape(drift.check_A([("x.md", wrong)], self.checkouts, {}, listing)), [("A", "fail")])

    def test_bare_service_spec_prefers_service_project_over_same_named_harness_spec(self):
        _write(self.blizzard / "tests/harness/checks/events.spec.ts", "// harness\n")
        _write(self.blizzard / "tests/service/hub/events.spec.ts", "// service\n")
        listing = {"tests/service/hub/events.spec.ts": {"event reaches its tenant"}}
        citation = "`events.spec.ts::event reaches its tenant`"
        self.assertEqual(drift.check_A([("x.md", citation)], self.checkouts, {}, listing), [])
        self.assertEqual(drift.check_B1([("x.md", citation)], self.blizzard, {}, listing), [])
        service = "### blizzard:service-test\n\n" + citation
        self.assertEqual(drift.check_B2("x.md", service, self.blizzard, {}, listing), [])

    def test_embedded_command_line_non_path_tokens_stay_silent(self):
        _write(self.blizzard / "scripts" / "restated_invariants.py", "# x\n")
        text = "`scripts/restated_invariants.py check src tests`"
        findings = self._run(text)
        self.assertEqual(findings, [])

    def test_angle_bracket_placeholder_excluded(self):
        # Rooted, so it would be a candidate path (and fail — no such literal
        # file exists) were the placeholder not excluded first.
        text = "`tests/service/<module>.py`"
        findings = self._run(text)
        self.assertEqual(findings, [])

    def test_rootless_wildcard_excluded(self):
        text = "`*.shell-sweep.spec.ts`"
        findings = self._run(text)
        self.assertEqual(findings, [])

    def test_wire_route_and_relative_dotdot_token_excluded(self):
        text = "`/api/fleet/events` and `_drive/complete` and `../blizzard-mock/src`"
        findings = self._run(text)
        self.assertEqual(findings, [])


# --------------------------------------------------------------------------
# Check B1 — every cited test file lives in some tier
# --------------------------------------------------------------------------


class CheckB1Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.blizzard = Path(self.tmp.name) / "blizzard"
        (self.blizzard / "tests").mkdir(parents=True)

    def _run(self, text: str, collect_cache):
        return drift.check_B1([("verification/x.md", text)], self.blizzard, collect_cache)

    def test_markerless_file_fails(self):
        _write(self.blizzard / "tests" / "test_bare.py", "def test_x(): pass\n")
        collect_cache = {"unit": [], "component": [], "service": [], "crash_sweep": []}
        findings = self._run("`tests/test_bare.py`", collect_cache)
        self.assertEqual(_shape(findings), [("B1", "fail")])

    def test_known_unmarked_exemption_warns_not_fails(self):
        """``KNOWN_UNMARKED`` is a drainable registry — it is empty whenever every tracked
        marker fix has landed — so the exemption branch is pinned against a fixture entry.
        Naming a live entry instead couples this case to the registry's contents, and goes
        red the day that entry is retired without the branch having changed at all."""
        _write(self.blizzard / "tests" / "test_exempt.py", "def test_x(): pass\n")
        collect_cache = {"unit": [], "component": [], "service": [], "crash_sweep": []}
        exemption = {"tests/test_exempt.py": "is tracked by blizzard#000"}
        with mock.patch.dict(drift.KNOWN_UNMARKED, exemption, clear=True):
            findings = self._run("`tests/test_exempt.py`", collect_cache)
        self.assertEqual(_shape(findings), [("B1", "warn")])

    def test_markerless_file_fails_when_the_registry_is_empty(self):
        """The other side of the branch above, pinned against the same fixture path: with
        no exemption in force a markerless file is a fail, so the warn above is the entry
        doing the work rather than something about the path itself."""
        _write(self.blizzard / "tests" / "test_exempt.py", "def test_x(): pass\n")
        collect_cache = {"unit": [], "component": [], "service": [], "crash_sweep": []}
        with mock.patch.dict(drift.KNOWN_UNMARKED, {}, clear=True):
            findings = self._run("`tests/test_exempt.py`", collect_cache)
        self.assertEqual(_shape(findings), [("B1", "fail")])

    def test_conftest_is_silent(self):
        _write(self.blizzard / "tests" / "conftest.py", "# fixtures\n")
        collect_cache = {"unit": [], "component": [], "service": [], "crash_sweep": []}
        findings = self._run("`tests/conftest.py`", collect_cache)
        self.assertEqual(findings, [])

    def test_node_id_citation_path_half_checked(self):
        _write(self.blizzard / "tests" / "test_marked.py", "def test_x(): pass\n")
        collect_cache = {"unit": ["tests/test_marked.py::test_x"], "component": [], "service": [], "crash_sweep": []}
        findings = self._run("`tests/test_marked.py::test_x`", collect_cache)
        self.assertEqual(findings, [])

    def test_blizzard_mock_scoped_citation_silent(self):
        # File lives only outside the blizzard checkout -> B1 does not resolve it, so it stays silent.
        collect_cache = {"unit": [], "component": [], "service": [], "crash_sweep": []}
        findings = self._run("`test_idp.py`", collect_cache)
        self.assertEqual(findings, [])

    def test_service_spec_requires_service_project(self):
        _write(self.blizzard / "tests/service/hub/case.spec.ts", "// spec\n")
        text = "`tests/service/hub/case.spec.ts`"
        self.assertEqual(_shape(drift.check_B1([("x.md", text)], self.blizzard, {}, {})), [("B1", "fail")])
        self.assertEqual(drift.check_B1([("x.md", text)], self.blizzard, {}, {"tests/service/hub/case.spec.ts": {"case"}}), [])


# --------------------------------------------------------------------------
# Check B2 — own-tier agreement
# --------------------------------------------------------------------------


class CheckB2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.blizzard = Path(self.tmp.name) / "blizzard"
        (self.blizzard / "tests").mkdir(parents=True)

    def test_own_tier_mismatch_fails(self):
        _write(self.blizzard / "tests" / "test_gate.py", "def test_x(): pass\n")
        text = "### blizzard:unit-test\n\nThe checks-gate agreement guard (`tests/test_gate.py`) drives both sides.\n"
        collect_cache = {"unit": [], "component": ["tests/test_gate.py::test_x"]}
        findings = drift.check_B2("verification/commands.md", text, self.blizzard, collect_cache)
        self.assertEqual(_shape(findings), [("B2", "fail")])

    def test_cross_tier_named_sentence_classified_not_failed(self):
        _write(self.blizzard / "tests" / "test_gate.py", "def test_x(): pass\n")
        text = (
            "### blizzard:component-test\n\n"
            "Its unit-tier sibling `tests/test_gate.py` pins the accept end.\n"
        )
        collect_cache = {"unit": [], "component": []}
        findings = drift.check_B2("verification/commands.md", text, self.blizzard, collect_cache)
        self.assertEqual(_shape(findings), [("B2", "pass")])

    def test_rehearsal_section_holds_its_cited_file_to_the_rehearsal_marker(self):
        _write(self.blizzard / "tests" / "test_upgrade.py", "def test_x(): pass\n")
        text = "### blizzard:rehearsal\n\nThe upgrade journey (`tests/test_upgrade.py`) drives both daemons.\n"
        in_tier = {"rehearsal": ["tests/test_upgrade.py::test_x"], "journey": []}
        out_of_tier = {"rehearsal": [], "journey": ["tests/test_upgrade.py::test_x"]}
        self.assertEqual(drift.check_B2("verification/commands.md", text, self.blizzard, in_tier), [])
        findings = drift.check_B2("verification/commands.md", text, self.blizzard, out_of_tier)
        self.assertEqual(_shape(findings), [("B2", "fail")])

    def test_store_baseline_method_id_and_word_name_its_tier(self):
        self.assertEqual(drift._named_tiers("run under blizzard:store-baseline"), {"store_baseline"})
        self.assertEqual(drift._named_tiers("the store baseline tier"), {"store_baseline"})

    def test_rehearsal_method_id_names_its_tier(self):
        self.assertEqual(drift._named_tiers("run under blizzard:rehearsal"), {"rehearsal"})
        self.assertEqual(drift._named_tiers("the rehearsal tier"), {"rehearsal"})

    def test_service_project_attribution_and_wrong_tier(self):
        _write(self.blizzard / "tests/service/hub/case.spec.ts", "// spec\n")
        listing = {"tests/service/hub/case.spec.ts": {"case"}}
        service = "### blizzard:service-test\n\n`tests/service/hub/case.spec.ts`\n"
        unit = service.replace("service-test", "unit-test")
        self.assertEqual(drift.check_B2("x.md", service, self.blizzard, {}, listing), [])
        self.assertEqual(_shape(drift.check_B2("x.md", unit, self.blizzard, {}, listing)), [("B2", "fail")])
        self.assertEqual(_shape(drift.check_B2("x.md", service, self.blizzard, {}, {})), [("B2", "fail")])

    def test_ui_project_attribution_and_wrong_tier(self):
        _write(self.blizzard / "tests/ui/shell.spec.ts", "// spec\n")
        listing = {"tests/ui/shell.spec.ts": {"renders"}}
        ui = "### blizzard:ui\n\n`tests/ui/shell.spec.ts`\n"
        service = ui.replace("blizzard:ui", "blizzard:service-test")
        self.assertEqual(drift.check_B2("x.md", ui, self.blizzard, {}, listing), [])
        self.assertEqual(_shape(drift.check_B2("x.md", service, self.blizzard, {}, listing)), [("B2", "fail")])
        self.assertEqual(_shape(drift.check_B2("x.md", ui, self.blizzard, {}, {})), [("B2", "fail")])

    def test_journey_project_attribution_and_wrong_tier(self):
        _write(self.blizzard / "tests/journey/journey.spec.ts", "// spec\n")
        listing = {"tests/journey/journey.spec.ts": {"test_the_acceptance_journey_end_to_end"}}
        journey = "### blizzard:journey\n\n`tests/journey/journey.spec.ts::test_the_acceptance_journey_end_to_end`\n"
        service = journey.replace("blizzard:journey", "blizzard:service-test")
        self.assertEqual(drift.check_B2("x.md", journey, self.blizzard, {}, listing), [])
        self.assertEqual(_shape(drift.check_B2("x.md", service, self.blizzard, {}, listing)), [("B2", "fail")])
        self.assertEqual(_shape(drift.check_B2("x.md", journey, self.blizzard, {}, {})), [("B2", "fail")])

    def test_journey_is_no_pytest_marker(self):
        self.assertNotIn("journey", drift.MARKERS)

    def test_service_spec_cited_under_the_ui_section_fails(self):
        _write(self.blizzard / "tests/service/hub/case.spec.ts", "// spec\n")
        listing = {"tests/service/hub/case.spec.ts": {"case"}}
        ui = "### blizzard:ui\n\n`tests/service/hub/case.spec.ts`\n"
        self.assertEqual(_shape(drift.check_B2("x.md", ui, self.blizzard, {}, listing)), [("B2", "fail")])

    def test_ui_method_id_names_its_tier(self):
        self.assertEqual(drift._named_tiers("run under blizzard:ui"), {"ui"})


# --------------------------------------------------------------------------
# Check C2 — shell-sweep roster
# --------------------------------------------------------------------------


class CheckC2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.blizzard = Path(self.tmp.name) / "blizzard"
        self.projects = self.blizzard / "web" / "projects"
        self.projects.mkdir(parents=True)

    def test_both_directions_screenshot_dir_and_naming_pattern_silent(self):
        _write(self.projects / "hub" / "a.shell-sweep.spec.ts", "// spec\n")
        _write(self.projects / "hub" / "b.shell-sweep.spec.ts", "// spec\n")
        # A directory sharing a spec's basename under __screenshots__ — must not
        # count as a phantom unlisted spec once filtered to regular files.
        (self.projects / "hub" / "__screenshots__" / "a.shell-sweep.spec.ts").mkdir(parents=True)

        commands_text = (
            "### web:shell-sweep\n\n"
            "`a.shell-sweep.spec.ts` covers the header. Every `*.shell-sweep.spec.ts` "
            "file is excluded from the default run.\n"
        )
        findings = drift.check_C2("verification/commands.md", commands_text, self.blizzard)
        # b.shell-sweep.spec.ts is on disk but uncited -> exactly one fail,
        # not two (the screenshots directory must not count).
        self.assertEqual(_shape(findings), [("C2", "fail")])
        self.assertIn("b.shell-sweep.spec.ts", findings[0].message)

    def test_cited_but_missing_from_disk_fails(self):
        commands_text = "### web:shell-sweep\n\n`missing.shell-sweep.spec.ts` covers nothing real.\n"
        findings = drift.check_C2("verification/commands.md", commands_text, self.blizzard)
        self.assertEqual(_shape(findings), [("C2", "fail")])
        self.assertIn("not found on disk", findings[0].message)

    def test_fully_matching_roster_is_silent(self):
        _write(self.projects / "hub" / "a.shell-sweep.spec.ts", "// spec\n")
        commands_text = "### web:shell-sweep\n\n`a.shell-sweep.spec.ts` covers the header.\n"
        findings = drift.check_C2("verification/commands.md", commands_text, self.blizzard)
        self.assertEqual(findings, [])


# --------------------------------------------------------------------------
# Check D / D2 — task-name resolution and task-command agreement
# --------------------------------------------------------------------------


class CheckDTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.blizzard = Path(self.tmp.name) / "blizzard"
        self.blizzard.mkdir(parents=True)
        _write(
            self.blizzard / "mise.toml",
            (
                '[tasks.gate]\n'
                'run = "./scripts/ci-gate.sh"\n\n'
                '[tasks.journey]\n'
                'run = "npx playwright test --project=journey"\n\n'
                '[tasks.restatement-check]\n'
                'run = "uv run python scripts/restated_invariants.py check src tests"\n\n'
                '[tasks.image-smoke]\n'
                'run = "./scripts/image-smoke.sh"\n'
                '[tasks.playwright]\n'
                'run = "npx playwright test"\n'
            ),
        )
        (self.blizzard / "web").mkdir(parents=True)
        _write(self.blizzard / "web" / "package.json", '{"scripts": {"lint": "ng lint"}}')

    def test_unknown_mise_task_fails(self):
        text = "Run `mise run does-not-exist` first."
        findings = drift.check_D([("verification/x.md", text)], self.blizzard)
        self.assertEqual(_shape(findings), [("D", "fail")])

    def test_unknown_npm_script_fails(self):
        text = "Run `npm run does-not-exist` in web/."
        findings = drift.check_D([("verification/x.md", text)], self.blizzard)
        self.assertEqual(_shape(findings), [("D", "fail")])

    def test_known_task_and_script_silent(self):
        text = "`mise run gate` and `npm run lint` both resolve."
        findings = drift.check_D([("verification/x.md", text)], self.blizzard)
        self.assertEqual(findings, [])

    def _d2(self, text: str):
        return drift.check_D2([("verification/x.md", text)], self.blizzard)

    def test_exact_match_silent(self):
        text = "`mise run gate` (`./scripts/ci-gate.sh`)"
        self.assertEqual(self._d2(text), [])

    def test_playwright_pair_agrees_and_mismatch_fails(self):
        self.assertEqual(self._d2("`mise run playwright` (`npx playwright test`)"), [])
        self.assertEqual(_shape(self._d2("`mise run playwright` (`npx playwright test --project harness`)")), [("D2", "fail")])

    def test_strict_prefix_warns(self):
        text = "`mise run journey` (`npx playwright test`)"
        findings = self._d2(text)
        self.assertEqual(_shape(findings), [("D2", "warn")])
        self.assertEqual(self._d2("`mise run journey` (`npx playwright test --project=journey`)"), [])

    def test_missing_runner_prefix_fails(self):
        text = "`mise run restatement-check` (`scripts/restated_invariants.py check src tests`)"
        findings = self._d2(text)
        self.assertEqual(_shape(findings), [("D2", "fail")])

    def test_leading_dot_slash_difference_silent(self):
        text = "`mise run image-smoke` (`scripts/image-smoke.sh`)"
        self.assertEqual(self._d2(text), [])

    def test_env_assignment_reordering_silent(self):
        _write(
            self.blizzard / "mise.toml",
            '[tasks.crash-sweep-ci]\n'
            'run = "BLIZZARD_CRASH_SWEEP=1 BLIZZARD_CRASH_SWEEP_CI=1 uv run pytest -m crash_sweep tests/crash/"\n',
        )
        text = (
            "`BLIZZARD_CRASH_SWEEP_CI=1 BLIZZARD_CRASH_SWEEP=1 uv run pytest -m crash_sweep tests/crash/` "
            "(`mise run crash-sweep-ci`)"
        )
        self.assertEqual(self._d2(text), [])

    def test_toml_assignment_span_not_paired(self):
        text = "`mise run ui` therefore `depends = [\"web-build\"]` — do not skip it."
        self.assertEqual(self._d2(text), [])

    def test_assignments_only_span_not_paired(self):
        text = "the bounded CI profile (`mise run crash-sweep-ci`) — documented span `BLIZZARD_CRASH_SWEEP_CI=1`"
        self.assertEqual(self._d2(text), [])


# --------------------------------------------------------------------------
# run() — registry-input findings and --gate's skipped-check semantics
# --------------------------------------------------------------------------


class RunRegistryInputAndGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo_root = Path(self.tmp.name) / "repo"
        _write(self.repo_root / "verification" / "blizzard.md", "# blizzard\n")
        _write(self.repo_root / "verification" / "blizzard" / "commands.md", "# commands\n")
        self.blizzard_mock = Path(self.tmp.name) / "blizzard-mock"
        self.blizzard_mock.mkdir()
        # Never a real checkout — keeps every check gated behind `if "blizzard"
        # in checkouts` skipped, with no interpreter/subprocess ever invoked.
        self.missing_blizzard = Path(self.tmp.name) / "no-such-blizzard-checkout"
        _write(
            self.repo_root / "scripts" / "registry-copies.json",
            '{"registries": [{"id": "spokes", "what": "the spokes", "noun": "spokes?",'
            ' "owner": "verification/blizzard/",'
            ' "probe": {"kind": "dir-file-count", "repo": "blizzard-context",'
            ' "dir": "verification/blizzard", "glob": "*.md"}, "sites": []}]}\n',
        )

    def test_missing_registry_file_emits_a_finding(self):
        (self.repo_root / "verification" / "blizzard" / "commands.md").unlink()
        findings, _ = drift.run(self.repo_root, self.missing_blizzard, self.blizzard_mock, gate=False)
        messages = _messages(findings)
        self.assertTrue(any("commands.md" in m and "not found" in m for m in messages))

    def test_gate_is_nonzero_when_a_check_is_skipped(self):
        _, exit_code = drift.run(self.repo_root, self.missing_blizzard, self.blizzard_mock, gate=True)
        self.assertEqual(exit_code, 1)

    def test_an_absent_blizzard_checkout_skips_check_i_and_gates_nonzero(self):
        _write_escalation_fixture(self.repo_root, Path(self.tmp.name) / "unused-blizzard")
        findings, exit_code = drift.run(self.repo_root, self.missing_blizzard, self.blizzard_mock, gate=True)
        self.assertEqual(exit_code, 1)
        self.assertEqual([f for f in findings if f.check == "I"], [])
        skipped = [f for f in findings if f.check == "skipped"]
        self.assertEqual(len(skipped), 1)
        self.assertIn("I", skipped[0].message.split(": ")[1].split(", "))

    def test_plain_run_stays_exit_0_with_the_same_skipped_check(self):
        _, exit_code = drift.run(self.repo_root, self.missing_blizzard, self.blizzard_mock, gate=False)
        self.assertEqual(exit_code, 0)


# --------------------------------------------------------------------------
# run() — effectiveness gating: a check that ran against a partial or absent
# `collect_cache`/task file lands in `skipped`, never a silent pass, so
# `--gate` refuses green on it exactly like a check that never ran.
# --------------------------------------------------------------------------


class RunEffectivenessGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        patcher = mock.patch.object(drift, "_collect_playwright", return_value={})
        self.playwright_collect = patcher.start()
        self.addCleanup(patcher.stop)
        self.repo_root = Path(self.tmp.name) / "repo"
        _write(self.repo_root / "verification" / "blizzard.md", "# blizzard\n")
        _write(self.repo_root / "verification" / "blizzard" / "commands.md", "# commands\n")
        # The hub routes only; B2 and C2 read their `### <method-id>` sections
        # from the spokes beside it, so a fixture with no spoke leaves both with
        # nothing to read and lands them in `skipped`.
        _write(
            self.repo_root / "verification" / "blizzard" / "commands" / "test-tiers.md",
            "### blizzard:unit-test\n\n`uv run pytest -m unit` — the unit tier.\n",
        )
        self.blizzard_mock = Path(self.tmp.name) / "blizzard-mock"
        self.blizzard_mock.mkdir()
        self.blizzard = Path(self.tmp.name) / "blizzard"
        (self.blizzard / "tests").mkdir(parents=True)
        # Check H's inputs: the layer tables and the gate data they mirror.
        _write_layer_fixture(self.repo_root, self.blizzard)
        # Check I's inputs: the escalation-cause table and the enum it mirrors.
        _write_escalation_fixture(self.repo_root, self.blizzard)
        _write(self.blizzard / "mise.toml", '[tasks.gate]\nrun = "./scripts/ci-gate.sh"\n\n[tools]\nvale = "3.22.0"\n')
        _write(self.blizzard / "web" / "package.json", '{"scripts": {}}')
        # Check G's inputs: the shared rule, byte-identical, plus an agreeing vale pin —
        # present on all three sides so a fully effective run reaches `executed` for G too.
        rule_text = "extends: existence\nscope: text\ntokens:\n  - 'x'\n"
        _write(self.repo_root / "styles" / "Blizzard" / "ProcessReference.yml", rule_text)
        _write(self.blizzard / "styles" / "Blizzard" / "ProcessReference.yml", rule_text)
        _write(self.blizzard_mock / "styles" / "Blizzard" / "ProcessReference.yml", rule_text)
        _write(self.blizzard_mock / "mise.toml", '[tools]\nvale = "3.22.0"\n')
        _write(
            self.repo_root / ".github" / "workflows" / "gate.yml",
            "      - run: mise x vale@3.22.0 -- vale --output=line .\n",
        )
        _write(self.repo_root / "verifiability.md", "`mise x vale@3.22.0 -- vale --output=line .`\n")
        # A repo under check carries its own registry-copy census (check F reads it
        # from `repo_root`, never from beside the script) — one entry with no copies
        # anywhere in the fixture, so F runs to completion and finds nothing.
        _write(
            self.repo_root / "scripts" / "registry-copies.json",
            '{"registries": [{"id": "spokes", "what": "the spokes", "noun": "spokes?",'
            ' "owner": "verification/blizzard/",'
            ' "probe": {"kind": "dir-file-count", "repo": "blizzard-context",'
            ' "dir": "verification/blizzard", "glob": "*.md"}, "sites": []}]}\n',
        )

    def _write_stub_interpreter(self, *, failing_markers: frozenset[str] = frozenset()) -> None:
        venv_bin = self.blizzard / ".venv" / "bin"
        venv_bin.mkdir(parents=True)
        stub = venv_bin / "python"
        stub.write_text(
            f"#!{sys.executable}\n"
            "import sys\n"
            "m_indices = [i for i, a in enumerate(sys.argv) if a == '-m']\n"
            "marker = sys.argv[m_indices[-1] + 1]\n"
            f"if marker in {sorted(failing_markers)!r}:\n"
            "    sys.exit(2)\n"
            "print('1 test collected')\n"
        )
        stub.chmod(stub.stat().st_mode | stat.S_IEXEC)

    def test_interpreter_unresolvable_with_a_present_checkout_gates_nonzero(self):
        # No .venv and no `uv` on PATH — `_resolve_interpreter` returns None even
        # though the blizzard checkout itself is present.
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = ""
        try:
            findings, exit_code = drift.run(self.repo_root, self.blizzard, self.blizzard_mock, gate=True)
        finally:
            os.environ["PATH"] = old_path
        self.assertEqual(exit_code, 1)
        self.assertTrue(any("no python interpreter resolvable" in (f.message or "") for f in findings))

    def test_one_marker_collection_failure_gates_nonzero(self):
        self._write_stub_interpreter(failing_markers=frozenset({"service"}))
        findings, exit_code = drift.run(self.repo_root, self.blizzard, self.blizzard_mock, gate=True)
        self.assertEqual(exit_code, 1)
        self.assertTrue(any("collection failed for `-m service`" in (f.message or "") for f in findings))
        # C3 — a fail derived from that same partial collect_cache is a
        # degraded run inventing registry breakage, never a real finding.
        self.assertEqual([f for f in findings if f.check == "B1" and f.status == "fail"], [])

    def test_malformed_mise_toml_emits_a_d2_warn_and_gates_nonzero(self):
        self._write_stub_interpreter()
        _write(self.blizzard / "mise.toml", "not valid toml {{{\n")
        findings, exit_code = drift.run(self.repo_root, self.blizzard, self.blizzard_mock, gate=True)
        self.assertEqual(exit_code, 1)
        d2_warns = [f for f in findings if f.check == "D2" and f.status == "warn"]
        self.assertTrue(any("could not read" in (f.message or "") and "mise.toml" in (f.message or "") for f in d2_warns))

    @unittest.skipIf(os.geteuid() == 0, "root bypasses file permission checks")
    def test_permission_denied_mise_toml_emits_a_d2_warn_and_gates_nonzero(self):
        self._write_stub_interpreter()
        mise_path = self.blizzard / "mise.toml"
        mise_path.chmod(0)
        self.addCleanup(mise_path.chmod, 0o644)
        findings, exit_code = drift.run(self.repo_root, self.blizzard, self.blizzard_mock, gate=True)
        self.assertEqual(exit_code, 1)
        d2_warns = [f for f in findings if f.check == "D2" and f.status == "warn"]
        self.assertTrue(any("could not read" in (f.message or "") and "mise.toml" in (f.message or "") for f in d2_warns))

    def test_missing_blizzard_mock_gates_nonzero_with_check_a_flagged_skipped(self):
        # M1 — an absent blizzard-mock checkout leaves blizzard-mock-scoped
        # citations unresolvable in check A (downgraded to warn, never a
        # fail), so A never ran to completion and must not gate green.
        self._write_stub_interpreter()
        missing_mock = Path(self.tmp.name) / "no-such-blizzard-mock"
        findings, exit_code = drift.run(self.repo_root, self.blizzard, missing_mock, gate=True)
        self.assertEqual(exit_code, 1)
        self.assertTrue(
            any(
                f.check == "A" and "blizzard-mock" in (f.message or "") and "skipped" in (f.message or "")
                for f in findings
            )
        )

    def test_stub_interpreter_exit_1_treated_as_failed_collection(self):
        # M2 — `python -m pytest` on a venv without pytest installed exits 1
        # ("No module named pytest"), which must not read as a clean empty
        # collection.
        venv_bin = self.blizzard / ".venv" / "bin"
        venv_bin.mkdir(parents=True)
        stub = venv_bin / "python"
        stub.write_text("#!/usr/bin/env python3\nimport sys\nsys.exit(1)\n")
        stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
        _write(
            self.repo_root / "verification" / "blizzard.md",
            "# blizzard\n\ncites `tests/test_something.py` for detail.\n",
        )
        _write(self.blizzard / "tests" / "test_something.py", "def test_x(): pass\n")
        findings, exit_code = drift.run(self.repo_root, self.blizzard, self.blizzard_mock, gate=True)
        self.assertEqual(exit_code, 1)
        self.assertTrue(any("collection failed" in (f.message or "") for f in findings))
        self.assertEqual([f for f in findings if f.check == "B1" and f.status == "fail"], [])

    def test_check_f_lands_in_skipped_when_a_probed_checkout_is_absent(self):
        # Pins F's effectiveness bookkeeping the way the interpreter and
        # marker-collection cases pin B1/B2: deleting the guard, so F claims to have
        # run against probes it could not resolve, must fail this.
        self._write_stub_interpreter()
        _write(
            self.repo_root / "scripts" / "registry-copies.json",
            '{"registries": [{"id": "mock", "what": "a mock registry", "noun": "verbs?",'
            ' "owner": "blizzard-mock/cli.py",'
            ' "probe": {"kind": "regex-count", "repo": "blizzard-mock", "file": "cli.py",'
            ' "pattern": "x"}, "sites": []}]}\n',
        )
        missing_mock = Path(self.tmp.name) / "no-such-blizzard-mock"
        findings, exit_code = drift.run(self.repo_root, self.blizzard, missing_mock, gate=True)
        self.assertEqual(exit_code, 1)
        f_warns = [f for f in findings if f.check == "F" and f.status == "warn"]
        self.assertTrue(any("absent" in (f.message or "") for f in f_warns))
        self.assertEqual([f for f in findings if f.check == "F" and f.status == "fail"], [])
        skipped = [f for f in findings if f.check == "skipped"]
        self.assertEqual(len(skipped), 1)
        self.assertIn("F", skipped[0].message.split(": ")[1].split(", "))

    def test_check_f_lands_in_skipped_when_both_siblings_are_absent(self):
        # The census here probes only blizzard-context, so `needed` is satisfied; only
        # the swept-checkout half of the guard can keep F out of `executed`. Without
        # it, F claims to have run while reading neither sibling's markdown.
        self._write_stub_interpreter()
        missing = Path(self.tmp.name) / "absent"
        findings, exit_code = drift.run(self.repo_root, missing, missing, gate=True)
        self.assertEqual(exit_code, 1)
        skipped = [f for f in findings if f.check == "skipped"]
        self.assertEqual(len(skipped), 1)
        self.assertIn("F", skipped[0].message.split(": ")[1].split(", "))

    def test_the_sibling_sweep_reads_bound_markdown_and_skips_excluded_trees(self):
        # `SWEPT_CHECKOUT_GLOBS`/`SWEPT_EXCLUDED_PREFIXES` are what `bzh:one-prose-home`
        # §Scope points at as its own instantiation; without a case here the whole
        # sibling sweep can be deleted with the suite still green.
        self._write_stub_interpreter()
        _write(self.blizzard / "docs" / "bound.md", "The gate runs four sweeps today.\n")
        _write(self.blizzard / "src" / "blizzard" / "static" / "README.md", "Also four sweeps here.\n")
        _write(
            self.repo_root / "scripts" / "registry-copies.json",
            '{"registries": [{"id": "sweeps", "what": "the sweeps", "noun": "sweeps",'
            ' "owner": "verification/blizzard/", "probe": {"kind": "dir-file-count",'
            ' "repo": "blizzard-context", "dir": "verification/blizzard", "glob": "*.md"},'
            ' "sites": []}]}\n',
        )
        findings, _exit = drift.run(self.repo_root, self.blizzard, self.blizzard_mock, gate=True)
        f_fails = [f for f in findings if f.check == "F" and f.status == "fail"]
        files = {f.file for f in f_fails}
        self.assertIn("blizzard/docs/bound.md", files)
        self.assertNotIn("blizzard/src/blizzard/static/README.md", files)

    def test_a_fully_effective_run_names_no_skipped_checks(self):
        self._write_stub_interpreter()
        findings, _exit_code = drift.run(self.repo_root, self.blizzard, self.blizzard_mock, gate=True)
        self.assertEqual([f for f in findings if f.check == "skipped"], [])

    def test_a_missing_registry_copy_census_gates_nonzero(self):
        # The census is a required registry input like blizzard.md: without it check F
        # has nothing to enforce, and a repo that simply deleted the file would
        # otherwise gate green having stopped checking registry copies entirely.
        self._write_stub_interpreter()
        (self.repo_root / "scripts" / "registry-copies.json").unlink()
        findings, exit_code = drift.run(self.repo_root, self.blizzard, self.blizzard_mock, gate=True)
        self.assertEqual(exit_code, 1)
        self.assertTrue(
            any(f.check == "F" and f.status == "fail" and "census unusable" in (f.message or "") for f in findings)
        )

    def test_a_hub_with_no_spoke_sections_skips_b2_and_c2(self):
        # The hub file existing is not the input B2/C2 need — the sections are.
        # Without the guard, deleting every spoke leaves both checks reporting
        # an empty finding list and the run gating green having checked nothing.
        self._write_stub_interpreter()
        (self.repo_root / "verification" / "blizzard" / "commands" / "test-tiers.md").unlink()
        findings, exit_code = drift.run(self.repo_root, self.blizzard, self.blizzard_mock, gate=True)
        self.assertEqual(exit_code, 1)
        skipped = [f for f in findings if f.check == "skipped"]
        self.assertEqual(len(skipped), 1)
        named = skipped[0].message.split(": ")[1].split(", ")
        self.assertIn("B2", named)
        self.assertIn("C2", named)

    def test_fully_effective_run_gates_zero(self):
        # C4 — pins the green path: a fully effective run against a fixture
        # with both checkouts present, a stub interpreter that always
        # succeeds, and a consistent registry must gate exit 0, so an
        # always-red regression in the effectiveness bookkeeping is caught.
        self._write_stub_interpreter()
        findings, exit_code = drift.run(self.repo_root, self.blizzard, self.blizzard_mock, gate=True)
        self.assertEqual(exit_code, 0)
        self.assertEqual([f for f in findings if f.status == "fail"], [])

    def test_failed_playwright_listing_cannot_gate_green_without_citations(self):
        self._write_stub_interpreter()
        self.playwright_collect.return_value = None
        findings, exit_code = drift.run(self.repo_root, self.blizzard, self.blizzard_mock, gate=True)
        self.assertEqual(exit_code, 1)
        self.assertTrue(any("Playwright JSON listing failed" in f.message for f in findings))
        self.assertIn("B2", next(f.message for f in findings if f.check == "skipped"))


class PlaywrightCollectionTests(unittest.TestCase):
    def test_helper_registered_case_belongs_to_its_root_spec(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            listing = {"config": {"rootDir": str(root / "tests")}, "errors": [], "suites": [
                {"title": "service/fleet/case.spec.ts", "file": "service/fleet/case.spec.ts", "specs": [
                    {"file": "harness/fixtures.ts", "title": "case_traced", "tests": [{"projectName": "service-fleet"}]}
                ], "suites": []}
            ]}
            with mock.patch.object(drift.subprocess, "run", return_value=mock.Mock(returncode=0, stdout=json.dumps(listing))):
                self.assertEqual(drift._collect_playwright(root), {"tests/service/fleet/case.spec.ts": {"case_traced"}})

    def test_ui_projects_join_service_projects_and_setup_projects_stay_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tests = [{"projectName": "ui"}, {"projectName": "ui-auth"}, {"projectName": "setup-service-hub"}, {"projectName": "harness"}]
            listing = {"config": {"rootDir": str(root / "tests/ui")}, "errors": [], "suites": [
                {"title": "shell.spec.ts", "specs": [{"file": "shell.spec.ts", "title": "renders", "tests": tests}], "suites": []}
            ]}
            with mock.patch.object(drift.subprocess, "run", return_value=mock.Mock(returncode=0, stdout=json.dumps(listing))):
                self.assertEqual(drift._collect_playwright(root), {"tests/ui/shell.spec.ts": {"renders"}})
            listing["suites"][0]["specs"][0]["tests"] = [{"projectName": "uikit"}]
            with mock.patch.object(drift.subprocess, "run", return_value=mock.Mock(returncode=0, stdout=json.dumps(listing))):
                self.assertEqual(drift._collect_playwright(root), {})

    def test_the_journey_project_joins_the_listing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tests = [{"projectName": "journey"}, {"projectName": "harness"}]
            listing = {"config": {"rootDir": str(root / "tests/journey")}, "errors": [], "suites": [
                {"title": "journey.spec.ts", "specs": [{"file": "journey.spec.ts", "title": "the journey", "tests": tests}], "suites": []}
            ]}
            with mock.patch.object(drift.subprocess, "run", return_value=mock.Mock(returncode=0, stdout=json.dumps(listing))):
                self.assertEqual(drift._collect_playwright(root), {"tests/journey/journey.spec.ts": {"the journey"}})

    def test_service_projects_only_and_nested_titles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            listing = {"config": {"rootDir": str(root / "tests/service/hub")}, "errors": [], "suites": [
                {"title": "case.spec.ts", "specs": [{"file": "case.spec.ts", "title": "plain", "tests": [{"projectName": "harness"}, {"projectName": "service-hub"}]}], "suites": [
                    {"title": "group", "specs": [{"file": "case.spec.ts", "title": "nested", "tests": [{"projectName": "service-hub"}]}]}
                ]}
            ]}
            with mock.patch.object(drift.subprocess, "run", return_value=mock.Mock(returncode=0, stdout=json.dumps(listing))) as call:
                self.assertEqual(drift._collect_playwright(root), {"tests/service/hub/case.spec.ts": {"plain", "nested", "group nested"}})
                self.assertEqual(call.call_args.args[0], ["npx", "playwright", "test", "--list", "--reporter=json"])
                self.assertEqual(call.call_args.kwargs["cwd"], root / "tests")
            listing["suites"][0]["specs"][0]["tests"] = [{"projectName": "setup-service-hub"}]
            listing["suites"][0]["suites"] = []
            with mock.patch.object(drift.subprocess, "run", return_value=mock.Mock(returncode=0, stdout=json.dumps(listing))):
                self.assertEqual(drift._collect_playwright(root), {})
            for result in (mock.Mock(returncode=2, stdout="{}"), mock.Mock(returncode=0, stdout="not json"), mock.Mock(returncode=0, stdout='{"suites": []}')):
                with mock.patch.object(drift.subprocess, "run", return_value=result):
                    self.assertIsNone(drift._collect_playwright(root))


# --------------------------------------------------------------------------
# Check E — no ordinal or cardinal spec identification
# --------------------------------------------------------------------------


class CheckE1Tests(unittest.TestCase):
    def _e(self, text: str):
        return drift.check_E([("verification/x.md", text)])

    def test_scenario_paren_digit_fails(self):
        findings = self._e("The board answers scenario (6) directly.")
        self.assertIn(("E1a", "fail"), _shape(findings))

    def test_scenario_hyphen_digit_fails(self):
        findings = self._e("over the scenario-(11) build/review/build shape")
        self.assertEqual([f for f in findings if f.check == "E1a"] != [], True)

    def test_ordinal_scenario_named_module_silent(self):
        findings = self._e("scenario `test_migration_e2e.py` exercises the choice")
        self.assertEqual([f for f in findings if f.check == "E1a"], [])

    def test_kill9_module_digit_silent(self):
        findings = self._e("its crash-tier companion is `test_kill9_sweep.py`")
        self.assertEqual([f for f in findings if f.check == "E1a"], [])

    def test_fenced_spec_command_silent(self):
        text = "prose before\n\n```bash\nuv run pytest -k spec --maxfail 1\n```\n"
        findings = self._e(text)
        self.assertEqual([f for f in findings if f.check == "E1a"], [])

    def test_inline_span_spec_command_silent(self):
        text = "run `uv run pytest -k spec --maxfail 9` directly."
        findings = self._e(text)
        self.assertEqual([f for f in findings if f.check == "E1a"], [])

    def test_viewport_unit_suffix_silent(self):
        findings = self._e("gives any browser scenario a real ~390px page")
        self.assertEqual([f for f in findings if f.check == "E1a"], [])

    def test_registry_link_silent(self):
        findings = self._e("read the [registry](./blizzard/tier-rules.md#test-tiers) entry")
        self.assertEqual([f for f in findings if f.check == "E1a"], [])

    def test_five_specs_fails_via_numeral(self):
        findings = self._e("runs five specs under real-browser mode")
        self.assertEqual(_shape(findings), [("E1b", "fail")])

    def test_two_scenarios_fails_via_numeral(self):
        findings = self._e("two scenarios over the fail-cycle shape")
        self.assertEqual(_shape(findings), [("E1b", "fail")])


class CheckE2Tests(unittest.TestCase):
    def _e(self, text: str):
        return drift.check_E([("verification/x.md", text)])

    def test_orphan_paren_int_fails(self):
        findings = self._e("unlike (6) it needs no runner")
        self.assertEqual(_shape(findings), [("E2", "fail")])

    def test_ascending_run_from_one_silent(self):
        findings = self._e("Steps: (1) start; (2) drive; (3) assert.")
        self.assertEqual([f for f in findings if f.check == "E2"], [])

    def test_two_ascending_runs_on_adjacent_lines_silent(self):
        text = "Setup: (1) one; (2) two; (3) three.\nSteps: (1) four; (2) five; (3) six; (4) seven.\n"
        findings = self._e(text)
        self.assertEqual([f for f in findings if f.check == "E2"], [])

    def test_inline_code_span_orphan_silent(self):
        findings = self._e("the vitest failure reads `node history's left (8) is not beside it`")
        self.assertEqual([f for f in findings if f.check == "E2"], [])


# --------------------------------------------------------------------------
# Stub interpreter — proves _resolve_interpreter / _collect against a fake
# pytest without ever shelling out to a real one.
# --------------------------------------------------------------------------


class StubInterpreterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.blizzard = Path(self.tmp.name) / "blizzard"
        venv_bin = self.blizzard / ".venv" / "bin"
        venv_bin.mkdir(parents=True)
        stub = venv_bin / "python"
        stub.write_text(
            "#!/usr/bin/env python3\n"
            "import sys\n"
            "m_indices = [i for i, a in enumerate(sys.argv) if a == '-m']\n"
            "marker = sys.argv[m_indices[-1] + 1]\n"
            "canned = {\n"
            "    'unit': ['tests/test_a.py::test_x'],\n"
            "    'component': ['tests/test_b.py::test_y'],\n"
            "}\n"
            "for node in canned.get(marker, []):\n"
            "    print(node)\n"
            "print('2 tests collected')\n"
        )
        stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
        self.blizzard.mkdir(exist_ok=True)

    def test_resolve_and_collect_against_the_stub(self):
        interpreter = drift._resolve_interpreter(self.blizzard)
        self.assertIsNotNone(interpreter)
        self.assertTrue(interpreter[0].endswith(".venv/bin/python"))
        nodes = drift._collect(interpreter, self.blizzard, "unit")
        self.assertEqual(nodes, ["tests/test_a.py::test_x"])
        nodes = drift._collect(interpreter, self.blizzard, "component")
        self.assertEqual(nodes, ["tests/test_b.py::test_y"])

    def test_exemplar_only_node_is_collected_and_its_citation_resolves(self):
        stub = self.blizzard / ".venv" / "bin" / "python"
        stub.write_text(
            "#!/usr/bin/env python3\n"
            "import sys\n"
            "if 'exemplars/python/tests/' in sys.argv:\n"
            "    print('exemplars/python/tests/test_pattern.py::test_shape')\n"
        )
        (self.blizzard / "tests").mkdir()
        _write(self.blizzard / "exemplars" / "python" / "tests" / "test_pattern.py", "def test_shape(): pass\n")
        interpreter = drift._resolve_interpreter(self.blizzard)
        nodes = drift._collect(interpreter, self.blizzard, "unit")
        self.assertEqual(nodes, ["exemplars/python/tests/test_pattern.py::test_shape"])
        findings = drift.check_A(
            [("verification/x.md", "`exemplars/python/tests/test_pattern.py::test_shape`")],
            {"blizzard": self.blizzard, "blizzard-mock": self.blizzard},
            {"unit": nodes},
        )
        self.assertEqual(findings, [])

    def test_no_interpreter_resolves_to_none(self):
        empty = Path(self.tmp.name) / "no-venv-here"
        empty.mkdir()
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = ""
        try:
            self.assertIsNone(drift._resolve_interpreter(empty))
        finally:
            os.environ["PATH"] = old_path


# --------------------------------------------------------------------------
# Check F — registered copies of an owned registry's cardinality
# --------------------------------------------------------------------------


class ProbeTests(unittest.TestCase):
    """Each probe recomputes an owner's cardinality from the owner itself, so a
    probe that silently returned a constant would make every check-F pass a lie."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_md_table_rows_counts_body_rows_of_the_named_section(self):
        path = _write(
            self.root / "matrix.md",
            "# Matrix\n\n## Other\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n"
            "## Test tiers\n\nLead sentence.\n\n"
            "| Tier | Method |\n|------|--------|\n| Unit | u |\n| Component | c |\n| Service | s |\n\n"
            "### Tier rules\n\n- not a row\n\n## After\n\n| x |\n|---|\n| y |\n",
        )
        self.assertEqual(drift._probe_md_table_rows(path, "Test tiers"), 3)

    def test_md_table_rows_refuses_a_missing_section(self):
        path = _write(self.root / "m.md", "# M\n\n## Present\n\n| a |\n|---|\n| 1 |\n")
        with self.assertRaises(drift.CopyRegistryError):
            drift._probe_md_table_rows(path, "Absent")

    def test_md_heading_count_skips_excluded_and_deeper_headings(self):
        path = _write(
            self.root / "reqs.md",
            "# Crash\n\nLead.\n\n## A loop (`bzh:steppable-loop`)\n\ntext\n\n"
            "### A sub-heading\n\ntext\n\n## An injected clock\n\ntext\n\n## See also\n\n- x\n",
        )
        self.assertEqual(drift._probe_md_heading_count(path, 2, ["See also"]), 2)

    def test_md_heading_count_glob_sums_across_the_matched_files(self):
        # A registry spread across a hub's spokes has no single file to count.
        spokes = self.root / "spokes"
        _write(spokes / "a.md", "# A\n\n## one\n\ntext\n\n## two\n\ntext\n")
        _write(spokes / "b.md", "# B\n\n## three\n\ntext\n\n## See also\n\n- x\n")
        self.assertEqual(drift._probe_md_heading_count_glob(self.root, "spokes/*.md", 2, ["See also"]), 3)

    def test_md_heading_count_glob_refuses_a_glob_matching_nothing(self):
        with self.assertRaises(drift.CopyRegistryError):
            drift._probe_md_heading_count_glob(self.root, "gone/*.md", 2, [])

    def test_py_tuple_len_reads_a_module_level_literal(self):
        path = _write(self.root / "seed.py", "X = 1\n_ORDER: tuple[str, ...] = (\n 'a',\n 'b',\n 'c',\n)\n")
        self.assertEqual(drift._probe_py_tuple_len(path, "_ORDER"), 3)

    def test_py_tuple_len_refuses_a_non_literal(self):
        path = _write(self.root / "seed.py", "_ORDER = list(compute())\n")
        with self.assertRaises(drift.CopyRegistryError):
            drift._probe_py_tuple_len(path, "_ORDER")

    def test_regex_count_counts_every_match(self):
        path = _write(self.root / "cli.py", "@create.command('a')\ndef a(): ...\n@create.command('b')\ndef b(): ...\n")
        self.assertEqual(drift._probe_regex_count(path, r"@create\.command\("), 2)

    def test_dir_file_count_refuses_a_missing_dir(self):
        with self.assertRaises(drift.CopyRegistryError):
            drift._probe_dir_file_count(self.root / "nope", "*.md")

    def test_every_probe_reports_a_moved_owner_rather_than_raising_oserror(self):
        # An owner file that moved is the drift check F exists to catch, so it must
        # arrive as a finding: an OSError escapes run()'s handler and takes the whole
        # NDJSON stream with it, checks A-E included.
        roots = {"blizzard-context": self.root}
        gone = "no/such/owner"
        for probe in (
            {"kind": "md-table-rows", "repo": "blizzard-context", "file": gone, "section": "S"},
            {"kind": "md-heading-count", "repo": "blizzard-context", "file": gone, "level": 2},
            {"kind": "regex-count", "repo": "blizzard-context", "file": gone, "pattern": "x"},
            {"kind": "py-tuple-len", "repo": "blizzard-context", "file": gone, "name": "X"},
        ):
            with self.subTest(kind=probe["kind"]), self.assertRaises(drift.CopyRegistryError):
                drift._resolve_probe(probe, roots)

    def test_a_probe_pattern_matching_nothing_is_refused(self):
        # A probe silently returning 0 would make every site of that registry
        # "disagree" — or, with no sites, pass while measuring nothing.
        path = _write(self.root / "cli.py", "# no commands here\n")
        with self.assertRaises(drift.CopyRegistryError):
            drift._probe_regex_count(path, r"@create\.command\(")

    def test_an_invalid_probe_regex_is_a_census_error_not_a_crash(self):
        path = _write(self.root / "cli.py", "x\n")
        with self.assertRaises(drift.CopyRegistryError):
            drift._probe_regex_count(path, "(unclosed")

    def test_a_probe_file_that_does_not_parse_is_a_census_error(self):
        path = _write(self.root / "broken.py", "def (:\n")
        with self.assertRaises(drift.CopyRegistryError):
            drift._probe_py_tuple_len(path, "_ORDER")


class StatedCountTests(unittest.TestCase):
    def test_a_number_adjacent_to_the_noun_is_a_stated_count(self):
        self.assertEqual(drift._stated_counts("the four test tiers below", "tiers?"), [(4, "four test tiers")])

    def test_backticks_do_not_hide_the_noun(self):
        self.assertEqual(
            [v for v, _ in drift._stated_counts("nine per-concept `create` verbs", "verbs?")], [9]
        )

    def test_a_numeral_reads_the_same_as_a_word(self):
        self.assertEqual([v for v, _ in drift._stated_counts("4 test tiers", "tiers?")], [4])

    def test_emphasis_does_not_hide_the_number_or_the_noun(self):
        # `**` abuts the word it wraps, so a bolded number fails the `\b`-anchored number
        # token and a bolded noun fails the `\s+`-anchored gap — the copy then reads as
        # absent and the entry reports a pass it never earned. The corpus writes `**two**`
        # in bound markdown today, so this is the phrasing, not a contrived one.
        self.assertEqual([v for v, _ in drift._stated_counts("the **four** test tiers", "tiers?")], [4])
        self.assertEqual([v for v, _ in drift._stated_counts("the four test **tiers**", "tiers?")], [4])
        self.assertEqual([v for v, _ in drift._stated_counts("the _four_ test tiers", "tiers?")], [4])

    def test_a_hyphenated_compound_is_refused_rather_than_read_as_its_tail(self):
        # `\b` treats the hyphen as a boundary, so a bare token would match "two" inside
        # "twenty-two" and report 2 for a site that says 22 — a false failure telling a
        # correct author to correct correct prose. A miss is the acceptable outcome here;
        # a confidently wrong remediation is not.
        for compound in ("twenty-one", "twenty-two", "twenty-three", "twenty-five"):
            with self.subTest(compound=compound):
                self.assertEqual(drift._stated_counts(f"{compound} scenarios", "scenarios?"), [])

    def test_a_count_stated_in_a_heading_is_not_matched(self):
        # Declared in the module docstring's limitations rather than fixed: `_prose_units`
        # never emits a heading, so this is invisible by construction and a reader must
        # not take a green run as covering it.
        units = drift._prose_units("## Three checks, in order\n\nthe body says nothing numeric\n")
        self.assertEqual(
            [v for _f, unit, _o in units for v, _s in drift._stated_counts(unit, "checks?")], []
        )

    def test_a_whole_table_joins_into_one_prose_unit(self):
        # Consecutive rows are contiguous non-blank lines, so a `line_requires` cue in one
        # row admits a count in another. Pinned because the docstring once claimed the
        # opposite, and the claim is what a reader calibrates a green run against.
        text = "| a | b |\n|---|---|\n| all four tiers | x |\n| y | z |\n"
        self.assertEqual(len(drift._prose_units(text)), 1)

    def test_a_noun_with_no_number_is_not_a_stated_count(self):
        self.assertEqual(drift._stated_counts("the tiers below are all used", "tiers?"), [])

    def test_a_count_wrapped_across_a_line_break_is_still_matched(self):
        # Hard-wrapped prose splits a count from its noun; matching per physical line
        # reads such a copy as absent, which makes a green run indistinguishable from
        # full coverage.
        units = drift._prose_units("intro\n\nspreads chunks across the nine\nderived statuses by a rule\n")
        hits = [
            (v, ln)
            for first, unit, owners in units
            for v, ln, _s in drift._stated_counts_located(unit, owners, first, "statuses")
        ]
        self.assertEqual([v for v, _ in hits], [9])
        self.assertEqual([ln for _, ln in hits], [3])

    def test_a_hit_names_the_source_line_that_holds_it(self):
        # `owners` is per-character over the joined unit; an offset computed against a
        # differently-transformed string points the reader at prose without the count.
        text = "lead line\n\nsome `x` and `y` ticks then the nine\nderived statuses appear\n"
        hits = [
            (v, ln)
            for first, unit, owners in drift._prose_units(text)
            for v, ln, _s in drift._stated_counts_located(unit, owners, first, "statuses")
        ]
        self.assertEqual(hits, [(9, 3)])

    def test_a_unit_does_not_join_across_a_fence(self):
        text = "Seeds across the nine\n```bash\necho hi\n```\nderived statuses of a chunk.\n"
        hits = [
            v
            for first, unit, owners in drift._prose_units(text)
            for v, _ln, _s in drift._stated_counts_located(unit, owners, first, "statuses")
        ]
        self.assertEqual(hits, [])

    def test_a_unit_does_not_join_across_a_heading(self):
        text = "## Something about nine\nStatuses are enumerated here.\n"
        hits = [
            v
            for first, unit, owners in drift._prose_units(text)
            for v, _ln, _s in drift._stated_counts_located(unit, owners, first, "[Ss]tatuses")
        ]
        self.assertEqual(hits, [])

    def test_a_count_separated_by_a_blank_line_is_not_matched(self):
        units = drift._prose_units("across the nine\n\nderived statuses\n")
        hits = [
            v
            for first, unit, owners in units
            for v, _ln, _s in drift._stated_counts_located(unit, owners, first, "statuses")
        ]
        self.assertEqual(hits, [])

    def test_a_number_too_far_from_the_noun_is_not_a_stated_count(self):
        self.assertEqual(
            drift._stated_counts("four of the many quite different sorts of tiers", "tiers?"), []
        )


class CheckFTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        _write(
            self.root / "owner.md",
            "# Owner\n\n## Test tiers\n\n| Tier | Method |\n|------|--------|\n"
            "| Unit | u |\n| Component | c |\n| Service | s |\n| Crash | k |\n",
        )
        self.roots = {"blizzard-context": self.root}
        self.entry = {
            "id": "test-tiers",
            "what": "the test-tier roster",
            "noun": "tiers?",
            "owner": "owner.md#test-tiers",
            "probe": {"kind": "md-table-rows", "repo": "blizzard-context", "file": "owner.md", "section": "Test tiers"},
            "sites": [{"repo": "blizzard-context", "file": "copy.md", "reason": "a hub row cue"}],
        }

    def _run(self, swept, entry=None):
        return drift.check_F(swept, [entry or self.entry], self.roots)

    def test_a_declared_site_agreeing_with_the_owner_passes(self):
        findings = self._run([("blizzard-context", "copy.md", "See the four test tiers.\n")])
        self.assertEqual(_shape(findings), [("F", "pass")])

    def test_a_declared_site_disagreeing_is_reported_as_drift(self):
        findings = self._run([("blizzard-context", "copy.md", "See the five test tiers.\n")])
        fails = [f for f in findings if f.status == "fail"]
        self.assertEqual(len(fails), 1)
        self.assertIn("states 5", fails[0].message)
        self.assertIn("has 4", fails[0].message)
        self.assertEqual(fails[0].line, 1)

    def test_an_undeclared_site_stating_the_count_is_an_unregistered_copy(self):
        findings = self._run(
            [
                ("blizzard-context", "copy.md", "See the four test tiers.\n"),
                ("blizzard-context", "stray.md", "Also the four test tiers.\n"),
            ]
        )
        fails = [f for f in findings if f.status == "fail"]
        self.assertEqual(len(fails), 1)
        self.assertIn("unregistered count", fails[0].message)
        self.assertEqual(fails[0].file, "blizzard-context/stray.md")

    def test_a_registration_whose_prose_is_gone_is_reported_as_stale(self):
        findings = self._run([("blizzard-context", "copy.md", "This file no longer states any count.\n")])
        fails = [f for f in findings if f.status == "fail"]
        self.assertEqual(len(fails), 1)
        self.assertIn("no longer observed", fails[0].message)

    def test_a_count_inside_a_fenced_block_is_not_a_copy(self):
        findings = self._run(
            [
                ("blizzard-context", "copy.md", "See the four test tiers.\n"),
                ("blizzard-context", "stray.md", "```\nfour test tiers\n```\n"),
            ]
        )
        self.assertEqual(_shape(findings), [("F", "pass")])

    def test_line_requires_narrows_where_the_noun_counts(self):
        entry = dict(self.entry, line_requires="test tier")
        findings = self._run(
            [
                ("blizzard-context", "copy.md", "See the four test tiers.\n"),
                ("blizzard-context", "stray.md", "The model map has three tiers of its own.\n"),
            ],
            entry,
        )
        self.assertEqual(_shape(findings), [("F", "pass")])

    def test_a_probe_that_cannot_resolve_fails_its_entry_rather_than_passing(self):
        entry = dict(self.entry, probe={"kind": "md-table-rows", "repo": "blizzard-context",
                                        "file": "owner.md", "section": "Nope"})
        findings = self._run([("blizzard-context", "copy.md", "four test tiers\n")], entry)
        self.assertEqual(_shape(findings), [("F", "fail")])
        self.assertIn("cannot resolve", findings[0].message)

    def test_one_entrys_unresolvable_probe_leaves_the_others_reported(self):
        broken = dict(self.entry, id="broken", what="a broken registry", sites=[],
                      probe={"kind": "md-table-rows", "repo": "blizzard-context",
                             "file": "owner.md", "section": "Nope"})
        findings = drift.check_F(
            [("blizzard-context", "copy.md", "See the four test tiers.\n")],
            [broken, self.entry],
            self.roots,
        )
        self.assertEqual(_shape(findings), [("F", "fail"), ("F", "pass")])

    def test_a_probe_naming_an_absent_checkout_skips_the_entry_and_keeps_the_rest(self):
        # An absent sibling checkout is an environment condition, not a census defect:
        # it must skip its own entry and leave every other entry's verdict standing.
        absent = dict(self.entry, id="mock-thing", what="a mock registry",
                      probe=dict(self.entry["probe"], repo="blizzard"), sites=[])
        findings = drift.check_F(
            [("blizzard-context", "copy.md", "See the four test tiers.\n")],
            [self.entry, absent],
            self.roots,
        )
        self.assertEqual(_shape(findings), [("F", "pass"), ("F", "warn")])
        self.assertIn("absent", findings[1].message)

    def test_a_site_the_sweep_never_reads_fails_its_entry(self):
        # Such a site could only ever report "no longer observed", telling the author
        # to delete a registration that is correct.
        entry = dict(self.entry, sites=[{"repo": "blizzard-context", "file": "unswept.md",
                                         "role": "allowed", "reason": "r"}])
        findings = self._run([("blizzard-context", "copy.md", "four test tiers\n")], entry)
        self.assertEqual(_shape(findings), [("F", "fail")])
        self.assertIn("census entry unusable", findings[0].message)

    def test_a_site_in_an_absent_checkout_skips_rather_than_erroring(self):
        entry = dict(self.entry, sites=[{"repo": "blizzard", "file": "README.md",
                                         "role": "allowed", "reason": "r"}])
        findings = self._run([("blizzard-context", "copy.md", "nothing here\n")], entry)
        self.assertEqual(_shape(findings), [("F", "warn")])

    def test_no_pass_is_emitted_for_an_entry_that_failed(self):
        # A `pass` asserting the roster is consistent, alongside the `fail` saying it
        # is not, is a contradiction to any NDJSON consumer.
        findings = self._run([("blizzard-context", "copy.md", "See the five test tiers.\n")])
        self.assertEqual(_shape(findings), [("F", "fail")])

    def test_a_cardinality_of_one_is_a_declared_miss(self):
        # The vocabulary starts at `two` by design (see the module docstring's
        # limitations): `one` reads on ordinary prose far more often than on a real
        # cardinality, so a registry of one member is a declared miss, not a bug.
        self.assertEqual(drift._stated_counts("the one check that remains", "checks?"), [])


FRONTEND_DOC = """## Folders import only what their project's layer table allows (`bzh:frontend-package-layers`)

`fleet`, rooted at `fleet/src/lib/`:

| Unit  | Layer | May import  |
| ----- | ----- | ----------- |
| `api` | L0    | —           |
| `core` | L1   | `api`       |

`hub`, rooted at `hub/src/app/`, has no table: `HUB_LAYERS` is its one roster.

`runner`, rooted at `runner/src/app/`:

| Unit   | Layer | May import |
| ------ | ----- | ---------- |
| `core` | L0    | —          |
| `board` | L1   | `core`     |

## Next
"""

JS_GATE = """const FLEET_LAYERS = {
  api: [],
  core: ['api'],
};

const HUB_LAYERS = {
  core: [],
  'garden/core': [],
  garden: [
    'garden/core',
  ],
};

const RUNNER_LAYERS = {
  core: [],
  board: ['core'],
};
"""


def _write_layer_fixture(context: Path, blizzard: Path) -> None:
    _write(context / "architecture" / "frontend-structure" / "placement.md", FRONTEND_DOC)
    _write(blizzard / "web" / "scripts" / "structural-gate.js", JS_GATE)


class CheckHTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.context = Path(self.tmp.name) / "blizzard-context"
        self.blizzard = Path(self.tmp.name) / "blizzard"
        _write_layer_fixture(self.context, self.blizzard)

    def _run(self):
        return drift.check_H(self.context, {"blizzard": self.blizzard})

    def test_matching_tables_and_gate_data_pass(self):
        findings = self._run()
        self.assertEqual([f for f in findings if f.status == "fail"], [])
        self.assertEqual(len([f for f in findings if f.status == "pass"]), 2)

    def test_the_python_layer_data_is_not_compared(self):
        self.assertFalse((self.blizzard / "tests" / "test_layering.py").exists())
        self.assertFalse((self.context / "architecture" / "clean-architecture.md").exists())
        self.assertEqual([f for f in self._run() if f.status == "fail"], [])

    def test_a_hub_roster_change_with_no_doc_hub_table_is_not_a_finding(self):
        _write(self.blizzard / "web" / "scripts" / "structural-gate.js", JS_GATE.replace("'garden/core',\n  ]", "'garden/core', 'core',\n  ]"))
        findings = self._run()
        self.assertEqual([f for f in findings if f.status == "fail"], [])
        self.assertFalse(any("HUB_LAYERS" in f.message for f in findings))

    def test_a_planted_js_edge_mismatch_fails(self):
        _write(self.blizzard / "web" / "scripts" / "structural-gate.js", JS_GATE.replace("board: ['core'],", "board: [],"))
        fails = [f for f in self._run() if f.status == "fail"]
        self.assertEqual(len(fails), 1)
        self.assertIn("RUNNER_LAYERS", fails[0].message)
        self.assertEqual(fails[0].file, "architecture/frontend-structure/placement.md")

    def test_a_unit_only_the_gate_holds_fails(self):
        _write(self.blizzard / "web" / "scripts" / "structural-gate.js", JS_GATE.replace("  board: ['core'],\n", "  board: ['core'],\n  extra: [],\n"))
        fails = [f for f in self._run() if f.status == "fail"]
        self.assertEqual(len(fails), 1)
        self.assertIn("unit `extra` is only in RUNNER_LAYERS", fails[0].message)

    def test_a_missing_gate_name_fails(self):
        _write(self.blizzard / "web" / "scripts" / "structural-gate.js", "const X = {};\n")
        fails = [f for f in self._run() if f.status == "fail"]
        self.assertEqual(len(fails), 2)
        self.assertTrue(all("not found" in f.message for f in fails))

    def test_a_missing_doc_table_fails(self):
        (self.context / "architecture" / "frontend-structure" / "placement.md").unlink()
        fails = [f for f in self._run() if f.status == "fail"]
        self.assertEqual(len(fails), 2)
        self.assertTrue(all("no layer table" in f.message for f in fails))


ESCALATION_DOC = """# Escalation

## Why it escalated

Every escalation records its cause:

| Origin                  | Cause         |
| ----------------------- | ------------- |
| retries ran out         | `retries`     |
| the spend cap is hit    | `spend-cap`   |

A missing cause means the cause was not recorded.

## Next

| Origin | Cause     |
| ------ | --------- |
| later  | `ignored` |
"""

ESCALATION_ENUM = """from enum import StrEnum


class EscalationCause(StrEnum):
    RETRIES = "retries"
    SPEND_CAP = "spend-cap"

    def describe(self) -> str:
        return self.value
"""


def _write_escalation_fixture(context: Path, blizzard: Path) -> None:
    _write(context / "domain" / "humans" / "escalation.md", ESCALATION_DOC)
    _write(blizzard / "src" / "blizzard" / "foundation" / "escalation_causes.py", ESCALATION_ENUM)


class CheckITests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.context = Path(self.tmp.name) / "blizzard-context"
        self.blizzard = Path(self.tmp.name) / "blizzard"
        _write_escalation_fixture(self.context, self.blizzard)
        self.doc = self.context / "domain" / "humans" / "escalation.md"
        self.enum = self.blizzard / "src" / "blizzard" / "foundation" / "escalation_causes.py"

    def _run(self):
        return drift.check_I(self.context, {"blizzard": self.blizzard})

    def _only_fail(self):
        findings = self._run()
        self.assertEqual(_shape(findings), [("I", "fail")])
        return findings[0]

    def test_equal_sets_pass_with_the_count(self):
        findings = self._run()
        self.assertEqual(_shape(findings), [("I", "pass")])
        self.assertIn("(2 causes)", findings[0].message)

    def test_a_cause_added_to_the_enum_fails(self):
        _write(self.enum, ESCALATION_ENUM.replace('    SPEND_CAP', '    EXTRA = "extra"\n    SPEND_CAP'))
        fail = self._only_fail()
        self.assertIn("only in EscalationCause: extra", fail.message)
        self.assertEqual((fail.file, fail.line), ("domain/humans/escalation.md", 7))

    def test_a_cause_removed_from_the_enum_fails(self):
        _write(self.enum, ESCALATION_ENUM.replace('    SPEND_CAP = "spend-cap"\n', ""))
        self.assertIn("only in the doc table: spend-cap", self._only_fail().message)

    def test_a_cause_added_to_the_doc_fails(self):
        _write(self.doc, ESCALATION_DOC.replace("| `spend-cap`   |\n", "| `spend-cap`   |\n| new | `extra` |\n", 1))
        self.assertIn("only in the doc table: extra", self._only_fail().message)

    def test_a_cause_removed_from_the_doc_fails(self):
        _write(self.doc, ESCALATION_DOC.replace("| the spend cap is hit    | `spend-cap`   |\n", ""))
        self.assertIn("only in EscalationCause: spend-cap", self._only_fail().message)

    def test_a_missing_doc_fails(self):
        self.doc.unlink()
        self.assertIn("escalation doc not found", self._only_fail().message)

    def test_a_missing_section_fails(self):
        _write(self.doc, ESCALATION_DOC.replace("## Why it escalated", "## Why"))
        self.assertIn("no `## Why it escalated` section", self._only_fail().message)

    def test_a_section_without_a_table_fails(self):
        _write(self.doc, "## Why it escalated\n\nProse only.\n\n## Next\n\n| Cause |\n| - |\n| `x` |\n")
        self.assertIn("no table", self._only_fail().message)

    def test_a_table_without_a_cause_column_fails(self):
        _write(self.doc, ESCALATION_DOC.replace("| Cause         |", "| Reason        |", 1))
        self.assertIn("no Cause column", self._only_fail().message)

    def test_a_cell_not_exactly_one_backticked_value_fails(self):
        for cell in ("spend-cap  ", "`a` `b`    ", "`a`, more  "):
            with self.subTest(cell=cell):
                _write(self.doc, ESCALATION_DOC.replace("`spend-cap`  ", cell, 1))
                self.assertIn("not exactly one backticked value", self._only_fail().message)

    def test_an_empty_table_fails(self):
        _write(self.doc, "## Why it escalated\n\n| Origin | Cause |\n| - | - |\n")
        self.assertIn("lists no causes", self._only_fail().message)

    def test_a_missing_enum_file_fails(self):
        self.enum.unlink()
        self.assertIn("file not found", self._only_fail().message)

    def test_an_unparsable_enum_file_fails(self):
        _write(self.enum, "class EscalationCause(:\n")
        self.assertIn("unparsable", self._only_fail().message)

    def test_a_missing_class_fails(self):
        _write(self.enum, ESCALATION_ENUM.replace("class EscalationCause", "class Other"))
        self.assertIn("no class EscalationCause", self._only_fail().message)

    def test_a_non_literal_member_fails(self):
        _write(self.enum, ESCALATION_ENUM.replace('"spend-cap"', '"spend" + "-cap"'))
        self.assertIn("SPEND_CAP of EscalationCause is not a string literal", self._only_fail().message)

    def test_an_empty_class_fails(self):
        _write(self.enum, "class EscalationCause:\n    pass\n")
        self.assertIn("has no members", self._only_fail().message)


class CheckGTests(unittest.TestCase):
    RULE_REL = "styles/Blizzard/ProcessReference.yml"
    RULE_TEXT = "extends: existence\nscope: text\ntokens:\n  - 'x'\n"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.context = self.root / "blizzard-context"
        self.blizzard = self.root / "blizzard"
        self.mock = self.root / "blizzard-mock"
        _write(self.context / self.RULE_REL, self.RULE_TEXT)
        _write(
            self.context / ".github" / "workflows" / "gate.yml",
            "      - run: mise x vale@3.22.0 -- vale --output=line .\n",
        )
        _write(self.context / "verifiability.md", "| `blizzard-context:markdown-prose-lint` | `mise x vale@3.22.0 -- vale --output=line .` |\n")
        self.checkouts = {"blizzard": self.blizzard, "blizzard-mock": self.mock}

    def _write_sibling(self, repo: Path, rule_text: str, vale_pin: str = "3.22.0") -> None:
        _write(repo / self.RULE_REL, rule_text)
        _write(repo / "mise.toml", f'[tools]\nvale = "{vale_pin}"\n')

    def test_byte_identical_copies_and_matching_pins_pass(self):
        self._write_sibling(self.blizzard, self.RULE_TEXT)
        self._write_sibling(self.mock, self.RULE_TEXT)
        findings = drift.check_G(self.context, self.checkouts)
        self.assertEqual([f for f in findings if f.status == "fail"], [])
        self.assertEqual(len([f for f in findings if f.status == "pass"]), 3)  # 2 rule copies + the pin agreement

    def test_a_diverged_copy_fails(self):
        self._write_sibling(self.blizzard, self.RULE_TEXT + "  - 'y'\n")
        self._write_sibling(self.mock, self.RULE_TEXT)
        findings = drift.check_G(self.context, self.checkouts)
        fails = [f for f in findings if f.status == "fail"]
        self.assertEqual(len(fails), 1)
        self.assertIn("blizzard/" + self.RULE_REL, fails[0].file)

    def test_a_missing_sibling_rule_fails(self):
        _write(self.blizzard / "mise.toml", '[tools]\nvale = "3.22.0"\n')
        self._write_sibling(self.mock, self.RULE_TEXT)
        findings = drift.check_G(self.context, self.checkouts)
        fails = [f for f in findings if f.status == "fail"]
        self.assertEqual(len(fails), 1)
        self.assertIn("not found", fails[0].message)

    def test_an_absent_sibling_checkout_warns_rather_than_fails(self):
        self._write_sibling(self.mock, self.RULE_TEXT)
        findings = drift.check_G(self.context, {"blizzard-mock": self.mock})
        self.assertEqual([f for f in findings if f.status == "fail"], [])
        warns = [f for f in findings if f.status == "warn" and "blizzard checkout not found" in f.message]
        self.assertEqual(len(warns), 1)

    def test_a_vale_pin_disagreement_fails(self):
        self._write_sibling(self.blizzard, self.RULE_TEXT, vale_pin="3.22.0")
        self._write_sibling(self.mock, self.RULE_TEXT, vale_pin="3.21.0")
        findings = drift.check_G(self.context, self.checkouts)
        fails = [f for f in findings if f.status == "fail"]
        self.assertEqual(len(fails), 1)
        self.assertIn("pin disagreement", fails[0].message)

    def test_a_missing_own_doc_pin_fails(self):
        self._write_sibling(self.blizzard, self.RULE_TEXT)
        self._write_sibling(self.mock, self.RULE_TEXT)
        (self.context / "verifiability.md").unlink()
        findings = drift.check_G(self.context, self.checkouts)
        fails = [f for f in findings if f.status == "fail"]
        self.assertEqual(len(fails), 1)
        self.assertIn("verifiability.md", fails[0].message)
        self.assertIn("could not be resolved", fails[0].message)

    def test_own_doc_pins_disagreeing_fails(self):
        self._write_sibling(self.blizzard, self.RULE_TEXT)
        self._write_sibling(self.mock, self.RULE_TEXT)
        _write(self.context / "verifiability.md", "mise x vale@3.21.0 -- vale --output=line .\n")
        findings = drift.check_G(self.context, self.checkouts)
        own_fails = [f for f in findings if f.status == "fail" and "own vale pins disagree" in f.message]
        self.assertEqual(len(own_fails), 1)

    def test_own_rule_missing_fails_immediately(self):
        (self.context / self.RULE_REL).unlink()
        findings = drift.check_G(self.context, self.checkouts)
        self.assertEqual(_shape(findings), [("G", "fail")])
        self.assertIn("not found in blizzard-context", findings[0].message)


class CopyRegistryLoadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def _load(self, payload: str):
        return drift.load_copy_registry(_write(self.root / "registry-copies.json", payload))

    def test_the_committed_census_loads_and_every_site_carries_a_reason(self):
        entries = drift.load_copy_registry()
        self.assertTrue(entries)
        for entry in entries:
            for site in entry["sites"]:
                self.assertTrue(site["reason"].strip(), f"{entry['id']} has a site with an empty reason")

    def test_an_empty_registry_is_refused(self):
        with self.assertRaises(drift.CopyRegistryError):
            self._load('{"registries": []}')

    def _entry(self, **site_overrides) -> str:
        site = {"repo": "blizzard-context", "file": "f.md", "role": "allowed", "reason": "a reason"}
        site.update(site_overrides)
        import json as _json

        probe = {"kind": "dir-file-count", "repo": "blizzard-context", "dir": "d"}
        return _json.dumps(
            {"registries": [{"id": "x", "what": "w", "noun": "n", "owner": "o", "probe": probe, "sites": [site]}]}
        )

    def test_a_well_formed_entry_loads(self):
        self.assertEqual(len(self._load(self._entry())), 1)

    def test_a_site_with_no_reason_is_refused(self):
        with self.assertRaises(drift.CopyRegistryError):
            self._load(self._entry(reason="  "))

    def test_a_site_with_an_unknown_role_is_refused(self):
        with self.assertRaises(drift.CopyRegistryError):
            self._load(self._entry(role="sanctioned"))

    def test_an_entry_missing_what_is_refused(self):
        # `what` is read on every check_F message path, so its absence must fail as a
        # census error rather than a KeyError out of run().
        import json as _json

        payload = _json.loads(self._entry())
        del payload["registries"][0]["what"]
        with self.assertRaises(drift.CopyRegistryError):
            self._load(_json.dumps(payload))

    def test_a_probe_missing_its_kind_specific_key_is_refused(self):
        # `_resolve_probe` indexes these with []; an unvalidated absence reaches run()
        # as a KeyError, which its handler does not catch and which takes the whole
        # NDJSON stream with it.
        import json as _json

        for kind, key in (
            ("md-table-rows", "section"),
            ("regex-count", "pattern"),
            ("py-tuple-len", "name"),
            ("dir-file-count", "dir"),
            ("glob-count", "glob"),
            ("md-heading-count", "file"),
            ("md-heading-count-glob", "glob"),
        ):
            probe = {"kind": kind, "repo": "blizzard-context", "file": "f.md", "section": "S",
                     "pattern": "p", "name": "N", "dir": "d", "glob": "*.md"}
            del probe[key]
            payload = _json.loads(self._entry())
            payload["registries"][0]["probe"] = probe
            with self.subTest(kind=kind, missing=key), self.assertRaises(drift.CopyRegistryError):
                self._load(_json.dumps(payload))

    def test_a_site_naming_an_unknown_repo_is_refused(self):
        # An unknown repo is never in `roots`, so the entry would skip as "checkout
        # absent" and still gate green with real drift unreported.
        with self.assertRaises(drift.CopyRegistryError):
            self._load(self._entry(repo="blizzrd"))

    def test_an_uncompilable_noun_or_line_requires_is_refused(self):
        import json as _json

        for field in ("noun", "line_requires"):
            payload = _json.loads(self._entry())
            payload["registries"][0][field] = "(unclosed"
            with self.subTest(field=field), self.assertRaises(drift.CopyRegistryError):
                self._load(_json.dumps(payload))

    def test_a_probe_field_of_the_wrong_type_is_refused(self):
        import json as _json

        payload = _json.loads(self._entry())
        payload["registries"][0]["probe"]["level"] = "two"
        with self.assertRaises(drift.CopyRegistryError):
            self._load(_json.dumps(payload))

    def test_an_unknown_probe_kind_is_refused(self):
        import json as _json

        payload = _json.loads(self._entry())
        payload["registries"][0]["probe"] = {"kind": "vibes", "repo": "blizzard-context"}
        with self.assertRaises(drift.CopyRegistryError):
            self._load(_json.dumps(payload))

    def test_unparseable_json_is_refused(self):
        with self.assertRaises(drift.CopyRegistryError):
            self._load("{not json")


if __name__ == "__main__":
    unittest.main()
