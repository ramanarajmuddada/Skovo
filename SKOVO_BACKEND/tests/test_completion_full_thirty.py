"""A verified degree completion marks memo gives the full 30; the three retired actions give nothing."""
from sqlalchemy import text

from portal.helpers import readiness_v21 as rv
from tests.test_readiness_v21_tasks import _open, v21  # noqa: F401


def test_verified_memo_gives_full_thirty(db, user, v21):  # noqa: F811
    _open(db, user, 'ug', '1')
    rv.attach_card(user)
    db.session.commit()
    card = rv.active_card(user)
    # the lowest passing band still gives the full 30; a fail stays pending
    assert rv.apply_result(card['id'], 'pass', None)['points'] == 30
    assert rv.active_card(user)['completion_points'] == 30


def test_failed_memo_stays_pending(db, user, v21):  # noqa: F811
    _open(db, user, 'ug', '1')
    rv.attach_card(user)
    db.session.commit()
    out = rv.apply_result(rv.active_card(user)['id'], 'not_yet', None)
    assert out == {'result': 'pending', 'points': 0}


def test_retired_actions_give_no_points(db, user, v21):  # noqa: F811
    db.session.execute(text("UPDATE score_actions SET is_active=0 WHERE action_key IN ('completed_cohort','skill_test','cohort_task')"))
    _open(db, user, 'ug', '1')
    rv.attach_card(user)
    db.session.commit()
    try:
        for key in ('completed_cohort', 'skill_test', 'cohort_task'):
            assert rv.award(user, key, 'r1')['result'] == 'not_on_card'
        assert not {'completed_cohort', 'skill_test', 'cohort_task'} & {a['action_key'] for a in rv.next_actions(user, 20)}
    finally:                                   # the test database is shared: put them back
        db.session.execute(text("UPDATE score_actions SET is_active=1 WHERE action_key IN ('completed_cohort','skill_test','cohort_task')"))
        db.session.commit()
