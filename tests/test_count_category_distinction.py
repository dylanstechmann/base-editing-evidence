import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.coverage_audit import SCHEMA, build_coverage_audit
from baseevidence.outcomes import domain_rollup
from baseevidence.plant_addendum import DESK_RECEIPT_SCHEMA, export_desk_receipt

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/count-category-distinction"
OUTCOMES = FIXTURE / "outcomes.json"
STUDIES = FIXTURE / "studies.json"


def encode(document):
    return json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + "\n"


class CountCategoryDistinctionTests(unittest.TestCase):
    """Synthetic fixture: reported count, missing count and reported no-signal stay distinct.

    The fixture holds three synthetic observations: one with an explicitly
    reported independent-unit count, one whose source-reported count is
    undocumented (null, never zero), and one source-reported no-signal finding
    whose denominator is undocumented. These tests assert that the
    audit-coverage output and the desk receipt keep the three categories
    separate, that the no-signal finding stays a recorded status rather than a
    missing row, and that its undocumented denominator is never coerced to zero
    or treated as an independent sample.
    """

    def setUp(self):
        self.outcomes_digest = hashlib.sha256(OUTCOMES.read_bytes()).hexdigest()
        self.studies_digest = hashlib.sha256(STUDIES.read_bytes()).hexdigest()
        self.audit = build_coverage_audit(OUTCOMES, STUDIES)

    def test_fixture_declares_the_three_categories_as_synthetic_records(self):
        catalog = json.loads(STUDIES.read_bytes().decode("utf-8"))
        self.assertEqual([study["stage"] for study in catalog["studies"]], ["synthetic"] * 3)
        document = json.loads(OUTCOMES.read_bytes().decode("utf-8"))
        rows = {row["id"]: row for row in document["observations"]}
        self.assertEqual(rows["fixture-reported-count"]["n_independent_units"], 4)
        self.assertEqual(rows["fixture-reported-count"]["status"], "source_reports_signal")
        self.assertIsNone(rows["fixture-missing-count"]["n_independent_units"])
        self.assertEqual(rows["fixture-missing-count"]["status"], "source_reports_signal")
        self.assertIsNone(rows["fixture-reported-no-signal"]["n_independent_units"])
        self.assertEqual(rows["fixture-reported-no-signal"]["status"], "source_reports_no_signal")
        for row in rows.values():
            self.assertTrue(row["source_locator"])

    def test_coverage_audit_keeps_the_three_categories_distinct(self):
        audit = self.audit
        self.assertEqual(audit["schema"], SCHEMA)
        self.assertIs(audit["descriptive_only"], True)
        self.assertIs(audit["confirmatory_claim_allowed"], False)
        self.assertIs(audit["risk_of_bias_score_emitted"], False)
        self.assertIs(audit["causal_effect_estimated"], False)
        self.assertIs(audit["functional_rescue_inferred"], False)
        self.assertEqual(audit["inputs"], {"outcomes_sha256": self.outcomes_digest,
                                           "studies_sha256": self.studies_digest})
        self.assertEqual(audit["totals"]["studies"], 3)
        self.assertEqual(audit["totals"]["observations"], 3)
        self.assertEqual(audit["totals"]["observations_with_cohort_counts"], 0)

        coverage = audit["independent_unit_coverage"]
        self.assertEqual(coverage["observations_with_independent_unit_count"], 1)
        self.assertEqual(coverage["observations_with_undocumented_independent_unit_count"], 2)
        self.assertEqual(coverage["observation_ids_with_independent_unit_count"],
                         ["fixture-reported-count"])
        self.assertEqual(coverage["observation_ids_with_undocumented_independent_unit_count"],
                         ["fixture-missing-count", "fixture-reported-no-signal"])

        domains = {entry["domain"]: entry for entry in audit["per_domain"]}
        recorded = domains["dna_product"]
        self.assertEqual(recorded["observations_with_independent_unit_count"], 1)
        self.assertEqual(recorded["observation_ids_with_independent_unit_count"],
                         ["fixture-reported-count"])
        missing = domains["rna_outcomes"]
        self.assertEqual(missing["observations_with_independent_unit_count"], 0)
        self.assertEqual(missing["observation_ids_with_undocumented_independent_unit_count"],
                         ["fixture-missing-count"])
        no_signal = domains["adverse_events"]
        self.assertEqual(no_signal["observations_by_status"]["source_reports_no_signal"], 1)
        self.assertEqual(no_signal["observations_with_independent_unit_count"], 0)
        self.assertEqual(no_signal["observation_ids_with_undocumented_independent_unit_count"],
                         ["fixture-reported-no-signal"])

        self.assertEqual(audit["observation_status_distribution"]["source_reports_no_signal"], 1)
        self.assertEqual(audit["observation_status_distribution"]["source_reports_signal"], 2)

        first = encode(audit)
        self.assertEqual(first, encode(build_coverage_audit(OUTCOMES, STUDIES)))
        self.assertNotIn("\r", first)

    def test_desk_receipt_keeps_the_three_categories_distinct_and_pins_the_rollup(self):
        rollup = domain_rollup(OUTCOMES, STUDIES)
        rollup_bytes = (json.dumps(rollup, indent=2, allow_nan=False) + "\n").encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            out_a = Path(directory) / "receipt_a.json"
            out_b = Path(directory) / "receipt_b.json"
            receipt = export_desk_receipt(OUTCOMES, STUDIES, out_a, receipt_paths=[])
            export_desk_receipt(OUTCOMES, STUDIES, out_b, receipt_paths=[])
            self.assertEqual(out_a.read_bytes(), out_b.read_bytes())
            self.assertNotIn(b"\r", out_a.read_bytes())
            self.assertEqual(json.loads(out_a.read_bytes()), receipt)

            self.assertEqual(receipt["schema"], DESK_RECEIPT_SCHEMA)
            self.assertEqual(receipt["inputs"], {"outcomes_sha256": self.outcomes_digest,
                                                 "studies_sha256": self.studies_digest})
            self.assertEqual(receipt["rollup_pin"]["domain_rollup_sha256"],
                             hashlib.sha256(rollup_bytes).hexdigest())
            self.assertEqual(receipt["rollup_pin"]["schema"], "outcome-domain-rollup/1")
            summary = receipt["summary"]
            self.assertEqual(summary["studies"], 3)
            self.assertEqual(summary["observations"], 3)
            self.assertEqual(summary["observations_with_independent_unit_count"], 1)
            self.assertEqual(summary["observations_with_undocumented_independent_unit_count"], 2)
            self.assertEqual(summary["counts_by_stage"], {"synthetic": 3})
            self.assertEqual(summary["counts_by_all_schema_stages"]["synthetic"], 3)
            self.assertIsNone(receipt["plant_addendum"])
            self.assertEqual(receipt["epistemic_boundaries"], {
                "personal_genome_accepted": False,
                "guide_design_provided": False,
                "clinical_or_agronomic_efficacy_established": False,
                "human_benefit_or_rejuvenation_assessed": False,
                "scientific_review": "not_established_by_this_tool",
            })

            # The pinned rollup document itself separates the categories: the
            # no-signal finding is present as a recorded status, its denominator
            # stays undocumented (not zero), and it never becomes a recorded count.
            domains = {entry["domain"]: entry for entry in rollup["domains"]}
            self.assertEqual(domains["dna_product"]["observation_ids_by_independent_unit_count"],
                             {"recorded": ["fixture-reported-count"], "undocumented": []})
            self.assertEqual(domains["rna_outcomes"]["observation_ids_by_independent_unit_count"],
                             {"recorded": [], "undocumented": ["fixture-missing-count"]})
            adverse = domains["adverse_events"]
            self.assertEqual(adverse["observation_ids_by_independent_unit_count"],
                             {"recorded": [], "undocumented": ["fixture-reported-no-signal"]})
            self.assertEqual(adverse["observations_by_status"]["source_reports_no_signal"],
                             ["fixture-reported-no-signal"])
            self.assertEqual(rollup["totals"]["observations_by_independent_unit_count"],
                             {"recorded": 1, "undocumented": 2})
            self.assertEqual(
                rollup["totals"]["observation_ids_by_role_and_status"]["context"]["source_reports_no_signal"],
                ["fixture-reported-no-signal"])

            # The CLI form produces the same receipt content for the same inputs.
            out_cli = Path(directory) / "receipt_cli.json"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main([
                    "export-desk-receipt",
                    "--outcomes", str(OUTCOMES),
                    "--studies", str(STUDIES),
                    "--out", str(out_cli),
                ]), 0)
            cli_receipt = json.loads(out_cli.read_bytes())
            self.assertEqual(cli_receipt["summary"], summary)
            self.assertEqual(cli_receipt["inputs"], receipt["inputs"])
            self.assertEqual(cli_receipt["rollup_pin"], receipt["rollup_pin"])
            self.assertEqual(cli_receipt["receipt_verification"]["totals"]["failed"], 0)


if __name__ == "__main__":
    unittest.main()
