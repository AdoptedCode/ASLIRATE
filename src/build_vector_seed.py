"""Write src/data/phrase_vectors.npz: the Param 2 Embedding vectors of the fixed texts
that the app embeds at start-up (example phrases, loan-type descriptions, known
patterns), keyed by sha256(model + text) like the disk cache.

Serverless hosts (Vercel) start with an empty cache; with TRUERATE_VECTOR_SEED pointing
at this file, a cold start needs no API calls for these texts. Offer text is still
embedded live, by Param 2, on every check. The vectors come from the local cache when
present, otherwise from the Param 2 API (the only model).

    python src/build_vector_seed.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app import REPO_ROOT, create_app  # noqa: E402
from truerate.embedder import Embedder, cache_key, load_dotenv_file, normalise_text  # noqa: E402

OUT = Path(__file__).resolve().parent / "data" / "phrase_vectors.npz"


def main() -> int:
    load_dotenv_file(REPO_ROOT / ".env")
    embedder = Embedder.from_env()
    seen: list[str] = []
    real_embed = embedder.embed

    def recording_embed(texts):
        seen.extend(normalise_text(t) for t in texts)
        return real_embed(texts)

    embedder.embed = recording_embed
    app = create_app(embedder)
    for key in ("CLASSIFIER", "TYPE_DETECTOR", "TRAP_DETECTOR"):
        app.config[key].index
    texts = list(dict.fromkeys(seen))
    vectors = real_embed(texts)
    np.savez_compressed(OUT, **{cache_key(embedder.model, t): v for t, v in zip(texts, vectors)})
    print(f"Wrote {OUT} with {len(texts)} vectors ({OUT.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
