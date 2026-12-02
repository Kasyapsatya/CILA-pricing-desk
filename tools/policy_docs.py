"""Search over the term and annuity product documents (same TF-IDF approach as the health
desk). Returns the best sections with their sources so every answer can cite them."""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import DATA_DIR

DOCS = [DATA_DIR / "term_product.md", DATA_DIR / "annuity_product.md"]


def _chunks(paths):
    chunks = {}
    for path in paths:
        sections = path.read_text(encoding="utf-8").split("\n## ")
        for i, sec in enumerate(sections):
            sec = ("## " + sec if i else sec).strip()
            if sec:
                heading = sec.splitlines()[0].lstrip("#").strip()
                chunks[f"{path.stem} :: {heading[:70]}"] = sec
    return chunks


CHUNKS = _chunks(DOCS)
_KEYS = list(CHUNKS)
_VEC = TfidfVectorizer(stop_words="english").fit(CHUNKS.values())
_MAT = _VEC.transform(CHUNKS.values())


def search_policy_docs(query: str) -> dict:
    """Search ABC Life's term and annuity product and pricing-assumption documents: what is
    guaranteed, eligibility limits, what each rating factor means and why, what the desk does
    not price. Use it for product or assumption questions rather than a specific premium.
    Returns the two most relevant sections with their sources; cite the source."""
    sims = cosine_similarity(_VEC.transform([query]), _MAT)[0]
    top = sims.argsort()[::-1][:2]
    return {"results": [{"source": _KEYS[i], "passage": CHUNKS[_KEYS[i]],
                         "relevance": round(float(sims[i]), 3)} for i in top]}
