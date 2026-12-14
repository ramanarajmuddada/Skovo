"""sp_score_used_ever: how often each signal has paid a student, ever.

"once" and "lifetime" caps in sp_score_award count the whole ledger, while
sp_score_breakdown counts the current stage only. The student screen needs the
first number to say what can still be earned.

Additive and idempotent. From SKOVO_BACKEND:
    python database/migrations/migrate_score_used_ever.py
"""
from sqlalchemy import text

import _bootstrap  # noqa: F401
from portal import InitApp
from portal.models import db

app = InitApp().app()

USED_EVER = """
CREATE PROCEDURE `sp_score_used_ever`(IN p_user CHAR(36))
BEGIN
  SELECT event_type, COUNT(*) AS times
    FROM score_events
   WHERE user_id = p_user AND (meta IS NULL OR meta <> 'capped')
   GROUP BY event_type;
END
"""


def main():
    with app.app_context():
        db.session.execute(text("DROP PROCEDURE IF EXISTS `sp_score_used_ever`"))
        db.session.execute(text(USED_EVER.strip()))
        db.session.commit()
        print("  created sp_score_used_ever")


if __name__ == '__main__':
    main()
