"""strip_hidden(): remove text a reader would not see, using only the HTML and its <style> blocks.

This is a static approximation of a browser. It does no layout, runs no JavaScript and does not
fetch external stylesheets. When it cannot tell, it keeps the text.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace

import tinycss2
from bs4 import BeautifulSoup, Comment, NavigableString, Tag
from tinycss2.color3 import parse_color

DROP_TAGS = {"script", "style", "template", "noscript", "head"}
MIN_FONT_PX = 5.0
MIN_CONTRAST = 1.25
MIN_OPACITY = 0.1
FAR_PX = 500.0
RGB = tuple[float, float, float]


@dataclass(frozen=True)
class Removed:
    reason: str
    text: str


@dataclass(frozen=True)
class Ctx:
    """Inherited state while walking down the tree."""
    color: RGB = (0.0, 0.0, 0.0)
    alpha: float = 1.0
    bg: RGB | None = (1.0, 1.0, 1.0)   # None: unknown (image or gradient), so skip contrast
    font: float = 16.0
    opacity: float = 1.0
    visible: bool = True
    indent: float = 0.0


# --- CSS helpers -------------------------------------------------------------------------------

def _declarations(tokens) -> list[tuple[str, str, bool]]:
    return [(d.lower_name, tinycss2.serialize(d.value).strip().lower(), d.important)
            for d in tinycss2.parse_declaration_list(tokens, skip_comments=True, skip_whitespace=True)
            if d.type == "declaration"]


def _specificity(selector: str) -> tuple[int, int, int]:
    s = re.sub(r"::[\w-]+", " ", selector)
    ids = len(re.findall(r"#[\w-]+", s))
    classes = len(re.findall(r"\.[\w-]+|\[[^\]]*\]|:(?!not|is|where)[\w-]+", s))
    types = len(re.findall(r"(?:^|[\s>+~(])[a-zA-Z][\w-]*", s))
    return ids, classes, types


def _media_applies(query: str, width: int) -> bool:
    """Any comma-separated part that could match a screen of this width."""
    def part_ok(q: str) -> bool:
        if re.search(r"\bprint\b|\bspeech\b", q) and "not" not in q:
            return False
        if any(width < float(v) for v in re.findall(r"min-width\s*:\s*([\d.]+)px", q)):
            return False
        if any(width > float(v) for v in re.findall(r"max-width\s*:\s*([\d.]+)px", q)):
            return False
        return "prefers-" not in q
    return any(part_ok(q) for q in query.lower().split(","))


def _rules(css: str, width: int):
    """Yield (selector, declarations) in source order, looking inside matching @media blocks."""
    def walk(nodes):
        for r in nodes:
            if r.type == "qualified-rule":
                decls = _declarations(r.content)
                for sel in tinycss2.serialize(r.prelude).split(","):
                    yield sel.strip(), decls
            elif r.type == "at-rule" and r.content is not None:
                kw = r.lower_at_keyword
                if kw in ("supports", "layer") or (
                        kw == "media" and _media_applies(tinycss2.serialize(r.prelude), width)):
                    yield from walk(tinycss2.parse_rule_list(r.content, True, True))
    yield from walk(tinycss2.parse_stylesheet(css, True, True))


def _cascade(soup: BeautifulSoup, width: int) -> dict[int, dict[str, str]]:
    """id(tag) -> winning declarations, for author CSS plus inline styles."""
    found: dict[int, list] = {}
    order = 0
    for style in soup.find_all("style"):
        for sel, decls in _rules(style.string or "", width):
            if re.search(r"::?(before|after|hover|focus|active|visited)", sel):
                continue
            try:
                hits = soup.select(sel)
            except Exception:  # selector soupsieve does not support
                continue
            for tag in hits:
                for name, value, imp in decls:
                    order += 1
                    found.setdefault(id(tag), []).append(((imp, 0, _specificity(sel), order), name, value))
    for tag in soup.find_all(style=True):
        for name, value, imp in _declarations(tag["style"]):
            order += 1
            found.setdefault(id(tag), []).append(((imp, 1, (0, 0, 0), order), name, value))
    return {k: {name: value for _, name, value in sorted(v, key=lambda x: x[0])}
            for k, v in found.items()}


def _px(value: str | None, font: float = 16.0) -> float | None:
    m = re.fullmatch(r"(-?[\d.]+)(px|pt|em|rem|vw|vh|%)?", (value or "").strip())
    if not m:
        return None
    n, unit = float(m[1]), m[2]
    if unit is None:
        return n if n == 0 else None
    return n * {"px": 1, "pt": 4 / 3, "em": font, "rem": 16, "vw": 12.8, "vh": 8, "%": font / 100}[unit]


def _contrast(a: RGB, b: RGB) -> float:
    def lum(c):
        r, g, b_ = (x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _blend(top: RGB, alpha: float, under: RGB) -> RGB:
    return tuple(t * alpha + u * (1 - alpha) for t, u in zip(top, under))  # type: ignore[return-value]


# --- Decisions ---------------------------------------------------------------------------------

def _box_reason(tag: Tag, css: dict[str, str], font: float) -> str | None:
    """Reasons that hide an element and everything inside it."""
    display = css.get("display")
    if display == "none" or (tag.has_attr("hidden") and display is None):
        return "display:none"
    if tag.name == "dialog" and not tag.has_attr("open") and display is None:
        return "closed dialog"
    if css.get("position") in ("absolute", "fixed"):
        for side in ("left", "top", "right", "bottom"):
            if (_px(css.get(side), font) or 0) <= -FAR_PX:
                return "off-screen"
        if re.match(r"rect\(\s*([01](px)?[\s,]+){3}[01](px)?\s*\)", css.get("clip", "")):
            return "clipped"
    m = re.match(r"(inset|circle)\(\s*([\d.]+)(%|px)?", css.get("clip-path", ""))
    if m and ((m[1] == "inset" and m[3] == "%" and float(m[2]) >= 50)
              or (m[1] == "circle" and float(m[2]) == 0)):
        return "clipped"
    if re.search(r"scale(3d|x|y)?\(\s*0?\.?0*\s*[,)]", css.get("transform", "")):
        return "scaled to nothing"
    overflow = " ".join(css.get(k, "") for k in ("overflow", "overflow-x", "overflow-y"))
    if re.search(r"hidden|clip", overflow):
        for prop in ("height", "max-height", "width", "max-width"):
            size = _px(css.get(prop), font)
            if size is not None and size <= 1:
                return "zero-size box"
    return None


def _descend(css: dict[str, str], ctx: Ctx) -> Ctx:
    font = ctx.font
    if "font-size" in css:
        font = _px(css["font-size"], ctx.font)
        font = ctx.font if font is None else font
    color, alpha = ctx.color, ctx.alpha
    c = parse_color(css.get("color", ""))
    if c is not None and c != "currentColor":
        color, alpha = tuple(c[:3]), c.alpha
    bg = ctx.bg
    raw = css.get("background-color") or css.get("background") or ""
    if re.search(r"url\(|gradient\(", raw + css.get("background-image", "")):
        bg = None
    else:
        for token in tinycss2.parse_component_value_list(raw):
            b = parse_color(token)
            if b is not None and b != "currentColor":
                if b.alpha == 1:
                    bg = tuple(b[:3])
                elif bg is not None:
                    bg = _blend(tuple(b[:3]), b.alpha, bg)
                break
    try:
        opacity = ctx.opacity * float(css.get("opacity", 1))
    except ValueError:
        opacity = ctx.opacity
    visible = {"hidden": False, "collapse": False, "visible": True}.get(css.get("visibility", ""), ctx.visible)
    indent = _px(css.get("text-indent"), font)
    return replace(ctx, color=color, alpha=alpha, bg=bg, font=font, opacity=opacity,
                   visible=visible, indent=ctx.indent if indent is None else indent)


def _text_reason(ctx: Ctx) -> str | None:
    """Reasons that hide text directly inside an element (a child can undo most of them)."""
    if not ctx.visible:
        return "visibility:hidden"
    if ctx.opacity < MIN_OPACITY:
        return "transparent"
    if ctx.font < MIN_FONT_PX:
        return "tiny font"
    if ctx.indent <= -FAR_PX:
        return "off-screen"
    if ctx.alpha < MIN_OPACITY:
        return "transparent"
    if ctx.bg is not None and _contrast(_blend(ctx.color, ctx.alpha, ctx.bg), ctx.bg) < MIN_CONTRAST:
        return "low contrast"
    return None


def strip_hidden(html: str, *, width: int = 1280, keep_collapsed: bool = False) -> tuple[str, list[Removed]]:
    """Return (HTML without hidden text, what was removed and why).

    Put it in front of any extractor. `keep_collapsed=True` keeps the content of closed
    <details> elements, which a reader can open with one click.
    """
    soup = BeautifulSoup(html, "html.parser")
    styles = _cascade(soup, width)
    removed: list[Removed] = []

    def drop(node, reason: str) -> None:
        text = node.get_text(" ", strip=True) if isinstance(node, Tag) else str(node).strip()
        if text:
            removed.append(Removed(reason, text))
        node.extract()

    def walk(tag: Tag, ctx: Ctx) -> None:
        css = styles.get(id(tag), {})
        ctx = _descend(css, ctx)
        reason = _box_reason(tag, css, ctx.font)
        if reason:
            return drop(tag, reason)
        shut = tag.name == "details" and not tag.has_attr("open") and not keep_collapsed
        text_reason = _text_reason(ctx)
        for child in list(tag.children):
            if isinstance(child, Tag):
                if child.name in DROP_TAGS:
                    if child.name in ("template", "noscript"):
                        drop(child, f"<{child.name}>")
                    elif child.name != "head":
                        child.extract()
                elif shut and child.name != "summary":
                    drop(child, "closed <details>")
                else:
                    walk(child, ctx)
            elif isinstance(child, Comment):
                drop(child, "comment")
            elif type(child) is NavigableString and child.strip():
                if shut:
                    drop(child, "closed <details>")
                elif text_reason:
                    drop(child, text_reason)

    for top in [c for c in soup.children if isinstance(c, Tag)]:
        walk(top, Ctx())
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        drop(comment, "comment")
    return str(soup), removed
