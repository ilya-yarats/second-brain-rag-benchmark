"""Compact, answer-first JSON grammar for the separate Qwen decoding control.

Match bytes, not individually decoded tokens: one token can span multiple
fields or end inside a UTF-8 character. The caller's generation limit still
applies. A length stop never triggers completion or repair here.
"""
from collections import defaultdict
from functools import cache, lru_cache


def _grammar():
    edges = defaultdict(dict)

    def link(start, choices, end):
        edges[start].update(dict.fromkeys(choices, end))

    def literal(start, text, end):
        for byte in text[:-1]:
            following = object()
            edges[start][byte] = following
            start = following
        edges[start][text[-1]] = end

    literal("start", b'{"answer":', "choice")
    literal("choice", b'null,"source":null}', "done")
    literal("choice", b'"', "empty")
    link("text", range(32, 128), "text")
    literal("text", b'","source":', "id")
    link("id", b"12345", "close")
    literal("close", b"}", "done")

    # UTF-8 scalar values only. The exceptional second-byte ranges rule out
    # overlong encodings, lone surrogates and values above U+10FFFF.
    for lead, end in [(range(0xC2, 0xE0), 1), (range(0xE0, 0xF0), 2),
                      (range(0xF0, 0xF5), 3)]:
        link("text", lead, end)
        link(end, range(0x80, 0xC0), end - 1 if end > 1 else "text")
    for lead, low, high, end in [(0xE0, 0xA0, 0xC0, 1), (0xED, 0x80, 0xA0, 1),
                                 (0xF0, 0x90, 0xC0, 2), (0xF4, 0x80, 0x90, 2)]:
        link("text", [lead], lead)
        link(lead, range(low, high), end)

    # Escaped non-BMP characters require a high and low surrogate together.
    literal("text", b"\\", "escape")
    link("escape", b'"\\/bfnrt', "text")
    literal("escape", b"u", "unicode")
    digits = b"0123456789abcdefABCDEF"
    link("unicode", digits, "hex3")
    link("unicode", b"dD", "d")
    link("d", b"01234567", "hex2")
    link("d", b"89aAbB", "high2")
    link("high2", digits, "high1")
    link("high1", digits, "low")
    literal("low", b"\\u", "low_d")
    link("low_d", b"dD", "low_hex")
    link("low_hex", b"cdefCDEF", "hex2")
    link("hex3", digits, "hex2")
    link("hex2", digits, "hex1")
    link("hex1", digits, "text")

    # Before the first non-blank character, copy just the paths that decode
    # to whitespace and return them to the state that cannot close a string.
    edges["empty"] = edges["text"].copy()
    del edges["empty"][ord('"')]

    def blank(raw):
        state = "empty"
        for byte in raw[:-1]:
            branch = (state, byte)
            if branch not in edges:
                edges[branch] = edges[edges[state][byte]].copy()
                edges[state][byte] = branch
            state = branch
        edges[state][raw[-1]] = "empty"

    for escape in (br"\f", br"\n", br"\r", br"\t"):
        blank(escape)
    for cp in range(0x3001):  # U+3000 is the last Unicode whitespace.
        if chr(cp).isspace():
            if cp >= 32:
                blank(chr(cp).encode())
            blank(f"\\u{cp:04x}".encode())
            blank(f"\\u{cp:04X}".encode())
    return edges


_EDGES = _grammar()


def _advance(state, raw):
    for byte in raw:
        state = _EDGES[state].get(byte)
        if state is None:
            break
    return state


@lru_cache(maxsize=2)
def _compile(tokenizer):
    import mlx.core as mx
    from mlx_lm.tokenizer_utils import BPEStreamingDetokenizer

    decoder = tokenizer.detokenizer
    if not isinstance(decoder, BPEStreamingDetokenizer) or decoder.clean_spaces:
        raise ValueError("Expected the pinned byte-level Qwen tokenizer")
    # Use the pinned runtime's own inverse mapping. Added chat tokens and
    # padding rows in the model logits have no ordinary text transition.
    vocab = [bytes(decoder._byte_decoder[c] for c in piece)
             for piece in decoder.tokenmap[:tokenizer.vocab_size]]
    eos = frozenset(tokenizer.eos_token_ids)
    if not eos or min(eos) < len(vocab):
        raise ValueError("Expected dedicated Qwen stop tokens")
    groups = defaultdict(list)
    for i, raw in enumerate(vocab):
        groups[raw[0]].append(i)

    @cache
    def mask(state, width):
        if max(eos) >= width:
            raise ValueError("Missing stop token in logits")
        allowed = bytearray(width)
        if state == "done":
            for i in eos:
                allowed[i] = 1
        else:
            for first in _EDGES[state]:
                for i in groups[first]:
                    if _advance(state, vocab[i]) is not None:
                        allowed[i] = 1
        if not any(allowed):
            raise ValueError("No legal continuation in the tokenizer")
        return mx.array(allowed, dtype=mx.bool_)

    return vocab, eos, mask


def make_processor(tokenizer):
    """Return a fresh MLX-LM 0.31.3 logits processor for one non-speculative sample."""
    import mlx.core as mx

    vocab, eos, mask = _compile(tokenizer)
    state, previous = "start", None

    def process(tokens, logits):
        nonlocal state, previous
        if tokens.ndim != 1 or logits.ndim != 2 or logits.shape[0] != 1:
            raise ValueError("Expected one sample per processor")
        # The first call contains the prompt tail. Each later call appends one
        # token. MLX-LM computes one extra step even when that token was EOS.
        if previous is not None:
            if len(tokens) != previous + 1:
                raise ValueError("Expected an incremental token stream")
            i = tokens[-1].item()
            if 0 <= i < len(vocab):
                state = _advance(state, vocab[i])
            elif state != "done" or i not in eos:
                raise ValueError("Unexpected token outside text vocabulary")
            if state is None:
                raise ValueError("Generated token violated the JSON grammar")
        previous = len(tokens)
        return mx.where(mask(state, logits.shape[-1]), logits, -float("inf"))

    return process
