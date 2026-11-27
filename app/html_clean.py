"""Drop active markup from guide HTML before it reaches a browser."""

from __future__ import annotations

import re
from html import escape
from html.parser import HTMLParser

_DROP_TAGS = frozenset(
    {"script", "style", "iframe", "object", "embed", "form", "link", "meta", "base", "svg"}
)
_URL_ATTRS = frozenset({"href", "src", "srcset", "xlink:href", "action", "formaction"})
_BAD_URL = re.compile(r"^\s*(?:javascript|data):", re.IGNORECASE)
_IMG_TOKEN = re.compile(r"\[\[img\s+([^\]]+?)\]\]", re.IGNORECASE)
_LOCAL_IMAGE = re.compile(r"^/images/[A-Za-z0-9][A-Za-z0-9._-]{0,120}\.(?:png|jpe?g|webp)$", re.IGNORECASE)


class _Cleaner(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._open(tag, attrs, close=False)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._open(tag, attrs, close=True)

    def handle_endtag(self, tag: str) -> None:
        name = tag.lower()
        if name in _DROP_TAGS:
            if self._skip:
                self._skip -= 1
            return
        if self._skip:
            return
        self._parts.append(f"</{name}>")

    def handle_data(self, data: str) -> None:
        if self._skip or not data:
            return
        self._parts.append(escape(data))

    def handle_entityref(self, name: str) -> None:
        if not self._skip:
            self._parts.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        if not self._skip:
            self._parts.append(f"&#{name};")

    def handle_comment(self, data: str) -> None:
        return

    def result(self) -> str:
        return "".join(self._parts)

    def _open(self, tag: str, attrs: list[tuple[str, str | None]], *, close: bool) -> None:
        name = tag.lower()
        if name in _DROP_TAGS:
            if not close:
                self._skip += 1
            return
        if self._skip:
            return
        rendered: list[str] = []
        for key, value in attrs:
            attr = key.lower()
            if attr.startswith("on") or attr in {"srcdoc", "style"}:
                continue
            if value is not None and attr in _URL_ATTRS and _BAD_URL.match(value):
                continue
            if value is None:
                rendered.append(escape(key, quote=True))
            else:
                rendered.append(f'{escape(key, quote=True)}="{escape(value, quote=True)}"')
        tail = " /" if close else ""
        gap = f" {' '.join(rendered)}" if rendered else ""
        self._parts.append(f"<{name}{gap}{tail}>")


def _attr(body: str, name: str) -> str:
    matched = re.search(rf"(?:^|\s){name}=(\S+)", body)
    return matched.group(1).strip() if matched else ""


def _alt_text(body: str) -> str:
    matched = re.search(r"(?:^|\s)alt=(.*)$", body)
    return matched.group(1).strip() if matched else ""


def _size(body: str, name: str, default: int) -> int:
    raw = _attr(body, name)
    if not raw.isdigit():
        return default
    value = int(raw)
    if value < 1 or value > 4000:
        return default
    return value


def _picture(src: str, alt: str, width: int, height: int) -> str:
    stem = src.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    mobile = f"/images/promo/mobile/{stem}.jpg"
    tablet = f"/images/promo/tablet/{stem}.jpg"
    desktop = f"/images/promo/desktop/{stem}.jpg"
    safe_alt = escape(alt, quote=True)
    return (
        '<figure class="article-picture"><picture>'
        f'<source media="(max-width: 767px)" srcset="{mobile}" width="640" height="360">'
        f'<source media="(max-width: 1023px)" srcset="{tablet}" width="1024" height="576">'
        f'<img src="{desktop}" alt="{safe_alt}" width="{width}" height="{height}" '
        'loading="lazy" decoding="async">'
        "</picture></figure>"
    )


def expand_article_images(raw: str) -> str:
    """Turn [[img src=/images/name.png w=1280 h=720 alt=...]] into a picture."""

    def replace(match: re.Match[str]) -> str:
        body = match.group(1)
        src = _attr(body, "src")
        if not _LOCAL_IMAGE.match(src):
            return ""
        return _picture(src, _alt_text(body), _size(body, "w", 1280), _size(body, "h", 720))

    return _IMG_TOKEN.sub(replace, raw)


def clean_article_html(raw: str | None) -> str:
    text = expand_article_images(raw or "")
    if not text.strip():
        return ""
    cleaner = _Cleaner()
    cleaner.feed(text)
    cleaner.close()
    return cleaner.result()
