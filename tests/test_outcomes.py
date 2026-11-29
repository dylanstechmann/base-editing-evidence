import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path

from baseevidence.audit import validate_studies
from baseevidence.cli import main
from baseevidence.outcomes import audit_outcomes, domain_rollup, outcome_report

ROOT = Path(__file__).resolve().parents[1]


class OutcomeTests(unittest.TestCase):
    def setUp(self):
        self.document = json.loads((ROOT / "data/outcomes.json").read_text(encoding="utf-8"))
        self.studies = validate_studies(json.loads((ROOT / "data/studies.json").read_text(encoding="utf-8")))

    def test_clinical_case_does_not_fill_molecular_or_durability_domains(self):
        report = outcome_report(ROOT / "data/outcomes.json", ROOT / "data/studies.json")
        self.assertEqual(report["documented_domains_by_study"]["cps1-case-2025"], ["adverse_events", "clinical_function"])
        self.assertIn("durability", report["undocumented_domains_in_catalog"]["cps1-case-2025"])
        self.assertIn("dna_product", report["undocumented_domains_in_catalog"]["cps1-case-2025"])
        self.assertFalse(report["functional_rescue_inferred"])
        self.assertEqual(len(report["study_catalog_sha256"]), 64)

    def test_domain_review_distinguishes_missing_rows_review_gaps_and_negative_findings(self):
        first, second, third = self.studies[:3]
        template = self.document["observations"][0]
        def observation(key, study, status):
            return dict(template, id=key, study_id=study["id"], domain="adverse_events",
                        status=status, n_independent_units=None)

        self.document["observations"] = [
            observation("negative", first, "source_reports_no_signal"),
            observation("gap", second, "not_assessed_in_review"),
            observation("other_gap", first, "not_assessed_in_review"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            input_file = Path(tmp) / "outcomes.json"
            input_file.write_text(json.dumps(self.document), encoding="utf-8")
            output = Path(tmp) / "report"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["audit-outcomes", str(input_file), "--studies",
                                       str(ROOT / "data/studies.json"), "--domain", "adverse_events",
                                       "--out", str(output)]), 0)
            summary = json.loads((output / "report.json").read_bytes())["domain_review"]
        self.assertEqual(summary["domain"], "adverse_events")
        by_id = {r["study_id"]: r for r in summary["studies"]}
        self.assertEqual(len(by_id), len(self.studies))
        self.assertEqual(by_id[first["id"]]["catalog_coverage"], "source_outcome_recorded")
        self.assertEqual(by_id[first["id"]]["observation_ids_by_status"],
                         {"source_reports_no_signal": ["negative"], "not_assessed_in_review": ["other_gap"]})
        self.assertEqual(by_id[second["id"]]["catalog_coverage"], "explicit_review_gap")
        self.assertEqual(by_id[third["id"]]["catalog_coverage"], "no_catalog_row")
        self.assertEqual(by_id[third["id"]]["observation_ids_by_status"], {})

    def test_adverse_events_review_does_not_turn_sixteen_missing_rows_into_no_signal(self):
        report = outcome_report(ROOT / "data/outcomes.json", ROOT / "data/studies.json",
                                domain="adverse_events")
        rows = report["domain_review"]["studies"]
        missing = [row for row in rows if row["catalog_coverage"] == "no_catalog_row"]
        recorded = [row for row in rows if row["catalog_coverage"] == "source_outcome_recorded"]
        no_signal = [row for row in rows if "source_reports_no_signal" in row["observation_ids_by_status"]]
        self.assertEqual(len(rows), 23)
        self.assertEqual(len(missing), 16)
        self.assertEqual(len(recorded), 7)
        self.assertTrue(all(row["observation_ids_by_status"] == {} for row in missing))
        self.assertEqual(len(no_signal), 3)
        self.assertTrue(all(row["catalog_coverage"] == "source_outcome_recorded" for row in no_signal))

    def test_single_case_cannot_be_replicated_by_visits_or_assays(self):
        self.document["observations"][0]["n_independent_units"] = 7
        with self.assertRaisesRegex(ValueError, "single-patient"):
            audit_outcomes(self.document, self.studies)

    def test_unknown_count_and_review_gap_remain_unknown(self):
        row = self.document["observations"][2]
        row["status"] = "not_assessed_in_review"
        report = audit_outcomes(self.document, self.studies)
        self.assertIsNone(report["observations"][2]["n_independent_units"])
        self.assertEqual(report["documented_domains_by_study"][row["study_id"]], [])

    def test_unknown_sources_duplicates_invalid_counts_and_scope_overrides_fail(self):
        for patch in ({"study_id": "unknown"}, {"domain": "rejuvenation"}, {"stage": "human_trial"},
                      {"n_independent_units": True}, {"n_independent_units": 0}, {"source_locator": ""}):
            document = copy.deepcopy(self.document)
            document["observations"][0].update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                audit_outcomes(document, self.studies)
        self.document["observations"].append(self.document["observations"][0])
        with self.assertRaises(ValueError):
            audit_outcomes(self.document, self.studies)

    def test_malformed_catalog_member_fails_before_outcome_binding(self):
        with self.assertRaisesRegex(ValueError, "Study must be an object"):
            validate_studies({"schema_version": 1, "studies": [None]})

    def test_harm_signal_and_absence_of_detected_serious_events_are_not_benefit(self):
        report = audit_outcomes(self.document, self.studies)
        roles = report["observation_ids_by_role_and_status"]
        self.assertIn("rna-assay-domain", roles["harm"]["source_reports_signal"])
        self.assertIn("cps1-original-adverse-events", roles["harm"]["source_reports_no_signal"])
        self.assertNotIn("rna-assay-domain", roles["benefit"]["source_reports_signal"])

    def test_missing_polarity_stays_unclear_and_unknown_polarity_fails(self):
        del self.document["observations"][0]["signal_role"]
        self.assertEqual(audit_outcomes(self.document, self.studies)["observations"][0]["signal_role"], "unclear")
        for value in ("safe", None, ["benefit"], {"benefit": True}):
            self.document["observations"][0]["signal_role"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                audit_outcomes(self.document, self.studies)
        self.document["observations"][0]["signal_role"] = "unclear"
        self.document["observations"][0]["domain"] = ["dna_product"]
        with self.assertRaises(ValueError):
            audit_outcomes(self.document, self.studies)

    def test_progeria_survival_retains_mouse_stage_and_disjoint_source_cohorts(self):
        report = audit_outcomes(self.document, self.studies)
        row = next(r for r in report["observations"] if r["id"] == "progeria-survival")
        self.assertEqual(row["stage"], "animal")
        self.assertEqual(row["domain"], "survival")
        self.assertEqual(row["n_independent_units"], 22)
        self.assertEqual(row["cohort_counts"], {"treated": 10, "saline": 12})
        self.assertIn("ordinary-aging", row["limits"])
        self.assertNotIn("clinical_function", report["documented_domains_by_study"][row["study_id"]])

    def test_cohort_counts_reject_missing_totals_nonintegers_and_double_counting(self):
        for patch in ({"cohort_counts": {"treated": 2}},
                      {"cohort_counts": {}}, {"cohort_counts": [1]},
                      {"cohort_counts": {"patient": True}},
                      {"cohort_counts": {"patient": 1}, "n_independent_units": None},
                      {"cohort_counts": {"treated": 1, "control": 1}}):
            document = copy.deepcopy(self.document)
            document["observations"][0].update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                audit_outcomes(document, self.studies)

    def test_necropsy_is_a_selected_denominator_and_harm_not_benefit(self):
        report = audit_outcomes(self.document, self.studies)
        row = next(r for r in report["observations"] if r["id"] == "progeria-necropsy-liver-tumors")
        self.assertEqual(row["n_independent_units"], 9)
        self.assertEqual(row["comparison_design"], "no_comparator")
        self.assertEqual(row["signal_role"], "harm")
        self.assertFalse(report["causal_effect_estimated"])
        self.assertIn(row["id"], report["observation_ids_by_role_and_status"]["harm"]["source_reports_signal"])

    def test_invalid_cli_input_leaves_no_report_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            path.write_text('{"schema_version":1,"observations":[]}', encoding="utf-8")
            output = Path(directory) / "report"
            with self.assertRaises(SystemExit):
                main(["audit-outcomes", str(path), "--studies", str(ROOT / "data/studies.json"), "--out", str(output)])
            self.assertFalse(output.exists())


class DomainRollupTests(unittest.TestCase):
    def test_rollup_matches_catalog_facts_and_sums(self):
        report = domain_rollup(ROOT / "data/outcomes.json", ROOT / "data/studies.json")
        self.assertEqual(report["schema"], "outcome-domain-rollup/1")
        self.assertEqual(report["totals"]["studies"], 23)
        self.assertEqual(report["totals"]["observations"], 54)
        self.assertEqual(len(report["domains"]), 11)
        for entry in report["domains"]:
            self.assertEqual(entry["studies"], 23)
            self.assertEqual(len(entry["coverage_by_study"]), 23)
            self.assertEqual(entry["source_outcome_recorded"] + entry["explicit_review_gap"]
                             + entry["no_catalog_row"], entry["studies"])
        adverse = next(entry for entry in report["domains"] if entry["domain"] == "adverse_events")
        self.assertEqual(adverse["source_outcome_recorded"], 7)
        self.assertEqual(adverse["no_catalog_row"], 16)

    def test_denominator_coverage_partitions_observation_ids_without_adding_unit_counts(self):
        outcomes = ROOT / "data/outcomes.json"
        studies = ROOT / "data/studies.json"
        observations = json.loads(outcomes.read_bytes())["observations"]
        for domain, expected in ((None, {"recorded": 27, "undocumented": 27}),
                                 ("adverse_events", {"recorded": 6, "undocumented": 1})):
            with self.subTest(domain=domain):
                report = domain_rollup(outcomes, studies, domain=domain)
                self.assertEqual(report["totals"]["observations_by_independent_unit_count"], expected)
                for entry in report["domains"]:
                    ids = entry["observation_ids_by_independent_unit_count"]
                    rows = [row for row in observations if row["domain"] == entry["domain"]]
                    self.assertCountEqual(ids["recorded"], [row["id"] for row in rows if row.get("n_independent_units") is not None])
                    self.assertCountEqual(ids["undocumented"], [row["id"] for row in rows if row.get("n_independent_units") is None])
                    self.assertEqual(set(ids["recorded"]) & set(ids["undocumented"]), set())
        adverse = domain_rollup(outcomes, studies, domain="adverse_events")["domains"][0]
        unknown_denominator, = adverse["observation_ids_by_independent_unit_count"]["undocumented"]
        self.assertIn(unknown_denominator, adverse["observations_by_status"]["source_reports_no_signal"])

    def test_single_domain_rollup_and_unknown_domain_rejected(self):
        report = domain_rollup(ROOT / "data/outcomes.json", ROOT / "data/studies.json",
                              domain="adverse_events")
        self.assertEqual([entry["domain"] for entry in report["domains"]], ["adverse_events"])
        entry = report["domains"][0]
        by_status = entry["observations_by_status"]
        totals = report["totals"]
        self.assertEqual(totals["studies"], 23)
        self.assertEqual(totals["observations"], 7)
        self.assertEqual(entry["studies"], 23)
        self.assertEqual(len(entry["coverage_by_study"]), 23)
        self.assertEqual(entry["source_outcome_recorded"], 7)
        self.assertEqual(entry["explicit_review_gap"], 0)
        self.assertEqual(entry["no_catalog_row"], 16)
        self.assertEqual(len(by_status["source_reports_no_signal"]), 3)
        self.assertEqual(len(by_status["source_reports_signal"]), 4)
        self.assertEqual(totals["observations"], sum(len(ids) for ids in by_status.values()))
        for status, ids in by_status.items():
            self.assertCountEqual(
                [observation_id for role in totals["observation_ids_by_role_and_status"].values()
                 for observation_id in role[status]],
                ids,
            )
        with self.assertRaises(ValueError):
            domain_rollup(ROOT / "data/outcomes.json", ROOT / "data/studies.json",
                          domain="not_a_domain")

    def test_rollup_cli_writes_report(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "rollup"
            main(["rollup-domains", str(ROOT / "data/outcomes.json"),
                  "--studies", str(ROOT / "data/studies.json"), "--out", str(output)])
            written = json.loads((output / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(written["schema"], "outcome-domain-rollup/1")
            self.assertEqual(written["totals"]["studies"], 23)


if __name__ == "__main__":
    unittest.main()
