import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.coverage_audit import SCHEMA, build_coverage_audit
from baseevidence.outcomes import domain_rollup

ROOT = Path(__file__).resolve().parents[1]
OUTCOMES = ROOT / "data/outcomes.json"
STUDIES = ROOT / "data/studies.json"
PLANT_ADDENDUM = ROOT / "data/plant_addendum.json"
SNAPSHOT = ROOT / "examples/coverage-audit/report.json"
PINNED_OUTCOMES_SHA256 = "aaca627e4df181ced100fe5d3fd7e775390abbb48f182131829234ea2323729f"
PINNED_ROLLUP_SHA256 = "0373c0861d8019452e34b9c729861c8a0cf29452aaf8359279b133a2dbc26b1d"


def encode(audit):
    return json.dumps(audit, indent=2, sort_keys=True, allow_nan=False) + "\n"


class CoverageAuditTests(unittest.TestCase):
    def setUp(self):
        self.audit = build_coverage_audit(OUTCOMES, STUDIES, plant_addendum_path=PLANT_ADDENDUM)

    def test_known_catalog_counts_and_flags(self):
        audit = self.audit
        self.assertEqual(audit["schema"], SCHEMA)
        self.assertEqual(audit["status"], "descriptive_catalog_coverage_not_risk_of_bias_assessment")
        self.assertIs(audit["descriptive_only"], True)
        self.assertIs(audit["confirmatory_claim_allowed"], False)
        self.assertIs(audit["risk_of_bias_score_emitted"], False)
        self.assertIs(audit["causal_effect_estimated"], False)
        self.assertIs(audit["functional_rescue_inferred"], False)

        totals = audit["totals"]
        self.assertEqual(totals["studies"], 23)
        self.assertEqual(totals["populated_stages"], 6)
        self.assertEqual(totals["domains"], 11)
        self.assertEqual(totals["observations"], 54)
        self.assertEqual(totals["observations_with_independent_unit_count"], 27)
        self.assertEqual(totals["observations_with_undocumented_independent_unit_count"], 27)
        self.assertEqual(totals["plant_studies"], 3)
        self.assertEqual(
            totals["plant_study_ids"],
            ["plant-cbe-2017", "plant-cbe-offtargets-2019", "rice-seedcoat-cbe-2021"],
        )
        coverage = audit["independent_unit_coverage"]
        self.assertEqual(len(coverage["observation_ids_with_independent_unit_count"]), 27)
        self.assertEqual(len(coverage["observation_ids_with_undocumented_independent_unit_count"]), 27)
        self.assertEqual(
            set(coverage["observation_ids_with_independent_unit_count"])
            & set(coverage["observation_ids_with_undocumented_independent_unit_count"]),
            set(),
        )

    def test_plant_correction_linkage_coverage(self):
        linkage = self.audit["plant_correction_linkage"]
        self.assertEqual(linkage["addendum_schema"], "baseevidence-plant-addendum/1")
        self.assertEqual(linkage["catalog_plant_studies"], 3)
        self.assertEqual(linkage["addendum_entries"], 3)
        self.assertEqual(linkage["entries_with_corrections"], 1)
        self.assertEqual(linkage["linked_corrections"], 1)
        self.assertEqual(linkage["correction_pmids"], ["40275090"])
        self.assertEqual(linkage["plant_studies_with_correction_link"], ["plant-cbe-2017"])
        self.assertEqual(linkage["plant_studies_without_addendum_entry"], [])

        without = build_coverage_audit(OUTCOMES, STUDIES)
        self.assertIsNone(without["plant_correction_linkage"])

    def test_per_stage_and_per_domain_counts_sum_to_totals(self):
        audit = self.audit
        stages = {entry["stage"]: entry for entry in audit["per_stage"]}
        self.assertEqual(sorted(stages), ["animal", "human_case", "human_cells",
                                          "human_cohort", "human_trial", "plant"])
        self.assertEqual(stages["animal"]["studies"], 7)
        self.assertEqual(stages["animal"]["observations"], 24)
        self.assertEqual(stages["plant"]["studies"], 3)
        self.assertEqual(stages["plant"]["observations"], 3)
        self.assertEqual(stages["plant"]["observations_with_independent_unit_count"], 0)
        self.assertEqual(stages["human_case"]["studies"], 1)
        self.assertEqual(
            sum(entry["studies"] for entry in audit["per_stage"]), 23)
        self.assertEqual(
            sum(entry["observations"] for entry in audit["per_stage"]), 54)

        domains = {entry["domain"]: entry for entry in audit["per_domain"]}
        self.assertEqual(len(domains), 11)
        self.assertEqual(sum(entry["observations"] for entry in audit["per_domain"]), 54)
        adverse = domains["adverse_events"]
        self.assertEqual(adverse["observations"], 7)
        self.assertEqual(adverse["observations_with_independent_unit_count"], 6)
        self.assertEqual(adverse["observations_with_undocumented_independent_unit_count"], 1)
        self.assertEqual(adverse["observations_by_status"]["source_reports_no_signal"], 3)
        self.assertEqual(adverse["observations_by_status"]["source_reports_signal"], 4)
        for entry in audit["per_domain"]:
            self.assertEqual(
                sum(entry["observations_by_status"].values()), entry["observations"])
            self.assertEqual(
                sum(entry["comparison_design_distribution"].values()), entry["observations"])
            self.assertEqual(
                sum(entry["endpoint_hierarchy_distribution"].values()), entry["observations"])

    def test_declared_distributions_match_the_catalog(self):
        audit = self.audit
        self.assertEqual(audit["comparison_design_distribution"], {
            "between_groups": 33, "no_comparator": 14, "not_stated": 0,
            "uncontrolled_case": 2, "within_subject": 5})
        self.assertEqual(audit["endpoint_hierarchy_distribution"], {
            "exploratory": 7, "not_stated": 37, "post_hoc": 0,
            "primary": 6, "secondary": 4})
        self.assertEqual(audit["signal_role_distribution"], {
            "benefit": 17, "context": 20, "harm": 17, "unclear": 0})
        self.assertEqual(audit["observation_status_distribution"], {
            "not_assessed_in_review": 0, "source_reports_mixed": 2,
            "source_reports_no_signal": 7, "source_reports_signal": 45})
        for distribution in (audit["comparison_design_distribution"],
                             audit["endpoint_hierarchy_distribution"],
                             audit["signal_role_distribution"],
                             audit["observation_status_distribution"]):
            self.assertEqual(sum(distribution.values()), 54)

    def test_blinding_and_randomization_fields_are_reported_as_unknown_not_invented(self):
        fields = self.audit["risk_of_bias_reporting_fields"]
        for key in ("blinding", "randomization"):
            entry = fields[key]
            self.assertEqual(entry["reporting_presence"], "not_carried_by_catalog")
            self.assertEqual(entry["field_names_present"], [])
            self.assertIsNone(entry["observations_with_field"])
            self.assertIsNone(entry["observations_with_non_null_value"])
        self.assertIs(self.audit["risk_of_bias_score_emitted"], False)

    def test_deterministic_bytes_match_snapshot_and_cli(self):
        first = encode(self.audit)
        second = encode(build_coverage_audit(OUTCOMES, STUDIES, plant_addendum_path=PLANT_ADDENDUM))
        self.assertEqual(first, second)
        self.assertNotIn("\r", first)
        self.assertEqual(first.encode("utf-8"), SNAPSHOT.read_bytes())

        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(main(["audit-coverage"]), 0)
        self.assertEqual(stdout.getvalue(), first)
        parsed = json.loads(stdout.getvalue())
        self.assertEqual(json.dumps(parsed, indent=2, sort_keys=True) + "\n", stdout.getvalue())

        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "audit.json"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["audit-coverage", "--out", str(out)]), 0)
            self.assertEqual(out.read_bytes(), first.encode("utf-8"))
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit) as caught:
                main(["audit-coverage", "--out", str(out)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(out.read_bytes(), first.encode("utf-8"))

    def test_cli_accepts_explicit_paths_and_matches_builder(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(main([
                "audit-coverage",
                "--outcomes", str(OUTCOMES),
                "--studies", str(STUDIES),
                "--plant-addendum", str(PLANT_ADDENDUM),
            ]), 0)
        self.assertEqual(json.loads(stdout.getvalue()), self.audit)

    def test_fail_closed_on_malformed_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            duplicate = Path(directory) / "duplicate.json"
            duplicate.write_text('{"schema_version":1,"observations":[],"observations":[]}')
            out = Path(directory) / "audit.json"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit) as caught:
                main(["audit-coverage", "--outcomes", str(duplicate), "--out", str(out)])
            self.assertEqual(caught.exception.code, 2)
            self.assertFalse(out.exists())

            missing = Path(directory) / "missing.json"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit) as caught:
                main(["audit-coverage", "--studies", str(missing)])
            self.assertEqual(caught.exception.code, 2)

            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit) as caught:
                main(["audit-coverage", "--plant-addendum", str(missing)])
            self.assertEqual(caught.exception.code, 2)

            bad_domain = Path(directory) / "bad_domain.json"
            document = json.loads(OUTCOMES.read_bytes())
            document["observations"][0]["domain"] = "rejuvenation"
            bad_domain.write_text(json.dumps(document), encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit) as caught:
                main(["audit-coverage", "--outcomes", str(bad_domain)])
            self.assertEqual(caught.exception.code, 2)

    def test_legacy_count_coverage_demo_still_runs_under_its_new_name(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "count-demo"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main([
                    "audit-count-coverage",
                    str(ROOT / "examples/coverage.json"),
                    "--out", str(output),
                ]), 0)
            report = json.loads((output / "report.json").read_bytes())
            self.assertEqual(report["origin"], "synthetic_example")
            self.assertEqual(report["audit"]["whole_population_fractions"]["intended_only_cells"], 0.25)

    def test_pins_and_reproducible_snapshot_remain_unchanged(self):
        self.assertEqual(
            hashlib.sha256(OUTCOMES.read_bytes()).hexdigest(), PINNED_OUTCOMES_SHA256)
        rollup = domain_rollup(OUTCOMES, STUDIES)
        encoded = (json.dumps(rollup, indent=2, allow_nan=False) + "\n").encode("utf-8")
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), PINNED_ROLLUP_SHA256)
        self.assertEqual(self.audit["inputs"]["outcomes_sha256"], PINNED_OUTCOMES_SHA256)
        self.assertEqual(
            self.audit["inputs"]["studies_sha256"],
            hashlib.sha256(STUDIES.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            self.audit["plant_correction_linkage"]["addendum_sha256"],
            hashlib.sha256(PLANT_ADDENDUM.read_bytes()).hexdigest(),
        )


if __name__ == "__main__":
    unittest.main()
