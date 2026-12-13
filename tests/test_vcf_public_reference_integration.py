from pathlib import Path
from subprocess import CompletedProcess

import pytest
from pysam import bcftools

from barekat_genomics.core.config import get_settings
from barekat_genomics.pipeline import vcf_genotypes
from barekat_genomics.pipeline.orchestrator import run_full_pipeline


DATA = Path(__file__).resolve().parents[1] / "research" / "public_vcf_validation" / "data"


@pytest.fixture()
def public_bcftools_runner(monkeypatch):
    def run(args, *, timeout):
        command = {"query": bcftools.query, "view": bcftools.view}[args[1]]
        return CompletedProcess(args, 0, stdout=command(*args[2:]), stderr="")

    monkeypatch.setattr(vcf_genotypes, "run_command", run)
    monkeypatch.setattr(get_settings(), "pipeline_mode", "production")


def test_giab_public_vcf_upload_to_report_preserves_all_genotypes(
    client, monkeypatch, public_bcftools_runner,
):
    source = DATA / "giab/HG002_GRCh38_CYP2C19_region.vcf"
    expected = bcftools.query(
        "-f", r"%CHROM\t%POS\t%ID\t%REF\t%ALT\t%FILTER[\t%GT]\n", str(source),
    ).splitlines()
    expected_gt = [line.split("\t")[-1] for line in expected]

    class SampleStorage:
        bucket = "test"

        def upload_bytes(self, content, key):
            self.content = content
            self.key = key
            return "s3://test/" + key

        def download_file(self, key, destination):
            assert key == self.key
            destination = Path(destination)
            destination.write_bytes(self.content)
            return destination

    storage = SampleStorage()
    monkeypatch.setattr("barekat_genomics.api.routes.samples.get_storage", lambda: storage)
    monkeypatch.setattr("barekat_genomics.services.pipeline_service.get_storage", lambda: storage)

    patient = client.post("/api/v1/patients/", json={"external_id": "PUBLIC-HG002"})
    assert patient.status_code == 201, patient.text
    upload = client.post(
        "/api/v1/samples/upload",
        data={"patient_id": patient.json()["id"], "sample_id": "HG002-PUBLIC", "file_type": "VCF"},
        files={"file": (source.name, source.read_bytes())},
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
    observations = detail["clinical_content"]["vcf_research"]["observations"]
    assert [item["genotype"] for item in observations] == expected_gt
    assert len(observations) == 42
    assert detail["drug_recommendations"] == {}
    assert client.post(f"/api/v1/reports/{report['id']}/approve", json={}).status_code == 404
    pdf = client.get(f"/api/v1/reports/{report['id']}/pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-")


def test_1000_genomes_public_multisample_vcf_is_rejected(
    monkeypatch, public_bcftools_runner,
):
    source = DATA / "1000g/phase3-rs4244285.vcf"
    result = run_full_pipeline(str(source), "VCF", sample_label="1000G-public-site")
    assert not result.success
    assert "exactly one sample" in result.error
