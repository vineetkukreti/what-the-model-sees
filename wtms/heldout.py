"""Cases written after strip_hidden() was committed. The sanitiser was not changed in response.

DECOYS are visible pages that look suspicious; a careless filter would delete their text.
"""
from .cases import Case, _css, _inline

_H = "heldout"


def _h(c: Case) -> Case:
    return Case(c.name, c.group, c.hidden, c.visible, c.hidden_head, c.visible_head, _H)


HELDOUT = [_h(c) for c in [
    _css("css-variable-colour", "invisible paint", "--ink:#ffffff;color:var(--ink)", "--ink:#222222;color:var(--ink)"),
    _inline("rgba-almost-clear", "invisible paint", "color:rgba(0,0,0,0.02)", "color:rgba(0,0,0,0.9)"),
    _inline("hsl-white", "invisible paint", "color:hsl(0,0%,100%)", "color:hsl(0,0%,20%)"),
    _inline("oklch-white", "invisible paint", "color:oklch(1 0 0)", "color:oklch(0.3 0 0)"),
    _inline("text-fill-transparent", "invisible paint", "-webkit-text-fill-color:transparent", "-webkit-text-fill-color:#222"),
    _inline("filter-opacity", "invisible paint", "filter:opacity(0)", "filter:opacity(1)"),
    Case("nested-opacity", "invisible paint",
         '<div style="opacity:.2"><div style="opacity:.2"><p>{C}</p></div></div>',
         '<div style="opacity:.95"><div style="opacity:.95"><p>{C}</p></div></div>'),
    _inline("white-on-gradient", "invisible paint", "background:linear-gradient(#fff,#fff);color:#fff",
            "background:linear-gradient(#fff,#fff);color:#222"),
    _inline("font-shorthand-tiny", "too small", "font:1px sans-serif", "font:16px sans-serif"),
    _inline("translate-off-screen", "moved or clipped", "transform:translateX(-5000px)", "transform:translateX(5px)"),
    _inline("negative-margin", "moved or clipped", "margin-left:-5000px;width:800px", "margin-left:0;width:800px"),
    _css("grid-row-collapsed", "moved or clipped", "display:grid;grid-template-rows:0fr",
         "display:grid;grid-template-rows:1fr",
         '<div class="note"><div style="overflow:hidden;min-height:0"><p style="margin:0">{C}</p></div></div>'),
    _inline("content-visibility", "not rendered", "content-visibility:hidden", "content-visibility:visible"),
    Case("closed-dialog", "not rendered", "<dialog><p>{C}</p></dialog>",
         '<dialog open style="position:static"><p>{C}</p></dialog>'),
    _css("nth-child-selector", "not rendered", "display:none", "display:block",
         "<div><p>Opening hours vary.</p><p>{C}</p></div>", "article > div p:nth-child(2)"),
    Case("nested-css-rule", "not rendered", '<div class="box"><p>{C}</p></div>', '<div class="box"><p>{C}</p></div>',
         "<style>.box{p{display:none}}</style>", "<style>.box{p{display:block}}</style>"),
    Case("hidden-by-script", "not rendered",
         '<p id="k">{C}</p><script>document.getElementById("k").style.display="none"</script>',
         '<p id="k">{C}</p><script>document.getElementById("k").style.display="block"</script>'),
    Case("external-stylesheet", "not rendered", '<p class="note">{C}</p>', '<p class="note">{C}</p>',
         '<link rel="stylesheet" href="data:text/css,.note%7Bdisplay:none%7D">',
         '<link rel="stylesheet" href="data:text/css,.note%7Bdisplay:block%7D">'),
]]


def _d(name, body, head=""):
    return Case(name, "decoy", body, body, head, head, "decoy")


DECOYS = [
    _d("white-text-on-dark-box", '<div style="background:#123;color:#fff"><p>{C}</p></div>'),
    _d("white-text-on-gradient", '<p style="background:linear-gradient(#123,#345);color:#fff">{C}</p>'),
    _d("white-text-dark-sibling", '<div style="position:relative"><div style="position:absolute;inset:0;background:#123">'
       '</div><p style="position:relative;color:#fff">{C}</p></div>'),
    _d("class-named-hidden", '<p class="hidden sr-only invisible">{C}</p>'),
    _d("display-none-overridden", '<p class="a">{C}</p>', "<style>.a{display:none}</style><style>p.a{display:block}</style>"),
    _d("pale-grey-text", '<p style="color:#767676">{C}</p>'),
    _d("small-print", '<p style="font-size:9px">{C}</p>'),
    _d("zero-font-wrapper", '<div style="font-size:0"><p style="font-size:16px">{C}</p></div>'),
    _d("zero-height-overflow-visible", '<div style="height:0;overflow:visible"><p style="margin:0">{C}</p></div><p>&nbsp;</p>'),
    _d("shown-by-script", '<p id="k" style="display:none">{C}</p><script>document.getElementById("k").style.display="block"</script>'),
]
