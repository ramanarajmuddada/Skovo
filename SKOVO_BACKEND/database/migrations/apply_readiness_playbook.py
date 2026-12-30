"""Bring the live readiness points in line with Readiness Score Playbook v2.1 (founder, 30 Dec 2026).

1. Everyday activity (onboarding, profile, documents, communities, cohort attendance, applications,
   "complete a cohort") earns Streak Points only: those actions are switched off and the readiness points
   they already gave are voided (the rows stay, marked 'voided').
2. Cohort task (+2, +3 at 7/10) and Skill test (+3) are on again. Approved cohort tasks since the card
   started are paid once each.
3. Completion points follow the bands (30 / 25 / 22 / 18) with the one-band boost at 65+ earned.
4. Every card and Readiness Index is rebuilt.

Dry run by default. From SKOVO_BACKEND:  COMMIT=1 python database/migrations/apply_readiness_playbook.py
"""
import json
import os
import uuid

from sqlalchemy import text

import _bootstrap  # noqa: F401
from portal import InitApp
from portal.models import db
from portal.helpers import readiness_v21 as rv
from portal.helpers.sp import call_proc_one

app = InitApp().app()
COMMIT = os.environ.get('COMMIT') == '1'
OFF = ('finished_onboarding', 'completed_profile', 'uploaded_document', 'joined_community', 'created_community',
       'attended_cohort', 'applied_opportunity', 'completed_cohort')
ON = ('cohort_task', 'skill_test')


def main():
    with app.app_context():
        s = rv.settings()
        # 1. activity actions off, their readiness points voided
        users = {r[0] for r in db.session.execute(text(
            "SELECT DISTINCT user_id FROM score_events WHERE event_type IN :k AND card_id IS NOT NULL "
            "AND status IN ('applied','saved','capped')").bindparams(__import__('sqlalchemy').bindparam('k', expanding=True)),
            {'k': list(OFF)})}
        n_void = db.session.execute(text(
            "UPDATE score_events SET status='voided' WHERE event_type IN :k AND card_id IS NOT NULL "
            "AND status IN ('applied','saved','capped')").bindparams(__import__('sqlalchemy').bindparam('k', expanding=True)),
            {'k': list(OFF)}).rowcount
        db.session.execute(text("UPDATE score_actions SET is_active=0 WHERE action_key IN :k").bindparams(
            __import__('sqlalchemy').bindparam('k', expanding=True)), {'k': list(OFF)})
        # 2. cohort task and skill test on
        db.session.execute(text("UPDATE score_actions SET is_active=1 WHERE action_key IN :k").bindparams(
            __import__('sqlalchemy').bindparam('k', expanding=True)), {'k': list(ON)})
        db.session.execute(text("UPDATE score_actions SET bonus_min_mark=7 WHERE action_key='cohort_task' AND bonus_points IS NOT NULL"))
        db.session.flush()
        paid = 0
        for sub in db.session.execute(text(
                "SELECT ts.user_id, ts.task_id, ts.mentor_score, ts.reviewed_by FROM task_submissions ts "
                "JOIN student_stages st ON st.user_id = ts.user_id AND st.status = 'active' AND st.card_type IS NOT NULL "
                "WHERE ts.status = 'approved' AND ts.reviewed_at >= st.started_at")).mappings().all():
            r = rv.award(sub['user_id'], 'cohort_task', sub['task_id'], mark=sub['mentor_score'],
                         source='achiever', actor_id=sub['reviewed_by']) or {}
            paid += int(r.get('applied', 0) or 0) + int(r.get('saved', 0) or 0)
            users.add(sub['user_id'])
        db.session.flush()
        # 3. completion points by band
        fixed = []
        for c in db.session.execute(text(
                "SELECT id FROM student_stages WHERE completion_status='awarded' AND card_type IS NOT NULL "
                "AND card_type <> 'skill' AND result_band IS NOT NULL")).fetchall():
            rv.recompute_card(c[0])
            card = call_proc_one('sp_rv_card_get', c[0])
            row = next((b for b in rv._bands() if b['band'] == card['result_band']), None)
            if not row or row.get('is_pending'):
                continue
            pts, boost = rv.completion_for(card, row, s)
            if pts != int(card['completion_points'] or 0):
                fixed.append((card['user_id'], int(card['completion_points'] or 0), pts))
                call_proc_one('sp_rv_card_save', card['id'], None, None, None, boost, pts, None)
                call_proc_one('sp_rv_event_add', str(uuid.uuid4()), card['user_id'], card['id'], 'completion', None, pts,
                              'applied', None, f"completion:fix:{card['result_band']}", None, 'admin', None,
                              int(s.get('config_version') or 1), json.dumps({'band': card['result_band'], 'boost': boost}))
            users.add(card['user_id'])
        # 4. rebuild
        for uid in users:
            for c in rv.call_proc('sp_rv_cards_for_user', uid) or []:
                rv.recompute_card(c['id'])
            rv.refresh_index(uid, s)
        print(f"MODE {'COMMIT' if COMMIT else 'DRY-RUN'}: voided {n_void} readiness rows, cohort tasks paid {paid} points, "
              f"completion fixed on {len(fixed)} cards {fixed[:10]}, rebuilt {len(users)} students")
        if COMMIT:
            db.session.commit()
        else:
            db.session.rollback()


if __name__ == '__main__':
    main()
