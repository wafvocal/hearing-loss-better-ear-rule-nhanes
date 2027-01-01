"""The nine NHANES files this project uses, with a checksum for each."""

import hashlib
import json
from pathlib import Path


def file_digest(path: Path) -> str:
    """Return the SHA-256 of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def changed_files(folder: Path, manifest: Path) -> list[str]:
    """Return the names of files that are missing or differ from the recorded checksum."""
    recorded = json.loads(manifest.read_text(encoding="utf-8"))["files"]
    return [
        name
        for name, entry in sorted(recorded.items())
        if not (folder / name).exists() or file_digest(folder / name) != entry["sha256"]
    ]
