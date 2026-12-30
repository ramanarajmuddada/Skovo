"""v2.1: deleting a document, or a community you created, takes its readiness points back."""
import uuid

import pytest
from sqlalchemy import text

from portal.helpers import readiness_v21 as rv
from portal.helpers import score
from portal.helpers.sql_file import apply_sql_file
from tests.test_readiness_v21_tasks import _open, v21  # noqa: F401
from tests.test_score_api import auth, body, client  # noqa: F401


@pytest.fixture(autouse=True)
def proc(db, v21):  # noqa: F811
    apply_sql_file('database/stored_procedures/readiness_v21.sql', only_containing='sp_rv_activity_sync')
    apply_sql_file('database/stored_procedures/readiness_v21.sql', only_containing='sp_spv_activity_sync')
    yield


def _earned(db, user):
    db.session.commit()
    return float(db.session.execute(text(
        "SELECT earned_score FROM student_stages WHERE user_id=:u AND status='active' AND card_type IS NOT NULL"),
        {'u': user}).scalar() or 0)


def test_deleted_document_takes_its_points_back(db, user):
    _open(db, user, 'class_10')
    rv.attach_card(user)
    db.session.commit()
    d = str(uuid.uuid4())
    db.session.execute(text("INSERT INTO document_vault (id,user_id,name,file_url,category,is_active) VALUES (:i,:u,'d','x','resume',1)"),
                       {'i': d, 'u': user})
    db.session.commit()
    score.award(user, score.DOCUMENT_UPLOADED, ref_id=d)
    assert _earned(db, user) == 2
    score.sync_vault(user)
    assert _earned(db, user) == 2                      # still there: nothing taken
    db.session.execute(text("UPDATE document_vault SET is_active=0 WHERE id=:i"), {'i': d})
    db.session.commit()
    score.sync_vault(user)
    assert _earned(db, user) == 0


def test_deleted_community_takes_its_points_back(db, user):
    _open(db, user, 'class_10')
    rv.attach_card(user)
    db.session.commit()
    g = str(uuid.uuid4())
    db.session.execute(text("INSERT INTO `groups` (id, name) VALUES (:i, 'tmp')"), {'i': g})
    db.session.commit()
    score.award(user, score.COMMUNITY_CREATED, ref_id=g)
    assert _earned(db, user) == 2
    score.sync_ref(g)
    assert _earned(db, user) == 2
    db.session.execute(text("UPDATE `groups` SET deleted_at=UTC_TIMESTAMP() WHERE id=:i"), {'i': g})
    db.session.commit()
    score.sync_ref(g)
    assert _earned(db, user) == 0
    db.session.execute(text("DELETE FROM `groups` WHERE id=:i"), {'i': g})
    db.session.commit()


def test_finished_activities_show_as_done(db, user):
    from portal.helpers import readiness_v21_tasks as T
    _open(db, user, 'class_10')
    rv.attach_card(user)
    db.session.commit()
    assert T.catalogue(user)['meta']['earned'] == []
    g = str(uuid.uuid4())
    db.session.execute(text("INSERT INTO `groups` (id, name) VALUES (:i, 'tmp')"), {'i': g})
    db.session.commit()
    score.award(user, score.COMMUNITY_CREATED, ref_id=g)
    assert T.catalogue(user)['meta']['earned'] == ['created_community']
    db.session.execute(text("UPDATE `groups` SET deleted_at=UTC_TIMESTAMP() WHERE id=:i"), {'i': g})
    db.session.commit()
    score.sync_ref(g)
    assert T.catalogue(user)['meta']['earned'] == []      # undone: open again
    db.session.execute(text("DELETE FROM `groups` WHERE id=:i"), {'i': g})
    db.session.commit()
