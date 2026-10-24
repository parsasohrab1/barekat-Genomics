# Article submission content

Branch `article-submission-content` holds the material for the article planned for this product. The product code on the default branch is unchanged.

| Item | Value |
|------|-------|
| Target venue | npj Digital Medicine (Nature Portfolio) |
| Type | journal |
| Deadline | rolling – پذیرش مداوم |
| Official page | https://www.nature.com/npjdigitmed/ |
| Abstract rule (Nature Portfolio (npj Digital Medicine)) | Unstructured summary of up to about 150 words, no references, no abbreviations where avoidable; keywords are entered in the submission system. Typical length 100–150 words; keywords —. |

## Title
A Digital Pharmacogenomics Platform that Converts Sequencing Data into Electronic Health Record-Ready Drug Guidance

## Abstract (draft)
Pharmacogenomic results rarely reach prescribers in a form they can act on. We developed a platform that processes sequencing reads (FASTQ/BAM) through quality control, alignment, variant calling and annotation, applies machine-learning interpretation, and returns structured JSON guidance for electronic health records. Privacy-preserving synthetic genomic data generated with a Gaussian copula supports development and testing without patient data. We evaluated variant-calling concordance on [reference set], interpretation accuracy against [guideline, e.g., CPIC] for [N] gene–drug pairs, and turnaround time on [N] samples. Concordance with the reference was [X]%, interpretation agreed with the guideline in [Y]% of cases, and median turnaround was [Z] hours. Pharmacists judged the reports actionable in [W]% of cases. The platform shows that a containerised pipeline can deliver guideline-concordant pharmacogenomic guidance within the clinical workflow, and prospective studies of prescribing outcomes are needed.

**Keywords:** pharmacogenomics; clinical decision support; electronic health record; variant calling; synthetic data

## Before submitting
1. Replace every `[bracketed]` placeholder with values measured by the team on real data; no number in the draft is a result.
2. Add author names and affiliations; confirm the abstract limits in the venue's author guidelines (the limits above are typical for the venue family).
3. Add the experiment scripts and data description used for the results to this branch.
4. The Word file for the submission system is prepared in the platform repository (`outputs/abstracts/`).
