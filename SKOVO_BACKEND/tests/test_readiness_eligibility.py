"""Playbook v2.1: a task counts only on the cards it is listed for, and never pays twice."""
import json
import uuid

import pytest
from sqlalchemy import text

from portal.helpers import readiness_v21 as rv
from tests.test_readiness_playbook_config import ACTIONS
from tests.test_readiness_v21_tasks import _open, v21  # noqa: F401

CARDS = ('class10', 'inter', 'degree_foundation', 'degree_readiness', 'skill')


def _on(db, user, card_type):
    _open(db, user, 'ug', '1')
    rv.attach_card(user)
    db.session.execute(text("UPDATE student_stages SET card_type=:c WHERE user_id=:u AND status='active'"),
                       {'c': card_type, 'u': user})
    db.session.commit()


@pytest.mark.parametrize('card_type', CARDS)
def test_each_action_counts_only_on_its_cards(db, user, v21, card_type):  # noqa: F811
    _on(db, user, card_type)
    for key, (_, _, _, _, _, cards) in ACTIONS.items():
        out = rv.award(user, key, f'{key}:{uuid.uuid4()}')
        if card_type in cards:
            assert out['result'] != 'not_on_card', (card_type, key)
        else:
            assert out['result'] == 'not_on_card', (card_type, key)


@pytest.mark.parametrize('card_type', CARDS)
def test_listed_actions_are_only_the_cards_own(db, user, v21, card_type):  # noqa: F811
    _on(db, user, card_type)
    listed = {a['action_key'] for a in rv.next_actions(user, 100)}
    assert listed <= {k for k, v in ACTIONS.items() if card_type in v[5]}


def test_direct_evidence_for_another_card_is_refused(db, user, v21):  # noqa: F811
    _on(db, user, 'class10')
    assert rv.submit_evidence(user, 'exam_registration', url='https://x.y/z')['result'] == 'not_on_card'
    assert rv.submit_evidence(user, 'uploaded_document', url='https://x.y/z')['result'] == 'not_on_card'


def test_the_same_work_never_pays_twice(db, user, v21):  # noqa: F811
    _on(db, user, 'inter')
    assert rv.award(user, 'exam_roadmap', 'r1')['result'] == 'applied'
    assert rv.award(user, 'exam_roadmap', 'r1')['result'] in ('limit', 'duplicate')
    assert float(rv.active_card(user)['earned_score']) == 3.0


def test_changing_stage_applies_the_new_cards_tasks(db, user, v21):  # noqa: F811
    _on(db, user, 'class10')
    assert rv.award(user, 'interest_check', 'a')['result'] != 'not_on_card'
    _on(db, user, 'inter')
    assert rv.award(user, 'interest_check', 'b')['result'] == 'not_on_card'
    assert rv.award(user, 'exam_roadmap', 'b')['result'] != 'not_on_card'
