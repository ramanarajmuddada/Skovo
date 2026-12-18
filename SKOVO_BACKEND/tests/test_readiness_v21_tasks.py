"""Readiness v2.1 in-app tasks: forms, quizzes, limits, points through award()."""
import datetime
import uuid

import pytest
from sqlalchemy import text

from portal.helpers import readiness_v21_content as C
from portal.helpers.sp import call_proc_one
from tests.test_score_api import auth, body, client  # noqa: F401


def _open(db, user, group, sub=None):
    db.session.execute(text("DELETE FROM student_stages WHERE user_id=:u"), {'u': user})
    db.session.commit()
    call_proc_one('sp_stage_open', str(uuid.uuid4()), user, group, sub, None, None, None, None, None, None, None, None, None)
    db.session.commit()


@pytest.fixture
def v21(db):
    db.session.execute(text("UPDATE readiness_settings SET v21_enabled=1, monthly_cap=20"))
    db.session.execute(text("UPDATE score_actions SET limit_value=1 WHERE action_key='goal_update'"))
    db.session.commit()
    yield
    db.session.execute(text("UPDATE readiness_settings SET v21_enabled=0"))
    db.session.commit()


def _post(client, auth, user, path, payload=None):
    r = client.post(f'/v1/readiness/v21/{path}', json=payload or {}, headers=auth(user))
    b = body(r)
    return b.get('status', r.status_code), b['response']


def _earned(client, auth, user):
    r = client.get('/v1/readiness/v21/score/current', headers=auth(user))
    return body(r)['response']['card']['earned']


def _answer_quiz(client, auth, user, kind, key, right=True):
    code, q = _post(client, auth, user, 'quiz/start', {'kind': kind, 'key': key})
    assert code == 200, q
    bank = {
        'stream_explorer': next((s[3] for s in C.STREAMS if s[0] == key), None),
        'skill_quiz': C.APTITUDE,
        'skill_test': C.SKILL_TESTS.get(key, {}).get('basic'),
        'advanced_skill_test': C.SKILL_TESTS.get(key, {}).get('advanced'),
    }[kind]
    answers = {}
    for item in q['questions']:
        text_, opts, ans = bank[item['q']]
        pos = item['options'].index(opts[ans])
        answers[str(item['q'])] = pos if right else (pos + 1) % len(item['options'])
    # the client never sees the key: no answer fields in the question
    assert all(set(i) == {'q', 'text', 'options'} for i in q['questions'])
    return _post(client, auth, user, 'quiz/submit', {'attempt_id': q['attempt_id'], 'answers': answers})


def test_class10_tasks(client, auth, user, db, v21):
    _open(db, user, 'class_10')
    # interest check: +3 once
    code, r = _post(client, auth, user, 'tasks/interest', {'answers': [2, 2, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0]})
    assert code == 200 and r['applied'] == 3 and r['interest']['top'][0]['key'] == 'tech'
    assert _post(client, auth, user, 'tasks/interest', {'answers': [1] * 12})[1]['applied'] == 0
    assert _post(client, auth, user, 'tasks/interest', {'answers': [1] * 5})[0] == 400
    # goal then update (limit 1 update)
    code, r = _post(client, auth, user, 'tasks/goal', {'goal_type': 'stream', 'target': 'MPC then B.Tech', 'why': 'I like maths'})
    assert code == 200 and r['applied'] == 2
    assert _post(client, auth, user, 'tasks/goal', {'goal_type': 'stream', 'target': 'MPC then B.Tech'})[0] == 400
    assert _post(client, auth, user, 'tasks/goal', {'goal_type': 'role', 'target': 'Software Engineer'})[1]['applied'] == 1
    assert _post(client, auth, user, 'tasks/goal', {'goal_type': 'role', 'target': 'Data Analyst'})[1]['applied'] == 0
    # readiness check: 4 parts, +1 each, a part twice gives nothing
    for key, _, qs in C.READINESS_PARTS:
        assert _post(client, auth, user, 'tasks/readiness-part', {'part': key, 'answers': [3] * len(qs)})[1]['applied'] == 1
    assert _post(client, auth, user, 'tasks/readiness-part', {'part': 'know_yourself', 'answers': [3, 3, 3]})[1]['applied'] == 0
    # stream explorer pass gives +1, fail gives 0 and can retry, pass twice gives nothing more
    code, r = _answer_quiz(client, auth, user, 'stream_explorer', 'mpc', right=False)
    assert code == 200 and r['passed'] is False and r['applied'] == 0
    code, r = _answer_quiz(client, auth, user, 'stream_explorer', 'mpc')
    assert r['passed'] and r['applied'] == 1
    assert _post(client, auth, user, 'quiz/start', {'kind': 'stream_explorer', 'key': 'mpc'})[0] == 400
    # skill quiz repeatable (4 a month)
    assert _answer_quiz(client, auth, user, 'skill_quiz', None)[1]['applied'] == 1
    # not on this card
    assert _post(client, auth, user, 'tasks/domain', {'domain': 'software'})[0] == 400
    assert _post(client, auth, user, 'quiz/start', {'kind': 'skill_test', 'key': 'software'})[0] == 400
    assert _post(client, auth, user, 'tasks/career-plan', {'roles': ['a1', 'b1'], 'employers': ['c1', 'd1']})[0] == 400
    # 3 + 2 + 1 + 4 + 1 + 1 = 12
    assert _earned(client, auth, user) == 12
    cat = body(client.get('/v1/readiness/v21/tasks', headers=auth(user)))['response']
    assert cat['card_type'] == 'class10' and cat['meta']['passed']['stream_explorer'] == ['mpc']
    assert {t['action_key'] for t in cat['tasks']} >= {'interest_check', 'set_goal', 'stream_explorer'}


def test_degree_foundation_tasks(client, auth, user, db, v21):
    _open(db, user, 'ug', '1')
    assert _post(client, auth, user, 'tasks/domain', {'domain': 'nope'})[0] == 400
    assert _post(client, auth, user, 'tasks/domain', {'domain': 'software'})[1]['applied'] == 3
    assert _post(client, auth, user, 'tasks/domain', {'domain': 'software'})[0] == 400
    assert _post(client, auth, user, 'tasks/domain', {'domain': 'data'})[1]['applied'] == 1
    # roadmap: points only after the first milestone is done
    assert _post(client, auth, user, 'tasks/skill-roadmap', {'domain': 'data', 'milestones': ['Learn SQL', 'Learn Python']})[0] == 400
    code, r = _post(client, auth, user, 'tasks/skill-roadmap', {'domain': 'data', 'milestones': ['Learn SQL', 'Learn Python', 'Build a dashboard']})
    assert code == 200 and r['applied'] == 0
    assert _post(client, auth, user, 'tasks/skill-roadmap-done', {'index': 9})[0] == 400
    assert _post(client, auth, user, 'tasks/skill-roadmap-done', {'index': 0})[1]['applied'] == 3
    # skill test: +3 per domain, same domain twice does nothing
    assert _answer_quiz(client, auth, user, 'skill_test', 'software')[1]['applied'] == 3
    assert _post(client, auth, user, 'quiz/start', {'kind': 'skill_test', 'key': 'software'})[0] == 400
    assert _answer_quiz(client, auth, user, 'skill_test', 'data')[1]['applied'] == 3
    # 3 + 1 + 3 + 3 + 3 = 13
    assert _earned(client, auth, user) == 13


def test_inter_and_readiness_cards(client, auth, user, db, v21):
    _open(db, user, 'intermediate', '1')
    soon = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
    later = (datetime.date.today() + datetime.timedelta(days=90)).isoformat()
    past = (datetime.date.today() - datetime.timedelta(days=2)).isoformat()
    steps = [{'title': 'Finish syllabus', 'date': soon}, {'title': 'Mock exams', 'date': later}, {'title': 'Apply', 'date': later}]
    assert _post(client, auth, user, 'tasks/exam-roadmap', {'exam': 'JEE Main', 'milestones': steps[:2]})[0] == 400
    assert _post(client, auth, user, 'tasks/exam-roadmap', {'exam': 'JEE Main', 'milestones': [{'title': 'Old step', 'date': past}] + steps[1:]})[0] == 400
    assert _post(client, auth, user, 'tasks/exam-roadmap', {'exam': 'JEE Main', 'milestones': steps})[1]['applied'] == 3
    colleges = [{'name': f'College number {i}', 'reason': 'Good placements and labs'} for i in range(5)]
    assert _post(client, auth, user, 'tasks/shortlist', {'colleges': colleges[:4]})[0] == 400
    assert _post(client, auth, user, 'tasks/shortlist', {'colleges': colleges[:4] + [{'name': 'College number 1', 'reason': 'Same college twice'}]})[0] == 400
    assert _post(client, auth, user, 'tasks/shortlist', {'colleges': colleges})[1]['applied'] == 3


def test_degree_readiness_and_skill_cards(client, auth, user, db, v21):
    _open(db, user, 'ug', '4')
    assert _post(client, auth, user, 'tasks/career-plan', {'roles': ['Developer'], 'employers': ['TCS', 'Infosys']})[0] == 400
    assert _post(client, auth, user, 'tasks/career-plan', {'roles': ['Developer', 'Tester'], 'employers': ['TCS', 'Infosys']})[1]['applied'] == 1
    # portfolio needs 2 passed projects and a public document
    assert _post(client, auth, user, 'tasks/portfolio')[0] == 400
    # advanced test is only on the Skill Card
    assert _post(client, auth, user, 'quiz/start', {'kind': 'advanced_skill_test', 'key': 'software'})[0] == 400


def test_off_switch_and_login(client, auth, user, db):
    db.session.execute(text("UPDATE readiness_settings SET v21_enabled=0")); db.session.commit()
    assert _post(client, auth, user, 'tasks/goal', {'goal_type': 'role', 'target': 'Engineer'})[0] == 400
    assert client.post('/v1/readiness/v21/tasks/goal', json={}).status_code in (401, 422)


def test_content_is_well_formed():
    banks = [C.APTITUDE] + [s[3] for s in C.STREAMS] + [b for d in C.SKILL_TESTS.values() for b in d.values()]
    for bank in banks:
        for q, opts, right in bank:
            assert 0 <= right < len(opts) and len(set(opts)) == len(opts) and q
    assert set(C.SKILL_TESTS) == set(C.DOMAINS) and len(C.STREAMS) == 8 and len(C.INTEREST_ITEMS) == 12
    assert all(len(d) == 2 and all(len(v) == 5 for v in d.values()) for d in C.SKILL_TESTS.values())
