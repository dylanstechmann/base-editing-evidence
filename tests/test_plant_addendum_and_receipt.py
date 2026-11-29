import copy
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from baseevidence.audit import validate_studies
from baseevidence.cli import main
from baseevidence.outcomes import domain_rollup
from baseevidence.plant_addendum import (
    ADDENDUM_SCHEMA,
    AUDIT_SCHEMA,
    DESK_RECEIPT_SCHEMA,
    FORBIDDEN_KEYS,
    audit_plant_addendum,
    audit_plant_addendum_document,
    build_desk_receipt,
    export_desk_receipt,
)

ROOT = Path(__file__).resolve().parents[1]
PINNED_OUTCOMES_SHA256 = "aaca627e4df181ced100fe5d3fd7e775390abbb48f182131829234ea2323729f"
PINNED_ROLLUP_SHA256 = "0373c0861d8019452e34b9c729861c8a0cf29452aaf8359279b133a2dbc26b1d"


class PlantAddendumAndDeskReceiptTests(unittest.TestCase):
    def setUp(self):
        self.addendum_path = ROOT / "data/plant_addendum.json"
        self.studies_path = ROOT / "data/studies.json"
        self.outcomes_path = ROOT / "data/outcomes.json"
        self.addendum = json.loads(self.addendum_path.read_bytes().decode("utf-8"))
        self.studies = validate_studies(json.loads(self.studies_path.read_bytes().decode("utf-8")))

    def test_committed_plant_addendum_audits_cleanly_and_binds_zong_2025_correction(self):
        report = audit_plant_addendum(self.addendum_path, self.studies_path)
        self.assertEqual(report["schema"], AUDIT_SCHEMA)
        self.assertEqual(report["addendum_schema"], ADDENDUM_SCHEMA)
        self.assertEqual(report["status"], "plant_addendum_audited_no_full_text_inferred")
        self.assertEqual(
            report["addendum_sha256"],
            hashlib.sha256(self.addendum_path.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            report["study_catalog_sha256"],
            hashlib.sha256(self.studies_path.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            report["totals"],
            {
                "catalog_plant_studies": 3,
                "addendum_entries": 3,
                "entries_with_corrections": 1,
                "linked_corrections": 1,
                "abstract_only_entries": 3,
            },
        )
        self.assertEqual(
            [row["study_id"] for row in report["entries"]],
            ["plant-cbe-2017", "plant-cbe-offtargets-2019", "rice-seedcoat-cbe-2021"],
        )
        self.assertTrue(all(row["stage"] == "plant" for row in report["entries"]))
        self.assertTrue(all(row["substitutes_for_environmental_control"] is False for row in report["entries"]))
        self.assertTrue(all(row["guide_design_or_protocol_provided"] is False for row in report["entries"]))
        self.assertEqual(len(report["correction_links"]), 1)
        corr = report["correction_links"][0]
        self.assertEqual(corr["study_id"], "plant-cbe-2017")
        self.assertEqual(corr["pmid"], "40275090")
        self.assertEqual(corr["doi"], "10.1038/s41587-025-02671-3")
        self.assertEqual(corr["correction_to_pmid"], "28244994")
        self.assertEqual(corr["status"], "linked_correction_unfetched_locally")
        self.assertFalse(report["epistemic_boundaries"]["full_text_review_performed"])
        self.assertFalse(report["epistemic_boundaries"]["correction_text_fetched_locally"])
        self.assertFalse(report["epistemic_boundaries"]["substitutes_for_environmental_control"])
        self.assertFalse(report["epistemic_boundaries"]["guide_design_or_protocol_provided"])

    def test_strict_json_parsing_rejects_duplicate_keys_and_nonfinite_numbers(self):
        raw = self.addendum_path.read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            dup = Path(directory) / "dup.json"
            dup.write_bytes(raw[:-2] + b', "status": "duplicate"}\n')
            with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
                audit_plant_addendum(dup, self.studies_path)

            nan_doc = Path(directory) / "nan.json"
            nan_doc.write_bytes(
                raw.replace(b'"regenerated_t0_plant_count": null', b'"regenerated_t0_plant_count": NaN', 1)
            )
            with self.assertRaisesRegex(ValueError, "Nonfinite JSON number"):
                audit_plant_addendum(nan_doc, self.studies_path)

    def test_mismatched_study_stage_unknown_study_and_missing_plant_entries_fail(self):
        bad_stage = copy.deepcopy(self.addendum)
        bad_stage["entries"][1]["study_id"] = "cbe-2016"
        with self.assertRaisesRegex(ValueError, "expected 'plant'"):
            audit_plant_addendum_document(
                bad_stage,
                self.studies,
                addendum_sha256="0" * 64,
                study_catalog_sha256="1" * 64,
            )

        unknown_study = copy.deepcopy(self.addendum)
        unknown_study["entries"][1]["study_id"] = "nonexistent-plant-2099"
        with self.assertRaisesRegex(ValueError, "unknown study_id"):
            audit_plant_addendum_document(
                unknown_study,
                self.studies,
                addendum_sha256="0" * 64,
                study_catalog_sha256="1" * 64,
            )

        missing_entry = copy.deepcopy(self.addendum)
        missing_entry["entries"] = missing_entry["entries"][:2]
        with self.assertRaisesRegex(ValueError, "missing catalog plant study_id"):
            audit_plant_addendum_document(
                missing_entry,
                self.studies,
                addendum_sha256="0" * 64,
                study_catalog_sha256="1" * 64,
            )

    def test_missing_or_mismatched_correction_links_and_fabricated_claims_fail(self):
        no_corrections = copy.deepcopy(self.addendum)
        no_corrections["entries"][0]["corrections"] = []
        with self.assertRaisesRegex(ValueError, "at least one linked correction"):
            audit_plant_addendum_document(
                no_corrections,
                self.studies,
                addendum_sha256="0" * 64,
                study_catalog_sha256="1" * 64,
            )

        bad_target = copy.deepcopy(self.addendum)
        bad_target["entries"][0]["corrections"][0]["correction_to_pmid"] = "99999999"
        with self.assertRaisesRegex(ValueError, "correction_to_pmid"):
            audit_plant_addendum_document(
                bad_target,
                self.studies,
                addendum_sha256="0" * 64,
                study_catalog_sha256="1" * 64,
            )

        fabricated_fulltext = copy.deepcopy(self.addendum)
        fabricated_fulltext["epistemic_boundaries"]["full_text_review_performed"] = True
        with self.assertRaisesRegex(ValueError, "boolean false"):
            audit_plant_addendum_document(
                fabricated_fulltext,
                self.studies,
                addendum_sha256="0" * 64,
                study_catalog_sha256="1" * 64,
            )

        bad_review_status = copy.deepcopy(self.addendum)
        bad_review_status["entries"][0]["local_review_status"] = "full_text_reviewed"
        with self.assertRaisesRegex(ValueError, "local_review_status"):
            audit_plant_addendum_document(
                bad_review_status,
                self.studies,
                addendum_sha256="0" * 64,
                study_catalog_sha256="1" * 64,
            )

        for key in sorted(FORBIDDEN_KEYS):
            with self.subTest(forbidden_key=key):
                tampered = copy.deepcopy(self.addendum)
                tampered["entries"][0][key] = "disallowed"
                with self.assertRaisesRegex(ValueError, "Forbidden"):
                    audit_plant_addendum_document(
                        tampered,
                        self.studies,
                        addendum_sha256="0" * 64,
                        study_catalog_sha256="1" * 64,
                    )

    def test_cli_audit_plant_addendum_is_deterministic_and_sorted_lf(self):
        first = io.StringIO()
        second = io.StringIO()
        with redirect_stdout(first):
            self.assertEqual(main(["audit-plant-addendum", "--json"]), 0)
        with redirect_stdout(second):
            self.assertEqual(
                main([
                    "audit-plant-addendum",
                    str(self.addendum_path),
                    "--studies",
                    str(self.studies_path),
                    "--json",
                ]),
                0,
            )
        payload = first.getvalue()
        self.assertEqual(payload, second.getvalue())
        self.assertTrue(payload.endswith("\n"))
        self.assertNotIn("\r", payload)
        parsed = json.loads(payload)
        self.assertEqual(json.dumps(parsed, indent=2, sort_keys=True) + "\n", payload)
        self.assertEqual(parsed["schema"], AUDIT_SCHEMA)

    def test_export_desk_receipt_is_deterministic_pins_hashes_and_boundaries(self):
        with tempfile.TemporaryDirectory() as directory:
            out_a = Path(directory) / "receipt_a.json"
            out_b = Path(directory) / "receipt_b.json"
            out_no_plant = Path(directory) / "receipt_no_plant.json"

            buf_a = io.StringIO()
            buf_b = io.StringIO()
            with redirect_stdout(buf_a):
                self.assertEqual(
                    main([
                        "export-desk-receipt",
                        "--outcomes",
                        str(self.outcomes_path),
                        "--studies",
                        str(self.studies_path),
                        "--plant-addendum",
                        str(self.addendum_path),
                        "--out",
                        str(out_a),
                    ]),
                    0,
                )
            with redirect_stdout(buf_b):
                self.assertEqual(
                    main([
                        "export-desk-receipt",
                        "--outcomes",
                        str(self.outcomes_path),
                        "--studies",
                        str(self.studies_path),
                        "--plant-addendum",
                        str(self.addendum_path),
                        "--out",
                        str(out_b),
                    ]),
                    0,
                )
            raw_a = out_a.read_bytes()
            raw_b = out_b.read_bytes()
            self.assertEqual(raw_a, raw_b)
            self.assertEqual(buf_a.getvalue().encode("utf-8"), raw_a)
            self.assertNotIn(b"\r", raw_a)

            receipt = json.loads(raw_a.decode("utf-8"))
            self.assertEqual(receipt["schema"], DESK_RECEIPT_SCHEMA)
            self.assertEqual(receipt["inputs"]["outcomes_sha256"], PINNED_OUTCOMES_SHA256)
            self.assertEqual(
                receipt["inputs"]["studies_sha256"],
                hashlib.sha256(self.studies_path.read_bytes()).hexdigest(),
            )
            self.assertEqual(
                receipt["inputs"]["plant_addendum_sha256"],
                hashlib.sha256(self.addendum_path.read_bytes()).hexdigest(),
            )
            self.assertEqual(receipt["rollup_pin"]["domain_rollup_sha256"], PINNED_ROLLUP_SHA256)
            self.assertEqual(receipt["summary"]["studies"], 23)
            self.assertEqual(receipt["summary"]["populated_stage_count"], 6)
            self.assertEqual(receipt["summary"]["counts_by_stage"]["plant"], 3)
            self.assertEqual(receipt["summary"]["observations"], 54)
            self.assertEqual(receipt["summary"]["observations_with_independent_unit_count"], 27)
            self.assertEqual(receipt["summary"]["observations_with_undocumented_independent_unit_count"], 27)
            self.assertEqual(receipt["summary"]["plant_correction_link_count"], 1)
            self.assertEqual(
                receipt["receipt_verification"]["totals"],
                {"receipts": 20, "verified": 20, "failed": 0},
            )
            self.assertEqual(
                receipt["epistemic_boundaries"],
                {
                    "personal_genome_accepted": False,
                    "guide_design_provided": False,
                    "clinical_or_agronomic_efficacy_established": False,
                    "human_benefit_or_rejuvenation_assessed": False,
                    "scientific_review": "not_established_by_this_tool",
                },
            )

            # Without optional plant addendum, plant_addendum stays null and link count is 0.
            export_desk_receipt(self.outcomes_path, self.studies_path, out_no_plant)
            no_plant = json.loads(out_no_plant.read_bytes().decode("utf-8"))
            self.assertNotIn("plant_addendum_sha256", no_plant["inputs"])
            self.assertIsNone(no_plant["plant_addendum"])
            self.assertEqual(no_plant["summary"]["plant_correction_link_count"], 0)

            # Existing destination path must fail closed without overwriting.
            stderr = io.StringIO()
            with redirect_stderr(stderr), self.assertRaises(SystemExit) as raised:
                main([
                    "export-desk-receipt",
                    "--outcomes",
                    str(self.outcomes_path),
                    "--studies",
                    str(self.studies_path),
                    "--out",
                    str(out_a),
                ])
            self.assertEqual(raised.exception.code, 2)
            self.assertEqual(out_a.read_bytes(), raw_a)

    def test_build_desk_receipt_fails_when_a_provenance_receipt_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            bad_receipt = Path(directory) / "bad_receipt.json"
            bad_receipt.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "verification failed"):
                build_desk_receipt(
                    self.outcomes_path,
                    self.studies_path,
                    receipt_paths=[bad_receipt],
                )

    def test_pinned_outcomes_sha256_and_rollup_domains_bytes_remain_unchanged(self):
        actual_outcomes_sha = hashlib.sha256(self.outcomes_path.read_bytes()).hexdigest()
        self.assertEqual(actual_outcomes_sha, PINNED_OUTCOMES_SHA256)

        rollup = domain_rollup(self.outcomes_path, self.studies_path)
        encoded = (json.dumps(rollup, indent=2, allow_nan=False) + "\n").encode("utf-8")
        self.assertEqual(hashlib.sha256(encoded).hexdigest(), PINNED_ROLLUP_SHA256)

        with tempfile.TemporaryDirectory() as directory:
            out_dir = Path(directory) / "rollup"
            with redirect_stdout(io.StringIO()):
                exit_code = main([
                    "rollup-domains",
                    str(self.outcomes_path),
                    "--studies",
                    str(self.studies_path),
                    "--out",
                    str(out_dir),
                ])
            self.assertEqual(exit_code, 0)
            written = (out_dir / "report.json").read_bytes()
            self.assertEqual(written, encoded)
            self.assertEqual(hashlib.sha256(written).hexdigest(), PINNED_ROLLUP_SHA256)


if __name__ == "__main__":
    unittest.main()
