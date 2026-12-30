"""Readiness v2.1 -- the in-app tasks (goal, domain, roadmaps, shortlist, quizzes ...).

Each task checks its own rules here, saves what the student did in `rv_task_state`,
then asks readiness_v21.award() for the points. award() is the only writer of points,
so limits, pillar buckets and the monthly cap still apply.
"""
import datetime
import json
import math
import random
import uuid

from sqlalchemy import text

from portal.models import db
from portal.helpers import readiness_v21 as rv
from portal.helpers import readiness_v21_content as C
from portal.helpers.sp import call_proc_one

TABLE = """CREATE TABLE IF NOT EXISTS `rv_task_state` (
  `id`         CHAR(36)    NOT NULL,
  `user_id`    CHAR(36)    NOT NULL,
  `card_id`    CHAR(36)    NOT NULL,
  `kind`       VARCHAR(30) NOT NULL,
  `ref`        VARCHAR(80) NOT NULL,
  `data`       JSON        NULL,
  `status`     VARCHAR(12) NOT NULL DEFAULT 'done',
  `created_at` DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME    NULL ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_rvts` (`user_id`, `card_id`, `kind`, `ref`),
  KEY `ix_rvts_card` (`card_id`, `kind`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci"""

QUIZ_SIZE = {'stream_explorer': 3, 'skill_quiz': 5, 'skill_test': 5, 'advanced_skill_test': 5}


class TaskError(Exception):
    """A problem the student can fix; the message is shown to them."""


def ensure_table():
    db.session.execute(text(TABLE))


# ── small helpers ────────────────────────────────────────────────────────────

def _card(user_id):
    if not rv.enabled():
        raise TaskError('Readiness tasks are not switched on yet.')
    card = rv.active_card(user_id) or rv.attach_card(user_id)
    if not card or not card.get('card_type'):
        raise TaskError('Your Journey Card is not set up yet. Complete your education details first.')
    return card


def _on_card(card, key):
    a = call_proc_one('sp_rv_action_get', key)
    return bool(a and a.get('is_active') and card['card_type'] in rv._json(a.get('card_types'), []))


def _need(card, key, what):
    if not _on_card(card, key):
        raise TaskError(f'{what} does not count on your current card.')


def _rows(card, kind):
    rs = db.session.execute(text(
        "SELECT id, ref, data, status, created_at FROM rv_task_state WHERE card_id=:c AND kind=:k ORDER BY created_at"),
        {'c': card['id'], 'k': kind}).mappings().all()
    out = []
    for r in rs:
        d = r['data']
        out.append({'id': r['id'], 'ref': r['ref'], 'data': json.loads(d) if isinstance(d, (str, bytes)) else (d or {}),
                    'status': r['status'], 'created_at': r['created_at']})
    return out


def _put(user_id, card, kind, ref, data, status='done'):
    """Insert one row; returns False if this (kind, ref) already exists."""
    r = db.session.execute(text(
        "INSERT IGNORE INTO rv_task_state (id, user_id, card_id, kind, ref, data, status) "
        "VALUES (:i, :u, :c, :k, :r, :d, :s)"),
        {'i': str(uuid.uuid4()), 'u': user_id, 'c': card['id'], 'k': kind, 'r': ref[:80],
         'd': json.dumps(data), 's': status})
    return r.rowcount == 1


def _words(s, lo=3, hi=300):
    s = (s or '').strip()
    return s if lo <= len(s) <= hi else None


def _award(user_id, card, key, ref, label):
    res = rv.award(user_id, key, f'{card["id"][:8]}:{ref}'[:60], card_id=card['id'], meta={'task': key})
    r = res.get('result')
    if r in ('applied', 'split'):
        msg = f'+{res.get("applied", 0)} points for {label}.'
        if res.get('saved'):
            msg += f' {res["saved"]} more saved for next month.'
    elif r == 'saved':
        msg = f'Done. Your monthly limit is full, so {res.get("saved", 0)} points are saved for next month.'
    elif r in ('limit', 'capped'):
        msg = 'Done. You already earned the most points for this task.'
    elif r == 'duplicate':
        msg = 'Done. Points for this were already added.'
    else:
        msg = 'Done.'
    return {'result': r, 'applied': res.get('applied', 0), 'saved': res.get('saved', 0), 'message': msg}


# ── the list of tasks and where the student is ──────────────────────────────

ACTIVITY_KEYS = ('finished_onboarding', 'completed_profile', 'uploaded_document', 'joined_community', 'created_community',
                 'attended_cohort', 'applied_opportunity')


def catalogue(user_id):
    card = (rv.active_card(user_id) or rv.attach_card(user_id)) if rv.enabled() else None
    if not card or not card.get('card_type'):
        return {'card_type': None, 'tasks': [], 'meta': {}}
    ensure_table()
    stored = {}
    for kind in ('interest', 'readiness_part', 'goal', 'domain', 'exam_roadmap', 'shortlist', 'skill_roadmap',
                 'career_plan', 'portfolio'):
        stored[kind] = _rows(card, kind)
    passed = {}
    for r in _rows(card, 'quiz'):
        if r['status'] == 'passed':
            passed.setdefault(r['data'].get('kind'), set()).add(r['data'].get('key'))
    meta = {
        'interest_items': [{'i': i, 'text': t} for i, (_, t) in enumerate(C.INTEREST_ITEMS)],
        'readiness_parts': [{'key': k, 'label': lbl, 'questions': q} for k, lbl, q in C.READINESS_PARTS],
        'goal_types': C.GOAL_TYPES, 'domains': C.DOMAINS,
        'streams': [{'key': k, 'label': lbl, 'summary': summ} for k, lbl, summ, _ in C.STREAMS],
        'passed': {k: sorted(v) for k, v in passed.items()},
        'goal': (stored['goal'][-1]['data'] if stored['goal'] else None),
        'domain': (stored['domain'][-1]['data'].get('domain') if stored['domain'] else None),
        'roadmap': (stored['skill_roadmap'][-1]['data'] if stored['skill_roadmap'] else None),
        'interest_result': (stored['interest'][-1]['data'] if stored['interest'] else None),
        'parts_done': [r['ref'].split(':')[-1] for r in stored['readiness_part']],
        'has_exam_roadmap': bool(stored['exam_roadmap']), 'has_shortlist': bool(stored['shortlist']),
        'has_career_plan': bool(stored['career_plan']), 'has_portfolio': bool(stored['portfolio']),
    }
    # Activities finished anywhere in the app (not through a form here): done once they have paid.
    meta['earned'] = [k for k in ACTIVITY_KEYS
                      if rv._int((rv.call_proc_one('sp_rv_card_action_count', card['id'], k, None) or {}).get('n')) > 0]
    rows = []
    for a in rv.call_proc('sp_rv_actions_list', card['card_type'], 1) or []:
        if a['checked_by'] == 'app' and a['action_key'] != 'mock_test':
            rows.append({'action_key': a['action_key'], 'label': a['label'], 'evidence': a.get('evidence'),
                         'points': int(a['points']), 'pillar': a['pillar'], 'limit_type': a['limit_type'],
                         'limit_value': a.get('limit_value')})
    return {'card_type': card['card_type'], 'tasks': rows, 'meta': meta}


# ── forms ────────────────────────────────────────────────────────────────────

def submit_interest(user_id, answers):
    card = _card(user_id)
    _need(card, 'interest_check', 'The interest check')
    if not isinstance(answers, list) or len(answers) != len(C.INTEREST_ITEMS) or any(a not in (0, 1, 2) for a in answers):
        raise TaskError('Answer all 12 questions.')
    ensure_table()
    score = {}
    for (theme, _), a in zip(C.INTEREST_ITEMS, answers):
        score[theme] = score.get(theme, 0) + a
    top = sorted(score, key=lambda t: -score[t])[:3]
    result = {'scores': score, 'top': [{'key': t, 'label': C.INTEREST_THEMES[t]} for t in top]}
    _put(user_id, card, 'interest', 'main', result)
    out = _award(user_id, card, 'interest_check', 'main', 'the interest check')
    return {**out, 'result': out['result'], 'interest': result}


def submit_readiness_part(user_id, part, answers):
    card = _card(user_id)
    _need(card, 'readiness_check', 'The readiness check')
    spec = next((p for p in C.READINESS_PARTS if p[0] == part), None)
    if not spec:
        raise TaskError('Unknown part.')
    if not isinstance(answers, list) or len(answers) != len(spec[2]) or any(a not in (1, 2, 3, 4) for a in answers):
        raise TaskError('Answer every question in this part.')
    ensure_table()
    _put(user_id, card, 'readiness_part', f'{card["id"]}:{part}', {'answers': answers})
    return _award(user_id, card, 'readiness_check', part, 'this part of the readiness check')


def submit_goal(user_id, goal_type, target, why):
    card = _card(user_id)
    if goal_type not in C.GOAL_TYPES:
        raise TaskError('Choose what kind of goal this is.')
    target = _words(target, 3, 120)
    if not target:
        raise TaskError('Write a clear target, for example "B.Tech Computer Science at JNTU" or "Data Analyst".')
    why = _words(why, 0, 300) or ''
    ensure_table()
    rows = _rows(card, 'goal')
    first = not rows
    key = 'set_goal' if first else 'goal_update'
    _need(card, key, 'This goal task')
    if rows and rows[-1]['data'].get('target', '').strip().lower() == target.lower():
        raise TaskError('That is the same as your current goal. Write a new target to update it.')
    _put(user_id, card, 'goal', str(uuid.uuid4()), {'goal_type': goal_type, 'target': target, 'why': why})
    out = _award(user_id, card, key, 'first' if first else f'u{len(rows)}',
                 'setting your goal' if first else 'updating your goal')
    return {**out, 'goal': {'goal_type': goal_type, 'target': target, 'why': why}}


def submit_domain(user_id, domain):
    card = _card(user_id)
    if domain not in C.DOMAINS:
        raise TaskError('Choose a domain from the list.')
    ensure_table()
    rows = _rows(card, 'domain')
    first = not rows
    key = 'pick_domain' if first else 'domain_change'
    _need(card, key, 'Choosing a domain')
    if rows and rows[-1]['data'].get('domain') == domain:
        raise TaskError('That is already your domain. Pick a different one to change it.')
    _put(user_id, card, 'domain', str(uuid.uuid4()), {'domain': domain, 'label': C.DOMAINS[domain]})
    return _award(user_id, card, key, f'{len(rows)}:{domain}', 'choosing your domain' if first else 'changing your domain')


def _future_dates(items):
    today = datetime.date.today()
    last = None
    out = []
    for m in items:
        title = _words((m or {}).get('title'), 3, 120)
        try:
            d = datetime.date.fromisoformat(str((m or {}).get('date') or '')[:10])
        except ValueError:
            d = None
        if not title or not d:
            raise TaskError('Each step needs a name and a date.')
        if d < today:
            raise TaskError('Dates must be today or later.')
        if last and d < last:
            raise TaskError('Put the steps in date order.')
        last = d
        out.append({'title': title, 'date': d.isoformat()})
    return out


def submit_exam_roadmap(user_id, exam, milestones):
    card = _card(user_id)
    _need(card, 'exam_roadmap', 'The exam roadmap')
    exam = _words(exam, 2, 80)
    if not exam:
        raise TaskError('Write the name of the exam.')
    if not isinstance(milestones, list) or len(milestones) < 3:
        raise TaskError('Add at least 3 steps with dates.')
    steps = _future_dates(milestones[:12])
    ensure_table()
    if not _put(user_id, card, 'exam_roadmap', 'main', {'exam': exam, 'milestones': steps}):
        raise TaskError('You already made your exam roadmap for this card.')
    return _award(user_id, card, 'exam_roadmap', 'main', 'your exam roadmap')


def submit_shortlist(user_id, colleges):
    card = _card(user_id)
    _need(card, 'college_shortlist', 'The college shortlist')
    if not isinstance(colleges, list):
        raise TaskError('Add at least 5 colleges.')
    seen, out = set(), []
    for c in colleges[:20]:
        name = _words((c or {}).get('name'), 3, 160)
        reason = _words((c or {}).get('reason'), 10, 300)
        if not name or not reason:
            raise TaskError('Each college needs a name and a reason (at least 10 letters).')
        if name.lower() in seen:
            raise TaskError(f'{name} is listed twice.')
        seen.add(name.lower())
        out.append({'name': name, 'reason': reason, 'college_id': (c or {}).get('college_id')})
    if len(out) < 5:
        raise TaskError('Add at least 5 different colleges, each with a reason.')
    ensure_table()
    if not _put(user_id, card, 'shortlist', 'main', {'colleges': out}):
        raise TaskError('You already made your shortlist for this card.')
    return _award(user_id, card, 'college_shortlist', 'main', 'your college shortlist')


def submit_skill_roadmap(user_id, domain, steps):
    card = _card(user_id)
    _need(card, 'skill_roadmap', 'The skill roadmap')
    if domain not in C.DOMAINS:
        raise TaskError('Choose a domain from the list.')
    if not isinstance(steps, list) or len(steps) < 3:
        raise TaskError('Add at least 3 milestones.')
    items = []
    for s in steps[:10]:
        t = _words(s if isinstance(s, str) else (s or {}).get('title'), 3, 120)
        if not t:
            raise TaskError('Each milestone needs a short name.')
        items.append({'title': t, 'done': False})
    ensure_table()
    if not _put(user_id, card, 'skill_roadmap', 'main', {'domain': domain, 'label': C.DOMAINS[domain], 'milestones': items}):
        raise TaskError('You already have a skill roadmap on this card.')
    return {'result': 'created', 'applied': 0, 'saved': 0,
            'message': 'Roadmap saved. Finish your first milestone to earn the points.'}


def finish_milestone(user_id, index):
    card = _card(user_id)
    ensure_table()
    row = next(iter(_rows(card, 'skill_roadmap')), None)
    if not row:
        raise TaskError('Make your roadmap first.')
    ms = row['data']['milestones']
    if not isinstance(index, int) or not 0 <= index < len(ms):
        raise TaskError('Unknown milestone.')
    ms[index]['done'] = True
    db.session.execute(text("UPDATE rv_task_state SET data=:d WHERE id=:i"), {'d': json.dumps(row['data']), 'i': row['id']})
    out = _award(user_id, card, 'skill_roadmap', 'main', 'finishing your first milestone')
    return {**out, 'roadmap': row['data']}


def submit_career_plan(user_id, roles, employers):
    card = _card(user_id)
    _need(card, 'career_plan', 'The career plan')

    def clean(xs):
        out = []
        for x in (xs if isinstance(xs, list) else [])[:10]:
            v = _words(x, 2, 80)
            if v and v.lower() not in [o.lower() for o in out]:
                out.append(v)
        return out
    roles, employers = clean(roles), clean(employers)
    if len(roles) < 2 or len(employers) < 2:
        raise TaskError('List at least 2 target roles and 2 employers.')
    ensure_table()
    if not _put(user_id, card, 'career_plan', 'main', {'roles': roles, 'employers': employers}):
        raise TaskError('You already made your career plan for this card.')
    return _award(user_id, card, 'career_plan', 'main', 'your career plan')


def claim_portfolio(user_id):
    card = _card(user_id)
    _need(card, 'portfolio', 'The portfolio')
    ensure_table()
    projects = db.session.execute(text(
        "SELECT COUNT(*) FROM score_events WHERE card_id=:c AND event_type='project' AND status='applied'"),
        {'c': card['id']}).scalar() or 0
    public_docs = db.session.execute(text(
        "SELECT COUNT(*) FROM document_vault WHERE user_id=:u AND is_public=1"),
        {'u': user_id}).scalar() or 0
    if projects < 2:
        raise TaskError(f'You need 2 projects passed by an achiever. You have {projects}.')
    if public_docs < 1:
        raise TaskError('Make at least one document public in your vault so your profile shows your work.')
    _put(user_id, card, 'portfolio', 'main', {'projects': int(projects), 'public_docs': int(public_docs)})
    return _award(user_id, card, 'portfolio', 'main', 'your portfolio')


# ── quizzes ──────────────────────────────────────────────────────────────────

def _bank(kind, key):
    """-> (list of questions, how many to ask)"""
    if kind == 'stream_explorer':
        m = next((s for s in C.STREAMS if s[0] == key), None)
        return (list(m[3]) if m else None), QUIZ_SIZE[kind]
    if kind == 'skill_quiz':
        return list(C.APTITUDE), QUIZ_SIZE[kind]
    if kind in ('skill_test', 'advanced_skill_test'):
        lvl = 'basic' if kind == 'skill_test' else 'advanced'
        return (list(C.SKILL_TESTS[key][lvl]) if key in C.SKILL_TESTS else None), QUIZ_SIZE[kind]
    return None, 0


def start_quiz(user_id, kind, key):
    card = _card(user_id)
    _need(card, kind, 'This quiz')
    bank, n = _bank(kind, key or '')
    if not bank:
        raise TaskError('Choose what you want to be tested on.')
    ensure_table()
    if kind != 'skill_quiz':
        done = {r['data'].get('key') for r in _rows(card, 'quiz') if r['status'] == 'passed' and r['data'].get('kind') == kind}
        if key in done:
            raise TaskError('You already passed this one on this card.')
    idx = random.sample(range(len(bank)), min(n, len(bank)))
    order = {}
    qs = []
    for qi in idx:
        text_, opts, right = bank[qi]
        perm = list(range(len(opts)))
        random.shuffle(perm)
        order[qi] = perm.index(right)
        qs.append({'q': qi, 'text': text_, 'options': [opts[p] for p in perm]})
    attempt = str(uuid.uuid4())
    _put(user_id, card, 'quiz', attempt, {'kind': kind, 'key': key or '', 'answer_key': {str(k): v for k, v in order.items()},
                                          'started': datetime.datetime.utcnow().isoformat()}, 'open')
    return {'attempt_id': attempt, 'kind': kind, 'key': key or '', 'questions': qs,
            'pass_needed': math.ceil(len(qs) * C.PASS_FRACTION)}


def submit_quiz(user_id, attempt_id, answers):
    card = _card(user_id)
    ensure_table()
    row = next((r for r in _rows(card, 'quiz') if r['ref'] == attempt_id), None)
    if not row or row['status'] != 'open':
        raise TaskError('This quiz is not open any more. Start it again.')
    d = row['data']
    key_map = d['answer_key']
    if not isinstance(answers, dict) or set(answers) != set(key_map):
        raise TaskError('Answer every question.')
    correct = sum(1 for q, right in key_map.items() if answers.get(q) == right)
    total = len(key_map)
    passed = correct >= math.ceil(total * C.PASS_FRACTION)
    d.update({'correct': correct, 'total': total})
    db.session.execute(text("UPDATE rv_task_state SET data=:d, status=:s WHERE id=:i"),
                       {'d': json.dumps(d), 's': 'passed' if passed else 'failed', 'i': row['id']})
    out = {'passed': passed, 'correct': correct, 'total': total, 'applied': 0, 'saved': 0, 'result': 'failed'}
    if not passed:
        out['message'] = f'You got {correct} of {total}. You need {math.ceil(total * C.PASS_FRACTION)} to pass. Try again.'
        return out
    kind, key = d['kind'], d['key']
    ref = attempt_id[:12] if kind == 'skill_quiz' else (key or 'main')
    award = _award(user_id, card, kind, ref, 'passing this quiz')
    out.update(award)
    out['message'] = f'Passed with {correct} of {total}. ' + award['message']
    return out
