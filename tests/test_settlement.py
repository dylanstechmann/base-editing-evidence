import copy
import hashlib
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from baseevidence.agriculture_rollup import build_agriculture_rollup, encode_agriculture_rollup
from baseevidence.cli import main
from baseevidence.settlement import (
    CANONICAL_RESOURCES,
    CONTRIBUTION_SCHEMA,
    HANDOFF_SCHEMA,
    REPO_NAME,
    REQUIRED_CONTRIBUTION_KEYS,
    ZONE_ID,
    build_settlement_contribution,
    crop_trait_evidence_handoff,
    encode_settlement_contribution,
    load_settlement_scenario,
    validate_settlement_contribution,
)

ROOT = Path(__file__).resolve().parents[1]
OUTCOMES = ROOT / "data/outcomes.json"
STUDIES = ROOT / "data/studies.json"
PLANT_ADDENDUM = ROOT / "data/plant_addendum.json"
ROLLUP_SNAPSHOT = ROOT / "examples/plant-agriculture-rollup/report.json"
SCENARIO_PATH = ROOT / "examples/settlement-001/scenario.json"
CONTRIBUTION_PATH = ROOT / "examples/settlement-001/contribution.json"
FIXTURE = ROOT / "tests/fixtures/plant-agriculture-counts"

PINNED_SCENARIO_SHA256 = "7f0afd3e4553a3ba2560fba8256aba6ba68c4c8fb0c75b495e51cb2317f73e00"
PINNED_SCENARIO_BYTES = 6432
PINNED_AGRICULTURE_SHA256 = "33c218d1abbd2c7f30a800bf0a78c8cfe6cb5cb39ebc21b159fbdb97debf8e1e"
PINNED_AGRICULTURE_BYTES = 8706
PINNED_CONTRIBUTION_SHA256 = "39baae989ebdc2617e89de03667bbea865b2cdc29aa22edc8e953013c1a98031"
PINNED_CONTRIBUTION_BYTES = 8484


class SettlementContributionTests(unittest.TestCase):
    """Verify settlement-001 scenario pin, crop-trait handoff, schema invariants, and byte stability."""

    def setUp(self):
        self.scenario, self.scenario_sha256 = load_settlement_scenario(SCENARIO_PATH)
        self.contribution = build_settlement_contribution(
            SCENARIO_PATH,
            outcomes_path=OUTCOMES,
            studies_path=STUDIES,
            plant_addendum_path=PLANT_ADDENDUM,
            rollup_report_path=ROLLUP_SNAPSHOT,
        )

    def test_vendored_scenario_matches_pinned_bytes_and_sha256(self):
        raw = SCENARIO_PATH.read_bytes()
        self.assertEqual(len(raw), PINNED_SCENARIO_BYTES)
        self.assertNotIn(b"\r", raw)
        self.assertTrue(raw.endswith(b"\n"))
        self.assertEqual(hashlib.sha256(raw).hexdigest(), PINNED_SCENARIO_SHA256)
        self.assertEqual(self.scenario_sha256, PINNED_SCENARIO_SHA256)
        self.assertEqual(self.scenario["scenario_id"], "settlement-001")
        self.assertEqual(self.scenario["default_site"], "earth-subsurface")
        self.assertIs(self.scenario["synthetic"], True)

    def test_existing_plant_agriculture_rollup_pin_remains_byte_identical(self):
        raw = ROLLUP_SNAPSHOT.read_bytes()
        self.assertEqual(len(raw), PINNED_AGRICULTURE_BYTES)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), PINNED_AGRICULTURE_SHA256)
        rebuilt = encode_agriculture_rollup(
            build_agriculture_rollup(OUTCOMES, STUDIES, plant_addendum_path=PLANT_ADDENDUM)
        )
        self.assertEqual(raw, rebuilt)

    def test_crop_trait_evidence_handoff_extracts_committed_counts_and_boundaries(self):
        rollup = build_agriculture_rollup(OUTCOMES, STUDIES, plant_addendum_path=PLANT_ADDENDUM)
        rollup_sha = hashlib.sha256(encode_agriculture_rollup(rollup)).hexdigest()
        handoff = crop_trait_evidence_handoff(rollup, rollup_sha256=rollup_sha)

        self.assertEqual(handoff["schema"], HANDOFF_SCHEMA)
        self.assertEqual(handoff["provenance"]["rollup_sha256"], PINNED_AGRICULTURE_SHA256)
        self.assertEqual(handoff["study_counts"]["plant_studies"], 3)
        self.assertEqual(
            handoff["study_counts"]["plant_study_ids"],
            ["plant-cbe-2017", "plant-cbe-offtargets-2019", "rice-seedcoat-cbe-2021"],
        )
        self.assertEqual(handoff["study_counts"]["plant_observations"], 3)
        self.assertEqual(handoff["study_counts"]["addendum_entries"], 3)
        self.assertEqual(handoff["study_counts"]["correction_links"], 1)
        self.assertEqual(handoff["study_counts"]["correction_pmids"], ["40275090"])
        self.assertEqual(handoff["study_counts"]["plant_studies_with_correction_link"], ["plant-cbe-2017"])
        self.assertEqual(handoff["study_counts"]["denominator_gap_count_fields_documented"], 0)
        self.assertEqual(handoff["study_counts"]["denominator_gap_count_fields_undocumented"], 12)
        self.assertEqual(handoff["evidence_categories"]["reported_count"]["observations"], 0)
        self.assertEqual(handoff["evidence_categories"]["missing_count"]["observations"], 3)
        self.assertEqual(handoff["evidence_categories"]["reported_no_signal"]["observations"], 0)
        self.assertIs(handoff["evidence_categories"]["missing_denominators_coerced_to_zero"], False)
        self.assertIs(handoff["non_deployment_boundaries"]["descriptive_only"], True)
        self.assertIs(handoff["non_deployment_boundaries"]["agronomic_or_field_efficacy_established"], False)
        self.assertIs(handoff["non_deployment_boundaries"]["substitutes_for_environmental_control"], False)
        self.assertIs(handoff["non_deployment_boundaries"]["guide_design_or_protocol_provided"], False)
        self.assertIs(handoff["non_deployment_boundaries"]["human_clinical_transfer_established"], False)
        self.assertEqual(
            handoff["cross_repo_repositories"],
            ["habitat-resource-sandbox", "rural-florida-agriculture", "uniStemCourseSimulators"],
        )
        self.assertIn(PINNED_AGRICULTURE_SHA256, handoff["service_description"])
        self.assertIn("40275090", handoff["service_description"])
        self.assertEqual(len(handoff["boundary_gates"]), 2)
        self.assertIn(PINNED_AGRICULTURE_SHA256, handoff["boundary_gates"][0])
        self.assertIn("missing_count", handoff["boundary_gates"][1])

    def test_crop_trait_evidence_handoff_on_synthetic_fixture_and_fail_closed_boundaries(self):
        fixture_rollup = build_agriculture_rollup(FIXTURE / "outcomes.json", FIXTURE / "studies.json")
        fixture_sha = hashlib.sha256(encode_agriculture_rollup(fixture_rollup)).hexdigest()
        handoff = crop_trait_evidence_handoff(
            fixture_rollup,
            rollup_sha256=fixture_sha,
            rollup_source_ref="tests/fixtures/plant-agriculture-counts",
        )
        self.assertEqual(handoff["evidence_categories"]["reported_count"]["observations"], 1)
        self.assertEqual(handoff["evidence_categories"]["missing_count"]["observations"], 1)
        self.assertEqual(handoff["evidence_categories"]["reported_no_signal"]["observations"], 1)
        self.assertIsNone(handoff["study_counts"]["addendum_entries"])
        self.assertIsNone(handoff["study_counts"]["denominator_gap_count_fields_undocumented"])
        self.assertIn("no plant addendum supplied", handoff["service_description"])

        bad_efficacy = copy.deepcopy(fixture_rollup)
        bad_efficacy["agronomic_or_field_efficacy_established"] = True
        with self.assertRaisesRegex(ValueError, "agronomic_or_field_efficacy_established=false"):
            crop_trait_evidence_handoff(bad_efficacy, rollup_sha256=fixture_sha)

        bad_protocol = copy.deepcopy(fixture_rollup)
        bad_protocol["guide_design_or_protocol_provided"] = True
        with self.assertRaisesRegex(ValueError, "guide_design_or_protocol_provided=false"):
            crop_trait_evidence_handoff(bad_protocol, rollup_sha256=fixture_sha)

    def test_deterministic_emitter_matches_committed_contribution_bytes_and_sha256(self):
        encoded = encode_settlement_contribution(self.contribution)
        committed = CONTRIBUTION_PATH.read_bytes()
        self.assertEqual(encoded, committed)
        self.assertEqual(len(committed), PINNED_CONTRIBUTION_BYTES)
        self.assertEqual(hashlib.sha256(committed).hexdigest(), PINNED_CONTRIBUTION_SHA256)
        self.assertNotIn(b"\r", committed)
        self.assertTrue(committed.endswith(b"\n"))

        parsed = json.loads(committed.decode("utf-8"))
        canonical = json.dumps(parsed, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
        self.assertEqual(committed.decode("utf-8"), canonical)

        stdout_only = io.StringIO()
        with redirect_stdout(stdout_only):
            self.assertEqual(main(["emit-settlement"]), 0)
        self.assertEqual(stdout_only.getvalue().encode("utf-8"), committed)

        with tempfile.TemporaryDirectory() as directory:
            out_file = Path(directory) / "contribution.json"
            cli_stdout = io.StringIO()
            with redirect_stdout(cli_stdout):
                self.assertEqual(
                    main(["emit-settlement", "--scenario", str(SCENARIO_PATH), "--out", str(out_file)]),
                    0,
                )
            self.assertEqual(out_file.read_bytes(), committed)
            self.assertEqual(cli_stdout.getvalue().encode("utf-8"), committed)

            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                main(["emit-settlement", "--scenario", str(SCENARIO_PATH), "--out", str(out_file)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(out_file.read_bytes(), committed)

            symlink_out = Path(directory) / "link.json"
            os.symlink(Path(directory) / "target.json", symlink_out)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                main(["emit-settlement", "--scenario", str(SCENARIO_PATH), "--out", str(symlink_out)])
            self.assertEqual(caught.exception.code, 2)

    def test_contribution_schema_invariants_and_honest_not_assessed_resources(self):
        contrib = self.contribution
        self.assertEqual(set(contrib.keys()), REQUIRED_CONTRIBUTION_KEYS)
        self.assertEqual(validate_settlement_contribution(contrib, self.scenario, PINNED_SCENARIO_SHA256), [])

        self.assertEqual(contrib["schema"], CONTRIBUTION_SCHEMA)
        self.assertEqual(contrib["scenario_id"], "settlement-001")
        self.assertEqual(contrib["scenario_sha256"], PINNED_SCENARIO_SHA256)
        self.assertEqual(contrib["repo"], REPO_NAME)
        self.assertEqual(contrib["zone_id"], ZONE_ID)
        self.assertEqual(contrib["site"], "earth-subsurface")
        self.assertIs(contrib["synthetic"], True)

        resources = contrib["resources"]
        self.assertEqual([row["resource"] for row in resources], list(CANONICAL_RESOURCES))
        for row in resources:
            self.assertEqual(row["status"], "not_assessed")
            self.assertIsNone(row["value"])
            self.assertTrue((ROOT / row["source_ref"]).is_file(), f"Missing source_ref: {row['source_ref']}")

        services = {(s["service_id"], s["direction"], s["counterpart_zone"], s["status"]): s for s in contrib["services"]}
        self.assertEqual(
            set(services.keys()),
            {
                ("crop_trait_evidence", "provides", "farm", "evidence_only"),
                ("evidence_desk", "needs", "medical-research", "evidence_only"),
                ("crew_training", "needs", "training-center", "planned"),
            },
        )
        crop_desc = services[("crop_trait_evidence", "provides", "farm", "evidence_only")]["description"]
        self.assertIn(PINNED_AGRICULTURE_SHA256, crop_desc)
        self.assertIn("agronomic_or_field_efficacy_established=false", crop_desc)

        gates_joined = "\n".join(contrib["gates"])
        self.assertEqual(len(set(contrib["gates"])), len(contrib["gates"]))
        self.assertIn("BG-001..015", gates_joined)
        self.assertIn("sustainability remains not_assessed", gates_joined)
        self.assertIn(PINNED_AGRICULTURE_SHA256, gates_joined)

        bad_value = copy.deepcopy(contrib)
        bad_value["resources"][0]["value"] = 1.0
        self.assertTrue(validate_settlement_contribution(bad_value, self.scenario, PINNED_SCENARIO_SHA256))

        bad_missing = copy.deepcopy(contrib)
        bad_missing["resources"].pop()
        self.assertTrue(validate_settlement_contribution(bad_missing, self.scenario, PINNED_SCENARIO_SHA256))

        bad_extra = copy.deepcopy(contrib)
        bad_extra["extra_key"] = "disallowed"
        self.assertTrue(validate_settlement_contribution(bad_extra, self.scenario, PINNED_SCENARIO_SHA256))

        bad_zone = copy.deepcopy(contrib)
        bad_zone["services"][0]["counterpart_zone"] = "unknown-zone"
        self.assertTrue(validate_settlement_contribution(bad_zone, self.scenario, PINNED_SCENARIO_SHA256))

    def test_snapshot_drift_fails_closed_and_standalone_rollup_mode_matches(self):
        with tempfile.TemporaryDirectory() as directory:
            tampered = Path(directory) / "tampered.json"
            doc = json.loads(ROLLUP_SNAPSHOT.read_bytes().decode("utf-8"))
            doc["status"] = "tampered_status"
            tampered.write_bytes(encode_agriculture_rollup(doc))
            with self.assertRaisesRegex(ValueError, "does not match freshly computed catalog rollup"):
                build_settlement_contribution(
                    SCENARIO_PATH,
                    outcomes_path=OUTCOMES,
                    studies_path=STUDIES,
                    plant_addendum_path=PLANT_ADDENDUM,
                    rollup_report_path=tampered,
                )

            cli_stdout = io.StringIO()
            with redirect_stdout(cli_stdout):
                self.assertEqual(
                    main(["emit-settlement", "--rollup-report", str(ROLLUP_SNAPSHOT)]),
                    0,
                )
            self.assertEqual(cli_stdout.getvalue().encode("utf-8"), CONTRIBUTION_PATH.read_bytes())


if __name__ == "__main__":
    unittest.main()
