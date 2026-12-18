"""An achiever's task reaches the class even when attendance was never taken."""
import uuid

import pytest
from sqlalchemy import text

from tests.test_score_api import auth, body, client  # noqa: F401 - fixtures


def _run(db, sql, **params):
    db.session.execute(text(sql), params)
    db.session.commit()


@pytest.fixture
def klass(db, user):
    """A finished class under the class-day rules, with `user` and one classmate."""
    cohort, task, mate = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
    live_from = db.session.execute(text('SELECT live_from FROM class_rules LIMIT 1')).scalar()
    _run(db, "UPDATE class_rules SET live_from = '2020-01-01'")
    _run(db, "INSERT INTO cohorts (id, title, price, status, total_seats, filled_seats, session_date, duration_minutes) "
             "VALUES (:i, 'Visibility test', 0, 'completed', 10, 2, UTC_TIMESTAMP() - INTERVAL 2 HOUR, 30)", i=cohort)
    for who in (user, mate):
        _run(db, "INSERT INTO cohort_enrollments (id, user_id, cohort_id, payment_status, attended) "
                 "VALUES (:i, :u, :c, 'free', 0)", i=str(uuid.uuid4()), u=who, c=cohort)
    _run(db, "INSERT INTO cohort_tasks (id, cohort_id, title, task_status) VALUES (:i, :c, 'Do it', 'active')",
         i=task, c=cohort)
    yield {'cohort': cohort, 'task': task, 'mate': mate}
    for table in ('task_submissions', 'cohort_tasks', 'cohort_enrollments'):
        key = 'task_id' if table == 'task_submissions' else 'cohort_id'
        _run(db, f'DELETE FROM {table} WHERE {key} = :v', v=task if key == 'task_id' else cohort)
    _run(db, 'DELETE FROM cohorts WHERE id = :i', i=cohort)
    _run(db, 'UPDATE class_rules SET live_from = :v', v=live_from)


def _titles(client, auth, user):
    return [t['title'] for t in body(client.get('/v1/tasks/', headers=auth(user)))['response']['tasks']]


def _submit(client, auth, user, task):
    return client.post(f'/v1/tasks/{task}/submit', headers=auth(user),
                       json={'evidence_text': 'Finished the exercise as asked.'}).get_json()


def test_no_attendance_taken_means_everyone_gets_the_task(client, auth, user, db, klass):
    assert _titles(client, auth, user) == ['Do it']
    assert _submit(client, auth, user, klass['task'])['bool']


def test_once_attendance_is_taken_only_those_present_get_it(client, auth, user, db, klass):
    _run(db, 'UPDATE cohort_enrollments SET attended = 1 WHERE cohort_id = :c AND user_id = :u',
         c=klass['cohort'], u=klass['mate'])
    assert _titles(client, auth, user) == []
    assert not _submit(client, auth, user, klass['task'])['bool']
    _run(db, 'UPDATE cohort_enrollments SET attended = 1 WHERE cohort_id = :c AND user_id = :u',
         c=klass['cohort'], u=user)
    assert _titles(client, auth, user) == ['Do it']
