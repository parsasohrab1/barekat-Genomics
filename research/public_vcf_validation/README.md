# Public VCF validation evidence

This folder contains compact public reference inputs and a reproducible integration test for the research-only single-sample VCF workflow.

## Data

- `data/giab/HG002_GRCh38_CYP2C19_region.vcf`: 42 actual records for HG002 in the GRCh38 interval `chr10:94760000-94855000`, extracted from NIST GIAB v5.0q. This region excerpt supports format and genotype-preservation checks. Use the full benchmark BED to restrict concordance claims to high-confidence regions.
- `data/1000g/phase3-rs4244285.vcf`: one actual GRCh37 site with 2,504 sample genotypes from the 1000 Genomes Phase 3 release. It verifies the research path rejects multi-sample files.
- `data/iranome/CYP2C19_population_frequencies_from_S5.csv`: an aggregate frequency table from Shafaei et al. Supplementary Table S5, based on Iranome. It is not a per-person VCF.

The full GIAB VCF, tabix index, and high-confidence BED are not duplicated in this repository. Download them from NIST's [GIAB v5.0q directory](https://ftp-trace.ncbi.nlm.nih.gov/ReferenceSamples/giab/release/AshkenazimTrio/HG002_NA24385_son/v5.0q/). The full VCF SHA-256 used for this validation was `c7f9d7a4781f1f0a8a42ec54b051d6b95db1935c5e12318bae219740f9c50dc8`. The corresponding `.tbi` SHA-256 was `4d77f6eb74eebf676572c70d13a0b353e3e8c81468f250739c91ad1343102eb2`; the benchmark BED SHA-256 was `ef7d898dd421ea357bb9db915894ab3e5c6c1689e36ccf619befda4bbf1cef5b`.

## Recorded result

The local API test client accepted the HG002 region VCF, stored and retrieved it through an S3-compatible test double, and produced a research JSON report and PDF. All 42 GT strings exactly matched the source VCF. The report contained no drug recommendations and could not enter clinical approval. The 1000 Genomes multi-sample file was rejected as required by the single-sample research path.

The execution used SQLite and mocked storage; it did not use a partner lab's operational systems. It measures data-path integrity on public reference inputs. It does not establish clinical validity or TRL 5 by itself.

## Reproduce

Install the project's test dependencies, including `pysam`, then run:

```bash
PYTHONPATH=src pytest -q --no-cov tests/test_vcf_public_reference_integration.py
```

Public sources: [1000 Genomes Phase 3](https://www.internationalgenome.org/data-portal/data-collection/phase3), [NIST Genome in a Bottle](https://www.nist.gov/programs-projects/genome-bottle), and [Shafaei et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC8401584/).
