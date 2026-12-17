# ASLIRATE — the real cost of a loan offer

**BharatGen Embeddathon 2026.** Paste a loan offer in English, Hindi or Marathi (or
Hinglish), enter the amount, tenure and EMI or the quoted rate, and ASLIRATE shows:

- the **real yearly cost (APR)** next to the rate the lender quoted, worked out the way
  RBI's Key Facts Statement (KFS) rules describe;
- every **fee** found in the text, with GST;
- the **KFS items not found** in the text provided, and what to ask the lender;
- **warning flags** (for example a flat or monthly rate shown as if it were yearly, or fees
  outside the rate);
- the **loan type** (app/personal loan, shopping "No Cost EMI", gold loan, home loan), with
  checks for that type;
- whether a named app or lender is **in RBI's directory of digital lending apps**;
- a **repayment schedule**, a side-by-side **comparison of two offers** (possibly in
  different languages), and a **Chrome extension** that does the same on a web page after
  you click.

Everything on screen is **pre-written text plus numbers**. The app never generates
text. Its wording is "resembles", "not found in the text provided" and "based only on
this text". It does not give legal or financial advice.

The only AI model is **BharatGen Param 2 Embedding**. It is used for one job:
recognising what each sentence of the offer is about, in any of the three languages.
Everything else is arithmetic and fixed rules.

## Pipeline

```
offer text ──► normalise (Unicode NFC, Devanagari digits, ₹) ──► split into clauses
                                                                    │
           ┌──────────────── Param 2 Embedding (POST /v1/embeddings) ┤
           ▼                                                        │
  nearest example phrase per clause            regex: amounts, %, tenure, rate type, GST
  (cosine; max per category; threshold         (deterministic)
   else "unclear")                                                  │
           │   loan-type descriptions (same vectors, max cosine)    │
           │   known-pattern phrases  (same vectors, max cosine)    │
           ▼                                                        ▼
  categories ─────────────► checks.py: fees, KFS checklist, flags, type rules ◄── calc.py:
                                    │                                              EMI, IRR → APR,
                                    ▼                                              schedule
              language-neutral report ──► messages.py: pre-written en / hi / mr text
```

The lender check (`lender.py`) is string similarity (rapidfuzz) against RBI's CSV.
It does not use the model.

## EVERY MODEL CALL

There is exactly one function that calls a model: `Embedder._post()` in
`truerate/embedder.py`. It sends `POST {TRUERATE_API_BASE}/v1/embeddings` with
`{"model": TRUERATE_MODEL, "input": <string or list of strings>}` and reads
`data[i].embedding`.

The code never calls rerank, score, chat or completion endpoints, or any other model.
Text is normalised to NFC first. Every vector is cached on disk under
`cache/embeddings/`, keyed by `sha256(model + text)`, so the same text is never sent twice.

| # | Where | What is embedded | When |
|---|---|---|---|
| 1 | `classify.ClauseClassifier.index` | the 361 example phrases in `truerate/phrases.py` (15 categories × en/hi/mr/mix) | once at start-up (`app.py` warm-up), then from the cache |
| 2 | `classify.ClauseClassifier.classify` | each clause of the user's offer (at most 200) | every check |
| 3 | `loan_types.LoanTypeDetector.index` | the 48 loan-type descriptions | once at start-up |
| 4 | `loan_types.LoanTypeDetector.detect` | the first 2,000 characters of the offer, plus each clause (clauses come from the cache after #2) | every check |
| 5 | `traps.TrapDetector.index` | the 140 known-pattern phrases, plus the phrases of #1 (from the cache) | once at start-up |
| 6 | `traps.TrapDetector.match` | each clause (from the cache after #2) | every check |
| 7 | `compare.compare` (`/api/compare`) | #2, #4 and #6 for each of the two offers | every comparison |
| 7b | `page.rank_sections` (`/api/page`, the extension's "Check this page" and its prompt) | the clauses of up to 8 visible text blocks from the page the user chose to check; each block's score is the number of loan topics Param 2 finds (clauses ≥ 0.70) plus the offer facts fixed rules find (EMI amount, tenure, rate, fee), with Param 2's mean similarity breaking ties; the best block, with the page's product price put in front when it states none, then goes through #2, #4 and #6 | each page check |
| 8 | `check_api.py` | 4 fixed test sentences: one request as a string, one as a list, then the cached path | when you run it |
| 9 | `eval/run_eval.py` | #1, #3 and #5, plus every text in `eval/*.csv` and the string "dimension check" | when you run it |

**No model calls:**
- the browser extension, which only sends the visible text you chose to your own server's `/api/check`;
- the lender check;
- all arithmetic;
- all wording.

If the API cannot be reached, the app shows a clear error (HTTP 503 with a message in all
three languages). It never falls back to another model. `app.py` refuses to start
without a key.

## What is deterministic (no model)

- **APR** (`calc.py`): the IRR of the cash flows on the **net disbursed amount** (principal
  minus upfront fees including GST). The monthly IRR × 12 is found by bisection. The KFS
  circular's Annex B illustration is reproduced: ₹20,000, 24 months, 15% reducing, ₹400
  fees → EMI ₹969.73, APR 17.07%. Annex C's schedule is also reproduced.
- **Flat and monthly rates** are converted to a reducing-balance figure; a monthly rate is × 12.
- **Gold loans without an EMI** use a single bullet repayment.
- **Extraction** (`extract.py`):
  - amounts in ₹ / Rs / रु, lakh / crore / हजार;
  - percentages with per-month or per-year;
  - tenure in months, years, days or instalments;
  - flat or reducing, and whether GST is included;
  - Devanagari digits.
- **Checks** (`checks.py`, `loan_types.py`):
  - the KFS checklist;
  - flags: flat rate, monthly rate, fees outside the rate, APR or EMI mismatch, GST assumed, insurance add-on, missing amounts;
  - per-type rules: No Cost EMI costing more than the cash price, discount withdrawn for EMI buyers, gold part-payment and default terms, home-loan reset terms.
- **Quoted rate fallback**: if no clause was filed as a rate, a percentage next to an interest
  word (interest / ROI / ब्याज / व्याज / byaaj) in a clause without fee or penalty words is used.
- **Loan-type gate**: gold, home and shopping types need their anchor words in the text
  (gold/सोना/तारण…, home loan/घर/गृह…, price/No Cost EMI/credit card/कीमत…); the model then
  ranks the eligible types. Personal/app loan is always eligible.
- **Known patterns** "flat rate shown as yearly" and "0% interest with fees" are also
  confirmed from the numbers.
- **Lender check**: rapidfuzz `ratio` / `token_sort_ratio` on names with and without generic
  words ("loan", "app", "finance", "limited"…). Thresholds: 90 for "found", 60 for a near name.
- **Comparison**: aligns clauses by category; the cheaper offer is the lower APR (all fees
  included). Charges mentioned in only one offer are listed.
- **Wording**: every sentence on screen is a fixed string in `messages.py` (en/hi/mr).

## Results

See [EVALUATION.md](EVALUATION.md). It is written only by `python eval/run_eval.py`
against the real API, and the script refuses to run with the test stub. The labelled
sets in `eval/` were written by the team and are small (150 clauses with 45 each in
English, Hindi and Marathi plus 15 Hinglish; 32 loan-type texts; 61 pattern/ordinary
clauses). No figure has been edited by hand.

## Limits

- It reads **only the text given**. "Not found in the text provided" does not mean the item is
  missing from the loan papers.
- Results are based only on the text provided. The app does not decide whether an offer is
  acceptable, legal, or a good price.
- The classifier is nearest-example matching on a **small, hand-written phrase bank**. Unusual
  wording can be called "unclear" or mis-filed. Thresholds are tuned on a small set.
- Hindi and Marathi phrases and screen text still need **native-speaker review**.
- Numbers come from regex. Unusual formats (for example "fifty thousand" in words) are missed;
  the form fields override the text.
- The APR assumes equal monthly instalments, or a single bullet payment for gold loans, with
  upfront fees. Variable rates, moratoria, step-up EMIs, and daily-interest products are not
  modelled.
- The lender check depends on the date of RBI's file. A match on name similarity does not prove
  the app you are using is genuine.
- **Extension**: it cannot read text in images, canvas, iframes from other sites, or PDFs. It
  does nothing on login, account or payment pages. See [extension/README.md](extension/README.md).
- It is not legal or financial advice.

## RBI references

Confirmed against rbi.org.in (searched December 2026). **Paragraph numbers marked "confirm"
still need checking against the PDF before quoting.**

- **Key Facts Statement for Loans & Advances**: RBI/2024-25/18,
  DOR.STR.REC.13/13.03.00/2024-25, 15 April 2024 —
  [PDF](https://rbidocs.rbi.org.in/rdocs/notification/PDFs/CIRCULARKFS1504242AE2500BAF494C2A82442B0B642705C1.PDF).
  - The KFS must include an APR computation sheet and the amortisation schedule.
  - APR includes all charges levied by the lender. It is computed on the net disbursed amount
    using the IRR approach and the reducing-balance method.
  - Annex B gives the illustration of APR computation for retail and MSME loans; Annex C the
    repayment schedule. (Paragraph numbers: confirm.)
  - These provisions were later carried into RBI's consolidated Master Directions, for example
    the NBFC directions. Check the version in force.
- **Reserve Bank of India (Digital Lending) Directions, 2025**, 8 May 2025 —
  [page](https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12848).
  - **Cooling-off period:** the borrower can exit by paying the principal and the proportionate
    APR without penalty. The period is set by the lender's Board and is **not less than one day**
    (para 10 of the original notification: confirm).
  - These Directions replaced the 2 September 2022 Guidelines on Digital Lending
    (RBI/2022-23/111), which set 3 days for loans of 7 days or more.
  - The app's checklist asks whether a cooling-off clause is present. It does not test the
    number of days.
- **Directory of digital lending apps**: RBI's public list of apps linked to regulated
  entities. RBI notes that it only helps verify such a link and does not endorse the apps; the
  app shows this note with every lender result. (Exact paragraph in the 2025 Directions: confirm.)
- **Advisories behind the known patterns**, listed in `truerate/traps.py`:
  - RBI press release of 23 December 2020 on unauthorised digital lending apps;
  - RBI "BE(A)WARE" booklet;
  - the penal-charges circular of 18 August 2023.

  Each still needs exact references confirmed.

## Summary view and all details

Results open in a short summary:
- the real yearly cost next to the quoted rate;
- the verdict;
- up to three things to check, with what to ask the lender;
- the lender check, if a name was entered;
- partner offers.

**View all details** shows everything else: the cost tiles, the instalment chart, the KFS
checklist, all flags and patterns, fees and matched sentences. The choice is remembered.
Compare mode works the same way.

## Other lenders' published rates

`data/market_offers.json` lists published terms from lenders, researched by the team
(December 2026) from the lenders' own pages or, where noted, comparison sites.

- **Which rate and fee:** each entry uses the lender's **lowest published rate** together
  with its **highest published fee**. Every entry has its source link and the date it was
  checked.
- **How offers are chosen:** for the same amount, tenure and loan type as the checked offer,
  each lender's APR is worked out with the same `calc.compute_cost`. Only lower ones are
  shown, cheapest first, at most three.
- **What the page tells the user:** these are published starting rates, not offers to them;
  the rate they get depends on their credit profile; and AsliRate earns nothing from the
  links. There are no referral fields.
- **Keeping it current:** rates change, so re-check the file regularly. Lenders whose
  published figures conflicted too much were left out (for example some gold-loan NBFCs),
  as were card EMI schemes whose fees vary by product.

## Shareable verdict card

After a check, two buttons sit under the verdict:
- **Copy verdict** copies a short text: verdict, headline, loan type, flags, patterns, the
  number of missing items and the disclaimer.
- **Save as image** downloads a PNG drawn in the browser on a canvas, from the same
  pre-written text, in the language shown.

When the server uses the test stub, the image carries a red "TEST MODE — NOT REAL RESULTS" bar.

## Scalability

- **Search is brute force today.** The phrase bank is small (361 + 140 + 48 vectors), so a
  matrix product (`NearestPhraseIndex.similarities`) takes well under a millisecond and needs
  no index.
- **FAISS for a large phrase bank.** If the bank grows to tens of thousands of examples (more
  languages, user-contributed clauses), swap that one method for a FAISS index:
  - `IndexFlatIP` on L2-normalised vectors gives exact cosine;
  - `IndexHNSWFlat` or `IndexIVFFlat` give sub-linear search.

  The rest of the code does not change. This is described, **not implemented**.
- **The API is the bottleneck.** The real cost is embedding calls. They are batched (list
  input, or parallel single requests), retried with backoff, and cached on disk by content
  hash, so repeated phrases and offers cost nothing. The cache can move to a shared store
  (for example Redis or object storage) for several servers.
- **The app is stateless.** It keeps no user data, so it can run behind any WSGI server
  (for example `gunicorn -w 4 "app:create_app(...)"`) and scale horizontally.

## Run it

Requires Python 3.11+.

```
pip install -r requirements.txt
copy .env.example .env        # then put your key in .env (never commit it)
python check_api.py           # checks the key, input format, vector size, cross-language similarity
python eval/run_eval.py       # writes EVALUATION.md and eval/results.json from real API calls
python app.py                 # http://127.0.0.1:5000
```

**Thresholds** (in `.env`, tuned from the sweeps in EVALUATION.md):
- `TRUERATE_CLASSIFY_THRESHOLD` (clauses, default 0.50);
- `TRUERATE_TYPE_THRESHOLD` (loan type, default 0.45);
- `TRUERATE_TRAP_THRESHOLD` (known patterns, default 0.80, the best F1 in the first real run).

Raise a threshold to get fewer wrong matches and more "unclear"; lower it for the opposite.
Re-run `eval/run_eval.py` after changing one. The clause and type defaults are starting guesses; the trap default comes from the sweep.

**Lender check**: put RBI's directory at `data/rbi_dla_directory.csv`. You can optionally add
`data/rbi_dla_directory.meta.json`:

```
{"as_of": "YYYY-MM-DD", "source_url": "..."}
```

**Home page and checker**: `/` is the home page; the checker is at `/app`. On a laptop
screen the checker fits without scrolling, and **View all details** opens a side sheet.

**Extension** (Chrome, developer mode; not yet in the Chrome Web Store):
1. Start the server (`python app.py`).
2. In Chrome, open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked**
   and choose the `extension/` folder.
3. On a product or loan page (for example a phone on a shopping site), first open the EMI
   details on the page (for example "EMI options" or "View all plans").
4. Click the AsliRate icon in the toolbar, then **Check this page**. The popup first checks
   that the server is running and says so if it is not. The result opens on the page.
   On shopping sites the product price under the title is sent too, because the EMI
   plans ("₹20,535/m, 3 months") do not repeat it.
5. Alternatives: click **Check** on the prompt that appears by itself, or select text,
   right-click and choose **Check with AsliRate**.
6. After you reload the extension, tabs that were already open work too: the popup adds
   the script to the tab you clicked on (`activeTab` + `scripting`).

More in [extension/README.md](extension/README.md).

**Tests**: `pytest` runs offline with a hash-based **test stub** embedder (`tests/`). Stub
results are always marked (a "Test data, not Param 2" tag in the checker, a note in the
extension panel, a "TEST MODE" bar on saved images) and are never reported as results. Use
`python tests/run_dev_server.py` to preview the UI without a key.

## Project layout

```
app.py               Flask app: /api/check, /api/compare, /api/lender, /api/ui
check_api.py         API connectivity and format check
truerate/            embedder, extract, phrases, classify, calc, checks, loan_types,
                     traps, lender, compare, messages
static/              web page (plain HTML/CSS/JS)
extension/           Chrome MV3 extension
data/                examples; RBI directory CSV goes here
eval/                labelled sets, keyword baseline, run_eval.py
tests/               pytest suite, test stub embedder, dev server, extension test pages
```

## Credits

- **BharatGen** — Param 2 Embedding, the only model used.
- **Reserve Bank of India** — KFS circular and its APR illustration; the Digital Lending
  Directions; the directory of digital lending apps.
- Open-source libraries: Flask, NumPy, Requests, RapidFuzz, pytest.
- Phrase banks, labelled sets and pre-written text: written by the team for this project
  (drafted with an AI coding assistant during development; not part of the product).
  Native-speaker review pending.
