"""Moving existing students (playbook C8): old-engine activity becomes Streak Points once."""
import uuid

from sqlalchemy import text

from portal.helpers import score
from tests.test_readiness_v21_tasks import v21  # noqa: F401


def _sp(db, user):
    db.session.commit()
    return int(db.session.execute(text("SELECT IFNULL(SUM(points),0) FROM sp_events WHERE user_id=:u"), {'u': user}).scalar())


def test_old_uploads_and_onboarding_replay(db, user, v21):  # noqa: F811
    docs = [str(uuid.uuid4()) for _ in range(3)]
    for d in docs:
        db.session.execute(text("INSERT INTO document_vault (id,user_id,name,file_url,category,is_active) VALUES (:i,:u,'d','x','resume',1)"),
                           {'i': d, 'u': user})
        db.session.execute(text("INSERT INTO score_events (id,user_id,event_type,ref_id,points,status,occurred_at) "
                                "VALUES (UUID(),:u,'document_uploaded',:r,2,'applied',UTC_TIMESTAMP())"), {'u': user, 'r': d})
    db.session.execute(text("INSERT INTO score_events (id,user_id,event_type,ref_id,points,status,occurred_at) "
                            "VALUES (UUID(),:u,'m_onboarding_done_active',NULL,3,'applied',UTC_TIMESTAMP())"), {'u': user})
    db.session.commit()
    assert _sp(db, user) == 0
    score.replay_legacy_activity(user)
    first = _sp(db, user)
    assert first == 15                       # 3 uploads x 5 Streak Points; onboarding earns nothing
    score.replay_legacy_activity(user)
    assert _sp(db, user) == first            # again: nothing is paid twice
    db.session.execute(text("UPDATE document_vault SET is_active=0 WHERE id=:i"), {'i': docs[0]})
    db.session.commit()
    score.replay_legacy_activity(user)
    assert _sp(db, user) == 10               # a document deleted since is not counted


def test_old_activity_earns_no_readiness(db, user, v21):  # noqa: F811
    from portal.helpers import readiness_v21 as rv
    from tests.test_readiness_v21_tasks import _open
    _open(db, user, 'ug', '1')
    rv.attach_card(user)
    db.session.commit()
    d = str(uuid.uuid4())
    db.session.execute(text("INSERT INTO document_vault (id,user_id,name,file_url,category,is_active) VALUES (:i,:u,'d','x','resume',1)"), {'i': d, 'u': user})
    db.session.execute(text("INSERT INTO score_events (id,user_id,event_type,ref_id,points,status,occurred_at) VALUES (UUID(),:u,'document_uploaded',:r,2,'applied',UTC_TIMESTAMP())"), {'u': user, 'r': d})
    db.session.execute(text("INSERT INTO score_events (id,user_id,event_type,ref_id,points,status,occurred_at) VALUES (UUID(),:u,'m_onboarding_done_active',NULL,3,'applied',UTC_TIMESTAMP())"), {'u': user})
    db.session.commit()
    score.replay_legacy_activity(user)
    score.replay_legacy_activity(user)                     # again: nothing is paid twice
    card = rv.active_card(user)
    assert float(card['earned_score']) == 0.0              # playbook rule 1: activity is Streak Points only
    assert rv.score_row(user)['score'] == 0
