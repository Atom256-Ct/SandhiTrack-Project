"""Offline BM25 + char-ngram RRF + optional multilingual E5 index. Never generates fake references."""
import json
import semantic
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STOP = set("a an and are as at by for from in is it of on or the to with which what passage mentions my about these this पर में से की को का है और के".split())
SYNONYMS = {
    "unfolding": "extension straightening",
    "straightening": "extension",
    "bend": "bending flexion",
    "bending": "flexion",
    "unsteady": "tremble trembling",
    "first": "starting",
    "steps": "walk walking",
    "ache": "pain",
    "swollen": "swelling",
    "inflamed": "inflammatory",
    "joint": "sandhi",
    "knee": "janu",
    "stiff": "stiffness stambha",
    "शुरुआती": "walk starting",
    "कदम": "walk",
    "डगमगाते": "tremble",
}
_CORPUS_CACHE = None
IAST_MAP = str.maketrans({
    "ā": "a", "ī": "i", "ū": "u", "ṛ": "r", "ṝ": "r", "ḷ": "l",
    "ś": "sh", "ṣ": "sh", "ṇ": "n", "ñ": "n", "ṅ": "n", "ṃ": "m", "ṁ": "m", "ḥ": "h",
    "ṭ": "t", "ḍ": "d",
})


def fold_iast(text):
    return text.casefold().translate(IAST_MAP)


def tokens(text):
    normalized = unicodedata.normalize("NFC", fold_iast(text))
    # Keep Devanagari combining marks attached to their base characters.
    words = "".join(c if c.isalnum() or unicodedata.category(c).startswith("M") else " " for c in normalized).split()
    out = []
    for w in words:
        if w in STOP:
            continue
        out.append(w)
        if w in SYNONYMS:
            out.extend(SYNONYMS[w].split())
    return out


def char_ngrams(text, n_min=3, n_max=5):
    clean = " " + re.sub(r"\s+", " ", unicodedata.normalize("NFC", fold_iast(text))).strip() + " "
    grams = Counter()
    for n in range(n_min, n_max + 1):
        for i in range(max(0, len(clean) - n + 1)):
            g = clean[i:i + n]
            if g.strip():
                grams[g] += 1
    return grams


def ngram_scores(query, texts):
    q_grams = char_ngrams(query)
    if not q_grams:
        return [0.0] * len(texts)
    doc_grams = [char_ngrams(t) for t in texts]
    n_docs = len(doc_grams)
    df = Counter()
    for dg in doc_grams:
        for g in dg:
            df[g] += 1
    def vec(c):
        return {g: (1 + math.log(cnt)) * math.log1p(n_docs / (1 + df[g])) for g, cnt in c.items() if df[g]}
    qv = vec(q_grams)
    q_norm = math.sqrt(sum(v * v for v in qv.values())) or 1.0
    out = []
    for dg in doc_grams:
        dv = vec(dg)
        d_norm = math.sqrt(sum(v * v for v in dv.values())) or 1.0
        dot = sum(qv[g] * dv[g] for g in qv if g in dv)
        out.append(dot / (q_norm * d_norm))
    return out


def _corpus_index():
    global _CORPUS_CACHE
    path = ROOT / "data/passages.json"
    mtime = path.stat().st_mtime_ns
    if _CORPUS_CACHE and _CORPUS_CACHE["mtime"] == mtime:
        return _CORPUS_CACHE
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    texts = [" ".join([r["span"], r["concept"], r.get("iast", ""), r.get("hi", ""), *r["terms"]]) for r in rows]
    docs = [Counter(tokens(t)) for t in texts]
    doc_grams = [char_ngrams(t) for t in texts]
    n_docs = len(doc_grams)
    df = Counter()
    for dg in doc_grams:
        for g in dg:
            df[g] += 1
    doc_vecs = []
    for dg in doc_grams:
        dv = {g: (1 + math.log(cnt)) * math.log1p(n_docs / (1 + df[g])) for g, cnt in dg.items() if df[g]}
        norm = math.sqrt(sum(v * v for v in dv.values())) or 1.0
        doc_vecs.append((dv, norm))
    _CORPUS_CACHE = {"mtime": mtime, "rows": rows, "texts": texts, "docs": docs, "df": df, "n_docs": n_docs, "doc_vecs": doc_vecs}
    return _CORPUS_CACHE


def corpus():
    return _corpus_index()["rows"]


def ngram_scores_cached(query, idx):
    q_grams = char_ngrams(query)
    if not q_grams:
        return [0.0] * len(idx["rows"])
    df, n_docs = idx["df"], idx["n_docs"]
    qv = {g: (1 + math.log(cnt)) * math.log1p(n_docs / (1 + df[g])) for g, cnt in q_grams.items() if df[g]}
    q_norm = math.sqrt(sum(v * v for v in qv.values())) or 1.0
    out = []
    for dv, d_norm in idx["doc_vecs"]:
        dot = sum(qv[g] * dv[g] for g in qv if g in dv)
        out.append(dot / (q_norm * d_norm))
    return out


def ranked_matches(query, rows, docs):
    terms = set(tokens(query))
    avg = sum(d.total() for d in docs) / max(len(docs), 1)
    scores = []
    for row, doc in zip(rows, docs):
        score = 0
        for t in terms:
            if t in doc:
                df = sum(t in d for d in docs)
                idf = math.log1p((len(rows) - df + 0.5) / (df + 0.5))
                score += idf * doc[t] * 2.2 / (doc[t] + 1.2 * (0.25 + 0.75 * doc.total() / avg))
        if score:
            scores.append((score, row))
    return sorted(scores, key=lambda x: (-x[0], x[1]["id"]))


def rank(query, rows, docs, limit):
    return [row for _, row in ranked_matches(query, rows, docs)[:limit]]


def retrieve(query, limit=3):
    idx = _corpus_index()
    rows, texts, docs = idx["rows"], idx["texts"], idx["docs"]
    lexical = ranked_matches(query, rows, docs)
    # Require a lexical anchor to reduce unrelated matches from the small corpus.
    if not lexical:
        return []
    dense = semantic.scores(query, texts)
    if not dense:
        dense = ngram_scores_cached(query, idx)
    order = sorted(range(len(rows)), key=lambda i: -dense[i])
    positions = {rows[i]["id"]: pos for pos, i in enumerate(order,1)}
    fused = [(1.5/(60+rank) + 1/(60+positions[r["id"]]), r) for rank, (_, r) in enumerate(lexical,1)]
    return [r for score,r in sorted(fused,key=lambda pair:-pair[0])[:limit]]


def verify_citations(claim_text, refs):
    """Verify every citation ID exists in corpus and shares lexical/concept overlap with claim."""
    by_id = {r["id"]: r for r in corpus()}
    claim_toks = set(tokens(claim_text))
    verified = []
    for ref in refs:
        rid = ref.get("id")
        canonical = by_id.get(rid)
        if not canonical:
            verified.append({"id": rid, "span_verified": False, "fabricated": True, "reason": "Citation ID not found in corpus."})
            continue
        ref_toks = set(tokens(" ".join([canonical["span"], canonical["concept"], canonical.get("iast", ""), canonical.get("hi", ""), *canonical["terms"]])))
        overlap = sorted(claim_toks & ref_toks)
        exact_span = canonical["span"] == ref.get("span", canonical["span"])
        verified.append({
            "id": rid,
            "span_verified": bool(exact_span and overlap),
            "fabricated": False,
            "overlap_terms": overlap[:6],
            "reason": "Exact corpus span verified." if (exact_span and overlap) else "Weak lexical overlap; clinician must confirm.",
        })
    return verified


BOUNDARY = "SandhiTrack can look up wording in its classical source collection. A qualified clinician must review questions about diagnosis, treatment, dosing or safety."
# Positive interface boundary: lookup may only emit corpus spans, even for missed patterns.
ADVICE = re.compile(r"\b(dos(?:e|age|ing)|prescrib\w*|diagnos\w*|should|recommend\w*|contraindicat\w*|pregnan\w*|pediatric|paediatric|child\w*|interact\w*|how much|how many|safe|take|cure|treat\w*|anupana|seasonal)\b|खुराक|दवा|बच्च|गर्भ|मात्रा|इलाज|लेना", re.I)


def lookup(query):
    if ADVICE.search(query):
        return {"status": "boundary", "message": BOUNDARY, "passages": []}
    hits = retrieve(query)
    return {"status": "found" if hits else "abstained", "passages": hits,
            "message": "" if hits else "No matching passage in this collection."}
