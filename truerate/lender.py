"""Lender / app check against RBI's public Digital Lending Apps (DLA) directory.

NO AI: normalised string similarity (rapidfuzz) only. The embedding model is not
used here.

Data: data/rbi_dla_directory.csv, downloaded by the team from rbi.org.in. The
column layout of RBI's file is not fixed here: the loader finds the app-name
and regulated-entity columns from the header words. Optional sidecar
data/rbi_dla_directory.meta.json: {"as_of": "YYYY-MM-DD", "source_url": "..."}.
Without it, the file's modification date is shown as the date.

Wording: "found in RBI's directory, linked to X" / "not found in RBI's directory
as of <date>", always with RBI's note that the list only helps verify a link to a
regulated entity and does not endorse the apps.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from rapidfuzz import fuzz

DATA = Path(__file__).resolve().parent.parent / "data"
DEFAULT_CSV = DATA / "rbi_dla_directory.csv"

FOUND_SCORE = 90.0     # >= this: "found"
SHOW_SCORE = 60.0      # closest names shown above this
TOP_N = 3

# Header words used to find the columns (lower-case, matched as substrings).
APP_HEADER_WORDS = ("name of the dla", "name of dla", "dla name", "app name", "name of the app",
                    "name of app", "digital lending app", "application name", "dla", "app")
RE_HEADER_WORDS = ("name of the re", "name of re", "re name", "regulated entity", "name of the regulated",
                   "lender", "nbfc", "bank", "company", "entity")
URL_HEADER_WORDS = ("url", "link", "website", "play store", "playstore")

# Generic words removed before matching so "XYZ Loan App" ~ "XYZ".
GENERIC = {
    "app", "apps", "application", "loan", "loans", "lending", "instant", "personal", "credit",
    "finance", "financial", "finserv", "fincorp", "capital", "money", "cash", "services", "service",
    "private", "pvt", "limited", "ltd", "llp", "india", "indian", "technologies", "technology",
    "tech", "solutions", "the", "and", "co", "company", "corp", "corporation", "inc", "by",
}


def full_name(name: str) -> str:
    """Lower-case, punctuation removed, every word kept."""
    s = unicodedata.normalize("NFKC", name or "").lower()
    s = re.sub(r"https?://\S+", " ", s)
    s = re.sub(r"[^\w\s]", " ", s)
    return " ".join(s.split())


def normalise_name(name: str) -> str:
    """full_name() without generic words such as "loan", "app", "finance", "limited"."""
    s = full_name(name)
    tokens = [t for t in s.split() if t not in GENERIC]
    if not tokens:  # the name was only generic words: keep them
        tokens = s.split()
    return " ".join(tokens)


@dataclass
class Entry:
    app: str
    entity: str
    url: str = ""
    norm_app: str = ""
    norm_entity: str = ""
    full_app: str = ""
    full_entity: str = ""


@dataclass
class Directory:
    entries: list[Entry]
    as_of: str
    date_source: str          # "meta" | "file_date"
    source_url: str = ""
    columns: dict = field(default_factory=dict)


def _pick(headers: list[str], words: tuple[str, ...], exclude: set[int]) -> Optional[int]:
    low = [h.strip().lower() for h in headers]
    for w in words:
        for i, h in enumerate(low):
            if i not in exclude and w in h:
                return i
    return None


def _read_text(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def load_directory(path: Path = DEFAULT_CSV) -> Optional[Directory]:
    path = Path(path)
    if not path.is_file():
        return None
    text = _read_text(path)
    rows = list(csv.reader(io.StringIO(text)))
    # The header is the first row that has both an app-like and an entity-like column.
    header_i = None
    for i, row in enumerate(rows[:20]):
        a = _pick(row, APP_HEADER_WORDS, set())
        r = _pick(row, RE_HEADER_WORDS, {a} if a is not None else set())
        if a is not None and r is not None:
            header_i = i
            break
    if header_i is None:
        raise ValueError(f"could not find app-name and regulated-entity columns in {path.name}; "
                         f"first rows: {rows[:3]}")
    headers = rows[header_i]
    app_col = _pick(headers, APP_HEADER_WORDS, set())
    re_col = _pick(headers, RE_HEADER_WORDS, {app_col})
    url_col = _pick(headers, URL_HEADER_WORDS, {app_col, re_col})
    entries, last_entity = [], ""
    for row in rows[header_i + 1:]:
        if len(row) <= max(app_col, re_col):
            continue
        app = row[app_col].strip()
        entity = row[re_col].strip() or last_entity  # merged cells: entity repeated blank
        if not app and not entity:
            continue
        last_entity = entity
        entries.append(Entry(app=app, entity=entity,
                             url=row[url_col].strip() if url_col is not None and len(row) > url_col else "",
                             norm_app=normalise_name(app), norm_entity=normalise_name(entity),
                             full_app=full_name(app), full_entity=full_name(entity)))

    meta_path = path.with_suffix(".meta.json")
    as_of, date_source, source_url = None, "file_date", ""
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        as_of, source_url = meta.get("as_of"), meta.get("source_url", "")
        if as_of:
            date_source = "meta"
    if not as_of:
        as_of = dt.date.fromtimestamp(path.stat().st_mtime).isoformat()
    return Directory(entries=entries, as_of=as_of, date_source=date_source, source_url=source_url,
                     columns={"app": headers[app_col], "entity": headers[re_col],
                              "url": headers[url_col] if url_col is not None else None})


def name_similarity(a: str, b: str, **_) -> float:
    """0-100. Best of: whole-string ratio with spaces removed ("kredit bee" ~ "kreditbee")
    and token-order-insensitive ratio. No partial matching, so a short word inside a
    long name does not count as a match."""
    if not a or not b:
        return 0.0
    return max(fuzz.ratio(a.replace(" ", ""), b.replace(" ", "")), fuzz.token_sort_ratio(a, b))


class LenderChecker:
    def __init__(self, path: Path = DEFAULT_CSV):
        self.path = Path(path)
        self._dir: Optional[Directory] = None
        self._loaded = False

    @property
    def directory(self) -> Optional[Directory]:
        if not self._loaded:
            self._dir = load_directory(self.path)
            self._loaded = True
        return self._dir

    def check(self, name: str) -> dict:
        name = (name or "").strip()
        d = self.directory
        if not name:
            return {"status": "no_name", "query": name}
        if d is None:
            return {"status": "no_directory", "query": name}
        # Each name is compared in two forms (with and without generic words), so
        # "Alpha Cash" matches "AlphaCash Instant Loan App" and "KreditKaro" matches
        # "Kredit Karo"; the best score over the forms and over app/entity counts.
        queries = {normalise_name(name), full_name(name)}
        scored: dict[int, float] = {}
        for i, e in enumerate(d.entries):
            best = max(name_similarity(q, c) for q in queries
                       for c in (e.norm_app, e.full_app, e.norm_entity, e.full_entity))
            if best >= SHOW_SCORE:
                scored[i] = best
        ranked = sorted(scored.items(), key=lambda kv: -kv[1])
        matches = [{"app": d.entries[i].app, "entity": d.entries[i].entity, "url": d.entries[i].url,
                    "score": round(s, 1)} for i, s in ranked if s >= SHOW_SCORE][:TOP_N]
        found = bool(matches) and matches[0]["score"] >= FOUND_SCORE
        return {"status": "found" if found else "not_found", "query": name, "matches": matches,
                "as_of": d.as_of, "date_source": d.date_source, "source_url": d.source_url,
                "entries": len(d.entries)}
