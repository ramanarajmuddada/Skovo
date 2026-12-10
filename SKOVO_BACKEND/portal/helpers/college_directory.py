"""
Writing to the college directory.

`college_data` decides what a record means; this puts it in the database. The
PDF upload and request approval both create colleges through here, so they are
cleaned, de-duplicated and categorised identically.

Nothing here commits — the caller owns the transaction.
"""
import json
import uuid

from sqlalchemy import text

from portal.helpers import college_data as cd
from portal.helpers.sp import call_proc, call_proc_one
from portal.models import db

# Column order of sp_colleges_create / sp_colleges_update, after the id.
_COLUMNS = (
    'name', 'institution_subdomain', 'type', 'location_city', 'location_state',
    'nirf_ranking', 'naac_grade', 'annual_fees_min', 'annual_fees_max',
    'placement_rate', 'avg_package', 'highest_package', 'website_url', 'logo_url',
    'banner_url', 'about', 'accreditation', 'contact_info', 'admission_process',
    'entrance_exams_accepted', 'hostel_fee', 'established_year', 'total_students',
    'facilities', 'top_recruiters', 'achievements', 'is_active',
)
_JSON = ('entrance_exams_accepted', 'facilities', 'top_recruiters', 'achievements')

# record key → colleges column, where they differ
_RENAME = {'city': 'location_city', 'state': 'location_state'}


def load_directory():
    return cd.Directory(call_proc('sp_college_keys') or [])


def places():
    """{squashed state: (State name, {squashed district: District name})}."""
    rows = db.session.execute(text(
        "SELECT s.name, d.name FROM states s "
        "LEFT JOIN districts d ON d.state_id = s.id AND d.is_active = 1")).fetchall()
    out = {}
    for state, district in rows:
        entry = out.setdefault(_squash(state), (state, {}))
        if district:
            entry[1][_squash(district)] = district
    return out


def _squash(value):
    return ''.join(c for c in str(value or '').lower() if c.isalnum())


def canonical_place(known, state, district):
    """The spelling the rest of the app uses ("Rangareddy" → "Ranga Reddy"),
    or the text as given when the place is not on file."""
    entry = known.get(_squash(state))
    if not entry:
        return state, district
    return entry[0], entry[1].get(_squash(district), district)


def record_from_row(row, known):
    """One extracted PDF row → the record the admin reviews."""
    kind, ownership = cd.classify(row.get('type'))
    rank, band = cd.nirf(row.get('nirf'))
    state, district = canonical_place(known, cd.text(row.get('state'), 100),
                                      cd.text(row.get('district'), 120))
    status = cd.text(row.get('status'))
    return {
        'sno': cd.text(row.get('sno')),
        'name': cd.text(row.get('name')),
        'type_text': cd.text(row.get('type')),
        'type': kind,
        'ownership': ownership,
        'city': cd.text(row.get('city'), 100),
        'district': district,
        'state': state,
        'status_text': status,
        'established_year': cd.year(row.get('established_year')),
        'accreditation': cd.text(row.get('accreditation'), 100),
        'naac_grade': cd.naac(row.get('naac_grade')),
        'nirf_ranking': rank,
        'achievements': [f'NIRF: {band} band'] if band else [],
        'annual_fees_min': cd.money(row.get('annual_fees_min')),
        'annual_fees_max': cd.money(row.get('annual_fees_max')),
        'hostel_fee': cd.money(row.get('hostel_fee')),
        'placement_rate': cd.number(row.get('placement_rate'), 0, 100),
        'avg_package': cd.number(row.get('avg_package'), 0, 1000),
        'highest_package': cd.number(row.get('highest_package'), 0, 10000),
        'contact_info': cd.text(row.get('contact_info')),
        'website_url': cd.web_url(row.get('website_url')),
        'entrance_exams_accepted': cd.items(row.get('entrance_exams_accepted')),
        'facilities': cd.items(row.get('facilities')),
        'top_recruiters': cd.items(row.get('top_recruiters')),
        'admission_process': cd.text(row.get('admission_process')),
        'about': cd.text(row.get('about')),
        'logo_url': cd.image_url(row.get('logo_url')),
        'banner_url': cd.image_url(row.get('banner_url')),
    }


def clean_record(rec, known):
    """Re-validate a record that has been through the browser. Returns
    (record, error)."""
    state, district = canonical_place(known, cd.text(rec.get('state'), 100),
                                      cd.text(rec.get('district'), 120))
    kind = (cd.text(rec.get('type')) or '').lower() or None
    ownership = cd.ownership_for(kind, (cd.text(rec.get('ownership')) or '').lower())
    out = {
        'name': cd.text(rec.get('name')),
        'type': kind or ownership,
        'ownership': ownership,
        'city': cd.text(rec.get('city'), 100),
        'district': district,
        'state': state,
        'established_year': cd.year(rec.get('established_year')),
        'accreditation': cd.text(rec.get('accreditation'), 100),
        'naac_grade': cd.naac(rec.get('naac_grade')),
        'nirf_ranking': int(cd.number(rec.get('nirf_ranking'), 1, 10000) or 0) or None,
        'achievements': cd.items(rec.get('achievements')),
        'annual_fees_min': cd.money(rec.get('annual_fees_min')),
        'annual_fees_max': cd.money(rec.get('annual_fees_max')),
        'hostel_fee': cd.money(rec.get('hostel_fee')),
        'placement_rate': cd.number(rec.get('placement_rate'), 0, 100),
        'avg_package': cd.number(rec.get('avg_package'), 0, 1000),
        'highest_package': cd.number(rec.get('highest_package'), 0, 10000),
        'contact_info': cd.text(rec.get('contact_info'), 1000),
        'website_url': cd.web_url(rec.get('website_url')),
        'entrance_exams_accepted': cd.items(rec.get('entrance_exams_accepted')),
        'facilities': cd.items(rec.get('facilities')),
        'top_recruiters': cd.items(rec.get('top_recruiters')),
        'admission_process': cd.text(rec.get('admission_process'), 5000),
        'about': cd.text(rec.get('about'), 5000),
        'logo_url': cd.web_url(rec.get('logo_url')),
        'banner_url': cd.web_url(rec.get('banner_url')),
    }
    error = cd.name_error(out['name'])
    if not error and out['type'] not in cd.TYPES:
        error = 'Choose Government or Private.'
    if not error and not out['ownership']:
        error = 'Choose Government or Private.'
    return out, error


def _columns(rec):
    """A record as {column: value}, blanks left out."""
    out = {}
    for key, value in rec.items():
        column = _RENAME.get(key, key)
        if column not in _COLUMNS or value in (None, '', []):
            continue
        out[column] = json.dumps(value) if column in _JSON else value
    return out


def create(rec, admin_id):
    """Insert one college and return its id."""
    college_id = str(uuid.uuid4())
    values = {'is_active': 1, 'entrance_exams_accepted': '[]', 'facilities': '[]',
              'top_recruiters': '[]', **_columns(rec)}
    call_proc_one('sp_colleges_create', college_id,
                  *[values.get(c) for c in _COLUMNS], admin_id, admin_id, None)
    call_proc('sp_college_set_directory', college_id,
              rec.get('ownership'), rec.get('district'))
    return college_id


def update(college_id, rec, admin_id):
    """Overlay the record's non-blank values on a listed college. A sparse file
    never blanks a field that already has data."""
    existing = call_proc_one('sp_colleges_get', college_id)
    if not existing or existing.get('deleted_at'):
        return False
    values = {**existing, **_columns(rec)}
    call_proc_one('sp_colleges_update', college_id,
                  *[values.get(c) for c in _COLUMNS],
                  existing.get('created_by'), admin_id, None)
    call_proc('sp_college_set_directory', college_id,
              rec.get('ownership') or existing.get('ownership'),
              rec.get('district') or existing.get('district'))
    return True
