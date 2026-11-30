"""Descriptive catalog coverage audit: recorded counts, never a risk-of-bias score.

Reads the committed study catalog, outcome inventory and optional plant
addendum read-only and reports coverage arithmetic: per-stage and per-domain
observation counts, recorded versus undocumented independent-unit counts,
declared comparison-design and endpoint-hierarchy distributions, and plant
correction-linkage coverage. It emits no pooled effect size, no
risk-of-bias or evidence-quality score and no confirmatory biological claim.
Fields the catalog does not carry stay unknown.
"""

from baseevidence.audit import STAGES, load, validate_studies
from baseevidence.outcomes import (
    DESIGNS,
    DOMAINS,
    HIERARCHIES,
    SIGNAL_ROLES,
    STATUSES,
    audit_outcomes,
)
from baseevidence.plant_addendum import audit_plant_addendum

SCHEMA = "baseevidence-coverage-audit/1"
BLINDING_FIELD_NAMES = ("blinding", "blinded", "blinding_status")
RANDOMIZATION_FIELD_NAMES = ("randomization", "randomisation", "randomized",
                             "randomised", "randomization_status")


def _bucket_counts(observations):
    recorded = [row["id"] for row in observations if row.get("n_independent_units") is not None]
    undocumented = [row["id"] for row in observations if row.get("n_independent_units") is None]
    return {
        "observations": len(observations),
        "observations_with_independent_unit_count": len(recorded),
        "observations_with_undocumented_independent_unit_count": len(undocumented),
        "observation_ids_with_independent_unit_count": recorded,
        "observation_ids_with_undocumented_independent_unit_count": undocumented,
    }


def _status_counts(observations):
    return {status: sum(1 for row in observations if row["status"] == status)
            for status in sorted(STATUSES)}


def _distribution(observations, field, vocabulary):
    return {value: sum(1 for row in observations if row[field] == value)
            for value in sorted(vocabulary)}


def _reporting_field_coverage(observations, candidates):
    present_names = sorted({name for row in observations for name in candidates if name in row})
    if not present_names:
        return {
            "searched_field_names": sorted(candidates),
            "field_names_present": [],
            "reporting_presence": "not_carried_by_catalog",
            "observations_with_field": None,
            "observations_with_non_null_value": None,
        }
    with_field = [row["id"] for row in observations if any(name in row for name in present_names)]
    with_value = [row["id"] for row in observations
                  if any(row.get(name) not in (None, "", []) for name in present_names)]
    return {
        "searched_field_names": sorted(candidates),
        "field_names_present": present_names,
        "reporting_presence": "carried_by_catalog",
        "observations_with_field": len(with_field),
        "observations_with_non_null_value": len(with_value),
        "observation_ids_with_field": with_field,
        "observation_ids_with_non_null_value": with_value,
    }


def _plant_linkage(plant_addendum_path, studies_path, studies):
    if plant_addendum_path is None:
        return None
    plant = audit_plant_addendum(plant_addendum_path, studies_path)
    entries = {row["study_id"] for row in plant["entries"]}
    catalog_plant_ids = sorted(study["id"] for study in studies if study["stage"] == "plant")
    return {
        "addendum_schema": plant["addendum_schema"],
        "addendum_sha256": plant["addendum_sha256"],
        "catalog_plant_studies": plant["totals"]["catalog_plant_studies"],
        "addendum_entries": plant["totals"]["addendum_entries"],
        "entries_with_corrections": plant["totals"]["entries_with_corrections"],
        "linked_corrections": plant["totals"]["linked_corrections"],
        "correction_pmids": [item["pmid"] for item in plant["correction_links"]],
        "plant_studies_with_correction_link": sorted(
            {item["study_id"] for item in plant["correction_links"]}),
        "plant_studies_without_addendum_entry": sorted(set(catalog_plant_ids) - entries),
    }


def build_coverage_audit(outcomes_path, studies_path, *, plant_addendum_path=None):
    """Build a deterministic descriptive coverage audit from committed catalogs."""
    document, outcomes_digest = load(outcomes_path)
    catalog, studies_digest = load(studies_path)
    studies = validate_studies(catalog)
    report = audit_outcomes(document, studies)
    observations = report["observations"]

    stage_entries = []
    for stage in sorted(STAGES):
        stage_studies = [study for study in studies if study["stage"] == stage]
        stage_observations = [row for row in observations if row["stage"] == stage]
        if not stage_studies and not stage_observations:
            continue
        stage_entries.append({
            "stage": stage,
            "studies": len(stage_studies),
            "study_ids": sorted(study["id"] for study in stage_studies),
            **_bucket_counts(stage_observations),
            "observations_by_status": _status_counts(stage_observations),
            "observations_by_domain": {
                domain: sum(1 for row in stage_observations if row["domain"] == domain)
                for domain in sorted(DOMAINS)},
        })

    domain_entries = []
    for domain in sorted(DOMAINS):
        domain_observations = [row for row in observations if row["domain"] == domain]
        domain_entries.append({
            "domain": domain,
            **_bucket_counts(domain_observations),
            "observations_by_status": _status_counts(domain_observations),
            "comparison_design_distribution": _distribution(domain_observations, "comparison_design", DESIGNS),
            "endpoint_hierarchy_distribution": _distribution(domain_observations, "endpoint_hierarchy", HIERARCHIES),
        })

    recorded_total = sum(1 for row in observations if row.get("n_independent_units") is not None)
    plant_studies = [study for study in studies if study["stage"] == "plant"]

    return {
        "schema": SCHEMA,
        "status": "descriptive_catalog_coverage_not_risk_of_bias_assessment",
        "descriptive_only": True,
        "confirmatory_claim_allowed": False,
        "risk_of_bias_score_emitted": False,
        "causal_effect_estimated": False,
        "functional_rescue_inferred": False,
        "inputs": {
            "outcomes_sha256": outcomes_digest,
            "studies_sha256": studies_digest,
        },
        "totals": {
            "studies": len(studies),
            "populated_stages": len(stage_entries),
            "domains": len(domain_entries),
            "observations": len(observations),
            "observations_with_independent_unit_count": recorded_total,
            "observations_with_undocumented_independent_unit_count": len(observations) - recorded_total,
            "plant_studies": len(plant_studies),
            "plant_study_ids": sorted(study["id"] for study in plant_studies),
            "observations_with_cohort_counts": sum(1 for row in observations if "cohort_counts" in row),
        },
        "per_stage": stage_entries,
        "per_domain": domain_entries,
        "comparison_design_distribution": _distribution(observations, "comparison_design", DESIGNS),
        "endpoint_hierarchy_distribution": _distribution(observations, "endpoint_hierarchy", HIERARCHIES),
        "signal_role_distribution": _distribution(observations, "signal_role", SIGNAL_ROLES),
        "observation_status_distribution": _status_counts(observations),
        "independent_unit_coverage": _bucket_counts(observations),
        "risk_of_bias_reporting_fields": {
            "blinding": _reporting_field_coverage(observations, BLINDING_FIELD_NAMES),
            "randomization": _reporting_field_coverage(observations, RANDOMIZATION_FIELD_NAMES),
            "note": "Presence of a declared reporting field would be catalog arithmetic only; it is not a bias assessment, and absent fields stay unknown.",
        },
        "plant_correction_linkage": _plant_linkage(plant_addendum_path, studies_path, studies),
        "limits": [
            "Counts describe what this catalog records; a missing row or field is undocumented here, never unmeasured in the source.",
            "No pooled effect size, efficacy, safety, quality or risk-of-bias score is calculated.",
            "Comparison-design, endpoint-hierarchy and signal-role labels are source-declared, not authenticated by schema validation.",
            "Blinding and randomization reporting presence is reported only if the catalog carries such fields; unknown stays unknown.",
            "Plant correction linkage binds publication identifiers only; no correction text is fetched or reassessed.",
        ],
    }
