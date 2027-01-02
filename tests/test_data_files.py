"""A changed or missing data file must be reported by name."""

import json
from pathlib import Path

from ear_rule.data_files import changed_files, file_digest


def test_changed_and_missing_files_are_named(tmp_path: Path) -> None:
    (tmp_path / "same.xpt").write_bytes(b"a")
    (tmp_path / "edited.xpt").write_bytes(b"b")
    digest = file_digest(tmp_path / "same.xpt")
    manifest = tmp_path / "files.json"
    entries = {
        name: {"sha256": digest}
        for name in ("same.xpt", "edited.xpt", "gone.xpt")
    }
    manifest.write_text(json.dumps({"files": entries}), encoding="utf-8")
    assert changed_files(tmp_path, manifest) == ["edited.xpt", "gone.xpt"]
