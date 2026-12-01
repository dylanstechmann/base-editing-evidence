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
from baseevidence.settlement import CANONICAL_RESOURCES, REPO_NAME, ZONE_ID
from baseevidence.settlement_multisite import (
    CONTRIBUTION_V2_SCHEMA,
    REQUIRED_CONTRIBUTION_V2_KEYS,
    REQUIRED_GAPS_FALSE_FLAGS,
    REQUIRED_SITE_PROFILE_KEYS,
    SCENARIO_V2_SCHEMA,
    SITE_EVIDENCE_GAPS_SCHEMA,
    build_settlement_multisite_bundle,
    build_site_evidence_gaps,
    encode_canonical_json,
    load_settlement_scenario_v2,
    validate_settlement_multisite_contribution,
    validate_site_evidence_gaps,
)

ROOT = Path(__file__).resolve().parents[1]
OUTCOMES = ROOT / "data/outcomes.json"
STUDIES = ROOT / "data/studies.json"
PLANT_ADDENDUM = ROOT / "data/plant_addendum.json"
ROLLUP_SNAPSHOT = ROOT / "examples/plant-agriculture-rollup/report.json"
S001_SCENARIO = ROOT / "examples/settlement-001/scenario.json"
S001_CONTRIBUTION = ROOT / "examples/settlement-001/contribution.json"
SCENARIO_V2_PATH = ROOT / "examples/settlement-002/scenario.json"
GAPS_V2_PATH = ROOT / "examples/settlement-002/site-evidence-gaps.json"
CONTRIBUTION_V2_PATH = ROOT / "examples/settlement-002/contribution.json"
FIXTURE = ROOT / "tests/fixtures/plant-agriculture-counts"

PINNED_SCENARIO_V2_SHA256 = "6ea84242c01b3dfdb44ce62723e6de99651c0ccab531f7f120cfd0ea1b35e9ea"
PINNED_SCENARIO_V2_BYTES = 9129
PINNED_GAPS_V2_SHA256 = "f96589029da8268b5194c7832ef22e56d59664493b4b89d8deb0b0adc675e225"
PINNED_GAPS_V2_BYTES = 26906
PINNED_CONTRIBUTION_V2_SHA256 = "059ea4c3df819c49b8dea0ad4937d35e80b44f1fe910693afa0e291dc87e72a9"
PINNED_CONTRIBUTION_V2_BYTES = 37212

PINNED_AGRICULTURE_SHA256 = "33c218d1abbd2c7f30a800bf0a78c8cfe6cb5cb39ebc21b159fbdb97debf8e1e"
PINNED_AGRICULTURE_BYTES = 8706
PINNED_S001_SCENARIO_SHA256 = "7f0afd3e4553a3ba2560fba8256aba6ba68c4c8fb0c75b495e51cb2317f73e00"
PINNED_S001_SCENARIO_BYTES = 6432
PINNED_S001_CONTRIBUTION_SHA256 = "39baae989ebdc2617e89de03667bbea865b2cdc29aa22edc8e953013c1a98031"
PINNED_S001_CONTRIBUTION_BYTES = 8484

EXPECTED_SITE_IDS = [
    "earth-subsurface",
    "earth-underwater",
    "mars-subsurface",
    "moon-subsurface",
    "orbital-station",
    "satellite-platform",
    "sky-island",
]
EXPECTED_APPLICABILITY = {
    "earth-subsurface": "applicable",
    "earth-underwater": "limited_envelope",
    "mars-subsurface": "limited_envelope",
    "moon-subsurface": "limited_envelope",
    "orbital-station": "limited_envelope",
    "satellite-platform": "not_applicable",
    "sky-island": "limited_envelope",
}


class SettlementMultisiteTests(unittest.TestCase):
    """Verify settlement-002 scenario pin, 7-site evidence-gap matrix, schema v2 invariants, and byte stability."""

    def setUp(self):
        self.scenario, self.scenario_sha256 = load_settlement_scenario_v2(SCENARIO_V2_PATH)
        self.contribution, self.gaps_matrix = build_settlement_multisite_bundle(
            SCENARIO_V2_PATH,
            outcomes_path=OUTCOMES,
            studies_path=STUDIES,
            plant_addendum_path=PLANT_ADDENDUM,
            rollup_report_path=ROLLUP_SNAPSHOT,
        )

    def test_vendored_scenario_v2_matches_pinned_bytes_and_sha256(self):
        raw = SCENARIO_V2_PATH.read_bytes()
        self.assertEqual(len(raw), PINNED_SCENARIO_V2_BYTES)
        self.assertNotIn(b"\r", raw)
        self.assertTrue(raw.endswith(b"\n"))
        self.assertEqual(hashlib.sha256(raw).hexdigest(), PINNED_SCENARIO_V2_SHA256)
        self.assertEqual(self.scenario_sha256, PINNED_SCENARIO_V2_SHA256)
        self.assertEqual(self.scenario["schema"], SCENARIO_V2_SCHEMA)
        self.assertEqual(self.scenario["scenario_id"], "settlement-002")
        self.assertIs(self.scenario["synthetic"], True)
        self.assertEqual(sorted(s["site_id"] for s in self.scenario["sites"]), EXPECTED_SITE_IDS)
        self.assertEqual([d["site_id"] for d in self.scenario["deferred_sites"]], ["deep-space-ship"])

    def test_existing_settlement_001_and_plant_agriculture_rollup_remain_unchanged(self):
        rollup_raw = ROLLUP_SNAPSHOT.read_bytes()
        self.assertEqual(len(rollup_raw), PINNED_AGRICULTURE_BYTES)
        self.assertEqual(hashlib.sha256(rollup_raw).hexdigest(), PINNED_AGRICULTURE_SHA256)
        rebuilt_rollup = encode_agriculture_rollup(
            build_agriculture_rollup(OUTCOMES, STUDIES, plant_addendum_path=PLANT_ADDENDUM)
        )
        self.assertEqual(rollup_raw, rebuilt_rollup)

        s001_scen = S001_SCENARIO.read_bytes()
        self.assertEqual(len(s001_scen), PINNED_S001_SCENARIO_BYTES)
        self.assertEqual(hashlib.sha256(s001_scen).hexdigest(), PINNED_S001_SCENARIO_SHA256)

        s001_contrib = S001_CONTRIBUTION.read_bytes()
        self.assertEqual(len(s001_contrib), PINNED_S001_CONTRIBUTION_BYTES)
        self.assertEqual(hashlib.sha256(s001_contrib).hexdigest(), PINNED_S001_CONTRIBUTION_SHA256)

    def test_site_evidence_gaps_matrix_pins_sha256_and_epistemic_boundaries(self):
        encoded = encode_canonical_json(self.gaps_matrix)
        committed = GAPS_V2_PATH.read_bytes()
        self.assertEqual(encoded, committed)
        self.assertEqual(len(committed), PINNED_GAPS_V2_BYTES)
        self.assertEqual(hashlib.sha256(committed).hexdigest(), PINNED_GAPS_V2_SHA256)
        self.assertNotIn(b"\r", committed)
        self.assertTrue(committed.endswith(b"\n"))

        parsed = json.loads(committed.decode("utf-8"))
        canonical = json.dumps(parsed, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
        self.assertEqual(committed.decode("utf-8"), canonical)

        self.assertEqual(validate_site_evidence_gaps(self.gaps_matrix, self.scenario, PINNED_SCENARIO_V2_SHA256), [])
        self.assertEqual(self.gaps_matrix["schema"], SITE_EVIDENCE_GAPS_SCHEMA)
        self.assertEqual(self.gaps_matrix["scenario_id"], "settlement-002")
        self.assertEqual(self.gaps_matrix["scenario_sha256"], PINNED_SCENARIO_V2_SHA256)
        self.assertIs(self.gaps_matrix["synthetic"], True)
        self.assertIs(self.gaps_matrix["descriptive_only"], True)
        for flag in REQUIRED_GAPS_FALSE_FLAGS:
            self.assertIs(self.gaps_matrix[flag], False, f"Expected {flag}=False")

        self.assertEqual(self.gaps_matrix["provenance"]["rollup_sha256"], PINNED_AGRICULTURE_SHA256)
        self.assertEqual(
            self.gaps_matrix["summary"]["applicability_counts"],
            {"applicable": 1, "limited_envelope": 5, "not_applicable": 1},
        )
        self.assertEqual(self.gaps_matrix["summary"]["sites_with_established_agronomic_efficacy"], 0)
        self.assertEqual(self.gaps_matrix["summary"]["sites_with_catalog_stressor_coverage"], 0)
        self.assertEqual(self.gaps_matrix["summary"]["sustainability"], "not_assessed")
        self.assertEqual(self.gaps_matrix["summary"]["bg_gates_status"], "BG-001..015 UNRESOLVED")
        self.assertEqual([d["site_id"] for d in self.gaps_matrix["deferred_sites"]], ["deep-space-ship"])

        sites = self.gaps_matrix["sites"]
        self.assertEqual([s["site_id"] for s in sites], EXPECTED_SITE_IDS)
        by_site = {s["site_id"]: s for s in sites}
        for sid, expected_app in EXPECTED_APPLICABILITY.items():
            entry = by_site[sid]
            self.assertEqual(entry["applicability"], expected_app)
            self.assertIs(entry["boundary_flags"]["descriptive_only"], True)
            self.assertIs(entry["boundary_flags"]["confirmatory_claim_allowed"], False)
            self.assertIs(entry["boundary_flags"]["agronomic_or_field_efficacy_established"], False)
            self.assertIs(entry["boundary_flags"]["substitutes_for_environmental_control"], False)
            self.assertIs(entry["boundary_flags"]["guide_design_or_protocol_provided"], False)
            self.assertEqual(entry["catalog_coverage"]["catalog_studies_covering_site_stressors"], 0)
            for gap in entry["evidence_gaps"]:
                self.assertTrue(
                    (ROOT / gap["catalog_limit_ref"]).is_file(),
                    f"Missing catalog_limit_ref: {gap['catalog_limit_ref']}",
                )

        self.assertIn("artificial_led_photobiology", by_site["earth-subsurface"]["site_stressors"])
        self.assertIn("high_humidity_closed_loop_atmosphere", by_site["earth-underwater"]["site_stressors"])
        self.assertIn("martian_regolith_perchlorates_and_salinity", by_site["mars-subsurface"]["site_stressors"])
        self.assertIn("low_gravity_0_165g", by_site["moon-subsurface"]["site_stressors"])
        self.assertIn("microgravity_0g_fluid_and_root_transport", by_site["orbital-station"]["site_stressors"])
        self.assertEqual(by_site["satellite-platform"]["crop_production_context"], "uncrewed_no_crop_production")
        self.assertIn("high_altitude_uv_radiation", by_site["sky-island"]["site_stressors"])

    def test_contribution_v2_matches_pinned_bytes_and_all_9_resources_not_assessed_across_7_sites(self):
        encoded = encode_canonical_json(self.contribution)
        committed = CONTRIBUTION_V2_PATH.read_bytes()
        self.assertEqual(encoded, committed)
        self.assertEqual(len(committed), PINNED_CONTRIBUTION_V2_BYTES)
        self.assertEqual(hashlib.sha256(committed).hexdigest(), PINNED_CONTRIBUTION_V2_SHA256)
        self.assertNotIn(b"\r", committed)
        self.assertTrue(committed.endswith(b"\n"))

        parsed = json.loads(committed.decode("utf-8"))
        canonical = json.dumps(parsed, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
        self.assertEqual(committed.decode("utf-8"), canonical)

        contrib = self.contribution
        self.assertEqual(set(contrib.keys()), REQUIRED_CONTRIBUTION_V2_KEYS)
        self.assertEqual(
            validate_settlement_multisite_contribution(
                contrib,
                self.scenario,
                PINNED_SCENARIO_V2_SHA256,
                require_all_not_assessed=True,
            ),
            [],
        )
        self.assertEqual(contrib["schema"], CONTRIBUTION_V2_SCHEMA)
        self.assertEqual(contrib["scenario_id"], "settlement-002")
        self.assertEqual(contrib["scenario_sha256"], PINNED_SCENARIO_V2_SHA256)
        self.assertEqual(contrib["repo"], REPO_NAME)
        self.assertEqual(contrib["zone_id"], ZONE_ID)
        self.assertIs(contrib["synthetic"], True)

        site_profiles = contrib["site_profiles"]
        self.assertEqual(len(site_profiles), 7)
        self.assertEqual([sp["site_id"] for sp in site_profiles], EXPECTED_SITE_IDS)

        total_resource_entries = 0
        for sp in site_profiles:
            self.assertEqual(set(sp.keys()), REQUIRED_SITE_PROFILE_KEYS)
            self.assertEqual(sp["applicability"], EXPECTED_APPLICABILITY[sp["site_id"]])
            resources = sp["resources"]
            self.assertEqual([r["resource"] for r in resources], list(CANONICAL_RESOURCES))
            for row in resources:
                total_resource_entries += 1
                self.assertEqual(row["status"], "not_assessed")
                self.assertIsNone(row["value"])
                self.assertTrue((ROOT / row["source_ref"]).is_file(), f"Missing source_ref: {row['source_ref']}")
        self.assertEqual(total_resource_entries, 63)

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
        self.assertIn(PINNED_GAPS_V2_SHA256, crop_desc)
        self.assertIn("agronomic_or_field_efficacy_established=false", crop_desc)
        self.assertIn("guide_design_or_protocol_provided=false", crop_desc)

        gates_joined = "\n".join(contrib["gates"])
        self.assertEqual(len(set(contrib["gates"])), len(contrib["gates"]))
        self.assertIn("BG-001..015", gates_joined)
        self.assertIn("sustainability remains not_assessed", gates_joined)
        self.assertIn("deep-space-ship", gates_joined)
        self.assertIn(PINNED_AGRICULTURE_SHA256, gates_joined)
        self.assertIn(PINNED_GAPS_V2_SHA256, gates_joined)

    def test_cli_emit_settlement_002_determinism_append_only_and_symlink_guards(self):
        committed_contrib = CONTRIBUTION_V2_PATH.read_bytes()
        committed_gaps = GAPS_V2_PATH.read_bytes()

        stdout_only = io.StringIO()
        with redirect_stdout(stdout_only):
            self.assertEqual(main(["emit-settlement-002"]), 0)
        self.assertEqual(stdout_only.getvalue().encode("utf-8"), committed_contrib)

        standalone_stdout = io.StringIO()
        with redirect_stdout(standalone_stdout):
            self.assertEqual(
                main(["emit-settlement-002", "--rollup-report", str(ROLLUP_SNAPSHOT)]),
                0,
            )
        self.assertEqual(standalone_stdout.getvalue().encode("utf-8"), committed_contrib)

        with tempfile.TemporaryDirectory() as directory:
            out_file = Path(directory) / "contribution.json"
            gaps_file = Path(directory) / "site-evidence-gaps.json"
            cli_stdout = io.StringIO()
            with redirect_stdout(cli_stdout):
                self.assertEqual(
                    main(
                        [
                            "emit-settlement-002",
                            "--scenario",
                            str(SCENARIO_V2_PATH),
                            "--out",
                            str(out_file),
                            "--gaps-out",
                            str(gaps_file),
                        ]
                    ),
                    0,
                )
            self.assertEqual(out_file.read_bytes(), committed_contrib)
            self.assertEqual(gaps_file.read_bytes(), committed_gaps)
            self.assertEqual(cli_stdout.getvalue().encode("utf-8"), committed_contrib)

            # Existing --gaps-out refuses before writing a brand-new --out file
            fresh_out = Path(directory) / "fresh-contribution.json"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                main(
                    [
                        "emit-settlement-002",
                        "--scenario",
                        str(SCENARIO_V2_PATH),
                        "--out",
                        str(fresh_out),
                        "--gaps-out",
                        str(gaps_file),
                    ]
                )
            self.assertEqual(caught.exception.code, 2)
            self.assertFalse(fresh_out.exists())

            # Identical --out and --gaps-out paths rejected
            same_path = Path(directory) / "same.json"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                main(
                    [
                        "emit-settlement-002",
                        "--scenario",
                        str(SCENARIO_V2_PATH),
                        "--out",
                        str(same_path),
                        "--gaps-out",
                        str(same_path),
                    ]
                )
            self.assertEqual(caught.exception.code, 2)
            self.assertFalse(same_path.exists())

            # Symlink target rejected
            symlink_out = Path(directory) / "link.json"
            os.symlink(Path(directory) / "target.json", symlink_out)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                main(["emit-settlement-002", "--scenario", str(SCENARIO_V2_PATH), "--gaps-out", str(symlink_out)])
            self.assertEqual(caught.exception.code, 2)

    def test_fail_closed_validation_and_fixture_without_addendum(self):
        # Contribution fail-closed cases
        bad_numeric = copy.deepcopy(self.contribution)
        bad_numeric["site_profiles"][0]["resources"][0]["status"] = "derived"
        bad_numeric["site_profiles"][0]["resources"][0]["value"] = 1.0
        self.assertTrue(
            validate_settlement_multisite_contribution(
                bad_numeric,
                self.scenario,
                PINNED_SCENARIO_V2_SHA256,
                require_all_not_assessed=True,
            )
        )

        bad_value = copy.deepcopy(self.contribution)
        bad_value["site_profiles"][0]["resources"][0]["value"] = 0.0
        self.assertTrue(
            validate_settlement_multisite_contribution(bad_value, self.scenario, PINNED_SCENARIO_V2_SHA256)
        )

        bad_order = copy.deepcopy(self.contribution)
        bad_order["site_profiles"].reverse()
        self.assertTrue(
            validate_settlement_multisite_contribution(bad_order, self.scenario, PINNED_SCENARIO_V2_SHA256)
        )

        bad_missing_site = copy.deepcopy(self.contribution)
        bad_missing_site["site_profiles"].pop()
        self.assertTrue(
            validate_settlement_multisite_contribution(bad_missing_site, self.scenario, PINNED_SCENARIO_V2_SHA256)
        )

        bad_extra_key = copy.deepcopy(self.contribution)
        bad_extra_key["site"] = "earth-subsurface"
        self.assertTrue(
            validate_settlement_multisite_contribution(bad_extra_key, self.scenario, PINNED_SCENARIO_V2_SHA256)
        )

        # Site evidence gap matrix fail-closed cases
        for flag in (
            "confirmatory_claim_allowed",
            "agronomic_or_field_efficacy_established",
            "substitutes_for_environmental_control",
            "guide_design_or_protocol_provided",
        ):
            tampered = copy.deepcopy(self.gaps_matrix)
            tampered[flag] = True
            self.assertTrue(
                validate_site_evidence_gaps(tampered, self.scenario, PINNED_SCENARIO_V2_SHA256),
                f"Expected validator to reject {flag}=True",
            )

        bad_sust = copy.deepcopy(self.gaps_matrix)
        bad_sust["summary"]["sustainability"] = "assessed"
        self.assertTrue(validate_site_evidence_gaps(bad_sust, self.scenario, PINNED_SCENARIO_V2_SHA256))

        # Tampered rollup snapshot drift fails closed
        with tempfile.TemporaryDirectory() as directory:
            tampered_rollup = Path(directory) / "tampered.json"
            doc = json.loads(ROLLUP_SNAPSHOT.read_bytes().decode("utf-8"))
            doc["status"] = "tampered_status"
            tampered_rollup.write_bytes(encode_agriculture_rollup(doc))
            with self.assertRaisesRegex(ValueError, "does not match freshly computed catalog rollup"):
                build_settlement_multisite_bundle(
                    SCENARIO_V2_PATH,
                    outcomes_path=OUTCOMES,
                    studies_path=STUDIES,
                    plant_addendum_path=PLANT_ADDENDUM,
                    rollup_report_path=tampered_rollup,
                )

        # Fixture without plant_addendum keeps undocumented addendum gap fields null (never coerced to 0)
        fixture_gaps = build_site_evidence_gaps(
            SCENARIO_V2_PATH,
            outcomes_path=FIXTURE / "outcomes.json",
            studies_path=FIXTURE / "studies.json",
            rollup_source_ref="tests/fixtures/plant-agriculture-counts",
        )
        self.assertIsNone(fixture_gaps["catalog_baseline"]["addendum_entries"])
        self.assertIsNone(fixture_gaps["catalog_baseline"]["denominator_gap_count_fields_undocumented"])
        self.assertEqual(fixture_gaps["catalog_baseline"]["count_categories"]["reported_count"], 1)
        self.assertEqual(fixture_gaps["catalog_baseline"]["count_categories"]["missing_count"], 1)
        self.assertEqual(fixture_gaps["catalog_baseline"]["count_categories"]["reported_no_signal"], 1)
        self.assertIsNone(
            fixture_gaps["sites"][0]["catalog_coverage"]["addendum_undocumented_denominator_gap_fields"]
        )


if __name__ == "__main__":
    unittest.main()
