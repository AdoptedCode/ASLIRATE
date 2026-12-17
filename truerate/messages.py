"""Every word the user sees, pre-written in English, Hindi and Marathi.

The app never generates text: render() only picks these strings and fills in
numbers. Wording rules: never say "scam", "fair rate", "legal", "compliant" or
give legal advice; use "resembles", "not found in the text provided",
"based only on this text".

TODO(native-speaker review): Hindi and Marathi strings were written by the team
and need checking by native speakers.
"""

from __future__ import annotations

from typing import Optional

LANGS = ("en", "hi", "mr")

# --------------------------------------------------------------------- UI chrome
UI = {
    "en": {
        "lang_name": "English",
        "title": "ASLIRATE",
        "tagline": "See the real yearly cost of a loan offer",
        "offer_label": "Paste the loan offer (English, Hindi or Marathi)",
        "offer_placeholder": "Paste the offer text, SMS, or app screen text here…",
        "amount_label": "Loan amount (₹)",
        "tenure_label": "Tenure (months)",
        "emi_label": "EMI (₹ per month)",
        "rate_label": "Quoted rate (% per year)",
        "rate_type_label": "Rate type",
        "rate_type_unknown": "Not stated",
        "rate_type_flat": "Flat",
        "rate_type_reducing": "Reducing balance",
        "gst_label": "GST on fees (%)",
        "inputs_hint": "Leave a box empty to read it from the text. Enter the EMI, or a quoted rate and its type.",
        "check_button": "Check the real cost",
        "examples_label": "Try an example:",
        "loading": "Checking…",
        "verdict_title": "Result",
        "based_on_text": "Based only on this text",
        "cost_title": "What it really costs",
        "quoted": "Quoted rate",
        "apr_with_gst": "Real yearly cost (APR), GST on fees included",
        "apr_without_gst": "APR without GST on fees",
        "apr_no_fees": "Yearly rate if there were no fees",
        "emi": "EMI",
        "net_disbursed": "Money you actually receive",
        "total_repayable": "Total you repay",
        "total_cost": "Total cost (repaid minus received)",
        "upfront_fees": "Upfront fees incl. GST",
        "source_input": "from your input",
        "source_text": "from the text",
        "fees_title": "Fees found",
        "fee_col_name": "Fee",
        "fee_col_amount": "Amount",
        "fee_col_gst": "GST",
        "fee_col_total": "Total",
        "fee_col_quoted": "In quoted rate?",
        "fee_col_apr": "In real cost (APR)?",
        "yes": "Yes", "no": "No",
        "not_stated": "not stated",
        "gst_assumed_mark": "GST added (not stated)",
        "gst_included_mark": "incl. GST",
        "no_fees": "No fees found in the text provided.",
        "contingent_title": "Charges only if something happens (not in APR)",
        "flags_title": "Warning flags",
        "no_flags": "No warning flags from this text.",
        "missing_title": "Key Facts Statement items not found in the text provided",
        "missing_note": "RBI's Key Facts Statement should show these. \"Not found\" means not found in the text you pasted; it is not proof they are missing from the loan papers.",
        "found_title": "Items found",
        "ask_label": "What to ask the lender",
        "clauses_title": "How each sentence was read",
        "clause_col_text": "Sentence",
        "clause_col_cat": "Read as",
        "clause_col_score": "Match",
        "clause_col_nearest": "Closest example",
        "schedule_title": "Repayment table (RBI Annex C layout)",
        "sch_no": "No.", "sch_outstanding": "Outstanding principal", "sch_principal": "Principal",
        "sch_interest": "Interest", "sch_instalment": "Instalment",
        "scope_note": "Scope: retail and MSME term loans. Credit card receivables (including card EMIs) are outside RBI's Key Facts Statement rules.",
        "disclaimer": "This tool reads only the text you give it and does arithmetic. It is not legal or financial advice and does not say whether a lender is right or wrong.",
        "error_api": "The embedding service (BharatGen Param 2) could not be reached, so the text could not be read. Please try again in a minute. No other model is used as a fallback.",
        "error_input": "Please check the numbers you entered.",
        "error_empty": "Please paste the offer text or enter the loan numbers.",
        "stub_banner": "TEST MODE — STUB EMBEDDER. These results are NOT real: sentence matching uses a test stand-in, not Param 2 Embedding.",
        "copy_card": "Copy verdict",
        "copied": "Copied",
        "model_note": "Sentence matching: BharatGen Param 2 Embedding only. Everything else is fixed rules and arithmetic.",
    },
    "hi": {
        "lang_name": "हिन्दी",
        "title": "ASLIRATE",
        "tagline": "लोन ऑफ़र की असली सालाना लागत देखें",
        "offer_label": "लोन ऑफ़र यहाँ चिपकाएँ (अंग्रेज़ी, हिन्दी या मराठी)",
        "offer_placeholder": "ऑफ़र का टेक्स्ट, SMS या ऐप स्क्रीन का टेक्स्ट यहाँ चिपकाएँ…",
        "amount_label": "लोन राशि (₹)",
        "tenure_label": "अवधि (महीने)",
        "emi_label": "ईएमआई (₹ प्रति माह)",
        "rate_label": "बताई गई ब्याज दर (% प्रति वर्ष)",
        "rate_type_label": "दर का प्रकार",
        "rate_type_unknown": "नहीं बताया",
        "rate_type_flat": "फ्लैट",
        "rate_type_reducing": "घटता शेष",
        "gst_label": "शुल्क पर जीएसटी (%)",
        "inputs_hint": "जो खाना खाली छोड़ेंगे, वह टेक्स्ट से पढ़ा जाएगा। ईएमआई, या बताई गई दर और उसका प्रकार भरें।",
        "check_button": "असली लागत जाँचें",
        "examples_label": "उदाहरण आज़माएँ:",
        "loading": "जाँच हो रही है…",
        "verdict_title": "परिणाम",
        "based_on_text": "केवल इसी टेक्स्ट के आधार पर",
        "cost_title": "असल में कितना खर्च",
        "quoted": "बताई गई दर",
        "apr_with_gst": "असली सालाना लागत (APR), शुल्क पर जीएसटी सहित",
        "apr_without_gst": "शुल्क पर जीएसटी के बिना APR",
        "apr_no_fees": "कोई शुल्क न हो तो सालाना दर",
        "emi": "ईएमआई",
        "net_disbursed": "आपको असल में मिलने वाली राशि",
        "total_repayable": "कुल चुकाई जाने वाली राशि",
        "total_cost": "कुल लागत (चुकाई गई राशि घटा मिली राशि)",
        "upfront_fees": "अग्रिम शुल्क, जीएसटी सहित",
        "source_input": "आपके द्वारा भरा गया",
        "source_text": "टेक्स्ट से",
        "fees_title": "मिले हुए शुल्क",
        "fee_col_name": "शुल्क",
        "fee_col_amount": "राशि",
        "fee_col_gst": "जीएसटी",
        "fee_col_total": "कुल",
        "fee_col_quoted": "बताई गई दर में शामिल?",
        "fee_col_apr": "असली लागत (APR) में शामिल?",
        "yes": "हाँ", "no": "नहीं",
        "not_stated": "नहीं बताया",
        "gst_assumed_mark": "जीएसटी जोड़ा गया (बताया नहीं गया)",
        "gst_included_mark": "जीएसटी सहित",
        "no_fees": "दिए गए टेक्स्ट में कोई शुल्क नहीं मिला।",
        "contingent_title": "केवल कुछ होने पर लगने वाले शुल्क (APR में नहीं)",
        "flags_title": "चेतावनी संकेत",
        "no_flags": "इस टेक्स्ट से कोई चेतावनी संकेत नहीं मिला।",
        "missing_title": "मुख्य तथ्य विवरण (KFS) की बातें जो दिए गए टेक्स्ट में नहीं मिलीं",
        "missing_note": "आरबीआई के मुख्य तथ्य विवरण में ये बातें होनी चाहिए। \"नहीं मिला\" का मतलब है आपके चिपकाए टेक्स्ट में नहीं मिला; यह इस बात का प्रमाण नहीं कि लोन के कागज़ों में ये नहीं हैं।",
        "found_title": "मिली हुई बातें",
        "ask_label": "ऋणदाता से क्या पूछें",
        "clauses_title": "हर वाक्य को कैसे पढ़ा गया",
        "clause_col_text": "वाक्य",
        "clause_col_cat": "किस रूप में पढ़ा",
        "clause_col_score": "मिलान",
        "clause_col_nearest": "सबसे नज़दीकी उदाहरण",
        "schedule_title": "चुकौती तालिका (आरबीआई अनुलग्नक C प्रारूप)",
        "sch_no": "क्रम", "sch_outstanding": "बकाया मूलधन", "sch_principal": "मूलधन",
        "sch_interest": "ब्याज", "sch_instalment": "किस्त",
        "scope_note": "दायरा: खुदरा और MSME टर्म लोन। क्रेडिट कार्ड बकाया (कार्ड ईएमआई सहित) आरबीआई के मुख्य तथ्य विवरण नियमों के दायरे से बाहर है।",
        "disclaimer": "यह टूल केवल आपके दिए टेक्स्ट को पढ़ता है और गणना करता है। यह कानूनी या वित्तीय सलाह नहीं है और यह नहीं बताता कि ऋणदाता सही है या गलत।",
        "error_api": "एम्बेडिंग सेवा (BharatGen Param 2) से संपर्क नहीं हो सका, इसलिए टेक्स्ट पढ़ा नहीं जा सका। कृपया एक मिनट बाद फिर कोशिश करें। विकल्प के रूप में कोई दूसरा मॉडल इस्तेमाल नहीं किया जाता।",
        "error_input": "कृपया भरी गई संख्याएँ जाँचें।",
        "error_empty": "कृपया ऑफ़र का टेक्स्ट चिपकाएँ या लोन की संख्याएँ भरें।",
        "stub_banner": "टेस्ट मोड — स्टब एम्बेडर। ये परिणाम असली नहीं हैं: वाक्य-मिलान Param 2 Embedding से नहीं, एक टेस्ट विकल्प से हो रहा है।",
        "copy_card": "परिणाम कॉपी करें",
        "copied": "कॉपी हो गया",
        "model_note": "वाक्य-मिलान: केवल BharatGen Param 2 Embedding। बाकी सब तय नियम और गणना है।",
    },
    "mr": {
        "lang_name": "मराठी",
        "title": "ASLIRATE",
        "tagline": "कर्ज ऑफरचा खरा वार्षिक खर्च पाहा",
        "offer_label": "कर्ज ऑफर येथे चिकटवा (इंग्रजी, हिंदी किंवा मराठी)",
        "offer_placeholder": "ऑफरचा मजकूर, SMS किंवा ॲप स्क्रीनवरील मजकूर येथे चिकटवा…",
        "amount_label": "कर्ज रक्कम (₹)",
        "tenure_label": "कालावधी (महिने)",
        "emi_label": "ईएमआय (₹ दरमहा)",
        "rate_label": "सांगितलेला व्याजदर (% वार्षिक)",
        "rate_type_label": "दराचा प्रकार",
        "rate_type_unknown": "सांगितलेले नाही",
        "rate_type_flat": "फ्लॅट",
        "rate_type_reducing": "घटती शिल्लक",
        "gst_label": "शुल्कावर जीएसटी (%)",
        "inputs_hint": "जो रकाना रिकामा ठेवाल तो मजकुरातून वाचला जाईल. ईएमआय, किंवा सांगितलेला दर आणि त्याचा प्रकार भरा.",
        "check_button": "खरा खर्च तपासा",
        "examples_label": "उदाहरण वापरून पाहा:",
        "loading": "तपासणी सुरू आहे…",
        "verdict_title": "निकाल",
        "based_on_text": "फक्त या मजकुराच्या आधारे",
        "cost_title": "प्रत्यक्षात किती खर्च",
        "quoted": "सांगितलेला दर",
        "apr_with_gst": "खरा वार्षिक खर्च (APR), शुल्कावरील जीएसटीसह",
        "apr_without_gst": "शुल्कावरील जीएसटीशिवाय APR",
        "apr_no_fees": "कोणतेही शुल्क नसते तर वार्षिक दर",
        "emi": "ईएमआय",
        "net_disbursed": "तुम्हाला प्रत्यक्षात मिळणारी रक्कम",
        "total_repayable": "एकूण परतफेड",
        "total_cost": "एकूण खर्च (परतफेड वजा मिळालेली रक्कम)",
        "upfront_fees": "आगाऊ शुल्क, जीएसटीसह",
        "source_input": "तुम्ही भरलेले",
        "source_text": "मजकुरातून",
        "fees_title": "आढळलेले शुल्क",
        "fee_col_name": "शुल्क",
        "fee_col_amount": "रक्कम",
        "fee_col_gst": "जीएसटी",
        "fee_col_total": "एकूण",
        "fee_col_quoted": "सांगितलेल्या दरात समाविष्ट?",
        "fee_col_apr": "खऱ्या खर्चात (APR) समाविष्ट?",
        "yes": "होय", "no": "नाही",
        "not_stated": "सांगितलेले नाही",
        "gst_assumed_mark": "जीएसटी जोडला (सांगितलेला नाही)",
        "gst_included_mark": "जीएसटीसह",
        "no_fees": "दिलेल्या मजकुरात कोणतेही शुल्क आढळले नाही.",
        "contingent_title": "काही घडल्यासच लागणारे शुल्क (APR मध्ये नाही)",
        "flags_title": "इशारे",
        "no_flags": "या मजकुरातून कोणताही इशारा आढळला नाही.",
        "missing_title": "मुख्य तथ्य विवरणातील (KFS) बाबी ज्या दिलेल्या मजकुरात आढळल्या नाहीत",
        "missing_note": "आरबीआयच्या मुख्य तथ्य विवरणात या बाबी असायला हव्यात. \"आढळले नाही\" म्हणजे तुम्ही चिकटवलेल्या मजकुरात आढळले नाही; कर्जाच्या कागदपत्रांत त्या नाहीत याचा हा पुरावा नाही.",
        "found_title": "आढळलेल्या बाबी",
        "ask_label": "कर्जदात्याला काय विचारावे",
        "clauses_title": "प्रत्येक वाक्य कसे वाचले",
        "clause_col_text": "वाक्य",
        "clause_col_cat": "कसे वाचले",
        "clause_col_score": "जुळणी",
        "clause_col_nearest": "सर्वात जवळचे उदाहरण",
        "schedule_title": "परतफेड तक्ता (आरबीआय परिशिष्ट C रचना)",
        "sch_no": "क्र.", "sch_outstanding": "थकीत मुद्दल", "sch_principal": "मुद्दल",
        "sch_interest": "व्याज", "sch_instalment": "हप्ता",
        "scope_note": "व्याप्ती: किरकोळ आणि MSME मुदत कर्जे. क्रेडिट कार्ड थकबाकी (कार्ड ईएमआयसह) आरबीआयच्या मुख्य तथ्य विवरण नियमांच्या बाहेर आहे.",
        "disclaimer": "हे साधन फक्त तुम्ही दिलेला मजकूर वाचते आणि गणित करते. हा कायदेशीर किंवा आर्थिक सल्ला नाही आणि कर्जदाता बरोबर की चूक हे सांगत नाही.",
        "error_api": "एम्बेडिंग सेवेशी (BharatGen Param 2) संपर्क होऊ शकला नाही, त्यामुळे मजकूर वाचता आला नाही. कृपया एका मिनिटाने पुन्हा प्रयत्न करा. पर्याय म्हणून दुसरे कोणतेही मॉडेल वापरले जात नाही.",
        "error_input": "कृपया भरलेले आकडे तपासा.",
        "error_empty": "कृपया ऑफरचा मजकूर चिकटवा किंवा कर्जाचे आकडे भरा.",
        "stub_banner": "चाचणी मोड — स्टब एम्बेडर. हे निकाल खरे नाहीत: वाक्य-जुळणी Param 2 Embedding ने नव्हे, तर चाचणीसाठीच्या पर्यायाने होत आहे.",
        "copy_card": "निकाल कॉपी करा",
        "copied": "कॉपी झाले",
        "model_note": "वाक्य-जुळणी: फक्त BharatGen Param 2 Embedding. बाकी सर्व ठरलेले नियम आणि गणित आहे.",
    },
}

# --------------------------------------------------------------------- report strings
HEADLINE = {
    "en": {"quoted": "Quoted {quoted} → real cost {apr}", "apr_only": "Real yearly cost (APR): {apr}",
           "none": "The real cost could not be calculated"},
    "hi": {"quoted": "बताई गई दर {quoted} → असली लागत {apr}", "apr_only": "असली सालाना लागत (APR): {apr}",
           "none": "असली लागत की गणना नहीं हो सकी"},
    "mr": {"quoted": "सांगितलेला दर {quoted} → खरा खर्च {apr}", "apr_only": "खरा वार्षिक खर्च (APR): {apr}",
           "none": "खरा खर्च मोजता आला नाही"},
}

VERDICT = {
    "en": {"red": "Serious concerns found", "amber": "Some concerns found", "green": "Few concerns found"},
    "hi": {"red": "गंभीर चिंताएँ मिलीं", "amber": "कुछ चिंताएँ मिलीं", "green": "कम चिंताएँ मिलीं"},
    "mr": {"red": "गंभीर चिंता आढळल्या", "amber": "काही चिंता आढळल्या", "green": "कमी चिंता आढळल्या"},
}

RATE_TYPE = {
    "en": {"flat": "flat", "reducing": "reducing balance", None: "rate"},
    "hi": {"flat": "फ्लैट", "reducing": "घटता शेष", None: "दर"},
    "mr": {"flat": "फ्लॅट", "reducing": "घटती शिल्लक", None: "दर"},
}

CATEGORY = {
    "en": {"processing_fee": "Processing fee", "insurance_addon": "Insurance add-on",
           "documentation_charge": "Documentation / stamp charges", "gst": "GST",
           "late_payment_penal": "Late payment / penal charge", "prepayment_foreclosure": "Prepayment / foreclosure",
           "flat_rate_quote": "Flat rate quote", "reducing_rate_quote": "Reducing rate quote",
           "apr_stated": "APR stated", "tenure": "Tenure", "emi_amount": "EMI amount",
           "grievance_officer": "Grievance officer", "recovery_agent": "Recovery agents",
           "cooling_off": "Cooling-off period", "other": "Other", "unclear": "Unclear"},
    "hi": {"processing_fee": "प्रोसेसिंग शुल्क", "insurance_addon": "जोड़ा गया बीमा",
           "documentation_charge": "दस्तावेज़ / स्टांप शुल्क", "gst": "जीएसटी",
           "late_payment_penal": "विलंब / दंड शुल्क", "prepayment_foreclosure": "पूर्व-भुगतान / फोरक्लोज़र",
           "flat_rate_quote": "फ्लैट दर", "reducing_rate_quote": "घटते शेष पर दर",
           "apr_stated": "बताया गया APR", "tenure": "अवधि", "emi_amount": "ईएमआई राशि",
           "grievance_officer": "शिकायत निवारण अधिकारी", "recovery_agent": "वसूली एजेंट",
           "cooling_off": "कूलिंग-ऑफ अवधि", "other": "अन्य", "unclear": "अस्पष्ट"},
    "mr": {"processing_fee": "प्रक्रिया शुल्क", "insurance_addon": "जोडलेला विमा",
           "documentation_charge": "कागदपत्र / मुद्रांक शुल्क", "gst": "जीएसटी",
           "late_payment_penal": "विलंब / दंड शुल्क", "prepayment_foreclosure": "पूर्वफेड / फोरक्लोजर",
           "flat_rate_quote": "फ्लॅट दर", "reducing_rate_quote": "घटत्या शिलकीवर दर",
           "apr_stated": "सांगितलेला APR", "tenure": "कालावधी", "emi_amount": "ईएमआय रक्कम",
           "grievance_officer": "तक्रार निवारण अधिकारी", "recovery_agent": "वसुली प्रतिनिधी",
           "cooling_off": "कूलिंग-ऑफ कालावधी", "other": "इतर", "unclear": "अस्पष्ट"},
}

# Required KFS items: (label, question to ask the lender)
REQUIRED = {
    "en": {
        "sanctioned_amount": ("Loan amount (sanctioned)", "What is the exact sanctioned loan amount?"),
        "loan_term": ("Loan term", "What is the loan term in months?"),
        "instalment_details": ("Instalment details (amount, number, due dates)", "How many instalments, how much is each, and when is each due?"),
        "interest_rate_type": ("Interest rate and its type (fixed/floating, flat/reducing)", "What is the interest rate, is it fixed or floating, and is it on a reducing balance?"),
        "fees_lender": ("Fees payable to the lender", "Please list every fee I pay to you, with GST."),
        "fees_third_party": ("Fees payable to third parties (insurance, stamp duty…)", "Are there insurance, stamp duty or other third-party charges, and how much?"),
        "apr": ("Annual Percentage Rate (APR)", "What is the APR including all fees, as in the Key Facts Statement?"),
        "penal_charges": ("Penal / late-payment charges", "How much is charged if I pay late or miss an instalment?"),
        "foreclosure_charges": ("Foreclosure / prepayment charges", "Can I repay early, and what does it cost?"),
        "recovery_agent": ("Use of recovery agents", "Will recovery agents be used, and where is the list of them?"),
        "grievance": ("Grievance redressal officer and contact", "Who is the grievance redressal officer and how do I contact them?"),
        "cooling_off": ("Cooling-off / look-up period (digital loans)", "Is there a cooling-off period in which I can exit without a penalty?"),
    },
    "hi": {
        "sanctioned_amount": ("लोन राशि (स्वीकृत)", "स्वीकृत लोन राशि ठीक-ठीक कितनी है?"),
        "loan_term": ("लोन की अवधि", "लोन की अवधि कितने महीने है?"),
        "instalment_details": ("किस्तों का विवरण (राशि, संख्या, तारीखें)", "कितनी किस्तें हैं, हर किस्त कितनी है और कब देनी है?"),
        "interest_rate_type": ("ब्याज दर और उसका प्रकार (स्थिर/फ्लोटिंग, फ्लैट/घटता शेष)", "ब्याज दर कितनी है, स्थिर है या फ्लोटिंग, और क्या घटते शेष पर है?"),
        "fees_lender": ("ऋणदाता को देय शुल्क", "कृपया जीएसटी सहित वे सभी शुल्क बताएँ जो मुझे आपको देने होंगे।"),
        "fees_third_party": ("तीसरे पक्ष को देय शुल्क (बीमा, स्टांप शुल्क…)", "क्या बीमा, स्टांप शुल्क या कोई अन्य तीसरे पक्ष का शुल्क है, और कितना?"),
        "apr": ("वार्षिक प्रतिशत दर (APR)", "सभी शुल्क मिलाकर APR कितना है, जैसा मुख्य तथ्य विवरण में होता है?"),
        "penal_charges": ("दंड / विलंब शुल्क", "देर से भुगतान या किस्त छूटने पर कितना शुल्क लगेगा?"),
        "foreclosure_charges": ("फोरक्लोज़र / पूर्व-भुगतान शुल्क", "क्या मैं जल्दी चुका सकता/सकती हूँ, और उसका कितना शुल्क है?"),
        "recovery_agent": ("वसूली एजेंटों का उपयोग", "क्या वसूली एजेंट इस्तेमाल होंगे, और उनकी सूची कहाँ है?"),
        "grievance": ("शिकायत निवारण अधिकारी और संपर्क", "शिकायत निवारण अधिकारी कौन है और उनसे कैसे संपर्क करें?"),
        "cooling_off": ("कूलिंग-ऑफ / लुक-अप अवधि (डिजिटल लोन)", "क्या कोई कूलिंग-ऑफ अवधि है जिसमें मैं बिना दंड के लोन छोड़ सकूँ?"),
    },
    "mr": {
        "sanctioned_amount": ("कर्ज रक्कम (मंजूर)", "मंजूर कर्ज रक्कम नेमकी किती आहे?"),
        "loan_term": ("कर्जाचा कालावधी", "कर्जाचा कालावधी किती महिने आहे?"),
        "instalment_details": ("हप्त्यांचा तपशील (रक्कम, संख्या, तारखा)", "किती हप्ते आहेत, प्रत्येक हप्ता किती आणि केव्हा भरायचा?"),
        "interest_rate_type": ("व्याजदर आणि त्याचा प्रकार (स्थिर/बदलता, फ्लॅट/घटती शिल्लक)", "व्याजदर किती आहे, तो स्थिर आहे की बदलता, आणि घटत्या शिलकीवर आहे का?"),
        "fees_lender": ("कर्जदात्याला द्यायचे शुल्क", "कृपया जीएसटीसह मला तुम्हाला द्यायचे सर्व शुल्क सांगा."),
        "fees_third_party": ("त्रयस्थांना द्यायचे शुल्क (विमा, मुद्रांक शुल्क…)", "विमा, मुद्रांक शुल्क किंवा इतर त्रयस्थ शुल्क आहे का, आणि किती?"),
        "apr": ("वार्षिक टक्केवारी दर (APR)", "सर्व शुल्कांसह APR किती आहे, जसा मुख्य तथ्य विवरणात असतो?"),
        "penal_charges": ("दंड / विलंब शुल्क", "उशिरा भरणा केल्यास किंवा हप्ता चुकल्यास किती शुल्क लागेल?"),
        "foreclosure_charges": ("फोरक्लोजर / पूर्वफेड शुल्क", "मी लवकर परतफेड करू शकतो/शकते का, आणि त्याचे शुल्क किती?"),
        "recovery_agent": ("वसुली प्रतिनिधींचा वापर", "वसुली प्रतिनिधी वापरले जातील का, आणि त्यांची यादी कुठे आहे?"),
        "grievance": ("तक्रार निवारण अधिकारी आणि संपर्क", "तक्रार निवारण अधिकारी कोण आहेत आणि त्यांच्याशी संपर्क कसा साधावा?"),
        "cooling_off": ("कूलिंग-ऑफ / लुक-अप कालावधी (डिजिटल कर्ज)", "दंडाशिवाय कर्जातून बाहेर पडता येईल असा कूलिंग-ऑफ कालावधी आहे का?"),
    },
}

# Flags: (title, detail, question)
FLAGS = {
    "en": {
        "flat_rate": ("A flat rate is quoted as if it were the yearly rate",
                      "The offer quotes {quoted} flat. Flat interest is charged on the full amount for the whole term, even as you repay, so the real yearly cost is {apr}.",
                      "What is the APR on a reducing-balance basis, including all fees, as shown in the Key Facts Statement?"),
        "monthly_rate": ("The rate is quoted per month",
                         "{monthly} per month is {annual} per year, before any fees.",
                         "What is the yearly APR including all fees?"),
        "fees_outside_rate": ("Fees are not included in the quoted rate",
                              "Upfront fees of {fees} (with GST) come out of the loan, so you receive {net} but repay as if you got {principal}. Counting the fees, the yearly cost is {apr}, not {quoted}.",
                              "Is every fee listed in the Key Facts Statement and included in the APR?"),
        "apr_mismatch": ("The stated APR differs from the calculation",
                         "The text states an APR of {stated}. From the numbers given, the calculated APR is {computed} ({diff} points apart).",
                         "Which fees and payments were used to calculate the stated APR?"),
        "emi_mismatch": ("The EMI does not match the quoted rate",
                         "At {quoted} ({rate_type}) the EMI would be {expected}, but the EMI given is {emi}. The calculation uses the EMI you actually pay.",
                         "How is the EMI calculated, and what rate does it really use?"),
        "insurance_addon": ("Insurance is added to the loan",
                            "The text mentions insurance with the loan{amount_part}. If it is taken from the loan amount, it raises your real cost.",
                            "Is this insurance optional? Can I take the loan without it, and what is the premium?"),
        "fee_no_amount": ("A fee is mentioned without an amount: {fee}",
                          "No amount was found next to this fee, so it is not counted and the real cost may be higher.",
                          "What is the exact amount of this fee, including GST?"),
        "penal_no_amount": ("Penal charges are mentioned without an amount",
                            "Late-payment or penal charges are mentioned, but no amount or rate was found in the same sentence.",
                            "Exactly how much is charged for a late or missed payment?"),
        "gst_assumed": ("GST was added to the fees",
                        "The text does not say whether the fees include GST, so {gst} GST was added because the borrower pays it. APR without GST on fees: {apr_wo}.",
                        "Do the fees shown include GST?"),
        "rate_type_assumed": ("The rate type is not stated",
                              "The text does not say whether the rate is flat or on a reducing balance; it was treated as reducing balance.",
                              "Is the interest rate flat or on a reducing balance?"),
    },
    "hi": {
        "flat_rate": ("फ्लैट दर को सालाना दर की तरह बताया गया है",
                      "ऑफ़र में {quoted} फ्लैट दर बताई गई है। फ्लैट ब्याज पूरी अवधि तक पूरी राशि पर लगता है, भले ही आप चुकाते जाएँ, इसलिए असली सालाना लागत {apr} है।",
                      "सभी शुल्क मिलाकर, घटते शेष के आधार पर APR कितना है, जैसा मुख्य तथ्य विवरण में दिखाया जाता है?"),
        "monthly_rate": ("दर प्रति माह बताई गई है",
                         "{monthly} प्रति माह का मतलब है {annual} प्रति वर्ष, शुल्क जोड़ने से पहले।",
                         "सभी शुल्क मिलाकर सालाना APR कितना है?"),
        "fees_outside_rate": ("शुल्क बताई गई दर में शामिल नहीं हैं",
                              "{fees} के अग्रिम शुल्क (जीएसटी सहित) लोन से कटते हैं, इसलिए आपको {net} मिलते हैं पर चुकाना {principal} के हिसाब से होता है। शुल्क जोड़कर सालाना लागत {apr} है, {quoted} नहीं।",
                              "क्या हर शुल्क मुख्य तथ्य विवरण में लिखा है और APR में जोड़ा गया है?"),
        "apr_mismatch": ("बताया गया APR गणना से अलग है",
                         "टेक्स्ट में APR {stated} बताया गया है। दी गई संख्याओं से गणना किया गया APR {computed} है ({diff} अंकों का अंतर)।",
                         "बताए गए APR की गणना में कौन-से शुल्क और भुगतान लिए गए?"),
        "emi_mismatch": ("ईएमआई बताई गई दर से मेल नहीं खाती",
                         "{quoted} ({rate_type}) पर ईएमआई {expected} होनी चाहिए, पर दी गई ईएमआई {emi} है। गणना उसी ईएमआई से की गई है जो आप असल में चुकाते हैं।",
                         "ईएमआई कैसे निकाली गई है, और असल में कौन-सी दर लगी है?"),
        "insurance_addon": ("लोन के साथ बीमा जोड़ा गया है",
                            "टेक्स्ट में लोन के साथ बीमा का ज़िक्र है{amount_part}। अगर यह लोन राशि से काटा जाता है, तो आपकी असली लागत बढ़ती है।",
                            "क्या यह बीमा वैकल्पिक है? क्या मैं इसके बिना लोन ले सकता/सकती हूँ, और प्रीमियम कितना है?"),
        "fee_no_amount": ("शुल्क का ज़िक्र है पर राशि नहीं: {fee}",
                          "इस शुल्क के साथ कोई राशि नहीं मिली, इसलिए इसे गिना नहीं गया और असली लागत ज़्यादा हो सकती है।",
                          "जीएसटी सहित इस शुल्क की ठीक-ठीक राशि कितनी है?"),
        "penal_no_amount": ("दंड शुल्क का ज़िक्र है पर राशि नहीं",
                            "विलंब या दंड शुल्क का ज़िक्र है, पर उसी वाक्य में कोई राशि या दर नहीं मिली।",
                            "देर से भुगतान या किस्त छूटने पर ठीक-ठीक कितना शुल्क लगता है?"),
        "gst_assumed": ("शुल्क पर जीएसटी जोड़ा गया",
                        "टेक्स्ट में नहीं लिखा कि शुल्क जीएसटी सहित हैं या नहीं, इसलिए {gst} जीएसटी जोड़ा गया क्योंकि उसे उधारकर्ता चुकाता है। शुल्क पर जीएसटी के बिना APR: {apr_wo}।",
                        "क्या दिखाए गए शुल्क जीएसटी सहित हैं?"),
        "rate_type_assumed": ("दर का प्रकार नहीं बताया गया",
                              "टेक्स्ट में नहीं लिखा कि दर फ्लैट है या घटते शेष पर; इसे घटते शेष पर माना गया।",
                              "ब्याज दर फ्लैट है या घटते शेष पर?"),
    },
    "mr": {
        "flat_rate": ("फ्लॅट दर वार्षिक दर असल्यासारखा सांगितला आहे",
                      "ऑफरमध्ये {quoted} फ्लॅट दर सांगितला आहे. फ्लॅट व्याज तुम्ही परतफेड करत असतानाही संपूर्ण कालावधीत पूर्ण रकमेवर लागते, त्यामुळे खरा वार्षिक खर्च {apr} आहे.",
                      "सर्व शुल्कांसह, घटत्या शिलकीवर APR किती आहे, जसा मुख्य तथ्य विवरणात दाखवला जातो?"),
        "monthly_rate": ("दर दरमहा सांगितला आहे",
                         "दरमहा {monthly} म्हणजे वार्षिक {annual}, शुल्क जोडण्यापूर्वी.",
                         "सर्व शुल्कांसह वार्षिक APR किती आहे?"),
        "fees_outside_rate": ("शुल्क सांगितलेल्या दरात समाविष्ट नाहीत",
                              "{fees} चे आगाऊ शुल्क (जीएसटीसह) कर्जातून कापले जातात, त्यामुळे तुम्हाला {net} मिळतात पण परतफेड {principal} नुसार करावी लागते. शुल्क धरून वार्षिक खर्च {apr} आहे, {quoted} नाही.",
                              "प्रत्येक शुल्क मुख्य तथ्य विवरणात दिले आहे आणि APR मध्ये धरले आहे का?"),
        "apr_mismatch": ("सांगितलेला APR गणनेपेक्षा वेगळा आहे",
                         "मजकुरात APR {stated} सांगितला आहे. दिलेल्या आकड्यांवरून मोजलेला APR {computed} आहे ({diff} अंकांचा फरक).",
                         "सांगितलेला APR मोजताना कोणते शुल्क आणि भरणा धरले?"),
        "emi_mismatch": ("ईएमआय सांगितलेल्या दराशी जुळत नाही",
                         "{quoted} ({rate_type}) दराने ईएमआय {expected} असायला हवा, पण दिलेला ईएमआय {emi} आहे. गणना तुम्ही प्रत्यक्ष भरता त्या ईएमआयवर केली आहे.",
                         "ईएमआय कसा मोजला आहे, आणि प्रत्यक्षात कोणता दर लावला आहे?"),
        "insurance_addon": ("कर्जासोबत विमा जोडला आहे",
                            "मजकुरात कर्जासोबत विम्याचा उल्लेख आहे{amount_part}. तो कर्ज रकमेतून कापला गेल्यास तुमचा खरा खर्च वाढतो.",
                            "हा विमा ऐच्छिक आहे का? मी त्याशिवाय कर्ज घेऊ शकतो/शकते का, आणि हप्ता किती आहे?"),
        "fee_no_amount": ("रक्कम न सांगता शुल्काचा उल्लेख: {fee}",
                          "या शुल्कासोबत कोणतीही रक्कम आढळली नाही, त्यामुळे ते धरलेले नाही आणि खरा खर्च जास्त असू शकतो.",
                          "जीएसटीसह या शुल्काची नेमकी रक्कम किती आहे?"),
        "penal_no_amount": ("रक्कम न सांगता दंड शुल्काचा उल्लेख",
                            "विलंब किंवा दंड शुल्काचा उल्लेख आहे, पण त्याच वाक्यात कोणतीही रक्कम किंवा दर आढळला नाही.",
                            "उशिरा भरणा किंवा हप्ता चुकल्यास नेमके किती शुल्क लागते?"),
        "gst_assumed": ("शुल्कावर जीएसटी जोडला",
                        "शुल्क जीएसटीसह आहेत की नाही हे मजकुरात सांगितलेले नाही, म्हणून {gst} जीएसटी जोडला कारण तो कर्जदार भरतो. शुल्कावरील जीएसटीशिवाय APR: {apr_wo}.",
                        "दाखवलेले शुल्क जीएसटीसह आहेत का?"),
        "rate_type_assumed": ("दराचा प्रकार सांगितलेला नाही",
                              "दर फ्लॅट आहे की घटत्या शिलकीवर हे मजकुरात सांगितलेले नाही; तो घटत्या शिलकीवर धरला आहे.",
                              "व्याजदर फ्लॅट आहे की घटत्या शिलकीवर?"),
    },
}

INSURANCE_AMOUNT_PART = {"en": " ({amount})", "hi": " ({amount})", "mr": " ({amount})"}

COST_ERRORS = {
    "en": {
        "missing_inputs": "Enter the loan amount and tenure (or include them in the text) to calculate the real cost.",
        "missing_emi_or_rate": "Enter the EMI, or a quoted rate and its type, to calculate the real cost.",
        "missing_rate": "Enter the quoted rate to calculate the real cost.",
        "fees_exceed_principal": "The fees found are larger than the loan amount. Please check the numbers.",
        "payments_too_small": "The payments are too small to repay this loan. Please check the EMI and tenure.",
        "_default": "Please check the numbers entered.",
    },
    "hi": {
        "missing_inputs": "असली लागत निकालने के लिए लोन राशि और अवधि भरें (या टेक्स्ट में शामिल करें)।",
        "missing_emi_or_rate": "असली लागत निकालने के लिए ईएमआई, या बताई गई दर और उसका प्रकार भरें।",
        "missing_rate": "असली लागत निकालने के लिए बताई गई दर भरें।",
        "fees_exceed_principal": "मिले हुए शुल्क लोन राशि से ज़्यादा हैं। कृपया संख्याएँ जाँचें।",
        "payments_too_small": "भुगतान इस लोन को चुकाने के लिए बहुत कम हैं। कृपया ईएमआई और अवधि जाँचें।",
        "_default": "कृपया भरी गई संख्याएँ जाँचें।",
    },
    "mr": {
        "missing_inputs": "खरा खर्च मोजण्यासाठी कर्ज रक्कम आणि कालावधी भरा (किंवा मजकुरात द्या).",
        "missing_emi_or_rate": "खरा खर्च मोजण्यासाठी ईएमआय, किंवा सांगितलेला दर आणि त्याचा प्रकार भरा.",
        "missing_rate": "खरा खर्च मोजण्यासाठी सांगितलेला दर भरा.",
        "fees_exceed_principal": "आढळलेले शुल्क कर्ज रकमेपेक्षा जास्त आहेत. कृपया आकडे तपासा.",
        "payments_too_small": "भरणा हे कर्ज फेडण्यासाठी खूप कमी आहे. कृपया ईएमआय आणि कालावधी तपासा.",
        "_default": "कृपया भरलेले आकडे तपासा.",
    },
}


# --------------------------------------------------------------------- formatting
def fmt_pct(x: Optional[float]) -> str:
    return "—" if x is None else f"{x:.2f}%"


def fmt_inr(x: Optional[float], decimals: int = 0) -> str:
    """Indian digit grouping: ₹1,23,456."""
    if x is None:
        return "—"
    neg = x < 0
    x = abs(x)
    s = f"{x:.{decimals}f}"
    whole, _, frac = s.partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    return ("-" if neg else "") + "₹" + whole + (f".{frac}" if frac else "")


def _emi_fmt(x):
    return fmt_inr(x, 2 if x is not None and abs(x - round(x)) > 0.004 else 0)


# --------------------------------------------------------------------- render
def render(report: dict, lang: str) -> dict:
    """Fill the pre-written strings for one language with the report's numbers."""
    if lang not in LANGS:
        lang = "en"
    cost = report.get("cost")
    inputs = report["inputs"]
    out: dict = {"lang": lang}

    if cost:
        quoted = cost.get("quoted_rate_pct")
        if quoted is not None:
            rt = RATE_TYPE[lang].get(cost.get("rate_type"))
            q = f"{fmt_pct(quoted)} {rt}" if cost.get("rate_type") else fmt_pct(quoted)
            out["headline"] = HEADLINE[lang]["quoted"].format(quoted=q, apr=fmt_pct(cost["apr_pct"]))
        else:
            out["headline"] = HEADLINE[lang]["apr_only"].format(apr=fmt_pct(cost["apr_pct"]))
        out["cost_rows"] = [
            ("quoted", fmt_pct(quoted) if quoted is not None else UI[lang]["not_stated"]),
            ("apr_with_gst", fmt_pct(cost["apr_pct"])),
            ("apr_without_gst", fmt_pct(cost["apr_without_gst_pct"])),
            ("apr_no_fees", fmt_pct(cost["apr_no_fees_pct"])),
            ("emi", _emi_fmt(cost["emi"])),
            ("upfront_fees", fmt_inr(cost["upfront_fees_total"])),
            ("net_disbursed", fmt_inr(cost["net_disbursed"])),
            ("total_repayable", fmt_inr(cost["total_repayable"])),
            ("total_cost", fmt_inr(cost["total_cost"])),
        ]
        out["cost_rows"] = [{"label": UI[lang][k], "value": v} for k, v in out["cost_rows"]]
    else:
        out["headline"] = HEADLINE[lang]["none"]
        out["cost_rows"] = []
    out["cost_error"] = (COST_ERRORS[lang].get(report["cost_error"], COST_ERRORS[lang]["_default"])
                         if report.get("cost_error") else None)

    src = inputs.get("sources", {})
    out["sources"] = {k: UI[lang]["source_" + v] for k, v in src.items()}

    out["verdict"] = report["verdict"]
    out["verdict_label"] = VERDICT[lang][report["verdict"]]
    out["based_on_text"] = UI[lang]["based_on_text"]

    fees = []
    for f in report["fees"]:
        if f["counted"]:
            gst_note = (UI[lang]["gst_included_mark"] if f["gst_included"]
                        else UI[lang]["gst_assumed_mark"] if f["gst_assumed"] else "")
            fees.append({"name": CATEGORY[lang].get(f["key"], f["key"]), "amount": fmt_inr(f["amount"]),
                         "gst": fmt_inr(f["gst"]), "gst_note": gst_note, "total": fmt_inr(f["total"]),
                         "in_quoted_rate": UI[lang]["no"], "in_apr": UI[lang]["yes"],
                         "clause": f["clause"]})
        else:
            fees.append({"name": CATEGORY[lang].get(f["key"], f["key"]),
                         "amount": fmt_pct(f["percent"]) if f["percent"] is not None else UI[lang]["not_stated"],
                         "gst": "—", "gst_note": "", "total": UI[lang]["not_stated"],
                         "in_quoted_rate": UI[lang]["no"], "in_apr": UI[lang]["no"], "clause": f["clause"]})
    out["fees"] = fees
    out["contingent"] = [{"name": CATEGORY[lang][c["key"]], "clause": c["clause"]} for c in report["contingent"]]

    flags = []
    for fl in report["flags"]:
        title, detail, ask = FLAGS[lang][fl["code"]]
        p = dict(fl["params"])
        values = {}
        for k, v in p.items():
            if k in ("quoted", "apr", "stated", "computed", "monthly", "annual", "gst", "apr_wo"):
                values[k] = fmt_pct(v)
            elif k in ("fees", "net", "principal"):
                values[k] = fmt_inr(v)
            elif k in ("emi", "expected"):
                values[k] = _emi_fmt(v)
            elif k == "diff":
                values[k] = f"{v:.2f}"
            elif k == "rate_type":
                values[k] = RATE_TYPE[lang].get(v, v)
            elif k == "fee":
                values[k] = CATEGORY[lang].get(v, v)
            else:
                values[k] = v
        if fl["code"] == "insurance_addon":
            values["amount_part"] = (INSURANCE_AMOUNT_PART[lang].format(amount=fmt_inr(p["amount"]))
                                     if p.get("amount") else "")
        flags.append({"code": fl["code"], "severity": fl["severity"],
                      "title": title.format(**values), "detail": detail.format(**values),
                      "ask": ask})
    out["flags"] = flags

    out["missing"] = [{"key": r["key"], "label": REQUIRED[lang][r["key"]][0], "ask": REQUIRED[lang][r["key"]][1]}
                      for r in report["required"] if not r["found"]]
    out["found"] = [{"key": r["key"], "label": REQUIRED[lang][r["key"]][0], "clause": r["clause"]}
                    for r in report["required"] if r["found"]]
    out["clauses"] = [{"text": c["text"], "category": CATEGORY[lang].get(c["category"], c["category"]),
                       "score": f"{c['score']:.2f}", "nearest": c["nearest"]} for c in report["clauses"]]
    out["scope_note"] = UI[lang]["scope_note"]
    out["disclaimer"] = UI[lang]["disclaimer"]
    out["share_text"] = share_text(out, lang)
    return out


def share_text(rendered: dict, lang: str) -> str:
    lines = [f"ASLIRATE — {rendered['verdict_label']} ({UI[lang]['based_on_text']})", rendered["headline"]]
    for f in rendered["flags"]:
        if f["severity"] != "info":
            lines.append(f"• {f['title']}")
    if rendered["missing"]:
        lines.append(f"{UI[lang]['missing_title']}: {len(rendered['missing'])}")
    lines.append(UI[lang]["disclaimer"])
    return "\n".join(lines)


def render_all(report: dict) -> dict:
    return {lang: render(report, lang) for lang in LANGS}
