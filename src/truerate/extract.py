"""Deterministic text parsing for loan offers in English, Hindi and Marathi. No AI.

- normalise(): Unicode NFC, Devanagari digits -> ASCII, unify spaces and rupee marks
- split_clauses(): on ".", "।", ";", "|" and newlines (not inside numbers or "Rs.")
- amounts (₹, Rs, INR, रु, रुपये, रुपए, lakh/लाख, हजार, crore/करोड़/कोटी)
- percentages (with "per month" / "per year" period words)
- tenure ("12 months", "१२ महीने", "१२ महिने", "1 year", "90 days", "12 EMIs")
- rate type words (flat / फ्लैट / फ्लॅट ; reducing / घटते शेष ...)
- GST mention and whether a fee is "inclusive of" or "plus" GST
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Optional

DEV = "ऀ-ॿ"  # Devanagari block (letters AND vowel signs)
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
NUM = r"\d+(?:,\d+)*(?:\.\d+)?"


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "")
    text = text.translate(_DIGITS)
    text = text.replace(" ", " ").replace("​", "").replace("₹", "₹")
    text = re.sub(r"[ \t]+", " ", text)
    # Shopping-site shorthand: "₹20,535/m" -> "₹20,535 per month", "x 3m" -> "x 3 months"
    text = _SLASH_M.sub(r"\1 per month", text)
    text = _TIMES_M.sub(r"\1 months", text)
    return text.strip()


_SLASH_M = re.compile(r"(\d)\s*/\s*m(?![a-z])", re.I)
_TIMES_M = re.compile(r"([x×]\s*\d{1,3})\s*m(?![a-z])", re.I)


# ------------------------------------------------------------------ clauses
_SPLIT = re.compile(
    r"\n+|[।॥;|]+|"
    # a full stop ends a clause when followed by space/end and not part of an
    # abbreviation such as Rs. / No. / p.a. / Mr. / Ms. / Dr. / i.e. / रु.
    r"(?<!\bRs)(?<!\brs)(?<!\bRS)(?<!\bNo)(?<!\bno)(?<!\bMr)(?<!\bMs)(?<!\bDr)(?<!\bSh)"
    r"(?<!\bSmt)(?<!\bShri)(?<!p\.a)(?<!i\.e)(?<!e\.g)(?<!रु)(?<!श्री)(?<!\b[A-Z])(?<![\s.][\u0900-\u097F])"
    r"\.(?=\s|$)"
)


def split_clauses(text: str) -> list[str]:
    parts = _SPLIT.split(normalise(text))
    out = []
    for p in parts:
        p = (p or "").strip(" \t-–•*:,")
        if len(re.sub(rf"[^\w{DEV}]", "", p)) >= 3:
            out.append(p)
    return out


# ------------------------------------------------------------------ numbers
_MULT = {
    "lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5, "लाख": 1e5,
    "crore": 1e7, "crores": 1e7, "cr": 1e7, "करोड़": 1e7, "करोड": 1e7, "कोटी": 1e7,
    "thousand": 1e3, "k": 1e3, "हजार": 1e3, "हज़ार": 1e3,
}
_MULT_RE = r"(?:lakhs?|lacs?|crores?|cr|thousand|k|लाख|करोड़|करोड|कोटी|हजार|हज़ार)"
_CUR_PRE = r"(?:₹|rs\.?|inr|rupees|रु\.?|रू\.?)"
_CUR_POST = rf"(?:/-|rupees|रुपये|रुपए|रुपया|रुपय[{DEV}]*|रू\.?|रु\.?)"

_AMOUNT_PRE = re.compile(rf"{_CUR_PRE}\s*({NUM})(?:\s*({_MULT_RE})(?![\w{DEV}]))?", re.I)
_AMOUNT_POST = re.compile(rf"(?<![\d.,])({NUM})(?:\s*({_MULT_RE}))?\s*{_CUR_POST}", re.I)
_AMOUNT_MULT = re.compile(rf"(?<![\d.,])({NUM})\s*({_MULT_RE})(?![\w{DEV}])", re.I)

_PCT = re.compile(rf"({NUM})\s*(?:%|percent\b|per\s*cent\b|प्रतिशत|टक्के|टक्का)", re.I)
_PER_MONTH = re.compile(
    r"^\s*(?:\(|-)?\s*(?:per\s*month|p\.?\s*m\.?(?![a-z])|a\s*month|monthly|/\s*month|/\s*mo\b|"
    r"प्रति\s*माह|प्रति\s*महीना|प्रतिमाह|मासिक|महीना|हर\s*महीने|दरमहा|दर\s*महिन्याला|प्रति\s*महिना)", re.I)
_PER_MONTH_BEFORE = re.compile(r"(?:monthly|मासिक|दरमहा|प्रति\s*माह|हर\s*महीने|per\s*month)\s*$", re.I)
_PER_YEAR = re.compile(
    r"^\s*(?:\(|-)?\s*(?:p\.?\s*a\.?|per\s*annum|per\s*year|a\s*year|yearly|annual(?:ly)?|/\s*year|"
    r"प्रति\s*वर्ष|वार्षिक|सालाना|प्रतिवर्ष|दरवर्षी|वर्षाला)", re.I)

_TENURE = re.compile(
    rf"(?<![\d.,])({NUM})\s*(?:-|\s)?\s*("
    r"months?|mths?|mos?\b|monthly\s+(?:instal|install)\w*|emis?\b|instal\w*|install\w*|"
    r"महीने|महीना|महीनों|महिने|महिना|महिन्यां?[ऀ-ॿ]*|माह|किस्तें|किस्तों|किश्तें|हप्ते|हप्त्यां[ऀ-ॿ]*|"
    r"मासिक\s+(?:किस्तों|किस्तें|हप्त्यां[ऀ-ॿ]*)|"
    r"years?|yrs?|वर्ष|वर्षे|वर्षां[ऀ-ॿ]*|साल|"
    r"days?|दिन|दिनों|दिवस|दिवसां[ऀ-ॿ]*)", re.I)
_WORD_YEAR = re.compile(r"\b(?:one|1)\s*year\b|एक\s*(?:साल|वर्ष)", re.I)

_FLAT = re.compile(r"\bflat\b|फ्लैट|फ़्लैट|फ्लॅट|फ्लेट|सपाट|\badd[- ]?on\s+(?:interest|rate)", re.I)
_REDUCING = re.compile(
    r"\breducing\b|\bdiminishing\b|\boutstanding\s+(?:principal|balance)|घटते\s*शेष|घटती\s*शेष|"
    r"घटत्या\s*शि(?:ल्ल|ल)की|कमी\s*होणाऱ्या\s*शिल्लक|बकाया\s*(?:मूलधन|राशि)|थकीत\s*मुद्दल|reducing\s*balance", re.I)
_FLOATING = re.compile(r"\bfloating\b|\bvariable\b|repo|\bebl?r\b|\bmclr\b|फ्लोटिंग|परिवर्तनीय|बदलता", re.I)

_GST = re.compile(r"\bgst\b|g\.s\.t|जीएसटी|जी\.एस\.टी|goods\s+and\s+services\s+tax|वस्तु\s*एवं\s*सेवा\s*कर|वस्तू\s*आणि\s*सेवा\s*कर", re.I)
_GST_INCL = re.compile(
    r"incl(?:usive|uding|\.)?\s*(?:of\s*)?(?:gst|taxes|tax)|(?:gst|taxes)\s*(?:included|inclusive|incl)|"
    r"जीएसटी\s*(?:सहित|समेत|शामिल)|जीएसटीसह|जीएसटी\s*समाविष्ट|सर्व\s*करांसह|करों\s*सहित|"
    r"gst\s*ke\s*saath|gst\s*sahit", re.I)
_GST_EXCL = re.compile(
    r"\+\s*(?:gst|taxes|जीएसटी)|plus\s*(?:gst|taxes|applicable)|(?:gst|taxes)\s*(?:extra|additional|as\s*applicable)|"
    r"excl(?:usive|uding|\.)?\s*(?:of\s*)?(?:gst|taxes)|जीएसटी\s*(?:अतिरिक्त|अलग|वगळून)|अधिक\s*जीएसटी|"
    r"और\s*जीएसटी|gst\s*alag|gst\s*extra", re.I)

_LOAN_AMOUNT = re.compile(
    r"loan\s*amount|sanction\w*|principal|loan\s*of|borrow|credit\s*limit|"
    r"ऋण\s*राशि|लोन\s*राशि|कर्ज\s*रक्कम|कर्जाची\s*रक्कम|कर्ज\s*रकम|मंजूर|स्वीकृत|मूलधन\s*राशि|"
    r"loan\s*₹|personal\s*loan|लोन\s*अमाउंट|loan\s*amt", re.I)


_FEE_WORDS = re.compile(
    r"\bfees?\b|\bcharges?\b|premium|insurance|stamp|duty|शुल्क|फीस|फी\b|चार्ज|प्रीमियम|बीमा|विमा|"
    r"मुद्रांक|स्टांप|हप्ता\s*विमा", re.I)


@dataclass
class Percent:
    value: float
    period: str  # "year" | "month" | "unknown"


@dataclass
class ClauseFacts:
    text: str
    amounts: list[float] = field(default_factory=list)
    percents: list[Percent] = field(default_factory=list)
    tenure_months: Optional[float] = None
    rate_type: Optional[str] = None  # "flat" | "reducing" | None
    floating: bool = False
    gst_mentioned: bool = False
    gst_included: Optional[bool] = None  # True incl, False plus/extra, None not said
    loan_amount_words: bool = False
    fee_words: bool = False


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def parse_amounts(text: str) -> list[float]:
    t = normalise(text)
    found: list[tuple[int, float]] = []
    taken: list[tuple[int, int]] = []

    def add(m, num_group=1, mult_group=2):
        if any(a < m.end() and m.start() < b for a, b in taken):
            return
        val = _num(m.group(num_group))
        mult = m.group(mult_group)
        if mult:
            val *= _MULT[mult.lower()]
        taken.append((m.start(), m.end()))
        found.append((m.start(), val))

    for rx in (_AMOUNT_PRE, _AMOUNT_POST, _AMOUNT_MULT):
        for m in rx.finditer(t):
            # "2% ... lakh" style mistakes: skip numbers directly followed by %
            if rx is _AMOUNT_MULT and re.match(r"\s*%", t[m.end(1):]):
                continue
            add(m)
    return [v for _, v in sorted(found)]


def parse_percents(text: str) -> list[Percent]:
    t = normalise(text)
    out = []
    for m in _PCT.finditer(t):
        after = t[m.end():m.end() + 30]
        before = t[max(0, m.start() - 25):m.start()]
        if _PER_MONTH.match(after) or _PER_MONTH_BEFORE.search(before):
            period = "month"
        elif _PER_YEAR.match(after) or re.search(r"(?:वार्षिक|सालाना|annual|yearly)\s*$", before, re.I):
            period = "year"
        else:
            period = "unknown"
        out.append(Percent(_num(m.group(1)), period))
    return out


def parse_tenure_months(text: str) -> Optional[float]:
    t = normalise(text)
    for m in _TENURE.finditer(t):
        n = _num(m.group(1))
        unit = m.group(2).lower()
        if n <= 0:
            continue
        if unit.startswith(("year", "yr")) or unit[:2] in ("वर", "सा"):
            return n * 12
        if unit.startswith("day") or unit[:2] in ("दि",):
            return n / 30.0
        return n
    if _WORD_YEAR.search(t):
        return 12.0
    return None


def parse_rate_type(text: str) -> Optional[str]:
    t = normalise(text)
    flat = bool(_FLAT.search(t))
    reducing = bool(_REDUCING.search(t))
    if flat and not reducing:
        return "flat"
    if reducing and not flat:
        return "reducing"
    return None


def gst_info(text: str) -> tuple[bool, Optional[bool]]:
    t = normalise(text)
    if _GST_INCL.search(t):
        return True, True
    if _GST_EXCL.search(t):
        return True, False
    return bool(_GST.search(t)), None


def facts(clause: str) -> ClauseFacts:
    t = normalise(clause)
    mentioned, included = gst_info(t)
    return ClauseFacts(
        text=t,
        amounts=parse_amounts(t),
        percents=parse_percents(t),
        tenure_months=parse_tenure_months(t),
        rate_type=parse_rate_type(t),
        floating=bool(_FLOATING.search(t)),
        gst_mentioned=mentioned,
        gst_included=included,
        loan_amount_words=bool(_LOAN_AMOUNT.search(t)),
        fee_words=bool(_FEE_WORDS.search(t)),
    )
