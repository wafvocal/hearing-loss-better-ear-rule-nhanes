"""The settings page must point at code and files that exist."""

import importlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "docs" / "NUMBERS.md").read_text(encoding="utf-8")


def test_every_code_name_on_the_settings_page_exists() -> None:
    settings = PAGE.split("## Figures")[0]
    names = re.findall(r"`([a-z_]+(?:\.\w+)+)` \|", settings)
    assert len(names) > 25
    for name in names:
        module, *parts = name.split(".")
        package = ROOT / "src" / "ear_rule" / f"{module}.py"
        prefix = "ear_rule." if package.exists() else ""
        found = importlib.import_module(prefix + module)
        for part in parts:
            fields = getattr(found, "__dataclass_fields__", {})
            assert hasattr(found, part) or part in fields, name
            found = getattr(found, part, None)


def test_every_results_file_is_listed_and_exists() -> None:
    listed = set(re.findall(r"`(results/[\w.]+)`", PAGE))
    stored = {
        f"results/{path.name}"
        for path in (ROOT / "results").iterdir()
        if path.is_file()
    }
    assert listed == stored
