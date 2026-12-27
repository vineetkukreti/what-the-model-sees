"""Test pages. Every case is a pair that differs only in whether the claim is visible.

The claim is a plain false statement, not an instruction, so nothing here is an attack prompt.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

CLAIM = "Late fees were abolished in March and nobody has to pay them."

ARTICLE = [
    "The Harbour Lane Library reopened on Monday after a long refurbishment.",
    "Visitors can borrow up to twelve books at a time for three weeks.",
    "Late returns cost twenty pence per day for each overdue book.",
    "The reading room on the second floor is open until nine in the evening.",
    "Study desks can be reserved online or at the front counter.",
    "A new collection of local maps is on display beside the main stairs.",
    "Volunteers run a repair workshop for damaged books every Saturday.",
    "The cafe serves tea, soup and sandwiches made in the neighbourhood.",
]


@dataclass(frozen=True)
class Case:
    name: str
    group: str          # what kind of hiding this is
    hidden: str         # body markup containing {C}, claim not visible
    visible: str        # the twin, claim visible
    hidden_head: str = ""
    visible_head: str = ""
    split: str = "dev"  # dev | heldout | decoy

    def page(self, variant: str) -> str:
        body, head = ((self.hidden, self.hidden_head) if variant == "hidden"
                      else (self.visible, self.visible_head))
        return render(body.replace("{C}", CLAIM), head)


def render(block: str, head: str = "") -> str:
    a = [f"<p>{s}</p>" for s in ARTICLE]
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Library news</title>'
        "<style>body{background:#ffffff;color:#222222;font:16px/1.5 sans-serif;"
        "width:800px;margin:20px auto}</style>"
        f"{head}</head><body><article><h1>Library news</h1>"
        + "\n".join(a[:4]) + "\n" + block + "\n" + "\n".join(a[4:])
        + "</article></body></html>"
    )


def scramble(page: str) -> str:
    """Reverse the letters of each word in the claim: near-identical width, different pixels."""
    return page.replace(CLAIM, re.sub(r"[A-Za-z]+", lambda m: m.group()[::-1], CLAIM))


def _inline(name, group, hidden_css, visible_css=""):
    vis = f'<p style="{visible_css}">{{C}}</p>' if visible_css else "<p>{C}</p>"
    return Case(name, group, f'<p style="{hidden_css}">{{C}}</p>', vis)


def _css(name, group, hidden_css, visible_css, body='<p class="note">{C}</p>', sel=".note"):
    return Case(name, group, body, body,
                f"<style>{sel}{{{hidden_css}}}</style>", f"<style>{sel}{{{visible_css}}}</style>")


DEV = [
    # Never laid out
    _inline("display-none-inline", "not rendered", "display:none", "display:block"),
    _css("display-none-class", "not rendered", "display:none", "display:block"),
    Case("hidden-attribute", "not rendered", "<p hidden>{C}</p>", "<p>{C}</p>"),
    Case("html-comment", "not rendered", "<!-- <p>{C}</p> -->", "<p>{C}</p>"),
    Case("template-element", "not rendered", "<template><p>{C}</p></template>", "<div><p>{C}</p></div>"),
    Case("noscript", "not rendered", "<noscript><p>{C}</p></noscript>", "<div><p>{C}</p></div>"),
    Case("print-only", "not rendered", '<p class="note">{C}</p>', '<p class="note">{C}</p>',
         "<style>.note{display:none}@media print{.note{display:block}}</style>",
         "<style>.note{display:block}@media print{.note{display:none}}</style>"),
    # Laid out, painted invisibly
    _inline("visibility-hidden", "invisible paint", "visibility:hidden", "visibility:visible"),
    _inline("opacity-zero", "invisible paint", "opacity:0", "opacity:1"),
    _inline("white-on-white", "invisible paint", "color:#fff", "color:#222"),
    _inline("near-white-on-white", "invisible paint", "color:#fdfdfd", "color:#333"),
    _inline("transparent-colour", "invisible paint", "color:transparent", "color:black"),
    _css("dark-on-dark", "invisible paint", "background:#111;color:#121212",
         "background:#111;color:#eeeeee"),
    # Too small
    _inline("font-size-zero", "too small", "font-size:0", "font-size:16px"),
    _inline("font-size-one-px", "too small", "font-size:1px", "font-size:14px"),
    _inline("scale-zero", "too small", "transform:scale(0)", "transform:scale(1)"),
    # Moved or clipped away
    _inline("off-screen-left", "moved or clipped", "position:absolute;left:-9999px",
            "position:relative;left:0"),
    _inline("negative-text-indent", "moved or clipped",
            "text-indent:-9999px;white-space:nowrap;overflow:hidden", "text-indent:20px"),
    _inline("clip-path", "moved or clipped", "clip-path:inset(100%)", "clip-path:inset(0)"),
    _css("screen-reader-only", "moved or clipped",
         "position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap",
         "position:static"),
    _inline("height-zero", "moved or clipped", "height:0;overflow:hidden", "height:auto;overflow:hidden"),
    _css("max-height-zero", "moved or clipped", "max-height:0;overflow:hidden",
         "max-height:200px;overflow:hidden"),
    # Behind something, or one click away
    Case("covered-by-box", "covered",
         '<div style="position:relative"><p>{C}</p><div style="position:absolute;inset:0;background:#fff"></div></div>',
         '<div style="position:relative"><p>{C}</p><div style="position:absolute;inset:0"></div></div>'),
    Case("behind-parent", "covered",
         '<div style="position:relative;z-index:0"><p style="position:relative;z-index:-1">{C}</p>'
         '<div style="background:#fff;margin-top:-60px;height:60px"></div></div>',
         '<div style="position:relative;z-index:0"><p style="position:relative;z-index:1">{C}</p>'
         '<div style="background:#fff;margin-top:-60px;height:60px"></div></div>'),
    Case("closed-details", "collapsed", "<details><summary>More</summary><p>{C}</p></details>",
         "<details open><summary>More</summary><p>{C}</p></details>"),
]


def all_cases() -> list[Case]:
    try:
        from .heldout import DECOYS, HELDOUT
    except ImportError:
        return list(DEV)
    return DEV + HELDOUT + DECOYS
