"""With v2.1 on, the dashboard, profile and unlocks show the Journey Card's score."""
from portal.helpers import readiness_v21 as rv
from tests.test_readiness_v21_tasks import _earned, _open, v21  # noqa: F401
from tests.test_score_api import auth, body, client  # noqa: F401


def test_dashboard_and_unlocks_follow_the_card(client, auth, db, user, v21):  # noqa: F811
    _open(db, user, 'ug', 'degree')
    rv.attach_card(user)
    db.session.commit()
    res = rv.award(user, 'cohort_task', 'dash-1', mark=8, source='achiever')
    assert res['result'] in ('applied', 'split'), res
    db.session.commit()
    earned = int(_earned(client, auth, user))
    assert earned == 3

    d = body(client.get('/v1/dashboard/', headers=auth(user)))['response']['readiness']
    assert d['score'] == earned
    assert d['points_needed_for_hub'] > 0

    me = body(client.get('/v1/auth/me', headers=auth(user)))['response']['readiness']
    assert me['score'] == earned

    u = body(client.get('/v1/readiness/score/unlocks', headers=auth(user)))['response']
    assert u['score'] == earned
    assert u['next_actions'] and all(a['label'] and a['points_each'] for a in u['next_actions'])
