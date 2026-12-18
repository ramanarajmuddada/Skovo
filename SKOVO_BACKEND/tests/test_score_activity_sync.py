"""Undoing an activity takes its readiness points back, and redoing it pays once."""
import uuid

import pytest
from sqlalchemy import text

from tests.test_score_api import auth, body, client  # noqa: F401 - fixtures


def _score(client, auth, user):
    return body(client.get('/v1/readiness/score', headers=auth(user)))['response']['base_points']


def _run(db, sql, **params):
    db.session.execute(text(sql), params)
    db.session.commit()


def _new():
    return str(uuid.uuid4())


@pytest.fixture
def made(db, user):
    """Rows these tests create, removed afterwards."""
    ids = []
    yield ids
    for table, i in ids:
        _run(db, f'DELETE FROM `{table}` WHERE id = :i', i=i)


def _group(db, made, owner):
    g = _new()
    _run(db, "INSERT INTO `groups` (id, name, created_by) VALUES (:i, 'Sync test', :u)", i=g, u=owner)
    made.append(('groups', g))
    return g


def _member(db, made, group, user, status='active'):
    m = _new()
    _run(db, 'INSERT INTO group_memberships (id, user_id, group_id, status) VALUES (:i, :u, :g, :s)',
         i=m, u=user, g=group, s=status)
    made.append(('group_memberships', m))
    return m


def test_leaving_takes_the_points_back_and_rejoining_pays_once(client, auth, user, rules, db, made, award):
    g = _group(db, made, _new())
    m = _member(db, made, g, user)
    start = _score(client, auth, user)
    award(user, 'community_join', ref_id=g)
    award(user, 'community_join', ref_id=g)
    assert _score(client, auth, user) == start + 1
    _run(db, "UPDATE group_memberships SET status = 'left' WHERE id = :i", i=m)
    assert _score(client, auth, user) == start
    _run(db, "UPDATE group_memberships SET status = 'active' WHERE id = :i", i=m)
    award(user, 'community_join', ref_id=g)
    assert _score(client, auth, user) == start + 1


def test_a_capped_join_takes_the_freed_place(client, auth, user, rules, db, made, award):
    start = _score(client, auth, user)
    members = []
    for _ in range(6):
        g = _group(db, made, _new())
        members.append(_member(db, made, g, user))
        award(user, 'community_join', ref_id=g)
    assert _score(client, auth, user) == start + 5
    _run(db, "UPDATE group_memberships SET status = 'left' WHERE id = :i", i=members[0])
    assert _score(client, auth, user) == start + 5
    _run(db, "UPDATE group_memberships SET status = 'left' WHERE id = :i", i=members[1])
    assert _score(client, auth, user) == start + 4


def test_deleted_community_and_post(client, auth, user, rules, db, made, award):
    start = _score(client, auth, user)
    g = _group(db, made, user)
    p = _new()
    _run(db, 'INSERT INTO group_posts (id, group_id, user_id) VALUES (:i, :g, :u)', i=p, g=g, u=user)
    made.append(('group_posts', p))
    award(user, 'community_created', ref_id=g)
    award(user, 'community_post', ref_id=p)
    award(user, 'community_reactions', ref_id=f'{p}:5')
    _run(db, 'UPDATE group_posts SET likes_count = 5 WHERE id = :i', i=p)
    assert _score(client, auth, user) == start + 3
    _run(db, 'UPDATE group_posts SET likes_count = 4 WHERE id = :i', i=p)
    assert _score(client, auth, user) == start + 2.5
    _run(db, 'UPDATE group_posts SET deleted_at = UTC_TIMESTAMP() WHERE id = :i', i=p)
    assert _score(client, auth, user) == start + 2
    _run(db, 'UPDATE `groups` SET deleted_at = UTC_TIMESTAMP() WHERE id = :i', i=g)
    assert _score(client, auth, user) == start


def test_purged_chat_keeps_its_points(client, auth, user, rules, db, award):
    start = _score(client, auth, user)
    award(user, 'community_post', ref_id=_new())
    assert _score(client, auth, user) == start + 0.5


def test_withdrawn_application(client, auth, user, rules, db, made, award):
    start = _score(client, auth, user)
    a = _new()
    _run(db, "INSERT INTO opportunity_applications (id, user_id, opportunity_id, status) "
             "VALUES (:i, :u, :o, 'interviewing')", i=a, u=user, o=_new())
    made.append(('opportunity_applications', a))
    award(user, 'application_submitted', ref_id=a)
    award(user, 'opportunity_shortlisted', ref_id=a)
    _run(db, "UPDATE opportunity_applications SET status = 'rejected' WHERE id = :i", i=a)
    assert _score(client, auth, user) == start + 13
    _run(db, "UPDATE opportunity_applications SET status = 'withdrawn' WHERE id = :i", i=a)
    assert _score(client, auth, user) == start


def test_unmarked_attendance_takes_the_week_bonus_too(client, auth, user, rules, db, made, award):
    start = _score(client, auth, user)
    rows = []
    for _ in range(2):
        cohort, e = _new(), _new()
        _run(db, "INSERT INTO cohort_enrollments (id, user_id, cohort_id, payment_status, attended) "
                 "VALUES (:i, :u, :c, 'free', 1)", i=e, u=user, c=cohort)
        made.append(('cohort_enrollments', e))
        rows.append(e)
        award(user, 'cohort_attended', ref_id=cohort)
    week = db.session.execute(text('SELECT YEARWEEK(UTC_TIMESTAMP(), 1)')).scalar()
    award(user, 'cohort_repeat_week', ref_id=f'week-{week}')
    assert _score(client, auth, user) == start + 6
    _run(db, 'UPDATE cohort_enrollments SET attended = 0 WHERE id = :i', i=rows[0])
    assert _score(client, auth, user) == start + 2


def test_reversed_task_approval(client, auth, user, rules, db, made, award):
    start = _score(client, auth, user)
    cohort, task, sub = _new(), _new(), _new()
    _run(db, "INSERT INTO cohort_tasks (id, cohort_id, title) VALUES (:i, :c, 't')", i=task, c=cohort)
    made.append(('cohort_tasks', task))
    _run(db, "INSERT INTO task_submissions (id, task_id, user_id, status) VALUES (:i, :t, :u, 'approved')",
         i=sub, t=task, u=user)
    made.append(('task_submissions', sub))
    award(user, 'cohort_completed', ref_id=cohort)
    assert _score(client, auth, user) == start + 8
    _run(db, "UPDATE task_submissions SET status = 'rejected' WHERE id = :i", i=sub)
    assert _score(client, auth, user) == start


def test_leave_endpoint_syncs_the_stored_score(client, auth, user, rules, db, made, award):
    g = _group(db, made, _new())
    _member(db, made, g, user)
    award(user, 'community_join', ref_id=g)
    _score(client, auth, user)
    r = client.delete(f'/v1/assemble/groups/{g}/join', headers=auth(user))
    assert r.status_code == 200, r.get_json()
    stored = db.session.execute(text('SELECT base_points FROM readiness_scores WHERE user_id = :u'),
                                {'u': user}).scalar()
    db.session.commit()
    assert float(stored) == 0
