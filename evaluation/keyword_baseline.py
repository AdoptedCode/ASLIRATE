"""Keyword baseline for clause categories (no model). Used only by evaluation/run_eval.py,
to show what plain keyword rules get on the same labelled set.

Rules are tried in order; the first match wins; no match -> "unclear".
Written by the team as a simple, untuned baseline: generic loan words in English,
Hindi, Marathi and romanised Hindi. Not used by the product.
"""

from __future__ import annotations

import re

DEV = "ऀ-ॿ"


def _w(word: str) -> str:
    """A whole Devanagari word (\\b is unreliable next to Devanagari vowel signs)."""
    return rf"(?<![{DEV}]){word}(?![{DEV}])"


RULES: list[tuple[str, re.Pattern]] = [(cat, re.compile(rx, re.I)) for cat, rx in [
    ("apr_stated", r"\bapr\b|annual percentage rate|effective annual|वार्षिक प्रतिशत दर|वार्षिक टक्केवारी दर|प्रभावी वार्षिक"),
    ("cooling_off", r"cooling|look[\s-]?up|free[\s-]?look|cancel|exit (?:the|this) loan|wapas kar|कूलिंग|लुक-अप|फ्री-लुक|रद्द|बाहर निकल|बाहेर पड"),
    ("grievance_officer", r"grievance|complain|nodal|shikayat|शिकायत|तक्रार"),
    ("recovery_agent", r"recover|collection|वसूली|वसुली|कलेक्शन"),
    ("insurance_addon", r"insur|\bcover\b|polic|premium|बीमा|विमा|प्रीमियम"),
    ("late_payment_penal", r"\blate\b|penal|overdue|delay|bounce|दंड|विलंब|देरी|बाउंस|बाउन्स|उशीर"),
    ("prepayment_foreclosure", r"foreclos|pre[\s-]?clos|prepay|part[\s-]?pay|close the loan|jaldi band|फोरक्लो|समय से पहले|जल्दी बंद|आंशिक|मुदतपूर्व|लवकर बंद|अंशतः"),
    ("gst", r"\bgst\b|goods and services tax|\btax|जीएसटी|टैक्स|सेवा कर|" + _w("कर")),
    ("documentation_charge", r"document|stamp|legal|file charge|paperwork|दस्तावेज़|दस्तावेज|स्टांप|स्टॅम्प|कागद|कागज़|फ़ाइल|फाइल"),
    ("processing_fee", r"process|origination|handling fee|प्रोसेसिंग|प्रक्रिया"),
    ("flat_rate_quote", r"\bflat\b|% (?:per |a )?month|% monthly|original loan|full principal|फ्लैट|फ्लॅट|मूल ऋण|पूरे मूलधन|मूळ कर्ज|पूर्ण मुद्दल"),
    ("reducing_rate_quote", r"reducing|diminishing|outstanding|unpaid principal|declining|घटत|बचे हुए मूलधन|बकाया मूलधन|उरलेल्या मुद्दल|थकीत मुद्दल|शिल्लक"),
    ("emi_amount", r"\bemi\b|instal|monthly repayment|every month|har mahine|ईएमआई|ईएमआय|किस्त|हप्त|हर महीने|दर महिन्याला|दरमहा"),
    ("tenure", r"tenure|\bterm\b|period|\bmonths?\b|\bdays?\b|\byears?\b|avadhi|mahine|अवधि|मुदत|कालावधी|महीनों|महिन्यांत|" + _w("दिन")),
]]


def classify(text: str) -> str:
    for cat, rx in RULES:
        if rx.search(text):
            return cat
    return "unclear"
