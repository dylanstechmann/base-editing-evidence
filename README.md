# Base Editing Evidence

Inspect the gap between changing a DNA base and restoring tissue function.
This is a personal hobby and learning project, developed with substantial AI
coding assistance. No owner laboratory work or source review is implied.

The tools provide an executable evidence-scope audit, a classical
nucleotide-conversion classifier and a cell-count denominator audit. The
[twenty-three source cards](data/studies.json) distinguish cell experiments, a genetic-disease
mouse model, an initial single-patient clinical report, crop-plant editing studies and observational human aging cohorts, appearance-trait editing precedents, nonhuman-primate liver delivery and three human base-editing trials. It is a starting point for research on
somatic genome repair, stem-cell constructs and regenerative tissues.

## Three questions that stay separate

1. **What sequence change is required?** Classical ABE and CBE chemistry covers
   different transition classes, including their complementary-strand changes.
   This classification does not inspect a sequence, PAM, editing window,
   bystanders or chromatin. [CBE](https://www.nature.com/articles/nature17946),
   [ABE](https://www.nature.com/articles/nature24644).
2. **How many intended cells have an intended-only product?** Conditional editing
   among reached cells differs from coverage of the entire target population.
   Read and allele fractions cannot be silently converted into cell fractions.
3. **Did useful function recover, and persist?** DNA, RNA and structural editing
   outcomes, tissue function and clone behavior require separate observations.
   Cell-line RNA off-target findings illustrate why a DNA-only measurement has
   limited scope. [Primary RNA study](https://www.nature.com/articles/s41586-019-1161-z).

The foundational methods papers are now full-text reviewed in
[FOUNDATIONAL_METHODS_REVIEW.md](FOUNDATIONAL_METHODS_REVIEW.md), which retains
their cell-line denominators and selected off-target readouts. Earlier outcome
snapshots remain historical records of their respective catalog inputs.

The synthetic count example reaches 500 of 1,000 cells, records intended edits
in 300, and intended-only products in 250. The conditional intended-edit rate
is 60%; intended-only coverage of the whole population is 25%. These are
constructed counts, not a predicted efficiency or threshold for benefit.

## Run

Python 3.11+, standard library only for the research tools:

```sh
python -m pip install -e .
baseevidence change-class A G --coordinate-system reference_forward_strand
baseevidence correction-class --pathogenic G --corrected A --coordinate-system reference_forward_strand
baseevidence schema
baseevidence verify-receipts
baseevidence verify-receipts --json
baseevidence fetch-receipt 41931046 --out data/beacon_response_receipt.json --raw-dir data/raw
baseevidence audit-variant-batch examples/variant_batch.json --out artifacts/variant-demo
baseevidence audit-studies data/studies.json --out artifacts/source-audit
baseevidence audit-count-coverage examples/coverage.json --out artifacts/count-demo
baseevidence audit-coverage --out artifacts/coverage-audit.json
baseevidence audit-outcomes data/outcomes.json --studies data/studies.json --out artifacts/outcome-audit
baseevidence audit-plant-addendum data/plant_addendum.json --studies data/studies.json --json
baseevidence export-desk-receipt --outcomes data/outcomes.json --studies data/studies.json --plant-addendum data/plant_addendum.json --out artifacts/desk-receipt.json
baseevidence emit-settlement --scenario examples/settlement-001/scenario.json --out artifacts/settlement-contribution.json
baseevidence emit-settlement-002 --scenario examples/settlement-002/scenario.json --out artifacts/settlement-002-contribution.json --gaps-out artifacts/settlement-002-site-evidence-gaps.json
baseevidence emit-settlement-003 --scenario examples/settlement-003/scenario.json --out artifacts/settlement-003-operations-contribution.json
baseevidence emit-settlement-004 --scenario examples/settlement-004/scenario.json --out artifacts/settlement-004-operations-contribution.json
baseevidence emit-settlement-005 --scenario examples/settlement-005/scenario.json --out artifacts/settlement-005-operations-contribution.json
PYTHONPATH=src python -m unittest discover -s tests -v
```

Each output directory must be new. Reports retain the exact input-byte SHA-256.
Duplicate JSON keys, inappropriate denominators, non-nested counts, ambiguous
bases and unstated coordinate conventions fail. Unknown stages remain `null`;
an undefined zero-denominator conditional rate is not reported as zero.

`verify-receipts` and `fetch-receipt` reuse the audit strict JSON parser: exact
bytes or bytearray input, optional UTF-8 BOM handling and recursive duplicate-key
rejection. Receipt verification names malformed or duplicate JSON failures while
continuing through other files. Fetch parsing precedes directory creation and
writes; accepted response bytes are retained and hashed exactly as retrieved.

`verify-receipts --json` emits the deterministic
`baseevidence-receipt-verification/1` summary: per-receipt file SHA-256,
`format_ok`, `records_block_ok` (`null` when no records digest is declared)
and status, plus totals, with sorted keys and an LF terminator. The default
report is unchanged; neither form re-retrieves or authenticates sources.

Compatibility note (2026-11-28): duplicate receipt basenames now fail closed
before per-receipt validation. This intentional behavior change prevents a
later receipt from overwriting an earlier result keyed by basename, and the
`--json` summary inherits the same rule.

The [outcome inventory](data/outcomes.json) links each observation to an existing
source card and retains comparator design, endpoint hierarchy, independent unit,
follow-up and access scope. Its eleven domains distinguish sequence products, RNA,
organ function, clinical response, adverse events and durability. A clinical
case cannot gain independent patients from repeated visits. Missing domains
mean undocumented in this catalog; the tool does not conclude that the paper
omitted them, calculate an efficacy score or infer functional rescue.

The [current outcome snapshot](examples/outcome-audit-reproducible/report.json)
reproduces from the Git versions of the two catalogs. Both inputs use LF line
endings on checkout. The [earlier snapshot](examples/outcome-audit-domain-gaps/report.json)
records the same observations and different input hashes because its original
input files used CRLF line endings.

To inspect one domain across all catalogued studies, add `--domain adverse_events`
to `audit-outcomes` and choose a fresh output directory. The resulting
`domain_review` lists each study's stage, source link and observation IDs by
status. Its coverage field distinguishes studies with no catalog row, those
with only explicit review gaps, and those with a recorded finding, including
a source reporting no signal. Mixed records retain their individual statuses.

Use `rollup-domains data/outcomes.json --studies data/studies.json --out OUTPUT`
to inspect independent-unit count coverage. Each domain groups observation IDs
by whether the catalog records an independent-unit count. Totals count
observation rows, so one study can contribute to several rows. In the bundled
catalog, 27 of 54 rows have a count. With `--domain adverse_events`, six of
seven have a count. The seventh records a source-reported no-signal finding
with an undocumented denominator.

Use `audit-coverage` (read-only; `--outcomes`, `--studies` and
`--plant-addendum` default to the committed `data/` catalogs and `--out` is an
append-only file path; without `--out` the deterministic sorted-key JSON goes
to stdout) for a descriptive `baseevidence-coverage-audit/1` summary:
per-stage and per-domain observation counts, recorded versus undocumented
independent-unit denominators, the declared comparison-design and
endpoint-hierarchy distributions, and plant correction-linkage coverage. It
emits `descriptive_only: true`, `confirmatory_claim_allowed: false` and
`risk_of_bias_score_emitted: false`, with no pooled effect size or quality
score. Blinding and randomization reporting presence is reported only if the
catalog carries such fields; absent fields stay unknown. The committed
[coverage-audit snapshot](examples/coverage-audit/report.json) regenerates
byte-for-byte from the pinned catalogs. The earlier synthetic cell-count demo
is also available as `audit-count-coverage`. The legacy positional
`audit-coverage INPUT --out DIRECTORY` remains supported for the synthetic
count audit. Use the option-only form for catalog coverage.

Use `audit-plant-addendum [PATH] [--studies data/studies.json] [--json]` to
validate the additive [plant errata and boundary dataset](data/plant_addendum.json)
(`baseevidence-plant-addendum/1`) against the three `plant`-stage study cards
without altering the byte-pinned `data/studies.json` or `data/outcomes.json`
files. It links the 2025 Nature Biotechnology author correction to Zong et al.
2017 (`PMID 40275090`, `DOI 10.1038/s41587-025-02671-3`, status
`linked_correction_unfetched_locally`) and records agricultural denominator gaps
and explicit separation from environmental-control models
(`substitutes_for_environmental_control: false`,
`guide_design_or_protocol_provided: false`).

Use `audit-plant-agriculture --out DIRECTORY` to write an append-only
`baseevidence-plant-agriculture-rollup/1` summary of the three `plant`-stage
study cards, their source-linked observations and the addendum denominator
gaps. It keeps a source-reported count, an undocumented denominator and a
source-reported no-signal finding as distinct categories, never coerces a
missing denominator to zero, carries the cross-repository linkage to
`rural-florida-agriculture` and `uniStemCourseSimulators` as link-only
identifiers, and emits `descriptive_only: true`,
`confirmatory_claim_allowed: false` and
`agronomic_or_field_efficacy_established: false`. The committed
[plant-agriculture rollup snapshot](examples/plant-agriculture-rollup/report.json)
is byte-stable for downstream Research Desk card vendoring.

Use `export-desk-receipt --outcomes data/outcomes.json --studies data/studies.json [--plant-addendum data/plant_addendum.json] --out PATH`
to write an append-only, deterministic `baseevidence-desk-receipt/1` provenance
receipt pinning input SHA-256 digests, the `outcome-domain-rollup/1` digest,
structural receipt totals, summary counts, and explicit epistemic boundaries
(`scientific_review: "not_established_by_this_tool"`) for Research Desk and
cross-repository receipt-custody checks.

Use `emit-settlement [--scenario examples/settlement-001/scenario.json] [--out PATH]`
to emit the deterministic, synthetic `settlement-contribution/1` ledger entry
for the `gene-editing-evidence` zone grounded in the pinned
[plant-agriculture rollup snapshot](examples/plant-agriculture-rollup/report.json)
via `crop_trait_evidence_handoff`. All nine physical and labor resources stay
honestly `not_assessed` (`null`), `BG-001..015` stay UNRESOLVED, and
`sustainability` stays `not_assessed`. See [docs/settlement-001.md](docs/settlement-001.md)
and [examples/settlement-001/contribution.json](examples/settlement-001/contribution.json).

Use `emit-settlement-002 [--scenario examples/settlement-002/scenario.json] [--out PATH] [--gaps-out PATH]`
to emit the deterministic, synthetic 7-site `settlement-contribution/2` ledger
entry and `baseevidence-site-evidence-gaps/1` crop-stress trait evidence gap
matrix (covering `earth-subsurface`, `earth-underwater`, `mars-subsurface`,
`moon-subsurface`, `orbital-station`, `satellite-platform` as `not_applicable`,
and `sky-island`, while keeping `deep-space-ship` deferred). All 9 canonical
resources stay honestly `not_assessed` (`null`) across all 7 sites
(`evidence_or_dimensionless_only`), `BG-001..015` stay UNRESOLVED,
`sustainability` stays `not_assessed`, and zero guide designs or deployment
claims are emitted. See [docs/settlement-002.md](docs/settlement-002.md),
[examples/settlement-002/contribution.json](examples/settlement-002/contribution.json),
and [examples/settlement-002/site-evidence-gaps.json](examples/settlement-002/site-evidence-gaps.json).

Use `emit-settlement-003 [--scenario examples/settlement-003/scenario.json] [--out PATH]`
to emit the deterministic, synthetic `operations-contribution/1` ledger entry
for `gene-editing-evidence` (`capabilities: []`, `S0_software_only` automated
evidence audits and `S3_crew_judgement_only` human adjudication across the 7
crewed research/farm sites, `literature_evidence_only` `genomic_instability`
links, and link-only crop-trait handoff to `rural-florida-agriculture`; no
wet-lab protocol, clinical, or agronomic release claim). See
[docs/settlement-003.md](docs/settlement-003.md) and
[examples/settlement-003/operations-contribution.json](examples/settlement-003/operations-contribution.json).

Use `emit-settlement-004 [--scenario examples/settlement-004/scenario.json] [--out PATH]`
to emit the deterministic, synthetic `operations-contribution/2` ledger entry
for `gene-editing-evidence` (`capabilities: []`, extending the automated
variant/off-target audit and human adjudication tasks to `deep-space-ship`
under `comparative_transit_ledger` while keeping the crop-trait boundary audit
on the 7 terrestrial/habitat farm sites, adding `evidence_depth` grades
`E3_in_vivo_model` and `E1_in_vitro_or_correlative` to the
`literature_evidence_only` `genomic_instability` links, and cross-linking
`geroscience-compound-atlas` for citation-audit provenance discipline alongside
`rural-florida-agriculture`; no flight, wet-lab protocol, clinical, or
agronomic release claim). See [docs/settlement-004.md](docs/settlement-004.md)
and [examples/settlement-004/operations-contribution.json](examples/settlement-004/operations-contribution.json).

Use `emit-settlement-005 [--scenario examples/settlement-005/scenario.json] [--out PATH]`
to emit the deterministic, synthetic `operations-contribution/3` ledger entry
for `gene-editing-evidence` in the 14-active-repo (plus 6 read-only
`retired_repos`) `settlement-005` wave (`capabilities: []`, keeping
`longevity_links` strictly on `genomic_instability` with
`evidence_depth` grades `E3_in_vivo_model` / `E1_in_vitro_or_correlative` and
`owner_review_status: "pending"`, formally elevating `coverage-audit`
(`src/baseevidence/coverage_audit.py`), `verify-receipts`
(`src/baseevidence/receipts.py`), and `export-desk-receipt`
(`baseevidence-desk-receipt/1`) as the active portfolio denominator and receipt
anchor following retirement of `regen-benchmark-kit`, and adding live
link-only dependencies on `bioprinting-workbench` and
`iris-color-without-contacts`; no flight, wet-lab protocol, clinical, cosmetic,
or agronomic release claim). See [docs/settlement-005.md](docs/settlement-005.md)
and [examples/settlement-005/operations-contribution.json](examples/settlement-005/operations-contribution.json).

Signal roles now distinguish benefit, harm, context and unclear observations.
A detected RNA off-target signal is not a benefit, and no detected serious
adverse events is not zero risk. The [new comparison snapshot](examples/outcome-audit-progeria/report.json)
includes progeria-model molecular, vascular and survival observations. They
remain mouse genetic-disease evidence, separate from ordinary-aging repair.
[Primary progeria report](https://pubmed.ncbi.nlm.nih.gov/33408413/).

The [focused full-text follow-up](PROGERIA_REVIEW.md) now retains separate
longevity cohorts, selected postmortem tumor findings and vector integration.
The [full-text audit snapshot](examples/outcome-audit-fulltext/report.json) includes
those observations and explicit disjoint cohort counts as a historical
record. Earlier snapshots
preserve their historical source scope. No pooled survival or causal tumor-risk
estimate is generated.

The [editor precision/function comparison](EDITOR_PRECISION_FUNCTION_COMPARISON.md)
adds primary CBE fidelity, RDEB skin-equivalent, KCNJ13 retinal, and ABE8e-Y149V
evidence. The new [precision outcome snapshot](examples/outcome-audit-precision/report.json)
keeps allele/read fractions, off-target DNA findings, engineered-tissue protein
restoration and animal function as separate records. The [RDEB
review](COL7A1_REVIEW.md), [retina review](KCNJ13_REVIEW.md), [CBE fidelity
review](CBE_FIDELITY_REVIEW.md) and [ABE8e-Y149V review](ABE8E_Y149V_REVIEW.md)
retain those papers' reviewed open-access full-text denominators, and the
[fidelity/ABE8e snapshot](examples/outcome-audit-fidelity-abe8e/report.json)
remains a historical record of the catalog at that point. For example, the
2026
ABE8e-Y149V study narrows the editing window and reports fewer off-target edits
in its tested models; its mouse HTI result comes from disrupting an upstream
bypass gene, not correcting the causal mutation. The KCNJ13 and RDEB studies
measure disease-specific cell or tissue-model function, not aging reversal.
These papers do not identify one universally best editor or establish ordinary-
aging repair. Their source models and measurement limits are described in the
comparison; no guide or therapeutic protocol is provided.

The [correction-direction scope note](CORRECTION_SCOPE.md) maps the three
most requested goals — cancer-driver lesions, aging and appearance traits —
onto the evidence stages this catalog actually documents. The
`correction-class` command classifies a declared pathogenic-to-corrected
single-base direction against the classical ABE/CBE conversion classes;
transversions stay outside both classes, and no targetability, guide,
protocol or clinical claim is produced.

The [plant-stage cards](data/plant_metadata_receipt.json) add crop-plant
cytosine-base-editing conversion evidence and rice whole-genome off-target
findings at the new `plant` stage. The 2017 study reports targeted C-to-T
conversion in protoplasts and regenerated rice, wheat and maize plants; the
2019 study reports genome-wide C-to-T-enriched off-target variants for BE3
and HF1-BE3, but not ABE, in whole-genome-sequenced rice, also without
single-guide RNA. These are agricultural models; they transfer neither to
human editing nor to agronomic performance. The [plants snapshot](examples/outcome-audit-plants/report.json)
remains a historical record of the catalog at that point.

Two 2026 cancer-model cards record base editors used as research tools: an
inducible split-editor in vivo functional-genomics screen with reduced
cellular toxicity, and CAR-adapted PIK3CD allelic reprogramming of
engineered T cells with preclinical in vivo efficacy. Both remain
preclinical models that deliberately mutate or reprogram alleles; neither
establishes tumor-lesion correction, tumor-selective delivery or durable
safety in a person. The [CAR-adapted PIK3CD review](CART_PIK3CD_REVIEW.md)
retains the screen design and the explicit xenograft group sizes from the
accessed open-access full text, and the [CAR-T
snapshot](examples/outcome-audit-cart-pik3cd/report.json) remains a
historical record of the catalog at that point. The [cancer snapshot](examples/outcome-audit-cancer/report.json)
remains a historical record of the catalog at that point.

The `audit-variant-batch` command classifies a declared batch of
pathogenic-to-corrected single-base directions in silico, tallying
classical ABE/CBE directions, transversions and no-change rows. Only
`published_source` or `synthetic_example` origins are accepted;
personal-genome origins and any targetability, guide, delivery or dose
fields are rejected outright. No pathogenicity inference, efficiency
estimate or protocol is produced.

Two `human_cohort` cards now document distributed age-acquired damage
observationally: age-related clonal hematopoiesis (17,182-person cohort;
age-band prevalence 9.5–18.4%; DNMT3A/TET2/ASXL1; source-reported hazard
ratios for hematologic cancer, mortality, coronary heart disease and
stroke) and tissue-specific adult-stem-cell mutation accumulation of about
40 novel mutations per year across donors aged 3 to 87. Both are context
for what ordinary aging produces; neither is an editing precedent, a
targetable lesion list or a rejuvenation result. The
[aging snapshot](examples/outcome-audit-aging/report.json) remains a
historical record of the catalog at that point.

Two appearance-trait editing precedents close the catalog's pigmentation
gap: a 2025 patient-derived iPSC study correcting the low-penetrance
albinism-associated TYR c.1205G>A variant with CRISPR-Cas9, and a 2021
rice cytidine base-editing methods chapter for seed-coat-color trait
loci. Both stay in vitro or agricultural-model evidence — neither
supports appearance modification in a healthy adult. The two
pigmentation review citations and both cards are bound by one
[receipt](data/pigmentation_metadata_receipt.json). The
[pigmentation snapshot](examples/outcome-audit-pigmentation/report.json)
remains a historical record of the catalog at that point.

Two 2021 nonhuman-primate cards close the delivery and durability domain
gap: single-dose lipid-nanoparticle base editing of PCSK9 in cynomolgus
monkeys (near-complete liver knockdown; blood PCSK9 about 90% and LDL
about 60% reductions stable for at least eight months) and
LNP-delivered adenine base editing in mouse and macaque livers (up to
67% and 34% editing, rapid mRNA clearance, no detected genomic-DNA
off-target mutations in the source's testing, and a re-dosing humoral
immune observation). The [macaque full-text
review](MACAQUE_REVIEW.md) retains the source's per-animal denominators
(12 macaques in four groups of three, six liver biopsies per animal), the
spleen-editing biodistribution finding and the repeat-dosing immune
observation from the accessed open-access full text. The [macaque-review
snapshot](examples/outcome-audit-macaque-review/report.json) remains a
historical record of the catalog at that point. These are liver
results for one route and disease
context in nonhuman animals — not whole-body adult delivery, human
safety or a dosing protocol. The [delivery
snapshot](examples/outcome-audit-delivery/report.json) remains a
historical record of the catalog at that point.

Two `human_trial` cards record the first in vivo base-editing trials
catalogued here: the 2026 New England Journal of Medicine phase 1
report of VERVE-102 in 35 adults with heterozygous familial
hypercholesterolemia or premature coronary artery disease
(dose-dependent mean PCSK9 reductions from 51% to 88% and LDL
cholesterol reductions from 9% to 62% across ascending-dose cohorts,
sustained through follow-up reaching at least one year in 15
participants; no dose-limiting toxic effects) and the 2026 Nature
Medicine interim phase 1 report of YOLT-101 in 6 adults (sustained
PCSK9 and LDL cholesterol reductions of 74.4% and 52.3% at 24 weeks in
the highest-dose cohort of 3; no grade 3 or higher adverse events).
These are open-label biomarker and interim safety results in patients
— not cardiovascular-outcome evidence, multi-year safety,
healthy-adult use or a dosing protocol. The [trials
snapshot](examples/outcome-audit-trials/report.json) remains a
historical record of the catalog at that point.

An ex vivo `human_trial` card completes the 2026 human-trial tranche:
the New England Journal of Medicine phase 1-2 BEACON report of
ristoglogene autogetemcel — autologous CD34+ cells base-edited at the
HBG1 and HBG2 promoters — in 31 patients 12 to 35 years old with sickle
cell disease (mean on-target edited alleles 67.4% at 6 months among 13
patients, fetal hemoglobin above 60% and sickle hemoglobin below 40% of
total hemoglobin; median neutrophil engraftment 17.5 days; no
investigator-reported severe vaso-occlusive crises later than 60 days
after the last transfusion; all 31 patients had adverse events, 87%
grade 3 or higher, 39% serious, and one death from idiopathic pneumonia
syndrome). Ex vivo autologous-cell editing after myeloablative
conditioning is a different modality from in vivo lipid-nanoparticle
liver editing, and an unplanned interim analysis with mean 6.6-month
follow-up is not a 12-month primary-end-point, curative or long-term
safety demonstration. The [BEACON
snapshot](examples/outcome-audit-beacon/report.json) remains a
historical record of the catalog at that point.

For PowerShell source execution, set `$env:PYTHONPATH='src'` and run
`python -m baseevidence.cli ...` with the same subcommand arguments.

## Research direction

Start with a declared causal lesion and relevant functional comparator, then
separate intended sequence products, delivery coverage, organ response and
durability. A known monogenic case is a useful precedent, rather than a
demonstration that heterogeneous age-acquired mutations can be repaired.
The original CPS1 report supplies one clinical case and short initial follow-up.
[Original clinical report](https://pubmed.ncbi.nlm.nih.gov/40373211/).

Transversions and indels outside the classical ABE/CBE classifier belong in a
separate method comparison. The classifier does not assert that they cannot be
edited. [Prime-editing precedent](https://www.nature.com/articles/s41586-019-1711-4).

For dental regeneration, gene correction of a declared defect and engineering
a tooth with enamel, dentin, pulp, cementum, ligament and host integration are
distinct programs. The [ResearchDesk dental track](https://github.com/dylanstechmann/regen-workbench/tree/main/studies/dental-regeneration-2026-10-09)
keeps those outcome domains separate. Oxygen transport and cell identity are
additional construct requirements, not substitutes for genetic or functional
assessment.

The recorded open-tranche list and standing access limits are kept in
[NEXT.md](NEXT.md).

See [METHODS.md](METHODS.md) for source access and reproducibility and
[REPORT.md](REPORT.md) for the first software release. No editor, guide,
clinical protocol or rejuvenation intervention is selected by this tool.
