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
        "title": "AsliRate",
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
        "title": "AsliRate",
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
        "title": "AsliRate",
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
            show_type = cost.get("rate_type") and cost.get("payment_model") != "bullet"
            q = f"{fmt_pct(quoted)} {rt}" if show_type else fmt_pct(quoted)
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
        out["cost_rows"] = [{"key": k, "label": UI[lang][k], "value": v} for k, v in out["cost_rows"]]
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
            elif k in ("fees", "net", "principal", "total", "cash", "extra"):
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
    lt = report.get("loan_type") or {"used": "personal_app", "source": "default"}
    type_name = LOAN_TYPE[lang][lt["used"]]
    out["loan_type"] = {
        "used": lt["used"], "source": lt["source"], "name": type_name,
        "line": (UI[lang]["type_unclear"] if lt["source"] == "unclear"
                 else UI[lang]["type_" + lt["source"]].format(type=type_name)),
        "checklist_title": UI[lang]["checklist_for"].format(type=type_name),
    }
    out["traps"] = []
    for h in report.get("traps", []):
        tname, detail, ask = TRAPS[lang][h["code"]]
        out["traps"].append({"code": h["code"], "title": TRAP_TITLE[lang].format(name=tname),
                             "detail": detail, "ask": ask,
                             "evidence": UI[lang]["trap_from_numbers"] if h["source"] == "calc" else h["clause"]})
    out["scope_note"] = UI[lang]["scope_note"]
    out["disclaimer"] = UI[lang]["disclaimer"]
    out["share_text"] = share_text(out, lang)
    return out


def share_text(rendered: dict, lang: str) -> str:
    lines = [f"ASLIRATE — {rendered['verdict_label']} ({UI[lang]['based_on_text']})", rendered["headline"],
             rendered["loan_type"]["name"]]
    for f in rendered["flags"]:
        if f["severity"] != "info":
            lines.append(f"• {f['title']}")
    for t in rendered["traps"]:
        lines.append(f"• {t['title']}")
    if rendered["missing"]:
        lines.append(f"{UI[lang]['missing_title']}: {len(rendered['missing'])}")
    lines.append(UI[lang]["disclaimer"])
    return "\n".join(lines)


def render_all(report: dict) -> dict:
    return {lang: render(report, lang) for lang in LANGS}


# ===================================================================== Phase 2
LOAN_TYPE = {
    "en": {"personal_app": "Personal / app loan", "shopping_emi": "Electronics / shopping EMI",
           "gold_loan": "Gold loan", "home_loan": "Home loan"},
    "hi": {"personal_app": "पर्सनल / ऐप लोन", "shopping_emi": "इलेक्ट्रॉनिक्स / शॉपिंग ईएमआई",
           "gold_loan": "गोल्ड लोन", "home_loan": "होम लोन"},
    "mr": {"personal_app": "वैयक्तिक / ॲप कर्ज", "shopping_emi": "इलेक्ट्रॉनिक्स / खरेदी ईएमआय",
           "gold_loan": "सोने तारण कर्ज", "home_loan": "गृहकर्ज"},
}

UI["en"].update({
    "loan_type_label": "Loan type",
    "loan_type_auto": "Detect from the text",
    "cash_price_label": "Cash price if paid in full (₹, shopping EMI)",
    "type_detected": "Loan type read from the text: {type}",
    "type_user": "Loan type chosen by you: {type}",
    "type_page_price": "Loan type: {type} (the page shows a product price)",
    "type_default": "Loan type: {type}",
    "type_unclear": "The loan type is unclear from this text, so the personal loan checklist is used. Choose the type above to see its own checklist.",
    "checklist_for": "Checklist for: {type}",
    "traps_title": "Resembles known patterns",
    "no_traps": "This text does not resemble any of the known patterns checked.",
    "trap_from_numbers": "shown by the numbers",
    "trap_match": "closest example",
})
UI["hi"].update({
    "loan_type_label": "लोन का प्रकार",
    "loan_type_auto": "टेक्स्ट से पहचानें",
    "cash_price_label": "पूरा भुगतान करने पर नकद कीमत (₹, शॉपिंग ईएमआई)",
    "type_detected": "टेक्स्ट से पहचाना गया लोन प्रकार: {type}",
    "type_page_price": "लोन प्रकार: {type} (पेज पर प्रोडक्ट की कीमत दिखती है)",
    "type_user": "आपके द्वारा चुना गया लोन प्रकार: {type}",
    "type_default": "लोन का प्रकार: {type}",
    "type_unclear": "इस टेक्स्ट से लोन का प्रकार साफ़ नहीं है, इसलिए पर्सनल लोन की सूची इस्तेमाल हुई है। उसकी अपनी सूची देखने के लिए ऊपर प्रकार चुनें।",
    "checklist_for": "इसकी जाँच सूची: {type}",
    "traps_title": "जाने-पहचाने पैटर्न से मिलता-जुलता",
    "no_traps": "यह टेक्स्ट जाँचे गए किसी भी जाने-पहचाने पैटर्न से मेल नहीं खाता।",
    "trap_from_numbers": "संख्याओं से दिखा",
    "trap_match": "सबसे नज़दीकी उदाहरण",
})
UI["mr"].update({
    "loan_type_label": "कर्जाचा प्रकार",
    "loan_type_auto": "मजकुरातून ओळखा",
    "cash_price_label": "पूर्ण रक्कम भरल्यास रोख किंमत (₹, खरेदी ईएमआय)",
    "type_detected": "मजकुरातून ओळखलेला कर्ज प्रकार: {type}",
    "type_page_price": "कर्ज प्रकार: {type} (पेजवर उत्पादनाची किंमत दिसते)",
    "type_user": "तुम्ही निवडलेला कर्ज प्रकार: {type}",
    "type_default": "कर्जाचा प्रकार: {type}",
    "type_unclear": "या मजकुरातून कर्जाचा प्रकार स्पष्ट नाही, म्हणून वैयक्तिक कर्जाची यादी वापरली आहे. त्याची स्वतःची यादी पाहण्यासाठी वर प्रकार निवडा.",
    "checklist_for": "यासाठी तपासणी यादी: {type}",
    "traps_title": "ओळखीच्या पॅटर्नशी साम्य",
    "no_traps": "हा मजकूर तपासलेल्या कोणत्याही ओळखीच्या पॅटर्नशी जुळत नाही.",
    "trap_from_numbers": "आकड्यांवरून दिसले",
    "trap_match": "सर्वात जवळचे उदाहरण",
})
for _lang, _types in LOAN_TYPE.items():
    for _t, _name in _types.items():
        UI[_lang]["loan_type_" + _t] = _name

REQUIRED["en"].update({
    "cash_price": ("Cash price of the product", "What is the price if I pay in full today, with any discount?"),
    "part_payment": ("Part-payment rules", "Can I repay part of the loan early, and will interest reduce?"),
    "default_auction": ("What happens on default (notice, auction of gold)", "What notice do I get before the gold is auctioned, and how is any surplus returned?"),
    "reset_terms": ("Floating-rate reset details (benchmark, spread, reset dates)", "Which benchmark is the rate linked to, what is the spread, and how often is it reset?"),
})
REQUIRED["hi"].update({
    "cash_price": ("उत्पाद की नकद कीमत", "आज पूरा भुगतान करने पर, छूट सहित, कीमत कितनी है?"),
    "part_payment": ("आंशिक भुगतान के नियम", "क्या मैं लोन का कुछ हिस्सा पहले चुका सकता/सकती हूँ, और क्या ब्याज घटेगा?"),
    "default_auction": ("चूक होने पर क्या होगा (सूचना, सोने की नीलामी)", "सोने की नीलामी से पहले कितनी सूचना मिलेगी, और बची हुई राशि कैसे लौटाई जाएगी?"),
    "reset_terms": ("फ्लोटिंग दर बदलने का विवरण (बेंचमार्क, स्प्रेड, तारीखें)", "दर किस बेंचमार्क से जुड़ी है, स्प्रेड कितना है, और यह कितनी बार बदलती है?"),
})
REQUIRED["mr"].update({
    "cash_price": ("उत्पादनाची रोख किंमत", "आज पूर्ण रक्कम भरल्यास, सवलतीसह, किंमत किती आहे?"),
    "part_payment": ("अंशतः परतफेडीचे नियम", "मी कर्जाचा काही भाग आधी फेडू शकतो/शकते का, आणि व्याज कमी होईल का?"),
    "default_auction": ("कसूर झाल्यास काय होईल (सूचना, सोन्याचा लिलाव)", "सोन्याच्या लिलावापूर्वी किती सूचना मिळेल, आणि उरलेली रक्कम कशी परत मिळेल?"),
    "reset_terms": ("बदलत्या दराचा तपशील (बेंचमार्क, स्प्रेड, तारखा)", "दर कोणत्या बेंचमार्कशी जोडलेला आहे, स्प्रेड किती आहे, आणि तो किती वेळा बदलतो?"),
})

FLAGS["en"].update({
    "no_cost_emi_costs_more": ("\"No cost EMI\" costs more than the cash price",
                               "You pay {total} in total (EMIs plus upfront fees) against a cash price of {cash}: {extra} more.",
                               "Why is the total higher than the cash price if the EMI is \"no cost\"? Is a discount withdrawn for EMI buyers?"),
    "pays_more_than_cash": ("The EMIs add up to more than the cash price",
                            "You pay {total} in total (EMIs plus upfront fees) against a cash price of {cash}: {extra} more.",
                            "What is the interest rate and APR on this EMI plan?"),
    "discount_withdrawn": ("A discount may be lost by choosing EMI",
                           "The text suggests a discount applies only to full payment. Losing it is a cost of the EMI.",
                           "Is the same discount given if I pay by EMI?"),
    "card_emi_outside_kfs": ("Card EMIs are outside the KFS rules",
                             "Credit card EMIs are credit card receivables, which are outside RBI's Key Facts Statement rules, so a KFS may not be given.",
                             "What is the interest, processing fee and GST on this card EMI, in total?"),
    "gold_bullet": ("Calculated as one payment at the end",
                    "No EMI was given, so the real cost assumes the whole amount and interest are paid at the end of the term.",
                    "Is interest paid monthly or all at the end?"),
    "gold_part_payment_missing": ("Part-payment details not found",
                                  "The text does not say whether you can repay part of the gold loan early.",
                                  "Can I make part-payments, and will interest reduce on them?"),
    "gold_default_missing": ("What happens on default is not found",
                             "The text does not say what happens if you cannot repay: notice period, auction of the gold and return of any surplus.",
                             "What notice is given before auction, and how is any surplus returned?"),
    "home_floating_no_reset": ("Floating rate without reset details",
                               "The rate is floating, but the text does not say which benchmark it follows, the spread, or how often it is reset.",
                               "Which benchmark is the rate linked to, what is the spread, and how often is it reset?"),
    "home_prepayment_check": ("Check this: prepayment or foreclosure charges",
                              "The text mentions prepayment or foreclosure charges. RBI has issued directions on such charges for floating-rate loans to individuals; check with the lender whether they apply to this loan.",
                              "Do prepayment or foreclosure charges apply to this loan, given RBI's directions on floating-rate loans to individuals?"),
})
FLAGS["hi"].update({
    "no_cost_emi_costs_more": ("\"नो कॉस्ट ईएमआई\" नकद कीमत से महँगी है",
                               "आप कुल {total} चुकाते हैं (ईएमआई और अग्रिम शुल्क), जबकि नकद कीमत {cash} है: {extra} ज़्यादा।",
                               "अगर ईएमआई \"नो कॉस्ट\" है तो कुल राशि नकद कीमत से ज़्यादा क्यों है? क्या ईएमआई लेने वालों की छूट हटा दी जाती है?"),
    "pays_more_than_cash": ("ईएमआई का जोड़ नकद कीमत से ज़्यादा है",
                            "आप कुल {total} चुकाते हैं (ईएमआई और अग्रिम शुल्क), जबकि नकद कीमत {cash} है: {extra} ज़्यादा।",
                            "इस ईएमआई योजना पर ब्याज दर और APR कितना है?"),
    "discount_withdrawn": ("ईएमआई चुनने पर छूट छूट सकती है",
                           "टेक्स्ट से लगता है कि छूट केवल पूरे भुगतान पर है। उसे खोना भी ईएमआई की एक लागत है।",
                           "क्या ईएमआई से भुगतान करने पर भी वही छूट मिलेगी?"),
    "card_emi_outside_kfs": ("कार्ड ईएमआई KFS नियमों से बाहर है",
                             "क्रेडिट कार्ड ईएमआई क्रेडिट कार्ड बकाया है, जो आरबीआई के मुख्य तथ्य विवरण नियमों से बाहर है, इसलिए KFS शायद न मिले।",
                             "इस कार्ड ईएमआई पर कुल ब्याज, प्रोसेसिंग शुल्क और जीएसटी कितना है?"),
    "gold_bullet": ("अंत में एक बार भुगतान मानकर गणना",
                    "कोई ईएमआई नहीं दी गई, इसलिए असली लागत यह मानकर निकाली गई है कि पूरी राशि और ब्याज अवधि के अंत में चुकाए जाएँगे।",
                    "ब्याज हर महीने देना है या अंत में एक साथ?"),
    "gold_part_payment_missing": ("आंशिक भुगतान का विवरण नहीं मिला",
                                  "टेक्स्ट में नहीं लिखा कि क्या आप गोल्ड लोन का कुछ हिस्सा पहले चुका सकते हैं।",
                                  "क्या मैं आंशिक भुगतान कर सकता/सकती हूँ, और क्या उस पर ब्याज घटेगा?"),
    "gold_default_missing": ("चूक होने पर क्या होगा, यह नहीं मिला",
                             "टेक्स्ट में नहीं लिखा कि न चुका पाने पर क्या होगा: सूचना अवधि, सोने की नीलामी और बची राशि की वापसी।",
                             "नीलामी से पहले कितनी सूचना मिलेगी, और बची राशि कैसे लौटाई जाएगी?"),
    "home_floating_no_reset": ("फ्लोटिंग दर, पर बदलने का विवरण नहीं",
                               "दर फ्लोटिंग है, पर टेक्स्ट में नहीं लिखा कि यह किस बेंचमार्क से जुड़ी है, स्प्रेड कितना है, या कितनी बार बदलती है।",
                               "दर किस बेंचमार्क से जुड़ी है, स्प्रेड कितना है, और यह कितनी बार बदलती है?"),
    "home_prepayment_check": ("जाँचें: पूर्व-भुगतान या फोरक्लोज़र शुल्क",
                              "टेक्स्ट में पूर्व-भुगतान या फोरक्लोज़र शुल्क का ज़िक्र है। आरबीआई ने व्यक्तियों के फ्लोटिंग दर वाले लोन पर ऐसे शुल्क के बारे में निर्देश जारी किए हैं; ऋणदाता से पूछें कि क्या वे इस लोन पर लागू होते हैं।",
                              "व्यक्तियों के फ्लोटिंग दर वाले लोन पर आरबीआई के निर्देशों को देखते हुए, क्या इस लोन पर पूर्व-भुगतान या फोरक्लोज़र शुल्क लगेगा?"),
})
FLAGS["mr"].update({
    "no_cost_emi_costs_more": ("\"नो कॉस्ट ईएमआय\" रोख किमतीपेक्षा महाग आहे",
                               "तुम्ही एकूण {total} भरता (ईएमआय आणि आगाऊ शुल्क), तर रोख किंमत {cash} आहे: {extra} जास्त.",
                               "ईएमआय \"नो कॉस्ट\" असेल तर एकूण रक्कम रोख किमतीपेक्षा जास्त का आहे? ईएमआय घेणाऱ्यांची सवलत काढली जाते का?"),
    "pays_more_than_cash": ("ईएमआयची बेरीज रोख किमतीपेक्षा जास्त आहे",
                            "तुम्ही एकूण {total} भरता (ईएमआय आणि आगाऊ शुल्क), तर रोख किंमत {cash} आहे: {extra} जास्त.",
                            "या ईएमआय योजनेवर व्याजदर आणि APR किती आहे?"),
    "discount_withdrawn": ("ईएमआय निवडल्यास सवलत जाऊ शकते",
                           "मजकुरावरून सवलत फक्त पूर्ण रक्कम भरल्यास दिसते. ती गमावणे हाही ईएमआयचा खर्च आहे.",
                           "ईएमआयने भरल्यासही तीच सवलत मिळेल का?"),
    "card_emi_outside_kfs": ("कार्ड ईएमआय KFS नियमांच्या बाहेर आहे",
                             "क्रेडिट कार्ड ईएमआय ही क्रेडिट कार्ड थकबाकी आहे, जी आरबीआयच्या मुख्य तथ्य विवरण नियमांच्या बाहेर आहे, त्यामुळे KFS कदाचित मिळणार नाही.",
                             "या कार्ड ईएमआयवर एकूण व्याज, प्रक्रिया शुल्क आणि जीएसटी किती आहे?"),
    "gold_bullet": ("शेवटी एकदाच भरणा धरून गणना",
                    "ईएमआय दिलेला नाही, त्यामुळे खरा खर्च संपूर्ण रक्कम आणि व्याज मुदतीच्या शेवटी भरले जाईल असे धरून मोजला आहे.",
                    "व्याज दरमहा भरायचे की शेवटी एकदम?"),
    "gold_part_payment_missing": ("अंशतः परतफेडीचा तपशील आढळला नाही",
                                  "सोने कर्जाचा काही भाग आधी फेडता येतो का हे मजकुरात सांगितलेले नाही.",
                                  "मी अंशतः परतफेड करू शकतो/शकते का, आणि त्यावर व्याज कमी होईल का?"),
    "gold_default_missing": ("कसूर झाल्यास काय होईल हे आढळले नाही",
                             "परतफेड करता न आल्यास काय होईल हे मजकुरात नाही: सूचना कालावधी, सोन्याचा लिलाव आणि उरलेल्या रकमेची परतफेड.",
                             "लिलावापूर्वी किती सूचना मिळेल, आणि उरलेली रक्कम कशी परत मिळेल?"),
    "home_floating_no_reset": ("बदलता दर, पण बदलाचा तपशील नाही",
                               "दर बदलता आहे, पण तो कोणत्या बेंचमार्कशी जोडलेला आहे, स्प्रेड किती आहे किंवा तो किती वेळा बदलतो हे मजकुरात नाही.",
                               "दर कोणत्या बेंचमार्कशी जोडलेला आहे, स्प्रेड किती आहे, आणि तो किती वेळा बदलतो?"),
    "home_prepayment_check": ("तपासा: पूर्वफेड किंवा फोरक्लोजर शुल्क",
                              "मजकुरात पूर्वफेड किंवा फोरक्लोजर शुल्काचा उल्लेख आहे. व्यक्तींच्या बदलत्या दराच्या कर्जांवरील अशा शुल्कांबाबत आरबीआयने निर्देश दिले आहेत; ते या कर्जाला लागू होतात का हे कर्जदात्याला विचारा.",
                              "व्यक्तींच्या बदलत्या दराच्या कर्जांवरील आरबीआयचे निर्देश लक्षात घेता, या कर्जावर पूर्वफेड किंवा फोरक्लोजर शुल्क लागेल का?"),
})

# Trap patterns: (name, detail, question). Title is "Resembles a known pattern: {name}".
TRAP_TITLE = {"en": "Resembles a known pattern: {name}",
              "hi": "एक जाने-पहचाने पैटर्न से मिलता-जुलता: {name}",
              "mr": "एका ओळखीच्या पॅटर्नशी साम्य: {name}"}
TRAPS = {
    "en": {
        "advance_fee": ("a fee asked for before the loan is paid out",
                        "Asking for money before the loan reaches you is a pattern that public advisories warn about. Based only on this text.",
                        "Why must I pay before receiving the loan, and to which account? Is this fee in the Key Facts Statement?"),
        "zero_interest": ("\"0% interest\" with the cost moved into fees",
                          "Offers that say 0% interest but charge fees still cost more than zero per year once the fees are counted.",
                          "What is the APR including all fees?"),
        "flat_as_yearly": ("a flat or monthly rate shown as if it were the yearly rate",
                           "The rate shown looks lower than the real yearly cost (APR) calculated above.",
                           "What is the APR on a reducing-balance basis, including all fees?"),
        "bundled_insurance": ("insurance added without being asked for",
                              "The text resembles offers that add insurance automatically. Insurance should be your choice.",
                              "Can I take the loan without this insurance?"),
        "personal_account_payment": ("payment to a personal account or UPI ID",
                                     "Public advisories warn against paying an individual's account or UPI ID; repayments normally go to the regulated lender's own account.",
                                     "Is this account in the lender's own name? Can I pay through the lender's official app or website?"),
        "urgency_pressure": ("pressure or threats to act fast",
                             "Short deadlines, threats, or warnings that your contacts will be called resemble patterns in public advisories.",
                             "Can I take time to read the Key Facts Statement before agreeing?"),
        "broad_data_access": ("a demand for broad access to your phone data",
                              "Asking for contacts, photos, SMS or call logs resembles patterns that public advisories warn about.",
                              "Which phone permissions are needed, and why? Can I refuse access to contacts and the gallery?"),
    },
    "hi": {
        "advance_fee": ("लोन मिलने से पहले माँगा गया शुल्क",
                        "लोन आपके पास पहुँचने से पहले पैसे माँगना ऐसा पैटर्न है जिसके बारे में सार्वजनिक चेतावनियाँ दी गई हैं। केवल इसी टेक्स्ट के आधार पर।",
                        "लोन मिलने से पहले मुझे भुगतान क्यों करना है, और किस खाते में? क्या यह शुल्क मुख्य तथ्य विवरण में है?"),
        "zero_interest": ("\"0% ब्याज\" पर लागत शुल्क में डाली गई",
                          "जो ऑफ़र 0% ब्याज कहते हैं पर शुल्क लेते हैं, शुल्क गिनने पर उनकी सालाना लागत शून्य से ज़्यादा होती है।",
                          "सभी शुल्क मिलाकर APR कितना है?"),
        "flat_as_yearly": ("फ्लैट या मासिक दर को सालाना दर की तरह दिखाना",
                           "दिखाई गई दर ऊपर निकाली गई असली सालाना लागत (APR) से कम दिखती है।",
                           "सभी शुल्क मिलाकर, घटते शेष आधार पर APR कितना है?"),
        "bundled_insurance": ("बिना माँगे जोड़ा गया बीमा",
                              "यह टेक्स्ट उन ऑफ़र जैसा है जो अपने आप बीमा जोड़ देते हैं। बीमा लेना आपकी मर्ज़ी होनी चाहिए।",
                              "क्या मैं यह बीमा लिए बिना लोन ले सकता/सकती हूँ?"),
        "personal_account_payment": ("निजी खाते या यूपीआई आईडी पर भुगतान",
                                     "सार्वजनिक चेतावनियाँ किसी व्यक्ति के खाते या यूपीआई आईडी पर भुगतान करने से सावधान करती हैं; चुकौती आम तौर पर विनियमित ऋणदाता के अपने खाते में जाती है।",
                                     "क्या यह खाता ऋणदाता के अपने नाम पर है? क्या मैं ऋणदाता के आधिकारिक ऐप या वेबसाइट से भुगतान कर सकता/सकती हूँ?"),
        "urgency_pressure": ("जल्दी करने का दबाव या धमकी",
                             "कम समय-सीमा, धमकियाँ, या संपर्कों को कॉल करने की चेतावनी सार्वजनिक चेतावनियों में बताए पैटर्न जैसी हैं।",
                             "क्या मैं सहमति देने से पहले मुख्य तथ्य विवरण पढ़ने के लिए समय ले सकता/सकती हूँ?"),
        "broad_data_access": ("फ़ोन के डेटा तक व्यापक पहुँच की माँग",
                              "संपर्क, फ़ोटो, एसएमएस या कॉल लॉग माँगना उन पैटर्न जैसा है जिनके बारे में सार्वजनिक चेतावनियाँ दी गई हैं।",
                              "कौन-सी फ़ोन अनुमतियाँ चाहिए, और क्यों? क्या मैं संपर्क और गैलरी की अनुमति मना कर सकता/सकती हूँ?"),
    },
    "mr": {
        "advance_fee": ("कर्ज मिळण्यापूर्वी मागितलेले शुल्क",
                        "कर्ज तुमच्यापर्यंत पोहोचण्यापूर्वी पैसे मागणे हा असा पॅटर्न आहे ज्याबद्दल सार्वजनिक इशारे दिले आहेत. फक्त या मजकुराच्या आधारे.",
                        "कर्ज मिळण्यापूर्वी मला पैसे का भरायचे, आणि कोणत्या खात्यात? हे शुल्क मुख्य तथ्य विवरणात आहे का?"),
        "zero_interest": ("\"0% व्याज\" पण खर्च शुल्कात टाकलेला",
                          "जे ऑफर 0% व्याज म्हणतात पण शुल्क घेतात, त्यांचा वार्षिक खर्च शुल्क धरल्यावर शून्यापेक्षा जास्त असतो.",
                          "सर्व शुल्कांसह APR किती आहे?"),
        "flat_as_yearly": ("फ्लॅट किंवा मासिक दर वार्षिक दर असल्यासारखा दाखवणे",
                           "दाखवलेला दर वर मोजलेल्या खऱ्या वार्षिक खर्चापेक्षा (APR) कमी दिसतो.",
                           "सर्व शुल्कांसह, घटत्या शिलकीवर APR किती आहे?"),
        "bundled_insurance": ("न मागता जोडलेला विमा",
                              "हा मजकूर आपोआप विमा जोडणाऱ्या ऑफरसारखा आहे. विमा घेणे तुमच्या मर्जीवर असावे.",
                              "हा विमा न घेता मी कर्ज घेऊ शकतो/शकते का?"),
        "personal_account_payment": ("वैयक्तिक खात्यात किंवा यूपीआय आयडीवर भरणा",
                                     "सार्वजनिक इशारे एखाद्या व्यक्तीच्या खात्यात किंवा यूपीआय आयडीवर पैसे भरण्याबाबत सावध करतात; परतफेड सहसा नियमित कर्जदात्याच्या स्वतःच्या खात्यात जाते.",
                                     "हे खाते कर्जदात्याच्या स्वतःच्या नावावर आहे का? मी कर्जदात्याच्या अधिकृत ॲप किंवा संकेतस्थळावरून भरू शकतो/शकते का?"),
        "urgency_pressure": ("घाई करण्याचा दबाव किंवा धमकी",
                             "कमी मुदत, धमक्या, किंवा संपर्कांना फोन करण्याचा इशारा हे सार्वजनिक इशाऱ्यांतील पॅटर्नसारखे आहे.",
                             "संमती देण्यापूर्वी मुख्य तथ्य विवरण वाचण्यासाठी मी वेळ घेऊ शकतो/शकते का?"),
        "broad_data_access": ("फोनमधील डेटाचा व्यापक प्रवेश मागणे",
                              "संपर्क, फोटो, एसएमएस किंवा कॉल लॉग मागणे हे सार्वजनिक इशाऱ्यांतील पॅटर्नसारखे आहे.",
                              "कोणत्या फोन परवानग्या लागतात, आणि का? मी संपर्क आणि गॅलरीची परवानगी नाकारू शकतो/शकते का?"),
    },
}


# ===================================================================== Phase 3
UI["en"].update({
    "lender_label": "App or lender name (optional)",
    "lender_title": "Lender check (RBI directory)",
    "lender_found": "Found in RBI's directory of digital lending apps, linked to {entity}.",
    "lender_not_found": "Not found in RBI's directory of digital lending apps as of {date}.",
    "lender_closest": "Closest names in the directory:",
    "lender_no_directory": "RBI's directory file has not been added to this tool yet, so the name could not be checked.",
    "lender_note": "RBI says this list only helps verify whether an app is linked to a regulated entity; it does not endorse the apps.",
    "lender_not_found_note": "\"Not found\" can also mean a different spelling or a recently added app. Check the name on the RBI website.",
    "lender_file_date": "date of the downloaded file",
    "lender_ask": "Which RBI-regulated bank or NBFC is the lender, and is this app listed under it?",
    "lender_linked_to": "linked to",
    "mode_check": "Check one offer",
    "mode_compare": "Compare two offers",
    "offer_a": "Offer A",
    "offer_b": "Offer B",
    "compare_button": "Compare the real cost",
    "compare_example": "Example: English offer vs Hindi offer",
    "compare_title": "Side by side",
    "cmp_cheaper": "{x} is cheaper once all fees are counted: {apr_x} a year against {apr_y}.",
    "cmp_same": "Both offers cost about the same per year once fees are counted ({apr}).",
    "cmp_unknown": "The real cost of one or both offers could not be calculated.",
    "cmp_terms_differ": "The loan amounts or terms differ, so compare the yearly cost (APR) first; the rupee totals also depend on the amount and the term.",
    "cmp_flags": "Warning flags",
    "cmp_missing": "KFS items not found",
    "cmp_traps": "Known patterns resembled",
    "cmp_type": "Loan type",
    "cmp_only_in": "Charges mentioned only in {x}",
    "cmp_none": "None",
    "cmp_aligned_title": "Clauses matched by topic",
    "cmp_topic": "Topic",
    "cmp_not_mentioned": "not mentioned",
})
UI["hi"].update({
    "lender_label": "ऐप या ऋणदाता का नाम (वैकल्पिक)",
    "lender_title": "ऋणदाता की जाँच (आरबीआई सूची)",
    "lender_found": "आरबीआई की डिजिटल लेंडिंग ऐप सूची में मिला, {entity} से जुड़ा हुआ।",
    "lender_not_found": "{date} तक की आरबीआई की डिजिटल लेंडिंग ऐप सूची में नहीं मिला।",
    "lender_closest": "सूची में सबसे मिलते-जुलते नाम:",
    "lender_no_directory": "आरबीआई की सूची की फ़ाइल अभी इस टूल में नहीं जोड़ी गई है, इसलिए नाम जाँचा नहीं जा सका।",
    "lender_note": "आरबीआई के अनुसार यह सूची केवल यह जाँचने में मदद करती है कि कोई ऐप किसी विनियमित संस्था से जुड़ा है या नहीं; यह ऐप का समर्थन नहीं करती।",
    "lender_not_found_note": "\"नहीं मिला\" का मतलब अलग वर्तनी या हाल में जुड़ा ऐप भी हो सकता है। आरबीआई की वेबसाइट पर नाम जाँचें।",
    "lender_file_date": "डाउनलोड की गई फ़ाइल की तारीख",
    "lender_ask": "ऋणदाता कौन-सा आरबीआई-विनियमित बैंक या एनबीएफसी है, और क्या यह ऐप उसके नाम पर सूचीबद्ध है?",
    "lender_linked_to": "से जुड़ा",
    "mode_check": "एक ऑफ़र जाँचें",
    "mode_compare": "दो ऑफ़र की तुलना करें",
    "offer_a": "ऑफ़र A",
    "offer_b": "ऑफ़र B",
    "compare_button": "असली लागत की तुलना करें",
    "compare_example": "उदाहरण: अंग्रेज़ी ऑफ़र बनाम हिन्दी ऑफ़र",
    "compare_title": "आमने-सामने",
    "cmp_cheaper": "सभी शुल्क गिनने पर {x} सस्ता है: सालाना {apr_x}, जबकि दूसरा {apr_y}।",
    "cmp_same": "शुल्क गिनने पर दोनों ऑफ़र की सालाना लागत लगभग बराबर है ({apr})।",
    "cmp_unknown": "एक या दोनों ऑफ़र की असली लागत की गणना नहीं हो सकी।",
    "cmp_terms_differ": "लोन राशि या अवधि अलग है, इसलिए पहले सालाना लागत (APR) की तुलना करें; रुपये में कुल राशि राशि और अवधि पर भी निर्भर करती है।",
    "cmp_flags": "चेतावनी संकेत",
    "cmp_missing": "KFS की बातें जो नहीं मिलीं",
    "cmp_traps": "जाने-पहचाने पैटर्न से समानता",
    "cmp_type": "लोन का प्रकार",
    "cmp_only_in": "केवल {x} में बताए गए शुल्क",
    "cmp_none": "कोई नहीं",
    "cmp_aligned_title": "विषय के अनुसार मिलाए गए वाक्य",
    "cmp_topic": "विषय",
    "cmp_not_mentioned": "ज़िक्र नहीं",
})
UI["mr"].update({
    "lender_label": "ॲप किंवा कर्जदात्याचे नाव (ऐच्छिक)",
    "lender_title": "कर्जदात्याची तपासणी (आरबीआय यादी)",
    "lender_found": "आरबीआयच्या डिजिटल कर्ज ॲप यादीत आढळले, {entity} शी जोडलेले.",
    "lender_not_found": "{date} पर्यंतच्या आरबीआयच्या डिजिटल कर्ज ॲप यादीत आढळले नाही.",
    "lender_closest": "यादीतील सर्वात जवळची नावे:",
    "lender_no_directory": "आरबीआयच्या यादीची फाइल अजून या साधनात जोडलेली नाही, त्यामुळे नाव तपासता आले नाही.",
    "lender_note": "आरबीआयनुसार ही यादी फक्त एखादे ॲप नियमित संस्थेशी जोडलेले आहे का हे तपासण्यास मदत करते; ती ॲप्सना मान्यता देत नाही.",
    "lender_not_found_note": "\"आढळले नाही\" याचा अर्थ वेगळे स्पेलिंग किंवा नुकतेच जोडलेले ॲप असाही असू शकतो. आरबीआयच्या संकेतस्थळावर नाव तपासा.",
    "lender_file_date": "डाउनलोड केलेल्या फाइलची तारीख",
    "lender_ask": "कर्जदाता कोणती आरबीआय-नियमित बँक किंवा एनबीएफसी आहे, आणि हे ॲप तिच्या नावाखाली नोंदवलेले आहे का?",
    "lender_linked_to": "शी जोडलेले",
    "mode_check": "एक ऑफर तपासा",
    "mode_compare": "दोन ऑफरची तुलना करा",
    "offer_a": "ऑफर A",
    "offer_b": "ऑफर B",
    "compare_button": "खऱ्या खर्चाची तुलना करा",
    "compare_example": "उदाहरण: इंग्रजी ऑफर विरुद्ध हिंदी ऑफर",
    "compare_title": "समोरासमोर",
    "cmp_cheaper": "सर्व शुल्क धरल्यावर {x} स्वस्त आहे: वार्षिक {apr_x}, तर दुसरी {apr_y}.",
    "cmp_same": "शुल्क धरल्यावर दोन्ही ऑफरचा वार्षिक खर्च जवळपास सारखा आहे ({apr}).",
    "cmp_unknown": "एका किंवा दोन्ही ऑफरचा खरा खर्च मोजता आला नाही.",
    "cmp_terms_differ": "कर्ज रक्कम किंवा कालावधी वेगळा आहे, म्हणून आधी वार्षिक खर्चाची (APR) तुलना करा; रुपयांतील एकूण रक्कम रक्कम आणि कालावधीवरही अवलंबून असते.",
    "cmp_flags": "इशारे",
    "cmp_missing": "न आढळलेल्या KFS बाबी",
    "cmp_traps": "ओळखीच्या पॅटर्नशी साम्य",
    "cmp_type": "कर्जाचा प्रकार",
    "cmp_only_in": "फक्त {x} मध्ये सांगितलेले शुल्क",
    "cmp_none": "काहीही नाही",
    "cmp_aligned_title": "विषयानुसार जुळवलेली वाक्ये",
    "cmp_topic": "विषय",
    "cmp_not_mentioned": "उल्लेख नाही",
})


def render_lender(result: Optional[dict], lang: str) -> Optional[dict]:
    if not result or result["status"] == "no_name":
        return None
    u = UI[lang]
    if result["status"] == "no_directory":
        return {"status": "no_directory", "line": u["lender_no_directory"], "note": u["lender_note"],
                "closest": [], "ask": u["lender_ask"]}
    date = result["as_of"] + ("" if result["date_source"] == "meta" else f" ({u['lender_file_date']})")
    closest = [f"{m['app']} — {u['lender_linked_to']} {m['entity']}" for m in result["matches"]]
    if result["status"] == "found":
        line = u["lender_found"].format(entity=result["matches"][0]["entity"])
        notes = [u["lender_note"]]
    else:
        line = u["lender_not_found"].format(date=date)
        notes = [u["lender_note"], u["lender_not_found_note"]]
    return {"status": result["status"], "line": line, "note": " ".join(notes),
            "closest_label": u["lender_closest"] if closest else "", "closest": closest,
            "ask": u["lender_ask"], "as_of": date}


def render_compare(result: dict, lang: str) -> dict:
    u = UI[lang]
    a, b = render(result["a"], lang), render(result["b"], lang)
    ca, cb = result["a"]["cost"], result["b"]["cost"]
    names = {"a": u["offer_a"], "b": u["offer_b"]}
    if result["cheaper"] in ("a", "b"):
        x = result["cheaper"]
        y = "b" if x == "a" else "a"
        apr = {"a": ca["apr_pct"], "b": cb["apr_pct"]}
        summary = u["cmp_cheaper"].format(x=names[x], apr_x=fmt_pct(apr[x]), apr_y=fmt_pct(apr[y]))
    elif result["cheaper"] == "same":
        summary = u["cmp_same"].format(apr=fmt_pct(ca["apr_pct"]))
    else:
        summary = u["cmp_unknown"]

    def cost_val(c, key, kind):
        if not c:
            return "—"
        v = c.get(key)
        if v is None:
            return u["not_stated"]
        return fmt_pct(v) if kind == "pct" else _emi_fmt(v) if kind == "emi" else fmt_inr(v)

    rows = [
        (u["cmp_type"], a["loan_type"]["name"], b["loan_type"]["name"]),
        (u["quoted"], cost_val(ca, "quoted_rate_pct", "pct"), cost_val(cb, "quoted_rate_pct", "pct")),
        (u["apr_with_gst"], cost_val(ca, "apr_pct", "pct"), cost_val(cb, "apr_pct", "pct")),
        (u["apr_without_gst"], cost_val(ca, "apr_without_gst_pct", "pct"), cost_val(cb, "apr_without_gst_pct", "pct")),
        (u["emi"], cost_val(ca, "emi", "emi"), cost_val(cb, "emi", "emi")),
        (u["upfront_fees"], cost_val(ca, "upfront_fees_total", "inr"), cost_val(cb, "upfront_fees_total", "inr")),
        (u["net_disbursed"], cost_val(ca, "net_disbursed", "inr"), cost_val(cb, "net_disbursed", "inr")),
        (u["total_repayable"], cost_val(ca, "total_repayable", "inr"), cost_val(cb, "total_repayable", "inr")),
        (u["total_cost"], cost_val(ca, "total_cost", "inr"), cost_val(cb, "total_cost", "inr")),
        (u["cmp_flags"], str(len(a["flags"])), str(len(b["flags"]))),
        (u["cmp_traps"], str(len(a["traps"])), str(len(b["traps"]))),
        (u["cmp_missing"], str(len(a["missing"])), str(len(b["missing"]))),
    ]
    cat = CATEGORY[lang]
    return {
        "summary": summary,
        "cheaper": result["cheaper"],
        "terms_note": u["cmp_terms_differ"] if (ca and cb and not result["same_terms"]) else "",
        "headers": [u["offer_a"], u["offer_b"]],
        "rows": [{"label": r[0], "a": r[1], "b": r[2]} for r in rows],
        "only_a_label": u["cmp_only_in"].format(x=u["offer_a"]),
        "only_b_label": u["cmp_only_in"].format(x=u["offer_b"]),
        "only_a": [cat[c] for c in result["only_in_a"]] or [u["cmp_none"]],
        "only_b": [cat[c] for c in result["only_in_b"]] or [u["cmp_none"]],
        "aligned": [{"topic": cat.get(r["category"], r["category"]),
                     "a": " / ".join(r["a"]) or u["cmp_not_mentioned"],
                     "b": " / ".join(r["b"]) or u["cmp_not_mentioned"]} for r in result["aligned"]],
        "a": a, "b": b,
        "based_on_text": u["based_on_text"],
    }


# ---------------------------------------------------------------- Phase 5: image card
UI["en"]["error_rate_limited"] = "Too many checks from this address in the last minute. Please wait a minute and try again."
UI["hi"]["error_rate_limited"] = "इस पते से पिछले एक मिनट में बहुत ज़्यादा जाँचें हुईं। कृपया एक मिनट रुककर फिर कोशिश करें।"
UI["mr"]["error_rate_limited"] = "या पत्त्यावरून मागील एका मिनिटात खूप तपासण्या झाल्या. कृपया एक मिनिट थांबून पुन्हा प्रयत्न करा."
UI["en"].update({
    "error_bad_url": "Please paste a full web address, for example https://www.flipkart.com/…",
    "error_fetch": "That page could not be read from here. Some shops (for example Amazon) do not allow automatic reading. Open the page in Chrome and use the AsliRate extension, or copy the EMI details and paste them above.",
    "url_label": "Or paste a link to a product or loan page",
    "url_button": "Check link",
    "page_hint_open_plans": "The page does not show the number of months for this EMI. Open the EMI plans on the page (for example \"EMI options\" or the arrow next to the EMI), then check again.",
    "url_placeholder": "https://www.flipkart.com/…",
    "url_loading": "Reading the page…",
    "url_read_from": "Read from {host}. The text that was checked is in the box above; you can edit it and check again.",
})
UI["hi"].update({
    "error_bad_url": "कृपया पूरा वेब पता चिपकाएँ, जैसे https://www.flipkart.com/…",
    "error_fetch": "यह पेज यहाँ से पढ़ा नहीं जा सका। कुछ दुकानें (जैसे Amazon) अपने आप पढ़ने की अनुमति नहीं देतीं। पेज को Chrome में खोलकर AsliRate एक्सटेंशन इस्तेमाल करें, या EMI की जानकारी कॉपी करके ऊपर चिपकाएँ।",
    "url_label": "या किसी प्रोडक्ट या लोन पेज का लिंक चिपकाएँ",
    "url_button": "लिंक जाँचें",
    "page_hint_open_plans": "पेज पर इस EMI के महीनों की संख्या नहीं दिखती। पेज पर EMI प्लान खोलें (जैसे \"EMI options\" या EMI के पास वाला तीर), फिर दोबारा जाँचें।",
    "url_placeholder": "https://www.flipkart.com/…",
    "url_loading": "पेज पढ़ा जा रहा है…",
    "url_read_from": "{host} से पढ़ा गया। जाँचा गया टेक्स्ट ऊपर के बॉक्स में है; आप उसे बदलकर फिर से जाँच सकते हैं।",
})
UI["mr"].update({
    "error_bad_url": "कृपया पूर्ण वेब पत्ता चिकटवा, उदा. https://www.flipkart.com/…",
    "error_fetch": "हे पेज इथून वाचता आले नाही. काही दुकाने (उदा. Amazon) आपोआप वाचू देत नाहीत. पेज Chrome मध्ये उघडून AsliRate एक्स्टेंशन वापरा, किंवा EMI ची माहिती कॉपी करून वर चिकटवा.",
    "url_label": "किंवा उत्पादन किंवा कर्जाच्या पेजची लिंक चिकटवा",
    "url_button": "लिंक तपासा",
    "page_hint_open_plans": "पेजवर या EMI चे महिने दिसत नाहीत. पेजवरील EMI प्लॅन उघडा (उदा. \"EMI options\" किंवा EMI शेजारील बाण), मग पुन्हा तपासा.",
    "url_placeholder": "https://www.flipkart.com/…",
    "url_loading": "पेज वाचत आहे…",
    "url_read_from": "{host} वरून वाचले. तपासलेला मजकूर वरच्या बॉक्समध्ये आहे; तो बदलून पुन्हा तपासू शकता.",
})
UI["en"]["test_pill"] = "Test data, not Param 2"
UI["hi"]["test_pill"] = "टेस्ट डेटा, Param 2 नहीं"
UI["mr"]["test_pill"] = "चाचणी डेटा, Param 2 नाही"
UI["en"].update({"save_image": "Save as image", "image_test_mode": "TEST MODE — NOT REAL RESULTS"})
UI["hi"].update({"save_image": "तस्वीर के रूप में सहेजें", "image_test_mode": "टेस्ट मोड — असली नतीजे नहीं"})
UI["mr"].update({"save_image": "चित्र म्हणून जतन करा", "image_test_mode": "टेस्ट मोड — खरे निकाल नाहीत"})

# ---------------------------------------------------------------- dashboard redesign
UI["en"].update({
    "chart_title": "Where each instalment goes",
    "chart_note": "Each bar is one month: the black part repays the loan, the orange part is interest.",
    "kfs_progress": "{found} of {total} Key Facts items found in this text",
    "empty_title": "Your results will appear here",
    "empty_body": "Paste an offer on the left, or try one of the examples. You will see the real yearly cost, every fee, and what the offer leaves out.",
    "all_figures": "All figures",
    "quoted_vs": "Quoted {quoted}",
    "theme_dark": "Switch to dark appearance", "theme_light": "Switch to light appearance",
    "cmp_apr_label": "Real yearly cost (APR)",
    "cmp_cheaper_badge": "Cheaper",
})
UI["hi"].update({
    "chart_title": "हर किस्त कहाँ जाती है",
    "chart_note": "हर पट्टी एक महीना है: काला हिस्सा लोन चुकाता है, नारंगी हिस्सा ब्याज है।",
    "kfs_progress": "इस टेक्स्ट में मुख्य तथ्य विवरण की {total} में से {found} बातें मिलीं",
    "empty_title": "आपके नतीजे यहाँ दिखेंगे",
    "empty_body": "बाईं ओर ऑफ़र चिपकाएँ या कोई उदाहरण चुनें। आपको असली सालाना लागत, हर शुल्क, और ऑफ़र में क्या छूटा है, दिखेगा।",
    "all_figures": "सभी आँकड़े",
    "quoted_vs": "बताई गई दर {quoted}",
    "theme_dark": "डार्क रूप में बदलें", "theme_light": "लाइट रूप में बदलें",
    "cmp_apr_label": "असली सालाना लागत (APR)",
    "cmp_cheaper_badge": "सस्ता",
})
UI["mr"].update({
    "chart_title": "प्रत्येक हप्ता कुठे जातो",
    "chart_note": "प्रत्येक पट्टी एक महिना आहे: काळा भाग कर्ज फेडतो, नारिंगी भाग व्याज आहे.",
    "kfs_progress": "या मजकुरात मुख्य तथ्य विवरणातील {total} पैकी {found} बाबी आढळल्या",
    "empty_title": "तुमचे निकाल येथे दिसतील",
    "empty_body": "डावीकडे ऑफर पेस्ट करा किंवा एखादे उदाहरण निवडा. तुम्हाला खरा वार्षिक खर्च, प्रत्येक शुल्क आणि ऑफरमध्ये काय राहिले ते दिसेल.",
    "all_figures": "सर्व आकडे",
    "quoted_vs": "सांगितलेला दर {quoted}",
    "theme_dark": "डार्क स्वरूपात बदला", "theme_light": "लाइट स्वरूपात बदला",
    "cmp_apr_label": "खरा वार्षिक खर्च (APR)",
    "cmp_cheaper_badge": "स्वस्त",
})

# ---------------------------------------------------------------- summary view + other lenders' rates
UI["en"].update({
    "view_more": "View all details", "view_less": "Show less",
    "top_issues_title": "What to check before you agree",
    "top_issues_none": "No warning signs were found in this text. Still read the Key Facts Statement before you sign.",
    "partners_title": "Lower published rates from other lenders",
    "partners_sub": "Same amount ({amount}) and tenure ({tenure} months), worked out the same way.",
    "partner_apr": "Real yearly cost from {apr}, against {user_apr} for this offer",
    "partner_saving": "Up to {saving} less in total cost",
    "partner_terms": "Rate from {rate} {rate_type} · fees up to {fees} incl. GST",
    "partner_button": "Lender's page",
    "partner_source_lender": "Figures from the lender's website",
    "partner_source_comparison": "Figures from a comparison site",
    "partner_disclosure": "These are the lowest rates these lenders publish, with their highest published fees, checked on {date}. They are not offers to you: the rate you get depends on your credit profile and the lender's checks. Read the lender's Key Facts Statement before you apply. AsliRate earns nothing from these links.",
})
UI["hi"].update({
    "view_more": "सारी जानकारी देखें", "view_less": "कम दिखाएँ",
    "top_issues_title": "हाँ कहने से पहले ये जाँचें",
    "top_issues_none": "इस टेक्स्ट में कोई चेतावनी संकेत नहीं मिला। फिर भी हस्ताक्षर से पहले मुख्य तथ्य विवरण पढ़ें।",
    "partners_title": "दूसरे ऋणदाताओं की कम प्रकाशित दरें",
    "partners_sub": "वही राशि ({amount}) और अवधि ({tenure} महीने), उसी तरह गणना की गई।",
    "partner_apr": "असली सालाना लागत {apr} से शुरू, जबकि इस ऑफ़र में {user_apr}",
    "partner_saving": "कुल लागत {saving} तक कम",
    "partner_terms": "दर {rate} {rate_type} से · शुल्क {fees} तक, जीएसटी सहित",
    "partner_button": "ऋणदाता का पेज",
    "partner_source_lender": "आँकड़े ऋणदाता की वेबसाइट से",
    "partner_source_comparison": "आँकड़े एक तुलना वेबसाइट से",
    "partner_disclosure": "ये इन ऋणदाताओं की सबसे कम प्रकाशित दरें हैं, उनके सबसे ऊँचे प्रकाशित शुल्क के साथ, {date} को जाँची गईं। ये आपके लिए ऑफ़र नहीं हैं: आपको मिलने वाली दर आपकी क्रेडिट प्रोफ़ाइल और ऋणदाता की जाँच पर निर्भर करती है। आवेदन से पहले ऋणदाता का मुख्य तथ्य विवरण पढ़ें। इन लिंक से AsliRate को कुछ नहीं मिलता।",
})
UI["mr"].update({
    "view_more": "सर्व तपशील पाहा", "view_less": "कमी दाखवा",
    "top_issues_title": "होकार देण्यापूर्वी हे तपासा",
    "top_issues_none": "या मजकुरात कोणतेही इशारे आढळले नाहीत. तरीही सही करण्यापूर्वी मुख्य तथ्य विवरण वाचा.",
    "partners_title": "इतर कर्जदात्यांचे कमी प्रकाशित दर",
    "partners_sub": "तीच रक्कम ({amount}) आणि मुदत ({tenure} महिने), त्याच पद्धतीने गणना.",
    "partner_apr": "खरा वार्षिक खर्च {apr} पासून, या ऑफरमध्ये {user_apr}",
    "partner_saving": "एकूण खर्च {saving} पर्यंत कमी",
    "partner_terms": "दर {rate} {rate_type} पासून · शुल्क {fees} पर्यंत, जीएसटीसह",
    "partner_button": "कर्जदात्याचे पान",
    "partner_source_lender": "आकडे कर्जदात्याच्या संकेतस्थळावरून",
    "partner_source_comparison": "आकडे तुलना संकेतस्थळावरून",
    "partner_disclosure": "हे या कर्जदात्यांचे सर्वात कमी प्रकाशित दर आहेत, त्यांच्या सर्वात जास्त प्रकाशित शुल्कासह, {date} रोजी तपासलेले. ही तुमच्यासाठी ऑफर नाही: तुम्हाला मिळणारा दर तुमच्या क्रेडिट प्रोफाइलवर आणि कर्जदात्याच्या तपासणीवर अवलंबून असतो. अर्ज करण्यापूर्वी कर्जदात्याचे मुख्य तथ्य विवरण वाचा. या लिंकमधून AsliRate ला काहीही मिळत नाही.",
})


def render_partners(result: Optional[dict], lang: str) -> Optional[dict]:
    """Pre-written lines for other lenders' lower published rates; None when nothing to show."""
    if not result or result.get("status") != "found":
        return None
    u = UI[lang]
    offers = []
    for o in result["offers"]:
        offers.append({
            "id": o["id"], "lender": o["lender"], "product": o.get("product") or "",
            "apr": fmt_pct(o["apr_pct"]),
            "apr_line": u["partner_apr"].format(apr=fmt_pct(o["apr_pct"]), user_apr=fmt_pct(result["user_apr_pct"])),
            "saving": (u["partner_saving"].format(saving=fmt_inr(o["saving"]))
                       if o.get("saving") is not None and o["saving"] > 0 else ""),
            "terms": u["partner_terms"].format(rate=fmt_pct(o["rate_pct"]), rate_type=RATE_TYPE[lang][o["rate_type"]],
                                               fees=fmt_inr(o["upfront_fees"])),
            "lender_line": o["regulated_entity"],
            "url": o["url"], "button": u["partner_button"],
            "source_url": o["source_url"],
            "source_label": u["partner_source_lender" if o["source"] == "lender" else "partner_source_comparison"],
        })
    oldest = min(o["as_of"] for o in result["offers"])
    return {"title": u["partners_title"],
            "sub": u["partners_sub"].format(amount=fmt_inr(result["principal"]), tenure=result["tenure_months"]),
            "offers": offers, "disclosure": u["partner_disclosure"].format(date=oldest)}

UI["en"]["error_no_offer"] = "No loan or EMI offer was found in the visible text of this page. Open the EMI details on the page, or select the offer text and right-click Check with TrueRate."
UI["hi"]["error_no_offer"] = "इस पेज के दिखने वाले टेक्स्ट में कोई लोन या ईएमआई ऑफ़र नहीं मिला। पेज पर ईएमआई विवरण खोलें, या ऑफ़र का टेक्स्ट चुनकर राइट-क्लिक में Check with TrueRate चुनें।"
UI["mr"]["error_no_offer"] = "या पानाच्या दिसणाऱ्या मजकुरात कोणतीही कर्ज किंवा ईएमआय ऑफर आढळली नाही. पानावर ईएमआय तपशील उघडा, किंवा ऑफरचा मजकूर निवडून राइट-क्लिकमध्ये Check with TrueRate निवडा."

# ---------------------------------------------------------------- home page
UI["en"].update({
    "home_nav_how": "How it works", "home_nav_features": "What it checks", "home_nav_ext": "Chrome extension",
    "home_cta": "Check an offer", "home_cta2": "See an example",
    "home_badge": "Built on BharatGen Param 2",
    "home_h1a": "Know what your loan", "home_h1b": "really costs.",
    "home_sub": "Paste any loan or EMI offer in English, हिन्दी or मराठी. AsliRate shows the real yearly cost with every fee counted, what the offer leaves out, and what to ask the lender.",
    "home_f1_t": "Read", "home_f1_d": "any offer, in three languages",
    "home_f2_t": "Calculate", "home_f2_d": "the real yearly cost",
    "home_f3_t": "Compare", "home_f3_d": "with other lenders' rates",
    "home_s1": "English · हिन्दी · मराठी", "home_s2": "RBI Key Facts Statement method",
    "home_s3": "Only model: BharatGen Param 2 Embedding", "home_s4": "No sign-up. Nothing stored.",
    "home_how_title": "How it works",
    "home_how1_t": "Paste the offer", "home_how1_d": "An SMS, an app screen, a shop's EMI box or a loan letter. Add the amount and EMI if you have them.",
    "home_how2_t": "AsliRate reads it", "home_how2_d": "Param 2 matches every sentence to what RBI's Key Facts Statement asks lenders to tell you, in any of the three languages.",
    "home_how3_t": "See the real cost", "home_how3_d": "The yearly cost with every fee, what is missing, what to ask the lender, and lower published rates from other lenders.",
    "home_feat_title": "What it checks",
    "home_feat1_t": "The real yearly cost", "home_feat1_d": "Worked out the way RBI's Key Facts Statement rules describe: every fee and GST counted, on the money you actually receive.",
    "home_feat2_t": "Flat rates and monthly rates", "home_feat2_d": "\"Only 1.5% a month\" or \"18% flat\" can cost twice the number shown. You see both.",
    "home_feat3_t": "What the offer leaves out", "home_feat3_d": "Penal charges, foreclosure, recovery agents, grievance officer, cooling-off: each one found or flagged.",
    "home_feat4_t": "Patterns to be careful of", "home_feat4_d": "Fees asked before the loan, repayment to a personal UPI ID, pressure to decide in minutes.",
    "home_feat5_t": "No Cost EMI, gold and home loans", "home_feat5_d": "Checks that fit the loan: cash price against EMI total, gold auction terms, floating-rate resets.",
    "home_feat6_t": "Two offers side by side", "home_feat6_d": "Even in different languages. See which one costs less once every fee is counted.",
    "home_ext_badge": "Coming soon",
    "home_ext_title": "AsliRate for Chrome",
    "home_ext_desc": "Check the EMI offer on the page you are on, from a shopping site or a lender's site, with one click. It reads only what you choose, only when you ask, and never on login or payment pages.",
    "home_ext_mock": "Check the real cost of this offer?",
    "home_footer": "AsliRate reads only the text you give it and does arithmetic. It is not legal or financial advice.",
})
UI["hi"].update({
    "home_nav_how": "यह कैसे काम करता है", "home_nav_features": "यह क्या जाँचता है", "home_nav_ext": "क्रोम एक्सटेंशन",
    "home_cta": "ऑफ़र जाँचें", "home_cta2": "उदाहरण देखें",
    "home_badge": "BharatGen Param 2 पर बना",
    "home_h1a": "जानिए आपका लोन", "home_h1b": "असल में कितना महँगा है।",
    "home_sub": "अंग्रेज़ी, हिन्दी या मराठी में कोई भी लोन या ईएमआई ऑफ़र चिपकाएँ। AsliRate हर शुल्क जोड़कर असली सालाना लागत, ऑफ़र में क्या छूटा है, और ऋणदाता से क्या पूछें, दिखाता है।",
    "home_f1_t": "पढ़ें", "home_f1_d": "कोई भी ऑफ़र, तीन भाषाओं में",
    "home_f2_t": "गणना करें", "home_f2_d": "असली सालाना लागत",
    "home_f3_t": "तुलना करें", "home_f3_d": "दूसरे ऋणदाताओं की दरों से",
    "home_s1": "English · हिन्दी · मराठी", "home_s2": "आरबीआई मुख्य तथ्य विवरण का तरीका",
    "home_s3": "एकमात्र मॉडल: BharatGen Param 2 Embedding", "home_s4": "कोई साइन-अप नहीं। कुछ भी सहेजा नहीं जाता।",
    "home_how_title": "यह कैसे काम करता है",
    "home_how1_t": "ऑफ़र चिपकाएँ", "home_how1_d": "SMS, ऐप स्क्रीन, दुकान का ईएमआई बॉक्स या लोन पत्र। राशि और ईएमआई हो तो वह भी भरें।",
    "home_how2_t": "AsliRate पढ़ता है", "home_how2_d": "Param 2 हर वाक्य को उन बातों से मिलाता है जो आरबीआई का मुख्य तथ्य विवरण ऋणदाता से बताने को कहता है, तीनों भाषाओं में।",
    "home_how3_t": "असली लागत देखें", "home_how3_d": "हर शुल्क सहित सालाना लागत, क्या छूटा है, ऋणदाता से क्या पूछें, और दूसरे ऋणदाताओं की कम प्रकाशित दरें।",
    "home_feat_title": "यह क्या जाँचता है",
    "home_feat1_t": "असली सालाना लागत", "home_feat1_d": "आरबीआई के मुख्य तथ्य विवरण नियमों के तरीके से: हर शुल्क और जीएसटी जोड़कर, उस पैसे पर जो आपको सच में मिलता है।",
    "home_feat2_t": "फ्लैट और मासिक दरें", "home_feat2_d": "\"सिर्फ 1.5% महीना\" या \"18% फ्लैट\" दिखाई गई संख्या से दोगुना पड़ सकता है। आप दोनों देखते हैं।",
    "home_feat3_t": "ऑफ़र में क्या छूटा है", "home_feat3_d": "दंड शुल्क, फोरक्लोज़र, वसूली एजेंट, शिकायत अधिकारी, कूलिंग-ऑफ: हर बात मिली या चिह्नित।",
    "home_feat4_t": "सावधानी वाले पैटर्न", "home_feat4_d": "लोन से पहले माँगा गया शुल्क, निजी यूपीआई आईडी पर भुगतान, कुछ मिनट में फ़ैसले का दबाव।",
    "home_feat5_t": "नो कॉस्ट ईएमआई, गोल्ड और होम लोन", "home_feat5_d": "लोन के हिसाब से जाँच: नकद कीमत बनाम ईएमआई का कुल, सोने की नीलामी की शर्तें, फ्लोटिंग दर का रीसेट।",
    "home_feat6_t": "दो ऑफ़र साथ-साथ", "home_feat6_d": "अलग-अलग भाषाओं में भी। देखें कि हर शुल्क गिनने पर कौन सा सस्ता है।",
    "home_ext_badge": "जल्द आ रहा है",
    "home_ext_title": "क्रोम के लिए AsliRate",
    "home_ext_desc": "आप जिस पेज पर हैं, किसी शॉपिंग साइट या ऋणदाता की साइट पर, वहाँ का ईएमआई ऑफ़र एक क्लिक में जाँचें। यह सिर्फ वही पढ़ता है जो आप चुनें, सिर्फ तब जब आप कहें, और लॉगिन या भुगतान पेज पर कभी नहीं।",
    "home_ext_mock": "इस ऑफ़र की असली लागत जाँचें?",
    "home_footer": "AsliRate केवल आपके दिए टेक्स्ट को पढ़ता है और गणना करता है। यह कानूनी या वित्तीय सलाह नहीं है।",
})
UI["mr"].update({
    "home_nav_how": "हे कसे काम करते", "home_nav_features": "हे काय तपासते", "home_nav_ext": "क्रोम एक्सटेंशन",
    "home_cta": "ऑफर तपासा", "home_cta2": "उदाहरण पाहा",
    "home_badge": "BharatGen Param 2 वर आधारित",
    "home_h1a": "जाणून घ्या तुमचे कर्ज", "home_h1b": "प्रत्यक्षात किती महाग आहे.",
    "home_sub": "इंग्रजी, हिंदी किंवा मराठीत कोणतीही कर्ज किंवा ईएमआय ऑफर पेस्ट करा. AsliRate प्रत्येक शुल्क धरून खरा वार्षिक खर्च, ऑफरमध्ये काय राहिले आणि कर्जदात्याला काय विचारायचे ते दाखवते.",
    "home_f1_t": "वाचा", "home_f1_d": "कोणतीही ऑफर, तीन भाषांत",
    "home_f2_t": "गणना करा", "home_f2_d": "खरा वार्षिक खर्च",
    "home_f3_t": "तुलना करा", "home_f3_d": "इतर कर्जदात्यांच्या दरांशी",
    "home_s1": "English · हिन्दी · मराठी", "home_s2": "आरबीआय मुख्य तथ्य विवरणाची पद्धत",
    "home_s3": "एकमेव मॉडेल: BharatGen Param 2 Embedding", "home_s4": "साइन-अप नाही. काहीही साठवले जात नाही.",
    "home_how_title": "हे कसे काम करते",
    "home_how1_t": "ऑफर पेस्ट करा", "home_how1_d": "SMS, अ‍ॅप स्क्रीन, दुकानाचा ईएमआय बॉक्स किंवा कर्ज पत्र. रक्कम आणि ईएमआय असल्यास तेही भरा.",
    "home_how2_t": "AsliRate वाचते", "home_how2_d": "Param 2 प्रत्येक वाक्य आरबीआयचे मुख्य तथ्य विवरण कर्जदात्याला सांगायला सांगते त्या बाबींशी जुळवते, तिन्ही भाषांत.",
    "home_how3_t": "खरा खर्च पाहा", "home_how3_d": "प्रत्येक शुल्कासह वार्षिक खर्च, काय राहिले, कर्जदात्याला काय विचारायचे, आणि इतर कर्जदात्यांचे कमी प्रकाशित दर.",
    "home_feat_title": "हे काय तपासते",
    "home_feat1_t": "खरा वार्षिक खर्च", "home_feat1_d": "आरबीआयच्या मुख्य तथ्य विवरण नियमांच्या पद्धतीने: प्रत्येक शुल्क आणि जीएसटी धरून, तुम्हाला प्रत्यक्षात मिळणाऱ्या रकमेवर.",
    "home_feat2_t": "फ्लॅट आणि मासिक दर", "home_feat2_d": "\"फक्त दरमहा 1.5%\" किंवा \"18% फ्लॅट\" दाखवलेल्या आकड्याच्या दुप्पट पडू शकते. तुम्ही दोन्ही पाहता.",
    "home_feat3_t": "ऑफरमध्ये काय राहिले", "home_feat3_d": "दंड शुल्क, फोरक्लोजर, वसुली प्रतिनिधी, तक्रार अधिकारी, कूलिंग-ऑफ: प्रत्येक बाब आढळली किंवा नोंदवली.",
    "home_feat4_t": "सावधगिरीचे पॅटर्न", "home_feat4_d": "कर्जापूर्वी मागितलेले शुल्क, वैयक्तिक यूपीआय आयडीवर भरणा, काही मिनिटांत निर्णयाचा दबाव.",
    "home_feat5_t": "नो कॉस्ट ईएमआय, सोने आणि गृहकर्ज", "home_feat5_d": "कर्जानुसार तपासणी: रोख किंमत विरुद्ध ईएमआयची एकूण रक्कम, सोन्याच्या लिलावाच्या अटी, फ्लोटिंग दराचा रीसेट.",
    "home_feat6_t": "दोन ऑफर शेजारी", "home_feat6_d": "वेगवेगळ्या भाषांतही. सर्व शुल्क धरल्यावर कोणती स्वस्त आहे ते पाहा.",
    "home_ext_badge": "लवकरच",
    "home_ext_title": "क्रोमसाठी AsliRate",
    "home_ext_desc": "तुम्ही ज्या पानावर आहात, शॉपिंग साइट किंवा कर्जदात्याची साइट, तेथील ईएमआय ऑफर एका क्लिकमध्ये तपासा. तुम्ही निवडलेलेच वाचते, तुम्ही सांगाल तेव्हाच, आणि लॉगिन किंवा पेमेंट पानांवर कधीच नाही.",
    "home_ext_mock": "या ऑफरचा खरा खर्च तपासायचा?",
    "home_footer": "AsliRate फक्त तुम्ही दिलेला मजकूर वाचते आणि गणित करते. हा कायदेशीर किंवा आर्थिक सल्ला नाही.",
})

UI["en"]["more_options"] = "More options: loan type, lender name, GST, cash price"
UI["hi"]["more_options"] = "और विकल्प: लोन का प्रकार, ऋणदाता का नाम, जीएसटी, नकद कीमत"
UI["mr"]["more_options"] = "अधिक पर्याय: कर्जाचा प्रकार, कर्जदात्याचे नाव, जीएसटी, रोख किंमत"

UI["en"]["source_emi"] = "worked out from the EMI"
UI["hi"]["source_emi"] = "ईएमआई से निकाला गया"
UI["mr"]["source_emi"] = "ईएमआयवरून काढलेले"
