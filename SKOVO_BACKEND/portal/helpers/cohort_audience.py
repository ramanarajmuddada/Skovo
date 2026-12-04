"""Who a cohort is for: student groups an achiever picks when creating a cohort.

Stored in the existing target_* columns, using the exact values a student's
profile holds (onboarding category from master data; degree category, degree
and branch from the course catalogue). Same source on both sides, so a cohort
"for Engineering" matches a student whose profile says Engineering.

    target_categories    education stage       school_12th, polytechnic, working ...
    target_degree_cats   whole degree groups   Engineering, Medical, Law ...
    target_degrees       single degrees        MBA, BBA, B.Com ...
    target_branches      engineering branches  Mechanical, Civil ... (narrows Engineering)

A cohort with an audience is shown only to students in it (visible()): a cohort
for Classes 10-12 never reaches a UG student, in the list, the dashboard, the
detail page or enrolment. A student already enrolled always keeps seeing theirs.
An empty audience means everyone. The audience is also shown on the cohort
("For: Engineering, MBA") and marks it "For you" for matching students.
"""
import json

from sqlalchemy import text

from portal.models import db

FIELDS = ('target_categories', 'target_degree_cats', 'target_degrees', 'target_branches')
# Older targeting fields: no longer offered, always stored empty.
UNUSED = ('target_streams', 'target_exam_targets', 'target_prof_courses', 'target_years')

ENGINEERING = 'Engineering'

# Quick picks shown to the achiever. Values that do not exist in the database are dropped.
GROUPS = [
    ('school', 'School students (10th to 12th)', {'target_categories': ['school_10th', 'school_11th', 'school_12th']}),
    ('engineering', 'Engineering (all branches)', {'target_degree_cats': [ENGINEERING]}),
    ('mba', 'MBA / PGDM', {'target_degrees': ['MBA', 'PGDM', 'Executive MBA']}),
    ('bba', 'BBA / BMS', {'target_degrees': ['BBA', 'BMS']}),
    ('commerce', 'B.Com / M.Com', {'target_degrees': ['B.Com', 'M.Com']}),
    ('computer_apps', 'BCA / MCA', {'target_degree_cats': ['Computer Applications']}),
    ('science', 'B.Sc / M.Sc (Science)', {'target_degree_cats': ['Science']}),
    ('arts', 'BA / MA (Arts & Humanities)', {'target_degree_cats': ['Arts & Humanities']}),
    ('medical', 'Medical', {'target_degree_cats': ['Medical']}),
    ('law', 'Law', {'target_degree_cats': ['Law']}),
    ('pharmacy', 'Pharmacy', {'target_degree_cats': ['Pharmacy']}),
    ('polytechnic', 'Diploma / Polytechnic', {'target_categories': ['polytechnic']}),
    ('iti', 'ITI', {'target_categories': ['iti']}),
    ('ug', 'Any undergraduate (UG)', {'target_categories': ['ug']}),
    ('pg', 'Any postgraduate (PG)', {'target_categories': ['pg']}),
    ('working', 'Working professionals', {'target_categories': ['working']}),
    ('exams', 'Entrance and government exam aspirants', {'target_categories': ['entrance_exam', 'govt_exam']}),
]

MAX_ITEMS = 60


def allowed_values():
    """Every value a student profile can hold, per field."""
    cats = {r[0] for r in db.session.execute(text(
        "SELECT value FROM master_onboarding_category WHERE is_active = 1")).fetchall()}
    rows = db.session.execute(text(
        "SELECT degree_category, degree, branch FROM course_catalogue WHERE is_active = 1")).fetchall()
    deg_cats = {r[0] for r in rows if r[0]}
    degrees = {r[1] for r in rows if r[1]}
    eng_branches = {r[2] for r in rows if r[2] and r[0] == ENGINEERING}
    return {'target_categories': cats, 'target_degree_cats': deg_cats,
            'target_degrees': degrees, 'target_branches': eng_branches}


def options():
    """What the cohort form offers: quick groups, engineering branches, every other degree."""
    allowed = allowed_values()
    groups = []
    for key, label, vals in GROUPS:
        kept = {f: [v for v in vs if v in allowed[f]] for f, vs in vals.items()}
        kept = {f: vs for f, vs in kept.items() if vs}
        if kept:
            groups.append({'key': key, 'label': label, 'values': kept})
    return {
        'groups': groups,
        'engineering_branches': sorted(b for b in allowed['target_branches'] if b != 'Other'),
        'degrees': sorted(allowed['target_degrees']),
    }


def clean(data):
    """(values, error) from a create/update payload. Only fields present are returned."""
    present = [f for f in FIELDS + UNUSED if f in data]
    if not present:
        return {}, None
    allowed = allowed_values()
    out = {f: [] for f in UNUSED if f in data}
    for f in FIELDS:
        if f not in data:
            continue
        raw = data.get(f) or []
        if not isinstance(raw, list) or any(not isinstance(v, str) for v in raw):
            return None, 'Choose who the cohort is for from the list.'
        vals = list(dict.fromkeys(v.strip() for v in raw if v and v.strip()))
        if len(vals) > MAX_ITEMS:
            return None, 'Too many student groups selected.'
        unknown = [v for v in vals if v not in allowed[f]]
        if unknown:
            return None, f'Unknown student group: {unknown[0]}. Choose from the list.'
        out[f] = vals
    if out.get('target_branches') and ENGINEERING not in (out.get('target_degree_cats') or []):
        return None, 'Pick "Engineering" before choosing engineering branches.'
    return out, None


def _as_list(v):
    if isinstance(v, (list, tuple)):
        return list(v)
    if isinstance(v, str) and v.strip():
        try:
            parsed = json.loads(v)
            return parsed if isinstance(parsed, list) else []
        except ValueError:
            return []
    return []


def targeted(c):
    return any(_as_list(c.get(f)) for f in FIELDS)


def matches(c, profile):
    """True when the cohort names a group this student is in. False for 'everyone' cohorts."""
    if not profile or not targeted(c):
        return False
    cats = _as_list(c.get('target_categories'))
    deg_cats = _as_list(c.get('target_degree_cats'))
    degrees = _as_list(c.get('target_degrees'))
    branches = _as_list(c.get('target_branches'))
    s_cat = (profile.get('education_category') or '').strip().lower()
    s_dc = (profile.get('degree_category') or '').strip()
    s_deg = (profile.get('degree_type') or '').strip().lower()
    s_branch = (profile.get('branch') or '').strip().lower()
    if s_cat and s_cat in [x.lower() for x in cats]:
        return True
    if s_deg and s_deg in [x.lower() for x in degrees]:
        return True
    if s_dc and s_dc in deg_cats:
        if s_dc == ENGINEERING and branches:
            return bool(s_branch) and s_branch in [b.lower() for b in branches]
        return True
    return False


def visible(c, profile):
    """May this student see (and join) the cohort? Everyone-cohorts: yes. Targeted:
    only a student whose profile is in the audience; no profile, no match."""
    return not targeted(c) or matches(c, profile)


def label(c):
    """Short readable audience, e.g. "Engineering (Mechanical, Civil), MBA / PGDM". '' = everyone."""
    left = {f: list(_as_list(c.get(f))) for f in FIELDS}
    if not any(left.values()):
        return ''
    parts = []
    for key, text_, vals in GROUPS:
        if not vals or not all(set(vs) <= set(left.get(f, [])) for f, vs in vals.items()):
            continue
        # A group shown only for what the achiever actually picked in full.
        for f, vs in vals.items():
            left[f] = [v for v in left[f] if v not in vs]
        if key == 'engineering' and left['target_branches']:
            text_ = f"Engineering ({', '.join(left['target_branches'])})"
            left['target_branches'] = []
        parts.append(text_)
    for f in FIELDS:
        parts.extend(left[f])
    return ', '.join(parts)
