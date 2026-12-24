"""Old-engine points that keep counting towards readiness (founder decision, 24 Dec 2026).

The playbook gives readiness only to checked work. The founder asked for the points
students already earned under the old engine to count too, so each old rule becomes
a readiness action with the same points and limits. The old 8-point cohort bonus is cut
to 5 (the playbook's step limit). Half-point rules, market rewards and the weekly
cohort bonus are not carried. Every value stays editable in the admin portal.

Idempotent: INSERT IGNORE. From SKOVO_BACKEND:
    python database/migrations/seed_readiness_carried_actions.py
"""
import json

from sqlalchemy import text

import _bootstrap  # noqa: F401
from portal import InitApp
from portal.models import db

app = InitApp().app()

ALL = ['class10', 'inter', 'degree_foundation', 'degree_readiness', 'skill']
# key, label, pillar, points, limit_type, limit_value
CARRIED = [
    ('finished_onboarding', 'Finish onboarding', 'clarity', 3, 'per_card', 1),
    ('completed_profile', 'Complete the profile', 'clarity', 5, 'per_card', 1),
    ('uploaded_document', 'Upload a document', 'proof', 2, 'per_card', 5),
    ('joined_community', 'Join a community', 'clarity', 1, 'per_card', 5),
    ('created_community', 'Create a community', 'clarity', 2, 'per_card', 5),
    ('attended_cohort', 'Attend a cohort', 'skill', 2, 'each', None),
    ('completed_cohort', 'Complete a cohort', 'skill', 5, 'each', None),
    ('applied_opportunity', 'Apply to an opportunity', 'proof', 3, 'each', None),
]


def main():
    with app.app_context():
        base = db.session.execute(text("SELECT IFNULL(MAX(sort_order), 0) FROM score_actions")).scalar() or 0
        added = 0
        for i, (key, label, pillar, pts, lt, lv) in enumerate(CARRIED, start=1):
            r = db.session.execute(text(
                "INSERT IGNORE INTO score_actions (action_key, label, evidence, card_types, pillar, points, "
                "limit_type, limit_value, checked_by, is_employer, sort_order) "
                "VALUES (:k, :l, 'Carried from the old score', :c, :p, :pts, :lt, :lv, 'app', 0, :s)"),
                {'k': key, 'l': label, 'c': json.dumps(ALL), 'p': pillar, 'pts': pts, 'lt': lt, 'lv': lv, 's': base + i})
            added += r.rowcount
        db.session.commit()
        print(f"added {added} of {len(CARRIED)} carried actions")


if __name__ == '__main__':
    main()
