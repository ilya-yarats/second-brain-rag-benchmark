"""Retrievers see the question and linked notes only. All scores are higher-is-better."""
import math
import re
import unicodedata
from collections import Counter


def words(text):
    return re.findall(r"[\w-]+", unicodedata.normalize("NFC", text).casefold())


def term_sum(values):
    """Match the frozen Python 3.11 run, adding each score in query order.

    Built-in float summation changed in 3.12. A one-ulp change can turn a
    near tie into a tie and change the document-ID tie break on replay.
    """
    total = 0.0
    for value in values:
        total += value
    return total


def ranked(scores):
    return sorted(scores, key=lambda key: (-scores[key], key))


def fuse(*rankings, k=60):
    scores = Counter()
    for ranking in rankings:
        for rank, key in enumerate(ranking, 1):
            scores[key] += 1 / (k + rank)
    return ranked(scores)


def expand(scores, links, strength=0.35):
    """One outgoing hop. Do not expand newly promoted neighbors."""
    adjusted = scores.copy()
    for key in ranked(scores)[:2]:
        for neighbor in links[key]:
            adjusted[neighbor] += strength * scores[key] / len(links[key])
    return adjusted


class Index:
    def __init__(self, docs):
        self.links = {k: d["links"] for k, d in docs.items()}
        self.titles = {k: d["title"].casefold() for k, d in docs.items()}
        self.text = {k: (d["title"] + "\n" + d["body"]).casefold() for k, d in docs.items()}
        self.tf = {k: Counter(words(t)) for k, t in self.text.items()}
        self.lengths = {k: sum(v.values()) for k, v in self.tf.items()}
        self.avg = sum(self.lengths.values()) / len(docs)
        df = Counter(term for counts in self.tf.values() for term in counts)
        self.idf = {t: math.log(1 + (len(docs) - n + 0.5) / (n + 0.5)) for t, n in df.items()}

    def logtf(self, query):
        terms = words(query)
        return ranked({k: term_sum(1 + math.log(tf[t]) for t in terms if tf[t])
                       for k, tf in self.tf.items()})

    def bm25(self, query):
        k1, b = 1.2, 0.75
        terms = words(query)
        def score(key, tf):
            norm = k1 * (1 - b + b * self.lengths[key] / self.avg)
            return term_sum(self.idf[t] * tf[t] * (1 + k1) / (tf[t] + norm) for t in terms if tf[t])
        return ranked({k: score(k, tf) for k, tf in self.tf.items()})

    def lexical(self, query, linked=False):
        terms = words(query)
        scores = {k: sum(6 * (t in self.titles[k]) + min(3, text.count(t))
                         for t in terms) for k, text in self.text.items()}
        return ranked(expand(scores, self.links) if linked else scores)


class Dense:
    """MiniLM on CPU, mean pooling over non-padding tokens, L2 normalization."""
    def __init__(self, docs, path):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.np = np
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1
        self.model = ort.InferenceSession(str(path / 'onnx/model.onnx'), opts,
                                          providers=['CPUExecutionProvider'])
        self.tok = Tokenizer.from_file(str(path / 'tokenizer.json'))
        self.tok.enable_padding()
        self.tok.enable_truncation(max_length=256)
        self.keys = sorted(docs)
        self.matrix = self.encode([docs[k]['title'] + '\n' + docs[k]['body'] for k in self.keys])

    def encode(self, texts):
        np = self.np
        batch = self.tok.encode_batch(texts)
        ids = np.array([e.ids for e in batch], dtype=np.int64)
        mask = np.array([e.attention_mask for e in batch], dtype=np.int64)
        hidden = self.model.run(None, {'input_ids': ids, 'attention_mask': mask,
                                      'token_type_ids': np.zeros_like(ids)})[0]
        pooled = (hidden * mask[..., None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
        return pooled / np.linalg.norm(pooled, axis=1, keepdims=True).clip(min=1e-12)

    def search(self, query):
        return ranked(dict(zip(self.keys, self.matrix @ self.encode([query])[0])))


def methods(docs, dense_path=None):
    idx = Index(docs)
    variants = {'logtf': idx.logtf, 'bm25': idx.bm25, 'weighted': idx.lexical,
                'linked': lambda q: idx.lexical(q, True)}
    if dense_path:
        dense = Dense(docs, dense_path)
        variants.update(dense=dense.search,
                        fusion=lambda q: fuse(idx.bm25(q), dense.search(q)),
                        graph_fusion=lambda q: fuse(idx.bm25(q), dense.search(q), idx.lexical(q, True)))
    return variants
