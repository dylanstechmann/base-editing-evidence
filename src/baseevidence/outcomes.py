"""Audit source-linked outcome coverage without ranking editors or inferring rescue."""

from baseevidence.audit import load, validate_studies

DOMAINS = {"dna_product", "rna_outcomes", "structural_dna", "delivery", "molecular_function",
           "tissue_function", "clinical_function", "adverse_events", "durability", "clonal_behavior", "survival"}
SIGNAL_ROLES = {"benefit", "harm", "context", "unclear"}
STATUSES = {"source_reports_signal", "source_reports_no_signal", "source_reports_mixed", "not_assessed_in_review"}
DESIGNS = {"between_groups", "within_subject", "uncontrolled_case", "no_comparator", "not_stated"}
HIERARCHIES = {"primary", "secondary", "post_hoc", "exploratory", "not_stated"}


def _observation_ids_by_role_and_status(observations):
    return {
        role: {
            status: [row["id"] for row in observations
                     if row["signal_role"] == role and row["status"] == status]
            for status in sorted(STATUSES)
        }
        for role in sorted(SIGNAL_ROLES)
    }


def audit_outcomes(document, studies):
    """Source catalog membership binds stage/model; observation text needs review.

    Missing rows mean undocumented in this catalog, never unmeasured in the paper.
    No source acquisition, causal inference or biological validation is performed.
    """
    if type(document.get("schema_version")) is not int or document["schema_version"] != 1:
        raise ValueError("Outcome schema_version must be integer 1")
    sources = {study["id"]: study for study in studies}
    rows = document.get("observations")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Nonempty outcome observations required")
    ids, qualified = set(), []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Outcome observation must be an object")  # noqa: TRY004 -- malformed external data is a CLI validation error
        for field in ("id", "study_id", "outcome", "source_locator", "comparison", "independent_unit", "follow_up", "limits"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f"Outcome observation needs {field}")
        if row["id"] in ids or row["study_id"] not in sources:
            raise ValueError("Outcome IDs must be unique and study IDs must exist")
        ids.add(row["id"])
        for field, allowed in (("domain", DOMAINS), ("status", STATUSES),
                               ("comparison_design", DESIGNS), ("endpoint_hierarchy", HIERARCHIES)):
            if not isinstance(row.get(field), str) or row[field] not in allowed:
                raise ValueError(f"Outcome observation needs known {field}")
        count = row.get("n_independent_units")
        if count is not None and (type(count) is not int or count < 1):
            raise ValueError("n_independent_units must be a positive integer or null")
        if "cohort_counts" in row:
            cohorts = row["cohort_counts"]
            if not isinstance(cohorts, dict) or not cohorts:
                raise ValueError("cohort_counts must be a nonempty object")
            if any(not isinstance(name, str) or not name.strip() or type(n) is not int or n < 1
                   for name, n in cohorts.items()):
                raise ValueError("Cohort names need positive independent-unit counts")
            if count is None or sum(cohorts.values()) != count:
                raise ValueError("Disjoint cohort counts must sum to n_independent_units")
        source = sources[row["study_id"]]
        if source["stage"] == "human_case" and count not in (None, 1):
            raise ValueError("A single-patient case cannot acquire independent units from visits or assays")
        if any(key in row for key in ("stage", "model", "source_url")):
            raise ValueError("Stage, model and URL come from the source catalog, not outcome overrides")
        signal_role = row.get("signal_role", "unclear")
        if not isinstance(signal_role, str) or signal_role not in SIGNAL_ROLES:
            raise ValueError("signal_role must be benefit, harm, context or unclear")
        qualified.append({**row, "signal_role": signal_role, "stage": source["stage"], "model": source["model"],
                          "source_url": source["source_url"], "access_level": source["access_level"]})
    documented = {key: sorted({row["domain"] for row in qualified if row["study_id"] == key
                              and row["status"] != "not_assessed_in_review"}) for key in sources}
    return {"schema_version": 1, "status": "source_linked_outcome_inventory",
            "observations": qualified,
            "documented_domains_by_study": documented,
            "undocumented_domains_in_catalog": {key: sorted(DOMAINS - set(domains)) for key, domains in documented.items()},
            "observation_ids_by_role_and_status": _observation_ids_by_role_and_status(qualified),
            "functional_rescue_inferred": False, "causal_effect_estimated": False,
            "limits": ["Observation text and declared hierarchy are not authenticated by schema validation.",
                       "Undocumented domains are gaps in this catalog, not proof the source omitted an assay.",
                       "No combined efficacy, safety or evidence-quality score is calculated.",
                       "Signal role describes the declared outcome meaning, not confirmation of benefit or absence of risk. A detected harm signal is not a benefit; no detected serious adverse events is not zero risk.",
                       "Molecular changes, organ function, clinical response and durable clonal outcomes stay distinct."]}


def outcome_report(outcome_path, study_path, *, domain=None):
    document, digest = load(outcome_path)
    catalog, source_digest = load(study_path)
    studies = validate_studies(catalog)
    report = audit_outcomes(document, studies)
    if domain is not None:
        if domain not in DOMAINS:
            raise ValueError("Unknown outcome domain")
        observations_by_study = {study["id"]: {} for study in studies}
        for row in report["observations"]:
            if row["domain"] == domain:
                statuses = observations_by_study[row["study_id"]]
                statuses.setdefault(row["status"], []).append(row["id"])
        entries = []
        for study in studies:
            statuses = observations_by_study[study["id"]]
            if not statuses:
                coverage = "no_catalog_row"
            elif statuses.keys() == {"not_assessed_in_review"}:
                coverage = "explicit_review_gap"
            else:
                coverage = "source_outcome_recorded"
            entries.append({"study_id": study["id"], "stage": study["stage"],
                            "source_url": study["source_url"], "catalog_coverage": coverage,
                            "observation_ids_by_status": statuses})
        report["domain_review"] = {"domain": domain, "studies": entries}
    return {**report, "outcomes_sha256": digest, "study_catalog_sha256": source_digest}


def domain_rollup(outcome_path, study_path, *, domain=None):
    """Roll up per-domain catalog coverage without rescue inference.

    A missing row is undocumented-in-this-catalog; ``source_reports_no_signal``
    stays a distinct recorded status and never becomes "no outcome".
    """
    if domain is not None and domain not in DOMAINS:
        raise ValueError("Unknown outcome domain")
    document, digest = load(outcome_path)
    catalog, source_digest = load(study_path)
    studies = validate_studies(catalog)
    report = audit_outcomes(document, studies)
    targets = [domain] if domain is not None else sorted(DOMAINS)
    observations = [row for row in report["observations"] if row["domain"] in targets]
    entries = []
    for target in targets:
        statuses_by_study = {study["id"]: {} for study in studies}
        denominator_ids = {"recorded": [], "undocumented": []}
        for row in observations:
            if row["domain"] == target:
                statuses = statuses_by_study[row["study_id"]]
                statuses.setdefault(row["status"], []).append(row["id"])
                bucket = "undocumented" if row.get("n_independent_units") is None else "recorded"
                denominator_ids[bucket].append(row["id"])
        coverage = {}
        for study in studies:
            statuses = statuses_by_study[study["id"]]
            if not statuses:
                kind = "no_catalog_row"
            elif statuses.keys() == {"not_assessed_in_review"}:
                kind = "explicit_review_gap"
            else:
                kind = "source_outcome_recorded"
            coverage[study["id"]] = kind
        entries.append({
            "domain": target,
            "studies": len(studies),
            "source_outcome_recorded": sum(1 for kind in coverage.values()
                                           if kind == "source_outcome_recorded"),
            "explicit_review_gap": sum(1 for kind in coverage.values()
                                       if kind == "explicit_review_gap"),
            "no_catalog_row": sum(1 for kind in coverage.values() if kind == "no_catalog_row"),
            "observations_by_status": {
                status: [row["id"] for row in observations
                         if row["domain"] == target and row["status"] == status]
                for status in sorted(STATUSES)},
            "coverage_by_study": coverage,
            "observation_ids_by_independent_unit_count": denominator_ids,
        })
    return {
        "schema": "outcome-domain-rollup/1",
        "status": "source_linked_domain_coverage_rollup",
        "functional_rescue_inferred": False,
        "causal_effect_estimated": False,
        "domains": entries,
        "totals": {
            "studies": len(studies),
            "domains": len(targets),
            "observations": len(observations),
            "observations_by_independent_unit_count": {
                bucket: sum(len(entry["observation_ids_by_independent_unit_count"][bucket]) for entry in entries)
                for bucket in ("recorded", "undocumented")
            },
            "observation_ids_by_role_and_status": _observation_ids_by_role_and_status(observations),
        },
        "outcomes_sha256": digest,
        "study_catalog_sha256": source_digest,
        "limits": [
            "A missing row is undocumented in this catalog, never unmeasured in the source.",
            "source_reports_no_signal is a recorded status, distinct from a missing row and from zero risk.",
            "No combined efficacy, safety or evidence-quality score is calculated.",
        ],
    }
