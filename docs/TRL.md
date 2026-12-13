# Technology readiness assessment

## Current assessment

The repository does not claim TRL 5 for the whole Barekat Genomics product or its clinical PGx workflow. The platform is a research prototype demonstrated on synthetic and public reference inputs. It has not been evaluated in an intended operational R&D or clinical laboratory environment.

TRL 4 is documented for the separate `research/pgx_equity` component: estimating how a panel designed from one population may miss abnormal-function alleles in another population. That component's lab-level validation does not establish a readiness level for the whole product.

The research-only single-sample VCF path now preserves observed genotype strings, including phasing and no-call states, through a report. It was checked with public reference data and software integration tests. This is useful laboratory evidence, but it does not by itself establish validation in a relevant environment.

## Evidence and remaining gap

| Area | Evidence available | Still needed for TRL 5 |
|---|---|---|
| VCF parsing | Reference, alternate, phased, multiallelic, and missing genotypes tested with `bcftools` | Test representative files produced by the target R&D environment and its supported caller versions |
| Report path | Upload-to-report integration test; report remains research-only and cannot enter clinical approval | Run through the target storage, identity, audit, and report workflow in the intended environment |
| Reference data | Public reference genotypes checked; no patient sequence data used | Representative, authorized data with an independent truth set and documented provenance |
| Operations | Dashboard build and software tests pass | Measure repeatability, throughput, latency, recovery, and resource use against targets agreed with the host lab |
| Readiness claim | Lab prototype evidence | Document the relevant environment, predicted performance, results, deviations, and R&D host sign-off |

## Scope boundary

Any future TRL 5 claim must name the specific component and relevant environment. A research VCF ingestion/report workflow can be assessed as an R&D tool independently of clinical PGx interpretation. A clinical interpretation or prescribing claim requires separate evidence and is not supported by this assessment.

Use [`TRL5_VALIDATION_PROTOCOL.md`](TRL5_VALIDATION_PROTOCOL.md) to plan and record a bounded R&D validation. Do not mark the product as TRL 5 until its exit criteria are met and the report is completed.
