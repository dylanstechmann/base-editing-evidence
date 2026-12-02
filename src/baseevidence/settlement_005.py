"""Synthetic settlement-005 Operations & Longevity contribution emitter for base-editing-evidence.

AI-assisted personal hobby and learning module. Emits the canonical
``operations-contribution/3`` JSON artifact for ``base-editing-evidence`` in the
``gene-editing-evidence`` zone using the vendored byte-exact
``baseevidence.settlement_005_contract`` contract and validator.

Literature and evidence auditing ONLY: all weekly task hours are synthetic and
illustrative, ``capabilities`` stays empty (``[]``), ``longevity_links`` stays
strictly grounded on ``genomic_instability`` (``E3_in_vivo_model`` and
``E1_in_vitro_or_correlative``, each with ``owner_review_status: "pending"``),
``BG-001..015`` remain UNRESOLVED, ``sustainability`` remains ``not_assessed``,
``physical_flight_ready`` remains ``false``, and ``habitability_assessed``
remains ``false``. Following retirement of ``regen-benchmark-kit`` (recorded
read-only in ``scenario.retired_repos``), this module formally elevates
``coverage-audit`` (``src/baseevidence/coverage_audit.py``), ``verify-receipts``
(``src/baseevidence/receipts.py``), and ``export-desk-receipt``
(``baseevidence-desk-receipt/1``) as the active portfolio denominator and
receipt anchor, adds live dependencies on ``bioprinting-workbench`` and
``iris-color-without-contacts``, and keeps ``deep-space-ship`` in comparative
transit bookkeeping (``comparative_transit_ledger``) while excluding
``deep-space-ship`` and ``satellite-platform`` from crop-trait boundary audits.
No wet-lab DNA-editing protocol, guide design, dosing instruction, therapeutic,
clinical, cosmetic-enhancement, or agronomic field-release claim is made.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from baseevidence.settlement import REPO_NAME, ZONE_ID, _check_safe_output_path
from baseevidence.settlement_005_contract import (
    CONTRIBUTION_SCHEMA,
    OperationsError,
    canonical_json_bytes,
    canonicalize_contribution,
    load_scenario,
    validate_contribution,
)

DEFAULT_SCENARIO_005_RELPATH = "examples/settlement-005/scenario.json"
DEFAULT_CONTRIBUTION_005_RELPATH = "examples/settlement-005/operations-contribution.json"
DEFAULT_GENERATED_BY_005 = (
    "PYTHONPATH=src python3 -B -m baseevidence.cli emit-settlement-005 "
    "--scenario examples/settlement-005/scenario.json "
    "--out examples/settlement-005/operations-contribution.json"
)

DOMAIN_ROLLUP_PIN_SHA256 = (
    "0373c0861d8019452e34b9c729861c8a0cf29452aaf8359279b133a2dbc26b1d"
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

DISCLAIMER_005 = (
    "AI-assisted personal hobby and learning operations and longevity contribution "
    "for base-editing-evidence (settlement-005, zone gene-editing-evidence, "
    "14-repo active portfolio with 6 pruned settlement-004 repos recorded "
    "read-only in scenario.retired_repos). Literature and evidence auditing ONLY: "
    "all weekly task hours are synthetic and illustrative, capabilities stays "
    "empty ([]), longevity links remain strictly grounded on genomic_instability "
    "at literature_evidence_only with explicit evidence_depth grades and "
    "owner_review_status='pending', BG-001..015 remain UNRESOLVED, sustainability "
    "remains not_assessed, physical_flight_ready remains false, and "
    "habitability_assessed remains false. Following retirement of "
    "regen-benchmark-kit, base-editing-evidence's coverage-audit "
    "(src/baseevidence/coverage_audit.py), verify-receipts "
    "(src/baseevidence/receipts.py), and export-desk-receipt "
    "(baseevidence-desk-receipt/1) serve as the active portfolio descriptive "
    "denominator and receipt anchor without emitting pooled effect sizes, "
    "risk-of-bias scores, or source-truth authentication. deep-space-ship is "
    "included only as comparative_transit_ledger evidence-review bookkeeping "
    "(bounded by habitat-resource-sandbox/examples/spaceship-concept-boundary.json) "
    "and excluded from crop-trait boundary audits. No owner laboratory work or "
    "personal source verification is implied, and no wet-lab DNA-editing protocol, "
    "guide design, therapeutic, clinical, cosmetic-enhancement, or agronomic "
    "release claim is made."
)

LONGEVITY_NOTE_005 = (
    "Literature-evidence-only audit strictly grounded on genomic_instability "
    "under the López-Otín et al. (2023) hallmarks framework with structured "
    "evidence_depth grading and owner_review_status='pending' on every link: "
    "base-editing-evidence assigns E3_in_vivo_model to its audited published "
    "monogenic in-vivo/human-precedent precision and off-target evidence records "
    "(without generalizing monogenic rescue to ordinary aging) and "
    "E1_in_vitro_or_correlative to its somatic-mutation aging scope boundary "
    "(separating observational human somatic-mutation cohorts and cell-level "
    "conversion directions from aging-reversal claims). No telomere_attrition "
    "or epigenetic_alterations links are claimed or fabricated. Terrestrial plant "
    "crop-trait records, polygenic appearance/pigmentation scope boundaries, and "
    "portfolio denominator/receipt hygiene tasks stay strictly separate from "
    "human aging hallmarks (longevity_hallmarks=[]). No guide design, wet-lab "
    "DNA-editing protocol, therapeutic, clinical, cosmetic, or agronomic release "
    "claim is made."
)


def default_repo_root() -> Path:
    """Return the repository root directory containing src/ and examples/."""
    return Path(__file__).resolve().parents[2]


def encode_settlement_005_contribution(contribution: dict[str, Any]) -> bytes:
    """Encode an operations-contribution/3 object to canonical UTF-8 LF JSON bytes."""
    return canonical_json_bytes(contribution)


def build_settlement_005_contribution(
    scenario_path: str | Path,
    *,
    repo_root: str | Path | None = None,
    generated_by: str = DEFAULT_GENERATED_BY_005,
) -> dict[str, Any]:
    """Build and strictly validate base-editing-evidence's operations-contribution/3 object."""
    scenario_file = Path(scenario_path)
    scenario, scenario_sha256 = load_scenario(scenario_file)
    resolved_root = Path(repo_root) if repo_root is not None else default_repo_root()

    declared_sites = {site["site_id"] for site in scenario["sites"]}
    missing_sites = sorted(set(EVIDENCE_REVIEW_SITES) - declared_sites)
    if missing_sites:
        raise OperationsError(
            "settlement-005 scenario missing expected evidence-review sites: "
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
        {
            "task_id": f"{REPO_NAME}:portfolio-denominator-and-receipt-audit",
            "title": (
                "Automated portfolio coverage-audit denominator, Europe PMC "
                "verify-receipts, and export-desk-receipt provenance anchor check"
            ),
            "zone_id": ZONE_ID,
            "site_ids": evidence_sites,
            "required_skills": ["data_review_evidence"],
            "safety_class": "S0_software_only",
            "hours_per_week": "1",
            "status": "evidence_only",
            "source_ref": "src/baseevidence/coverage_audit.py",
            "longevity_hallmarks": [],
        },
    ]

    longevity_links: list[dict[str, Any]] = [
        {
            "link_id": f"{REPO_NAME}:somatic-mutation-aging-scope-boundary",
            "hallmarks": ["genomic_instability"],
            "approach": "gene_editing",
            "evidence_level": "literature_evidence_only",
            "evidence_depth": "E1_in_vitro_or_correlative",
            "owner_review_status": "pending",
            "description": (
                "Somatic mutation burden literature boundary separating observational "
                "human cohorts quantifying distributed age-acquired somatic mutation "
                "accumulation (clonal hematopoiesis and adult stem-cell mutation "
                "accumulation) and in-silico/cell-level conversion directions from "
                "monogenic disease-rescue precedents (progeria mouse laminopathy, "
                "CPS1, RDEB, KCNJ13, VERVE-102, YOLT-101, BEACON), while keeping "
                "polygenic appearance/pigmentation editing limits "
                "(tyr-ipsc-correction-2025, rice-seedcoat-cbe-2021, "
                "data/pigmentation_metadata_receipt.json) separate from healthy-adult "
                "modification. Explicitly rejects extrapolation from monogenic rescue "
                "to ordinary-aging reversal and makes no telomere_attrition or "
                "epigenetic_alterations claim; no guide design, wet-lab DNA-editing "
                "protocol, therapeutic, or clinical readiness claim."
            ),
            "source_ref": "CORRECTION_SCOPE.md",
        },
        {
            "link_id": f"{REPO_NAME}:variant-correction-offtarget-audit",
            "hallmarks": ["genomic_instability"],
            "approach": "gene_editing",
            "evidence_level": "literature_evidence_only",
            "evidence_depth": "E3_in_vivo_model",
            "owner_review_status": "pending",
            "description": (
                "Literature-based auditing of published monogenic in-vivo and "
                "human-precedent evidence records (progeria mouse laminopathy, "
                "KCNJ13 retinal mouse model, ABE8e-Y149V HTI mouse bypass, "
                "nonhuman-primate PCSK9 liver delivery, single-patient CPS1 report, "
                "and phase 1/1-2 trials VERVE-102, YOLT-101, BEACON across 23 "
                "cataloged studies and 54 source-linked observations, 27 with "
                "recorded independent-unit counts and 27 undocumented) alongside "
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
            "on_repo": "bioprinting-workbench",
            "reason": (
                "Link-only cross-reference counterparty (bio-lab zone) matching "
                "bioprinting-workbench/docs/BASE_EDITING_CONTEXT.md (and "
                "bioprinting-workbench/docs/base-editing-snapshot.json), where "
                "bioprinting-workbench's genome-restore ideas-desk entry cites "
                "base-editing-evidence's descriptive 23-study / 54-observation census "
                "(27 observations with recorded independent-unit counts, 27 "
                "undocumented; descriptive_only=true, confirmatory_claim_allowed=false, "
                "risk_of_bias_score_emitted=false; outcome-domain-rollup/1 SHA-256 "
                f"pin {DOMAIN_ROLLUP_PIN_SHA256}; linked unfetched plant correction "
                "PMID 40275090) without copying source cards or upgrading any "
                "genome-restore verdict; no wet-lab editing, bioprinting, or clinical "
                "claims cross the boundary."
            ),
        },
        {
            "on_repo": "geroscience-compound-atlas",
            "reason": (
                "Citation-audit provenance discipline counterparty (medical-research "
                "zone) aligning base-editing-evidence's elevated portfolio denominator "
                "and receipt anchor—coverage-audit (src/baseevidence/coverage_audit.py), "
                "Europe PMC SHA-256 verify-receipts (src/baseevidence/receipts.py), "
                "and export-desk-receipt (baseevidence-desk-receipt/1) following "
                "retirement of regen-benchmark-kit—and source-to-claim scope "
                "boundaries with geroscience-compound-atlas's identifier-audit and "
                "hash-pinned evidence-review discipline (keeping historical or "
                "unverified grades separate from audited claim support); no external "
                "compound scores, protocols, or aging-reversal claims are imported."
            ),
        },
        {
            "on_repo": "habitat-resource-sandbox",
            "reason": (
                f"Provides the canonical settlement-operations-scenario/3 9-site / "
                f"14-active-repo (plus 6 read-only retired_repos) contract "
                f"(sha256={scenario_sha256}), the frozen 5/5 comparative synthetic "
                "transit ledgers "
                "(habitat-resource-sandbox/examples/settlement-004/deep-space-ship-ledgers-v2.json "
                "bounded by habitat-resource-sandbox/examples/spaceship-concept-boundary.json), "
                "and crew performer capacities required for S3_crew_judgement_only "
                "evidence adjudication across the 8 crewed sites (7 active sites plus "
                "comparative_transit_ledger deep-space-ship); physical_flight_ready=false "
                "and habitability_assessed=false."
            ),
        },
        {
            "on_repo": "iris-color-without-contacts",
            "reason": (
                "Shared non-pooling denominator, byte-hashed receipt discipline, and "
                "pigmentation scope-boundary counterparty (medical-research zone) "
                "aligning base-editing-evidence's elevated portfolio denominator and "
                "receipt anchor—coverage-audit (src/baseevidence/coverage_audit.py, "
                "keeping undocumented denominators null rather than zero without "
                "pooling), verify-receipts (src/baseevidence/receipts.py), and "
                "export-desk-receipt (baseevidence-desk-receipt/1) following "
                "retirement of regen-benchmark-kit—with iris-color-without-contacts's "
                "non-pooled per-scenario strata auditing (evaluable/unevaluable/missing "
                "kept distinct) and SHA-256 desk receipts "
                "(iris-color-without-contacts/desk-receipt/1), while keeping "
                "base-editing-evidence's polygenic appearance/pigmentation editing "
                "boundary (CORRECTION_SCOPE.md, data/pigmentation_metadata_receipt.json, "
                "tyr-ipsc-correction-2025, rice-seedcoat-cbe-2021) strictly separate "
                "from non-clinical cosmetic ocular washout modeling; no enhancement, "
                "ocular-delivery, or clinical claim is made."
            ),
        },
        {
            "on_repo": "regen-workbench",
            "reason": (
                "Cross-study Research Desk (medical-research zone) counterparty for "
                "SHA-256 provenance receipt custody (export-desk-receipt / "
                "baseevidence-desk-receipt/1), elevated portfolio denominator and "
                "receipt anchor indexing (coverage-audit in "
                "src/baseevidence/coverage_audit.py and verify-receipts in "
                "src/baseevidence/receipts.py following retirement of "
                "regen-benchmark-kit), and link-only evidence indexing; no external "
                "clinical or rejuvenation claims are imported."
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
            "Owner review and approval of synthetic settlement-005 operations "
            "contribution and both longevity links remain pending "
            "(owner_review_status='pending'; AI-assisted personal hobby and learning "
            "project; no owner laboratory work or personal source verification implied)."
        ),
        (
            "BG-001..015 remain UNRESOLVED (human authority required; "
            "constructionBlocked=true, nonHabitable=true); sustainability remains "
            "not_assessed across all 9 settlement-005 sites; deep-space-ship remains "
            "in comparative_transit_ledger bookkeeping via frozen 5/5 synthetic "
            "ledgers in habitat-resource-sandbox/examples/settlement-004/deep-space-ship-ledgers-v2.json "
            "bounded by habitat-resource-sandbox/examples/spaceship-concept-boundary.json "
            "with physical_flight_ready=false and habitability_assessed=false."
        ),
        (
            "Active portfolio denominator and receipt anchor elevation: following "
            "retirement of regen-benchmark-kit (recorded read-only alongside the "
            "other 5 pruned settlement-004 repos in scenario.retired_repos), "
            "base-editing-evidence formally serves as the active portfolio "
            "descriptive denominator and receipt anchor via coverage-audit "
            "(src/baseevidence/coverage_audit.py, baseevidence-coverage-audit/1, "
            "descriptive_only=true, confirmatory_claim_allowed=false, "
            "risk_of_bias_score_emitted=false, 27/54 recorded vs. 27/54 undocumented "
            "independent-unit counts), verify-receipts (src/baseevidence/receipts.py, "
            "baseevidence-receipt-verification/1, 20/20 Europe PMC receipts "
            "structurally verified), and export-desk-receipt "
            "(src/baseevidence/plant_addendum.py, baseevidence-desk-receipt/1). "
            "All live dependencies target only the 14 active contributing_repos; "
            "no pooled effect size, risk-of-bias score, or source-truth "
            "authentication is emitted."
        ),
        (
            "Literature and evidence auditing ONLY: no guide design, wet-lab "
            "DNA-editing protocol, transformation procedure, dosing instruction, "
            "therapeutic claim, clinical readiness, cosmetic-enhancement claim, or "
            "agronomic field-release claim is emitted."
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
            "Cross-repo link-only boundaries with bioprinting-workbench "
            "(bioprinting-workbench/docs/BASE_EDITING_CONTEXT.md, domain-rollup "
            f"SHA-256 pin {DOMAIN_ROLLUP_PIN_SHA256}, no upgrade of genome-restore "
            "verdicts), geroscience-compound-atlas (citation-audit provenance "
            "discipline without importing external compound rankings or aging-reversal "
            "claims), and iris-color-without-contacts (shared non-pooling denominator "
            "and byte-hashed receipt discipline plus polygenic pigmentation scope "
            "boundary in CORRECTION_SCOPE.md and data/pigmentation_metadata_receipt.json, "
            "without healthy-adult cosmetic or ocular-delivery claims) stay strictly "
            "methodological and link-only."
        ),
        (
            "Longevity links remain strictly grounded on genomic_instability at "
            "literature_evidence_only with explicit evidence_depth grades and "
            "owner_review_status='pending': E3_in_vivo_model covers audited "
            "monogenic in-vivo/human-precedent records without generalizing to "
            "ordinary aging, while E1_in_vitro_or_correlative covers the observational "
            "somatic-mutation aging scope boundary rejecting extrapolation from "
            "monogenic rescue to aging reversal; no telomere_attrition or "
            "epigenetic_alterations links are fabricated."
        ),
        (
            "Uncrewed satellite-platform is excluded from all base-editing-evidence "
            "tasks; comparative_transit_ledger deep-space-ship is included in "
            "automated-variant-offtarget-audit, portfolio-denominator-and-receipt-audit, "
            "and human-evidence-adjudication-signoff only and excluded from "
            "crop-trait-evidence-boundary-audit."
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
            "disclaimer": DISCLAIMER_005,
            "tasks": tasks,
            "capabilities": [],
            "longevity_links": longevity_links,
            "longevity_note": LONGEVITY_NOTE_005,
            "gates": gates,
            "dependencies": dependencies,
        }
    )

    errors = validate_contribution(
        contribution,
        scenario,
        scenario_sha256,
        repo_root=resolved_root,
        raise_on_error=False,
    )
    if errors:
        raise OperationsError(
            "Built settlement-005 contribution failed validation: " + "; ".join(errors),
            errors=errors,
        )
    return contribution


def write_settlement_005_contribution(
    contribution: dict[str, Any],
    out_path: str | Path,
) -> bytes:
    """Write canonical UTF-8 LF JSON bytes append-only without following symlinks."""
    target = Path(out_path)
    _check_safe_output_path(target)
    if target.exists():
        raise ValueError(
            f"Output path already exists; settlement-005 exports are append-only: {target}"
        )
    encoded = encode_settlement_005_contribution(contribution)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(encoded)
    return encoded
