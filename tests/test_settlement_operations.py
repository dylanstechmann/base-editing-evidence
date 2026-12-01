import copy
import hashlib
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.settlement import REPO_NAME, ZONE_ID
from baseevidence.settlement_003 import (
    CREWED_RESEARCH_AND_FARM_SITES,
    EXCLUDED_SITES,
    build_settlement_003_contribution,
    encode_settlement_003_contribution,
)
from baseevidence.settlement_operations import (
    CONTRIBUTION_SCHEMA,
    SCENARIO_ID,
    SCENARIO_SCHEMA,
    load_scenario,
    validate_contribution,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SCENARIO_003_PATH = REPO_ROOT / "examples/settlement-003/scenario.json"
CONTRIBUTION_003_PATH = REPO_ROOT / "examples/settlement-003/operations-contribution.json"
VENDORED_VALIDATOR_PATH = REPO_ROOT / "src/baseevidence/settlement_operations.py"

S001_SCENARIO = REPO_ROOT / "examples/settlement-001/scenario.json"
S001_CONTRIBUTION = REPO_ROOT / "examples/settlement-001/contribution.json"
S002_SCENARIO = REPO_ROOT / "examples/settlement-002/scenario.json"
S002_CONTRIBUTION = REPO_ROOT / "examples/settlement-002/contribution.json"
S002_GAPS = REPO_ROOT / "examples/settlement-002/site-evidence-gaps.json"

PINNED_SCENARIO_003_SHA256 = "c5ec0463af9f6ed752ff8cb39713ca837bd8c80b98f7d0114fa46f3c4c8219c6"
PINNED_SCENARIO_003_BYTES = 11221
PINNED_VALIDATOR_SHA256 = "fb45a5010c0db2917913efa9fc7dfab8d63b81b9a0612ff7718751b9122ec402"
PINNED_VALIDATOR_BYTES = 43666
PINNED_CONTRIBUTION_003_SHA256 = "a92c6685957d15353265ea84efbd674fe28ce186133e0ede4eaa1a808ed8ca1b"
PINNED_CONTRIBUTION_003_BYTES = 9119

PINNED_UNCHANGED_PRIOR_FILES = (
    (S001_SCENARIO, 6432, "7f0afd3e4553a3ba2560fba8256aba6ba68c4c8fb0c75b495e51cb2317f73e00"),
    (S001_CONTRIBUTION, 8484, "39baae989ebdc2617e89de03667bbea865b2cdc29aa22edc8e953013c1a98031"),
    (S002_SCENARIO, 9129, "6ea84242c01b3dfdb44ce62723e6de99651c0ccab531f7f120cfd0ea1b35e9ea"),
    (S002_CONTRIBUTION, 37212, "059ea4c3df819c49b8dea0ad4937d35e80b44f1fe910693afa0e291dc87e72a9"),
    (S002_GAPS, 26906, "f96589029da8268b5194c7832ef22e56d59664493b4b89d8deb0b0adc675e225"),
)


class SettlementOperationsTests(unittest.TestCase):
    """Verify settlement-003 vendored pins, re-emit determinism, repo_root validation, and epistemic bounds."""

    def setUp(self):
        self.scenario, self.scenario_sha256 = load_scenario(SCENARIO_003_PATH)
        self.contribution = build_settlement_003_contribution(
            SCENARIO_003_PATH,
            repo_root=REPO_ROOT,
        )

    def test_vendored_scenario_and_validator_match_pinned_bytes_and_sha256(self):
        scenario_raw = SCENARIO_003_PATH.read_bytes()
        self.assertEqual(len(scenario_raw), PINNED_SCENARIO_003_BYTES)
        self.assertNotIn(b"\r", scenario_raw)
        self.assertTrue(scenario_raw.endswith(b"\n"))
        self.assertEqual(hashlib.sha256(scenario_raw).hexdigest(), PINNED_SCENARIO_003_SHA256)
        self.assertEqual(self.scenario_sha256, PINNED_SCENARIO_003_SHA256)
        self.assertEqual(self.scenario["schema"], SCENARIO_SCHEMA)
        self.assertEqual(self.scenario["scenario_id"], SCENARIO_ID)
        self.assertEqual(len(self.scenario["sites"]), 9)

        validator_raw = VENDORED_VALIDATOR_PATH.read_bytes()
        self.assertEqual(len(validator_raw), PINNED_VALIDATOR_BYTES)
        self.assertNotIn(b"\r", validator_raw)
        self.assertTrue(validator_raw.endswith(b"\n"))
        self.assertEqual(hashlib.sha256(validator_raw).hexdigest(), PINNED_VALIDATOR_SHA256)

    def test_existing_settlement_001_and_settlement_002_remain_unchanged(self):
        for path, expected_bytes, expected_sha256 in PINNED_UNCHANGED_PRIOR_FILES:
            raw = path.read_bytes()
            self.assertEqual(len(raw), expected_bytes, f"Unexpected byte length for {path}")
            self.assertEqual(
                hashlib.sha256(raw).hexdigest(),
                expected_sha256,
                f"Unexpected SHA-256 drift for {path}",
            )

    def test_reemit_byte_equality_sha256_pin_and_validate_contribution(self):
        encoded = encode_settlement_003_contribution(self.contribution)
        committed = CONTRIBUTION_003_PATH.read_bytes()
        self.assertEqual(encoded, committed)
        self.assertEqual(len(committed), PINNED_CONTRIBUTION_003_BYTES)
        self.assertEqual(hashlib.sha256(committed).hexdigest(), PINNED_CONTRIBUTION_003_SHA256)
        self.assertNotIn(b"\r", committed)
        self.assertTrue(committed.endswith(b"\n"))

        parsed = json.loads(committed.decode("utf-8"))
        canonical = json.dumps(parsed, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        self.assertEqual(committed.decode("utf-8"), canonical)

        errors = validate_contribution(
            parsed,
            self.scenario,
            self.scenario_sha256,
            repo_root=REPO_ROOT,
        )
        self.assertEqual(errors, [])

        self.assertEqual(parsed["schema"], CONTRIBUTION_SCHEMA)
        self.assertEqual(parsed["scenario_id"], SCENARIO_ID)
        self.assertEqual(parsed["scenario_sha256"], PINNED_SCENARIO_003_SHA256)
        self.assertEqual(parsed["repo"], REPO_NAME)
        self.assertEqual(parsed["zone_id"], ZONE_ID)
        self.assertEqual(parsed["capabilities"], [])

        tasks_by_id = {task["task_id"]: task for task in parsed["tasks"]}
        self.assertEqual(
            set(tasks_by_id.keys()),
            {
                "base-editing-evidence:automated-variant-offtarget-audit",
                "base-editing-evidence:crop-trait-evidence-boundary-audit",
                "base-editing-evidence:human-evidence-adjudication-signoff",
            },
        )
        for task in tasks_by_id.values():
            self.assertTrue(task["task_id"].startswith("base-editing-evidence:"))
            self.assertEqual(task["zone_id"], ZONE_ID)
            self.assertEqual(task["site_ids"], list(CREWED_RESEARCH_AND_FARM_SITES))
            for excluded in EXCLUDED_SITES:
                self.assertNotIn(excluded, task["site_ids"])
            self.assertEqual(task["required_skills"], ["data_review_evidence"])
            self.assertEqual(task["status"], "evidence_only")
            self.assertTrue((REPO_ROOT / task["source_ref"]).is_file())

        auto_task = tasks_by_id["base-editing-evidence:automated-variant-offtarget-audit"]
        self.assertEqual(auto_task["safety_class"], "S0_software_only")
        self.assertEqual(auto_task["longevity_hallmarks"], ["genomic_instability"])

        human_task = tasks_by_id["base-editing-evidence:human-evidence-adjudication-signoff"]
        self.assertEqual(human_task["safety_class"], "S3_crew_judgement_only")
        self.assertEqual(human_task["longevity_hallmarks"], ["genomic_instability"])

        crop_task = tasks_by_id["base-editing-evidence:crop-trait-evidence-boundary-audit"]
        self.assertEqual(crop_task["safety_class"], "S0_software_only")
        self.assertEqual(crop_task["longevity_hallmarks"], [])

        links = parsed["longevity_links"]
        self.assertEqual(len(links), 2)
        for link in links:
            self.assertTrue(link["link_id"].startswith("base-editing-evidence:"))
            self.assertEqual(link["approach"], "gene_editing")
            self.assertEqual(link["hallmarks"], ["genomic_instability"])
            self.assertEqual(link["evidence_level"], "literature_evidence_only")
            self.assertTrue((REPO_ROOT / link["source_ref"]).is_file())

        deps_by_repo = {dep["on_repo"]: dep["reason"] for dep in parsed["dependencies"]}
        self.assertIn("rural-florida-agriculture", deps_by_repo)
        self.assertIn("crop-trait evidence", deps_by_repo["rural-florida-agriculture"])
        self.assertIn("earth-surface-rural-florida", deps_by_repo["rural-florida-agriculture"])
        self.assertIn("agronomic_or_field_efficacy_established=false", deps_by_repo["rural-florida-agriculture"])

        gates_joined = "\n".join(parsed["gates"])
        self.assertIn("BG-001..015", gates_joined)
        self.assertIn("sustainability remains not_assessed", gates_joined)
        self.assertIn("deep-space-ship", gates_joined)
        self.assertIn("rural-florida-agriculture", gates_joined)
        self.assertIn("PMID 40275090", gates_joined)

    def test_cli_emit_settlement_003_determinism_append_only_and_symlink_guard(self):
        committed = CONTRIBUTION_003_PATH.read_bytes()

        stdout_only = io.StringIO()
        with redirect_stdout(stdout_only):
            self.assertEqual(main(["emit-settlement-003"]), 0)
        self.assertEqual(stdout_only.getvalue().encode("utf-8"), committed)

        with tempfile.TemporaryDirectory() as directory:
            out_file = Path(directory) / "operations-contribution.json"
            cli_stdout = io.StringIO()
            with redirect_stdout(cli_stdout):
                self.assertEqual(
                    main(
                        [
                            "emit-settlement-003",
                            "--scenario",
                            str(SCENARIO_003_PATH),
                            "--out",
                            str(out_file),
                        ]
                    ),
                    0,
                )
            self.assertEqual(out_file.read_bytes(), committed)
            self.assertEqual(cli_stdout.getvalue().encode("utf-8"), committed)

            # Append-only guard rejects existing output path
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                main(
                    [
                        "emit-settlement-003",
                        "--scenario",
                        str(SCENARIO_003_PATH),
                        "--out",
                        str(out_file),
                    ]
                )
            self.assertEqual(caught.exception.code, 2)

            # Symlink guard rejects symlink target
            symlink_out = Path(directory) / "link.json"
            os.symlink(Path(directory) / "target.json", symlink_out)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                main(
                    [
                        "emit-settlement-003",
                        "--scenario",
                        str(SCENARIO_003_PATH),
                        "--out",
                        str(symlink_out),
                    ]
                )
            self.assertEqual(caught.exception.code, 2)

    def test_validate_contribution_fail_closed_cases(self):
        missing_ref = copy.deepcopy(self.contribution)
        missing_ref["tasks"][0]["source_ref"] = "does/not/exist.json"
        self.assertTrue(
            validate_contribution(
                missing_ref,
                self.scenario,
                self.scenario_sha256,
                repo_root=REPO_ROOT,
            )
        )

        bad_prefix = copy.deepcopy(self.contribution)
        bad_prefix["tasks"][0]["task_id"] = "unprefixed-task"
        self.assertTrue(
            validate_contribution(
                bad_prefix,
                self.scenario,
                self.scenario_sha256,
                repo_root=REPO_ROOT,
            )
        )

        bad_hours = copy.deepcopy(self.contribution)
        bad_hours["tasks"][0]["hours_per_week"] = "-1"
        self.assertTrue(
            validate_contribution(
                bad_hours,
                self.scenario,
                self.scenario_sha256,
                repo_root=REPO_ROOT,
            )
        )

        bad_sha = copy.deepcopy(self.contribution)
        bad_sha["scenario_sha256"] = "0" * 64
        self.assertTrue(
            validate_contribution(
                bad_sha,
                self.scenario,
                self.scenario_sha256,
                repo_root=REPO_ROOT,
            )
        )


if __name__ == "__main__":
    unittest.main()
