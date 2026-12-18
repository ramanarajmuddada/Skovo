"""A student's first cohort is free, even when it has a price."""
import uuid

import pytest
from sqlalchemy import text

from tests.test_score_api import auth, body, client  # noqa: F401 - fixtures


def _run(db, sql, **params):
    db.session.execute(text(sql), params)
    db.session.commit()


@pytest.fixture
def cohort(db, user):
    ids = []

    def _make(price=500):
        c = str(uuid.uuid4())
        _run(db, "INSERT INTO cohorts (id, title, price, status, total_seats, filled_seats, session_date, duration_minutes) "
                 "VALUES (:i, 'First free test', :p, 'upcoming', 10, 0, UTC_TIMESTAMP() + INTERVAL 5 DAY, 60)", i=c, p=price)
        ids.append(c)
        return c

    yield _make
    _run(db, 'DELETE FROM cohort_enrollments WHERE user_id = :u', u=user)
    for c in ids:
        _run(db, 'DELETE FROM cohorts WHERE id = :i', i=c)


def _detail(client, auth, user, c):
    return body(client.get(f'/v1/cohorts/{c}', headers=auth(user)))['response']


def _enroll(client, auth, user, c, **extra):
    return client.post(f'/v1/cohorts/{c}/enroll', headers=auth(user), json=extra).get_json()


def _row(db, user, c):
    r = db.session.execute(text('SELECT payment_status, amount_paid, enrolled_via FROM cohort_enrollments '
                                'WHERE user_id = :u AND cohort_id = :c'), {'u': user, 'c': c}).first()
    db.session.commit()
    return r


def test_first_paid_cohort_is_free_without_asking(client, auth, user, db, cohort):
    a, b = cohort(), cohort()
    assert _detail(client, auth, user, a)['first_free'] is True
    res = _enroll(client, auth, user, a)          # a plain enrol, as an old app sends it
    assert res['bool'] and res['response']['via'] == 'free_perk', res
    status, paid, via = _row(db, user, a)
    assert (status, float(paid), via) == ('free', 0.0, 'free_perk')

    assert _detail(client, auth, user, b)['first_free'] is False
    res = _enroll(client, auth, user, b)
    assert not (res['bool'] and res['response'].get('via') == 'free_perk'), res
    row = _row(db, user, b)
    assert row is None or row[0] == 'pending'


def test_a_free_cohort_counts_as_the_first(client, auth, user, db, cohort):
    free, paid = cohort(price=0), cohort()
    assert _enroll(client, auth, user, free)['bool']
    assert _detail(client, auth, user, paid)['first_free'] is False


def test_a_cancelled_booking_does_not_use_it_up(client, auth, user, db, cohort):
    a, b = cohort(), cohort()
    assert _enroll(client, auth, user, a)['bool']
    _run(db, "UPDATE cohort_enrollments SET payment_status = 'cancelled' WHERE user_id = :u AND cohort_id = :c", u=user, c=a)
    assert _detail(client, auth, user, b)['first_free'] is True


def test_a_high_profile_achievers_cohort_is_always_paid(client, auth, user, db, cohort):
    a = str(uuid.uuid4())
    _run(db, "INSERT INTO achievers (id, full_name, category, state) VALUES (:i, 'HP test', 'high_profile', 'active')", i=a)
    try:
        c = cohort()
        _run(db, 'UPDATE cohorts SET achiever_id = :a WHERE id = :c', a=a, c=c)
        assert _detail(client, auth, user, c)['first_free'] is False
        res = _enroll(client, auth, user, c)
        assert not (res['bool'] and res['response'].get('via') == 'free_perk'), res
        res = _enroll(client, auth, user, c, use_free_cohort=True)
        assert not (res['bool'] and res['response'].get('via') == 'free_perk'), res
        row = _row(db, user, c)
        assert row is None or row[0] != 'free'
        # a normal achiever's cohort still gets the perk
        n = cohort()
        assert _detail(client, auth, user, n)['first_free'] is True
    finally:
        _run(db, 'DELETE FROM cohort_enrollments WHERE user_id = :u', u=user)
        _run(db, 'UPDATE cohorts SET achiever_id = NULL WHERE achiever_id = :a', a=a)
        _run(db, 'DELETE FROM achievers WHERE id = :i', i=a)
