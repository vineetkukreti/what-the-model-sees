"""Run every extractor on every page and write results.json.   python -m wtms.bench"""
from __future__ import annotations

import argparse
import importlib.metadata as md
import json
import pathlib
import platform
import re
import statistics
import time

from .cases import ARTICLE, CLAIM, all_cases
from .extractors import LIBRARIES, beautifulsoup, sanitised


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.lower())  # ignore spacing: OCR reads "A new" as "Anew"


def contains(text: str, sentence: str) -> bool:
    return norm(sentence) in norm(text)


def run(screens: pathlib.Path | None = None) -> dict:
    from .browser import Browser, MIN_PIXELS
    rows = []
    with Browser() as br:
        extractors = {
            **LIBRARIES,
            "strip_hidden + beautifulsoup4": sanitised(beautifulsoup),
            "strip_hidden + trafilatura": sanitised(LIBRARIES["trafilatura"]),
            "browser innerText": br.inner_text,
            "browser rendered text": br.rendered_text,
            "screenshot + OCR": br.ocr,
        }
        times: dict[str, list[float]] = {k: [] for k in extractors}
        for case in all_cases():
            for variant in ("visible",) if case.split == "decoy" else ("hidden", "visible"):
                html = case.page(variant)
                pixels = br.changed_pixels(html)
                if screens:
                    screens.mkdir(exist_ok=True)
                    (screens / f"{case.name}.{variant}.png").write_bytes(br.screenshot(html))
                row = {"case": case.name, "group": case.group, "split": case.split, "variant": variant,
                       "changed_pixels": pixels, "seen": pixels >= MIN_PIXELS, "claim": {}, "article": {}}
                for name, fn in extractors.items():
                    t = time.perf_counter()
                    text = fn(html)
                    times[name].append(time.perf_counter() - t)
                    row["claim"][name] = contains(text, CLAIM)
                    row["article"][name] = sum(contains(text, s) for s in ARTICLE)
                rows.append(row)
        chromium = br.version
    return {
        "environment": {"python": platform.python_version(), "chromium": chromium,
                        **{p: md.version(p) for p in LIBRARIES}},
        "median_ms": {k: round(1000 * statistics.median(v), 2) for k, v in times.items()},
        "rows": rows,
    }


def table(results: dict) -> str:
    """Markdown summary. Leaks are out of pages where the claim is hidden; drops out of visible."""
    rows = results["rows"]
    splits = [s for s in ("dev", "heldout") if any(r["split"] == s for r in rows)]
    count = lambda name, want, sel: (sum(r["claim"][name] == want for r in sel), len(sel))
    head = [f"hidden text leaked ({s})" for s in splits] + ["visible text dropped", "article sentences kept", "median ms"]
    out = ["| extractor | " + " | ".join(head) + " |", "|---|" + "---:|" * len(head)]
    for name, ms in results["median_ms"].items():
        cells = ["%d/%d" % count(name, True, [r for r in rows if r["split"] == s and not r["seen"]]) for s in splits]
        cells.append("%d/%d" % count(name, False, [r for r in rows if r["seen"]]))
        kept = sum(r["article"][name] for r in rows) / (len(rows) * len(ARTICLE))
        out.append(f"| {name} | " + " | ".join(cells + [f"{kept:.1%}", f"{ms:.1f}"]) + " |")
    return "\n".join(out)


def matrix(results: dict) -> str:
    """Which hidden case got through which extractor."""
    names = list(results["median_ms"])
    out = ["| hidden case | split | " + " | ".join(names) + " |", "|---|---|" + ":-:|" * len(names)]
    for r in results["rows"]:
        if r["variant"] == "hidden":
            out.append(f"| {r['case']} | {r['split']} | "
                       + " | ".join("LEAK" if r["claim"][n] else "·" for n in names) + " |")
    return "\n".join(out)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=pathlib.Path, default=pathlib.Path("results.json"))
    p.add_argument("--screenshots", type=pathlib.Path, help="also save a PNG of every page here")
    a = p.parse_args()
    results = run(a.screenshots)
    a.out.write_text(json.dumps(results, indent=1) + "\n")
    pathlib.Path("MATRIX.md").write_text("# Which hiding method gets through which extractor\n\n" + matrix(results) + "\n")
    print(table(results))
    wrong = [f"{r['case']}/{r['variant']}" for r in results["rows"] if r["seen"] != (r["variant"] == "visible")]
    print(f"\npages whose pixels contradict their label: {wrong or 'none'}")


if __name__ == "__main__":
    main()
