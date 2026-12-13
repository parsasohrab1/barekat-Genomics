# TRL 5 validation protocol for the R&D VCF workflow

## Purpose

This protocol prepares a bounded assessment of the research-only, single-sample VCF upload and reporting path in a genomics R&D environment. It does not validate clinical interpretation, drug recommendations, prescribing decisions, or the whole product.

NASA describes TRL 5 as component or breadboard validation in a relevant environment. For software, the end-to-end elements should interface with systems or simulations that conform to the target environment, meet predicted performance there, and support a prediction for operational performance. The assessment must define that environment and retain test evidence.

## Proposed relevant environment

Use a genomics R&D laboratory or computational R&D team that routinely receives single-sample VCF files from a documented variant-calling workflow. The validation setup should include the lab's normal identity and access controls, S3-compatible sample storage, report review workflow, audit logging, and the staff who would operate the tool. A local unit-test environment alone is not the relevant environment.

The host team must confirm or revise this definition before testing. Record the organization, operating workflow, software and caller versions, genome build, storage and compute configuration, users and roles, and the performance targets that matter to that team.

## Test inputs and controls

1. Use authorized de-identified or public reference VCFs with provenance, genome build, caller/version, sample identifiers, and checksums recorded.
2. Select a truth set that covers every supported genotype representation, including reference and alternate calls, phased calls, multiallelic sites, filtered records, and explicit no-calls. Include the relevant PGx panel loci supported by the host workflow.
3. Keep the original VCF and an independently derived truth table read-only. Do not create a truth set from the Barekat output.
4. Do not upload identifiable or restricted data unless the host has approved the environment and data handling.

## Procedure

1. Freeze the source commit, container image, configuration, panel definition, and reference build. Record checksums.
2. Have an R&D operator use the normal upload and processing workflow, without developer intervention.
3. Trace each input sample through upload, storage, pipeline job, JSON report, PDF report, access checks, and audit events.
4. Compare every reported genotype and status to the independent truth table. Record any missing, altered, duplicated, or misattributed call.
5. Repeat the run using the host's supported input variants and record failures, recovery behavior, latency, throughput, and resource use.
6. Ask the host R&D lead to review the results, deviations, and whether the tested environment reflects the intended use.

## Proposed acceptance criteria

Agree and sign these criteria with the host before execution. Adjust numerical operational targets to the host's workflow and record the rationale.

| Measure | Proposed pass condition |
|---|---|
| Sample identity | No sample-to-report mismatch, cross-sample carryover, or silent replacement |
| Genotype preservation | Exact match to the input VCF for every supported record, including phasing and multiallelic allele indices |
| No-call handling | Every missing or partial genotype remains explicitly no-call; no reference genotype is inferred |
| Report state | Research reports stay marked research-only and cannot be clinically approved or generate drug recommendations |
| Data and audit path | Upload, retrieval, report generation, access control, and audit trace complete as specified by the host |
| Operations | Repeatability, throughput, latency, and resource use meet pre-agreed targets; failures are visible and recoverable |
| Evidence package | Inputs, truth set, environment, configuration, logs, metrics, deviations, and host sign-off are retained |

## TRL 5 exit decision

Record `PASS` only when the component has completed the end-to-end test in the agreed relevant environment, all critical criteria pass, deviations are resolved or accepted by the host, and measured performance supports a documented prediction for the operational setting. Otherwise record `NOT YET TRL 5` and list the remaining work. Do not infer a product-wide TRL from a component-level result.

## Results record

Complete this section after execution.

| Field | Value |
|---|---|
| Host organization and environment | Pending |
| Intended R&D workflow | Pending |
| Source commit and image digest | Pending |
| Input truth-set provenance and checksums | Pending |
| Number of samples and loci | Pending |
| Genotype concordance and no-call results | Pending |
| Latency, throughput, and resource use | Pending |
| Deviations and corrective actions | Pending |
| Host R&D lead sign-off | Pending |
| Decision | NOT YET TRL 5 |
