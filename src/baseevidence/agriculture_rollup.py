"""Read-only plant/agriculture catalog rollup: counts, denominator gaps and link-only cross-repo context.

Aggregates the committed plant-stage study cards, their source-linked
observations and the additive plant addendum into a descriptive
``baseevidence-plant-agriculture-rollup/1`` document. A source-reported
independent-unit count, an undocumented denominator and a source-reported
no-signal finding stay distinct descriptive categories; a missing denominator
is never coerced to zero or treated as an independent sample. The document
establishes no agronomic or field efficacy, substitutes for no
environmental-control model, and references sibling repositories as link-only
identifiers. All inputs are read-only.
"""

import json

from baseevidence.audit import load, validate_studies
from baseevidence.outcomes import audit_outcomes
from baseevidence.plant_addendum import (
    REQUIRED_DENOMINATOR_GAP_FIELDS,
    audit_plant_addendum_document,
)

SCHEMA = "baseevidence-plant-agriculture-rollup/1"
STATUS = "descriptive_plant_catalog_rollup_not_agronomic_or_field_efficacy_evidence"
COUNT_CATEGORIES = ("missing_count", "reported_count", "reported_no_signal")
LIMITS = [
    "Descriptive catalog arithmetic only; no agronomic, yield, field-efficacy or environmental-control conclusion is drawn.",
    "A missing denominator or gap field stays undocumented; it is never coerced to zero or treated as an independent sample.",
    "A source-reported no-signal finding is a recorded status, distinct from a missing row and from zero risk.",
    "Cross-repository references are link-only identifiers; no sibling-repository content, protocol, score or claim is imported.",
    "Plant records remain abstract-only indexed metadata; full texts and correction notices were not fetched or reassessed here.",
    "No guide design, transformation protocol, dose, or field-trial instruction is provided.",
]


def _count_category(row):
    """Classify one observation: reported denominator, undocumented, or no-signal record.

    A reported denominator takes precedence; a source-reported no-signal
    finding with an undocumented denominator stays its own category instead of
    collapsing into a missing row or a zero count.
    """
    if row.get("n_independent_units") is not None:
        return "reported_count"
    if row["status"] == "source_reports_no_signal":
        return "reported_no_signal"
    return "missing_count"


def _count_categories(plant_observations):
    entries = {}
    for category in COUNT_CATEGORIES:
        ids = sorted(row["id"] for row in plant_observations if _count_category(row) == category)
        entries[category] = {"observations": len(ids), "observation_ids": ids}
    return entries


def _per_study(plant_studies, plant_observations):
    observations_by_study = {}
    for row in plant_observations:
        observations_by_study.setdefault(row["study_id"], []).append(row)
    entries = []
    for study in sorted(plant_studies, key=lambda item: item["id"]):
        rows = sorted(observations_by_study.get(study["id"], []), key=lambda item: item["id"])
        by_category = {category: [] for category in COUNT_CATEGORIES}
        observations = []
        for row in rows:
            category = _count_category(row)
            by_category[category].append(row["id"])
            observations.append({
                "observation_id": row["id"],
                "domain": row["domain"],
                "status": row["status"],
                "signal_role": row["signal_role"],
                "count_category": category,
                "n_independent_units": row.get("n_independent_units"),
                "source_locator": row["source_locator"],
            })
        entries.append({
            "study_id": study["id"],
            "stage": study["stage"],
            "source_url": study["source_url"],
            "observation_count": len(observations),
            "observation_ids_by_count_category": by_category,
            "observations": observations,
        })
    return entries


def _denominator_gaps(addendum_document, plant_studies):
    """Aggregate the addendum denominator-gap fields; null stays undocumented."""
    gaps_by_study = {entry["study_id"]: entry["denominator_gaps"] for entry in addendum_document["entries"]}
    progeny_field = REQUIRED_DENOMINATOR_GAP_FIELDS[0]
    count_fields = sorted(REQUIRED_DENOMINATOR_GAP_FIELDS[1:])
    per_study = []
    documented = 0
    undocumented = 0
    progeny_values = set()
    for study in sorted(plant_studies, key=lambda item: item["id"]):
        gaps = gaps_by_study[study["id"]]
        progeny = gaps[progeny_field]
        progeny_values.add(progeny)
        row = {"study_id": study["id"], progeny_field: progeny}
        study_undocumented = 0
        for field in count_fields:
            value = gaps[field]
            row[field] = value
            if value is None:
                study_undocumented += 1
            else:
                documented += 1
        undocumented += study_undocumented
        row["undocumented_count_fields"] = study_undocumented
        per_study.append(row)
    return {
        "progeny_generation_tracked_field": progeny_field,
        "count_field_names": count_fields,
        "per_study": per_study,
        "totals": {
            "studies": len(per_study),
            "documented_count_fields": documented,
            "undocumented_count_fields": undocumented,
            "progeny_generation_tracked_values": sorted(progeny_values),
        },
        "note": "A null count field means the accessed abstract does not state it; it stays undocumented and is never coerced to zero.",
    }


def _correction_linkage(plant_audit):
    return {
        "addendum_schema": plant_audit["addendum_schema"],
        "entries_with_corrections": plant_audit["totals"]["entries_with_corrections"],
        "linked_corrections": plant_audit["totals"]["linked_corrections"],
        "correction_pmids": [item["pmid"] for item in plant_audit["correction_links"]],
        "plant_studies_with_correction_link": sorted({item["study_id"] for item in plant_audit["correction_links"]}),
        "note": "Linked correction records bind publication identifiers only; no correction text, raw response or reassessment is performed.",
    }


def _cross_repo_context(addendum_document):
    entries = []
    for item in addendum_document["cross_repo_context"]:
        entries.append({
            "repository": item["repository"],
            "relationship": item["relationship"],
            "note": item["note"],
            "link_only": True,
            "content_imported": False,
        })
    entries.sort(key=lambda row: row["repository"])
    return entries


def build_agriculture_rollup(outcomes_path, studies_path, *, plant_addendum_path=None):
    """Build a deterministic descriptive plant/agriculture rollup from committed catalogs."""
    document, outcomes_digest = load(outcomes_path)
    catalog, studies_digest = load(studies_path)
    studies = validate_studies(catalog)
    outcome_document = audit_outcomes(document, studies)
    plant_studies = [study for study in studies if study["stage"] == "plant"]
    plant_observations = [row for row in outcome_document["observations"] if row["stage"] == "plant"]

    inputs = {"outcomes_sha256": outcomes_digest, "studies_sha256": studies_digest}
    addendum_document = None
    plant_audit = None
    if plant_addendum_path is not None:
        addendum_document, addendum_digest = load(plant_addendum_path)
        plant_audit = audit_plant_addendum_document(
            addendum_document,
            studies,
            addendum_sha256=addendum_digest,
            study_catalog_sha256=studies_digest,
        )
        inputs["plant_addendum_sha256"] = addendum_digest

    reported = [row for row in plant_observations if row.get("n_independent_units") is not None]
    undocumented = [row for row in plant_observations if row.get("n_independent_units") is None]
    denominator_gaps = _denominator_gaps(addendum_document, plant_studies) if addendum_document is not None else None

    return {
        "schema": SCHEMA,
        "status": STATUS,
        "descriptive_only": True,
        "confirmatory_claim_allowed": False,
        "agronomic_or_field_efficacy_established": False,
        "substitutes_for_environmental_control": False,
        "guide_design_or_protocol_provided": False,
        "risk_of_bias_score_emitted": False,
        "causal_effect_estimated": False,
        "functional_rescue_inferred": False,
        "inputs": inputs,
        "totals": {
            "plant_studies": len(plant_studies),
            "plant_study_ids": sorted(study["id"] for study in plant_studies),
            "plant_observations": len(plant_observations),
            "observations_with_independent_unit_count": len(reported),
            "observations_with_undocumented_independent_unit_count": len(undocumented),
            "reported_no_signal_observations": sum(
                1 for row in plant_observations if row["status"] == "source_reports_no_signal"
            ),
            "addendum_entries": plant_audit["totals"]["addendum_entries"] if plant_audit is not None else None,
            "correction_links": plant_audit["totals"]["linked_corrections"] if plant_audit is not None else None,
            "denominator_gap_count_fields_undocumented": (
                denominator_gaps["totals"]["undocumented_count_fields"] if denominator_gaps is not None else None
            ),
        },
        "count_categories": {
            **_count_categories(plant_observations),
            "note": "Mutually exclusive descriptive categories: a reported denominator, an undocumented denominator, and a source-reported no-signal finding whose denominator is undocumented. A missing denominator stays null; it is never coerced to zero or treated as an independent sample.",
        },
        "per_study": _per_study(plant_studies, plant_observations),
        "denominator_gaps": denominator_gaps,
        "correction_linkage": _correction_linkage(plant_audit) if plant_audit is not None else None,
        "cross_repo_context": _cross_repo_context(addendum_document) if addendum_document is not None else None,
        "epistemic_boundaries": dict(plant_audit["epistemic_boundaries"]) if plant_audit is not None else None,
        "limits": list(LIMITS),
    }


def encode_agriculture_rollup(report):
    """Encode the rollup as deterministic sorted-key LF JSON bytes."""
    return (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
