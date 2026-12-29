"""English date candidates and eligibility rules, isolated from fixtures and answer keys."""
import calendar
import re
from datetime import date, timedelta

MONTHS = {name.lower(): i for names in (calendar.month_name, calendar.month_abbr)
          for i, name in enumerate(names) if i}
MONTHS['sept'] = 9
MON = r'(?:'+'|'.join(sorted(MONTHS, key=len, reverse=True))+r')\.?'
DAY = r'\d{1,2}(?:st|nd|rd|th)?'
YEAR = r'(?:19|20)\d\d'
ISO = r'\d{4}-\d{2}-\d{2}'
SEP = r'(?:\s+(?:to|through|until)\s+|\s*[-–—]\s*)'
PART = rf'(?:{MON}\s+{DAY}|{DAY}\s+{MON})'
FULL = re.compile(rf'\b(?:{ISO}|{PART},?\s+{YEAR})\b', re.I)
CANDIDATE = re.compile(rf'\b(?:{ISO}|{PART}(?:,?\s+{YEAR})?)\b', re.I)
SHORT = re.compile(rf'\b(?:(?P<left>{MON})\s+)?(?P<d1>{DAY})(?P<sep>{SEP})(?P<d2>{DAY})'
                   rf'(?:\s+(?P<right>{MON}))?,?\s+(?P<year>{YEAR})\b', re.I)
INACTIVE = re.compile(r'\b(?:draft|propos\w*|cancel\w*|rejected|tentative|pending|unapproved|'
                      r'never (?:took|went|came)|did not (?:pass|take|go)|not adopted|vetoed|'
                      r'called off|never approved|would (?:run|have)|awaiting approval)\b', re.I)
START = re.compile(r'\b(?:from|begin(?:s|ning)?|start(?:s|ing|ed)?|took effect|effective|'
                   r'in force|in effect|on or after|came into (?:effect|force)|kicked in|'
                   r'first day|applies|applied|introduce[d]?|went into effect)\b', re.I)
END = re.compile(r'\b(?:through|last day|final day|ends?|ending|ended|before|'
                 r'up to but not including|stop(?:s|ped)?|ran out|expire[ds]?)\b', re.I)
JOIN = re.compile(r'\s*(?:through|to|[-–—]|until|up to but not including|'
                  r'(?:and |but )?before|(?:and )?ending(?: on)?|and)\s*', re.I)
ADMIN = re.compile(r'\b(?:filed|published|approved|scanned|printed|signed|met|edited|updated|'
                   r'archived|written|reprinted|reviewed|issued a copy)\b', re.I)


def as_date(text, default_year=None):
    if re.fullmatch(ISO, text):
        return date.fromisoformat(text)
    month = re.search(MON, text, re.I)[0].lower().rstrip('.')
    numbers = [int(n) for n in re.findall(r'\d+', text)]
    return date(numbers[1] if len(numbers)>1 else default_year, MONTHS[month], numbers[0])


def period(start, end):
    return [start.isoformat(), end.isoformat()] if start <= end else None


def first(body):
    """Deliberately naive control. Read the first two fully specified dates in print order."""
    dates = list(FULL.finditer(body))
    if len(dates) < 2:
        return None
    try:
        return period(as_date(dates[0][0]), as_date(dates[1][0]))
    except ValueError:
        return None


def expand(m):
    month = m['left'] or m['right']
    if not month or (m['left'] and m['right']):
        return m[0]
    return f"{month} {m['d1']}, {m['year']}{m['sep']}{month} {m['d2']}, {m['year']}"


def candidates(body):
    """Return possible intervals with local language cues. Never infer a missing year across sentences."""
    body = SHORT.sub(expand, body)
    hits = list(CANDIDATE.finditer(body))
    for index, (a, b) in enumerate(zip(hits, hits[1:])):
        prefix = body[hits[index-1].end() if index else 0:a.start()]
        prefix = re.split(r'[.!?]\s+', prefix)[-1]
        between = body[a.end():b.start()]
        after = body[b.end():b.end()+36]
        joined = JOIN.fullmatch(between.strip(' ,')) is not None
        if not FULL.fullmatch(b[0]) or (not FULL.fullmatch(a[0]) and not joined):
            continue
        try:
            end = as_date(b[0])
            start = as_date(a[0], end.year)
        except ValueError:
            continue
        exclusive = (re.search(r'\b(?:before|not including)\s*$', between, re.I) or
                     re.match(r'[\s,(]*(?:exclusive|excluded|not inclusive)\b', after, re.I))
        if re.search(r'\buntil\b', between, re.I) and not exclusive:
            continue
        if exclusive and end == date.min:
            continue
        if exclusive:
            end -= timedelta(days=1)
        result = period(start, end)
        if not result:
            continue
        leading = bool(START.search(prefix))
        ending = bool(END.search(between))
        plain_range = joined and between.strip().lower() != 'and'
        admin = ADMIN.search(prefix) and not leading
        if admin or (ADMIN.search(between) and not ending):
            continue
        anchored = (leading and (ending or joined)) or (plain_range and ending)
        yield result, anchored


def cues(body, fallback=None):
    """Prefer a unique anchored time range. A fallback must independently match the prose dates."""
    if INACTIVE.search(body):
        return None
    pairs = list(candidates(body))
    strong = {tuple(p) for p, anchor in pairs if anchor}
    if strong:
        return list(next(iter(strong))) if len(strong)==1 else None
    if fallback and any(p==fallback for p,_ in pairs):
        return fallback
    return None


def parse_period(raw, strict=False):
    """Return prediction and format validity separately so invalid output cannot earn abstention."""
    if raw.strip() == 'UNKNOWN':
        return None, True
    sep = r' to ' if strict else r'(?:\s+to\s+|\s+|\s*[,–—]\s*|\s+-\s+)'
    matched = re.fullmatch(rf'({ISO}){sep}({ISO})', raw.strip())
    if matched:
        try:
            predicted = period(*(date.fromisoformat(v) for v in matched.groups()))
            if predicted:
                return predicted, True
        except ValueError:
            pass
    return None, False


def choose(periods, stamp):
    """Missing intervals do not certify inactivity. Require all candidates to be resolved."""
    if not periods or any(p is None for p in periods.values()):
        return None
    winners = [i for i,(a,b) in periods.items() if a <= stamp <= b]
    return winners[0] if len(winners)==1 else None


def parse_choice(raw, ranks):
    if raw.strip() == 'UNKNOWN':
        return None
    hit = re.fullmatch(r'\[(\d+)\]', raw.strip())
    return int(hit[1]) if hit and int(hit[1]) in ranks else -1
