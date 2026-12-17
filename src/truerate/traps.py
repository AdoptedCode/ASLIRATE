"""Known trap patterns, matched like clauses with Param 2 Embedding.

Each user clause is compared with example phrases for every pattern AND with all
ordinary loan phrases from phrases.py (label "_none"). A clause "resembles a
known pattern" only if its nearest label is a pattern and the score is >=
TRUERATE_TRAP_THRESHOLD. Two patterns are also confirmed from the numbers
(flat rate shown as yearly; "0% interest" with fees).

Wording shown to users: "Resembles a known pattern: ...". Never "scam" or "fraud".

Source of each pattern (public advisories; TODO: confirm exact references and
dates before quoting them). Note: the 2 Sep 2022 Guidelines on Digital Lending were
replaced by the Reserve Bank of India (Digital Lending) Directions, 2025 (8 May 2025);
the provisions cited below are carried over there.
- advance_fee: RBI press release "RBI cautions against unauthorised Digital
  Lending Platforms/Mobile Apps" (23 Dec 2020); RBI "BE(A)WARE" booklet on
  frauds (2022), advance-fee loan frauds.
- zero_interest: RBI Digital Lending Guidelines (2 Sep 2022) and KFS circular
  RBI/2024-25/18: all-inclusive cost must be shown as APR, fees included.
- flat_as_yearly: KFS circular RBI/2024-25/18, Annex B (APR on reducing balance).
- bundled_insurance: RBI KFS circular (third-party charges must be disclosed);
  consumer advisories on unwanted bundled insurance. TODO confirm source.
- personal_account_payment: RBI Digital Lending Guidelines (2 Sep 2022):
  repayments directly to the regulated entity's bank account, no pass-through
  or pool accounts of third parties.
- urgency_pressure: RBI press release (23 Dec 2020) on harassment by digital
  lending apps; RBI Fair Practices Code on recovery conduct.
- broad_data_access: RBI Digital Lending Guidelines (2 Sep 2022): apps must not
  access contacts, media files or call logs; need-based data only.

TODO(native-speaker review): Hindi, Marathi and mixed phrases.
"""

from __future__ import annotations

import os
import threading
from typing import Optional, Sequence

from . import phrases as phrase_bank
from .classify import NearestPhraseIndex

NONE = "_none"
DEFAULT_TRAP_THRESHOLD = 0.80  # best F1 in the first real-API run of evaluation/run_eval.py (17 Dec 2026); re-tune

TRAPS = ["advance_fee", "zero_interest", "flat_as_yearly", "bundled_insurance",
         "personal_account_payment", "urgency_pressure", "broad_data_access"]

TRAP_PHRASES: dict[str, dict[str, list[str]]] = {
    "advance_fee": {
        "en": ["Pay a refundable registration fee of ₹1,999 to get your loan disbursed.",
               "Your loan is approved; pay ₹499 insurance charge first to release the amount.",
               "Transfer the file charge before disbursal to activate your loan.",
               "Deposit a security amount now and the loan will be credited in 10 minutes.",
               "The processing fee must be paid in advance by UPI before we release the loan."],
        "hi": ["लोन जारी करवाने के लिए ₹1,999 वापसी योग्य पंजीकरण शुल्क जमा करें।",
               "आपका लोन मंज़ूर हो गया है; राशि जारी करने के लिए पहले ₹499 बीमा शुल्क दें।",
               "लोन चालू करने के लिए वितरण से पहले फाइल चार्ज ट्रांसफर करें।",
               "अभी सिक्योरिटी राशि जमा करें, 10 मिनट में लोन खाते में आ जाएगा।",
               "लोन जारी करने से पहले प्रोसेसिंग फीस यूपीआई से अग्रिम भरनी होगी।"],
        "mr": ["कर्ज वितरित करण्यासाठी ₹1,999 परत मिळणारे नोंदणी शुल्क भरा.",
               "तुमचे कर्ज मंजूर झाले आहे; रक्कम मिळवण्यासाठी आधी ₹499 विमा शुल्क भरा.",
               "कर्ज सुरू करण्यासाठी वितरणापूर्वी फाइल शुल्क पाठवा.",
               "आत्ता सुरक्षा रक्कम जमा करा, 10 मिनिटांत कर्ज खात्यात जमा होईल.",
               "कर्ज देण्यापूर्वी प्रक्रिया शुल्क यूपीआयने आगाऊ भरावे लागेल."],
        "mix": ["Loan release ke liye pehle ₹1999 registration fee bharo.",
                "Loan approved hai, ₹499 insurance charge pay karo phir amount milega.",
                "Disbursal se pehle file charge transfer karna padega.",
                "Security deposit abhi karo, 10 minute me loan credit.",
                "पहले प्रोसेसिंग फीस UPI करो, फिर loan release होगा।"],
    },
    "zero_interest": {
        "en": ["0% interest! Just pay a small processing fee.",
               "Zero interest loan, only a one-time service charge applies.",
               "Interest-free EMI, convenience fee extra.",
               "No interest at all, pay only a membership fee.",
               "0% interest for 3 months, platform fee of ₹999."],
        "hi": ["0% ब्याज! बस थोड़ा सा प्रोसेसिंग शुल्क दें।",
               "शून्य ब्याज लोन, केवल एक बार का सर्विस चार्ज।",
               "ब्याज-मुक्त ईएमआई, सुविधा शुल्क अलग।",
               "कोई ब्याज नहीं, केवल सदस्यता शुल्क दें।",
               "3 महीने के लिए 0% ब्याज, ₹999 प्लेटफ़ॉर्म शुल्क।"],
        "mr": ["0% व्याज! फक्त थोडे प्रक्रिया शुल्क भरा.",
               "शून्य व्याज कर्ज, फक्त एकवेळ सेवा शुल्क.",
               "व्याजमुक्त ईएमआय, सुविधा शुल्क वेगळे.",
               "अजिबात व्याज नाही, फक्त सदस्यत्व शुल्क भरा.",
               "3 महिन्यांसाठी 0% व्याज, ₹999 प्लॅटफॉर्म शुल्क."],
        "mix": ["Zero interest loan, bas processing fee.",
                "0% byaj, sirf service charge.",
                "Interest free EMI, convenience fee extra lagegi.",
                "ब्याज zero, सिर्फ membership fee।",
                "No interest 3 months, platform fee ₹999."],
    },
    "flat_as_yearly": {
        "en": ["Lowest interest rate of just 1% per month!",
               "Only 12% interest, calculated on the full amount.",
               "Interest just 10% for the whole year on the loan amount.",
               "Rate of interest 14% flat, the lowest in the market.",
               "Pay only 2% interest a month, much lower than bank loans."],
        "hi": ["सबसे कम ब्याज, सिर्फ 1% प्रति माह!",
               "केवल 12% ब्याज, पूरी राशि पर गिना जाएगा।",
               "लोन राशि पर पूरे साल के लिए सिर्फ 10% ब्याज।",
               "ब्याज दर 14% फ्लैट, बाज़ार में सबसे कम।",
               "महीने का सिर्फ 2% ब्याज, बैंक लोन से बहुत कम।"],
        "mr": ["सर्वात कमी व्याज, फक्त दरमहा 1%!",
               "फक्त 12% व्याज, पूर्ण रकमेवर मोजले जाईल.",
               "कर्ज रकमेवर संपूर्ण वर्षासाठी फक्त 10% व्याज.",
               "व्याजदर 14% फ्लॅट, बाजारातील सर्वात कमी.",
               "महिन्याला फक्त 2% व्याज, बँक कर्जापेक्षा खूप कमी."],
        "mix": ["Sabse kam byaj sirf 1% per month!",
                "Only 12% interest poore amount pe.",
                "Saal bhar ka sirf 10% interest.",
                "14% flat rate, market me sabse kam।",
                "Mahine ka bas 2% byaj."],
    },
    "bundled_insurance": {
        "en": ["Insurance is mandatory with this loan and is added automatically.",
               "A health cover has been added to your loan; the premium is deducted.",
               "The loan cannot be disbursed without buying our insurance plan.",
               "Protection plan pre-selected; removing it is not available.",
               "Your loan includes a compulsory life cover at extra cost."],
        "hi": ["इस लोन के साथ बीमा अनिवार्य है और अपने आप जुड़ जाता है।",
               "आपके लोन में स्वास्थ्य कवर जोड़ दिया गया है; प्रीमियम काट लिया जाएगा।",
               "हमारा बीमा प्लान खरीदे बिना लोन जारी नहीं होगा।",
               "सुरक्षा योजना पहले से चुनी हुई है; हटाने का विकल्प नहीं है।",
               "आपके लोन में अतिरिक्त कीमत पर अनिवार्य जीवन बीमा शामिल है।"],
        "mr": ["या कर्जासोबत विमा बंधनकारक आहे आणि आपोआप जोडला जातो.",
               "तुमच्या कर्जात आरोग्य संरक्षण जोडले आहे; हप्ता कापला जाईल.",
               "आमची विमा योजना घेतल्याशिवाय कर्ज मिळणार नाही.",
               "संरक्षण योजना आधीच निवडलेली आहे; काढण्याचा पर्याय नाही.",
               "तुमच्या कर्जात अतिरिक्त खर्चाने बंधनकारक जीवन विमा आहे."],
        "mix": ["Insurance compulsory hai, auto add ho gaya.",
                "Health cover loan me add, premium cut hoga.",
                "Insurance plan liye bina loan nahi milega.",
                "प्रोटेक्शन प्लान pre-selected है, हटा नहीं सकते।",
                "Life cover mandatory hai extra charge pe."],
    },
    "personal_account_payment": {
        "en": ["Pay your EMI to this UPI ID: rahul.kumar@okaxis.",
               "Transfer the repayment to our agent's personal bank account.",
               "Send the money to this Paytm number to close your loan.",
               "Deposit the fee in the account of Mr. Sharma, our executive.",
               "Scan this QR code of our collection agent to pay."],
        "hi": ["अपनी ईएमआई इस यूपीआई आईडी पर भेजें: rahul.kumar@okaxis.",
               "चुकौती हमारे एजेंट के निजी बैंक खाते में ट्रांसफर करें।",
               "लोन बंद करने के लिए इस पेटीएम नंबर पर पैसे भेजें।",
               "शुल्क हमारे कर्मचारी श्री शर्मा के खाते में जमा करें।",
               "भुगतान के लिए हमारे वसूली एजेंट का यह QR कोड स्कैन करें।"],
        "mr": ["तुमचा ईएमआय या यूपीआय आयडीवर पाठवा: rahul.kumar@okaxis.",
               "परतफेड आमच्या प्रतिनिधीच्या वैयक्तिक बँक खात्यात पाठवा.",
               "कर्ज बंद करण्यासाठी या पेटीएम नंबरवर पैसे पाठवा.",
               "शुल्क आमचे कर्मचारी श्री. शर्मा यांच्या खात्यात जमा करा.",
               "भरणा करण्यासाठी आमच्या वसुली प्रतिनिधीचा हा QR कोड स्कॅन करा."],
        "mix": ["EMI is UPI ID pe bhejo: rahul.kumar@okaxis.",
                "Payment agent ke personal account me karo.",
                "Loan close karne ke liye is Paytm number pe paisa bhejo.",
                "फीस हमारे executive के account में डालो।",
                "Agent ka QR scan karke pay karo."],
    },
    "urgency_pressure": {
        "en": ["Offer valid only for the next 30 minutes, apply now!",
               "Pay today or legal action will be taken against you.",
               "Last chance: your pre-approved limit expires tonight.",
               "Hurry, only 2 loans left at this rate.",
               "If you do not pay within 2 hours, we will call your contacts."],
        "hi": ["ऑफ़र सिर्फ अगले 30 मिनट तक, अभी आवेदन करें!",
               "आज ही भुगतान करें वरना आपके खिलाफ कानूनी कार्रवाई होगी।",
               "आख़िरी मौका: आपकी प्री-अप्रूव्ड लिमिट आज रात खत्म।",
               "जल्दी करें, इस दर पर सिर्फ 2 लोन बचे हैं।",
               "2 घंटे में भुगतान नहीं किया तो हम आपके संपर्कों को कॉल करेंगे।"],
        "mr": ["ऑफर फक्त पुढील 30 मिनिटे, आत्ताच अर्ज करा!",
               "आजच भरा नाहीतर तुमच्यावर कायदेशीर कारवाई होईल.",
               "शेवटची संधी: तुमची पूर्वमंजूर मर्यादा आज रात्री संपते.",
               "घाई करा, या दराने फक्त 2 कर्जे उरली आहेत.",
               "2 तासांत भरले नाही तर आम्ही तुमच्या संपर्कांना फोन करू."],
        "mix": ["Offer sirf 30 minute ke liye, jaldi apply karo!",
                "Aaj pay karo warna legal action hoga.",
                "Last chance, pre-approved limit aaj raat khatam.",
                "Jaldi karo, sirf 2 loan bache hain.",
                "2 ghante me pay nahi kiya to contacts ko call karenge."],
    },
    "broad_data_access": {
        "en": ["Allow access to your contacts, photos and gallery to get the loan.",
               "The app needs permission to read all your SMS and call logs.",
               "Grant access to your phone's media and location to continue.",
               "We will access your contact list for verification.",
               "Enable full storage and microphone access to apply."],
        "hi": ["लोन पाने के लिए अपने संपर्क, फ़ोटो और गैलरी की अनुमति दें।",
               "ऐप को आपके सभी एसएमएस और कॉल लॉग पढ़ने की अनुमति चाहिए।",
               "आगे बढ़ने के लिए फ़ोन के मीडिया और लोकेशन की अनुमति दें।",
               "सत्यापन के लिए हम आपकी संपर्क सूची देखेंगे।",
               "आवेदन के लिए पूरा स्टोरेज और माइक्रोफ़ोन एक्सेस चालू करें।"],
        "mr": ["कर्ज मिळवण्यासाठी तुमचे संपर्क, फोटो आणि गॅलरी पाहण्याची परवानगी द्या.",
               "ॲपला तुमचे सर्व एसएमएस आणि कॉल लॉग वाचण्याची परवानगी हवी आहे.",
               "पुढे जाण्यासाठी फोनमधील मीडिया आणि स्थानाची परवानगी द्या.",
               "पडताळणीसाठी आम्ही तुमची संपर्क यादी पाहू.",
               "अर्ज करण्यासाठी संपूर्ण स्टोरेज आणि मायक्रोफोन परवानगी चालू करा."],
        "mix": ["Loan ke liye contacts, photos aur gallery ka access do.",
                "App ko sab SMS aur call logs padhne ki permission chahiye.",
                "Media aur location access allow karo.",
                "Verification ke liye contact list access karenge.",
                "Storage aur mic permission on karo apply karne ke liye."],
    },
}


def trap_threshold_from_env() -> float:
    raw = os.environ.get("TRUERATE_TRAP_THRESHOLD", "").strip()
    return float(raw) if raw else DEFAULT_TRAP_THRESHOLD


def all_items() -> list[tuple[str, str, str]]:
    items = [(t, lang, p) for t in TRAPS for lang, ps in TRAP_PHRASES[t].items() for p in ps]
    items += [(NONE, lang, p) for _, lang, p in phrase_bank.all_phrases()]
    return items


class TrapDetector:
    def __init__(self, embedder, threshold: Optional[float] = None):
        self.embedder = embedder
        self.threshold = trap_threshold_from_env() if threshold is None else threshold
        self._index: Optional[NearestPhraseIndex] = None
        self._lock = threading.Lock()

    @property
    def index(self) -> NearestPhraseIndex:
        if self._index is None:
            with self._lock:
                if self._index is None:
                    self._index = NearestPhraseIndex(self.embedder, all_items())
        return self._index

    def match(self, clauses: Sequence[str]) -> list[dict]:
        """One hit per pattern (the best-scoring clause)."""
        if not clauses:
            return []
        best: dict[str, dict] = {}
        for m in self.index.match(list(clauses), self.threshold):
            if m.category in (NONE, "unclear"):
                continue
            if m.category not in best or m.score > best[m.category]["score"]:
                best[m.category] = {"code": m.category, "clause": m.text, "score": m.score,
                                    "nearest": m.nearest, "source": "text"}
        return [best[t] for t in TRAPS if t in best]


def confirm_from_numbers(hits: list[dict], flags: list[dict], cost: Optional[dict]) -> list[dict]:
    """Add patterns that the arithmetic itself shows, without any model."""
    codes = {h["code"] for h in hits}
    out = list(hits)
    if "flat_as_yearly" not in codes and any(f["code"] in ("flat_rate", "monthly_rate") for f in flags):
        out.append({"code": "flat_as_yearly", "clause": None, "score": None, "nearest": None, "source": "calc"})
    if ("zero_interest" not in codes and cost and cost.get("quoted_rate_pct") == 0
            and cost.get("upfront_fees_total", 0) > 0):
        out.append({"code": "zero_interest", "clause": None, "score": None, "nearest": None, "source": "calc"})
    return out
