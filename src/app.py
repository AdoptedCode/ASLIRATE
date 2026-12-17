"""ASLIRATE web app.

    python app.py            (needs TRUERATE_API_KEY in .env or the environment)

The only model used is BharatGen Param 2 Embedding via POST /v1/embeddings
(truerate/embedder.py). If that API is unreachable the app returns a clear error;
it never falls back to another model. Without a key the app refuses to start.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, jsonify, request, send_from_directory

from truerate import messages
from truerate.calc import GST_DEFAULT_PCT
from truerate.checks import OfferInput, analyse
from truerate.classify import ClauseClassifier
from truerate.compare import compare
from truerate.lender import DEFAULT_CSV, LenderChecker
from truerate import partners as partner_offers
from truerate import page as page_reader
from truerate import webpage
from truerate.loan_types import TYPES as LOAN_TYPES, LoanTypeDetector
from truerate.traps import TrapDetector
from truerate.embedder import Embedder, EmbeddingError, MissingKeyError, load_dotenv_file

ROOT = Path(__file__).resolve().parent          # src/
REPO_ROOT = ROOT.parent                          # .env lives here
STATIC = ROOT / "static"
EXAMPLES = ROOT / "data" / "examples.json"
COMPARE_EXAMPLES = ROOT / "data" / "compare_examples.json"
MAX_NAME_CHARS = 120

log = logging.getLogger("aslirate")


class BadInput(ValueError):
    pass


def _num(value, kind=float, lo=None, hi=None):
    if value is None:
        return None
    if isinstance(value, str):
        value = value.replace(",", "").replace("₹", "").strip()
        if value == "":
            return None
    try:
        out = kind(float(value))
    except (TypeError, ValueError):
        raise BadInput(str(value)) from None
    if (lo is not None and out < lo) or (hi is not None and out > hi):
        raise BadInput(str(value))
    return out


def parse_offer(data: dict) -> OfferInput:
    rate_type = data.get("rate_type") or None
    if rate_type not in (None, "flat", "reducing"):
        raise BadInput("rate_type")
    loan_type = data.get("loan_type") or None
    if loan_type == "auto":
        loan_type = None
    if loan_type not in (None, *LOAN_TYPES):
        raise BadInput("loan_type")
    gst = _num(data.get("gst_pct"), float, 0, 100)
    text = data.get("text") or ""
    if not isinstance(text, str):
        raise BadInput("text")
    return OfferInput(
        text=text,
        principal=_num(data.get("principal"), float, 1, 1e10),
        tenure_months=_num(data.get("tenure_months"), int, 1, 600),
        emi=_num(data.get("emi"), float, 1, 1e10),
        quoted_rate_pct=_num(data.get("quoted_rate_pct"), float, 0, 1000),
        rate_type=rate_type,
        gst_pct=GST_DEFAULT_PCT if gst is None else gst,
        loan_type=loan_type,
        cash_price=_num(data.get("cash_price"), float, 1, 1e10),
    )


def embedder_info(embedder) -> dict:
    return {"model": getattr(embedder, "model", "?"), "is_stub": bool(getattr(embedder, "is_stub", False))}


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def create_app(embedder, threshold: float | None = None, type_threshold: float | None = None,
               trap_threshold: float | None = None, lender_csv: Path = DEFAULT_CSV,
               partners_file: Path = partner_offers.DEFAULT_FILE,
               page_threshold: float | None = None, fetch_html=None, url_guard=None) -> Flask:
    app = Flask(__name__, static_folder=str(STATIC), static_url_path="/static")
    fetch_html = fetch_html or webpage.fetch_html  # tests pass a fake; no network in tests
    url_guard = url_guard or webpage.check_url
    app.json.ensure_ascii = False
    classifier = ClauseClassifier(embedder, threshold)
    type_detector = LoanTypeDetector(embedder, type_threshold)
    trap_detector = TrapDetector(embedder, trap_threshold)
    app.config["EMBEDDER"] = embedder
    app.config["CLASSIFIER"] = classifier
    app.config["TYPE_DETECTOR"] = type_detector
    app.config["TRAP_DETECTOR"] = trap_detector
    lender_checker = LenderChecker(lender_csv)  # string matching only, no model
    offers = partner_offers.load_offers(partners_file)  # arithmetic only, no model

    def api_error(code: str, status: int, ui_key: str):
        return jsonify({"error": code, "message": {l: messages.UI[l][ui_key] for l in messages.LANGS},
                        "embedder": embedder_info(embedder)}), status

    @app.get("/")
    def home():
        return send_from_directory(STATIC, "home.html")

    @app.get("/app")
    def index():
        return send_from_directory(STATIC, "index.html")

    @app.get("/api/health")
    def health():
        """For the browser extension: is the server up? Makes no model call, unless
        ?probe=1: then one fixed sentence is embedded with Param 2 and the outcome is
        reported (the error text never contains the key)."""
        out = {"ok": True, "embedder": embedder_info(embedder)}
        if request.args.get("probe") == "1":
            try:
                embedder.embed(["AsliRate health check"])
                out["probe"] = "ok"
            except Exception as exc:  # noqa: BLE001 - report, never crash
                out["probe"] = "failed"
                out["probe_error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
        return jsonify(out)

    @app.get("/api/ui")
    def ui():
        return jsonify({"ui": messages.UI, "examples": _load_json(EXAMPLES),
                        "compare_examples": _load_json(COMPARE_EXAMPLES),
                        "embedder": embedder_info(embedder)})

    def lender_result(data):
        name = data.get("lender_name") or ""
        if not isinstance(name, str):
            raise BadInput("lender_name")
        return lender_checker.check(name[:MAX_NAME_CHARS]) if name.strip() else None

    @app.post("/api/check")
    def check():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return api_error("bad_input", 400, "error_input")
        try:
            offer = parse_offer(data)
            lender = lender_result(data)
        except BadInput:
            return api_error("bad_input", 400, "error_input")
        if not offer.text.strip() and not (offer.principal and offer.tenure_months):
            return api_error("empty", 400, "error_empty")
        try:
            return jsonify(full_check(offer, lender))
        except EmbeddingError as exc:
            log.error("Embedding API error: %s", exc)  # never logs the offer text
            return api_error("embedding_unavailable", 503, "error_api")

    def full_check(offer, lender, type_source=None) -> dict:
        report = analyse(offer, classifier, type_detector, trap_detector)
        if type_source:
            report["loan_type"]["source"] = type_source
        report["lender"] = lender
        report["partners"] = partner_offers.find_lower_cost(offers, report, offer.gst_pct)
        text = messages.render_all(report)
        for lang in messages.LANGS:
            text[lang]["lender"] = messages.render_lender(lender, lang)
            text[lang]["partners"] = messages.render_partners(report["partners"], lang)
        return {"report": report, "text": text, "embedder": embedder_info(embedder)}

    def check_sections(sections: list, price, source: dict):
        """Shared by the extension (/api/page) and "Check a link" (/api/url): Param 2
        picks the block that reads most like a loan offer; that block is analysed."""
        sections = [x for x in sections[:page_reader.MAX_SECTIONS] if x.strip()]
        if not sections:
            return api_error("no_offer", 422, "error_no_offer")
        try:
            ranked = page_reader.rank_sections(classifier, sections, page_threshold)
            best = ranked[0]
            if not page_reader.looks_like_offer(best):
                return api_error("no_offer", 422, "error_no_offer")
            text = sections[best["index"]][:page_reader.MAX_SECTION_CHARS]
            price_line = page_reader.price_line(price, text)
            if price_line:
                text = price_line + "\n" + text
            result = full_check(OfferInput(text=text), None)
            rep = result["report"]
            # A product price came from the page, yet the type read was not shopping EMI
            # and no cost could be worked out: try once as shopping EMI, if the text's
            # anchor words allow it (same vectors, from the cache).
            if (price_line and rep.get("cost") is None
                    and rep["loan_type"]["used"] != "shopping_emi"
                    and "shopping_emi" in (rep["loan_type"].get("detection") or {}).get("eligible", [])):
                retry = full_check(OfferInput(text=text, loan_type="shopping_emi"), None, "page_price")
                if retry["report"].get("cost") is not None:
                    result = retry
        except EmbeddingError as exc:
            log.error("Embedding API error: %s", exc)
            return api_error("embedding_unavailable", 503, "error_api")
        rep = result["report"]
        hint = None
        if rep.get("cost") is None:
            hint = "open_emi_plans"   # e.g. only "EMI starts at ₹7,317": the months are not on the page
        result["page"] = dict(source, picked=best["index"], ranked=ranked, price_line=price_line,
                              checked_text=text, blocks=len(sections), hint=hint)
        for lang in messages.LANGS:
            result["text"][lang]["page_hint"] = messages.UI[lang]["page_hint_open_plans"] if hint else None
        return jsonify(result)

    @app.post("/api/page")
    def check_page():
        """Browser extension: candidate text blocks from the page the user chose to check."""
        data = request.get_json(silent=True)
        sections = data.get("sections") if isinstance(data, dict) else None
        if (not isinstance(sections, list) or not sections
                or not all(isinstance(x, str) for x in sections)):
            return api_error("bad_input", 400, "error_input")
        if not any(x.strip() for x in sections):
            return api_error("empty", 400, "error_empty")
        return check_sections(sections, data.get("price"), {"source": "extension"})

    @app.post("/api/url")
    def check_url():
        """"Check a link": the server reads the page at a link the user pasted
        (truerate/webpage.py, no model), then the blocks go through check_sections."""
        data = request.get_json(silent=True)
        url = data.get("url") if isinstance(data, dict) else None
        if not isinstance(url, str) or not url.strip() or len(url) > 2000:
            return api_error("bad_url", 400, "error_bad_url")
        url = url.strip()
        if not url.lower().startswith(("http://", "https://")):
            url = "https://" + url
        try:
            url_guard(url)                  # public http(s) addresses only, before any request
            sections, price = webpage.page_blocks(fetch_html(url))
        except webpage.FetchError as exc:
            if exc.code in ("bad_url", "blocked_address"):
                return api_error(exc.code, 400, "error_bad_url")
            return api_error(exc.code, 502, "error_fetch")
        return check_sections(sections, price, {"source": "link", "host": urlparse(url).hostname})

    @app.get("/api/lender")
    def lender_only():
        try:
            result = lender_result({"lender_name": request.args.get("name", "")})
        except BadInput:
            return api_error("bad_input", 400, "error_input")
        return jsonify({"result": result,
                        "text": {l: messages.render_lender(result, l) for l in messages.LANGS}})

    @app.post("/api/compare")
    def compare_offers():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not isinstance(data.get("a"), dict) or not isinstance(data.get("b"), dict):
            return api_error("bad_input", 400, "error_input")
        try:
            a, b = parse_offer(data["a"]), parse_offer(data["b"])
        except BadInput:
            return api_error("bad_input", 400, "error_input")
        for o in (a, b):
            if not o.text.strip() and not (o.principal and o.tenure_months):
                return api_error("empty", 400, "error_empty")
        try:
            result = compare(a, b, classifier, type_detector, trap_detector)
        except EmbeddingError as exc:
            log.error("Embedding API error: %s", exc)
            return api_error("embedding_unavailable", 503, "error_api")
        return jsonify({"result": result,
                        "text": {l: messages.render_compare(result, l) for l in messages.LANGS},
                        "embedder": embedder_info(embedder)})

    return app


def add_rate_limit(app: Flask, per_minute: int) -> None:
    """Optional per-IP limit on the /api/ POST routes (TRUERATE_RATE_LIMIT, requests per
    minute; 0 = off). For a public server, so strangers cannot use up the API key."""
    if per_minute <= 0:
        return
    import threading
    import time
    hits: dict[str, list[float]] = {}
    lock = threading.Lock()

    @app.before_request
    def _limit():
        if request.method != "POST" or not request.path.startswith("/api/"):
            return None
        ip = ""
        if os.environ.get("TRUERATE_BEHIND_PROXY") == "1":   # Cloudflare first, then any proxy
            ip = (request.headers.get("CF-Connecting-IP", "").strip()
                  or request.headers.get("X-Forwarded-For", "").split(",")[0].strip())
        ip = ip or request.remote_addr or "?"
        now = time.monotonic()
        with lock:
            recent = [t for t in hits.get(ip, []) if now - t < 60]
            if len(recent) >= per_minute:
                hits[ip] = recent
                return jsonify({"error": "rate_limited", "message": {
                    l: messages.UI[l]["error_rate_limited"] for l in messages.LANGS}}), 429
            recent.append(now)
            hits[ip] = recent
            if len(hits) > 10000:
                hits.clear()
        return None


def build_from_env() -> Flask:
    """The real app: Param 2 Embedding from .env / environment. Raises MissingKeyError
    without a key (the app never starts without one, and never uses another model)."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    load_dotenv_file(REPO_ROOT / ".env")
    embedder = Embedder.from_env()
    app = create_app(embedder)
    add_rate_limit(app, int(os.environ.get("TRUERATE_RATE_LIMIT", "0") or 0))
    if os.environ.get("TRUERATE_WARMUP", "1") == "0":   # serverless: embed on the first check instead
        return app
    print("Embedding the example phrases with Param 2 (cached after the first run)...", flush=True)
    try:
        for key in ("CLASSIFIER", "TYPE_DETECTOR", "TRAP_DETECTOR"):
            app.config[key].index  # embeds phrases / descriptions / patterns once (disk-cached)
        print("Phrase, loan-type and pattern vectors ready.", flush=True)
    except EmbeddingError as exc:
        print(f"WARNING: could not reach the embedding API yet ({exc}). "
              "Requests will show an error until it is reachable.", file=sys.stderr)
    return app


def main() -> int:
    try:
        app = build_from_env()
    except MissingKeyError as exc:
        print(f"ERROR: {exc}\nThe app will not start without the Param 2 Embedding API key.", file=sys.stderr)
        return 1
    host = os.environ.get("TRUERATE_HOST", "127.0.0.1")
    port = int(os.environ.get("TRUERATE_PORT", "5000"))
    app.run(host=host, port=port, debug=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
