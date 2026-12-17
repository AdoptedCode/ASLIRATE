# Extension DOM tests (TEST ONLY)

Run the stub dev server (`python tests/run_dev_server.py 5001`) and open:

- http://localhost:5001/_exttest/shop.html — EMI box loads after 1.5 s; the prompt must
  appear only then; the text sent must be just that box, with no form values, hidden
  text, account number or e-mail.
- http://localhost:5001/_exttest/login.html — loan wording plus a password field: no
  prompt, and the right-click path is refused.
- http://localhost:5001/_exttest/plain.html — no offer: no prompt; showing the hidden
  Hindi block later must trigger the prompt.

`harness.js` replaces `chrome.*` with a stand-in that posts to `/api/check` on the same
origin and records what would be sent (`window.__T.sent`). background.js and the
options page need real Chrome (load unpacked) and are not covered here.
