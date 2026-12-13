from pathlib import Path
from subprocess import CompletedProcess

import pytest

from barekat_genomics.core.config import get_settings
from barekat_genomics.pipeline import vcf_genotypes
from barekat_genomics.pipeline.orchestrator import run_full_pipeline


def make_vcf(genotypes: list[str], sample_count: int = 1) -> str:
    sample_names = [f"sample{i}" for i in range(sample_count)]
    return "\n".join([
        "##fileformat=VCFv4.2",
        "##contig=<ID=10>",
        '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">',
        "\t".join(["#CHROM", "POS", "ID", "REF", "ALT", "QUAL", "FILTER", "INFO",
                   "FORMAT", *sample_names]),
        *[
            "\t".join(["10", str(94781859+i), ".", "G", "A,C", "100", "PASS", ".",
                       "GT", *([gt]*sample_count)])
            for i, gt in enumerate(genotypes)
        ],
        "",
    ])


@pytest.fixture()
def bcftools_runner(monkeypatch):
    bcftools = pytest.importorskip("pysam.bcftools")

    def run(args, *, timeout):
        assert args[0] == "bcftools"
        command = {"query": bcftools.query, "view": bcftools.view}[args[1]]
        return CompletedProcess(args, 0, stdout=command(*args[2:]), stderr="")

    monkeypatch.setattr(vcf_genotypes, "run_command", run)
    monkeypatch.setattr(get_settings(), "pipeline_mode", "production")


def test_vcf_research_pipeline_preserves_gt_states(bcftools_runner, tmp_path):
    original = ["0/0", "0|1", "1/1", "./.", "0/.", "2|0"]
    path = tmp_path / "input.vcf"
    path.write_text(make_vcf(original))
    result = run_full_pipeline(str(path), "VCF", sample_label="pgx-research-states")
    assert result.success, result.error
    sites = result.clinical_content["vcf_research"]["observations"]
    assert [site["genotype"] for site in sites] == original
    assert [site["genotype_status"] for site in sites] == [
        "reference", "alternate", "alternate", "no_call", "no_call", "alternate",
    ]
    assert sites[-1]["alternate_alleles"] == ["A", "C"]
    assert not result.clinical_content["drug_recommendations"]
    assert not result.interpretations


def test_vcf_research_does_not_infer_genotype_when_gt_is_absent(bcftools_runner, tmp_path):
    path = tmp_path / "no-gt.vcf"
    vcf = make_vcf(["0/1"]).replace(
        '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">',
        '##FORMAT=<ID=DP,Number=1,Type=Integer,Description="Depth">',
    ).replace("\tGT\t0/1", "\tDP\t42")
    path.write_text(vcf)
    result = run_full_pipeline(str(path), "VCF", sample_label="pgx-research-no-gt")
    assert result.success, result.error
    site, = result.clinical_content["vcf_research"]["observations"]
    assert site["genotype_status"] == "no_call"
    assert site["genotype"] == "."


def test_vcf_research_rejects_multiple_samples(bcftools_runner, tmp_path):
    path = tmp_path / "multiple.vcf"
    path.write_text(make_vcf(["0/1"], sample_count=2))
    result = run_full_pipeline(str(path), "VCF", sample_label="pgx-research-multi")
    assert not result.success
    assert "exactly one sample" in result.error


def test_vcf_research_survives_upload_and_stays_out_of_clinical_approval(
    bcftools_runner, client, tmp_path, monkeypatch,
):
    class SampleStorage:
        bucket = "test"

        def upload_bytes(self, data, key):
            (tmp_path / "input.vcf").write_bytes(data)
            return "s3://test/" + key

        def download_file(self, key, destination):
            downloaded = Path(destination)
            downloaded.write_bytes((tmp_path / "input.vcf").read_bytes())
            return downloaded

    storage = SampleStorage()
    monkeypatch.setattr("barekat_genomics.api.routes.samples.get_storage", lambda: storage)
    monkeypatch.setattr("barekat_genomics.services.pipeline_service.get_storage", lambda: storage)
    patient = client.post("/api/v1/patients/", json={"external_id": "P-RESEARCH"}).json()
    upload = client.post(
        "/api/v1/samples/upload",
        data={"patient_id": patient["id"], "sample_id": "PGX-API", "file_type": "VCF"},
        files={"file": ("sample.vcf", make_vcf(["0/1", "./."]).encode())},
    )
    assert upload.status_code == 201, upload.text
    job = client.post(
        "/api/v1/pipeline/run?sync=true",
        json={"sample_id": upload.json()["id"], "module": "pgx_panel"},
    )
    assert job.status_code == 202, job.text
    assert job.json()["status"] == "completed", job.text
    report, = client.get("/api/v1/reports/").json()
    assert report["status"] == "research"
    detail = client.get(f"/api/v1/reports/{report['id']}").json()
    sites = detail["clinical_content"]["vcf_research"]["observations"]
    assert [site["genotype"] for site in sites] == ["0/1", "./."]
    assert detail["drug_recommendations"] == {}
    approval = client.post(f"/api/v1/reports/{report['id']}/approve", json={})
    assert approval.status_code == 404, approval.text
    pdf = client.get(f"/api/v1/reports/{report['id']}/pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-"), pdf.text[:250]
