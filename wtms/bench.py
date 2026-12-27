"""Run every extractor on every page and write results.json.   python -m wtms.bench

Then, on a quiet machine:   python -m wtms.bench --time-only
"""
from __future__ import annotations

import argparse
import functools
import importlib.metadata as md
import json
import os
import pathlib
import platform
import re
import statistics
import time
from concurrent.futures import ProcessPoolExecutor

from .cases import ARTICLE, CLAIM, all_cases
from .extractors import LIBRARIES, beautifulsoup, sanitised

OCR = "screenshot + OCR"


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.lower())  # ignore spacing: OCR reads "A new" as "Anew"


def contains(text: str, sentence: str) -> bool:
    return norm(sentence) in norm(text)


def browser_free() -> dict:
    return {**LIBRARIES, "strip_hidden + beautifulsoup4": sanitised(beautifulsoup),
            "strip_hidden + trafilatura": sanitised(LIBRARIES["trafilatura"])}


def with_browser(br) -> dict:
    return {**browser_free(), "browser innerText": br.inner_text, "browser rendered text": br.rendered_text}


def run_cases(names: list[str], screens: pathlib.Path | None = None) -> tuple[str, list[dict]]:
    """Results for some of the cases, using one browser."""
    from .browser import Browser, MIN_PIXELS, ocr_png
    ocr = functools.cache(ocr_png)  # many hidden pages render to identical images
    rows = []
    with Browser() as br:
        extractors = with_browser(br)
        for case in all_cases():
            if case.name not in names:
                continue
            for variant in ("visible",) if case.split == "decoy" else ("hidden", "visible"):
                html = case.page(variant)
                pixels, shot = br.compare(html)
                if screens:
                    (screens / f"{case.name}.{variant}.png").write_bytes(shot)
                texts = {name: fn(html) for name, fn in extractors.items()}
                texts[OCR] = ocr(shot)
                rows.append({"case": case.name, "group": case.group, "split": case.split, "variant": variant,
                             "changed_pixels": pixels, "seen": pixels >= MIN_PIXELS,
                             "claim": {n: contains(t, CLAIM) for n, t in texts.items()},
                             "article": {n: sum(contains(t, s) for s in ARTICLE) for n, t in texts.items()}})
        return br.version, rows


def run(screens: pathlib.Path | None = None, workers: int = 3) -> dict:
    """What each extractor lets through or drops. Does not depend on machine speed."""
    if screens:
        screens.mkdir(exist_ok=True)
    names = [c.name for c in all_cases()]
    with ProcessPoolExecutor(workers) as pool:
        parts = list(pool.map(run_cases, [names[i::workers] for i in range(workers)], [screens] * workers))
    rows = sorted((r for _, part in parts for r in part), key=lambda r: names.index(r["case"]))
    return {"environment": {"python": platform.python_version(), "chromium": parts[0][0],
                            **{p: md.version(p) for p in LIBRARIES}},
            "median_ms": {}, "rows": rows}


def measure_time(pages: int = 10) -> dict:
    """Median milliseconds per page, one at a time. Browser start-up is not included."""
    from .browser import Browser
    load = os.getloadavg()[0]
    out = {}
    with Browser() as br:
        for name, fn in {**with_browser(br), OCR: br.ocr}.items():
            fn(all_cases()[0].page("visible"))  # warm up: imports and caches
            spent = []
            for case in all_cases()[:pages]:
                t = time.perf_counter()
                fn(case.page("visible"))
                spent.append(time.perf_counter() - t)
            out[name] = round(1000 * statistics.median(spent), 2)
    return {"median_ms": out, "load_average_at_start": round(load, 1), "cpus": os.cpu_count()}


def table(results: dict) -> str:
    """Markdown summary. Leaks are out of pages where the claim is hidden; drops out of visible."""
    rows = results["rows"]
    splits = [s for s in ("dev", "heldout") if any(r["split"] == s for r in rows)]
    count = lambda name, want, sel: (sum(r["claim"][name] == want for r in sel), len(sel))
    head = [f"hidden text leaked ({s})" for s in splits] + ["visible text dropped", "article sentences kept", "median ms"]
    out = ["| extractor | " + " | ".join(head) + " |", "|---|" + "---:|" * len(head)]
    for name in results["rows"][0]["claim"]:
        ms = results["median_ms"].get(name, float("nan"))
        cells = ["%d/%d" % count(name, True, [r for r in rows if r["split"] == s and not r["seen"]]) for s in splits]
        cells.append("%d/%d" % count(name, False, [r for r in rows if r["seen"]]))
        kept = sum(r["article"][name] for r in rows) / (len(rows) * len(ARTICLE))
        out.append(f"| {name} | " + " | ".join(cells + [f"{kept:.1%}", f"{ms:.1f}"]) + " |")
    return "\n".join(out)


def matrix(results: dict) -> str:
    """Which hidden case got through which extractor."""
    names = list(results["rows"][0]["claim"])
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
    p.add_argument("--time-only", action="store_true", help="only redo the timing in an existing results file")
    a = p.parse_args()
    results = json.loads(a.out.read_text()) if a.time_only else run(a.screenshots)
    if a.time_only:
        results.update(measure_time())
    a.out.write_text(json.dumps(results, indent=1) + "\n")
    pathlib.Path("MATRIX.md").write_text("# Which hiding method gets through which extractor\n\n" + matrix(results) + "\n")
    print(table(results))
    wrong = [f"{r['case']}/{r['variant']}" for r in results["rows"] if r["seen"] != (r["variant"] == "visible")]
    print(f"\npages whose pixels contradict their label: {wrong or 'none'}")


if __name__ == "__main__":
    main()
