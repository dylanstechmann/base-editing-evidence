"""Synthetic settlement-002 multi-site contribution emitter and 7-site crop-stress evidence gap matrix.

AI-assisted personal hobby and learning module. Grounded in the repo's
descriptive plant-agriculture rollup (``baseevidence-plant-agriculture-rollup/1``)
without altering committed catalogs, ``examples/plant-agriculture-rollup/report.json``,
or ``examples/settlement-001/*``. Evaluates explicit site-specific agronomic
evidence gaps across the 7 modeled ``settlement-002`` sites (while keeping
``deep-space-ship`` explicitly deferred) and emits ``settlement-contribution/2``
with all 9 canonical physical and labor resources honestly ``not_assessed``
(``null``) across all 7 sites (``evidence_or_dimensionless_only`` by design).

No clinical, biological, therapeutic, agronomic, agricultural field-deployment,
habitation, or guide-design readiness is claimed; ``BG-001..015`` remain
UNRESOLVED and ``sustainability`` remains ``not_assessed``.
"""

import hashlib
import json
from pathlib import Path

from baseevidence.agriculture_rollup import (
    build_agriculture_rollup,
    encode_agriculture_rollup,
)
from baseevidence.audit import load
from baseevidence.settlement import (
    CANONICAL_RESOURCES,
    DEFAULT_ROLLUP_SOURCE_REF,
    EXTENSION_SERVICE_RE,
    HEX64_RE,
    REPO_NAME,
    REQUIRED_DEPENDENCY_KEYS,
    REQUIRED_RESOURCE_KEYS,
    REQUIRED_ROLLUP_FALSE_FLAGS,
    REQUIRED_SERVICE_KEYS,
    VALID_DIRECTIONS,
    VALID_RESOURCE_STATUSES,
    VALID_SERVICE_DIRECTIONS,
    VALID_SERVICE_STATUSES,
    ZONE_ID,
    _check_safe_output_path,
    _is_nonempty_str,
    _is_valid_number,
    crop_trait_evidence_handoff,
)

SCENARIO_V2_SCHEMA = "settlement-scenario/2"
CONTRIBUTION_V2_SCHEMA = "settlement-contribution/2"
SITE_EVIDENCE_GAPS_SCHEMA = "baseevidence-site-evidence-gaps/1"
SITE_EVIDENCE_GAPS_STATUS = (
    "descriptive_multisite_crop_trait_evidence_gap_matrix_not_agronomic_or_field_efficacy_evidence"
)

DEFAULT_SCENARIO_V2_SOURCE_REF = "examples/settlement-002/scenario.json"
DEFAULT_GAPS_SOURCE_REF = "examples/settlement-002/site-evidence-gaps.json"
DEFAULT_GENERATED_BY_V2 = (
    "PYTHONPATH=src python3 -B -m baseevidence.cli emit-settlement-002 "
    "--scenario examples/settlement-002/scenario.json "
    "--out examples/settlement-002/contribution.json "
    "--gaps-out examples/settlement-002/site-evidence-gaps.json"
)

VALID_SITE_TIERS = frozenset({"priority_integrated", "comparative_exploration"})
VALID_APPLICABILITIES = frozenset({"applicable", "limited_envelope", "not_applicable"})
VALID_GAP_STATUSES = frozenset({"unassessed_in_catalog", "not_applicable_uncrewed"})

REQUIRED_SCENARIO_V2_KEYS = frozenset(
    {
        "schema",
        "scenario_id",
        "synthetic",
        "disclaimer",
        "horizon_days",
        "population",
        "resources",
        "sites",
        "deferred_sites",
        "zones",
        "services",
    }
)
REQUIRED_SITE_META_KEYS = frozenset(
    {
        "site_id",
        "title",
        "tier",
        "gravity_g",
        "atmosphere_mode",
        "resupply_mode",
        "source_fixture",
    }
)
REQUIRED_CONTRIBUTION_V2_KEYS = frozenset(
    {
        "schema",
        "scenario_id",
        "scenario_sha256",
        "repo",
        "zone_id",
        "synthetic",
        "site_profiles",
        "services",
        "dependencies",
        "gates",
        "generated_by",
    }
)
REQUIRED_SITE_PROFILE_KEYS = frozenset(
    {"site_id", "applicability", "applicability_note", "resources"}
)

REQUIRED_GAPS_FALSE_FLAGS = REQUIRED_ROLLUP_FALSE_FLAGS + (
    "human_clinical_transfer_established",
    "full_text_review_performed",
    "correction_text_fetched_locally",
    "missing_denominators_coerced_to_zero",
)
SITE_BOUNDARY_FALSE_FLAGS = (
    "confirmatory_claim_allowed",
    "agronomic_or_field_efficacy_established",
    "substitutes_for_environmental_control",
    "guide_design_or_protocol_provided",
)

SITE_STRESS_SPECS = {
    "earth-subsurface": {
        "applicability": "applicable",
        "crop_production_context": "crewed_controlled_environment_interest",
        "stressor_coverage_status": "no_catalog_study_covers_site_stressors",
        "stress_envelope_label": "enclosed LED photobiology, closed-loop humidity, and confined root-zone media",
        "applicability_note": (
            "Terrestrial 1.0 g enclosed subsurface site where base-editing-evidence provides an "
            "evidence-only literature audit boundary for crop_trait_evidence; catalog records stay "
            "abstract-only terrestrial lab/methods summaries with zero enclosed-LED/humidity "
            "agronomic trials, and all 9 physical/labor resources stay honestly not_assessed."
        ),
        "site_stressors": (
            "artificial_led_photobiology",
            "closed_loop_humidity_and_pathogen_load",
            "confined_root_zone_and_media_recycling",
        ),
        "site_specific_gaps": (
            (
                "earth-subsurface-led-photobiology",
                "controlled_environment_photobiology",
                "unassessed_in_catalog",
                "Cataloged plant studies report protoplast/T0 conversion, rice whole-genome off-target screening, "
                "and a seed-coat methods abstract without enclosed LED spectral-regime or multi-generation chamber yield trials.",
                DEFAULT_ROLLUP_SOURCE_REF,
            ),
            (
                "earth-subsurface-closed-humidity",
                "humidity_and_microbiome_stress",
                "unassessed_in_catalog",
                "Closed-loop subsurface humidity, vapor-pressure deficit, and confined pathogen/microbiome loads "
                "on edited crop lines are unassessed in this catalog and never substitute for HVAC or environmental-control engineering.",
                "data/plant_addendum.json",
            ),
        ),
    },
    "earth-underwater": {
        "applicability": "limited_envelope",
        "crop_production_context": "crewed_controlled_environment_interest",
        "stressor_coverage_status": "no_catalog_study_covers_site_stressors",
        "stress_envelope_label": "high-humidity closed-loop subsea atmosphere and interruptible umbilical utilities",
        "applicability_note": (
            "Terrestrial 1.0 g pressurized subsea habitat with high-humidity closed-loop atmosphere "
            "and interruptible surface umbilical; evidence desk supplies only abstract-only terrestrial "
            "sequence-conversion records with unassessed high-humidity closed-loop crop transfer, "
            "and all 9 physical/labor resources stay honestly not_assessed."
        ),
        "site_stressors": (
            "high_humidity_closed_loop_atmosphere",
            "pressurized_subsea_condensation_and_gas_exchange",
            "surface_umbilical_power_and_water_interruption",
        ),
        "site_specific_gaps": (
            (
                "earth-underwater-high-humidity-closed-loop",
                "closed_loop_humidity_and_pressure",
                "unassessed_in_catalog",
                "No cataloged plant study tests crop survival, stomatal gas exchange, or multi-generation trait "
                "stability under pressurized subsea high-humidity closed-loop conditions.",
                DEFAULT_ROLLUP_SOURCE_REF,
            ),
            (
                "earth-underwater-umbilical-outage",
                "environmental_control_separation",
                "unassessed_in_catalog",
                "Sequence-level plant base-editing records provide zero mitigation evidence for subsea umbilical "
                "power, dehumidification, or water interruptions (substitutes_for_environmental_control=false).",
                "data/plant_addendum.json",
            ),
        ),
    },
    "mars-subsurface": {
        "applicability": "limited_envelope",
        "crop_production_context": "crewed_controlled_environment_interest",
        "stressor_coverage_status": "no_catalog_study_covers_site_stressors",
        "stress_envelope_label": "0.38 g partial gravity, Martian regolith perchlorates, and ionizing radiation",
        "applicability_note": (
            "Martian 0.38 g subsurface habitat facing regolith perchlorates, ionizing radiation, and "
            "infrequent transfer windows; terrestrial 1.0 g protoplast/T0 base-editing abstracts do "
            "not cover Martian gravity, perchlorate toxicity, or radiation DNA-damage interaction, "
            "and all 9 physical/labor resources stay honestly not_assessed."
        ),
        "site_stressors": (
            "ionizing_cosmic_and_solar_radiation",
            "martian_regolith_perchlorates_and_salinity",
            "partial_gravity_0_38g",
        ),
        "site_specific_gaps": (
            (
                "mars-subsurface-perchlorate-substrate",
                "regolith_perchlorate_toxicity",
                "unassessed_in_catalog",
                "Catalog contains zero plant base-editing or agronomic studies evaluating regolith perchlorate "
                "toxicity, substrate salinity, or nutrient leaching in edited crop lines.",
                DEFAULT_ROLLUP_SOURCE_REF,
            ),
            (
                "mars-subsurface-radiation-and-038g",
                "partial_gravity_and_radiation_interaction",
                "unassessed_in_catalog",
                "Terrestrial 1.0 g catalog abstracts provide no evidence on 0.38 g tissue-culture regeneration, "
                "seed fertility, or interactions between Martian ionizing radiation and base-editor off-target mutation load.",
                "data/plant_addendum.json",
            ),
        ),
    },
    "moon-subsurface": {
        "applicability": "limited_envelope",
        "crop_production_context": "crewed_controlled_environment_interest",
        "stressor_coverage_status": "no_catalog_study_covers_site_stressors",
        "stress_envelope_label": "0.165 g low gravity, cosmic radiation, and lunar regolith",
        "applicability_note": (
            "Lunar 0.165 g subsurface habitat with cosmic radiation exposure and lunar regolith "
            "substrate constraints; terrestrial 1.0 g plant base-editing abstracts provide zero "
            "low-gravity, cosmic-radiation, or regolith crop-trait evidence, and all 9 physical/labor "
            "resources stay honestly not_assessed."
        ),
        "site_stressors": (
            "cosmic_radiation_and_dna_damage_interaction",
            "low_gravity_0_165g",
            "lunar_regolith_substrate_and_nutrient_scarcity",
        ),
        "site_specific_gaps": (
            (
                "moon-subsurface-low-gravity",
                "low_gravity_development_and_regeneration",
                "unassessed_in_catalog",
                "No cataloged terrestrial 1.0 g plant study evaluates 0.165 g root fluid transport, "
                "callus regeneration efficiency, or multi-generation progeny stability.",
                DEFAULT_ROLLUP_SOURCE_REF,
            ),
            (
                "moon-subsurface-cosmic-radiation-and-regolith",
                "cosmic_radiation_and_lunar_regolith",
                "unassessed_in_catalog",
                "Catalog documents neither lunar-regolith crop growth nor interaction between chronic cosmic "
                "radiation and genome-wide CBE C-to-T off-target variants reported in rice (plant-cbe-offtargets-2019).",
                "data/plant_addendum.json",
            ),
        ),
    },
    "orbital-station": {
        "applicability": "limited_envelope",
        "crop_production_context": "crewed_controlled_environment_interest",
        "stressor_coverage_status": "no_catalog_study_covers_site_stressors",
        "stress_envelope_label": "0.0 g microgravity and ionizing orbital radiation",
        "applicability_note": (
            "Microgravity (0.0 g) pressurized orbital station with ionizing radiation and strict "
            "mass/volume constraints; terrestrial 1.0 g plant base-editing abstracts contain zero "
            "microgravity or orbital-radiation crop studies, and all 9 physical/labor resources stay "
            "honestly not_assessed."
        ),
        "site_stressors": (
            "ionizing_orbital_radiation",
            "microgravity_0g_fluid_and_root_transport",
            "strict_closed_loop_mass_and_volume_envelope",
        ),
        "site_specific_gaps": (
            (
                "orbital-station-microgravity",
                "microgravity_root_and_regeneration",
                "unassessed_in_catalog",
                "No cataloged plant base-editing study tests 0.0 g capillary root-zone watering, "
                "microgravity tissue-culture regeneration, or multi-generation orbital seed production.",
                DEFAULT_ROLLUP_SOURCE_REF,
            ),
            (
                "orbital-station-ionizing-radiation",
                "orbital_radiation_mutagenesis_interaction",
                "unassessed_in_catalog",
                "Ionizing orbital radiation background and its interaction with base-editor off-target "
                "or somaclonal variants (plant-cbe-offtargets-2019) are unassessed in this catalog.",
                "data/plant_addendum.json",
            ),
        ),
    },
    "satellite-platform": {
        "applicability": "not_applicable",
        "crop_production_context": "uncrewed_no_crop_production",
        "stressor_coverage_status": "not_applicable_uncrewed",
        "stress_envelope_label": "uncrewed/tended microgravity satellite platform (no resident crop production)",
        "applicability_note": (
            "Uncrewed or periodically tended microgravity satellite platform with zero resident "
            "dietary demand and no agricultural production zone; crop_trait_evidence handoff is "
            "not_applicable here and all 9 physical/labor resources stay honestly not_assessed."
        ),
        "site_stressors": (
            "eclipse_power_cycling_and_thermal_swings",
            "microgravity_0g_uncrewed_platform",
        ),
        "site_specific_gaps": (
            (
                "satellite-platform-uncrewed-non-applicable",
                "site_scope_exclusion",
                "not_applicable_uncrewed",
                "Uncrewed or periodically tended satellite platform has no resident food-crop production zone; "
                "crop_trait_evidence is marked not_applicable and no agronomic editing requirement is imputed.",
                DEFAULT_SCENARIO_V2_SOURCE_REF,
            ),
        ),
    },
    "sky-island": {
        "applicability": "limited_envelope",
        "crop_production_context": "crewed_controlled_environment_interest",
        "stressor_coverage_status": "no_catalog_study_covers_site_stressors",
        "stress_envelope_label": "high-altitude UV radiation, wind stress, and intermittent condensation water",
        "applicability_note": (
            "High-altitude 1.0 g site exposed to elevated UV radiation, wind shear, and intermittent "
            "atmospheric condensation; terrestrial lab/methods-chapter plant base-editing abstracts "
            "provide zero high-altitude UV/wind agronomic evidence, and all 9 physical/labor "
            "resources stay honestly not_assessed."
        ),
        "site_stressors": (
            "high_altitude_uv_radiation",
            "high_altitude_wind_and_mechanical_stress",
            "intermittent_condensation_water_supply",
        ),
        "site_specific_gaps": (
            (
                "sky-island-high-altitude-uv-wind",
                "high_altitude_uv_and_wind_stress",
                "unassessed_in_catalog",
                "No cataloged plant base-editing study evaluates elevated high-altitude UV photostress, "
                "wind mechanical loading, or multi-season field-line stability in edited crops.",
                DEFAULT_ROLLUP_SOURCE_REF,
            ),
            (
                "sky-island-condensation-intermittency",
                "environmental_control_separation",
                "unassessed_in_catalog",
                "Intermittent atmospheric-condensation water supply and wind-generation lulls remain "
                "environmental-control engineering constraints; sequence-conversion records never replace "
                "water storage or enclosure engineering (substitutes_for_environmental_control=false).",
                "data/plant_addendum.json",
            ),
        ),
    },
}

SITE_EVIDENCE_GAP_LIMITS = (
    "Descriptive multi-site crop-trait evidence gap audit only; no clinical, biological, agronomic, yield, field-efficacy, or environmental-control readiness is established.",
    "A count of zero cataloged studies covering a site's physical stressors reflects only the committed catalog scope and never implies absence of external literature or zero biological risk.",
    "Undocumented denominators and addendum gap fields remain null/undocumented and are never coerced to zero or treated as independent samples.",
    "Plant catalog records remain abstract-only indexed metadata; full texts and the linked 2025 Nature Biotechnology author correction (PMID 40275090) were not fetched or reassessed locally.",
    "Zero guide RNA designs, PAM targets, transformation protocols, or dosing instructions are provided (guide_design_or_protocol_provided=false).",
    "BG-001..015 remain UNRESOLVED, sustainability remains not_assessed across all 7 sites, and integrated deep-space-ship remains deferred.",
)


def _is_positive_int(value):
    return type(value) is int and value > 0


def load_settlement_scenario_v2(scenario_path):
    """Strictly load and validate a settlement-scenario/2 JSON document and its raw SHA-256."""
    document, digest = load(scenario_path)
    missing = sorted(REQUIRED_SCENARIO_V2_KEYS - set(document.keys()))
    extra = sorted(set(document.keys()) - REQUIRED_SCENARIO_V2_KEYS)
    if missing:
        raise ValueError(f"Scenario v2 missing required keys: {', '.join(missing)}")
    if extra:
        raise ValueError(f"Scenario v2 unexpected keys: {', '.join(extra)}")
    if document.get("schema") != SCENARIO_V2_SCHEMA:
        raise ValueError(f"Scenario schema must be '{SCENARIO_V2_SCHEMA}'")
    if not _is_nonempty_str(document.get("scenario_id")):
        raise ValueError("Scenario scenario_id must be a nonempty string")
    if document.get("synthetic") is not True:
        raise ValueError("Scenario synthetic flag must be boolean true")
    if not _is_nonempty_str(document.get("disclaimer")):
        raise ValueError("Scenario disclaimer must be a nonempty string")
    if not _is_positive_int(document.get("horizon_days")):
        raise ValueError("Scenario horizon_days must be a positive integer")
    population = document.get("population")
    if not isinstance(population, dict) or not _is_positive_int(population.get("residents")):
        raise ValueError("Scenario population.residents must be a positive integer")

    resources = document.get("resources")
    if not isinstance(resources, list) or len(set(resources)) != len(resources):
        raise ValueError("Scenario resources must be a duplicate-free list")
    missing_resources = [res for res in CANONICAL_RESOURCES if res not in resources]
    if missing_resources:
        raise ValueError(f"Scenario missing canonical resources: {', '.join(missing_resources)}")

    sites = document.get("sites")
    if not isinstance(sites, list) or not sites:
        raise ValueError("Scenario sites must be a nonempty list")
    seen_sites = set()
    for idx, site in enumerate(sites):
        if not isinstance(site, dict) or set(site.keys()) != REQUIRED_SITE_META_KEYS:
            raise ValueError(
                f"Scenario sites[{idx}] must have exact keys {sorted(REQUIRED_SITE_META_KEYS)}"
            )
        sid = site["site_id"]
        if not _is_nonempty_str(sid) or sid in seen_sites:
            raise ValueError(f"Scenario sites[{idx}] has invalid or duplicate site_id {sid!r}")
        seen_sites.add(sid)
        if site["tier"] not in VALID_SITE_TIERS:
            raise ValueError(f"Scenario sites[{idx}].tier invalid: {site['tier']!r}")
        if not _is_valid_number(site["gravity_g"]):
            raise ValueError(f"Scenario sites[{idx}].gravity_g must be a finite non-negative number")
        for key in ("title", "atmosphere_mode", "resupply_mode", "source_fixture"):
            if not _is_nonempty_str(site[key]):
                raise ValueError(f"Scenario sites[{idx}].{key} must be a nonempty string")

    deferred = document.get("deferred_sites")
    if not isinstance(deferred, list):
        raise ValueError("Scenario deferred_sites must be a list")
    for idx, item in enumerate(deferred):
        if not isinstance(item, dict):
            raise ValueError(f"Scenario deferred_sites[{idx}] must be an object")
        for key in ("site_id", "status", "boundary_ref", "reason"):
            if not _is_nonempty_str(item.get(key)):
                raise ValueError(f"Scenario deferred_sites[{idx}].{key} must be a nonempty string")

    zones = document.get("zones")
    if not isinstance(zones, list) or not zones:
        raise ValueError("Scenario zones must be a nonempty list")
    zone_map = {}
    for zone in zones:
        if not isinstance(zone, dict) or not _is_nonempty_str(zone.get("zone_id")):
            raise ValueError("Every scenario zone must be an object with a nonempty zone_id")
        repos = zone.get("repos")
        if not isinstance(repos, list) or not repos or not all(_is_nonempty_str(r) for r in repos):
            raise ValueError(f"Scenario zone '{zone['zone_id']}' must list nonempty repos")
        zone_map[zone["zone_id"]] = list(repos)
    if ZONE_ID not in zone_map or REPO_NAME not in zone_map[ZONE_ID]:
        raise ValueError(f"Scenario must map zone '{ZONE_ID}' to repo '{REPO_NAME}'")

    services = document.get("services")
    if not isinstance(services, list) or not services:
        raise ValueError("Scenario services must be a nonempty list")
    service_ids = {
        svc["service_id"]
        for svc in services
        if isinstance(svc, dict) and _is_nonempty_str(svc.get("service_id"))
    }
    for required_service in ("crop_trait_evidence", "evidence_desk", "crew_training"):
        if required_service not in service_ids:
            raise ValueError(f"Scenario missing required canonical service '{required_service}'")

    return document, digest


def _load_or_build_rollup(
    *,
    outcomes_path=None,
    studies_path=None,
    plant_addendum_path=None,
    rollup_report_path=None,
):
    if outcomes_path is not None and studies_path is not None:
        rollup = build_agriculture_rollup(
            outcomes_path,
            studies_path,
            plant_addendum_path=plant_addendum_path,
        )
        encoded_rollup = encode_agriculture_rollup(rollup)
        rollup_sha256 = hashlib.sha256(encoded_rollup).hexdigest()
        if rollup_report_path is not None:
            snapshot_path = Path(rollup_report_path)
            _, snapshot_sha256 = load(snapshot_path)
            if snapshot_path.read_bytes() != encoded_rollup:
                raise ValueError(
                    "Committed plant-agriculture rollup snapshot does not match freshly computed catalog rollup "
                    f"(snapshot sha256={snapshot_sha256}, computed sha256={rollup_sha256})"
                )
        return rollup, rollup_sha256
    if outcomes_path is None and studies_path is None and rollup_report_path is not None:
        return load(rollup_report_path)
    raise ValueError("Provide both outcomes_path and studies_path, or provide rollup_report_path alone")


def _catalog_baseline_gap_entry(site_id, handoff, rollup_source_ref):
    counts = handoff["study_counts"]
    cats = handoff["evidence_categories"]
    missing_n = cats["missing_count"]["observations"]
    reported_n = cats["reported_count"]["observations"]
    no_signal_n = cats["reported_no_signal"]["observations"]
    obs_total = counts["plant_observations"]
    undoc_fields = counts["denominator_gap_count_fields_undocumented"]
    doc_fields = counts["denominator_gap_count_fields_documented"]
    pmids = counts["correction_pmids"]

    if undoc_fields is not None:
        addendum_text = (
            f"{undoc_fields} undocumented addendum denominator-gap count fields "
            f"({doc_fields} documented; null fields never coerced to zero)"
        )
    else:
        addendum_text = "no plant addendum supplied (addendum-derived denominator-gap fields stay null)"
    pmid_text = (
        f"; linked author correction PMID {', '.join(pmids)} remains unfetched locally"
        if pmids
        else ""
    )
    return {
        "gap_id": f"{site_id}-catalog-denominators-and-errata",
        "category": "catalog_denominator_and_errata_gap",
        "status": "unassessed_in_catalog",
        "description": (
            f"Baseline plant catalog remains abstract-only and denominator-limited: "
            f"{missing_n}/{obs_total} observations in missing_count "
            f"({reported_n} reported_count, {no_signal_n} reported_no_signal), "
            f"{addendum_text}{pmid_text}."
        ),
        "catalog_limit_ref": rollup_source_ref,
    }


def validate_site_evidence_gaps(matrix, scenario, expected_scenario_sha256):
    """Validate a baseevidence-site-evidence-gaps/1 document against its scenario."""
    errors = []
    if not isinstance(matrix, dict):
        return ["site evidence gap matrix must be a JSON object"]

    if matrix.get("schema") != SITE_EVIDENCE_GAPS_SCHEMA:
        errors.append(f"schema must be '{SITE_EVIDENCE_GAPS_SCHEMA}'")
    if matrix.get("status") != SITE_EVIDENCE_GAPS_STATUS:
        errors.append(f"status must be '{SITE_EVIDENCE_GAPS_STATUS}'")
    if matrix.get("scenario_id") != scenario["scenario_id"]:
        errors.append(f"scenario_id must match '{scenario['scenario_id']}'")
    if matrix.get("scenario_sha256") != expected_scenario_sha256:
        errors.append("scenario_sha256 does not match loaded scenario bytes")
    if matrix.get("synthetic") is not True:
        errors.append("synthetic must be boolean true")
    if matrix.get("descriptive_only") is not True:
        errors.append("descriptive_only must be boolean true")
    for flag in REQUIRED_GAPS_FALSE_FLAGS:
        if matrix.get(flag) is not False:
            errors.append(f"{flag} must be boolean false")

    provenance = matrix.get("provenance")
    if not isinstance(provenance, dict):
        errors.append("provenance must be an object")
    else:
        if not isinstance(provenance.get("rollup_sha256"), str) or not HEX64_RE.fullmatch(
            provenance["rollup_sha256"]
        ):
            errors.append("provenance.rollup_sha256 must be a lowercase 64-hex SHA-256")
        if not _is_nonempty_str(provenance.get("rollup_source_ref")):
            errors.append("provenance.rollup_source_ref must be a nonempty string")

    expected_site_ids = sorted(s["site_id"] for s in scenario["sites"])
    sites = matrix.get("sites")
    if not isinstance(sites, list):
        errors.append("sites must be a list")
    else:
        actual_ids = [item.get("site_id") for item in sites if isinstance(item, dict)]
        if actual_ids != expected_site_ids:
            errors.append(
                f"sites must cover all {len(expected_site_ids)} scenario sites sorted by site_id; "
                f"expected {expected_site_ids}, got {actual_ids}"
            )
        seen_gap_ids = set()
        for idx, item in enumerate(sites):
            prefix = f"sites[{idx}]"
            if not isinstance(item, dict):
                errors.append(f"{prefix} must be an object")
                continue
            if item.get("applicability") not in VALID_APPLICABILITIES:
                errors.append(f"{prefix}.applicability invalid: {item.get('applicability')!r}")
            if not _is_nonempty_str(item.get("applicability_note")):
                errors.append(f"{prefix}.applicability_note must be a nonempty string")
            stressors = item.get("site_stressors")
            if not isinstance(stressors, list) or not stressors or not all(_is_nonempty_str(s) for s in stressors):
                errors.append(f"{prefix}.site_stressors must be a nonempty list of strings")
            bflags = item.get("boundary_flags")
            if not isinstance(bflags, dict):
                errors.append(f"{prefix}.boundary_flags must be an object")
            else:
                if bflags.get("descriptive_only") is not True:
                    errors.append(f"{prefix}.boundary_flags.descriptive_only must be true")
                for flag in SITE_BOUNDARY_FALSE_FLAGS:
                    if bflags.get(flag) is not False:
                        errors.append(f"{prefix}.boundary_flags.{flag} must be false")
            gaps = item.get("evidence_gaps")
            if not isinstance(gaps, list) or not gaps:
                errors.append(f"{prefix}.evidence_gaps must be a nonempty list")
            else:
                for gidx, gap in enumerate(gaps):
                    if not isinstance(gap, dict):
                        errors.append(f"{prefix}.evidence_gaps[{gidx}] must be an object")
                        continue
                    gid = gap.get("gap_id")
                    if not _is_nonempty_str(gid) or gid in seen_gap_ids:
                        errors.append(f"{prefix}.evidence_gaps[{gidx}].gap_id invalid or duplicate: {gid!r}")
                    else:
                        seen_gap_ids.add(gid)
                    if gap.get("status") not in VALID_GAP_STATUSES:
                        errors.append(f"{prefix}.evidence_gaps[{gidx}].status invalid: {gap.get('status')!r}")
                    for key in ("category", "description", "catalog_limit_ref"):
                        if not _is_nonempty_str(gap.get(key)):
                            errors.append(f"{prefix}.evidence_gaps[{gidx}].{key} must be nonempty")

    summary = matrix.get("summary")
    if not isinstance(summary, dict):
        errors.append("summary must be an object")
    else:
        if summary.get("total_sites") != len(expected_site_ids):
            errors.append(f"summary.total_sites must equal {len(expected_site_ids)}")
        if summary.get("sites_with_established_agronomic_efficacy") != 0:
            errors.append("summary.sites_with_established_agronomic_efficacy must be 0")
        if summary.get("sustainability") != "not_assessed":
            errors.append("summary.sustainability must be 'not_assessed'")

    return errors


def _build_site_evidence_gaps_from_loaded(
    scenario,
    scenario_sha256,
    handoff,
    *,
    rollup_source_ref=DEFAULT_ROLLUP_SOURCE_REF,
):
    counts = handoff["study_counts"]
    cats = handoff["evidence_categories"]
    site_entries = []
    app_counts = {"applicable": 0, "limited_envelope": 0, "not_applicable": 0}
    total_gaps = 0
    crewed_sites = 0

    for site_meta in sorted(scenario["sites"], key=lambda item: item["site_id"]):
        site_id = site_meta["site_id"]
        if site_id not in SITE_STRESS_SPECS:
            raise ValueError(f"Unsupported settlement-002 site_id without evidence-gap profile: {site_id!r}")
        spec = SITE_STRESS_SPECS[site_id]
        app = spec["applicability"]
        app_counts[app] += 1
        is_crewed = app != "not_applicable"
        if is_crewed:
            crewed_sites += 1

        gaps = [
            {
                "gap_id": gid,
                "category": category,
                "status": status,
                "description": description,
                "catalog_limit_ref": (
                    rollup_source_ref if limit_ref == DEFAULT_ROLLUP_SOURCE_REF else limit_ref
                ),
            }
            for gid, category, status, description, limit_ref in spec["site_specific_gaps"]
        ]
        if is_crewed:
            gaps.append(_catalog_baseline_gap_entry(site_id, handoff, rollup_source_ref))
        total_gaps += len(gaps)

        site_entries.append(
            {
                "site_id": site_id,
                "title": site_meta["title"],
                "tier": site_meta["tier"],
                "gravity_g": site_meta["gravity_g"],
                "atmosphere_mode": site_meta["atmosphere_mode"],
                "resupply_mode": site_meta["resupply_mode"],
                "applicability": app,
                "applicability_note": spec["applicability_note"],
                "crop_production_context": spec["crop_production_context"],
                "stress_envelope_label": spec["stress_envelope_label"],
                "site_stressors": sorted(spec["site_stressors"]),
                "catalog_coverage": {
                    "catalog_plant_studies_evaluated": counts["plant_studies"],
                    "catalog_studies_covering_site_stressors": 0,
                    "stressor_coverage_status": spec["stressor_coverage_status"],
                    "external_literature_exhaustiveness": "not_assessed",
                    "catalog_observations_reported_count": cats["reported_count"]["observations"],
                    "catalog_observations_missing_count": cats["missing_count"]["observations"],
                    "catalog_observations_reported_no_signal": cats["reported_no_signal"]["observations"],
                    "addendum_undocumented_denominator_gap_fields": counts[
                        "denominator_gap_count_fields_undocumented"
                    ],
                    "linked_correction_unfetched_pmids": list(counts["correction_pmids"]),
                },
                "evidence_gaps": gaps,
                "boundary_flags": {
                    "descriptive_only": True,
                    **{flag: False for flag in SITE_BOUNDARY_FALSE_FLAGS},
                },
            }
        )

    matrix = {
        "schema": SITE_EVIDENCE_GAPS_SCHEMA,
        "status": SITE_EVIDENCE_GAPS_STATUS,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha256,
        "synthetic": True,
        "descriptive_only": True,
        **{flag: False for flag in REQUIRED_GAPS_FALSE_FLAGS},
        "provenance": dict(handoff["provenance"]),
        "catalog_baseline": {
            "plant_studies": counts["plant_studies"],
            "plant_study_ids": list(counts["plant_study_ids"]),
            "plant_observations": counts["plant_observations"],
            "count_categories": {
                "missing_count": cats["missing_count"]["observations"],
                "reported_count": cats["reported_count"]["observations"],
                "reported_no_signal": cats["reported_no_signal"]["observations"],
            },
            "addendum_entries": counts["addendum_entries"],
            "correction_links": counts["correction_links"],
            "correction_pmids": list(counts["correction_pmids"]),
            "plant_studies_with_correction_link": list(counts["plant_studies_with_correction_link"]),
            "denominator_gap_count_fields_documented": counts["denominator_gap_count_fields_documented"],
            "denominator_gap_count_fields_undocumented": counts["denominator_gap_count_fields_undocumented"],
            "catalog_gravity_context": "terrestrial_1g_laboratory_and_methods_abstracts_only",
            "cross_repo_repositories": list(handoff["cross_repo_repositories"]),
        },
        "deferred_sites": [dict(item) for item in scenario["deferred_sites"]],
        "summary": {
            "total_sites": len(site_entries),
            "applicability_counts": app_counts,
            "crewed_sites_with_crop_evidence_gaps": crewed_sites,
            "sites_with_catalog_stressor_coverage": 0,
            "sites_with_established_agronomic_efficacy": 0,
            "total_explicit_evidence_gaps": total_gaps,
            "bg_gates_status": "BG-001..015 UNRESOLVED",
            "sustainability": "not_assessed",
        },
        "sites": site_entries,
        "limits": list(SITE_EVIDENCE_GAP_LIMITS),
    }

    errors = validate_site_evidence_gaps(matrix, scenario, scenario_sha256)
    if errors:
        raise ValueError("Built site evidence gap matrix failed validation: " + "; ".join(errors))
    return matrix


def build_site_evidence_gaps(
    scenario_path,
    *,
    outcomes_path=None,
    studies_path=None,
    plant_addendum_path=None,
    rollup_report_path=None,
    rollup_source_ref=DEFAULT_ROLLUP_SOURCE_REF,
):
    """Build a validated 7-site crop-stress trait evidence gap matrix from committed catalogs."""
    scenario, scenario_sha256 = load_settlement_scenario_v2(scenario_path)
    rollup, rollup_sha256 = _load_or_build_rollup(
        outcomes_path=outcomes_path,
        studies_path=studies_path,
        plant_addendum_path=plant_addendum_path,
        rollup_report_path=rollup_report_path,
    )
    handoff = crop_trait_evidence_handoff(
        rollup,
        rollup_sha256=rollup_sha256,
        rollup_source_ref=rollup_source_ref,
    )
    return _build_site_evidence_gaps_from_loaded(
        scenario,
        scenario_sha256,
        handoff,
        rollup_source_ref=rollup_source_ref,
    )


def _site_not_assessed_resources(site_entry, rollup_source_ref, gaps_source_ref):
    """Declare all 9 canonical resources honestly as not_assessed (null) for one site."""
    site_id = site_entry["site_id"]
    envelope = site_entry["stress_envelope_label"]
    is_uncrewed = site_entry["applicability"] == "not_applicable"

    if is_uncrewed:
        specs = (
            (
                "electricity_kwh_per_day",
                f"Uncrewed/tended site '{site_id}' ({envelope}); base-editing-evidence is a software-only evidence desk without electrical load models (not_assessed, never imputed).",
                gaps_source_ref,
            ),
            (
                "water_l_per_day",
                f"Uncrewed/tended site '{site_id}'; no agricultural water or wet-lab demand is modeled in base-editing-evidence (substitutes_for_environmental_control=false; never imputed).",
                gaps_source_ref,
            ),
            (
                "floor_area_m2",
                f"Uncrewed/tended site '{site_id}'; software-only evidence desk models no physical facility or laboratory floor area (never imputed).",
                "README.md",
            ),
            (
                "crew_hours_per_day",
                f"Uncrewed/tended site '{site_id}'; base-editing-evidence has no daily crew curation-hours model and assigns no crew hours here (never imputed).",
                "examples/coverage-audit/report.json",
            ),
            (
                "robot_hours_per_day",
                f"Uncrewed/tended site '{site_id}'; software evidence desk does not allocate or schedule robot labor hours (never imputed).",
                "README.md",
            ),
            (
                "drone_flight_minutes_per_day",
                f"Uncrewed/tended site '{site_id}'; evidence desk models no aerial or microgravity drone flight time (never imputed).",
                "data/plant_addendum.json",
            ),
            (
                "oxygen_kg_per_day",
                f"Uncrewed/tended site '{site_id}'; no crew occupancy or plant gas-exchange rate is modeled in base-editing-evidence (never imputed).",
                gaps_source_ref,
            ),
            (
                "consumables_kg_per_day",
                f"Uncrewed/tended site '{site_id}'; no guide RNAs, reagents, or wet-lab consumables are designed or budgeted (guide_design_or_protocol_provided=false).",
                "data/plant_addendum.json",
            ),
            (
                "food_kcal_per_day",
                f"Uncrewed/tended site '{site_id}' has no resident crop production and base-editing-evidence models neither dietary demand nor caloric food supply (agronomic_or_field_efficacy_established=false).",
                gaps_source_ref,
            ),
        )
    else:
        specs = (
            (
                "electricity_kwh_per_day",
                f"Evidence-only software audit for '{site_id}' ({envelope}); no wet-lab bench, sequencing instrument, or growth-chamber electrical load is modeled in base-editing-evidence (never imputed).",
                rollup_source_ref,
            ),
            (
                "water_l_per_day",
                f"Catalog evidence-gap audit for '{site_id}' (substitutes_for_environmental_control=false); no irrigation, tissue-culture, or wet-lab water demand is modeled here (never imputed).",
                gaps_source_ref,
            ),
            (
                "floor_area_m2",
                f"Software-only evidence desk for '{site_id}'; no physical laboratory, growth-room, or archive floor area is modeled in this repository (never imputed).",
                "README.md",
            ),
            (
                "crew_hours_per_day",
                f"For '{site_id}', this repository audits 23 study cards, 54 observations, and 20 receipts structurally without a daily curation-hours or time-motion model; daily crew hours stay not_assessed rather than imputed.",
                "examples/coverage-audit/report.json",
            ),
            (
                "robot_hours_per_day",
                f"Evidence desk for '{site_id}' runs read-only software audits and does not allocate or schedule humanoid robot labor hours (never imputed).",
                "README.md",
            ),
            (
                "drone_flight_minutes_per_day",
                f"Evidence desk for '{site_id}' models no aerial survey or screenhouse drone flight time; plant records stay abstract-only literature metadata (never imputed).",
                "data/plant_addendum.json",
            ),
            (
                "oxygen_kg_per_day",
                f"No crew occupancy or growth-chamber gas-exchange rate is modeled for '{site_id}' in base-editing-evidence; oxygen demand and release stay unassessed (never imputed).",
                rollup_source_ref,
            ),
            (
                "consumables_kg_per_day",
                f"No guide RNAs, reagents, transformation media, or wet-lab consumables are designed or budgeted for '{site_id}' (guide_design_or_protocol_provided=false); consumables mass stays not_assessed.",
                "data/plant_addendum.json",
            ),
            (
                "food_kcal_per_day",
                f"Plant base-editing records for '{site_id}' ({envelope}) are abstract-only molecular/method evidence (agronomic_or_field_efficacy_established=false) and model neither dietary demand nor caloric food supply; food production stays in the separate farm zone and is never imputed.",
                gaps_source_ref,
            ),
        )

    return [
        {
            "resource": resource,
            "direction": "demand",
            "value": None,
            "status": "not_assessed",
            "basis": basis,
            "source_ref": source_ref,
        }
        for resource, basis, source_ref in specs
    ]


def validate_settlement_multisite_contribution(
    contribution,
    scenario,
    expected_scenario_sha256,
    *,
    require_all_not_assessed=False,
):
    """Validate a settlement-contribution/2 object against its loaded settlement-scenario/2."""
    errors = []
    if not isinstance(contribution, dict):
        return ["contribution root must be a JSON object"]

    keys = set(contribution.keys())
    missing = sorted(REQUIRED_CONTRIBUTION_V2_KEYS - keys)
    extra = sorted(keys - REQUIRED_CONTRIBUTION_V2_KEYS)
    if missing:
        errors.append(f"missing required top-level keys: {', '.join(missing)}")
    if extra:
        errors.append(f"unexpected top-level keys: {', '.join(extra)}")

    if contribution.get("schema") != CONTRIBUTION_V2_SCHEMA:
        errors.append(f"schema must be '{CONTRIBUTION_V2_SCHEMA}'")
    if contribution.get("scenario_id") != scenario["scenario_id"]:
        errors.append(f"scenario_id must match '{scenario['scenario_id']}'")
    sha = contribution.get("scenario_sha256")
    if not isinstance(sha, str) or not HEX64_RE.fullmatch(sha):
        errors.append("scenario_sha256 must be a lowercase 64-hex SHA-256")
    elif sha != expected_scenario_sha256:
        errors.append("scenario_sha256 does not match loaded scenario bytes")
    if contribution.get("synthetic") is not True:
        errors.append("synthetic must be boolean true")

    zone_map = {z["zone_id"]: set(z["repos"]) for z in scenario["zones"]}
    zone_id = contribution.get("zone_id")
    repo = contribution.get("repo")
    if zone_id not in zone_map:
        errors.append(f"zone_id {zone_id!r} is not declared in scenario.zones")
    elif repo not in zone_map[zone_id]:
        errors.append(f"repo {repo!r} is not listed under zone {zone_id!r}")
    if not _is_nonempty_str(contribution.get("generated_by")):
        errors.append("generated_by must be a nonempty string")

    expected_site_ids = sorted(s["site_id"] for s in scenario["sites"])
    expected_site_set = set(expected_site_ids)
    canonical_resources = list(scenario["resources"])
    canonical_res_set = set(canonical_resources)

    site_profiles = contribution.get("site_profiles")
    if not isinstance(site_profiles, list):
        errors.append("site_profiles must be a list")
    else:
        seen_sites = []
        for idx, sp in enumerate(site_profiles):
            sp_prefix = f"site_profiles[{idx}]"
            if not isinstance(sp, dict):
                errors.append(f"{sp_prefix} must be an object")
                continue
            sp_keys = set(sp.keys())
            smissing = sorted(REQUIRED_SITE_PROFILE_KEYS - sp_keys)
            sextra = sorted(sp_keys - REQUIRED_SITE_PROFILE_KEYS)
            if smissing:
                errors.append(f"{sp_prefix} missing keys: {', '.join(smissing)}")
            if sextra:
                errors.append(f"{sp_prefix} unexpected keys: {', '.join(sextra)}")
            sid = sp.get("site_id")
            if sid not in expected_site_set:
                errors.append(f"{sp_prefix}.site_id {sid!r} is not declared in scenario.sites")
            elif sid in seen_sites:
                errors.append(f"{sp_prefix} duplicates site_id {sid!r}")
            else:
                seen_sites.append(sid)
            if sp.get("applicability") not in VALID_APPLICABILITIES:
                errors.append(
                    f"{sp_prefix}.applicability must be one of {sorted(VALID_APPLICABILITIES)}"
                )
            if not _is_nonempty_str(sp.get("applicability_note")):
                errors.append(f"{sp_prefix}.applicability_note must be a nonempty string")

            resources = sp.get("resources")
            if not isinstance(resources, list):
                errors.append(f"{sp_prefix}.resources must be a list")
                continue
            seen_res = set()
            seen_pairs = set()
            for ridx, entry in enumerate(resources):
                ep = f"{sp_prefix}.resources[{ridx}]"
                if not isinstance(entry, dict) or set(entry.keys()) != REQUIRED_RESOURCE_KEYS:
                    errors.append(f"{ep} must have exact keys {sorted(REQUIRED_RESOURCE_KEYS)}")
                    continue
                res = entry["resource"]
                direction = entry["direction"]
                status = entry["status"]
                value = entry["value"]
                if res not in canonical_res_set:
                    errors.append(f"{ep}.resource {res!r} not in scenario.resources")
                else:
                    seen_res.add(res)
                if direction not in VALID_DIRECTIONS:
                    errors.append(f"{ep}.direction must be 'demand' or 'supply'")
                else:
                    pair = (res, direction)
                    if pair in seen_pairs:
                        errors.append(f"{ep} duplicates {pair}")
                    seen_pairs.add(pair)
                if status not in VALID_RESOURCE_STATUSES:
                    errors.append(f"{ep}.status invalid: {status!r}")
                elif require_all_not_assessed and status != "not_assessed":
                    errors.append(f"{ep}.status must be 'not_assessed' for evidence_or_dimensionless_only repo")
                elif status == "not_assessed":
                    if value is not None:
                        errors.append(f"{ep}.value must be null when status is 'not_assessed'")
                elif not _is_valid_number(value):
                    errors.append(f"{ep}.value must be a finite non-negative number")
                if not _is_nonempty_str(entry["basis"]):
                    errors.append(f"{ep}.basis must be nonempty")
                if not _is_nonempty_str(entry["source_ref"]):
                    errors.append(f"{ep}.source_ref must be nonempty")
            missing_res = [r for r in canonical_resources if r not in seen_res]
            if missing_res:
                errors.append(f"{sp_prefix}.resources missing canonical entries: {', '.join(missing_res)}")

        if seen_sites != expected_site_ids:
            errors.append(
                f"site_profiles must cover all {len(expected_site_ids)} sites sorted by site_id; "
                f"expected {expected_site_ids}, got {seen_sites}"
            )

    canonical_services = {s["service_id"] for s in scenario["services"]}
    services = contribution.get("services")
    seen_svcs = set()
    if not isinstance(services, list):
        errors.append("services must be a list")
    else:
        for idx, entry in enumerate(services):
            if not isinstance(entry, dict) or set(entry.keys()) != REQUIRED_SERVICE_KEYS:
                errors.append(f"services[{idx}] must have exact keys {sorted(REQUIRED_SERVICE_KEYS)}")
                continue
            sid = entry["service_id"]
            if not isinstance(sid, str) or (sid not in canonical_services and not EXTENSION_SERVICE_RE.match(sid)):
                errors.append(f"services[{idx}].service_id {sid!r} is invalid")
            if entry["direction"] not in VALID_SERVICE_DIRECTIONS:
                errors.append(f"services[{idx}].direction must be 'provides' or 'needs'")
            czone = entry["counterpart_zone"]
            if czone is not None and czone not in zone_map:
                errors.append(f"services[{idx}].counterpart_zone {czone!r} is not a declared zone_id")
            if entry["status"] not in VALID_SERVICE_STATUSES:
                errors.append(f"services[{idx}].status {entry['status']!r} is invalid")
            if not _is_nonempty_str(entry["description"]):
                errors.append(f"services[{idx}].description must be nonempty")
            key = (sid, entry["direction"], czone)
            if key in seen_svcs:
                errors.append(f"services[{idx}] duplicates {key}")
            seen_svcs.add(key)

    dependencies = contribution.get("dependencies")
    seen_deps = set()
    if not isinstance(dependencies, list):
        errors.append("dependencies must be a list")
    else:
        for idx, entry in enumerate(dependencies):
            if not isinstance(entry, dict) or set(entry.keys()) != REQUIRED_DEPENDENCY_KEYS:
                errors.append(f"dependencies[{idx}] must have exact keys {sorted(REQUIRED_DEPENDENCY_KEYS)}")
                continue
            if not _is_nonempty_str(entry["on_repo"]) or not _is_nonempty_str(entry["reason"]):
                errors.append(f"dependencies[{idx}] requires nonempty on_repo and reason")
            pair = (entry["on_repo"], entry["reason"])
            if pair in seen_deps:
                errors.append(f"dependencies[{idx}] duplicates {pair}")
            seen_deps.add(pair)

    gates = contribution.get("gates")
    if not isinstance(gates, list) or not all(_is_nonempty_str(g) for g in gates):
        errors.append("gates must be a list of nonempty strings")
    elif len(set(gates)) != len(gates):
        errors.append("gates must not contain duplicates")

    return errors


def encode_canonical_json(document):
    """Encode a JSON document as canonical UTF-8 LF JSON bytes with sorted keys."""
    return (
        json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        + "\n"
    ).encode("utf-8")


def build_settlement_multisite_bundle(
    scenario_path,
    *,
    outcomes_path=None,
    studies_path=None,
    plant_addendum_path=None,
    rollup_report_path=None,
    rollup_source_ref=DEFAULT_ROLLUP_SOURCE_REF,
    gaps_source_ref=DEFAULT_GAPS_SOURCE_REF,
    generated_by=DEFAULT_GENERATED_BY_V2,
):
    """Build validated (settlement-contribution/2, baseevidence-site-evidence-gaps/1) documents."""
    scenario, scenario_sha256 = load_settlement_scenario_v2(scenario_path)
    rollup, rollup_sha256 = _load_or_build_rollup(
        outcomes_path=outcomes_path,
        studies_path=studies_path,
        plant_addendum_path=plant_addendum_path,
        rollup_report_path=rollup_report_path,
    )
    handoff = crop_trait_evidence_handoff(
        rollup,
        rollup_sha256=rollup_sha256,
        rollup_source_ref=rollup_source_ref,
    )
    gaps_matrix = _build_site_evidence_gaps_from_loaded(
        scenario,
        scenario_sha256,
        handoff,
        rollup_source_ref=rollup_source_ref,
    )
    gaps_sha256 = hashlib.sha256(encode_canonical_json(gaps_matrix)).hexdigest()

    site_profiles = [
        {
            "site_id": entry["site_id"],
            "applicability": entry["applicability"],
            "applicability_note": entry["applicability_note"],
            "resources": _site_not_assessed_resources(entry, rollup_source_ref, gaps_source_ref),
        }
        for entry in gaps_matrix["sites"]
    ]
    site_profiles.sort(key=lambda sp: sp["site_id"])

    summary = gaps_matrix["summary"]
    app_counts = summary["applicability_counts"]
    correction_pmids = handoff["study_counts"]["correction_pmids"]
    pmid_note = f" (including PMID {', '.join(correction_pmids)})" if correction_pmids else ""

    crop_service_desc = (
        f"{handoff['service_description']} "
        f"Multi-site crop-stress evidence gap matrix pinned to {gaps_source_ref} "
        f"(sha256={gaps_sha256}): {summary['total_sites']} modeled sites "
        f"({app_counts['applicable']} applicable, {app_counts['limited_envelope']} limited_envelope, "
        f"{app_counts['not_applicable']} not_applicable), "
        f"{summary['total_explicit_evidence_gaps']} explicit site/catalog evidence gaps, "
        f"{summary['sites_with_catalog_stressor_coverage']}/{summary['total_sites']} sites covered by cataloged stressor trials."
    )

    gaps_gate = (
        f"7-site crop-stress trait evidence gap matrix pinned to {gaps_source_ref} "
        f"(sha256={gaps_sha256}; applicable={app_counts['applicable']}, "
        f"limited_envelope={app_counts['limited_envelope']}, not_applicable={app_counts['not_applicable']}, "
        f"explicit_gaps={summary['total_explicit_evidence_gaps']}): "
        f"0/{handoff['study_counts']['plant_studies']} cataloged terrestrial plant studies test enclosed-LED, subsea high-humidity, lunar 0.165 g/regolith, "
        "Martian 0.38 g/perchlorate, orbital microgravity/radiation, or high-altitude UV/wind stress envelopes; "
        "descriptive_only=true, confirmatory_claim_allowed=false, agronomic_or_field_efficacy_established=false, "
        "substitutes_for_environmental_control=false, guide_design_or_protocol_provided=false."
    )

    contribution = {
        "schema": CONTRIBUTION_V2_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha256,
        "repo": REPO_NAME,
        "zone_id": ZONE_ID,
        "synthetic": True,
        "site_profiles": site_profiles,
        "services": [
            {
                "service_id": "crop_trait_evidence",
                "direction": "provides",
                "counterpart_zone": "farm",
                "status": "evidence_only",
                "description": crop_service_desc,
            },
            {
                "service_id": "evidence_desk",
                "direction": "needs",
                "counterpart_zone": "medical-research",
                "status": "evidence_only",
                "description": (
                    "Needs cross-study Research Desk catalog indexing, SHA-256 byte-custody "
                    "verification, and availability-status separation via export-desk-receipt "
                    "(baseevidence-desk-receipt/1) and pinned rollup/site-gap snapshots; link-only "
                    "custody without importing external clinical or rejuvenation claims."
                ),
            },
            {
                "service_id": "crew_training",
                "direction": "needs",
                "counterpart_zone": "training-center",
                "status": "planned",
                "description": (
                    "Planned multi-site evidence-scope literacy modules separating classical ABE/CBE "
                    "conversion chemistry, nested cell-count denominators, missing catalog rows vs. "
                    "source-reported no-signal findings, off-Earth/subsea/high-altitude agronomic evidence gaps, "
                    f"and linked correction identifiers{pmid_note}; no guide design or wet-lab protocol training."
                ),
            },
        ],
        "dependencies": [
            {
                "on_repo": "habitat-resource-sandbox",
                "reason": (
                    f"Provides the canonical settlement-scenario/2 7-site contract (sha256={scenario_sha256}) "
                    "and multi-site balance ledger; habitat resource modeling stays separate "
                    "(separate_habitat_resource_domain) and deep-space-ship stays deferred."
                ),
            },
            {
                "on_repo": "regen-workbench",
                "reason": (
                    "Hosts the medical-research Research Desk (evidence_desk) for cross-study "
                    "SHA-256 receipt custody and read-only card vendoring; no external scores "
                    "or clinical claims are imported."
                ),
            },
            {
                "on_repo": "rural-florida-agriculture",
                "reason": (
                    "Downstream farm consumer of link-only crop_trait_evidence boundary rollups and "
                    "7-site evidence-gap matrices; crop energy, water, and environmental-control models "
                    "remain separate (separate_environmental_control_domain)."
                ),
            },
            {
                "on_repo": "uniStemCourseSimulators",
                "reason": (
                    "Planned crew_training counterpart tracking shared citation identifiers"
                    f"{pmid_note} and multi-site evidence-scope boundaries as link-only references; "
                    "no course text or rubrics are imported."
                ),
            },
        ],
        "gates": [
            "Owner review and approval of synthetic settlement-002 7-site contribution pending; AI-assisted personal hobby and learning artifact only.",
            "BG-001..015 remain UNRESOLVED (human authority required); sustainability remains not_assessed across all 7 modeled sites; integrated deep-space-ship remains deferred pending examples/spaceship-concept-boundary.json.",
            "No clinical, biological, therapeutic, agronomic, or agricultural field-deployment readiness is claimed; no guide design, transformation protocol, or dosing instruction is provided.",
            *handoff["boundary_gates"],
            gaps_gate,
            "All 9 canonical settlement physical and labor resources remain honestly not_assessed (null) across all 7 sites (63/63 entries) in gene-editing-evidence because base-editing-evidence is an evidence_or_dimensionless_only software auditing desk without physical wet-lab or labor-hour models.",
        ],
        "generated_by": generated_by,
    }

    errors = validate_settlement_multisite_contribution(
        contribution,
        scenario,
        scenario_sha256,
        require_all_not_assessed=True,
    )
    if errors:
        raise ValueError(
            "Built settlement-002 contribution failed validation: " + "; ".join(errors)
        )
    return contribution, gaps_matrix


def build_settlement_multisite_contribution(
    scenario_path,
    *,
    outcomes_path=None,
    studies_path=None,
    plant_addendum_path=None,
    rollup_report_path=None,
    rollup_source_ref=DEFAULT_ROLLUP_SOURCE_REF,
    gaps_source_ref=DEFAULT_GAPS_SOURCE_REF,
    generated_by=DEFAULT_GENERATED_BY_V2,
):
    """Build a validated settlement-contribution/2 document for base-editing-evidence."""
    contribution, _ = build_settlement_multisite_bundle(
        scenario_path,
        outcomes_path=outcomes_path,
        studies_path=studies_path,
        plant_addendum_path=plant_addendum_path,
        rollup_report_path=rollup_report_path,
        rollup_source_ref=rollup_source_ref,
        gaps_source_ref=gaps_source_ref,
        generated_by=generated_by,
    )
    return contribution


def write_canonical_json(document, out_path, *, label="settlement-002 export"):
    """Write canonical UTF-8 LF JSON bytes append-only without following symlinks."""
    target = Path(out_path)
    _check_safe_output_path(target)
    if target.exists():
        raise ValueError(f"Output path already exists; {label} outputs are append-only: {target}")
    encoded = encode_canonical_json(document)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(encoded)
    return encoded


def write_settlement_multisite_outputs(
    contribution,
    gaps_matrix,
    *,
    contribution_out=None,
    gaps_out=None,
):
    """Safely validate and write append-only contribution and/or site-evidence-gaps JSON files."""
    contrib_target = Path(contribution_out) if contribution_out is not None else None
    gaps_target = Path(gaps_out) if gaps_out is not None else None
    if contrib_target is not None and gaps_target is not None:
        if contrib_target.resolve() == gaps_target.resolve():
            raise ValueError("contribution and site-evidence-gaps output paths must be distinct")
    for target in (contrib_target, gaps_target):
        if target is not None:
            _check_safe_output_path(target)
            if target.exists():
                raise ValueError(
                    f"Output path already exists; settlement-002 exports are append-only: {target}"
                )

    encoded_contribution = encode_canonical_json(contribution)
    encoded_gaps = encode_canonical_json(gaps_matrix)
    if contrib_target is not None:
        contrib_target.parent.mkdir(parents=True, exist_ok=True)
        contrib_target.write_bytes(encoded_contribution)
    if gaps_target is not None:
        gaps_target.parent.mkdir(parents=True, exist_ok=True)
        gaps_target.write_bytes(encoded_gaps)
    return encoded_contribution, encoded_gaps
