"""Two local readers behind one citation policy. No answer key at runtime."""

import json
import os
import re
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from dataio import DATA, validate
from models import FILES, verify
from reader import parse, prompt
from search import methods, words
from service.download import prepare

REASONS = {
    "no_answer": "The reader found insufficient evidence in these notes.",
    "missing_citation": "The reader returned an answer without a source.",
    "invalid_citation": "The reader cited a note outside the retrieved set.",
    "missing_span": "The proposed answer does not appear in the cited notes.",
}


def check_evidence(answer, cited, context, docs):
    """A necessary condition for this extractive task, not a factuality score."""
    if not answer.strip() or answer.strip().upper() == "UNKNOWN":
        return "no_answer"
    if not cited:
        return "missing_citation"
    if not cited.issubset(context):
        return "invalid_citation"
    # Avoid matching "7" inside "17". A bridge note need not contain the answer.
    span = re.compile(r"(?<!\w)" + re.escape(answer.strip()) + r"(?!\w)", re.IGNORECASE)
    if not any(span.search(docs[key]["body"]) for key in cited):
        return "missing_span"
    return "supported"


def linked_pair(question, context, docs, min_terms=2):
    """Find an explicit link that joins two distinct parts of the question.

    Each end must add query terms the other lacks. They must share a phrase
    absent from the question, e.g. an environment name bridging two policies.
    """
    noise = {
        "what",
        "which",
        "where",
        "when",
        "with",
        "that",
        "this",
        "from",
        "have",
        "does",
        "were",
        "will",
        "their",
        "into",
        "under",
        "after",
    }

    def features(text):
        tokens = words(text)
        terms = {t for t in tokens if len(t) >= 4 and t not in noise}
        phrases = {(x, y) for x, y in zip(tokens, tokens[1:]) if x in terms and y in terms}
        return terms, phrases

    query, _ = features(question)
    fields = {k: features(docs[k]["title"] + " " + docs[k]["body"]) for k in context}
    matches = []
    for i, a in enumerate(context):
        for b in context[i + 1 :]:
            if b not in docs[a]["links"] and a not in docs[b]["links"]:
                continue
            left, left_pairs = fields[a]
            right, right_pairs = fields[b]
            if min(len(query & (left - right)), len(query & (right - left))) < min_terms:
                continue
            if any(x not in query and y not in query for x, y in left_pairs & right_pairs):
                matches.append((a, b))
    return matches[0] if len(matches) == 1 else None


class Extractive:
    name = "TinyRoBERTa SQuAD2 · INT8"

    def __init__(self, root):
        pairing = os.getenv("SB_PAIRING", "conservative")
        if pairing not in {"off", "loose", "conservative"}:
            raise ValueError("SB_PAIRING must be off, loose or conservative")
        self.min_terms = {"off": 0, "loose": 1, "conservative": 2}[pairing]
        self.retriever = {
            "off": "BM25",
            "loose": "BM25 + loose pairs",
            "conservative": "BM25 + linked pairs",
        }[pairing]
        prepare(root)
        self.tokenizer = Tokenizer.from_file(str(root / "qa/tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=384, strategy="only_first")
        self.tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(root / "qa/onnx/model_quantized.onnx"), opts, providers=["CPUExecutionProvider"]
        )

    def read(self, question, context, docs):
        # Batch the passages and compare each candidate to its own no-answer
        # score at position zero. Raw scores are not calibrated probabilities.
        pair = linked_pair(question, context, docs, self.min_terms) if self.min_terms else None
        groups = [[key] for key in context if not pair or key not in pair]
        if pair:
            groups.append(pair)
        texts = ["\n".join(docs[key]["body"] for key in group) for group in groups]
        tokens = self.tokenizer.encode_batch([(question, text) for text in texts])
        inputs = {
            "input_ids": np.asarray([t.ids for t in tokens], dtype=np.int64),
            "attention_mask": np.asarray([t.attention_mask for t in tokens], dtype=np.int64),
        }
        starts, ends = self.session.run(["start_logits", "end_logits"], inputs)
        best, answer, cited = 0.0, "", set()
        for group, text, enc, start, end in zip(groups, texts, tokens, starts, ends):
            positions = [i for i, seq in enumerate(enc.sequence_ids) if seq == 1]
            if not positions:
                continue
            offsets = enc.offsets
            null = start[0] + end[0]
            for i in positions:
                j = i + int(np.argmax(end[i : min(i + 24, positions[-1] + 1)]))
                margin = float(start[i] + end[j] - null)
                candidate = text[offsets[i][0] : offsets[j][1]].strip()
                if margin > best and candidate:
                    best, answer, cited = margin, candidate, set(group)
        return answer, cited


class Generative:
    name = "Qwen2.5 1.5B · MLX 4-bit"
    retriever = "BM25 + MiniLM + links"

    def __init__(self, root):
        from mlx_lm import generate, load
        from mlx_lm.sample_utils import make_sampler

        self.model, self.tokenizer = load(str(root / "reader"))
        self.generate = generate
        self.sampler = make_sampler(temp=0)

    def read(self, question, context, docs):
        text = self.tokenizer.apply_chat_template(
            prompt(docs, context, question), tokenize=False, add_generation_prompt=True
        )
        output = self.generate(
            self.model,
            self.tokenizer,
            prompt=text,
            max_tokens=32,
            sampler=self.sampler,
            verbose=False,
        )
        return parse(output, context)


class Engine:
    def __init__(self):
        self.docs, _ = validate(json.loads((DATA / "notes.json").read_text()), [])
        root = Path(os.getenv("SB_MODELS", "models"))
        self.mode = os.getenv("SB_MODE", "extractive")
        if self.mode == "extractive":
            self.reader = Extractive(root)
            self.rank = methods(self.docs)["bm25"]
        elif self.mode == "generative":
            for name in FILES:
                verify(root / name, name)
            self.reader = Generative(root)
            self.rank = methods(self.docs, root / "dense")["graph_fusion"]
        else:
            raise ValueError("SB_MODE must be extractive or generative")
        # Make readiness reflect a usable runtime, including any lazy weights.
        self.reader.read("What is the subject of the first note?", list(self.docs)[:5], self.docs)

    def ask(self, question, stage):
        with stage("retrieval"):
            context = self.rank(question)[:5]
        with stage("generation"):
            answer, cited = self.reader.read(question, context, self.docs)
        with stage("verification"):
            check = check_evidence(answer, cited, context, self.docs)
            accepted = check == "supported"
            sources = [
                dict(
                    id=key,
                    title=self.docs[key]["title"],
                    body=self.docs[key]["body"],
                    cited=accepted and key in cited,
                )
                for key in context
            ]
        return dict(
            status="answered" if accepted else "abstained",
            answer=answer if accepted else None,
            reason=REASONS.get(check),
            sources=sources,
        ), check
