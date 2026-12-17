# AsliRate Chrome extension (Manifest V3)

Shows the real yearly cost of a loan or EMI offer on a web page, **after you ask**.

## How it works

1. A content script looks for loan or EMI wording on the page ("EMI", "No Cost EMI",
   "processing fee", "per month", "₹", "ईएमआई", "प्रक्रिया शुल्क", "ईएमआय", …) next to
   an amount, a rate or "per month". A MutationObserver re-checks for EMI boxes
   that load late (for up to one minute).
2. It shows a small prompt: **"Check the real cost of this offer?"**
3. Only after you click **Check** does it take the visible text of that one section,
   mask identifiers, and pass it to the extension's background worker, which sends it
   to **your own** ASLIRATE server (`POST /api/check`). The result panel then opens on the page.
4. **Check this page** (toolbar button): click the AsliRate icon, then **Check this page**.
   The popup first asks the server whether it is running (`GET /api/health`, no page
   text). The page then sends up to 20 candidate blocks of visible text (loan or EMI
   wording first, including shop shorthand such as "₹20,535/m" and "₹20,535 x 3m", then
   other blocks with an amount or a rate) and the product price shown under the page
   title (struck-out MRP prices are skipped) to `POST /api/page`. There, Param 2 Embedding
   matches each block's sentences to the loan phrase bank, fixed rules look for an EMI
   amount, a tenure, a rate and a fee, and the block with the most of both is analysed.
   On shopping sites you can also open the EMI details first ("View EMI offers").
   Parts of the page that are in the document but collapsed (EMI plan tables behind a
   dropdown arrow) are read too, when they contain EMI wording and an amount; form
   fields are still never read. The result panel has **Text that was checked**, so you
   can see exactly what was sent. If the page shows no number of months, the panel asks
   you to open the EMI plans and check again.
   The prompt's **Check** button uses the same route with its one block.
5. Fallback: select any text, right-click, **Check with AsliRate**.

The server does all the work (BharatGen Param 2 Embedding + fixed rules + arithmetic).
The extension never calls a model and never has the API key.

## Privacy

- Nothing is read or sent before you click.
- Never reads form fields: `input`, `textarea`, `select`/`option`, buttons, editable areas,
  scripts. Hidden text is skipped, except on **Check this page**, which also reads
  collapsed parts of the page that contain EMI wording and an amount (EMI plan tables
  behind a dropdown).
- Does nothing on pages that look like login, sign-up, account, OTP, banking, KYC or
  payment screens, or on any page with a password, one-time-code or card field.
  If such a field appears later, the prompt closes and scanning stops.
- Before sending, long digit runs (account, card, phone numbers), e-mail addresses,
  UPI-style IDs and IFSC-like codes are replaced with "[number removed]" / "[id removed]".
- Page text is never stored or logged (not in `chrome.storage`, not in the console).
  `chrome.storage.sync` holds only two settings: the server address and the language.
- Only the top frame is read. Sends at most 6,000 characters.
- Permissions: `contextMenus`, `storage`, `activeTab` + `scripting` (only so the popup can
  add the content script to the one tab you clicked the icon on, when that tab was open
  before the extension was installed or reloaded), and host access to
  `http://127.0.0.1:5000` and `http://localhost:5000`. Another server address needs your approval in the
  options page (Chrome asks).

## Limits

- It cannot read text inside **images**, **canvas** drawings, or **iframes from other
  sites** (cross-origin frames), nor PDFs opened in Chrome's viewer. Use copy and paste
  into the web app for those.
- Animated price counters (a column of digits 0–9) are dropped from the text.
- The section it picks is a best guess: the smallest visible block containing loan
  wording plus an amount or rate. If it picks the wrong part, select the text yourself
  and use the right-click item.
- Results are based only on the text sent; "not found" is not proof that an item is
  missing from the loan papers. Not legal or financial advice.

## Install (developer mode)

1. Start the AsliRate server with your Param 2 key in `.env`: `docker compose up --build`
   or `python src/app.py`, from the repository root. It listens on `http://127.0.0.1:5000`.
2. Chrome → `chrome://extensions` → turn on **Developer mode** → **Load unpacked** →
   choose this `src/extension/` folder. Pin AsliRate from the puzzle-piece menu.
3. Open a product or loan page, click the AsliRate icon, then **Check this page**.
   You can also click **Check** on the prompt, or select text and right-click
   **Check with AsliRate**.
4. Optional: **Settings** (in the popup) changes the server address or language.

If the popup says the server is not running, start it and click again. After updating
the extension, click **Reload** on its card in `chrome://extensions`.
