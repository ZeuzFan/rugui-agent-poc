from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from scripts.validate_plan import STAGES, validate


ROOT = Path(__file__).resolve().parents[1]


def example(name):
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"), parse_float=Decimal)


def completed_plan():
    plan = example("selected-concept.json")
    # Fictional footage and fictional approval, scoped to this test.
    plan["assets"].append({
        "id": "P2", "role": "product", "use": "cleared-for-run", "note": "Fictional book footage."
    })
    for shot in plan["storyboard"]["shots"][:2]:
        shot["source_ids"] = ["P2"]
        del shot["blocker"]
    plan["storyboard"]["production_mode"] = "local-edit"
    plan["production_approval"] = {
        "run_id": plan["run_id"], "production_mode": "local-edit",
        "option_id": "B1", "proposal_revision": "p1", "storyboard_revision": "s1",
        "scope": "produce", "evidence": "Fictional permission for a local cut. No upload."
    }
    return plan


class PlanTests(unittest.TestCase):
    def assert_error(self, plan, stage, path):
        errors = validate(plan, stage)
        self.assertTrue(any(error.startswith(path + ":") for error in errors), errors)

    def test_reference_only_can_plan_not_make(self):
        plan = example("reference-only.json")
        self.assertEqual(validate(plan, "proposal"), [])
        self.assert_error(plan, "production", "selection")

    def test_new_title_and_mechanism_cannot_mask_an_identical_story(self):
        plan = example("selected-concept.json")
        first, second = plan["options"][:2]
        for key in ("hook", "story", "zoom"):
            second[key] = first[key].upper().replace(" ", "  ")
        self.assert_error(plan, "proposal", "options[1]")
        second["story"] = "Different narrative."
        self.assertEqual(validate(plan, "proposal"), [])

    def test_source_ids_unique_within_a_shot_not_across_shots(self):
        plan = completed_plan()
        self.assertEqual(validate(plan, "production"), [])
        plan["storyboard"]["shots"][2]["source_ids"] = ["P1", "P1"]
        self.assert_error(plan, "storyboard", "storyboard.shots[2].source_ids[1]")

    def test_explicit_delegation_does_not_grant_production_permission(self):
        plan = completed_plan()
        plan["selection"]["basis"] = "user-delegated"
        del plan["production_approval"]
        self.assertEqual(validate(plan, "storyboard"), [])
        self.assert_error(plan, "production", "production_approval")

    def test_non_product_shots_only_are_not_a_product_film(self):
        plan = completed_plan()
        for shot in plan["storyboard"]["shots"]:
            shot.update(shows_product=False, source_ids=[])
        self.assert_error(plan, "production", "storyboard.shots")

    def test_concept_only_can_start_from_a_description(self):
        plan = example("selected-concept.json")
        for key in ("selection", "storyboard"):
            del plan[key]
        plan["assets"] = []
        self.assertEqual(validate(plan, "proposal"), [])

    def test_select_nonrecommended_option_but_block_missing_captures(self):
        plan = example("selected-concept.json")
        self.assertNotEqual(plan["recommendation"]["option_id"], plan["selection"]["option_id"])
        self.assertEqual(validate(plan, "storyboard"), [])
        self.assert_error(plan, "production", "storyboard.shots[0].blocker")
        self.assert_error(plan, "production", "production_approval")

    def test_recommendation_does_not_select(self):
        plan = example("selected-concept.json")
        del plan["selection"]
        self.assertEqual(validate(plan, "proposal"), [])  # exploratory timeline only
        self.assert_error(plan, "storyboard", "selection")

    def test_fully_declared_local_edit_passes_production(self):
        for stage in STAGES:
            with self.subTest(stage=stage):
                self.assertEqual(validate(completed_plan(), stage), [])

    def test_reference_route_requires_observed_transfer_for_production(self):
        plan = completed_plan()
        plan["route"] = "reference-led"
        example_a = example("reference-only.json")
        plan["route_reason"] = example_a["route_reason"]
        self.assert_error(plan, "production", "reference_transfers")
        plan["assets"].extend(example_a["assets"])
        plan["reference_transfers"] = [{**example_a["reference_transfers"][0], "status": "supported"}]
        self.assertEqual(validate(plan, "production"), [])
        plan["reference_transfers"][0]["reference_id"] = "P1"
        self.assert_error(plan, "production", "reference_transfers[0].reference_id")

    def test_reference_route_requires_an_applicable_transfer(self):
        plan = completed_plan()
        plan["route"] = "reference-led"
        reference = example("reference-only.json")
        plan["assets"].extend(reference["assets"])
        transfer = reference["reference_transfers"][0]
        plan["reference_transfers"] = [transfer]
        for status in ("needs-capture", "not-transferable", "requires-generation"):
            with self.subTest(status=status):
                transfer["status"] = status
                self.assert_error(plan, "production", "reference_transfers")
        plan["storyboard"]["production_mode"] = "generation"
        plan["production_approval"]["production_mode"] = "generation"
        self.assertEqual(validate(plan, "production"), [])

    def test_concept_with_reference_constraint_is_still_concept_led(self):
        plan = completed_plan()
        reference = example("reference-only.json")
        plan["assets"].extend(reference["assets"])
        plan["reference_transfers"] = reference["reference_transfers"]
        plan["route_reason"] = "Invent the story; borrow only the direction of the light for the final shot."
        self.assertEqual(validate(plan, "production"), [])
        plan["route"] = "hybrid"
        self.assert_error(plan, "proposal", "route")

    def test_reference_or_unknown_cannot_be_a_render_input(self):
        for role in ("reference", "unknown"):
            with self.subTest(role=role):
                plan = completed_plan()
                plan["assets"][0]["role"] = role
                self.assert_error(plan, "production", "assets[0].use")
                self.assert_error(plan, "production", "storyboard.shots[2].source_ids[0]")

    def test_brand_assets_cannot_replace_product_evidence(self):
        plan = completed_plan()
        plan["assets"][0]["role"] = "brand"
        self.assert_error(plan, "production", "storyboard.shots[2].source_ids")

    def test_pending_source_needs_a_named_draft_blocker(self):
        plan = example("selected-concept.json")
        plan["assets"][0]["use"] = "pending"
        self.assert_error(plan, "storyboard", "storyboard.shots[2].source_ids[0]")
        plan["storyboard"]["shots"][2]["blocker"] = "Confirm permission to use the front photo."
        self.assertEqual(validate(plan, "storyboard"), [])
        self.assert_error(plan, "production", "storyboard.shots[2].source_ids[0]")

    def test_stale_selection_board_or_production_approval_fails(self):
        plan = completed_plan()
        plan["proposal_revision"] = "p2"
        self.assert_error(plan, "storyboard", "selection.proposal_revision")
        self.assert_error(plan, "storyboard", "storyboard.proposal_revision")
        self.assert_error(plan, "production", "production_approval.proposal_revision")
        plan = completed_plan()
        plan["storyboard"]["revision"] = "s2"
        self.assert_error(plan, "production", "production_approval.storyboard_revision")

    def test_board_cannot_silently_switch_to_another_option(self):
        plan = completed_plan()
        plan["storyboard"]["option_id"] = "B2"
        self.assert_error(plan, "storyboard", "storyboard.option_id")

    def test_selection_board_and_approval_not_reused_across_runs(self):
        plan = completed_plan()
        plan["run_id"] = "different-test-run"
        for record in ("selection", "storyboard", "production_approval"):
            with self.subTest(record=record):
                self.assert_error(plan, "production", f"{record}.run_id")

    def test_review_only_or_wrong_mode_never_passes_production(self):
        plan = completed_plan()
        for mode in ("review-only", "generation", None):
            with self.subTest(mode=mode):
                plan["production_approval"]["production_mode"] = mode
                self.assert_error(plan, "production", "production_approval.production_mode")

    def test_review_only_prose_is_rejected_even_when_local_edit_is_declared(self):
        plan = completed_plan()
        for scope in (None, True, "review-only", "Only allowed to review, not to render.", "仅审阅，不得出片"):
            with self.subTest(scope=scope):
                plan["production_approval"]["scope"] = scope
                self.assert_error(plan, "production", "production_approval.scope")

    def test_production_requires_separate_evidence(self):
        plan = completed_plan()
        del plan["production_approval"]["evidence"]
        self.assert_error(plan, "production", "production_approval.evidence")

    def test_legacy_unselected_board_is_readable_but_not_production_ready(self):
        plan = completed_plan()
        del plan["storyboard"]["run_id"]
        del plan["selection"]
        del plan["production_approval"]
        self.assertEqual(validate(plan, "proposal"), [])
        self.assert_error(plan, "production", "storyboard.run_id")
        plan["storyboard"]["run_id"] = "someone-else"
        self.assert_error(plan, "proposal", "storyboard.run_id")

    def test_twelve_second_film_uses_brief_instead_of_default_duration(self):
        plan = completed_plan()
        plan["duration_seconds"] = Decimal("12")
        plan["storyboard"]["shots"][-1]["end"] = Decimal("12.0")
        self.assertEqual(validate(plan, "production"), [])

    def test_timeline_rejects_gaps_overlaps_and_wrong_duration(self):
        original = completed_plan()
        for start in (5, 5.5):
            with self.subTest(start=start):
                plan = deepcopy(original)
                plan["storyboard"]["shots"][1]["start"] = start
                self.assert_error(plan, "storyboard", "storyboard.shots[1].start")
        plan = deepcopy(original)
        plan["duration_seconds"] = 14
        self.assert_error(plan, "storyboard", "storyboard.shots")

    def test_invalid_types_and_duplicate_ids_yield_errors(self):
        plan = completed_plan()
        plan["duration_seconds"] = True
        plan["assets"].append(deepcopy(plan["assets"][0]))
        plan["storyboard"]["shots"][1]["source_ids"] = [[], "missing"]
        self.assert_error(plan, "storyboard", "duration_seconds")
        self.assert_error(plan, "storyboard", "assets[2].id")
        self.assert_error(plan, "storyboard", "storyboard.shots[1].source_ids[0]")
        self.assert_error(plan, "storyboard", "storyboard.shots[1].source_ids[1]")

    def test_cli_rejects_duplicate_keys_and_nonfinite_numbers(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            for data, message in (("{\"route\": 1, \"route\": 2}", "duplicate JSON field"),
                                  ("{\"duration_seconds\": NaN}", "non-finite")):
                with self.subTest(data=data):
                    path.write_text(data, encoding="utf-8")
                    result = subprocess.run([sys.executable, str(ROOT / "scripts/validate_plan.py"), str(path)],
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(message, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
