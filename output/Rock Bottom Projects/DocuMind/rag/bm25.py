"""
BM25 keyword search, implemented from scratch.

BM25 is the ranking function behind classic search engines (Elasticsearch,
Lucene). It rewards chunks that contain the exact query words, especially
rare words, while penalising very long chunks. It complements semantic
search, which can miss exact terms such as names, codes or formulas.

score(D, Q) = sum over q in Q of
    IDF(q) * f(q, D) * (k1 + 1) / (f(q, D) + k1 * (1 - b + b * |D| / avgdl))
"""

import math
import re
from collections import Counter

STOPWORDS = set(
    "a an the is are was were be been of to in on for and or not with as by at "
    "from this that these those it its what which who whom how why when where "
    "do does did can could should would will shall may might i you he she we they".split()
)


def tokenize(text: str):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOPWORDS]


class BM25:
    def __init__(self, documents, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [tokenize(d) for d in documents]
        self.doc_len = [len(d) for d in self.docs]
        self.avgdl = sum(self.doc_len) / max(len(self.docs), 1)
        self.tf = [Counter(d) for d in self.docs]
        df = Counter()
        for d in self.docs:
            df.update(set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: str):
        q = tokenize(query)
        result = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            for term in q:
                if term not in tf:
                    continue
                f = tf[term]
                denom = f + self.k1 * (1 - self.b + self.b * self.doc_len[i] / (self.avgdl or 1))
                s += self.idf.get(term, 0.0) * f * (self.k1 + 1) / denom
            result.append(s)
        return result

    def search(self, query: str, k: int = 5):
        s = self.scores(query)
        ranked = sorted(range(len(s)), key=lambda i: -s[i])[:k]
        return [(i, s[i]) for i in ranked if s[i] > 0]
