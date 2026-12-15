# Reference provenance

The knowledge registry verifies `source-manifest.json` in `KNOWLEDGE_DIR`
before loading registered TSV files. In production (or with
`PIPELINE_MODE=production`) the manifest and metadata for every present
registered file are required. Development may load unmanifested files with
`verified=false`. A declared file that is missing or has changed always fails.

Example structure, with placeholders to be replaced by verified release
information from the actual source:

```json
{
  "schema_version": 1,
  "sources": {
    "ClinVar": {
      "file": "clinvar.tsv",
      "release": "REPLACE_WITH_SOURCE_RELEASE",
      "sha256": "REPLACE_WITH_FULL_FILE_SHA256",
      "source_url": "https://example.org/reference",
      "retrieved_at": "2026-01-01T00:00:00Z",
      "license": "REPLACE_WITH_REVIEWED_TERMS",
      "genome_build": "GRCh38"
    }
  }
}
```

Supported source names and fixed filenames are listed in
`knowledge/registry.py`. Use the source's actual release and URL, and retain
the upstream checksum and transformation history separately if generating a
TSV from another format. The SHA-256 here covers the entire local TSV.
Do not place credentials in URLs. A matching checksum establishes local
integrity against the supplied manifest, which must be reviewed and protected
from modification. It does not authenticate the publisher or validate
clinical content. Use a read-only, versioned reference directory and restart
workers when changing releases. Cache keys include the loaded reference
fingerprint.

Run the verification without processing samples.

```bash
KNOWLEDGE_DIR=/path/to/knowledge python -m barekat_genomics.knowledge.verify_sources
```

Reports retain available release, source URL, retrieval time, license and hash.
Unknown sources remain marked unverified. Separate public-reference loaders
outside the registry are not covered by this gate and require their own
release manifests before production use.

Coordinate sources must declare genome_build matching the configured GENOME_BUILD.
