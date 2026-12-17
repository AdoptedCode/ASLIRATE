"""Loan type detection (Param 2 Embedding) and type-specific checks (no AI).

Types: personal/app loan, electronics or shopping EMI, gold loan, home loan.
Short descriptions per type per language are embedded once (cached). The offer
text and each clause are compared with them; the best type wins if its score is
>= TRUERATE_TYPE_THRESHOLD, else the type is "unclear" and the user chooses.

Gate (deterministic): gold, home and shopping loans change the repayment model
and the checks, so they are eligible only if the text contains their anchor
words (gold/सोना/तारण..., home loan/घर/गृह/property..., price/No Cost EMI/
credit card/कीमत...). Personal/app loans are always eligible. With the real
model, generic clauses such as "loan amount ₹1,00,000" score about the same
against every type, so the similarity alone is not enough to pick these types.

TODO(native-speaker review): Hindi, Marathi and mixed descriptions.
"""

from __future__ import annotations

import os
import re
import threading
from typing import Optional, Sequence

import numpy as np

from . import extract
from .classify import NearestPhraseIndex

TYPES = ["personal_app", "shopping_emi", "gold_loan", "home_loan"]
UNCLEAR = "unclear"
DEFAULT_TYPE_THRESHOLD = 0.45  # starting guess; tune with evaluation/run_eval.py
DOC_CHARS = 2000

ANCHORS: dict[str, re.Pattern] = {
    "gold_loan": re.compile(
        r"\bgold\b|jewel|ornament|carat|\bkt\b|pledg|girvi|\bsona\b|"
        r"सोन|स्वर्ण|गोल्ड|गिरवी|तारण|गहन|दागिन|आभूषण|कैरेट|कॅरेट", re.I),
    "home_loan": re.compile(
        r"home\s*loan|housing|\bhouse\b|\bhome\b|property|residential|apartment|\bplot\b|"
        r"construction|\bghar\b|होम\s*लोन|गृह|घर|मकान|प्रॉपर्टी|मालमत्ता|सदनिका|फ्लॅट\s*खरेद", re.I),
    "shopping_emi": re.compile(
        r"no[\s-]*cost|zero[\s-]*cost|credit\s*card|emi\s*card|\bprice\b|\bmrp\b|product|"
        r"\bbuy\b|purchase|\bphone\b|laptop|\btv\b|television|fridge|refrigerator|washing\s*machine|"
        r"down\s*payment|नो\s*कॉस्ट|क्रेडिट\s*कार्ड|कीमत|किंमत|मूल्य|खरीद|खरेद|फोन|फ़ोन|लैपटॉप|लॅपटॉप|"
        r"फ्रिज|फ्रीज|वॉशिंग|टीवी|टीव्ही", re.I),
}


def eligible_types(text: str) -> list[str]:
    """personal_app always; other types only with their anchor words in the text."""
    return ["personal_app"] + [t for t in TYPES[1:] if ANCHORS[t].search(text or "")]

DESCRIPTIONS: dict[str, dict[str, list[str]]] = {
    "personal_app": {
        "en": ["Instant personal loan approved through a mobile app, money sent to your bank account, repaid in monthly EMIs.",
               "Short-term digital cash loan from a lending app for personal needs.",
               "Unsecured personal loan from a bank or NBFC with no collateral."],
        "hi": ["मोबाइल ऐप से तुरंत मंज़ूर होने वाला पर्सनल लोन, पैसा बैंक खाते में, मासिक ईएमआई में चुकाना।",
               "निजी ज़रूरतों के लिए लोन ऐप से अल्पकालिक डिजिटल नकद ऋण।",
               "बैंक या एनबीएफसी से बिना गारंटी का व्यक्तिगत ऋण।"],
        "mr": ["मोबाइल ॲपद्वारे त्वरित मंजूर होणारे वैयक्तिक कर्ज, पैसे बँक खात्यात, मासिक ईएमआयने परतफेड.",
               "वैयक्तिक गरजांसाठी कर्ज ॲपकडून अल्पमुदतीचे डिजिटल रोख कर्ज.",
               "बँक किंवा एनबीएफसीकडून तारणाशिवाय वैयक्तिक कर्ज."],
        "mix": ["Instant personal loan app se, paisa seedha bank account me, monthly EMI.",
                "Urgent cash loan app pe turant approval.",
                "Bina guarantee personal loan bank ya NBFC se."],
    },
    "shopping_emi": {
        "en": ["Buy a phone, TV or laptop on EMI; no cost EMI on the product price at checkout.",
               "Consumer durable loan to pay for electronics or appliances in monthly instalments.",
               "Pay for your shopping order in easy EMIs with your credit card or a buy-now-pay-later plan."],
        "hi": ["फोन, टीवी या लैपटॉप ईएमआई पर खरीदें; चेकआउट पर उत्पाद की कीमत पर नो कॉस्ट ईएमआई।",
               "इलेक्ट्रॉनिक्स या घरेलू उपकरणों के लिए मासिक किस्तों में कंज़्यूमर ड्यूरेबल लोन।",
               "अपने शॉपिंग ऑर्डर का भुगतान क्रेडिट कार्ड या अभी खरीदें-बाद में चुकाएँ योजना से आसान ईएमआई में करें।"],
        "mr": ["फोन, टीव्ही किंवा लॅपटॉप ईएमआयवर खरेदी करा; चेकआउटला उत्पादनाच्या किमतीवर नो कॉस्ट ईएमआय.",
               "इलेक्ट्रॉनिक्स किंवा घरगुती उपकरणांसाठी मासिक हप्त्यांत ग्राहक वस्तू कर्ज.",
               "तुमच्या खरेदी ऑर्डरचे पैसे क्रेडिट कार्ड किंवा आता खरेदी-नंतर भरा योजनेद्वारे सोप्या ईएमआयमध्ये भरा."],
        "mix": ["Mobile phone No Cost EMI pe kharido, 6 months.",
                "TV aur fridge easy EMI me, zero down payment.",
                "Credit card EMI on your shopping order."],
    },
    "gold_loan": {
        "en": ["Loan against your gold jewellery, repaid with interest at the end of the term.",
               "Gold loan with interest per month; pledge gold ornaments and get cash instantly.",
               "Bullet repayment gold loan; the gold is auctioned if not repaid."],
        "hi": ["सोने के गहनों के बदले ऋण, अवधि के अंत में ब्याज सहित चुकाना।",
               "प्रति माह ब्याज वाला गोल्ड लोन; सोने के आभूषण गिरवी रखें और तुरंत नकद पाएँ।",
               "एकमुश्त भुगतान वाला गोल्ड लोन; न चुकाने पर सोने की नीलामी होती है।"],
        "mr": ["सोन्याच्या दागिन्यांवर कर्ज, मुदतीच्या शेवटी व्याजासह परतफेड.",
               "दरमहा व्याजाचे सोने तारण कर्ज; सोन्याचे दागिने गहाण ठेवा आणि त्वरित रोख मिळवा.",
               "एकरकमी परतफेडीचे सोने कर्ज; परतफेड न केल्यास सोन्याचा लिलाव होतो."],
        "mix": ["Gold loan sone ke gehne girvi rakh ke turant cash.",
                "Gold loan 1% per month interest, end me pura chukao.",
                "Gold ornaments pe loan, payment nahi kiya to auction."],
    },
    "home_loan": {
        "en": ["Home loan to buy or build a house, linked to a floating rate, repaid over 20 years.",
               "Housing loan from a bank or housing finance company secured by the property.",
               "Loan against property or home loan balance transfer with a repo-linked rate."],
        "hi": ["घर खरीदने या बनाने के लिए होम लोन, फ्लोटिंग दर से जुड़ा, 20 साल में चुकाना।",
               "संपत्ति गिरवी रखकर बैंक या हाउसिंग फाइनेंस कंपनी से आवास ऋण।",
               "रेपो से जुड़ी दर पर संपत्ति पर ऋण या होम लोन बैलेंस ट्रांसफर।"],
        "mr": ["घर खरेदी किंवा बांधकामासाठी गृहकर्ज, बदलत्या दराशी जोडलेले, 20 वर्षांत परतफेड.",
               "मालमत्ता तारण ठेवून बँक किंवा गृहवित्त कंपनीकडून गृहकर्ज.",
               "रेपोशी जोडलेल्या दराने मालमत्तेवर कर्ज किंवा गृहकर्ज बॅलन्स ट्रान्सफर."],
        "mix": ["Home loan ghar kharidne ke liye, floating rate, 20 saal.",
                "Housing loan property mortgage pe.",
                "Home loan balance transfer repo linked rate pe."],
    },
}


def all_descriptions() -> list[tuple[str, str, str]]:
    return [(t, lang, d) for t in TYPES for lang, ds in DESCRIPTIONS[t].items() for d in ds]


def type_threshold_from_env() -> float:
    raw = os.environ.get("TRUERATE_TYPE_THRESHOLD", "").strip()
    return float(raw) if raw else DEFAULT_TYPE_THRESHOLD


class LoanTypeDetector:
    def __init__(self, embedder, threshold: Optional[float] = None):
        self.embedder = embedder
        self.threshold = type_threshold_from_env() if threshold is None else threshold
        self._index: Optional[NearestPhraseIndex] = None
        self._lock = threading.Lock()

    @property
    def index(self) -> NearestPhraseIndex:
        if self._index is None:
            with self._lock:
                if self._index is None:
                    self._index = NearestPhraseIndex(self.embedder, all_descriptions())
        return self._index

    def detect(self, text: str, clauses: Sequence[str] = ()) -> dict:
        """Score = max over (whole text, each clause) of the max similarity to a
        type's descriptions. Returns type or "unclear", with every type's score."""
        doc = extract.normalise(text)[:DOC_CHARS]
        texts = [doc] + [c for c in clauses if c != doc] if doc else list(clauses)
        if not texts:
            return {"type": UNCLEAR, "score": 0.0, "scores": {t: 0.0 for t in TYPES}}
        sims = self.index.similarities(texts)
        scores = {}
        for lab, idx in self.index._label_idx.items():
            scores[lab] = round(float(np.max(sims[:, idx])), 4)
        eligible = eligible_types(" ".join([text, *clauses]))
        best = max(eligible, key=lambda t: scores[t])
        return {"type": best if scores[best] >= self.threshold else UNCLEAR,
                "best": best, "score": scores[best], "scores": scores, "eligible": eligible}


# ------------------------------------------------------------- type rules (no AI)
NO_COST_WORDS = re.compile(
    r"no[\s-]*cost\s*emi|zero[\s-]*cost\s*emi|interest[\s-]*free\s*emi|0\s*%\s*(?:interest|emi)|"
    r"नो\s*कॉस्ट|नो\s*कास्ट|बिना\s*ब्याज|शून्य\s*ब्याज|ब्याज[\s-]*मुक्त|0\s*%\s*(?:ब्याज|व्याज)|"
    r"व्याजमुक्त|शून्य\s*व्याज|no\s*cost", re.I)
DISCOUNT_WITHDRAWN = re.compile(
    r"discount\s+(?:is\s+)?not\s+(?:applicable|available|valid)|"
    r"discount[^.।]{0,40}?only\s+(?:on|for|with)\s+full\s+payment|discount[^.।]{0,40}?full\s+payment\s+only|"
    r"(?:छूट|डिस्काउंट)[^.।]{0,40}?(?:केवल|सिर्फ)\s+पूरे\s+भुगतान|(?:सवलत|डिस्काउंट)[^.।]{0,40}?फक्त\s+पूर्ण\s+(?:रक्कम|भरणा)|"
    r"interest\s+(?:is\s+)?(?:given|offered|passed\s+on)\s+(?:to\s+you\s+)?as\s+(?:an?\s+)?(?:upfront\s+)?discount|"
    r"डिस्काउंट\s+(?:ईएमआई\s+पर\s+)?(?:लागू\s+)?नहीं|छूट\s+(?:ईएमआई\s+पर\s+)?(?:लागू\s+)?नहीं|"
    r"सवलत\s+(?:ईएमआयवर\s+)?(?:लागू\s+)?नाही|डिस्काउंट\s+(?:ईएमआयवर\s+)?(?:लागू\s+)?नाही", re.I)
CREDIT_CARD = re.compile(r"credit\s*card|क्रेडिट\s*कार्ड|card\s*emi|कार्ड\s*ईएमआ", re.I)
PRICE_WORDS = re.compile(r"price|\bmrp\b|cost\s+of\s+the\s+(?:product|phone|item)|कीमत|मूल्य|दाम|किंमत", re.I)
PART_PAYMENT = re.compile(
    r"part[\s-]*(?:pay|payment|prepay|repay)|partial\s+(?:re)?payment|pay\s+in\s+parts|"
    r"आंशिक\s*(?:भुगतान|चुकौती|पूर्व)|अंशतः|अंशत:|हिस्सों\s*में|भागांमध्ये|टप्प्याटप्प्याने", re.I)
DEFAULT_AUCTION = re.compile(
    r"auction|on\s+default|in\s+case\s+of\s+default|if\s+(?:you\s+)?(?:do\s+not|don't|fail\s+to)\s+repay|"
    r"not\s+repaid|नीलामी|लिलाव|न\s+चुकाने|चुकाया\s+नहीं|परतफेड\s+न\s+केल्यास|कसूर|चूक\s+होने", re.I)
RESET_WORDS = re.compile(
    r"\breset\b|re[\s-]?pric|revis|benchmark|every\s+\d+\s+months|quarterly|half[\s-]?yearly|"
    r"spread|रीसेट|पुनर्निर्धारण|संशोधित|समीक्षा|बेंचमार्क|स्प्रेड|दर\s+बदल|फेरबदल|पुनरावलोकन|त्रैमासिक", re.I)

NO_CHARGE = re.compile(
    r"\bno\s+(?:pre[\s-]?payment\s+|foreclosure\s+|pre[\s-]?closure\s+)?(?:charges?|fees?|penalty)|"
    r"without\s+any\s+(?:charge|fee|penalty)|nil\s+charges?|free\s+of\s+(?:charge|cost)|"
    r"koi\s+charge\s+nahi|charge\s+nahi|कोई\s+(?:शुल्क|चार्ज|दंड)\s+नहीं|शुल्क\s+नहीं|"
    r"शुल्काशिवाय|दंड\s+नाही|शुल्क\s+नाही|बिना\s+किसी\s+शुल्क", re.I)

# Extra checklist items per type: key -> regex that marks it "found" (deterministic).
TYPE_EXTRA_ITEMS: dict[str, list[tuple[str, re.Pattern]]] = {
    "personal_app": [],
    "shopping_emi": [("cash_price", PRICE_WORDS)],
    "gold_loan": [("part_payment", PART_PAYMENT), ("default_auction", DEFAULT_AUCTION)],
    "home_loan": [("reset_terms", RESET_WORDS)],
}
# The cooling-off item applies to digital (app) loans only.
TYPES_WITH_COOLING_OFF = ("personal_app",)


def find_cash_price(clauses: Sequence[str]) -> Optional[float]:
    for c in clauses:
        if PRICE_WORDS.search(c):
            amounts = extract.parse_amounts(c)
            if amounts:
                return amounts[0]
    return None


def shopping_flags(text: str, cost: Optional[dict], cash_price: Optional[float]) -> list[dict]:
    """Electronics / shopping EMI rules. Total paid across EMIs + upfront fees vs cash price."""
    flags = []
    no_cost = bool(NO_COST_WORDS.search(text))
    if cost and cash_price:
        total_paid = cost["total_repayable"] + cost["upfront_fees_total"]
        extra = total_paid - cash_price
        params = dict(total=total_paid, cash=cash_price, extra=extra)
        if extra > 1 and no_cost:
            flags.append({"code": "no_cost_emi_costs_more", "severity": "high", "params": params})
        elif extra > 1:
            flags.append({"code": "pays_more_than_cash", "severity": "medium", "params": params})
    if no_cost and DISCOUNT_WITHDRAWN.search(text):
        flags.append({"code": "discount_withdrawn", "severity": "medium", "params": {}})
    if CREDIT_CARD.search(text):
        flags.append({"code": "card_emi_outside_kfs", "severity": "info", "params": {}})
    return flags


def gold_flags(text: str, payment_model: str) -> list[dict]:
    flags = []
    if payment_model == "bullet":
        flags.append({"code": "gold_bullet", "severity": "info", "params": {}})
    if not PART_PAYMENT.search(text):
        flags.append({"code": "gold_part_payment_missing", "severity": "medium", "params": {}})
    if not DEFAULT_AUCTION.search(text):
        flags.append({"code": "gold_default_missing", "severity": "medium", "params": {}})
    return flags


def home_flags(text: str, floating: bool, prepayment_clauses: Sequence[dict]) -> list[dict]:
    """Home loan rules.

    TODO(confirm before coding a rule): RBI's NBFC Responsible Business Conduct
    Directions, 2025 reportedly bar prepayment/foreclosure charges on
    floating-rate loans to individuals for non-business purposes from
    1 Jan 2026. Confirm the exact paragraph first. Until then this is only a
    "check this" prompt, never a statement that a charge is not allowed.
    """
    flags = []
    if floating and not RESET_WORDS.search(text):
        flags.append({"code": "home_floating_no_reset", "severity": "medium", "params": {}})
    charged = [c for c in prepayment_clauses
               if not NO_CHARGE.search(c["clause"])
               and (c.get("amounts") or c.get("percents")
                    or re.search(r"charge|fee|penalt|शुल्क|चार्ज|दंड", c["clause"], re.I))]
    if charged:
        flags.append({"code": "home_prepayment_check", "severity": "medium",
                      "params": {"floating": floating}})
    return flags
