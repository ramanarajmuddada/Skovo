"""Old readiness engine (v2.1 off): undoing an activity takes its points back; redoing pays once."""
import uuid

import pytest
from sqlalchemy import text

from portal.helpers import score
from tests.test_score_api import auth, body, client  # noqa: F401


@pytest.fixture(autouse=True)
def old_engine(db):
    db.session.execute(text("UPDATE readiness_settings SET v21_enabled=0"))
    db.session.commit()
    yield


def _pts(db, user):
    db.session.commit()
    return float(db.session.execute(text("SELECT IFNULL(SUM(points),0) FROM score_events WHERE user_id=:u"), {'u': user}).scalar())


def _sync(db, user):
    score.sync_activities(user)
    score.sync_vault(user)
    db.session.commit()


def test_join_then_leave_then_rejoin(db, user):
    g = str(uuid.uuid4())
    db.session.execute(text("INSERT INTO group_memberships (id,user_id,group_id,status,created_at) VALUES (:i,:u,:g,'active',UTC_TIMESTAMP())"),
                       {'i': str(uuid.uuid4()), 'u': user, 'g': g})
    db.session.commit()
    score.award(user, score.COMMUNITY_JOIN, ref_id=g)
    score.award(user, score.COMMUNITY_JOIN, ref_id=g)          # twice: pays once
    first = _pts(db, user)
    assert first > 0
    _sync(db, user)
    assert _pts(db, user) == first
    db.session.execute(text("UPDATE group_memberships SET status='left' WHERE group_id=:g"), {'g': g})
    db.session.commit()
    _sync(db, user)
    assert _pts(db, user) == 0
    db.session.execute(text("UPDATE group_memberships SET status='active' WHERE group_id=:g"), {'g': g})
    db.session.commit()
    score.award(user, score.COMMUNITY_JOIN, ref_id=g)
    score.award(user, score.COMMUNITY_JOIN, ref_id=g)
    assert _pts(db, user) == first


def test_deleted_post_takes_points_back(db, user):
    p = str(uuid.uuid4())
    db.session.execute(text("INSERT INTO group_posts (id,group_id,user_id,content,created_at) VALUES (:i,:g,:u,'hi',UTC_TIMESTAMP())"),
                       {'i': p, 'g': str(uuid.uuid4()), 'u': user})
    db.session.commit()
    score.award(user, score.COMMUNITY_POST, ref_id=p)
    assert _pts(db, user) > 0
    db.session.execute(text("UPDATE group_posts SET deleted_at=UTC_TIMESTAMP() WHERE id=:i"), {'i': p})
    db.session.commit()
    _sync(db, user)
    assert _pts(db, user) == 0


def test_deleted_document_and_profile_complete(db, user):
    ids = {}
    for cat in score.VAULT_FOLDERS:
        ids[cat] = str(uuid.uuid4())
        db.session.execute(text("INSERT INTO document_vault (id,user_id,name,file_url,category,is_active) VALUES (:i,:u,'d','x',:c,1)"),
                           {'i': ids[cat], 'u': user, 'c': cat})
    db.session.commit()
    for cat in score.VAULT_FOLDERS:
        score.award(user, score.DOCUMENT_UPLOADED, ref_id=ids[cat])
    score.award_vault_complete(user)
    full = _pts(db, user)
    assert full > 0
    db.session.execute(text("UPDATE document_vault SET is_active=0 WHERE id=:i"), {'i': ids['resume']})
    db.session.commit()
    _sync(db, user)
    assert _pts(db, user) < full
    # putting the document back and syncing again must not pay twice
    db.session.execute(text("UPDATE document_vault SET is_active=1 WHERE id=:i"), {'i': ids['resume']})
    db.session.commit()
    score.award(user, score.DOCUMENT_UPLOADED, ref_id=ids['resume'])
    score.award_vault_complete(user)
    assert _pts(db, user) == full
