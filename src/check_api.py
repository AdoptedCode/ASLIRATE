"""Check the Param 2 Embedding API before anything else.

    python check_api.py

1. Sends "input" as a single string, then as a list of strings, directly to
   POST {TRUERATE_API_BASE}/v1/embeddings (no cache), and reports which works.
2. Embeds a Hindi, a Marathi and an English sentence plus an unrelated English
   sentence, prints the vector size and cosine similarities.
3. Recommends a TRUERATE_INPUT_MODE value for .env.

The key is read from the environment / .env and is never printed.
"""

from __future__ import annotations

import sys

import numpy as np

from truerate.embedder import (AuthError, Embedder, EmbedderConfig, EmbeddingError,
                               MissingKeyError, _HTTPStatus, _parse_vectors, cosine)

SENTENCES = {
    "en": "The processing fee is 2% of the loan amount and is deducted before disbursal.",
    "hi": "प्रोसेसिंग शुल्क ऋण राशि का 2% है और वितरण से पहले काट लिया जाता है।",
    "mr": "प्रक्रिया शुल्क कर्ज रकमेच्या 2% आहे आणि वितरणापूर्वी कापले जाते.",
    "en_unrelated": "The cricket match was stopped because of heavy rain in the evening.",
}


def try_input(emb: Embedder, payload, expected: int) -> tuple[bool, str, list]:
    try:
        vecs = _parse_vectors(emb._post(payload))
    except AuthError as exc:
        raise
    except (_HTTPStatus, EmbeddingError) as exc:
        return False, str(exc), []
    if len(vecs) != expected:
        return False, f"sent {expected} text(s), got {len(vecs)} vector(s)", vecs
    return True, f"OK, {len(vecs)} vector(s) of size {vecs[0].shape[0]}", vecs


def main() -> int:
    try:
        cfg = EmbedderConfig.from_env()
        emb = Embedder(cfg)
    except MissingKeyError as exc:
        print(f"ERROR: {exc}")
        return 2
    print(f"API base : {cfg.api_base}")
    print(f"Endpoint : POST {cfg.api_base}/v1/embeddings")
    print(f"Model    : {cfg.model}")
    print(f"Auth     : header '{cfg.auth_header}', scheme '{cfg.auth_scheme or '(none)'}', key <hidden>")
    print()

    try:
        ok_str, msg_str, vec_str = try_input(emb, SENTENCES["en"], 1)
        print(f"[1] input as a single string : {'PASS' if ok_str else 'FAIL'} - {msg_str}")
        texts = [SENTENCES["hi"], SENTENCES["mr"], SENTENCES["en"]]
        ok_list, msg_list, _ = try_input(emb, texts, len(texts))
        print(f"[2] input as a list of 3     : {'PASS' if ok_list else 'FAIL'} - {msg_list}")
    except AuthError as exc:
        print(f"ERROR: {exc}")
        return 3

    if not ok_str and not ok_list:
        print("\nNeither request form worked. Check TRUERATE_API_BASE and TRUERATE_MODEL "
              "against your access email.")
        return 4

    mode = "list" if ok_list else "single"
    print(f"\nRecommended .env setting: TRUERATE_INPUT_MODE={mode}")
    if not ok_list:
        print("  (lists failed: the app will send one text per request in a small thread pool, "
              "and still cache every vector)")

    # Similarities (uses the normal cached path in the mode that worked).
    cfg.input_mode = mode
    emb = Embedder(cfg)
    keys = list(SENTENCES)
    try:
        mat = emb.embed([SENTENCES[k] for k in keys])
    except EmbeddingError as exc:
        print(f"ERROR while embedding the test sentences: {exc}")
        return 5
    v = dict(zip(keys, mat))
    print(f"\nVector size: {mat.shape[1]}")
    print(f"Vector norm (en): {np.linalg.norm(v['en']):.4f}")
    print("\nCosine similarities")
    print(f"  Hindi   vs its English translation : {cosine(v['hi'], v['en']):.4f}")
    print(f"  Hindi   vs unrelated English       : {cosine(v['hi'], v['en_unrelated']):.4f}")
    print(f"  Marathi vs its English translation : {cosine(v['mr'], v['en']):.4f}")
    print(f"  Marathi vs Hindi translation       : {cosine(v['mr'], v['hi']):.4f}")
    print(f"  English vs unrelated English       : {cosine(v['en'], v['en_unrelated']):.4f}")
    gap = cosine(v["hi"], v["en"]) - cosine(v["hi"], v["en_unrelated"])
    print(f"\nTranslation minus unrelated (Hindi): {gap:+.4f}  "
          f"({'translation is closer, as expected' if gap > 0 else 'UNEXPECTED: check the model name'})")
    print(f"HTTP requests sent: {emb.calls}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
