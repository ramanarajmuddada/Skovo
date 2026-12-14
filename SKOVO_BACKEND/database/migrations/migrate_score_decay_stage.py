"""Inactivity decay respects study stages.

sp_score_decay_run worked from the cached base_points and the last activity of
any stage. After a stage change the cache could still hold the old total, so a
student with nothing earned in the new stage was charged points anyway, and the
debt then swallowed what they earned next.

Now a student is only charged once the active stage has points, and the grace
period starts no earlier than that stage. Penalties already charged to a stage
before it had any points are cleared.

This file now owns sp_score_decay_run. Additive and idempotent. From SKOVO_BACKEND:
    python database/migrations/migrate_score_decay_stage.py
"""
from sqlalchemy import text

import _bootstrap  # noqa: F401
from portal import InitApp
from portal.models import db

app = InitApp().app()

DECAY_RUN = """
CREATE PROCEDURE `sp_score_decay_run`()
BEGIN
  DECLARE v_grace INT DEFAULT 7;
  DECLARE v_per INT DEFAULT 1;
  DECLARE v_every INT DEFAULT 1;
  DECLARE v_hit INT DEFAULT 0;

  SELECT IFNULL(decay_grace_days, 7), IFNULL(decay_per_day, 1),
         GREATEST(1, IFNULL(decay_interval_days, 1))
    INTO v_grace, v_per, v_every
    FROM readiness_rules ORDER BY created_at ASC LIMIT 1;

  UPDATE readiness_scores rs
    LEFT JOIN student_stages st ON st.user_id = rs.user_id AND st.status = 'active'
     SET rs.decay_points = rs.decay_points + v_per,
         rs.last_decay_on = CURDATE()
   WHERE (rs.last_decay_on IS NULL
          OR rs.last_decay_on <= DATE_SUB(CURDATE(), INTERVAL v_every DAY))
     AND rs.last_event_at IS NOT NULL
     AND GREATEST(rs.last_event_at, IFNULL(st.counts_from, '1970-01-01'))
         < DATE_SUB(UTC_TIMESTAMP(), INTERVAL v_grace DAY)
     AND rs.decay_points < rs.base_points
     AND EXISTS (
           SELECT 1 FROM score_events e
            WHERE e.user_id = rs.user_id AND e.points > 0
              AND e.occurred_at >= IFNULL(st.counts_from, '1970-01-01'))
     AND NOT EXISTS (
           SELECT 1 FROM score_pause_tokens p
            WHERE p.user_id = rs.user_id
              AND UTC_TIMESTAMP() BETWEEN p.starts_at AND p.ends_at);

  SET v_hit = ROW_COUNT();

  UPDATE readiness_scores
     SET score = GREATEST(0, LEAST(100, FLOOR(base_points - decay_points))),
         `level` = IFNULL((SELECT l.label FROM readiness_levels l
                            WHERE l.is_active = 1
                              AND l.min_score <= GREATEST(0, LEAST(100, FLOOR(base_points - decay_points)))
                            ORDER BY l.min_score DESC LIMIT 1), `level`)
   WHERE decay_points > 0;

  SELECT v_hit AS decayed;
END
"""

# Charged in a stage that had no points on or before the last charge.
# last_decay_on NULL is left alone: that is decay restored by a stage roll back.
WRONGLY_CHARGED = """
  SELECT rs.user_id
    FROM readiness_scores rs
    JOIN student_stages st ON st.user_id = rs.user_id AND st.status = 'active'
   WHERE rs.decay_points > 0 AND rs.last_decay_on IS NOT NULL
     AND NOT EXISTS (
           SELECT 1 FROM score_events e
            WHERE e.user_id = rs.user_id AND e.points > 0
              AND e.occurred_at >= st.counts_from
              AND DATE(e.occurred_at) <= rs.last_decay_on)
"""


def main():
    with app.app_context():
        db.session.execute(text("DROP PROCEDURE IF EXISTS `sp_score_decay_run`"))
        db.session.execute(text(DECAY_RUN.strip()))
        db.session.commit()
        print("  created sp_score_decay_run")

        users = [r[0] for r in db.session.execute(text(WRONGLY_CHARGED)).fetchall()]
        for user_id in users:
            db.session.execute(text(
                "UPDATE readiness_scores SET decay_points = 0 WHERE user_id = :u"), {'u': user_id})
            # One call per student; it returns a row, which must be read.
            db.session.execute(text("CALL sp_score_recalc(:u)"), {'u': user_id}).fetchall()
            db.session.commit()
        print(f"  cleared wrong penalties for {len(users)} student(s)")


if __name__ == '__main__':
    main()
