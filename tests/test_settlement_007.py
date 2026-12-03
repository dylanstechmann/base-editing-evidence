"""Tests for settlement-007 audited-target CRISPR perturbation request pack and contribution v5.

Pure Python standard library unittest suite (Python 3.11 + 3.12 compatible).
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from baseevidence import cli
from baseevidence import perturbation_request_pack as pack
from baseevidence import settlement_007 as s07
from baseevidence import settlement_007_contract as contract

REPO_ROOT = Path(__file__).resolve().parents[1]
SCENARIO_PATH = REPO_ROOT / "examples" / "settlement-007" / "scenario.json"
CONTRIBUTION_PATH = REPO_ROOT / "examples" / "settlement-007" / "operations-contribution.json"
PACK_DIR = REPO_ROOT / "examples" / "settlement-007" / "perturbation-pack"
CONTRACT_PATH = REPO_ROOT / "src" / "baseevidence" / "settlement_007_contract.py"
DOCS_PATH = REPO_ROOT / "docs" / "settlement-007.md"

EXPECTED_SCENARIO_BYTES = 16908
EXPECTED_SCENARIO_SHA256 = "c116fd948ed6bd31aa4b4f4145330ab20ae06b77cb656273a021050c145ab475"
EXPECTED_CONTRACT_BYTES = 107744
EXPECTED_CONTRACT_SHA256 = "90c3245a41067833281c309ffb885be0e30c7be7a5256885f92b5f444c2f511e"
EXPECTED_CONTRIBUTION_BYTES = 19313
EXPECTED_CONTRIBUTION_SHA256 = "7c42baad3dc818a1468fd42a70583aa74b520b86d2708efa13911927ce9b7d6d"
EXPECTED_MANIFEST_SHA256 = "c33eca5218f2084ce2a5b9c3799721b506ae058fffaf584e567b02a68202d9ff"

EXPECTED_TARGETS = [
    "PCSK9",
    "HBG1",
    "HBG2",
    "COL7A1",
    "KCNJ13",
    "LMNA",
    "HPD",
    "PIK3CD",
    "TRBC1",
    "TRBC2",
]

HOST_TOKENS = ("/" + "workspace" + "/", "/" + "home" + "/" + "vscode" + "/")


class PerturbationRequestPackTests(unittest.TestCase):
    """Verify audited-target dry-run perturbation pack, manifest pins, and safety guards."""

    def test_audited_targets_denominators_and_byte_exact_pack(self) -> None:
        anchors = pack.load_audited_catalog_anchors(REPO_ROOT)
        self.assertEqual([t["gene_symbol"] for t in anchors["audited_targets"]], EXPECTED_TARGETS)
        self.assertEqual(anchors["studies_pin"]["study_count"], 23)
        self.assertEqual(anchors["outcomes_pin"]["observation_count"], 54)
        self.assertEqual(anchors["outcomes_pin"]["recorded_independent_unit_counts"], 27)
        self.assertEqual(anchors["outcomes_pin"]["undocumented_null_independent_unit_counts"], 27)

        verified = pack.check_perturbation_pack(repo_root=REPO_ROOT)
        self.assertEqual(len(verified), 5)
        self.assertEqual(verified["manifest.json"]["sha256"], EXPECTED_MANIFEST_SHA256)

        manifest = json.loads((PACK_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema"], "baseevidence-perturbation-request-pack/1")
        self.assertEqual(manifest["evidence_tier"], "in_silico_or_synthetic_only")
        self.assertIs(manifest["guide_design_or_protocol_provided"], False)
        self.assertIs(manifest["guide_rna_sequences_included"], False)
        self.assertIs(manifest["wet_lab_validation_required"], True)
        self.assertIs(manifest["confirmatory_claim_allowed"], False)
        self.assertIs(manifest["clinical_or_therapeutic_authorized"], False)
        self.assertEqual(
            manifest["independent_unit_denominators"],
            {
                "total_studies": 23,
                "total_observations": 54,
                "recorded": 27,
                "undocumented_null": 27,
            },
        )

        # Verify source SHA-256 pins match unmodified data/studies.json and data/outcomes.json
        for key, rel in (
            ("studies_json", "data/studies.json"),
            ("outcomes_json", "data/outcomes.json"),
            ("coverage_audit_json", "examples/coverage-audit/report.json"),
        ):
            raw = (REPO_ROOT / rel).read_bytes()
            pin = manifest["source_pins"][key]
            self.assertEqual(pin["path"], rel)
            self.assertEqual(pin["bytes"], len(raw))
            self.assertEqual(pin["sha256"], hashlib.sha256(raw).hexdigest())

        # Verify fixture schemas, perturbation types, and zero host paths or guide sequences
        expected_fixtures = {
            "cellgemma-crispr-ko-pcsk9.json": ("cellgemma-perturbation-request/1", "crispr_ko"),
            "cellgemma-crispr-a-hbg.json": ("cellgemma-perturbation-request/1", "crispr_a"),
            "arc-state-st-monogenic.json": ("arc-state-st-request/1", None),
            "arc-stack-offtarget-context.json": ("arc-stack-request/1", None),
        }
        for fname, (schema_ver, ptype) in expected_fixtures.items():
            raw_text = (PACK_DIR / fname).read_text(encoding="utf-8")
            obj = json.loads(raw_text)
            self.assertEqual(obj["schema_version"], schema_ver)
            self.assertEqual(obj["target_repo"], "base-editing-evidence")
            if ptype is not None:
                self.assertEqual(obj["perturbation_type"], ptype)
            for token in HOST_TOKENS:
                self.assertNotIn(token, raw_text)
            pack._check_safety_invariants(raw_text, fname)

        # All 10 targets appear in arc-stack gene_panel
        arc_stack = json.loads((PACK_DIR / "arc-stack-offtarget-context.json").read_text(encoding="utf-8"))
        for target in EXPECTED_TARGETS:
            self.assertIn(target, arc_stack["gene_panel"])

    def test_safety_guard_rejects_guide_rna_oligo_and_host_paths(self) -> None:
        with self.assertRaises(ValueError):
            pack._check_safety_invariants("spacer ACGTACGTACGTACGTACGT", "test")
        with self.assertRaises(ValueError):
            pack._check_safety_invariants("path " + HOST_TOKENS[0] + "repo", "test")
        with self.assertRaises(ValueError):
            pack._check_safety_invariants("path " + HOST_TOKENS[1] + "bin", "test")

    def test_emit_roundtrip_into_tempdir_and_cli_wiring(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir) / "pack"
            pack.emit_perturbation_pack(repo_root=REPO_ROOT, out_dir=out_dir)
            checked = pack.check_perturbation_pack(repo_root=REPO_ROOT, out_dir=out_dir)
            self.assertEqual(checked["manifest.json"]["sha256"], EXPECTED_MANIFEST_SHA256)

            out_dir_cli = Path(tmpdir) / "pack-cli"
            self.assertEqual(
                cli.main(["perturbation-request-pack", "emit", "--out-dir", str(out_dir_cli)]),
                0,
            )
            self.assertEqual(
                cli.main(["perturbation-request-pack", "check", "--out-dir", str(out_dir_cli)]),
                0,
            )


class Settlement007ContributionTests(unittest.TestCase):
    """Verify vendored pins, contribution v5, genomic_instability scope, and virtual_cell_tool_hooks."""

    def test_vendored_pins_byte_identical(self) -> None:
        c_raw = CONTRACT_PATH.read_bytes()
        s_raw = SCENARIO_PATH.read_bytes()
        self.assertEqual(len(c_raw), EXPECTED_CONTRACT_BYTES)
        self.assertEqual(hashlib.sha256(c_raw).hexdigest(), EXPECTED_CONTRACT_SHA256)
        self.assertEqual(len(s_raw), EXPECTED_SCENARIO_BYTES)
        self.assertEqual(hashlib.sha256(s_raw).hexdigest(), EXPECTED_SCENARIO_SHA256)

    def test_contribution_v5_determinism_links_hooks_and_boundaries(self) -> None:
        scenario, scenario_sha = contract.load_scenario(SCENARIO_PATH)
        committed_obj, committed_bytes = contract.load_strict_json(CONTRIBUTION_PATH)
        self.assertEqual(len(committed_bytes), EXPECTED_CONTRIBUTION_BYTES)
        self.assertEqual(
            hashlib.sha256(committed_bytes).hexdigest(), EXPECTED_CONTRIBUTION_SHA256
        )

        rebuilt = s07.build_settlement_007_contribution(SCENARIO_PATH, repo_root=REPO_ROOT)
        self.assertEqual(s07.encode_settlement_007_contribution(rebuilt), committed_bytes)
        self.assertEqual(
            contract.validate_contribution(
                committed_obj, scenario, scenario_sha, repo_root=REPO_ROOT, raise_on_error=False
            ),
            [],
        )

        self.assertEqual(committed_obj["schema"], "operations-contribution/5")
        self.assertEqual(committed_obj["scenario_id"], "settlement-007")
        self.assertEqual(committed_obj["repo"], "base-editing-evidence")
        self.assertEqual(committed_obj["zone_id"], "gene-editing-evidence")
        self.assertEqual(committed_obj["capabilities"], [])

        # Strictly genomic_instability only, 2 pending empirical links, 0 E4
        links = committed_obj["longevity_links"]
        self.assertEqual(len(links), 2)
        depths = {lnk["link_id"]: lnk["evidence_depth"] for lnk in links}
        self.assertEqual(
            depths,
            {
                "base-editing-evidence:somatic-mutation-aging-scope-boundary": "E1_in_vitro_or_correlative",
                "base-editing-evidence:variant-correction-offtarget-audit": "E3_in_vivo_model",
            },
        )
        for lnk in links:
            self.assertEqual(lnk["hallmarks"], ["genomic_instability"])
            self.assertEqual(lnk["owner_review_status"], "pending")
            self.assertNotEqual(lnk["evidence_depth"], "E4_human_or_lifespan")

        # 4 virtual_cell_tool_hooks covering cellgemma, arc-state-st, arc-stack
        hooks = committed_obj["virtual_cell_tool_hooks"]
        self.assertEqual(len(hooks), 4)
        self.assertEqual(
            sorted({h["model_family"] for h in hooks}),
            ["arc-stack", "arc-state-st", "cellgemma"],
        )
        for hook in hooks:
            self.assertEqual(hook["adapter_status"], "offline_dry_run_fixture")
            self.assertEqual(hook["evidence_depth_cap"], "in_silico_or_synthetic_only")
            self.assertIs(hook["wet_lab_validation_required"], True)
            self.assertIs(hook["clinical_or_therapeutic_authorized"], False)
            self.assertTrue((REPO_ROOT / hook["source_ref"]).is_file())

        # Zero host paths in contribution and docs/settlement-007.md
        contrib_text = committed_bytes.decode("utf-8")
        docs_text = DOCS_PATH.read_text(encoding="utf-8")
        for token in HOST_TOKENS:
            self.assertNotIn(token, contrib_text)
            self.assertNotIn(token, docs_text)

    def test_contract_rejects_hook_elevation_and_clinical_authorization(self) -> None:
        scenario, scenario_sha = contract.load_scenario(SCENARIO_PATH)
        base_obj, _ = contract.load_strict_json(CONTRIBUTION_PATH)

        bad_cap = copy.deepcopy(base_obj)
        bad_cap["virtual_cell_tool_hooks"][0]["evidence_depth_cap"] = "E3_in_vivo_model"
        errs = contract.validate_contribution(
            bad_cap, scenario, scenario_sha, repo_root=REPO_ROOT, raise_on_error=False
        )
        self.assertTrue(any("evidence_depth_cap" in e for e in errs), errs)

        bad_clin = copy.deepcopy(base_obj)
        bad_clin["virtual_cell_tool_hooks"][0]["clinical_or_therapeutic_authorized"] = True
        errs = contract.validate_contribution(
            bad_clin, scenario, scenario_sha, repo_root=REPO_ROOT, raise_on_error=False
        )
        self.assertTrue(any("clinical_or_therapeutic_authorized" in e for e in errs), errs)

    def test_cli_subprocesses_pass(self) -> None:
        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO_ROOT / "src")
        for mod, subcmd in (
            ("baseevidence.settlement_007", "check"),
            ("baseevidence.perturbation_request_pack", "check"),
        ):
            proc = subprocess.run(
                [sys.executable, "-B", "-m", mod, subcmd],
                cwd=REPO_ROOT,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

        with tempfile.TemporaryDirectory() as tmpdir:
            out_json = Path(tmpdir) / "contribution.json"
            self.assertEqual(
                cli.main(["emit-settlement-007", "--out", str(out_json)]),
                0,
            )
            self.assertEqual(out_json.read_bytes(), CONTRIBUTION_PATH.read_bytes())


if __name__ == "__main__":
    unittest.main()
