"""Audit additive plant base-editing errata/boundary records and export Research Desk receipts."""

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlparse

from baseevidence.audit import STAGES, load, validate_studies
from baseevidence.outcomes import domain_rollup
from baseevidence.receipts import verification_summary

ADDENDUM_SCHEMA = "baseevidence-plant-addendum/1"
AUDIT_SCHEMA = "baseevidence-plant-addendum-audit/1"
DESK_RECEIPT_SCHEMA = "baseevidence-desk-receipt/1"

PMID_RE = re.compile(r"^\d+$")
DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")

ALLOWED_REVIEW_STATUSES = {
    "abstract_only_indexed_metadata",
    "metadata_only_no_full_text",
}
ALLOWED_CORRECTION_KINDS = {
    "author_correction",
    "erratum",
    "corrigendum",
    "retraction_notice",
    "expression_of_concern",
}
ALLOWED_CORRECTION_STATUSES = {
    "linked_correction_unfetched_locally",
    "linked_correction_metadata_only",
}
FORBIDDEN_KEYS = {
    "guide_sequence",
    "guide_rna",
    "sgrna",
    "pam",
    "protospacer",
    "editing_window",
    "target_sequence",
    "primer_sequence",
    "protocol_steps",
    "transformation_protocol",
    "dose",
    "dosing",
    "personal_genome",
    "patient_genome",
    "full_text_excerpt",
    "full_text_quote",
    "correction_text",
    "correction_quote",
    "raw_http_response",
    "response_body",
    "abstract_text",
}
REQUIRED_DOMAIN_LIMIT_FIELDS = (
    "conditional_regeneration_vs_field_stability",
    "tissue_culture_regeneration_bottleneck",
    "off_target_and_byproduct_screening",
    "environmental_control_separation",
)
REQUIRED_DENOMINATOR_GAP_FIELDS = (
    "progeny_generation_tracked",
    "regenerated_t0_plant_count",
    "independent_field_lines",
    "tissue_culture_regeneration_rate",
    "whole_genome_offtarget_screen_count",
)
REQUIRED_ADDENDUM_BOUNDARIES = (
    "substitutes_for_environmental_control",
    "guide_design_or_protocol_provided",
    "agronomic_or_field_efficacy_established",
    "full_text_review_performed",
    "correction_text_fetched_locally",
    "human_clinical_transfer_established",
)
DESK_EPISTEMIC_BOUNDARIES = {
    "personal_genome_accepted": False,
    "guide_design_provided": False,
    "clinical_or_agronomic_efficacy_established": False,
    "human_benefit_or_rejuvenation_assessed": False,
    "scientific_review": "not_established_by_this_tool",
}
PLANT_AUDIT_LIMITS = [
    "Plant addendum audit verifies schema structure, study-catalog stage binding, and absence of protocol/full-text fabrication.",
    "Linked correction records bind publication identifiers only; no correction text or full-text reassessment is performed.",
    "Plant sequence-conversion and off-target records do not substitute for agronomic field trials or environmental-control models.",
]
DESK_RECEIPT_LIMITS = [
    "This receipt binds input file bytes by SHA-256 and summarizes deterministic catalog rollups and structural receipt checks.",
    "Input digests and summary counts do not authenticate source papers, establish clinical or agronomic efficacy, or constitute scientific review.",
    "Undocumented denominators and missing outcome domains remain undocumented in this catalog, never zero or absent in primary sources.",
]


def _scan_forbidden_keys(node, path="$"):
    if isinstance(node, dict):
        for key, value in node.items():
            lowered = key.lower() if isinstance(key, str) else ""
            if lowered in FORBIDDEN_KEYS:
                raise ValueError(f"Forbidden protocol, full-text, or raw-response field at {path}.{key}")
            _scan_forbidden_keys(value, f"{path}.{key}")
    elif isinstance(node, list):
        for index, item in enumerate(node):
            _scan_forbidden_keys(item, f"{path}[{index}]")


def _require_nonempty_str(mapping, field, context):
    value = mapping.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{context} requires nonempty string field '{field}'")
    return value


def _require_false(mapping, field, context):
    value = mapping.get(field)
    if value is not False:
        raise ValueError(f"{context} requires boolean false for '{field}'")


def _validate_https_url(url, context):
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"{context} requires an HTTPS URL")


def _validate_citation_ids(obj, context):
    pmid = _require_nonempty_str(obj, "pmid", context)
    if not PMID_RE.fullmatch(pmid):
        raise ValueError(f"{context} pmid must be bare digits")
    doi = _require_nonempty_str(obj, "doi", context)
    if not DOI_RE.fullmatch(doi):
        raise ValueError(f"{context} doi must be a valid DOI identifier")
    return pmid, doi


def audit_plant_addendum_document(document, studies, *, addendum_sha256, study_catalog_sha256):
    """Validate an additive plant errata/boundary document against the study catalog."""
    if not isinstance(document, dict):
        raise ValueError("Plant addendum must be a JSON object")
    _scan_forbidden_keys(document)
    if document.get("schema") != ADDENDUM_SCHEMA:
        raise ValueError(f"Plant addendum schema must be '{ADDENDUM_SCHEMA}'")
    _require_nonempty_str(document, "status", "Plant addendum")

    binding = document.get("catalog_binding")
    if not isinstance(binding, dict):
        raise ValueError("Plant addendum requires catalog_binding object")
    if binding.get("required_stage") != "plant":
        raise ValueError("Plant addendum catalog_binding.required_stage must be 'plant'")
    _require_false(binding, "modifies_core_catalog", "Plant addendum catalog_binding")
    _require_nonempty_str(binding, "study_catalog_path", "Plant addendum catalog_binding")

    boundaries = document.get("epistemic_boundaries")
    if not isinstance(boundaries, dict):
        raise ValueError("Plant addendum requires epistemic_boundaries object")
    for flag in REQUIRED_ADDENDUM_BOUNDARIES:
        _require_false(boundaries, flag, "Plant addendum epistemic_boundaries")

    cross_repo = document.get("cross_repo_context")
    if not isinstance(cross_repo, list) or not cross_repo:
        raise ValueError("Plant addendum requires nonempty cross_repo_context list")
    for idx, item in enumerate(cross_repo):
        if not isinstance(item, dict):
            raise ValueError(f"cross_repo_context[{idx}] must be an object")
        _require_nonempty_str(item, "repository", f"cross_repo_context[{idx}]")
        _require_nonempty_str(item, "relationship", f"cross_repo_context[{idx}]")
        _require_nonempty_str(item, "note", f"cross_repo_context[{idx}]")

    limits = document.get("limits")
    if not isinstance(limits, list) or not limits or not all(isinstance(x, str) and x.strip() for x in limits):
        raise ValueError("Plant addendum requires nonempty string limits list")

    entries = document.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Plant addendum requires nonempty entries list")

    study_by_id = {study["id"]: study for study in studies}
    catalog_plant_ids = sorted(study["id"] for study in studies if study["stage"] == "plant")

    seen_ids = set()
    audited_entries = []
    correction_links = []

    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Plant addendum entry must be an object")
        study_id = _require_nonempty_str(entry, "study_id", "Plant addendum entry")
        if study_id in seen_ids:
            raise ValueError(f"Duplicate plant addendum study_id: {study_id}")
        seen_ids.add(study_id)
        if study_id not in study_by_id:
            raise ValueError(f"Plant addendum references unknown study_id: {study_id}")
        catalog_study = study_by_id[study_id]
        if catalog_study["stage"] != "plant":
            raise ValueError(
                f"Plant addendum study_id '{study_id}' has stage '{catalog_study['stage']}', expected 'plant'"
            )

        primary = entry.get("primary_citation")
        if not isinstance(primary, dict):
            raise ValueError(f"{study_id}: primary_citation must be an object")
        primary_pmid, primary_doi = _validate_citation_ids(primary, f"{study_id}.primary_citation")
        source_url = _require_nonempty_str(primary, "source_url", f"{study_id}.primary_citation")
        _validate_https_url(source_url, f"{study_id}.primary_citation")
        if source_url != catalog_study["source_url"]:
            raise ValueError(f"{study_id}: primary_citation.source_url does not match data/studies.json")
        _require_nonempty_str(primary, "receipt_file", f"{study_id}.primary_citation")

        review_status = _require_nonempty_str(entry, "local_review_status", study_id)
        if review_status not in ALLOWED_REVIEW_STATUSES:
            raise ValueError(
                f"{study_id}: local_review_status must be one of {sorted(ALLOWED_REVIEW_STATUSES)}"
            )

        _require_false(entry, "substitutes_for_environmental_control", study_id)
        _require_false(entry, "guide_design_or_protocol_provided", study_id)

        domain_limits = entry.get("agricultural_domain_limits")
        if not isinstance(domain_limits, dict):
            raise ValueError(f"{study_id}: agricultural_domain_limits must be an object")
        for field in REQUIRED_DOMAIN_LIMIT_FIELDS:
            _require_nonempty_str(domain_limits, field, f"{study_id}.agricultural_domain_limits")

        gaps = entry.get("denominator_gaps")
        if not isinstance(gaps, dict):
            raise ValueError(f"{study_id}: denominator_gaps must be an object")
        for field in REQUIRED_DENOMINATOR_GAP_FIELDS:
            if field not in gaps:
                raise ValueError(f"{study_id}.denominator_gaps requires '{field}'")
        _require_nonempty_str(gaps, "progeny_generation_tracked", f"{study_id}.denominator_gaps")
        for count_field in REQUIRED_DENOMINATOR_GAP_FIELDS[1:]:
            val = gaps[count_field]
            if val is not None and (type(val) is not int or val < 0):
                raise ValueError(f"{study_id}.denominator_gaps.{count_field} must be non-negative int or null")

        corrections = entry.get("corrections")
        if not isinstance(corrections, list):
            raise ValueError(f"{study_id}: corrections must be a list")
        entry_corrections = []
        seen_corr_pmids = set()
        for idx, corr in enumerate(corrections):
            ctx = f"{study_id}.corrections[{idx}]"
            if not isinstance(corr, dict):
                raise ValueError(f"{ctx} must be an object")
            kind = _require_nonempty_str(corr, "kind", ctx)
            if kind not in ALLOWED_CORRECTION_KINDS:
                raise ValueError(f"{ctx}: unknown correction kind '{kind}'")
            corr_pmid, corr_doi = _validate_citation_ids(corr, ctx)
            if corr_pmid in seen_corr_pmids:
                raise ValueError(f"{ctx}: duplicate correction pmid '{corr_pmid}'")
            seen_corr_pmids.add(corr_pmid)
            corr_url = _require_nonempty_str(corr, "url", ctx)
            _validate_https_url(corr_url, ctx)
            corr_to = _require_nonempty_str(corr, "correction_to_pmid", ctx)
            if corr_to != primary_pmid:
                raise ValueError(
                    f"{ctx}: correction_to_pmid '{corr_to}' does not match primary_citation.pmid '{primary_pmid}'"
                )
            pub_year = corr.get("publication_year")
            if type(pub_year) is not int or pub_year < 1900 or pub_year > 2100:
                raise ValueError(f"{ctx}: publication_year must be a valid integer year")
            corr_status = _require_nonempty_str(corr, "status", ctx)
            if corr_status not in ALLOWED_CORRECTION_STATUSES:
                raise ValueError(
                    f"{ctx}: status must be one of {sorted(ALLOWED_CORRECTION_STATUSES)}"
                )
            _require_nonempty_str(corr, "note", ctx)
            summary_corr = {
                "study_id": study_id,
                "kind": kind,
                "pmid": corr_pmid,
                "doi": corr_doi,
                "correction_to_pmid": corr_to,
                "publication_year": pub_year,
                "status": corr_status,
            }
            entry_corrections.append(summary_corr)
            correction_links.append(summary_corr)

        audited_entries.append({
            "study_id": study_id,
            "stage": catalog_study["stage"],
            "primary_pmid": primary_pmid,
            "primary_doi": primary_doi,
            "local_review_status": review_status,
            "correction_count": len(entry_corrections),
            "corrections": entry_corrections,
            "denominator_gaps_undocumented": sum(
                1 for field in REQUIRED_DENOMINATOR_GAP_FIELDS[1:] if gaps[field] is None
            ),
            "substitutes_for_environmental_control": False,
            "guide_design_or_protocol_provided": False,
        })

    missing_plant_ids = sorted(set(catalog_plant_ids) - seen_ids)
    if missing_plant_ids:
        raise ValueError(
            f"Plant addendum is missing catalog plant study_id(s): {', '.join(missing_plant_ids)}"
        )

    if not correction_links:
        raise ValueError("Plant addendum must retain at least one linked correction record")

    audited_entries.sort(key=lambda row: row["study_id"])
    correction_links.sort(key=lambda row: (row["study_id"], row["pmid"]))

    return {
        "schema": AUDIT_SCHEMA,
        "status": "plant_addendum_audited_no_full_text_inferred",
        "addendum_schema": ADDENDUM_SCHEMA,
        "addendum_sha256": addendum_sha256,
        "study_catalog_sha256": study_catalog_sha256,
        "totals": {
            "catalog_plant_studies": len(catalog_plant_ids),
            "addendum_entries": len(audited_entries),
            "entries_with_corrections": sum(1 for row in audited_entries if row["correction_count"] > 0),
            "linked_corrections": len(correction_links),
            "abstract_only_entries": sum(
                1 for row in audited_entries if row["local_review_status"] == "abstract_only_indexed_metadata"
            ),
        },
        "entries": audited_entries,
        "correction_links": correction_links,
        "epistemic_boundaries": dict(sorted(boundaries.items())),
        "limits": list(PLANT_AUDIT_LIMITS),
    }


def audit_plant_addendum(addendum_path, study_path):
    """Load and audit a plant addendum file against a study catalog file."""
    document, addendum_digest = load(addendum_path)
    catalog, study_digest = load(study_path)
    studies = validate_studies(catalog)
    return audit_plant_addendum_document(
        document,
        studies,
        addendum_sha256=addendum_digest,
        study_catalog_sha256=study_digest,
    )


def build_desk_receipt(outcomes_path, studies_path, *, plant_addendum_path=None, receipt_paths=None):
    """Build a deterministic, read-only Research Desk / cross-repo provenance receipt."""
    catalog, studies_sha256 = load(studies_path)
    studies = validate_studies(catalog)
    rollup = domain_rollup(outcomes_path, studies_path)
    outcomes_sha256 = rollup["outcomes_sha256"]

    stage_counts_all = {stage: sum(1 for s in studies if s["stage"] == stage) for stage in sorted(STAGES)}
    populated_stages = {stage: count for stage, count in stage_counts_all.items() if count > 0}

    if receipt_paths is None:
        default_data_dir = Path(studies_path).resolve().parent
        candidate_paths = sorted(default_data_dir.glob("*receipt*.json"))
        if not candidate_paths:
            candidate_paths = sorted((Path(__file__).resolve().parents[2] / "data").glob("*receipt*.json"))
        receipt_paths = candidate_paths
    receipt_summary = verification_summary(receipt_paths)
    if receipt_summary["totals"]["failed"]:
        raise ValueError(
            f"Provenance receipt verification failed for {receipt_summary['totals']['failed']} file(s)"
        )

    inputs = {
        "outcomes_sha256": outcomes_sha256,
        "studies_sha256": studies_sha256,
    }
    plant_addendum_summary = None
    plant_correction_links = 0
    if plant_addendum_path is not None:
        plant_audit = audit_plant_addendum(plant_addendum_path, studies_path)
        inputs["plant_addendum_sha256"] = plant_audit["addendum_sha256"]
        plant_correction_links = plant_audit["totals"]["linked_corrections"]
        plant_addendum_summary = {
            "schema": plant_audit["addendum_schema"],
            "addendum_entries": plant_audit["totals"]["addendum_entries"],
            "entries_with_corrections": plant_audit["totals"]["entries_with_corrections"],
            "linked_corrections": plant_correction_links,
            "correction_pmids": [item["pmid"] for item in plant_audit["correction_links"]],
            "substitutes_for_environmental_control": False,
            "guide_design_or_protocol_provided": False,
        }

    rollup_bytes = (json.dumps(rollup, indent=2, allow_nan=False) + "\n").encode("utf-8")
    rollup_sha256 = hashlib.sha256(rollup_bytes).hexdigest()

    return {
        "schema": DESK_RECEIPT_SCHEMA,
        "status": "deterministic_evidence_inventory_receipt_not_scientific_review",
        "inputs": inputs,
        "rollup_pin": {
            "schema": rollup["schema"],
            "domain_rollup_sha256": rollup_sha256,
        },
        "summary": {
            "studies": rollup["totals"]["studies"],
            "populated_stage_count": len(populated_stages),
            "counts_by_stage": populated_stages,
            "counts_by_all_schema_stages": stage_counts_all,
            "domains": rollup["totals"]["domains"],
            "observations": rollup["totals"]["observations"],
            "observations_with_independent_unit_count": rollup["totals"][
                "observations_by_independent_unit_count"
            ]["recorded"],
            "observations_with_undocumented_independent_unit_count": rollup["totals"][
                "observations_by_independent_unit_count"
            ]["undocumented"],
            "plant_correction_link_count": plant_correction_links,
        },
        "receipt_verification": {
            "schema": receipt_summary["schema"],
            "status": receipt_summary["status"],
            "totals": receipt_summary["totals"],
        },
        "plant_addendum": plant_addendum_summary,
        "epistemic_boundaries": dict(DESK_EPISTEMIC_BOUNDARIES),
        "limits": list(DESK_RECEIPT_LIMITS),
    }


def export_desk_receipt(outcomes_path, studies_path, out_path, *, plant_addendum_path=None, receipt_paths=None):
    """Write a deterministic, read-only desk receipt JSON file without overwriting existing files."""
    target = Path(out_path)
    if target.exists():
        raise ValueError(f"Output path already exists; desk receipts are append-only: {target}")
    receipt = build_desk_receipt(
        outcomes_path,
        studies_path,
        plant_addendum_path=plant_addendum_path,
        receipt_paths=receipt_paths,
    )
    encoded = (json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(encoded)
    return receipt
