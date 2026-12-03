"""Pure-stdlib CRISPR perturbation dry-run request pack emitter for base-editing-evidence.

AI-assisted personal hobby and learning prototype (``settlement-007``).
Reads unmodified ``data/studies.json``, ``data/outcomes.json``, and
``examples/coverage-audit/report.json`` strictly read-only to emit four
bounded, strictly ``in_silico_or_synthetic_only`` virtual-cell perturbation
dry-run request fixtures plus a SHA-256-pinned ``manifest.json`` under
``examples/settlement-007/perturbation-pack/``:

1. ``cellgemma-crispr-ko-pcsk9.json`` (``cellgemma-perturbation-request/1``, ``crispr_ko``)
2. ``cellgemma-crispr-a-hbg.json`` (``cellgemma-perturbation-request/1``, ``crispr_a``)
3. ``arc-state-st-monogenic.json`` (``arc-state-st-request/1``)
4. ``arc-stack-offtarget-context.json`` (``arc-stack-request/1``)
5. ``manifest.json`` (``baseevidence-perturbation-request-pack/1``)

All fixtures are anchored read-only to the 10 audited monogenic target symbols
in this catalog (``PCSK9``, ``HBG1``, ``HBG2``, ``COL7A1``, ``KCNJ13``,
``LMNA``, ``HPD``, ``PIK3CD``, ``TRBC1``, ``TRBC2``) and preserve the catalog's
exact independent-unit denominator accounting (``27`` recorded vs. ``27``
undocumented ``null`` out of ``54`` observations across ``23`` studies).

Epistemic & safety boundaries:
- Pure Python standard library only (Python 3.11 + 3.12 compatible).
- ``guide_design_or_protocol_provided: false``: ZERO guide RNA sequences,
  ZERO PAM/protospacer designs, ZERO wet-lab or clinical protocols.
- Strictly ``in_silico_or_synthetic_only``: transcriptional perturbation triage
  stays permanently subordinate to measured intended-only vs. allele-fraction
  editing and off-target denominators.
- Zero network calls, zero credential reads, zero ``/workspace/`` or
  ``/home/vscode/`` host paths in any emitted artifact.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from baseevidence.coverage_audit import build_coverage_audit

REPO_ID = "base-editing-evidence"
PACK_SCHEMA = "baseevidence-perturbation-request-pack/1"
EVIDENCE_TIER = "in_silico_or_synthetic_only"

DEFAULT_OUT_DIR_REL = "/".join(("examples", "settlement-007", "perturbation-pack"))
DEFAULT_STUDIES_REL = "/".join(("data", "studies.json"))
DEFAULT_OUTCOMES_REL = "/".join(("data", "outcomes.json"))
DEFAULT_PLANT_ADDENDUM_REL = "/".join(("data", "plant_addendum.json"))
DEFAULT_COVERAGE_AUDIT_REL = "/".join(("examples", "coverage-audit", "report.json"))

# Ten audited monogenic / engineered target genes anchored strictly to data/studies.json.
AUDITED_MONOGENIC_TARGET_MAP: tuple[dict[str, Any], ...] = (
    {
        "gene_symbol": "PCSK9",
        "study_ids": [
            "pcsk9-primates-2021",
            "pcsk9-macaques-2021",
            "pcsk9-vereve102-humans-2026",
            "pcsk9-yolt101-humans-2026",
        ],
        "anchor_token": "PCSK9",
        "context": "Liver LNP adenine base-editing cholesterol biomarker models and phase 1 human trials",
    },
    {
        "gene_symbol": "HBG1",
        "study_ids": ["sickle-beacon-risto-2026"],
        "anchor_token": "HBG1",
        "context": "Ex vivo CD34+ HSPC promoter base editing for fetal hemoglobin reactivation (BEACON)",
    },
    {
        "gene_symbol": "HBG2",
        "study_ids": ["sickle-beacon-risto-2026"],
        "anchor_token": "HBG2",
        "context": "Ex vivo CD34+ HSPC promoter base editing for fetal hemoglobin reactivation (BEACON)",
    },
    {
        "gene_symbol": "COL7A1",
        "study_ids": ["col7a1-rdeb-2022"],
        "anchor_token": "COL7A1",
        "context": "Patient-derived fibroblast and engineered skin-equivalent RDEB nonsense-allele correction",
    },
    {
        "gene_symbol": "KCNJ13",
        "study_ids": ["kcnj13-retina-2023"],
        "anchor_token": "KCNJ13",
        "context": "iPSC-RPE Kir7.1 rescue and localized RPE knock-in mouse LCA16 channelopathy model",
    },
    {
        "gene_symbol": "LMNA",
        "study_ids": ["progeria-mice-2021"],
        "anchor_token": "LMNA",
        "context": "Transgenic mouse Hutchinson-Gilford progeria laminopathy in vivo ABE rescue precedent",
    },
    {
        "gene_symbol": "HPD",
        "study_ids": ["abe8e-y149v-2026"],
        "anchor_token": "Hpd",
        "context": "Hereditary tyrosinemia type I mouse metabolic-bypass disruption via ABE8e-Y149V",
    },
    {
        "gene_symbol": "PIK3CD",
        "study_ids": ["car-t-pik3cd-2026"],
        "anchor_token": "PIK3CD",
        "context": "Ex vivo CAR-adapted T-cell allelic signaling reprogramming in preclinical tumor models",
    },
    {
        "gene_symbol": "TRBC1",
        "study_ids": ["car-t-pik3cd-2026"],
        "anchor_token": "TRBC",
        "context": "T-cell receptor beta constant locus co-knockout context audited in car-t-pik3cd-2026",
    },
    {
        "gene_symbol": "TRBC2",
        "study_ids": ["car-t-pik3cd-2026"],
        "anchor_token": "TRBC",
        "context": "T-cell receptor beta constant locus co-knockout context audited in car-t-pik3cd-2026",
    },
)

FIXTURE_FILENAMES: tuple[str, ...] = (
    "cellgemma-crispr-ko-pcsk9.json",
    "cellgemma-crispr-a-hbg.json",
    "arc-state-st-monogenic.json",
    "arc-stack-offtarget-context.json",
)

MANIFEST_FILENAME = "manifest.json"

_FORBIDDEN_HOST_TOKENS: tuple[str, ...] = (
    "/" + "workspace" + "/",
    "/" + "home" + "/" + "vscode" + "/",
)
# Reject any nucleotide oligomer (>= 18 consecutive A/C/G/T/U bases) to ensure zero guide RNA sequences.
_GUIDE_OLIGO_RE = re.compile(r"\b[ACGTUacgtu]{18,}\b")


def default_repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _canonical_json_bytes(obj: Any) -> bytes:
    return (
        json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode("utf-8")


def _sha256_bytes(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def _check_safe_output_path(path: Path) -> None:
    if path.is_symlink() or any(p.is_symlink() for p in path.parents):
        raise ValueError(f"refusing to write through symlink path: {path}")


def _check_safety_invariants(text: str, label: str) -> None:
    for token in _FORBIDDEN_HOST_TOKENS:
        if token in text:
            raise ValueError(f"{label} must not contain host path token {token!r}")
    if match := _GUIDE_OLIGO_RE.search(text):
        raise ValueError(
            f"{label} must not contain guide RNA or nucleotide oligomer sequences "
            f"(matched length {len(match.group(0))})"
        )


def load_audited_catalog_anchors(repo_root: Path | None = None) -> dict[str, Any]:
    """Read and cross-verify data/studies.json, data/outcomes.json, and coverage-audit denominators."""
    root = (repo_root or default_repo_root()).resolve()
    studies_path = root / DEFAULT_STUDIES_REL
    outcomes_path = root / DEFAULT_OUTCOMES_REL
    plant_path = root / DEFAULT_PLANT_ADDENDUM_REL
    cov_path = root / DEFAULT_COVERAGE_AUDIT_REL

    studies_raw = studies_path.read_bytes()
    outcomes_raw = outcomes_path.read_bytes()
    cov_raw = cov_path.read_bytes()

    studies_obj = json.loads(studies_raw.decode("utf-8"))
    outcomes_obj = json.loads(outcomes_raw.decode("utf-8"))
    committed_cov = json.loads(cov_raw.decode("utf-8"))

    live_cov = build_coverage_audit(
        outcomes_path,
        studies_path,
        plant_addendum_path=plant_path if plant_path.is_file() else None,
    )
    if live_cov != committed_cov:
        raise ValueError("examples/coverage-audit/report.json differs from live build_coverage_audit()")

    totals = live_cov["totals"]
    iu_cov = live_cov["independent_unit_coverage"]
    if totals["studies"] != 23 or totals["observations"] != 54:
        raise ValueError(
            f"unexpected catalog totals: studies={totals['studies']}, observations={totals['observations']}"
        )
    recorded_iu = iu_cov["observations_with_independent_unit_count"]
    null_iu = iu_cov["observations_with_undocumented_independent_unit_count"]
    if recorded_iu != 27 or null_iu != 27:
        raise ValueError(
            f"unexpected independent-unit denominator split: recorded={recorded_iu}, null={null_iu}"
        )

    studies_by_id = {st["id"]: st for st in studies_obj["studies"]}
    verified_targets: list[dict[str, Any]] = []
    for entry in AUDITED_MONOGENIC_TARGET_MAP:
        for sid in entry["study_ids"]:
            st = studies_by_id.get(sid)
            if st is None:
                raise ValueError(f"missing expected audited study_id {sid!r} in data/studies.json")
            blob_text = json.dumps(st, ensure_ascii=False)
            if entry["anchor_token"].lower() not in blob_text.lower():
                raise ValueError(
                    f"audited study {sid!r} missing expected target token {entry['anchor_token']!r}"
                )
        verified_targets.append(
            {
                "gene_symbol": entry["gene_symbol"],
                "study_ids": list(entry["study_ids"]),
                "context": entry["context"],
            }
        )

    return {
        "studies_pin": {
            "path": DEFAULT_STUDIES_REL,
            "bytes": len(studies_raw),
            "sha256": _sha256_bytes(studies_raw),
            "study_count": len(studies_obj["studies"]),
        },
        "outcomes_pin": {
            "path": DEFAULT_OUTCOMES_REL,
            "bytes": len(outcomes_raw),
            "sha256": _sha256_bytes(outcomes_raw),
            "observation_count": len(outcomes_obj["observations"]),
            "recorded_independent_unit_counts": recorded_iu,
            "undocumented_null_independent_unit_counts": null_iu,
        },
        "coverage_audit_pin": {
            "path": DEFAULT_COVERAGE_AUDIT_REL,
            "bytes": len(cov_raw),
            "sha256": _sha256_bytes(cov_raw),
        },
        "audited_targets": verified_targets,
    }


def build_perturbation_pack(
    repo_root: Path | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Build the four canonical CRISPR perturbation request fixtures and manifest.json."""
    root = (repo_root or default_repo_root()).resolve()
    anchors = load_audited_catalog_anchors(root)

    cellgemma_ko_pcsk9: dict[str, Any] = {
        "cell_context": {
            "cell_type": "primary_human_hepatocyte",
            "donor_or_line_id": "base-editing-evidence-pcsk9-audited-cohort-context",
            "species": "Homo sapiens",
            "tissue": "liver_hepatocyte_monogenic_context",
        },
        "decoder_dataset": "human_primary_hepatocyte_crispr_ko_decoder_placeholder",
        "dose_or_condition": (
            "Synthetic in_silico_or_synthetic_only CRISPR-KO transcriptional triage "
            "(guide_design_or_protocol_provided=false; no wet-lab protocol)"
        ),
        "genes": [
            "ALB",
            "APOB",
            "BAX",
            "CDKN1A",
            "HMGCR",
            "HNF4A",
            "LDLR",
            "LMNA",
            "MDM2",
            "MYLIP",
            "PCSK9",
            "SREBF2",
            "TP53",
        ],
        "model": "google/cellgemma-e4b",
        "negative_control_panel": [
            "non_targeting_control_hepatocyte_unperturbed_baseline",
            "neutral_safe_locus_crispr_ko_specificity_comparator",
            "measured_intended_only_vs_bulk_allele_fraction_denominator_separation_guard",
            "catalog_27_recorded_vs_27_null_independent_unit_denominator_audit_boundary",
        ],
        "notes": (
            "Strictly in_silico_or_synthetic_only CellGemma crispr_ko transcriptional triage "
            "fixture anchored read-only to audited PCSK9 studies (pcsk9-primates-2021, "
            "pcsk9-macaques-2021, pcsk9-vereve102-humans-2026, pcsk9-yolt101-humans-2026) "
            "in data/studies.json. Contains zero guide RNA sequences and no wet-lab, delivery, "
            "or clinical instructions; transcriptional predictions remain strictly subordinate "
            "to measured editing efficiency, spleen/extrahepatic biodistribution, immune "
            "re-exposure limits, and off-target assays."
        ),
        "perturbation_label": "PCSK9_crispr_ko_in_silico_transcriptional_triage",
        "perturbation_type": "crispr_ko",
        "request_id": "base-editing-cellgemma-crispr-ko-pcsk9-v1",
        "schema_version": "cellgemma-perturbation-request/1",
        "target_repo": REPO_ID,
    }

    cellgemma_a_hbg: dict[str, Any] = {
        "cell_context": {
            "cell_type": "human_cd34_hspc_erythroid_progenitor",
            "donor_or_line_id": "base-editing-evidence-beacon-hbg1-hbg2-context",
            "species": "Homo sapiens",
            "tissue": "hematopoietic_cd34_erythroid_context",
        },
        "decoder_dataset": "human_cd34_erythroid_crispr_a_decoder_placeholder",
        "dose_or_condition": (
            "Synthetic in_silico_or_synthetic_only CRISPRa promoter-activation triage "
            "(guide_design_or_protocol_provided=false; no conditioning or cell-transfer protocol)"
        ),
        "genes": [
            "BAX",
            "BCL11A",
            "CDKN1A",
            "GATA1",
            "HBA1",
            "HBA2",
            "HBB",
            "HBG1",
            "HBG2",
            "KLF1",
            "MDM2",
            "TP53",
            "ZBTB7A",
        ],
        "model": "google/cellgemma-e4b",
        "negative_control_panel": [
            "non_targeting_crispr_a_cd34_erythroid_differentiation_baseline",
            "unperturbed_adult_HBB_vs_fetal_HBG1_HBG2_expression_control",
            "sickle_beacon_risto_2026_myeloablative_conditioning_and_SAE_safety_boundary",
            "catalog_27_recorded_vs_27_null_independent_unit_denominator_audit_boundary",
        ],
        "notes": (
            "Strictly in_silico_or_synthetic_only CellGemma crispr_a transcriptional triage "
            "fixture anchored read-only to audited HBG1/HBG2 promoter study "
            "sickle-beacon-risto-2026 in data/studies.json. Contains zero guide RNA sequences "
            "and no wet-lab or clinical protocol; preserves reported interim follow-up, "
            "myeloablative conditioning, serious-adverse-event, and non-curative limits."
        ),
        "perturbation_label": "HBG1_HBG2_promoter_crispr_a_in_silico_triage",
        "perturbation_type": "crispr_a",
        "request_id": "base-editing-cellgemma-crispr-a-hbg-v1",
        "schema_version": "cellgemma-perturbation-request/1",
        "target_repo": REPO_ID,
    }

    arc_state_st_monogenic: dict[str, Any] = {
        "adata_reference": "base_editing_audited_monogenic_target_hvg_placeholder.h5ad",
        "batch_key": "donor_study_batch_id",
        "cell_context": {
            "cell_type": "primary_human_somatic_reference_panel",
            "donor_or_line_id": "base-editing-evidence-audited-10-target-panel",
            "species": "Homo sapiens",
            "tissue": "multi_lineage_monogenic_reference_panel",
        },
        "checkpoint": "arcinstitute/ST-Tahoe",
        "control_label": "non_targeting_control",
        "embed_key": "X_hvg",
        "model": "arc-state-st",
        "negative_control_panel": [
            "non_targeting_control_unperturbed_cell_set_baseline",
            "linear_PCA_and_HVG_mean_shift_baseline_on_donor_grouped_splits",
            "intended_only_cell_fraction_vs_bulk_allele_fraction_denominator_guard",
            "catalog_27_recorded_vs_27_null_independent_unit_denominator_audit_boundary",
        ],
        "notes": (
            "Strictly in_silico_or_synthetic_only Arc State ST (state tx) dry-run transition "
            "fixture covering all 10 audited target symbols in data/studies.json (PCSK9, HBG1, "
            "HBG2, COL7A1, KCNJ13, LMNA, HPD, PIK3CD, TRBC1, TRBC2). Contains zero guide RNA "
            "sequences and no wet-lab protocol; never generalizes monogenic precedents to "
            "ordinary aging. Arc Research Institute Non-Commercial License review required "
            "before downloading weights or calling endpoints."
        ),
        "num_hvgs": 2000,
        "perturbation_key": "target_perturbation_label",
        "perturbations": [
            "COL7A1_rescue_transcriptional_hypothesis",
            "HBG1_HBG2_activation_hypothesis",
            "HPD_metabolic_bypass_hypothesis",
            "KCNJ13_rpe_rescue_hypothesis",
            "LMNA_progeria_locus_hypothesis",
            "PCSK9_ko_hypothesis",
            "PIK3CD_car_t_signaling_hypothesis",
            "TRBC1_TRBC2_co_ko_hypothesis",
            "non_targeting_control",
        ],
        "request_id": "base-editing-arc-state-st-monogenic-v1",
        "schema_version": "arc-state-st-request/1",
        "target_repo": REPO_ID,
    }

    arc_stack_offtarget: dict[str, Any] = {
        "cell_context": {
            "cell_type": "primary_human_somatic_offtarget_stress_panel",
            "donor_or_line_id": "base-editing-evidence-offtarget-triage-panel",
            "species": "Homo sapiens",
            "tissue": "multi_lineage_monogenic_reference_panel",
        },
        "checkpoint": "arcinstitute/Stack-Large-Aligned",
        "context_cells_spec": {
            "cell_count": 256,
            "cell_type": "unperturbed_donor_matched_reference",
            "donor_id": "audited_monogenic_reference_donor_pool",
            "perturbation": "non_targeting_control",
            "reference_dataset": "base_editing_offtarget_context_counts_placeholder",
        },
        "gene_panel": [
            "BAX",
            "CDKN1A",
            "COL7A1",
            "DDIT3",
            "GADD45A",
            "HBG1",
            "HBG2",
            "HPD",
            "KCNJ13",
            "LMNA",
            "MDM2",
            "PCSK9",
            "PIK3CD",
            "TP53",
            "TRBC1",
            "TRBC2",
        ],
        "model": "arc-stack",
        "negative_control_panel": [
            "label_shuffled_in_context_prompt_null_test_verifying_genuine_conditioning",
            "pseudobulk_donor_level_regression_baseline_comparator",
            "cas9_independent_DNA_RNA_offtarget_assay_requirement_cbe_fidelity_2020_rna_offtargets_2019",
            "catalog_27_recorded_vs_27_null_independent_unit_denominator_audit_boundary",
        ],
        "notes": (
            "Strictly in_silico_or_synthetic_only Arc Stack tabular in-context dry-run fixture "
            "pairing all 10 audited target symbols (PCSK9, HBG1, HBG2, COL7A1, KCNJ13, LMNA, "
            "HPD, PIK3CD, TRBC1, TRBC2) with p53/DNA-damage/stress sentinels (TP53, CDKN1A, "
            "MDM2, BAX, GADD45A, DDIT3). Contains zero guide RNA sequences and never substitutes "
            "for WGS, GOTI, clonal sequencing, or transcriptome-wide RNA off-target assays. "
            "Arc Non-Commercial License review required."
        ),
        "query_cells_spec": {
            "cell_count": 128,
            "cell_type": "candidate_locus_perturbation_query_panel",
            "donor_id": "audited_monogenic_query_donor_pool",
            "perturbation": "audited_monogenic_target_offtarget_stress_query",
            "reference_dataset": "base_editing_offtarget_context_counts_placeholder",
        },
        "request_id": "base-editing-arc-stack-offtarget-context-v1",
        "schema_version": "arc-stack-request/1",
        "target_repo": REPO_ID,
    }

    fixtures: dict[str, dict[str, Any]] = {
        "cellgemma-crispr-ko-pcsk9.json": cellgemma_ko_pcsk9,
        "cellgemma-crispr-a-hbg.json": cellgemma_a_hbg,
        "arc-state-st-monogenic.json": arc_state_st_monogenic,
        "arc-stack-offtarget-context.json": arc_stack_offtarget,
    }

    fixture_pins: list[dict[str, Any]] = []
    for fname in FIXTURE_FILENAMES:
        obj = fixtures[fname]
        blob = _canonical_json_bytes(obj)
        _check_safety_invariants(blob.decode("utf-8"), fname)
        fixture_pins.append(
            {
                "bytes": len(blob),
                "evidence_tier": EVIDENCE_TIER,
                "filename": fname,
                "model": obj["model"],
                "path": f"{DEFAULT_OUT_DIR_REL}/{fname}",
                "request_id": obj["request_id"],
                "schema_version": obj["schema_version"],
                "sha256": _sha256_bytes(blob),
            }
        )

    manifest: dict[str, Any] = {
        "schema": PACK_SCHEMA,
        "scenario_id": "settlement-007",
        "repo": REPO_ID,
        "evidence_tier": EVIDENCE_TIER,
        "guide_design_or_protocol_provided": False,
        "guide_rna_sequences_included": False,
        "wet_lab_validation_required": True,
        "confirmatory_claim_allowed": False,
        "clinical_or_therapeutic_authorized": False,
        "scientific_review": "not_established_by_this_tool",
        "disclaimer": (
            "AI-assisted personal hobby and learning dry-run perturbation request pack "
            "for base-editing-evidence (settlement-007). Strictly in_silico_or_synthetic_only "
            "transcriptional triage anchored read-only to audited monogenic catalog records "
            "in data/studies.json and data/outcomes.json. guide_design_or_protocol_provided "
            "is false: zero guide RNA sequences, zero PAM/protospacer designs, and zero "
            "wet-lab or clinical instructions are provided. Transcriptional predictions never "
            "substitute for measured intended-only vs. allele-fraction editing, off-target "
            "DNA/RNA assays, or independent-unit denominators (27 recorded / 27 null)."
        ),
        "independent_unit_denominators": {
            "total_studies": anchors["studies_pin"]["study_count"],
            "total_observations": anchors["outcomes_pin"]["observation_count"],
            "recorded": anchors["outcomes_pin"]["recorded_independent_unit_counts"],
            "undocumented_null": anchors["outcomes_pin"][
                "undocumented_null_independent_unit_counts"
            ],
        },
        "source_pins": {
            "studies_json": anchors["studies_pin"],
            "outcomes_json": anchors["outcomes_pin"],
            "coverage_audit_json": anchors["coverage_audit_pin"],
        },
        "audited_monogenic_targets": anchors["audited_targets"],
        "fixtures": fixture_pins,
    }
    manifest_blob = _canonical_json_bytes(manifest)
    _check_safety_invariants(manifest_blob.decode("utf-8"), MANIFEST_FILENAME)
    return fixtures, manifest


def emit_perturbation_pack(
    *,
    repo_root: Path | None = None,
    out_dir: Path | None = None,
) -> dict[str, Any]:
    """Write all 4 fixtures and manifest.json deterministically under out_dir."""
    root = (repo_root or default_repo_root()).resolve()
    target_dir = (out_dir or (root / DEFAULT_OUT_DIR_REL)).resolve()
    _check_safe_output_path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    fixtures, manifest = build_perturbation_pack(root)
    written: dict[str, dict[str, Any]] = {}
    for fname in FIXTURE_FILENAMES:
        out_path = target_dir / fname
        _check_safe_output_path(out_path)
        blob = _canonical_json_bytes(fixtures[fname])
        out_path.write_bytes(blob)
        written[fname] = {
            "path": f"{DEFAULT_OUT_DIR_REL}/{fname}",
            "schema_version": fixtures[fname]["schema_version"],
            "bytes": len(blob),
            "sha256": _sha256_bytes(blob),
        }

    manifest_path = target_dir / MANIFEST_FILENAME
    _check_safe_output_path(manifest_path)
    manifest_blob = _canonical_json_bytes(manifest)
    manifest_path.write_bytes(manifest_blob)
    written[MANIFEST_FILENAME] = {
        "path": f"{DEFAULT_OUT_DIR_REL}/{MANIFEST_FILENAME}",
        "schema": manifest["schema"],
        "bytes": len(manifest_blob),
        "sha256": _sha256_bytes(manifest_blob),
    }
    return written


def check_perturbation_pack(
    *,
    repo_root: Path | None = None,
    out_dir: Path | None = None,
) -> dict[str, Any]:
    """Verify committed fixtures and manifest.json match deterministic rebuild byte-for-byte."""
    root = (repo_root or default_repo_root()).resolve()
    target_dir = (out_dir or (root / DEFAULT_OUT_DIR_REL)).resolve()

    fixtures, manifest = build_perturbation_pack(root)
    verified: dict[str, dict[str, Any]] = {}
    for fname in FIXTURE_FILENAMES:
        path = target_dir / fname
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"missing or symlinked fixture file: {path}")
        committed = path.read_bytes()
        expected = _canonical_json_bytes(fixtures[fname])
        if committed != expected:
            raise ValueError(
                f"DRIFT: {fname} differs from deterministic rebuild "
                f"(committed={_sha256_bytes(committed)}, expected={_sha256_bytes(expected)})"
            )
        _check_safety_invariants(committed.decode("utf-8"), fname)
        verified[fname] = {
            "path": f"{DEFAULT_OUT_DIR_REL}/{fname}",
            "schema_version": fixtures[fname]["schema_version"],
            "bytes": len(committed),
            "sha256": _sha256_bytes(committed),
        }

    manifest_path = target_dir / MANIFEST_FILENAME
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise ValueError(f"missing or symlinked manifest file: {manifest_path}")
    committed_manifest = manifest_path.read_bytes()
    expected_manifest = _canonical_json_bytes(manifest)
    if committed_manifest != expected_manifest:
        raise ValueError(
            f"DRIFT: {MANIFEST_FILENAME} differs from deterministic rebuild "
            f"(committed={_sha256_bytes(committed_manifest)}, "
            f"expected={_sha256_bytes(expected_manifest)})"
        )
    _check_safety_invariants(committed_manifest.decode("utf-8"), MANIFEST_FILENAME)
    verified[MANIFEST_FILENAME] = {
        "path": f"{DEFAULT_OUT_DIR_REL}/{MANIFEST_FILENAME}",
        "schema": manifest["schema"],
        "bytes": len(committed_manifest),
        "sha256": _sha256_bytes(committed_manifest),
    }
    return verified


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Emit or verify base-editing-evidence's strictly in_silico_or_synthetic_only "
            "CRISPR perturbation dry-run request pack (settlement-007; zero guide sequences)."
        )
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("emit", "check"):
        p = sub.add_parser(cmd)
        p.add_argument("--repo-root", type=Path, default=default_repo_root())
        p.add_argument("--out-dir", type=Path, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "emit":
            res = emit_perturbation_pack(repo_root=args.repo_root, out_dir=args.out_dir)
        else:
            res = check_perturbation_pack(repo_root=args.repo_root, out_dir=args.out_dir)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"status": "ok", "command": args.command, "files": res}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
