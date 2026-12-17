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
   The page sends up to 8 candidate blocks of visible text (loan wording first, then other
   blocks with an amount or a rate) to `POST /api/page`. There, Param 2 Embedding matches
   each block's sentences to the loan phrase bank and the block that reads most like an
   offer is analysed. On shopping sites, open the EMI details first ("EMI options", "View
   all plans"), because the plans are often hidden until you click.
5. Fallback: select any text, right-click, **Check with TrueRate**.

The server does all the work (BharatGen Param 2 Embedding + fixed rules + arithmetic).
The extension never calls a model and never has the API key.

## Privacy

- Nothing is read or sent before you click.
- Never reads form fields: `input`, `textarea`, `select`/`option`, buttons, editable areas,
  hidden text, scripts.
- Does nothing on pages that look like login, sign-up, account, OTP, banking, KYC or
  payment screens, or on any page with a password, one-time-code or card field.
  If such a field appears later, the prompt closes and scanning stops.
- Before sending, long digit runs (account, card, phone numbers), e-mail addresses,
  UPI-style IDs and IFSC-like codes are replaced with "[number removed]" / "[id removed]".
- Page text is never stored or logged (not in `chrome.storage`, not in the console).
  `chrome.storage.sync` holds only two settings: the server address and the language.
- Only the top frame is read. Sends at most 6,000 characters.
- Permissions: `contextMenus`, `storage`, and host access to `http://127.0.0.1:5000`
  and `http://localhost:5000`. Another server address needs your approval in the
  options page (Chrome asks).

## Limits

- It cannot read text inside **images**, **canvas** drawings, or **iframes from other
  sites** (cross-origin frames), nor PDFs opened in Chrome's viewer. Use copy and paste
  into the web app for those.
- The section it picks is a best guess: the smallest visible block containing loan
  wording plus an amount or rate. If it picks the wrong part, select the text yourself
  and use the right-click item.
- Results are based only on the text sent; "not found" is not proof that an item is
  missing from the loan papers. Not legal or financial advice.

## Install (developer mode)

1. Start the ASLIRATE server: `python app.py` (needs the API key in `.env`).
2. Chrome → `chrome://extensions` → turn on **Developer mode** → **Load unpacked** →
   choose this `extension/` folder.
3. Optional: click the extension icon to change the server address or language.
4. Open a page with an EMI or loan offer and click **Check** on the prompt.

For a UI preview without the key, run `python tests/run_dev_server.py 5000`
(results are clearly marked TEST MODE and are not real).
