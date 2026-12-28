"""Stop the Complete a cohort, Skill test and Cohort task readiness points (founder, 28 Dec 2026).

They no longer show under Do next and no longer add readiness points. Points already given
stay. Idempotent. From SKOVO_BACKEND:
    python database/migrations/retire_readiness_actions.py
"""
from sqlalchemy import text

import _bootstrap  # noqa: F401
from portal import InitApp
from portal.models import db

app = InitApp().app()
KEYS = ('completed_cohort', 'skill_test', 'cohort_task')


def main():
    with app.app_context():
        r = db.session.execute(text("UPDATE score_actions SET is_active = 0 WHERE action_key IN :k AND is_active = 1"),
                               {'k': KEYS})
        db.session.commit()
        print(f"turned off {r.rowcount} of {len(KEYS)} actions")


if __name__ == '__main__':
    main()
