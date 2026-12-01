import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from baseevidence.agriculture_rollup import SCHEMA, build_agriculture_rollup, encode_agriculture_rollup
from baseevidence.cli import main
from baseevidence.outcomes import domain_rollup
from baseevidence.receipts import verification_summary

ROOT = Path(__file__).resolve().parents[1]
OUTCOMES = ROOT / "data/outcomes.json"
STUDIES = ROOT / "data/studies.json"
PLANT_ADDENDUM = ROOT / "data/plant_addendum.json"
SNAPSHOT = ROOT / "examples/plant-agriculture-rollup/report.json"
FIXTURE = ROOT / "tests/fixtures/plant-agriculture-counts"
FIXTURE_OUTCOMES = FIXTURE / "outcomes.json"
FIXTURE_STUDIES = FIXTURE / "studies.json"

PINNED_OUTCOMES_SHA256 = "aaca627e4df181ced100fe5d3fd7e775390abbb48f182131829234ea2323729f"
PINNED_STUDIES_SHA256 = "1ab4ad29c47f7001cd88eddfed709a8286f6b9ed00764d05bd961486cd98fb58"
PINNED_ADDENDUM_SHA256 = "bffc1c0e10a1daa4ee3d374d4dacef9c87bcde2fa93da81ac6663b0994917880"
PINNED_ROLLUP_SHA256 = "0373c0861d8019452e34b9c729861c8a0cf29452aaf8359279b133a2dbc26b1d"
PINNED_SNAPSHOT_SHA256 = "9ef4b8c0d76a35b5249c55808414abcee38bf5e5fadb85073395cb50582f29c6"
PINNED_SNAPSHOT_BYTES = 101772
PINNED_COVERAGE_SHA256 = "6e828eb5e3b716b28ab025bac49e204d4a2258651d1162277e80207920c69916"
PINNED_COVERAGE_BYTES = 25954
PINNED_RECEIPT_SUMMARY_SHA256 = "a09118044cb0c1871f3d5840308303caed59b03984df62ac3988c7cf07a57caa"
PINNED_AGRICULTURE_SHA256 = "33c218d1abbd2c7f30a800bf0a78c8cfe6cb5cb39ebc21b159fbdb97debf8e1e"
PINNED_AGRICULTURE_BYTES = 8706


class PlantAgricultureRollupTests(unittest.TestCase):
    """The committed plant/agriculture rollup is deterministic and descriptive-only."""

    def setUp(self):
        self.rollup = build_agriculture_rollup(OUTCOMES, STUDIES, plant_addendum_path=PLANT_ADDENDUM)

    def test_committed_rollup_declares_descriptive_boundaries_and_pinned_inputs(self):
        rollup = self.rollup
        self.assertEqual(rollup["schema"], SCHEMA)
        self.assertEqual(rollup["status"], "descriptive_plant_catalog_rollup_not_agronomic_or_field_efficacy_evidence")
        self.assertIs(rollup["descriptive_only"], True)
        self.assertIs(rollup["confirmatory_claim_allowed"], False)
        self.assertIs(rollup["agronomic_or_field_efficacy_established"], False)
        self.assertIs(rollup["substitutes_for_environmental_control"], False)
        self.assertIs(rollup["guide_design_or_protocol_provided"], False)
        self.assertIs(rollup["risk_of_bias_score_emitted"], False)
        self.assertIs(rollup["causal_effect_estimated"], False)
        self.assertIs(rollup["functional_rescue_inferred"], False)
        self.assertEqual(rollup["inputs"], {
            "outcomes_sha256": PINNED_OUTCOMES_SHA256,
            "studies_sha256": PINNED_STUDIES_SHA256,
            "plant_addendum_sha256": PINNED_ADDENDUM_SHA256,
        })

    def test_committed_rollup_aggregates_three_plant_studies_and_observations(self):
        totals = self.rollup["totals"]
        self.assertEqual(totals["plant_studies"], 3)
        self.assertEqual(
            totals["plant_study_ids"],
            ["plant-cbe-2017", "plant-cbe-offtargets-2019", "rice-seedcoat-cbe-2021"],
        )
        self.assertEqual(totals["plant_observations"], 3)
        self.assertEqual(totals["observations_with_independent_unit_count"], 0)
        self.assertEqual(totals["observations_with_undocumented_independent_unit_count"], 3)
        self.assertEqual(totals["reported_no_signal_observations"], 0)
        self.assertEqual(totals["addendum_entries"], 3)
        self.assertEqual(totals["correction_links"], 1)
        self.assertEqual(totals["denominator_gap_count_fields_undocumented"], 12)

        categories = self.rollup["count_categories"]
        self.assertEqual(categories["reported_count"], {"observations": 0, "observation_ids": []})
        self.assertEqual(categories["missing_count"], {
            "observations": 3,
            "observation_ids": [
                "plant-cbe-genomewide-offtargets",
                "plant-cbe-on-target-conversion",
                "rice-seedcoat-cbe-method",
            ],
        })
        self.assertEqual(categories["reported_no_signal"], {"observations": 0, "observation_ids": []})

        per_study = {entry["study_id"]: entry for entry in self.rollup["per_study"]}
        self.assertEqual(
            sorted(per_study),
            ["plant-cbe-2017", "plant-cbe-offtargets-2019", "rice-seedcoat-cbe-2021"],
        )
        for entry in per_study.values():
            self.assertEqual(entry["stage"], "plant")
            self.assertEqual(entry["observation_count"], 1)
            observation = entry["observations"][0]
            self.assertEqual(observation["count_category"], "missing_count")
            self.assertIsNone(observation["n_independent_units"])
            self.assertTrue(observation["source_locator"])

    def test_denominator_gaps_and_correction_linkage_are_carried(self):
        gaps = self.rollup["denominator_gaps"]
        self.assertEqual(gaps["progeny_generation_tracked_field"], "progeny_generation_tracked")
        self.assertEqual(gaps["count_field_names"], [
            "independent_field_lines",
            "regenerated_t0_plant_count",
            "tissue_culture_regeneration_rate",
            "whole_genome_offtarget_screen_count",
        ])
        self.assertEqual(gaps["totals"], {
            "studies": 3,
            "documented_count_fields": 0,
            "undocumented_count_fields": 12,
            "progeny_generation_tracked_values": ["not_stated_in_accessed_abstract"],
        })
        self.assertEqual(len(gaps["per_study"]), 3)
        for row in gaps["per_study"]:
            self.assertEqual(row["progeny_generation_tracked"], "not_stated_in_accessed_abstract")
            self.assertEqual(row["undocumented_count_fields"], 4)
            for field in gaps["count_field_names"]:
                self.assertIsNone(row[field])

        linkage = self.rollup["correction_linkage"]
        self.assertEqual(linkage["addendum_schema"], "baseevidence-plant-addendum/1")
        self.assertEqual(linkage["entries_with_corrections"], 1)
        self.assertEqual(linkage["linked_corrections"], 1)
        self.assertEqual(linkage["correction_pmids"], ["40275090"])
        self.assertEqual(linkage["plant_studies_with_correction_link"], ["plant-cbe-2017"])

    def test_cross_repo_context_carries_link_only_identifiers(self):
        entries = self.rollup["cross_repo_context"]
        by_repo = {entry["repository"]: entry for entry in entries}
        self.assertIn("rural-florida-agriculture", by_repo)
        self.assertIn("uniStemCourseSimulators", by_repo)
        self.assertEqual(
            by_repo["rural-florida-agriculture"]["relationship"],
            "separate_environmental_control_domain",
        )
        self.assertEqual(
            by_repo["uniStemCourseSimulators"]["relationship"],
            "shared_citation_identifier_awareness_only",
        )
        self.assertEqual([entry["repository"] for entry in entries], sorted(by_repo))
        for entry in entries:
            self.assertIs(entry["link_only"], True)
            self.assertIs(entry["content_imported"], False)

        self.assertEqual(self.rollup["epistemic_boundaries"], {
            "substitutes_for_environmental_control": False,
            "guide_design_or_protocol_provided": False,
            "agronomic_or_field_efficacy_established": False,
            "full_text_review_performed": False,
            "correction_text_fetched_locally": False,
            "human_clinical_transfer_established": False,
        })

    def test_deterministic_sorted_lf_matches_snapshot_and_cli(self):
        first = encode_agriculture_rollup(self.rollup)
        second = encode_agriculture_rollup(
            build_agriculture_rollup(OUTCOMES, STUDIES, plant_addendum_path=PLANT_ADDENDUM))
        self.assertEqual(first, second)
        self.assertNotIn(b"\r", first)
        self.assertTrue(first.endswith(b"\n"))
        self.assertEqual(first, SNAPSHOT.read_bytes())
        self.assertEqual(hashlib.sha256(first).hexdigest(), PINNED_AGRICULTURE_SHA256)
        self.assertEqual(len(first), PINNED_AGRICULTURE_BYTES)
        parsed = json.loads(first.decode("utf-8"))
        self.assertEqual(first.decode("utf-8"), json.dumps(parsed, indent=2, sort_keys=True, allow_nan=False) + "\n")

        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "rollup"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(main(["audit-plant-agriculture", "--out", str(out)]), 0)
            self.assertEqual((out / "report.json").read_bytes(), first)
            self.assertEqual(stdout.getvalue(), first.decode("utf-8"))

            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit) as raised:
                main(["audit-plant-agriculture", "--out", str(out)])
            self.assertEqual(raised.exception.code, 2)
            self.assertEqual((out / "report.json").read_bytes(), first)

    def test_cli_explicit_paths_match_builder(self):
        stdout = io.StringIO()
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "rollup"
            with redirect_stdout(stdout):
                self.assertEqual(main([
                    "audit-plant-agriculture",
                    "--outcomes", str(OUTCOMES),
                    "--studies", str(STUDIES),
                    "--plant-addendum", str(PLANT_ADDENDUM),
                    "--out", str(out),
                ]), 0)
        self.assertEqual(json.loads(stdout.getvalue()), self.rollup)

    def test_existing_pins_remain_unchanged(self):
        self.assertEqual(hashlib.sha256(OUTCOMES.read_bytes()).hexdigest(), PINNED_OUTCOMES_SHA256)
        self.assertEqual(hashlib.sha256(STUDIES.read_bytes()).hexdigest(), PINNED_STUDIES_SHA256)
        self.assertEqual(hashlib.sha256(PLANT_ADDENDUM.read_bytes()).hexdigest(), PINNED_ADDENDUM_SHA256)

        snapshot = ROOT / "examples/outcome-audit-reproducible/report.json"
        self.assertEqual(hashlib.sha256(snapshot.read_bytes()).hexdigest(), PINNED_SNAPSHOT_SHA256)
        self.assertEqual(len(snapshot.read_bytes()), PINNED_SNAPSHOT_BYTES)

        coverage = ROOT / "examples/coverage-audit/report.json"
        self.assertEqual(hashlib.sha256(coverage.read_bytes()).hexdigest(), PINNED_COVERAGE_SHA256)
        self.assertEqual(len(coverage.read_bytes()), PINNED_COVERAGE_BYTES)

        rollup = domain_rollup(OUTCOMES, STUDIES)
        encoded = (json.dumps(rollup, indent=2, allow_nan=False) + "\n").encode("utf-8")
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), PINNED_ROLLUP_SHA256)

        receipt_paths = sorted((ROOT / "data").glob("*receipt*.json"))
        summary = verification_summary(receipt_paths)
        self.assertEqual(summary["totals"], {"receipts": 20, "verified": 20, "failed": 0})
        encoded_summary = (json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
        self.assertEqual(hashlib.sha256(encoded_summary).hexdigest(), PINNED_RECEIPT_SUMMARY_SHA256)


class PlantAgricultureCountFixtureTests(unittest.TestCase):
    """Synthetic plant fixture: reported count, missing count and reported no-signal stay distinct.

    The fixture holds three synthetic plant-stage observations: one with an
    explicitly reported independent-unit count, one whose source-reported count
    is undocumented (null, never zero), and one source-reported no-signal
    finding whose denominator is undocumented. These tests assert that the
    rollup keeps the three categories separate, that the no-signal finding
    stays a recorded status rather than a missing row, and that a missing
    denominator is never coerced to zero or treated as an independent sample.
    """

    def setUp(self):
        self.rollup = build_agriculture_rollup(FIXTURE_OUTCOMES, FIXTURE_STUDIES)

    def test_fixture_declares_the_three_categories_as_synthetic_plant_records(self):
        catalog = json.loads(FIXTURE_STUDIES.read_bytes().decode("utf-8"))
        self.assertEqual([study["stage"] for study in catalog["studies"]], ["plant"] * 3)
        document = json.loads(FIXTURE_OUTCOMES.read_bytes().decode("utf-8"))
        rows = {row["id"]: row for row in document["observations"]}
        self.assertEqual(rows["fixture-plant-reported-count"]["n_independent_units"], 4)
        self.assertEqual(rows["fixture-plant-reported-count"]["status"], "source_reports_signal")
        self.assertIsNone(rows["fixture-plant-missing-count"]["n_independent_units"])
        self.assertEqual(rows["fixture-plant-missing-count"]["status"], "source_reports_signal")
        self.assertIsNone(rows["fixture-plant-reported-no-signal"]["n_independent_units"])
        self.assertEqual(rows["fixture-plant-reported-no-signal"]["status"], "source_reports_no_signal")
        for row in rows.values():
            self.assertTrue(row["source_locator"])

    def test_rollup_keeps_the_three_count_categories_distinct(self):
        rollup = self.rollup
        totals = rollup["totals"]
        self.assertEqual(totals["plant_studies"], 3)
        self.assertEqual(totals["plant_observations"], 3)
        self.assertEqual(totals["observations_with_independent_unit_count"], 1)
        self.assertEqual(totals["observations_with_undocumented_independent_unit_count"], 2)
        self.assertEqual(totals["reported_no_signal_observations"], 1)

        categories = rollup["count_categories"]
        self.assertEqual(categories["reported_count"],
                         {"observations": 1, "observation_ids": ["fixture-plant-reported-count"]})
        self.assertEqual(categories["missing_count"],
                         {"observations": 1, "observation_ids": ["fixture-plant-missing-count"]})
        self.assertEqual(categories["reported_no_signal"],
                         {"observations": 1, "observation_ids": ["fixture-plant-reported-no-signal"]})

        seen = set()
        for category in ("reported_count", "missing_count", "reported_no_signal"):
            ids = set(categories[category]["observation_ids"])
            self.assertFalse(ids & seen)
            seen |= ids
        self.assertEqual(len(seen), 3)

        per_study = {entry["study_id"]: entry for entry in rollup["per_study"]}
        self.assertEqual(per_study["fixture-plant-count-reported"]["observation_ids_by_count_category"],
                         {"reported_count": ["fixture-plant-reported-count"], "missing_count": [],
                          "reported_no_signal": []})
        self.assertEqual(per_study["fixture-plant-count-missing"]["observation_ids_by_count_category"],
                         {"reported_count": [], "missing_count": ["fixture-plant-missing-count"],
                          "reported_no_signal": []})
        self.assertEqual(per_study["fixture-plant-no-signal"]["observation_ids_by_count_category"],
                         {"reported_count": [], "missing_count": [],
                          "reported_no_signal": ["fixture-plant-reported-no-signal"]})

    def test_missing_denominator_is_never_coerced_to_zero(self):
        per_study = {entry["study_id"]: entry for entry in self.rollup["per_study"]}
        for study_id in ("fixture-plant-count-missing", "fixture-plant-no-signal"):
            observation = per_study[study_id]["observations"][0]
            self.assertIsNone(observation["n_independent_units"])
            self.assertNotEqual(observation["n_independent_units"], 0)
        reported = per_study["fixture-plant-count-reported"]["observations"][0]
        self.assertEqual(reported["n_independent_units"], 4)

        encoded = encode_agriculture_rollup(self.rollup)
        self.assertNotIn(b'"n_independent_units": 0', encoded)
        self.assertNotIn(b'"n_independent_units": 0.0', encoded)

    def test_fixture_without_addendum_keeps_derived_sections_unknown(self):
        rollup = self.rollup
        self.assertNotIn("plant_addendum_sha256", rollup["inputs"])
        self.assertIsNone(rollup["denominator_gaps"])
        self.assertIsNone(rollup["correction_linkage"])
        self.assertIsNone(rollup["cross_repo_context"])
        self.assertIsNone(rollup["epistemic_boundaries"])
        self.assertIsNone(rollup["totals"]["addendum_entries"])
        self.assertIsNone(rollup["totals"]["correction_links"])
        self.assertIsNone(rollup["totals"]["denominator_gap_count_fields_undocumented"])

    def test_fixture_rollup_is_deterministic_sorted_lf(self):
        first = encode_agriculture_rollup(self.rollup)
        second = encode_agriculture_rollup(build_agriculture_rollup(FIXTURE_OUTCOMES, FIXTURE_STUDIES))
        self.assertEqual(first, second)
        self.assertNotIn(b"\r", first)
        self.assertTrue(first.endswith(b"\n"))


if __name__ == "__main__":
    unittest.main()
