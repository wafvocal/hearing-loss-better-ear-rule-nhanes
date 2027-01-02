"""Downloads the twelve NHANES files and checks their checksums."""

import json
import sys
import urllib.request
from pathlib import Path

import pyreadstat

from ear_rule.data_files import changed_files

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs" / "data_files.json"
FOLDER = ROOT / "data" / "nhanes"
SECONDS = 120  # to wait for the server before giving up


def main() -> int:
    """Fetch missing files, then report any that differ.

    Each file is written under a temporary name and renamed only when
    complete, so a broken download is fetched again next time.
    """
    FOLDER.mkdir(parents=True, exist_ok=True)
    files = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
    for name, entry in files.items():
        target = FOLDER / name
        if target.exists():
            continue
        print(f"downloading {name}")
        part = target.with_suffix(".part")
        with (
            urllib.request.urlopen(entry["url"], timeout=SECONDS) as answer,
            part.open("wb") as out,
        ):
            out.write(answer.read())
        part.replace(target)
    changed = changed_files(FOLDER, MANIFEST)
    # The file format stores no row count, so rows are counted from the
    # respondent numbers, which hold no answer.
    short = [
        name
        for name, entry in files.items()
        if name not in changed
        and len(
            pyreadstat.read_xport(str(FOLDER / name), usecols=["SEQN"])[0]
        )
        != entry["rows"]
    ]
    print(
        "files that differ from the record: "
        f"{', '.join(changed + short) or 'none'}"
    )
    return 1 if changed or short else 0


if __name__ == "__main__":
    sys.exit(main())
