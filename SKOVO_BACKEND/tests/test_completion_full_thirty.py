"""Completion points follow Playbook A8: bands 30 / 25 / 22 / 18, a fail stays pending,
one band up when 65 or more was earned; the activity actions earn no readiness points."""
from sqlalchemy import text

from portal.helpers import readiness_v21 as rv
from tests.test_readiness_v21_tasks import _open, v21  # noqa: F401


def _card(db, user, earned=0):
    _open(db, user, 'ug', '1')
    rv.attach_card(user)
    db.session.commit()
    card = rv.active_card(user)
    if earned:
        db.session.execute(text("UPDATE student_stages SET earned_score=:e WHERE id=:i"), {'e': earned, 'i': card['id']})
        db.session.commit()
    return card['id']


def test_bands_give_their_points(db, user, v21):  # noqa: F811
    for band, pts in (('top', 30), ('strong', 25), ('good', 22), ('pass', 18)):
        cid = _card(db, user)
        assert rv.apply_result(cid, band, None)['points'] == pts, band


def test_boost_at_65_moves_one_band_up(db, user, v21):  # noqa: F811
    cid = _card(db, user, earned=66)
    assert rv.apply_result(cid, 'good', None)['points'] == 25      # B 22 -> 25
    cid = _card(db, user, earned=66)
    assert rv.apply_result(cid, 'top', None)['points'] == 30       # 30 is the top


def test_failed_memo_stays_pending(db, user, v21):  # noqa: F811
    out = rv.apply_result(_card(db, user), 'not_yet', None)
    assert out == {'result': 'pending', 'points': 0}


def test_better_result_raises_never_lowers(db, user, v21):  # noqa: F811
    cid = _card(db, user)
    assert rv.apply_result(cid, 'pass', None)['points'] == 18
    assert rv.apply_result(cid, 'top', None)['points'] == 30
    assert rv.apply_result(cid, 'pass', None)['result'] == 'kept'


def test_activity_actions_earn_no_readiness(db, user, v21):  # noqa: F811
    _card(db, user)
    for key in ('finished_onboarding', 'completed_profile', 'uploaded_document', 'joined_community',
                'created_community', 'attended_cohort', 'applied_opportunity', 'completed_cohort'):
        assert rv.award(user, key, 'r1')['result'] == 'not_on_card', key
    assert rv.award(user, 'cohort_task', 't1', mark=8)['applied'] == 3     # +3 at 7/10 or above
    assert rv.award(user, 'cohort_task', 't2', mark=5)['applied'] == 2     # +2 pass
