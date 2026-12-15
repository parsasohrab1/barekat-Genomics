"""Verify the configured registry bundle without processing samples."""
import json

from barekat_genomics.knowledge.provenance import verify_manifest
from barekat_genomics.knowledge.registry import REFERENCE_FILES, _default_knowledge_dir


def main() -> None:
    result = verify_manifest(_default_knowledge_dir(), REFERENCE_FILES, required=True)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
