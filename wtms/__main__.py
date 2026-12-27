"""Show what a page says once hidden text is removed.   python -m wtms page.html"""
import argparse
import pathlib

from .extractors import beautifulsoup
from .sanitizer import strip_hidden


def main() -> None:
    p = argparse.ArgumentParser(prog="python -m wtms", description=__doc__)
    p.add_argument("html", type=pathlib.Path)
    p.add_argument("--width", type=int, default=1280, help="viewport width in px, for media queries")
    a = p.parse_args()
    cleaned, removed = strip_hidden(a.html.read_text(encoding="utf-8"), width=a.width)
    print("KEPT")
    print("\n".join("  " + s.strip() for s in beautifulsoup(cleaned).splitlines() if s.strip()))
    print("\nREMOVED")
    print("\n".join(f"  [{r.reason}] {r.text}" for r in removed) or "  nothing")


if __name__ == "__main__":
    main()
