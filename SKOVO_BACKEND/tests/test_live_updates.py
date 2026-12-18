"""Live updates: a change sends a small `live` event to the right people's rooms."""
import pytest
from sqlalchemy import text

from portal.helpers import live
from tests.test_score_api import auth, client  # noqa: F401


class Recorder:
    def __init__(self):
        self.sent = []

    def emit(self, event, data, room=None, **_):
        self.sent.append((event, room, tuple(data['topics'])))

    def topics(self, room):
        return {t for e, r, ts in self.sent if e == 'live' and r == room for t in ts}

    def rooms(self):
        return {r for _, r, _ in self.sent}


@pytest.fixture
def rec(monkeypatch):
    r = Recorder()
    monkeypatch.setattr(live, '_socketio', lambda: r)
    return r


def test_write_tells_the_actor_and_admins(client, auth, user, rec):
    r = client.post('/v1/notifications/mark-all-read', json={}, headers=auth(user))
    assert r.status_code < 500
    assert 'notifications' in rec.topics(f'user:{user}')
    assert 'notifications' in rec.topics('role:admin')
    assert 'role:student' not in rec.rooms()          # notifications are personal, not shared


def test_shared_areas_reach_every_student_and_achiever(rec):
    live.after_write('/v1/cohorts/abc/join', 'u1', 'student')
    assert 'cohorts' in rec.topics('role:student') and 'cohorts' in rec.topics('role:mentor')
    assert {'dashboard', 'bookings'} <= rec.topics('user:u1')


def test_admin_changes_reach_everyone(rec):
    live.after_write('/v1/colleges/5', 'a1', 'admin')
    assert 'colleges' in rec.topics('role:student') and 'colleges' in rec.topics('role:mentor')
    assert 'role:admin' not in rec.rooms()


def test_notification_pushes_bell_and_screens(user, rec):
    live.on_notification(user, 'task_submission')
    assert {'notifications', 'dashboard', 'tasks', 'readiness'} <= rec.topics(f'user:{user}')


def test_other_people_are_not_told(user, rec):
    live.emit_user('someone-else', ['notifications'])
    assert rec.topics(f'user:{user}') == set()


def test_reads_and_login_push_nothing(client, auth, user, rec):
    client.get('/v1/notifications', headers=auth(user))
    live.after_write('/v1/auth/login', 'u1', 'student')
    assert rec.sent == []


def test_new_signup_reaches_admins_only(rec):
    live.after_write('/v1/auth/register', None, None)
    assert {'users', 'dashboard'} <= rec.topics('role:admin')
    assert rec.rooms() <= {'role:admin', 'role:super_admin'}


def test_deferred_send_waits_for_commit_and_drops_on_rollback(user, rec, db):
    live.defer_user(user, ['readiness'])
    assert rec.sent == []
    db.session.commit()
    assert 'readiness' in rec.topics(f'user:{user}')
    rec.sent.clear()
    live.defer_user(user, ['readiness'])
    db.session.execute(text('SELECT 1'))      # a transaction is open, as it is mid-request
    db.session.rollback()
    db.session.commit()
    assert rec.sent == []


def test_a_failing_socket_never_breaks_the_request(client, auth, user, monkeypatch):
    def boom():
        raise RuntimeError('redis down')
    monkeypatch.setattr(live, '_socketio', boom)
    r = client.post('/v1/notifications/mark-all-read', json={}, headers=auth(user))
    assert r.status_code < 500


def test_topic_names():
    assert live.namespace_of('/v1/cohorts/abc/join') == 'cohorts'
    assert 'readiness' in live.topics_for('tasks')
    assert live.topics_for('auth') == [] and live.topics_for('') == []
