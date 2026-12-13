"""Read sample genotypes for the targeted VCF research workflow."""

import re
from pathlib import Path

from barekat_genomics.pipeline.exec import run_command
from barekat_genomics.schemas import VcfGenotypeObservation


def read_vcf_genotypes(path: Path) -> list[VcfGenotypeObservation]:
    header = run_command(["bcftools", "view", "-h", str(path)], timeout=600)
    column_header = next(
        (line for line in header.stdout.splitlines() if line.startswith("#CHROM\t")), "",
    )
    if len(column_header.split("\t")) != 10:
        raise ValueError("The VCF research workflow requires exactly one sample.")

    result = run_command(
        [
            "bcftools", "query", "-u",
            "-f", r"%CHROM\t%POS\t%ID\t%REF\t%ALT\t%FILTER[\t%GT]\n",
            str(path),
        ],
        timeout=600,
    )
    observations = []
    for line in result.stdout.splitlines():
        chrom, pos, identifier, ref, alt, site_filter, genotype = line.split("\t")
        alternates = [] if alt == "." else alt.split(",")
        indices = re.split(r"[/|]", genotype)
        if any(
            index != "."
            and (not index.isascii() or not index.isdecimal() or int(index) > len(alternates))
            for index in indices
        ):
            raise ValueError(f"Invalid genotype allele index at {chrom}:{pos}.")
        if "." in indices:
            status = "no_call"
        elif any(int(index) for index in indices):
            status = "alternate"
        else:
            status = "reference"
        observations.append(
            VcfGenotypeObservation(
                chromosome=chrom,
                position=int(pos),
                variant_id=None if identifier == "." else identifier,
                reference=ref,
                alternate_alleles=alternates,
                site_filter=site_filter,
                genotype=genotype,
                genotype_status=status,
            )
        )
    return observations
