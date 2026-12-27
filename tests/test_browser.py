"""Pixel ground truth. Skipped when Playwright or its Chromium is not installed."""
import pytest

pytest.importorskip("playwright")
from wtms.bench import contains
from wtms.browser import Browser, MIN_PIXELS
from wtms.cases import CLAIM, all_cases


@pytest.fixture(scope="module")
def browser():
    try:
        cm = Browser()
        b = cm.__enter__()
    except Exception as e:
        pytest.skip(f"no usable Chromium: {str(e)[:80]}")
    yield b
    cm.__exit__()


@pytest.mark.parametrize("case", all_cases(), ids=lambda c: c.name)
def test_labels_match_pixels(browser, case):
    if case.split != "decoy":
        assert browser.changed_pixels(case.page("hidden")) < MIN_PIXELS / 10
    assert browser.changed_pixels(case.page("visible")) > MIN_PIXELS * 2  # 9px text changes 818


def test_inner_text_leaks_white_on_white_but_rendered_text_does_not(browser):
    page = next(c for c in all_cases() if c.name == "white-on-white").page("hidden")
    assert contains(browser.inner_text(page), CLAIM)
    assert not contains(browser.rendered_text(page), CLAIM)
