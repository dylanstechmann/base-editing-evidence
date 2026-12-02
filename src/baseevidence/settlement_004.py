"""Synthetic settlement-004 Operations & Longevity contribution emitter for base-editing-evidence.

AI-assisted personal hobby and learning module. Emits the canonical
``operations-contribution/2`` JSON artifact for ``base-editing-evidence`` in the
``gene-editing-evidence`` zone using the vendored byte-exact
``baseevidence.settlement_004_contract`` contract and validator.

Literature and evidence auditing ONLY: all weekly task hours are synthetic and
illustrative, ``capabilities`` stays empty (``[]``), ``BG-001..015`` remain
UNRESOLVED, ``sustainability`` remains ``not_assessed``, ``physical_flight_ready``
remains ``false``, and ``habitability_assessed`` remains ``false``.
``deep-space-ship`` enters comparative transit bookkeeping (``comparative_transit_ledger``)
for the automated variant/off-target audit and human evidence adjudication tasks
only, while ``crop-trait-evidence-boundary-audit`` stays scoped to the 7
terrestrial and habitat farm sites. No wet-lab DNA-editing protocol, guide
design, dosing instruction, therapeutic, clinical, or agronomic field-release
claim is made.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from baseevidence.settlement import REPO_NAME, ZONE_ID, _check_safe_output_path
from baseevidence.settlement_004_contract import (
    CONTRIBUTION_SCHEMA,
    OperationsError,
    canonical_json_bytes,
    canonicalize_contribution,
    load_scenario,
    validate_contribution,
)

DEFAULT_SCENARIO_004_RELPATH = "examples/settlement-004/scenario.json"
DEFAULT_CONTRIBUTION_004_RELPATH = "examples/settlement-004/operations-contribution.json"
DEFAULT_GENERATED_BY_004 = (
    "PYTHONPATH=src python3 -B -m baseevidence.cli emit-settlement-004 "
    "--scenario examples/settlement-004/scenario.json "
    "--out examples/settlement-004/operations-contribution.json"
)

TERRESTRIAL_AND_HABITAT_FARM_SITES: tuple[str, ...] = (
    "earth-subsurface",
    "earth-surface-rural-florida",
    "earth-underwater",
    "mars-subsurface",
    "moon-subsurface",
    "orbital-station",
    "sky-island",
)
EVIDENCE_REVIEW_SITES: tuple[str, ...] = (
    "deep-space-ship",
    "earth-subsurface",
    "earth-surface-rural-florida",
    "earth-underwater",
    "mars-subsurface",
    "moon-subsurface",
    "orbital-station",
    "sky-island",
)
EXCLUDED_SITES: tuple[str, ...] = (
    "satellite-platform",
)

DISCLAIMER_004 = (
    "AI-assisted personal hobby and learning operations and longevity contribution "
    "for base-editing-evidence (settlement-004, zone gene-editing-evidence). "
    "Literature and evidence auditing ONLY: all weekly task hours are synthetic "
    "and illustrative, capabilities stays empty ([]), longevity links remain "
    "literature_evidence_only with explicit evidence_depth grades, BG-001..015 "
    "remain UNRESOLVED, sustainability remains not_assessed, physical_flight_ready "
    "remains false, and habitability_assessed remains false. deep-space-ship is "
    "included only as comparative_transit_ledger evidence-review bookkeeping "
    "(bounded by habitat-resource-sandbox/examples/spaceship-concept-boundary.json) "
    "and excluded from crop-trait boundary audits. No owner laboratory work or "
    "personal source verification is implied, and no wet-lab DNA-editing protocol, "
    "guide design, therapeutic, clinical, or agronomic release claim is made."
)

LONGEVITY_NOTE_004 = (
    "Literature-evidence-only audit of genomic_instability under the "
    "López-Otín et al. (2023) hallmarks framework with structured evidence_depth "
    "grading: base-editing-evidence assigns E3_in_vivo_model to its audited "
    "published monogenic in-vivo/human-precedent precision and off-target evidence "
    "records (without generalizing monogenic rescue to ordinary aging) and "
    "E1_in_vitro_or_correlative to its somatic-mutation aging scope boundary "
    "(separating observational human somatic-mutation cohorts and cell-level "
    "conversion directions from aging-reversal claims). Terrestrial plant "
    "crop-trait records stay strictly separate from human aging. No guide design, "
    "wet-lab DNA-editing protocol, therapeutic, clinical, or agronomic release "
    "claim is made."
)


def default_repo_root() -> Path:
    """Return the repository root directory containing src/ and examples/."""
    return Path(__file__).resolve().parents[2]


def encode_settlement_004_contribution(contribution: dict[str, Any]) -> bytes:
    """Encode an operations-contribution/2 object to canonical UTF-8 LF JSON bytes."""
    return canonical_json_bytes(contribution)


def build_settlement_004_contribution(
    scenario_path: str | Path,
    *,
    repo_root: str | Path | None = None,
    generated_by: str = DEFAULT_GENERATED_BY_004,
) -> dict[str, Any]:
    """Build and strictly validate base-editing-evidence's operations-contribution/2 object."""
    scenario_file = Path(scenario_path)
    scenario, scenario_sha256 = load_scenario(scenario_file)
    resolved_root = Path(repo_root) if repo_root is not None else default_repo_root()

    declared_sites = {site["site_id"] for site in scenario["sites"]}
    missing_sites = sorted(set(EVIDENCE_REVIEW_SITES) - declared_sites)
    if missing_sites:
        raise OperationsError(
            "settlement-004 scenario missing expected evidence-review sites: "
            + ", ".join(missing_sites)
        )

    evidence_sites = list(EVIDENCE_REVIEW_SITES)
    farm_sites = list(TERRESTRIAL_AND_HABITAT_FARM_SITES)

    tasks: list[dict[str, Any]] = [
        {
            "task_id": f"{REPO_NAME}:automated-variant-offtarget-audit",
            "title": "Automated variant-batch, receipt, and off-target evidence audit",
            "zone_id": ZONE_ID,
            "site_ids": evidence_sites,
            "required_skills": ["data_review_evidence"],
            "safety_class": "S0_software_only",
            "hours_per_week": "2",
            "status": "evidence_only",
            "source_ref": "src/baseevidence/variants.py",
            "longevity_hallmarks": ["genomic_instability"],
        },
        {
            "task_id": f"{REPO_NAME}:crop-trait-evidence-boundary-audit",
            "title": "Automated crop-trait evidence rollup and plant-addendum denominator-gap check",
            "zone_id": ZONE_ID,
            "site_ids": farm_sites,
            "required_skills": ["data_review_evidence"],
            "safety_class": "S0_software_only",
            "hours_per_week": "1",
            "status": "evidence_only",
            "source_ref": "examples/plant-agriculture-rollup/report.json",
            "longevity_hallmarks": [],
        },
        {
            "task_id": f"{REPO_NAME}:human-evidence-adjudication-signoff",
            "title": "Human evidence adjudication, denominator review, and boundary sign-off",
            "zone_id": ZONE_ID,
            "site_ids": evidence_sites,
            "required_skills": ["data_review_evidence"],
            "safety_class": "S3_crew_judgement_only",
            "hours_per_week": "1.5",
            "status": "evidence_only",
            "source_ref": "examples/coverage-audit/report.json",
            "longevity_hallmarks": ["genomic_instability"],
        },
    ]

    longevity_links: list[dict[str, Any]] = [
        {
            "link_id": f"{REPO_NAME}:somatic-mutation-aging-scope-boundary",
            "hallmarks": ["genomic_instability"],
            "approach": "gene_editing",
            "evidence_level": "literature_evidence_only",
            "evidence_depth": "E1_in_vitro_or_correlative",
            "description": (
                "Somatic mutation burden literature boundary separating observational "
                "human cohorts quantifying distributed age-acquired somatic mutation "
                "accumulation (clonal hematopoiesis and adult stem-cell mutation "
                "accumulation) and in-silico/cell-level conversion directions from "
                "monogenic disease-rescue precedents (progeria mouse laminopathy, "
                "CPS1, RDEB, KCNJ13, VERVE-102, YOLT-101, BEACON). Explicitly "
                "rejects extrapolation from monogenic rescue to ordinary-aging "
                "reversal; no guide design, wet-lab DNA-editing protocol, "
                "therapeutic, or clinical readiness claim."
            ),
            "source_ref": "CORRECTION_SCOPE.md",
        },
        {
            "link_id": f"{REPO_NAME}:variant-correction-offtarget-audit",
            "hallmarks": ["genomic_instability"],
            "approach": "gene_editing",
            "evidence_level": "literature_evidence_only",
            "evidence_depth": "E3_in_vivo_model",
            "description": (
                "Literature-based auditing of published monogenic in-vivo and "
                "human-precedent evidence records (progeria mouse laminopathy, "
                "KCNJ13 retinal mouse model, ABE8e-Y149V HTI mouse bypass, "
                "nonhuman-primate PCSK9 liver delivery, single-patient CPS1 report, "
                "and phase 1/1-2 trials VERVE-102, YOLT-101, BEACON across 23 "
                "cataloged studies and 54 source-linked observations) alongside "
                "declared ABE/CBE conversion directions, intended-only vs. "
                "allele-fraction denominators, and guide-dependent/guide-independent "
                "DNA, RNA, and structural-DNA off-target findings, audited without "
                "generalizing monogenic rescue to ordinary aging. Evidence-only "
                "auditing without guide design, wet-lab DNA-editing protocol, "
                "therapeutic claim, or clinical readiness."
            ),
            "source_ref": "EDITOR_PRECISION_FUNCTION_COMPARISON.md",
        },
    ]

    dependencies: list[dict[str, str]] = [
        {
            "on_repo": "geroscience-compound-atlas",
            "reason": (
                "Citation-audit provenance discipline counterparty (medical-research "
                "zone) aligning base-editing-evidence's Europe PMC SHA-256 receipt "
                "verification (verify-receipts) and source-to-claim scope boundaries "
                "with geroscience-compound-atlas's identifier-audit and hash-pinned "
                "evidence-review discipline (keeping historical or unverified grades "
                "separate from audited claim support); no external compound scores, "
                "protocols, or aging-reversal claims are imported."
            ),
        },
        {
            "on_repo": "habitat-resource-sandbox",
            "reason": (
                f"Provides the canonical settlement-operations-scenario/2 9-site / "
                f"20-repo contract (sha256={scenario_sha256}), the 5/5 comparative "
                "synthetic transit ledgers "
                "(habitat-resource-sandbox/examples/settlement-004/deep-space-ship-ledgers-v2.json "
                "bounded by habitat-resource-sandbox/examples/spaceship-concept-boundary.json), "
                "and crew performer capacities required for S3_crew_judgement_only "
                "evidence adjudication across the 8 crewed sites (7 active sites plus "
                "comparative_transit_ledger deep-space-ship); physical_flight_ready=false "
                "and habitability_assessed=false."
            ),
        },
        {
            "on_repo": "regen-workbench",
            "reason": (
                "Cross-study Research Desk (medical-research zone) counterparty for "
                "SHA-256 provenance receipt custody (export-desk-receipt / "
                "baseevidence-desk-receipt/1) and link-only evidence indexing; no "
                "external clinical or rejuvenation claims are imported."
            ),
        },
        {
            "on_repo": "rural-florida-agriculture",
            "reason": (
                "Cross-repo link-only crop-trait evidence boundary handoff consumer "
                "(farm zone, covering terrestrial field site earth-surface-rural-florida "
                "and controlled-environment habitat farms across the 7 farm sites, "
                "excluding deep-space-ship and satellite-platform) referencing "
                "examples/plant-agriculture-rollup/report.json and "
                "examples/settlement-002/site-evidence-gaps.json; agronomic, irrigation, "
                "environmental-control, and field-release domains remain strictly "
                "separate (agronomic_or_field_efficacy_established=false, "
                "substitutes_for_environmental_control=false, "
                "guide_design_or_protocol_provided=false)."
            ),
        },
        {
            "on_repo": "uniStemCourseSimulators",
            "reason": (
                "STEM training-center counterparty tracking shared literature citation "
                "identifiers (including linked author-correction PMID 40275090 for "
                "plant-cbe-2017) and evidence-scope literacy boundaries as link-only "
                "references; no guide-design or wet-lab protocol training."
            ),
        },
    ]

    gates: list[str] = [
        (
            "Owner review and approval of synthetic settlement-004 operations "
            "contribution pending (AI-assisted personal hobby and learning project; "
            "no owner laboratory work or personal source verification implied)."
        ),
        (
            "BG-001..015 remain UNRESOLVED (human authority required; "
            "constructionBlocked=true, nonHabitable=true); sustainability remains "
            "not_assessed across all 9 settlement-004 sites; deep-space-ship enters "
            "comparative_transit_ledger bookkeeping via 5/5 synthetic ledgers in "
            "habitat-resource-sandbox/examples/settlement-004/deep-space-ship-ledgers-v2.json "
            "bounded by habitat-resource-sandbox/examples/spaceship-concept-boundary.json "
            "with physical_flight_ready=false and habitability_assessed=false."
        ),
        (
            "Literature and evidence auditing ONLY: no guide design, wet-lab "
            "DNA-editing protocol, transformation procedure, dosing instruction, "
            "therapeutic claim, clinical readiness, or agronomic field-release claim "
            "is emitted."
        ),
        (
            "All weekly task hours (hours_per_week) are synthetic illustrative "
            "assumptions for operations-scheduling modeling only; "
            "base-editing-evidence contributes capabilities=[] and relies on external "
            "crew (S3_crew_judgement_only) and software-agent or crew "
            "(S0_software_only) performer capacity."
        ),
        (
            "Cross-repo crop-trait evidence handoff to rural-florida-agriculture "
            "(scoped to the 7 terrestrial and habitat farm sites including "
            "earth-surface-rural-florida, excluding deep-space-ship and "
            "satellite-platform) stays link-only with "
            "agronomic_or_field_efficacy_established=false, "
            "substitutes_for_environmental_control=false, "
            "guide_design_or_protocol_provided=false, 0/3 plant observations with "
            "documented independent-unit counts, 12 undocumented addendum "
            "denominator-gap fields, and linked unfetched author-correction "
            "identifier PMID 40275090 (DOI 10.1038/s41587-025-02671-3)."
        ),
        (
            "Cross-repo alignment with geroscience-compound-atlas (medical-research) "
            "stays restricted to citation-audit provenance discipline and explicit "
            "source-to-claim separation; no external compound rankings, protocols, "
            "or aging-reversal claims are imported."
        ),
        (
            "Longevity links under genomic_instability remain literature_evidence_only "
            "with explicit evidence_depth grades: E3_in_vivo_model covers audited "
            "monogenic in-vivo/human-precedent records without generalizing to "
            "ordinary aging, while E1_in_vitro_or_correlative covers the observational "
            "somatic-mutation aging scope boundary rejecting extrapolation from "
            "monogenic rescue to aging reversal."
        ),
        (
            "Uncrewed satellite-platform is excluded from all base-editing-evidence "
            "tasks; comparative_transit_ledger deep-space-ship is included in "
            "automated-variant-offtarget-audit and human-evidence-adjudication-signoff "
            "only and excluded from crop-trait-evidence-boundary-audit."
        ),
    ]

    contribution = canonicalize_contribution(
        {
            "schema": CONTRIBUTION_SCHEMA,
            "scenario_id": scenario["scenario_id"],
            "scenario_sha256": scenario_sha256,
            "repo": REPO_NAME,
            "zone_id": ZONE_ID,
            "generated_by": generated_by,
            "disclaimer": DISCLAIMER_004,
            "tasks": tasks,
            "capabilities": [],
            "longevity_links": longevity_links,
            "longevity_note": LONGEVITY_NOTE_004,
            "gates": gates,
            "dependencies": dependencies,
        }
    )

    errors = validate_contribution(
        contribution,
        scenario,
        scenario_sha256,
        repo_root=resolved_root,
    )
    if errors:
        raise OperationsError(
            "Built settlement-004 contribution failed validation: " + "; ".join(errors)
        )
    return contribution


def write_settlement_004_contribution(
    contribution: dict[str, Any],
    out_path: str | Path,
) -> bytes:
    """Write canonical UTF-8 LF JSON bytes append-only without following symlinks."""
    target = Path(out_path)
    _check_safe_output_path(target)
    if target.exists():
        raise ValueError(
            f"Output path already exists; settlement-004 exports are append-only: {target}"
        )
    encoded = encode_settlement_004_contribution(contribution)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(encoded)
    return encoded
