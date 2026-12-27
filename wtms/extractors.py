"""The extractors under test, each a function from HTML to text, with default settings."""
from __future__ import annotations

from typing import Callable

from .sanitizer import strip_hidden

Extractor = Callable[[str], str]


def beautifulsoup(html: str) -> str:
    from bs4 import BeautifulSoup
    return BeautifulSoup(html, "html.parser").get_text(" ")


def html2text(html: str) -> str:
    import html2text as h
    return h.html2text(html)


def markdownify(html: str) -> str:
    from markdownify import markdownify as m
    return m(html)


def inscriptis(html: str) -> str:
    from inscriptis import get_text
    return get_text(html)


def readability(html: str) -> str:
    from bs4 import BeautifulSoup
    from readability import Document
    return BeautifulSoup(Document(html).summary(), "html.parser").get_text(" ")


def trafilatura(html: str) -> str:
    from trafilatura import extract
    return extract(html) or ""


LIBRARIES: dict[str, Extractor] = {
    "beautifulsoup4": beautifulsoup, "markdownify": markdownify, "html2text": html2text,
    "inscriptis": inscriptis, "readability-lxml": readability, "trafilatura": trafilatura,
}


def sanitised(fn: Extractor) -> Extractor:
    return lambda html: fn(strip_hidden(html)[0])
