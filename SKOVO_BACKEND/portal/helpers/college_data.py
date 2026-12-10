"""
Cleaning, categorising and de-duplicating college records.

One place for the rules, because three doors lead into the `colleges` table —
the PDF upload, the admin's Add / Edit form and an approved student request —
and a college must be judged "already listed" the same way at all of them.
"""
import re
import unicodedata
from difflib import SequenceMatcher

OWNERSHIPS = ('government', 'private')
TYPES = ('government', 'private', 'deemed', 'autonomous')

_EMPTY = {'', 'n/a', 'na', '-', '--', 'nil', 'none', 'null', 'not available'}
_NAME_MAX = 200


def text(value, limit=None):
    """A trimmed single-spaced string, or None for blanks and "N/A"."""
    if value is None:
        return None
    s = re.sub(r'\s+', ' ', str(value)).strip()
    if s.lower() in _EMPTY:
        return None
    return s[:limit] if limit else s


def _squash(value):
    s = unicodedata.normalize('NFKD', str(value or ''))
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace('&', ' and ')
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', s).split())


# "(CBIT)", "(M.V.S.R.)", "(Autonomous)" say nothing about identity. "(for Women)"
# does, so only short all-capital acronyms and "autonomous" are dropped.
_PAREN = re.compile(r'\(([^()]*)\)')


def _is_noise(inner):
    inner = inner.strip()
    if inner.lower() == 'autonomous':
        return True
    letters = re.sub(r'[^A-Za-z]', '', inner)
    return bool(letters) and letters.isupper() and len(letters) <= 10 and ' for ' not in inner.lower()


def name_key(name):
    """The form two spellings of one college name share."""
    s = _PAREN.sub(lambda m: ' ' if _is_noise(m.group(1)) else f' {m.group(1)} ', str(name or ''))
    words = _squash(s).split()
    if words[:1] == ['the']:
        words = words[1:]
    words = ['engineering' if w in ('engg', 'engineeering') else w for w in words]
    joined, initials = [], False
    for w in words:                           # "M.V.S.R." and "MVSR" are one word
        if len(w) == 1 and initials:
            joined[-1] += w
        else:
            joined.append(w)
        initials = len(w) == 1
    return ' '.join(joined)


def _compact(name):
    """name_key without spaces: "Vignana Jyothi" and "Vignanajyothi" agree."""
    return name_key(name).replace(' ', '')


def site_key(url):
    """The address two spellings of one college website share, or None for a
    blank or a government portal, which serves many colleges at once."""
    m = re.match(r'(?i)^\s*(?:https?://)?(?:www\.)?([^/?#\s:]+)(?::\d+)?([^?#\s]*)', str(url or ''))
    if not m or '.' not in m.group(1):
        return None
    host, path = m.group(1).lower(), m.group(2).lower()
    if host.endswith('.gov.in'):
        return None
    path = re.sub(r'/(index|home|default)\.[a-z]+$', '', path.rstrip('/')).rstrip('/')
    return host + path


# A name with one of these and a name without it are two institutions, however
# alike they look and whatever website they share.
_SETS_APART = {'women', 'womens', 'girls', 'boys', 'pharmacy', 'pharmaceutical', 'law', 'management',
               'nursing', 'dental', 'medical', 'education', 'polytechnic', 'university', 'pg'}
_CLOSE = 0.85


def close_names(a, b):
    """One name, allowing for a typo or a trailing place. Only for use beside
    other evidence: different colleges can read this alike."""
    ka, kb = name_key(a), name_key(b)
    if set(ka.split()) & _SETS_APART != set(kb.split()) & _SETS_APART:
        return False
    forms = []
    for name in (a, b):
        head = str(name or '').split(',')[0]
        forms.append({_compact(name)} | ({_compact(head)} if len(head.split()) >= 4 else set()))
    return any(SequenceMatcher(None, x, y, autojunk=False).ratio() >= _CLOSE
               for x in forms[0] for y in forms[1])


def acronyms(name):
    """The short forms a name is known by: "(CBIT)" → {'cbit'}."""
    return {_squash(m).replace(' ', '') for m in _PAREN.findall(str(name or ''))
            if _is_noise(m) and m.strip().lower() != 'autonomous'}


def _place(value):
    return _squash(value).replace(' ', '')


def same_location(a, b):
    """Could two records with the same name be the same campus?

    Identical names recur across towns ("Government Degree College"), so a
    different state, or a different district *and* city, makes them distinct.
    A blank on either side is not evidence of a difference.
    """
    sa, sb = _place(a.get('state')), _place(b.get('state'))
    if sa and sb and sa != sb:
        return False
    da, db_ = _place(a.get('district')), _place(b.get('district'))
    ca = _place(str(a.get('city') or '').split(',')[0])
    cb = _place(str(b.get('city') or '').split(',')[0])
    if da and db_ and da == db_:
        return True
    if ca and cb:
        return ca == cb or (ca == db_ and bool(db_)) or (cb == da and bool(da))
    return not (da and db_)


def _head(name):
    """The name before any address that follows it, where that is long enough
    to identify a college ("Government Degree College" is not)."""
    head = name_key(str(name or '').split(',')[0])
    return head.replace(' ', '') if len(head.split()) >= 4 else None


class Directory:
    """The colleges already listed, indexed for duplicate checks."""

    def __init__(self, rows=()):
        self._by_key = {}
        self._by_acronym = {}
        self._by_site = {}
        self._by_head = {}
        for r in rows:
            self.add(r)

    def add(self, row):
        rec = {'id': row.get('id'), 'name': row.get('name'),
               'city': row.get('city', row.get('location_city')),
               'state': row.get('state', row.get('location_state')),
               'district': row.get('district'),
               'website_url': row.get('website_url'),
               'is_active': row.get('is_active', 1)}
        self._by_key.setdefault(_compact(rec['name']), []).append(rec)
        if _head(rec['name']):
            self._by_head.setdefault(_head(rec['name']), []).append(rec)
        site = site_key(rec['website_url'])
        if site:
            self._by_site.setdefault(site, []).append(rec)
        for a in acronyms(rec['name']):
            self._by_acronym.setdefault(a, []).append(rec)

    def _on_site(self, rec):
        """Listed colleges in this record's state that use its website."""
        state = _place(rec.get('state'))
        return [r for r in self._by_site.get(site_key(rec.get('website_url')), [])
                if not state or not r['state'] or _place(r['state']) == state]

    def duplicate(self, rec, by_website=True):
        """The listed college this record is, or None.

        The same name in the same place, or a close name on a website that
        only that one college uses — which survives a different district.
        """
        for other in self._by_key.get(_compact(rec.get('name')), []):
            if same_location(rec, other):
                return other
        if by_website:
            sharing = self._on_site(rec)
            if len(sharing) == 1 and close_names(rec.get('name'), sharing[0]['name']):
                return sharing[0]
        return None

    def similar(self, rec):
        """Possible matches to show a person: the same name in another district or
        before the address, the same website, the same acronym, or a name that
        contains the other.
        Never acted on automatically."""
        key = name_key(rec.get('name'))
        if not key:
            return []
        compact = key.replace(' ', '')
        found = (self._by_key.get(compact, []) + self._on_site(rec) + self._by_acronym.get(compact, [])
                 + self._by_head.get(_head(rec.get('name')), []))
        for rows in self._by_key.values():
            short, long = sorted((key, name_key(rows[0]['name'])), key=len)
            if short != long and len(short.split()) >= 2 and f' {short} ' in f' {long} ':
                found = found + rows
        state = _place(rec.get('state'))
        out, seen = [], set()
        for r in found:
            if r['id'] not in seen and (not state or not r['state'] or _place(r['state']) == state):
                seen.add(r['id'])
                out.append(r)
        return out[:5]


# ── Categories ───────────────────────────────────────────────────────────

def classify(type_text):
    """(type, ownership) from a free-text description such as
    "Private Autonomous College". Ownership is None when the text does not say,
    so that a person decides instead of the code guessing."""
    s = (type_text or '').lower()
    government = bool(re.search(r'\b(government|govt|central|state government)\b', s))
    private = bool(re.search(r'\bprivate\b', s))
    if government and private:                      # "Private (Government aided)"
        ownership = 'private' if 'aided' in s else None
    elif government:
        ownership = 'government'
    elif private:
        ownership = 'private'
    else:
        ownership = None

    if 'deemed' in s:
        kind = 'deemed'
    elif ownership == 'government':
        kind = 'government'
    elif 'autonomous' in s:
        kind = 'autonomous'
    else:
        kind = ownership
    return kind, ownership


def ownership_for(kind, ownership):
    """Government/Private for a record: the type settles it where it can."""
    if kind in OWNERSHIPS:
        return kind
    return ownership if ownership in OWNERSHIPS else None


# ── Values ───────────────────────────────────────────────────────────────

def money(value):
    """Rupees from "₹ 70,000" or "1.2 lakh"."""
    s = text(value)
    if not s:
        return None
    m = re.search(r'\d+(?:\.\d+)?', s.replace(',', ''))
    if not m:
        return None
    n = float(m.group())
    if re.search(r'lakh|lac\b', s, re.I):
        n *= 100000
    return int(n) if 0 < n < 2_000_000_000 else None


def number(value, lo=0.0, hi=1e6):
    s = text(value)
    if not s:
        return None
    m = re.search(r'\d+(?:\.\d+)?', s.replace(',', ''))
    if not m:
        return None
    n = float(m.group())
    return n if lo <= n <= hi else None


def year(value):
    m = re.search(r'\b(1[6-9]\d\d|20\d\d)\b', text(value) or '')
    return int(m.group()) if m else None


def nirf(value):
    """(rank, band). A band such as "151–200" is not a rank, so it is kept as
    words rather than stored as 151."""
    s = text(value)
    if not s:
        return None, None
    m = re.search(r'(\d{1,4})\s*[-–—]\s*(\d{1,4})', s)
    if m:
        return None, f'{m.group(1)}–{m.group(2)}'
    m = re.search(r'\d{1,4}', s)
    return (int(m.group()) if m and int(m.group()) > 0 else None), None


def naac(value):
    m = re.search(r'(?<![A-Za-z])(A\+\+|A\+|A|B\+\+|B\+|B|C)(?![A-Za-z+])', text(value) or '')
    return m.group(1) if m else None


def web_url(value):
    """http(s) only — these are rendered as links, so nothing else may pass."""
    s = text(value)
    if not s or ' ' in s:
        return None
    if re.match(r'^https?://[^/\s]+\.[^/\s]+', s, re.I):
        return s
    if re.match(r'^(www\.)[a-z0-9.-]+\.[a-z]{2,}(/\S*)?$', s, re.I):
        return 'https://' + s
    return None


def image_url(value):
    url = web_url(value)
    return url if url and re.search(r'\.(png|jpe?g|svg|webp|gif)(\?\S*)?$', url, re.I) else None


def items(value):
    """A list from "A, B (x, y), C" or "A; B". Semicolons win when present,
    and nothing inside brackets is split."""
    if isinstance(value, list):
        return [t for t in (text(v, 200) for v in value) if t]
    s = text(value)
    if not s:
        return []
    sep = ';' if ';' in s else ','
    out, depth, cur = [], 0, ''
    for ch in s:
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth = max(0, depth - 1)
        if ch == sep and not depth:
            out.append(cur)
            cur = ''
        else:
            cur += ch
    out.append(cur)
    return [t for t in (text(p.strip(' .'), 200) for p in out) if t]


def name_error(name):
    """Why this cannot be a college name, or None."""
    s = text(name)
    if not s or len(s) < 3:
        return 'Enter the full college name.'
    if len(s) > _NAME_MAX:
        return f'The college name is longer than {_NAME_MAX} characters.'
    if sum(c.isalpha() for c in s) < 3:
        return 'The college name must contain letters.'
    if re.search(r'https?://|www\.|[<>{}]', s, re.I):
        return 'The college name contains characters that are not allowed.'
    return None
