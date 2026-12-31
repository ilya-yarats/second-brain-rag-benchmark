"""Deterministic sentence candidates for English, token-spaced NQ paragraphs."""

import re

_CLOSERS = "'\"’”)]}"
_ABBREVIATIONS = frozenset(
    "dr mr mrs ms prof st jr sr bros co ltd inc vol no lit fig vs etc e.g i.e s".split()
)


def _boundary(words: list[str], i: int, end: int) -> bool:
    """Inspect punctuation at i and the next word after trailing quotes at end."""
    token = words[i].rstrip(_CLOSERS)
    following = words[end]
    if following in {",", ";", ":", ".", "!", "?"}:
        return False
    if token.endswith("..."):
        return following[0].isupper()
    if token.endswith(("!", "?")):
        # A title or quotation can be followed by a conjunction or attribution.
        return not following[0].islower()

    stem = token[:-1] or (words[i - 1] if i else "")
    if stem.lower() in _ABBREVIATIONS or re.fullmatch(r"(?:[A-Za-z]\.)+[A-Za-z]", stem):
        return False
    if re.fullmatch(r"[A-Z]", stem) and following[0].isupper():
        # An initial before a surname or another initial, versus a sentence starter.
        return following in {"I", "It", "He", "She", "They", "The", "Their", "This", "That"}
    if following.isdigit() and (token == "-." or words[end + 1:end + 2] == ["-."]):
        return False  # Token-spaced fractional range, e.g. . 15 -. 25 mm
    if token != "." and following.lower() in {"exe", "com", "org", "net"}:
        return False
    return True


def spans(body: str) -> list[list[int]]:
    """Return half-open Python string offsets, preserving every non-space character.

    Abbreviations, quotations and ellipses have ambiguous readings. These are
    rule-based units for citation, not annotated sentence boundaries.
    """
    matches = list(re.finditer(r"\S+", body))
    words = [m.group() for m in matches]
    result = []
    start = 0
    for i, word in enumerate(words):
        if not word.rstrip(_CLOSERS).endswith((".", "!", "?")):
            continue
        end = i + 1
        while end < len(words) and not words[end].strip(_CLOSERS):
            end += 1
        if end < len(words) and _boundary(words, i, end):
            result.append([matches[start].start(), matches[end - 1].end()])
            start = end
    if start < len(matches):
        result.append([matches[start].start(), matches[-1].end()])
    return result
