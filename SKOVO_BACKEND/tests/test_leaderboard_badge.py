"""The leaderboard badge names the student's course (B.Tech), not just 'Degree'."""
import uuid

from sqlalchemy import text

from portal.helpers import readiness_v21 as rv
from portal.helpers import streak_points as sp
from tests.test_readiness_v21_tasks import _open, v21  # noqa: F401


def test_badge_text():
    assert rv.stage_badge('degree_foundation', '1', 'B.Tech') == 'B.Tech Y1'
    assert rv.stage_badge('degree_readiness', '3', 'B.Sc') == 'B.Sc Y3'
    assert rv.stage_badge('degree_foundation', '1') == 'Degree Y1'
    assert rv.stage_badge('inter', '1') == 'Inter 1st yr'


def test_leaderboard_shows_btech(db, user, v21):  # noqa: F811
    _open(db, user, 'ug', '1')
    db.session.execute(text("UPDATE student_stages SET degree_type='B.Tech' WHERE user_id=:u AND status='active'"), {'u': user})
    db.session.commit()
    rv.attach_card(user)
    db.session.commit()
    sp.award(user, 'app_open')
    db.session.commit()
    top = sp.leaderboard(user, 'weekly')['top']
    mine = [t for t in top if t['user_id'] == user]
    assert mine and mine[0]['stage_badge'] == 'B.Tech Y1'
