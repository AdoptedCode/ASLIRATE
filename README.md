<p align="center">
  <img src="extra/logo.svg" width="96" alt="AsliRate logo">
</p>

<h1 align="center">AsliRate</h1>

<p align="center">
  <b>Know what your loan really costs.</b><br>
  Paste any loan or EMI offer in English, हिन्दी or मराठी and see the real yearly cost,<br>
  every fee, what the offer leaves out, and what to ask the lender.
</p>

<p align="center">
  <img alt="Model" src="https://img.shields.io/badge/AI%20model-BharatGen%20Param%202%20Embedding%20only-E5321B">
  <img alt="Languages" src="https://img.shields.io/badge/languages-English%20%C2%B7%20Hindi%20%C2%B7%20Marathi%20%C2%B7%20Hinglish-FF8A24">
  <img alt="Python" src="https://img.shields.io/badge/python-3.11-1d1d1f">
  <img alt="Tests" src="https://img.shields.io/badge/tests-326%20passing-2e7d32">
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#where-param-2-is-used-every-model-call">Every model call</a> ·
  <a href="#results">Results</a> ·
  <a href="#chrome-extension">Chrome extension</a> ·
  <a href="evaluation/EVALUATION.md">Evaluation</a>
</p>

<p align="center">
  <img src="extra/screenshots/checker.jpg" width="900" alt="AsliRate checker: an 18% flat offer is really 45.04% a year">
</p>

---

**BharatGen Embeddathon 2026 entry.** The only AI model in the product is
**BharatGen Param 2 Embedding**. Everything else is arithmetic and fixed rules.

## The problem

Indian borrowers see loan and EMI offers written to look cheap:

> *"QuickCash instant personal loan. ₹50,000. Interest rate: only 1.5% per month flat.
> Processing fee 3%, deducted upfront. Loan protection insurance ₹1,499."*

"1.5% per month flat" sounds like 18% a year. Counting the flat rate, the fee taken
before you get the money, and the insurance, the real yearly cost is **45.04%**.
RBI's Key Facts Statement (KFS) rules say lenders must show this figure, the **APR**,
but offers on apps, SMS, WhatsApp and shopping sites rarely do.

**Who it is for:** first-time borrowers, people taking an instant app loan, shoppers
choosing a "No Cost EMI" on a phone, families pledging gold, and anyone helping them:
friends, NGOs, bank correspondents and financial literacy volunteers. It works in the
languages the offers are actually written in.

## What it does

| | |
|---|---|
| **Real yearly cost (APR)** | Worked out the way RBI's KFS circular describes (IRR on the net amount you receive, all lender charges in), next to the rate the lender quoted. |
| **Every fee, with GST** | Processing, documentation and insurance fees found in the text, and whether the quoted rate leaves them out. |
| **What the offer leaves out** | The KFS items *not found in the text provided*, each with a question to ask the lender. |
| **Warning flags** | For example: a flat or monthly rate shown as if it were yearly, fees outside the rate, an EMI that doesn't match the rate, a "No Cost EMI" that costs more than the cash price. |
| **Known patterns** | Sentences that *resemble* patterns from RBI advisories (fees asked before the loan is paid out, access to contacts or photos). |
| **Loan type** | Personal/app loan, shopping EMI, gold loan or home loan, with checks for that type. |
| **Repayment chart** | Where each instalment goes: principal against interest, month by month. |
| **Other lenders' published rates** | Lower published rates from banks and NBFCs for the same amount and tenure, worked out the same way. No referral links. |
| **Compare two offers** | Side by side, even when one is in Hindi and the other in English. |
| **Check a link** | Paste a product or loan page link in the checker. The server reads the page (including collapsed EMI tables) and checks the offer on it. |
| **Chrome extension** | Checks the loan or EMI offer on the page you are reading (shopping and lender sites) after you click, including EMI plans hidden behind a dropdown. |

Everything on screen is **pre-written text plus numbers**: the app never generates
text. It says "resembles", "not found in the text provided" and "based only on this
text". It does not give legal or financial advice.

<p align="center">
  <img src="extra/screenshots/home.jpg" width="900" alt="AsliRate home page">
</p>

## Quick start

The public version runs on Cloudflare: see [Deploying publicly](#deploying-publicly-cloudflare).
To run your own copy, you need the Param 2 Embedding API key that BharatGen emailed to
your team.

```bash
git clone https://github.com/AdoptedCode/ASLIRATE.git
cd ASLIRATE
cp .env.example .env          # Windows: copy .env.example .env
# open .env and set TRUERATE_API_KEY=<your key>   (never commit .env)
```

### Option A: Docker Compose

```bash
docker compose up --build
```

Open **http://127.0.0.1:5000**. The first start embeds the example phrases with
Param 2. The vectors are kept in a Docker volume (`aslirate-cache`), so later starts
make no repeat calls. Stop it with `docker compose down`.

The container runs the app with gunicorn as a non-root user and has a health check
(`GET /api/health`). It **refuses to start without a key**.

### Option B: Python

Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/check_api.py       # optional: checks the key, input format and vector size
python src/app.py             # http://127.0.0.1:5000
```

- `/` is the home page and `/app` is the checker. Paste offer text, or paste a page link
  in **Or paste a link…** and click **Check link**.
- `/app?example=app_loan_en` opens a worked example.

### Chrome extension

The extension has no key and no model. It sends the text you choose to **your own**
AsliRate server, so start the server first (Option A or B).

1. Open `chrome://extensions` and turn on **Developer mode** (top right).
2. Click **Load unpacked** and choose the `src/extension/` folder.
3. Pin AsliRate from the puzzle-piece menu.
4. Open a product or loan page, for example a phone on a shopping site.
5. Click the AsliRate icon, then **Check this page**. The result opens on the page.

**Other ways to check:**
- Click **Check** on the small prompt that appears when a page shows EMI wording.
- Select any text, right-click and choose **Check with AsliRate**.

**If it says the server is not running:** start it (`docker compose up` or
`python src/app.py`) and click again. The extension looks for `http://127.0.0.1:5000`.
To use another address, open the extension's **Settings**.

After you update the extension, click **Reload** on its card in `chrome://extensions`.
Tabs that were already open work too.

More detail: [src/extension/README.md](src/extension/README.md).

## Where Param 2 is used (every model call)

Param 2 Embedding turns text into vectors that capture meaning across languages. A
Hindi sentence about a processing fee lands next to an English one. AsliRate uses
that for the one thing fixed rules can't do well: **recognising what each sentence of
an offer is about, in whatever language or mix it is written**.

**There is exactly one function that calls a model:** `Embedder._post()` in
[`src/truerate/embedder.py`](src/truerate/embedder.py).

- **Request:** `POST {TRUERATE_API_BASE}/v1/embeddings` with
  `{"model": TRUERATE_MODEL, "input": <string or list of strings>}`.
- **Response:** it reads `data[i].embedding`.
- **Never called:** rerank, score, chat or completion endpoints, or any other model.
- **Caching:** text is normalised to NFC first. Every vector is cached on disk, keyed by
  `sha256(model + text)`, so the same text is never sent twice.

| # | Where (`src/truerate/…`) | What is embedded | Why Param 2 | When |
|---|---|---|---|---|
| 1 | `classify.ClauseClassifier.index` | the 361 example phrases in `phrases.py` (15 topics × en/hi/mr/Hinglish) | the reference points each offer sentence is compared against | once at start-up, then from the cache |
| 2 | `classify.ClauseClassifier.classify` | each sentence of the offer (at most 200) | finds the nearest example phrase, so "प्रक्रिया शुल्क ₹999" and "processing fee ₹999" both land on *processing fee* | every check |
| 3 | `loan_types.LoanTypeDetector.index` | 48 loan-type descriptions | reference points for loan types | once at start-up |
| 4 | `loan_types.LoanTypeDetector.detect` | the first 2,000 characters of the offer, plus each sentence (cached after #2) | ranks app loan, shopping EMI, gold loan and home loan by meaning | every check |
| 5 | `traps.TrapDetector.index` | 140 known-pattern phrases from RBI advisories, plus #1 (cached) | reference points for known patterns | once at start-up |
| 6 | `traps.TrapDetector.match` | each sentence (cached after #2) | finds sentences that *resemble* a known pattern | every check |
| 7 | `compare.compare` (`/api/compare`) | #2, #4 and #6 for each of the two offers | lines up matching sentences across two offers, even in different languages | every comparison |
| 8 | `page.rank_sections` (`/api/page` from the extension, `/api/url` from "Check a link") | the sentences of up to 20 text blocks from the page you chose to check (shown and collapsed parts) | picks the block that reads like a loan offer (see below); that block then goes through #2, #4 and #6 | every page check |
| 9 | `src/check_api.py` | 4 fixed test sentences | checks the key, input format and vector size | when you run it |
| 10 | `evaluation/run_eval.py` | #1, #3 and #5, every text in `evaluation/*.csv`, and the string "dimension check" | produces the results below | when you run it |

**How #8 picks a block.** Each block scores:
- one point for each loan topic Param 2 finds in it (sentences scoring 0.70 or more);
- one point for each offer fact that fixed rules find (an EMI amount, a tenure, a rate,
  a fee).

Param 2's mean similarity breaks ties. On shopping pages, the product price (under the
title, or the page's structured product data) is put in front of the chosen block when
the block states none. If no cost can be worked out and the block allows it, the block
is checked once more as a shopping EMI (same vectors, from the cache). When the page
gives no number of months ("EMI starts at ₹7,317"), the result asks you to open the EMI
plans on the page and check again.

**Reading a link** (`truerate/webpage.py`, no model):
- It only fetches public `http`/`https` addresses on ports 80 and 443, never localhost
  or private networks. The address is checked again after every redirect.
- Limits: 6 MB and 20 seconds. The request names itself as AsliRate.
- Some shops (for example Amazon) refuse automatic reading. The app then says so and
  points to the extension or to pasting the text. It does not try to get around the
  refusal.

**No model calls in:**
- the browser extension;
- the Cloudflare Worker (it only forwards requests to the container);
- the lender check (string similarity);
- the arithmetic;
- the wording.

**If the API can't be reached,** the app shows a clear error in all three languages
(HTTP 503) and never falls back to another model.

## What is deterministic (no model)

- **APR** ([`calc.py`](src/truerate/calc.py)).
  - It is the IRR of the cash flows on the **net disbursed amount** (principal minus
    upfront fees with GST). The monthly IRR × 12 is found by bisection.
  - Flat and monthly rates are converted; gold loans without an EMI use one bullet
    repayment.
  - It reproduces the RBI KFS Annex B illustration: ₹20,000 for 24 months at 15%
    reducing with ₹400 fees gives an EMI of ₹969.73 and an APR of 17.07%.
- **Extraction** ([`extract.py`](src/truerate/extract.py)).
  - Amounts in ₹ / Rs / रु, lakh / crore / हजार, and Devanagari digits.
  - Percentages per month or per year, and flat or reducing.
  - Tenure, GST included or not, and shop shorthand ("₹20,535/m", "x 3m").
- **Checks** ([`checks.py`](src/truerate/checks.py), [`loan_types.py`](src/truerate/loan_types.py)).
  - The KFS checklist, the warning flags, and the per-type rules.
  - Guards found while testing with the real API. For example, a price line is never
    read as the EMI, and a fee that is half the loan or more is a total, not a fee.
- **Loan-type gate.** Gold, home and shopping types need their anchor words in the
  text (gold/सोना/तारण…, home loan/घर/गृह…, price/No Cost EMI/कीमत…). Param 2 then
  ranks the eligible types.
- **Lender check.** RapidFuzz similarity against RBI's directory of digital lending
  apps (put the CSV at `src/data/rbi_dla_directory.csv`).
- **Other lenders' rates.** These come from
  [`src/data/market_offers.json`](src/data/market_offers.json): published starting rates
  researched by the team, each with its source link and the date checked.
- **Wording.** Every sentence on screen is a fixed string in
  [`messages.py`](src/truerate/messages.py) (en/hi/mr).

## Results

All figures come from [`evaluation/EVALUATION.md`](evaluation/EVALUATION.md). That file is
written only by `python evaluation/run_eval.py`, against the real Param 2 API, and the
script refuses to run with the test stand-in. No figure was edited by hand.

| What | Data (written by the team) | Result |
|---|---|---|
| Sentence topic (15 topics) | 150 sentences: 45 en, 45 hi, 45 mr, 15 Hinglish | **85.3%** with Param 2 (en 86.7, hi 84.4, mr 82.2, Hinglish 93.3); keyword baseline 90.7%* |
| Loan type | 32 offers in 4 languages | **100%** (with the anchor-word gate) |
| Known patterns | 61 sentences (patterns plus ordinary ones) | precision **90.6%**, recall **82.9%**, F1 86.6% |
| RBI APR illustration | KFS Annex B example | **17.07%**, the same as RBI's figure |

\* The keyword rules were written by the same author after the labelled set, so this set
favours them. Param 2's edge is that it never answers "unclear" (keywords: 6.7%) and that
it handles wording the keyword lists never saw. The sets are small and indicative;
EVALUATION.md has the threshold sweeps, confusions and per-pattern figures.

**Tested by hand with the real API:**
- the 8 worked examples;
- the text of a live Flipkart product page: a ₹59,900 phone at ₹20,535 × 3 months
  comes out at a real yearly cost of **17.00%**, with "you pay ₹1,705 more than the cash
  price".

## Languages tested

**English, Hindi, Marathi, and Hinglish** (Hindi and English in Latin script). These are
the languages of the evaluation sets, the example phrases, the worked examples and all
on-screen text. Param 2 also embeds the other Indian languages, but AsliRate's phrases
and screen text are not written for them yet. The Hindi and Marathi text still needs a
native-speaker review.

## Privacy and safety

- **The key stays on the server.** It is read from the environment and never written to
  the repo, the logs, the page or the extension.
- **Nothing is stored.** No accounts and no database. Offer text is not logged.
- **"Check a link" stores nothing.** The page is fetched once, read in memory and
  dropped.
- **The extension reads only after you click.**
  - It skips form fields and login, account and payment pages. Hidden parts of a page are read only on "Check this page", and only when they hold EMI wording and an amount.
  - It masks account and phone numbers, e-mail and UPI IDs before sending.
  - It sends only to your own server.
- **Optional per-IP rate limit** (`TRUERATE_RATE_LIMIT`) for a public server.

## Limits

- It reads **only the text given**. "Not found in the text provided" does not prove an
  item is missing from the loan papers.
- Nearest-example matching on a small, hand-written phrase bank. Unusual wording can be
  mis-filed; the form fields always override the text.
- The APR assumes equal monthly instalments (or one bullet payment for gold loans).
  Step-up EMIs, moratoria and floating-rate resets are not modelled.
- The extension cannot read text in images, canvas, cross-site iframes or PDFs.
- Not legal or financial advice. It does not decide whether an offer is acceptable or legal.

## Deploying publicly (Cloudflare)

AsliRate runs on **[Cloudflare Containers](https://developers.cloudflare.com/containers/)**,
built and deployed from this GitHub repository by **Workers Builds**. Everything runs in
the cloud; nothing runs on a personal computer.

```
browser / Chrome extension ──► Cloudflare Worker (src/worker/index.js)
                                   │ starts the container, forwards each request
                                   ▼
                     AsliRate container (Dockerfile: Flask + gunicorn)
                                   │ POST /v1/embeddings
                                   ▼
                          BharatGen Param 2 Embedding API
```

**One-time setup** (Cloudflare dashboard, needs the Workers Paid plan, from $5 a month,
which includes a monthly Containers allowance):

1. **Workers & Pages → Create → Import a repository**, connect GitHub and pick
   `AdoptedCode/ASLIRATE` on `main`. Keep the deploy command `npx wrangler deploy`.
   The Worker name must be `aslirate` (from `wrangler.jsonc`).
2. When it has deployed, open the Worker's **Settings → Variables and Secrets** and add a
   **Secret** named `TRUERATE_API_KEY` with your Param 2 key. If your access email gave a
   different API address or auth header, change those variables there too.
3. Open `https://aslirate.<your-subdomain>.workers.dev`. The first visit after a quiet
   period takes about a minute: the container starts and embeds the example phrases with
   Param 2.

**After that**, every push to `main` rebuilds and redeploys automatically.

**How it is set up:**
- **One container** (`standard-1`: ½ vCPU, 4 GiB) serves all visitors. It sleeps after 15
  minutes without requests, to save the plan's allowance.
- **Per-visitor limit:** at most 30 checks a minute, using Cloudflare's visitor address
  (`CF-Connecting-IP`).
- **The key:** it lives only in the Worker secret and is handed to the container when it
  starts. It is never in the repo, the image or the logs.
- **The Worker** only starts the container and forwards requests. It makes no model call.

To point the Chrome extension at it, enter the `workers.dev` address in the extension's
**Settings**; Chrome asks for permission to reach it.

## Project layout

```
README.md            this file
.env.example         variable names only (copy to .env; .env is git-ignored)
requirements.txt     Python dependencies
Dockerfile           production image (gunicorn), used by Cloudflare and docker compose
docker-compose.yml   optional local run
wrangler.jsonc       Cloudflare deployment (Worker + container, built by Workers Builds)
package.json         only for the Cloudflare deploy tool (wrangler); the app is Python
src/
  app.py             Flask app: pages and /api/check, /api/page, /api/compare, /api/lender, /api/health
  wsgi.py            entry point for gunicorn
  worker/            Cloudflare Worker that starts the container and forwards requests
  check_api.py       API connectivity check
  truerate/          embedder (the only model call), extract, phrases, classify, calc,
                     checks, loan_types, traps, page, compare, lender, partners, messages
  static/            home page and checker (plain HTML, CSS, JS)
  extension/         Chrome extension (Manifest V3)
  data/              worked examples, other lenders' published rates
evaluation/          labelled sets, keyword baseline, run_eval.py, EVALUATION.md, results.json
extra/               logo and screenshots
tests/               pytest suite (offline test stand-in, never used by the app)
```

`pytest` runs the suite offline. It uses a hash-based stand-in embedder in `tests/`,
which `src/app.py` never imports. Results from it are always labelled as test data.

## RBI references

- **Key Facts Statement for Loans & Advances.**
  - Circular RBI/2024-25/18, DOR.STR.REC.13/13.03.00/2024-25, 15 April 2024
    ([PDF](https://rbidocs.rbi.org.in/rdocs/notification/PDFs/CIRCULARKFS1504242AE2500BAF494C2A82442B0B642705C1.PDF)).
  - APR on the net disbursed amount, IRR method. Annex B: the APR illustration.
    Annex C: the repayment schedule.
- **Reserve Bank of India (Digital Lending) Directions, 2025**, 8 May 2025
  ([page](https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12848)).
  - The cooling-off period.
  - The directory of digital lending apps. RBI notes that the directory only helps
    verify a link to a regulated entity and is not an endorsement.
- **Advisories behind the known patterns:**
  - the RBI press release on unauthorised digital lending apps (23 December 2020);
  - RBI's "BE(A)WARE" booklet;
  - the penal-charges circular (18 August 2023).
- **To confirm:** paragraph numbers and exact advisory references against the PDFs
  before quoting them.

## Credits

- **BharatGen**: Param 2 Embedding, the only model used.
- **Reserve Bank of India**: the KFS circular and its APR illustration, the Digital
  Lending Directions, and the directory of digital lending apps.
- **Open-source libraries:** Flask, NumPy, Requests, RapidFuzz, gunicorn, pytest.
- **Written by the team for this project:** the phrase banks, labelled sets, worked
  examples and screen text. They were drafted with an AI coding assistant during
  development, which is not part of the product. Native-speaker review is pending.
- **Lenders' published rates:** each one cites its lender page or comparison site, with
  the date it was checked.
