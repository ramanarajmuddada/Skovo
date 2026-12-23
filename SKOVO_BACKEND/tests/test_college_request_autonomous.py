"""A student can ask for an Autonomous college; approval keeps the type and needs Government or Private."""
import uuid

from sqlalchemy import text

from portal.helpers import college_directory
from tests.test_score_api import auth, body, client  # noqa: F401


def _place():
    known = college_directory.places()
    for key, (state, districts) in known.items():
        if districts:
            return state, sorted(districts.values())[0]
    raise AssertionError('no state/district in the places list')


def test_student_can_request_autonomous(client, auth, user, db):
    state, district = _place()
    name = f'Autonomous Test College {uuid.uuid4().hex[:8]}'
    try:
        r = client.post('/v1/colleges/requests', headers=auth(user),
                        json={'name': name, 'ownership': 'autonomous', 'state': state, 'district': district})
        d = body(r)
        assert d['bool'] is True, d
        assert d['response']['request']['ownership'] == 'autonomous'
        bad = body(client.post('/v1/colleges/requests', headers=auth(user),
                               json={'name': name + ' x', 'ownership': 'nonsense', 'state': state, 'district': district}))
        assert bad['bool'] is False
    finally:
        db.session.execute(text("DELETE FROM college_requests WHERE user_id=:u"), {'u': user})
        db.session.commit()


def test_approval_keeps_autonomous_type_and_ownership():
    known = college_directory.places()
    state, district = _place()
    rec, error = college_directory.clean_record(
        {'name': 'Some Autonomous College', 'type': 'autonomous', 'ownership': 'private',
         'state': state, 'district': district}, known)
    assert not error
    assert rec['type'] == 'autonomous' and rec['ownership'] == 'private'
