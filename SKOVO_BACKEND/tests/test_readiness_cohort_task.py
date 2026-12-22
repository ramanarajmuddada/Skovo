"""A marked cohort task raises the Readiness Score, in a free and in a paid cohort."""
import uuid

import pytest
from flask_jwt_extended import create_access_token
from sqlalchemy import text

from tests.test_readiness_v21_tasks import _earned, _open, v21  # noqa: F401
from tests.test_score_api import auth, body, client  # noqa: F401

PFX = 'rct-test-'


@pytest.fixture
def setup(app, db, user, v21):  # noqa: F811
    _open(db, user, 'ug', 'degree')
    ids = {k: str(uuid.uuid4()) for k in ('a', 'free', 'paid', 'tfree', 'tpaid')}
    db.session.execute(text("""INSERT INTO achievers (id, full_name, email, state, status, is_active, is_verified, created_at, updated_at)
        VALUES (:i,'A',:e,'active','active',1,1,UTC_TIMESTAMP(),UTC_TIMESTAMP())"""), {'i': ids['a'], 'e': f'{PFX}{ids["a"]}@skovo.test'})
    for k, tk, price, pay in (('free', 'tfree', 0, 'free'), ('paid', 'tpaid', 499, 'paid')):
        db.session.execute(text("""INSERT INTO cohorts (id,title,achiever_id,session_date,duration_minutes,total_seats,filled_seats,price,status,created_at,updated_at)
            VALUES (:i,'C',:a,DATE_SUB(UTC_TIMESTAMP(),INTERVAL 10 MINUTE),90,NULL,0,:p,'completed',UTC_TIMESTAMP(),UTC_TIMESTAMP())"""),
                           {'i': ids[k], 'a': ids['a'], 'p': price})
        db.session.execute(text("""INSERT INTO cohort_enrollments (id,user_id,cohort_id,payment_status,amount_paid,enrolled_at,created_at,updated_at)
            VALUES (:i,:u,:c,:s,:p,UTC_TIMESTAMP(),UTC_TIMESTAMP(),UTC_TIMESTAMP())"""),
                           {'i': str(uuid.uuid4()), 'u': user, 'c': ids[k], 's': pay, 'p': price})
        db.session.execute(text("""INSERT INTO cohort_tasks (id,cohort_id,title,description,task_status,score_weight,created_at,updated_at)
            VALUES (:i,:c,'T','do it','active',5,UTC_TIMESTAMP(),UTC_TIMESTAMP())"""), {'i': ids[tk], 'c': ids[k]})
    db.session.commit()
    yield ids
    for sql, p in [('DELETE FROM task_submissions WHERE user_id=:u', {'u': user}),
                   ('DELETE FROM cohort_tasks WHERE cohort_id IN (:a,:b)', {'a': ids['free'], 'b': ids['paid']}),
                   ('DELETE FROM cohort_enrollments WHERE user_id=:u', {'u': user}),
                   ('DELETE FROM cohorts WHERE achiever_id=:a', {'a': ids['a']}),
                   ('DELETE FROM achievers WHERE id=:a', {'a': ids['a']})]:
        try:
            db.session.execute(text(sql), p); db.session.commit()
        except Exception:
            db.session.rollback()


def _do(client, auth, app, db, user, ids, task, score):
    d = body(client.post(f'/v1/tasks/{ids[task]}/submit', json={'evidence_url': 'https://e.com/x', 'evidence_text': 'done'}, headers=auth(user)))
    assert d['status'] == 200, d
    with app.app_context():
        h = {'Authorization': 'Bearer ' + create_access_token(identity=ids['a'], additional_claims={'role': 'mentor', 'mentor': True})}
    sid = db.session.execute(text('SELECT id FROM task_submissions WHERE task_id=:t AND user_id=:u'), {'t': ids[task], 'u': user}).scalar()
    r = body(client.patch(f'/v1/achievers/portal/submissions/{sid}', json={'status': 'approved', 'mentor_score': score}, headers=h))
    assert r['status'] == 200, r


@pytest.mark.parametrize('task,score,pts', [('tfree', 5, 2), ('tpaid', 5, 2), ('tfree', 8, 3), ('tpaid', 8, 3)])
def test_marked_cohort_task_adds_points(client, auth, app, db, user, setup, task, score, pts):
    before = _earned(client, auth, user)
    _do(client, auth, app, db, user, setup, task, score)
    assert _earned(client, auth, user) - before == pts


def test_second_task_in_the_same_cohort_also_adds_points(client, auth, app, db, user, setup):
    db.session.execute(text("""INSERT INTO cohort_tasks (id,cohort_id,title,description,task_status,score_weight,created_at,updated_at)
        VALUES (:i,:c,'T2','more','active',5,UTC_TIMESTAMP(),UTC_TIMESTAMP())"""), {'i': (t2 := str(uuid.uuid4())), 'c': setup['free']})
    db.session.commit()
    setup['t2'] = t2
    before = _earned(client, auth, user)
    _do(client, auth, app, db, user, setup, 'tfree', 8)
    _do(client, auth, app, db, user, setup, 't2', 8)
    assert _earned(client, auth, user) - before == 6
