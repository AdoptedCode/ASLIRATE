"""Read a product or loan page from a link the user pasted ("Check a link").

No model here: this module fetches the page and cuts its text into candidate blocks.
The blocks then go to page.rank_sections (Param 2 Embedding), like the extension's.

- Only http/https on ports 80/443, and only to public addresses (no localhost or
  private networks), checked again after every redirect. At most 6 MB, 20 seconds.
- The request says who it is. If a site refuses (some shops block automatic
  reading), the user is told to use the extension or paste the text instead; there
  is no attempt to get around the refusal.
- The HTML is read with the standard library parser. Text inside collapsed or
  hidden parts (EMI tables behind a "View plans" arrow) is kept, because the server
  does not apply the page's styles. Scripts, styles and form fields are skipped.
- Nothing is stored or logged.
"""

from __future__ import annotations

import ipaddress
import json
import re
import socket
from html.parser import HTMLParser
from typing import Optional
from urllib.parse import urljoin, urlparse

import requests

USER_AGENT = ("Mozilla/5.0 (compatible; AsliRate/1.0; loan offer checker; "
              "+https://github.com/AdoptedCode/ASLIRATE)")
MAX_BYTES = 6_000_000
TIMEOUT = 20
MAX_REDIRECTS = 4
MAX_BLOCKS = 20
LINES_BEFORE, LINES_AFTER = 4, 10

SKIP = {"script", "style", "noscript", "template", "svg", "head", "textarea", "select",
        "option", "button", "input", "iframe", "canvas", "object", "embed"}
BLOCK = {"p", "div", "section", "article", "li", "ul", "ol", "tr", "td", "th", "table", "br",
         "h1", "h2", "h3", "h4", "h5", "h6", "header", "footer", "main", "aside", "nav", "dt",
         "dd", "dl", "form", "label", "span"}
# Same wording the extension looks for (detect.js STRONG), plus a money marker.
STRONG = re.compile(
    r"\bno[\s-]*cost\s*emi\b|\bemis?\b|\d\s*/\s*m(?:o|onth)?\b|[x×]\s*\d{1,3}\s*m(?:onths?)?\b|"
    r"per\s*month|equated monthly|processing\s+fee|interest\s+rate|rate\s+of\s+interest|"
    r"loan\s+amount|\bapr\b|\btenure\b|ईएमआई|ईएमआय|प्रक्रिया\s*शुल्क|ब्याज\s*दर|व्याजदर|किस्त|हप्ता",
    re.I)
MONEY = re.compile(r"₹|\brs\.?\s*\d|\binr\b|\d\s*%", re.I)
PRICE_ONLY = re.compile(r"^(?:₹|rs\.?|inr)\s?\d[\d,]*(?:\.\d{1,2})?$", re.I)


class FetchError(Exception):
    """code: bad_url | blocked_address | fetch_failed | not_html | too_large"""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def check_url(url: str) -> str:
    p = urlparse(url.strip())
    if p.scheme not in ("http", "https") or not p.hostname:
        raise FetchError("bad_url")
    if p.port not in (None, 80, 443) or p.username or p.password:
        raise FetchError("bad_url")
    try:
        infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80))
    except socket.gaierror:
        raise FetchError("fetch_failed")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global:
            raise FetchError("blocked_address")
    return p.geturl()


def fetch_html(url: str, session: Optional[requests.Session] = None) -> str:
    s = session or requests.Session()
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml",
               "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8"}
    for _ in range(MAX_REDIRECTS + 1):
        url = check_url(url)
        try:
            r = s.get(url, headers=headers, timeout=TIMEOUT, allow_redirects=False, stream=True)
        except requests.RequestException:
            raise FetchError("fetch_failed")
        if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("Location"):
            url = urljoin(url, r.headers["Location"])
            r.close()
            continue
        if r.status_code != 200:
            r.close()
            raise FetchError("fetch_failed")
        if "html" not in r.headers.get("Content-Type", "text/html").lower():
            r.close()
            raise FetchError("not_html")
        chunks, size = [], 0
        for chunk in r.iter_content(65536):
            size += len(chunk)
            if size > MAX_BYTES:
                r.close()
                raise FetchError("too_large")
            chunks.append(chunk)
        enc = r.encoding if r.encoding and r.encoding.lower() != "iso-8859-1" else "utf-8"
        return b"".join(chunks).decode(enc, errors="replace")
    raise FetchError("fetch_failed")


class _TextLines(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self.buf: list[str] = []
        self.skip = 0
        self.in_ldjson = False
        self.ldjson: list[str] = []
        self.h1_line: Optional[int] = None
        self.meta_price: Optional[str] = None

    def _flush(self):
        text = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        if text:
            self.lines.append(text)
        self.buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.in_ldjson = True
        if tag == "meta" and (a.get("property") or a.get("itemprop") or "").lower() in (
                "product:price:amount", "og:price:amount", "price"):
            self.meta_price = self.meta_price or a.get("content")
        if tag in SKIP:
            self.skip += 1
            return
        if tag in BLOCK:
            self._flush()
        if tag == "h1" and self.h1_line is None:
            self.h1_line = len(self.lines)

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_ldjson = False
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if tag in BLOCK:
            self._flush()

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)

    def handle_data(self, data):
        if self.in_ldjson:
            self.ldjson.append(data)
        elif not self.skip:
            self.buf.append(data)


def _ldjson_price(chunks: list[str]) -> Optional[float]:
    def walk(o):
        if isinstance(o, dict):
            offers = o.get("offers")
            if offers is not None:
                for off in (offers if isinstance(offers, list) else [offers]):
                    if isinstance(off, dict):
                        for k in ("price", "lowPrice"):
                            try:
                                return float(str(off.get(k)).replace(",", ""))
                            except (TypeError, ValueError):
                                pass
            for v in o.values():
                found = walk(v)
                if found:
                    return found
        elif isinstance(o, list):
            for v in o:
                found = walk(v)
                if found:
                    return found
        return None
    for c in chunks:
        try:
            found = walk(json.loads(c))
        except ValueError:
            continue
        if found:
            return found
    return None


def page_blocks(html: str) -> tuple[list[str], Optional[str]]:
    """(candidate blocks of text, product price such as "₹59,900" or None)."""
    p = _TextLines()
    p.feed(html)
    p.close()
    p._flush()
    lines = [l for l in p.lines if len(l) <= 600]

    price = None
    amount = _ldjson_price(p.ldjson)
    if not amount and p.meta_price:
        try:
            amount = float(str(p.meta_price).replace(",", ""))
        except ValueError:
            amount = None
    if amount and amount >= 100:
        price = f"₹{amount:,.0f}"
    elif p.h1_line is not None:
        price = next((l.replace(" ", "") for l in p.lines[p.h1_line:p.h1_line + 120]
                      if PRICE_ONLY.match(l.replace(" ", ""))), None)

    blocks, covered = [], -1
    for i, line in enumerate(lines):
        if i <= covered or not STRONG.search(line):
            continue
        a, b = max(0, i - LINES_BEFORE), min(len(lines), i + LINES_AFTER + 1)
        block = "\n".join(lines[a:b])
        if not MONEY.search(block):
            continue
        blocks.append(block[:6000])
        covered = b - 1
        if len(blocks) >= MAX_BLOCKS:
            break
    return blocks, price
