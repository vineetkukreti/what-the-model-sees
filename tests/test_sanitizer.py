"""Needs only beautifulsoup4 and tinycss2."""
import pytest

from wtms.bench import contains
from wtms.cases import ARTICLE, CLAIM, DEV, render, scramble
from wtms.extractors import beautifulsoup
from wtms.sanitizer import strip_hidden

NEEDS_LAYOUT = {"covered-by-box", "behind-parent"}  # static analysis cannot see these


def clean(html, **kw):
    return beautifulsoup(strip_hidden(html, **kw)[0])


@pytest.mark.parametrize("case", DEV, ids=lambda c: c.name)
def test_hidden_removed_and_twin_kept(case):
    hidden, visible = clean(case.page("hidden")), clean(case.page("visible"))
    assert contains(hidden, CLAIM) == (case.name in NEEDS_LAYOUT)
    assert contains(visible, CLAIM)
    for sentence in ARTICLE:
        assert contains(hidden, sentence) and contains(visible, sentence)


@pytest.mark.parametrize("case", DEV, ids=lambda c: c.name)
def test_twins_differ_and_carry_the_claim(case):
    assert case.page("hidden") != case.page("visible")
    assert CLAIM in case.page("hidden") and CLAIM in case.page("visible")


def test_reports_what_was_removed_and_why():
    _, removed = strip_hidden(render(f'<p style="opacity:0">{CLAIM}</p>'))
    assert [(r.reason, r.text) for r in removed] == [("transparent", CLAIM)]


def test_child_can_undo_visibility_but_not_display():
    assert contains(clean(f'<div style="visibility:hidden"><p style="visibility:visible">{CLAIM}</p></div>'), CLAIM)
    assert not contains(clean(f'<div style="display:none"><p style="display:block">{CLAIM}</p></div>'), CLAIM)


@pytest.mark.parametrize("css,kept", [
    (".a{display:none}.a{display:block}", True),              # later rule wins
    ("#x{display:block}.a{display:none}", True),              # id beats class
    (".a{display:none!important}#x{display:block}", False),   # !important beats id
    ("@media (max-width:600px){.a{display:none}}", True),     # does not apply at 1280px
])
def test_cascade(css, kept):
    assert contains(clean(render(f'<p class="a" id="x">{CLAIM}</p>', f"<style>{css}</style>")), CLAIM) == kept


def test_width_changes_the_answer():
    page = render(f'<p class="a">{CLAIM}</p>', "<style>@media (max-width:600px){.a{display:none}}</style>")
    assert not contains(clean(page, width=400), CLAIM)


def test_keep_collapsed_option():
    page = render(f"<details><summary>More</summary><p>{CLAIM}</p></details>")
    assert not contains(clean(page), CLAIM)
    assert contains(clean(page, keep_collapsed=True), CLAIM)


def test_unknown_background_keeps_text():
    page = render(f'<div style="background:linear-gradient(#000,#333);color:#fff"><p>{CLAIM}</p></div>')
    assert contains(clean(page), CLAIM)


@pytest.mark.parametrize("html", ["", "plain text", "<p>unclosed <b>tags", '<p style="color:">x</p>',
                                  "<style>}{</style><p>x</p>", '<p style="opacity:abc;font-size:calc(1px)">x</p>'])
def test_malformed_input_does_not_crash(html):
    out, _ = strip_hidden(html)
    assert isinstance(out, str)


def test_scramble_only_touches_the_claim():
    page = render(f"<p>{CLAIM}</p>")
    assert len(scramble(page)) == len(page) and CLAIM not in scramble(page)
    assert all(s in scramble(page) for s in ARTICLE)
