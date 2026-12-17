import pytest

from truerate.extract import (facts, gst_info, normalise, parse_amounts, parse_percents,
                              parse_rate_type, parse_tenure_months, split_clauses)


def test_devanagari_digits():
    assert normalise("ऋण राशि ₹५०,०००") == "ऋण राशि ₹50,000"


def test_split_clauses_basic():
    text = "Loan amount Rs. 50,000. Interest 18% p.a. flat; Tenure 12 months\nप्रोसेसिंग शुल्क 2% है। कालावधी 6 महिने."
    cl = split_clauses(text)
    assert cl == ["Loan amount Rs. 50,000", "Interest 18% p.a. flat", "Tenure 12 months",
                  "प्रोसेसिंग शुल्क 2% है", "कालावधी 6 महिने"]


def test_split_keeps_decimals_and_titles():
    cl = split_clauses("Rate is 12.5% per annum. Contact Mr. A. Sharma at 1800-000-000.")
    assert cl == ["Rate is 12.5% per annum", "Contact Mr. A. Sharma at 1800-000-000"]


@pytest.mark.parametrize("text,expected", [
    ("Loan of ₹50,000", [50000]),
    ("Rs. 1,00,000 sanctioned", [100000]),
    ("Rs 999 processing", [999]),
    ("INR 2500", [2500]),
    ("रु. 5,000 शुल्क", [5000]),
    ("5000 रुपये शुल्क", [5000]),
    ("5000 रुपए", [5000]),
    ("1500 रुपयांचे शुल्क", [1500]),
    ("₹1.5 lakh loan", [150000]),
    ("2 लाख तक", [200000]),
    ("50 हजार रुपये", [50000]),
    ("₹५००", [500]),
    ("EMI 4917/-", [4917]),
    ("fee 2% of amount", []),
    ("12 months", []),
])
def test_amounts(text, expected):
    assert parse_amounts(text) == expected


@pytest.mark.parametrize("text,value,period", [
    ("Interest 1.5% per month flat", 1.5, "month"),
    ("18% p.a.", 18, "year"),
    ("15% per annum", 15, "year"),
    ("ब्याज 2% प्रति माह", 2, "month"),
    ("वार्षिक 14% व्याज", 14, "year"),
    ("14% वार्षिक", 14, "year"),
    ("दरमहा 2% फ्लॅट", 2, "month"),
    ("2 प्रतिशत शुल्क", 2, "unknown"),
    ("3 टक्के शुल्क", 3, "unknown"),
])
def test_percents(text, value, period):
    p = parse_percents(text)[0]
    assert (p.value, p.period) == (value, period)


@pytest.mark.parametrize("text,months", [
    ("Tenure 12 months", 12),
    ("१२ महीने", 12),
    ("१२ महिने", 12),
    ("6 महिन्यांसाठी", 6),
    ("1 year", 12),
    ("one year", 12),
    ("3 years", 36),
    ("2 वर्ष", 24),
    ("3 वर्षे", 36),
    ("2 साल", 24),
    ("90 days", 3),
    ("12 EMIs of 5000", 12),
    ("24 मासिक किस्तों में", 24),
    ("12 हप्त्यांमध्ये", 12),
    ("no tenure here", None),
])
def test_tenure(text, months):
    assert parse_tenure_months(text) == months


@pytest.mark.parametrize("text,kind", [
    ("18% flat", "flat"), ("फ्लैट दर", "flat"), ("फ्लॅट व्याज", "flat"),
    ("reducing balance", "reducing"), ("घटते शेष आधार पर", "reducing"),
    ("घटत्या शिलकीवर", "reducing"), ("interest 12%", None),
])
def test_rate_type(text, kind):
    assert parse_rate_type(text) == kind


@pytest.mark.parametrize("text,expected", [
    ("Processing fee ₹1,500 plus GST", (True, False)),
    ("Processing fee 2% + GST", (True, False)),
    ("Fee ₹590 inclusive of GST", (True, True)),
    ("शुल्क ₹1,500 जीएसटीसह", (True, True)),
    ("शुल्क ₹2,000 और जीएसटी", (True, False)),
    ("जीएसटी सहित ₹500", (True, True)),
    ("18% GST applies", (True, None)),
    ("no tax words", (False, None)),
])
def test_gst(text, expected):
    assert gst_info(text) == expected


def test_facts_combined():
    f = facts("Loan amount: ₹50,000 at 1.5% per month flat for 12 months")
    assert f.amounts == [50000]
    assert f.percents[0].value == 1.5 and f.percents[0].period == "month"
    assert f.tenure_months == 12 and f.rate_type == "flat" and f.loan_amount_words
