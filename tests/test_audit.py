import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from baseevidence.audit import (
    coverage,
    load,
    parse_json,
    study_report,
    substitution,
    validate_studies,
)
from baseevidence.cli import main

ROOT = Path(__file__).resolve().parents[1]


class AuditChecks(unittest.TestCase):
    def setUp(self):
        self.counts = json.loads((ROOT / "examples/coverage.json").read_text())

    def test_strand_complements_have_same_class_without_targetability_claim(self):
        for a, b in [("AG", "TC"), ("CT", "GA")]:
            self.assertEqual(substitution(*a, coordinate_system="reference_forward_strand"), substitution(*b, coordinate_system="reference_forward_strand"))
        self.assertEqual(substitution("A", "T", coordinate_system="reference_forward_strand"), "outside_classical_ABE_CBE_conversion_classes")

    def test_ambiguous_bases_and_unstated_strand_fail(self):
        for ref, alt, strand in [("N","A","reference_forward_strand"), ("AA","G","reference_forward_strand"), ("A","G","transcript"), ("a","g","reference_forward_strand")]:
            with self.assertRaises(ValueError):
                substitution(ref, alt, coordinate_system=strand)

    def test_whole_population_fraction_is_not_conditional_edit_fraction(self):
        result = coverage(self.counts)
        self.assertEqual(result["whole_population_fractions"]["intended_only_cells"], .25)
        self.assertEqual(result["conditional_fractions"]["intended_edited_cells_given_reached_cells"], .6)
        self.assertFalse(result["functional_rescue_inferred"])

    def test_unknown_is_not_zero_and_zero_denominator_is_not_a_rate(self):
        self.counts.update(reached_cells=0, intended_edited_cells=0, intended_only_cells=0)
        self.assertEqual(coverage(self.counts)["whole_population_fractions"]["intended_only_cells"], 0)
        self.assertIsNone(coverage(self.counts)["conditional_fractions"]["intended_only_cells_given_intended_edited_cells"])
        self.counts.update(reached_cells=None, intended_edited_cells=None, intended_only_cells=None)
        self.assertIsNone(coverage(self.counts)["whole_population_fractions"]["intended_only_cells"])

    def test_reads_non_nested_counts_and_boolean_counts_are_rejected(self):
        for patch in [{"count_unit":"reads"}, {"target_cells":True}, {"intended_only_cells":301}, {"reached_cells":None}]:
            record = {**self.counts, **patch}
            with self.assertRaises(ValueError):
                coverage(record)

    def test_curated_sources_have_scopes_and_no_inherited_human_validation(self):
        report = study_report(ROOT / "data/studies.json")
        self.assertEqual(len(report["studies"]), 23)
        self.assertEqual(report["counts_by_stage"]["human_cells"], 7)
        self.assertEqual(report["counts_by_stage"]["animal"], 7)
        self.assertEqual(report["counts_by_stage"]["human_case"], 1)
        self.assertEqual(report["counts_by_stage"]["plant"], 3)
        self.assertEqual(report["counts_by_stage"]["human_cohort"], 2)
        self.assertEqual(report["counts_by_stage"]["human_trial"], 3)
        by_id = {study["id"]: study for study in report["studies"]}
        self.assertEqual(by_id["kcnj13-retina-2023"]["stage"], "animal")
        self.assertEqual(by_id["col7a1-rdeb-2022"]["stage"], "human_cells")
        self.assertEqual(by_id["plant-cbe-2017"]["stage"], "plant")
        self.assertEqual(by_id["plant-cbe-offtargets-2019"]["stage"], "plant")
        self.assertEqual(by_id["cancer-be-screens-2026"]["stage"], "animal")
        self.assertEqual(by_id["car-t-pik3cd-2026"]["stage"], "animal")
        self.assertEqual(by_id["clonal-hematopoiesis-2014"]["stage"], "human_cohort")
        self.assertEqual(by_id["stemcell-mutation-accumulation-2016"]["stage"], "human_cohort")
        self.assertEqual(by_id["tyr-ipsc-correction-2025"]["stage"], "human_cells")
        self.assertEqual(by_id["rice-seedcoat-cbe-2021"]["stage"], "plant")
        self.assertEqual(by_id["pcsk9-primates-2021"]["stage"], "animal")
        self.assertEqual(by_id["pcsk9-macaques-2021"]["stage"], "animal")
        self.assertEqual(by_id["pcsk9-vereve102-humans-2026"]["stage"], "human_trial")
        self.assertEqual(by_id["pcsk9-yolt101-humans-2026"]["stage"], "human_trial")
        self.assertEqual(by_id["sickle-beacon-risto-2026"]["stage"], "human_trial")
        studies = copy.deepcopy(report["studies"])
        studies[0]["functional_scope"] = ""
        with self.assertRaises(ValueError):
            validate_studies({"schema_version":1,"studies":studies})

    def test_duplicate_json_keys_fail_before_hash_can_qualify_data(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "input.json"
            file.write_text('{"target_cells":100,"target_cells":10}')
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                load(file)

    def test_nested_duplicate_json_keys_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key: key"):
            parse_json(b'{"outer":{"key":1,"key":2}}')

    def test_nonfinite_numbers_are_rejected_in_nested_metadata(self):
        for token in (b"NaN", b"Infinity", b"-Infinity", b"1e999", b"-1e999"):
            with self.subTest(token=token):
                with self.assertRaisesRegex(ValueError, "Nonfinite JSON number"):
                    parse_json(b'{"fixture":{"value":' + token + b'}}')

    def test_nonfinite_metadata_fails_before_audit_creates_output(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            output = Path(directory) / "output"
            source.write_text(
                json.dumps({**self.counts, "optional_metadata": float("nan")}),
                encoding="utf-8",
            )

            with self.assertRaises(SystemExit) as caught:
                main(["audit-count-coverage", str(source), "--out", str(output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertFalse(output.exists())

    def test_bom_and_bytearray_json_input_are_accepted(self):
        raw = bytearray(b"\xef\xbb\xbf" + b'{"outer":{"value":1}}')
        self.assertEqual(parse_json(raw), {"outer": {"value": 1}})
        self.assertEqual(parse_json(bytes(raw)), {"outer": {"value": 1}})

    def test_nonbytes_json_input_has_exact_error(self):
        for raw in ("{}", None, 1, memoryview(b"{}")):
            with self.subTest(type=type(raw).__name__):
                with self.assertRaises(ValueError) as caught:
                    parse_json(raw)
                self.assertEqual(str(caught.exception), "JSON input must be bytes")

    def test_load_hashes_exact_bom_bytes(self):
        raw = b"\xef\xbb\xbf" + b'{"target_cells":100}'
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "input.json"
            file.write_bytes(raw)
            document, digest = load(file)
            self.assertEqual(document, {"target_cells": 100})
            self.assertEqual(digest, hashlib.sha256(raw).hexdigest())

    def test_legacy_coverage_command_matches_named_count_audit(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as directory:
            old_out = Path(directory) / "old"
            new_out = Path(directory) / "new"
            source = str(ROOT / "examples/coverage.json")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["audit-coverage", source, "--out", str(old_out)]), 0)
                self.assertEqual(main(["audit-count-coverage", source, "--out", str(new_out)]), 0)
            self.assertEqual((old_out / "report.json").read_bytes(), (new_out / "report.json").read_bytes())
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    main(["audit-coverage", source, "--outcomes", "other.json", "--out", str(Path(directory) / "bad")])
            self.assertFalse((Path(directory) / "bad").exists())

    def test_existing_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "output"
            out.mkdir()
            (out / "sentinel").write_text("saved")
            with self.assertRaises(SystemExit):
                main(["audit-count-coverage",str(ROOT / "examples/coverage.json"),"--out",str(out)])
            self.assertEqual((out / "sentinel").read_text(), "saved")


if __name__ == "__main__":
    unittest.main()
