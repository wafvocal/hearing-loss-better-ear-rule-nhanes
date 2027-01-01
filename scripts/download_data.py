"""Downloads the nine NHANES files and checks each one against its recorded checksum."""

import json
import sys
import urllib.request
from pathlib import Path

from ear_rule.data_files import changed_files

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs" / "data_files.json"
FOLDER = ROOT / "data" / "nhanes"


def main() -> int:
    """Fetch missing files, then report any file that differs from the record."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, entry in json.loads(MANIFEST.read_text(encoding="utf-8"))["files"].items():
        if not (FOLDER / name).exists():
            print(f"downloading {name}")
            urllib.request.urlretrieve(entry["url"], FOLDER / name)
    changed = changed_files(FOLDER, MANIFEST)
    print(f"files that differ from the record: {', '.join(changed) or 'none'}")
    return 1 if changed else 0


if __name__ == "__main__":
    sys.exit(main())
