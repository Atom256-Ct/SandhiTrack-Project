"""Small, offline BM25 index. Return verbatim records, never generated references."""
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STOP = set("a an and are as at by for from in is it of on or the to with which what passage mentions my about these this".split())


def tokens(text):
    normalized = unicodedata.normalize("NFC", text.casefold())
    # Keep Devanagari combining marks attached to their base characters.
    words = "".join(c if c.isalnum() or unicodedata.category(c).startswith("M") else " " for c in normalized).split()
    return [w for w in words if w not in STOP]


def corpus():
    return json.loads((ROOT / "data/passages.json").read_text(encoding="utf-8-sig"))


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
    rows = corpus()
    docs = [Counter(tokens(" ".join([r["span"], r["concept"], *r["terms"]]))) for r in rows]
    return rank(query, rows, docs, limit)


class DraftIndex:
    """Read-only drafting examples and edition excerpts. Both stay on this device."""
    def __init__(self):
        self.examples = json.loads((ROOT / "data/drafting_examples.json").read_text(encoding="utf-8"))
        self.example_docs = [Counter(tokens(r["text"])) for r in self.examples]
        self.passages = corpus()
        self.passage_docs = [Counter(tokens(" ".join([r["span"], r["concept"], *r["terms"]]))) for r in self.passages]

    def context(self, note):
        examples = rank(note, self.examples, self.example_docs, len(self.examples))
        lines = {}
        for row in examples:
            lines.setdefault(row["role"], row["text"])
        hits = [] if ADVICE.search(note) else rank(note, self.passages, self.passage_docs, 1)
        return lines, hits

    def role_evidence(self, text):
        """Compare one note span with the strongest matching example of each role."""
        scores = {}
        for score,row in ranked_matches(text,self.examples,self.example_docs):
            scores.setdefault(row["role"],score)
        return scores


BOUNDARY = "SandhiTrack can look up wording in its classical source collection. A qualified clinician must review questions about diagnosis, treatment, dosing or safety."
# Positive interface boundary: lookup may only emit corpus spans, even for missed patterns.
ADVICE = re.compile(r"\b(dos(?:e|age|ing)|prescrib\w*|diagnos\w*|should|recommend\w*|contraindicat\w*|pregnan\w*|pediatric|paediatric|child\w*|interact\w*|how much|how many|safe|take|cure|treat\w*|anupana|seasonal)\b|खुराक|दवा|बच्च|गर्भ|मात्रा|इलाज|लेना", re.I)


def lookup(query):
    if ADVICE.search(query):
        return {"status": "boundary", "message": BOUNDARY, "passages": []}
    hits = retrieve(query)
    return {"status": "found" if hits else "abstained", "passages": hits,
            "message": "" if hits else "No matching passage in this collection."}
