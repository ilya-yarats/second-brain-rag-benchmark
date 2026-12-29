"""Local numerical QA. Inputs are the question and retrieved public text only."""
import re
from collections import Counter

import pointer_run
import posthoc_run as link
import prose_rules
import reader
from benchmark import normalize
from example_run import contains
from meaning_run import APPLIES
from passage_run import sentences

ARMS = ('base', 'linked', 'checked', 'prepared', 'combined')
THRESHOLD = -15.7578125  # Experiment 12, all canonical first/plain prompts only.
VALUE = re.compile(r'\b([1-9]\d*)\s+([A-Za-z]+)\b')
ISO = re.compile(r'\b\d{4}-\d{2}-\d{2}\b')


def title_pairs(text):
    words = normalize(text).split()
    return {(a, b) for a, b in zip(words, words[1:]) if not {a, b} & link.STOP}


def scope(docs, context, query):
    """Prefer phrases shared across titles and the request. Never inspect note IDs for clues."""
    pairs = title_pairs(query)
    hits = {k: pairs & title_pairs(docs[k]['title']) for k in context}
    tokens = re.findall(r"[\w-]+", query)
    names = {(a.casefold(), b.casefold()) for a, b in zip(tokens, tokens[1:])
             if a[0].isupper() and b[0].isupper()}
    if any(v & names for v in hits.values()):
        hits = {k: v & names for k, v in hits.items()}
    freq = Counter(pair for matches in hits.values() for pair in matches)
    repeated = {key for key, n in freq.items() if n > 1}
    return [k for k in context if hits[k] & (repeated or pairs)]


def assignment(docs, visible, query):
    """Look for an independent assignment distinguishing two rows in a lookup."""
    ignored = link.terms(query)
    matches = set()
    unresolved = False
    for k in visible:
        rows = sentences(docs[k])
        if len(rows) != 2:
            continue
        values = [VALUE.search(t) for t in rows]
        if not all(values) or values[0][2].casefold() != values[1][2].casefold():
            continue
        unresolved = True
        cues = [link.terms(t) - ignored for t in rows]
        for other in visible:
            if other == k:
                continue
            for body in sentences(docs[other]):
                if VALUE.search(body):
                    continue
                scores = [len((c - cues[1-i]) & link.terms(body)) for i, c in enumerate(cues)]
                if scores[0] != scores[1]:
                    matches.add((k, other, rows[scores.index(max(scores))]))
    if len(matches) == 1:
        return matches.pop(), False
    return None, unresolved


def prepare(docs, context, query):
    visible = scope(docs, context, query)
    reason = None if visible else 'scope'
    stamp = ISO.search(query)
    if visible and stamp:
        periods = {k: prose_rules.cues(docs[k]['body']) for k in visible}
        active = prose_rules.choose(periods, stamp[0])
        visible = [active] if active else []
        reason = None if active else 'date'
    selected = {k: docs[k] for k in visible}
    bridge, ambiguous = assignment(docs, visible, query)
    if bridge:
        rule, other, line = bridge
        selected[rule] = docs[rule] | dict(body=line)
    return dict(visible=visible, docs=selected, bridge=bridge, ambiguous=ambiguous, reason=reason)


def prompts(docs, context, query, plan):
    base = reader.prompt(docs, context, query)
    if not plan['visible']:
        return base, None, []
    focused, lookup = pointer_run.prompt(plan['docs'], plan['visible'], query, 'sentences')
    return base, focused, lookup


def result(raw, text, cited, reason):
    return dict(raw=raw, text=text, cited=sorted(set(cited)), reason=reason)


def withhold(raw, reason):
    return result(raw, 'UNKNOWN', [], reason)


def select(raw, query, docs, visible, lookup=None):
    text, cited = reader.parse(raw, lookup or visible)
    if lookup:
        cited = {s.split('.')[0] for s in cited}
    original = result(raw, text, cited, 'model')
    if not link.eligible(text):
        return original, original
    _, chosen = link.select(query, text, *link.visible(docs, visible))
    return original, result(raw, text, [s.split('.')[0] for s in chosen], 'relink')


def probe(query, assignment_text, sentence):
    masked = re.sub(r'\d+', '[amount]', sentence)
    body = f'Question: {query}\nAssignment: {assignment_text}\nRule: {masked}\nDoes this rule apply?'
    return [dict(role='system', content=APPLIES), dict(role='user', content=body)]


def check(draft, query, plan):
    """Only approve a copied quantity when its provenance is unique in eligible evidence."""
    raw, text = draft['raw'], draft['text']
    if plan['reason']:
        return withhold(raw, plan['reason']), []
    if normalize(text) == 'unknown':
        return withhold(raw, 'reader_unknown'), []
    if not re.fullmatch(r'[1-9]\d* [a-z]+(?: [a-z]+){0,3}', normalize(text)):
        return withhold(raw, 'format'), []
    if plan['ambiguous']:
        return withhold(raw, 'bridge'), []
    docs = plan['docs']
    facts = [(k, body) for k in docs for body in sentences(docs[k])]
    anchors = [(k, body) for k, body in facts if contains(body, text)]
    if not anchors:
        return withhold(raw, 'span'), []
    if len(anchors) != 1:
        return withhold(raw, 'scope'), []
    k, anchor = anchors[0]
    if k not in draft['cited']:
        return withhold(raw, 'span'), []
    sources = [k]
    assignment_text = query
    if plan['bridge']:
        rule, other, line = plan['bridge']
        if rule != k or anchor != line:
            return withhold(raw, 'bridge'), []
        sources.append(other)
        assignment_text = docs[other]['body']
    number, unit, *_ = normalize(text).split()
    competing = []
    for _, body in facts:
        if any(m[1] != number and m[2].casefold() == unit for m in VALUE.finditer(body)):
            competing.append(body)
    if competing:
        probes = [probe(query, assignment_text, s) for s in [anchor, *competing]]
        return withhold(raw, 'conflict'), probes
    return result(raw, text, sources, 'accepted'), []


def decide(docs, context, query, base, prepared, plan, lookup):
    original, linked = select(base, query, docs, context)
    checked, _ = check(linked, query, plan)
    if plan['reason']:
        draft = withhold(None, plan['reason'])
    else:
        _, draft = select(prepared, query, plan['docs'], plan['visible'], lookup)
    combined, probes = check(draft, query, plan)
    return dict(base=original, linked=linked, checked=checked,
                prepared=draft, combined=combined), probes


def relaxed(arms, scores, plan):
    """Secondary: relax only the same-unit veto, without using the gold or case type."""
    if scores and scores[0] > THRESHOLD and all(v <= THRESHOLD for v in scores[1:]):
        draft = arms['prepared']
        ids = [k for k, d in plan['docs'].items() if contains(d['body'], draft['text'])]
        if plan['bridge']:
            ids.append(plan['bridge'][1])
        return result(draft['raw'], draft['text'], ids, 'relaxed')
    return arms['combined']
