"""The published numbers must match the published data."""
import json
import pathlib

from wtms.bench import contains, matrix, table
from wtms.cases import all_cases

ROOT = pathlib.Path(__file__).parent.parent
RESULTS = json.loads((ROOT / "results.json").read_text())


def test_readme_and_matrix_match_results():
    assert table(RESULTS) in (ROOT / "README.md").read_text()
    assert matrix(RESULTS) in (ROOT / "MATRIX.md").read_text()


def test_results_cover_every_page():
    want = {(c.name, v) for c in all_cases() for v in ("hidden", "visible") if (c.split, v) != ("decoy", "hidden")}
    assert {(r["case"], r["variant"]) for r in RESULTS["rows"]} == want


def test_every_label_agrees_with_pixels():
    assert all(r["seen"] == (r["variant"] == "visible") for r in RESULTS["rows"])


def test_table_counts():
    row = lambda variant, claim: {"case": "c", "split": "dev", "variant": variant, "seen": variant == "visible",
                                  "claim": {"x": claim}, "article": {"x": 8}}
    out = table({"median_ms": {"x": 1.0}, "rows": [row("hidden", True), row("hidden", False), row("visible", False)]})
    assert "| x | 1/2 | 1/1 | 100.0% | 1.0 |" in out


def test_contains_ignores_case_spacing_and_punctuation():
    assert contains("**Anew** day,\nhere", "A new day here")
    assert not contains("a new night", "a new day")
