"""
Migration: every district of India, and a District on the student profile.

The student's location was State + City, with City a dropdown fed by the
`cities` table — a few hundred towns, so most students could not find where
they live. It becomes State → District (a dropdown of every district, from
database/seeds/india_districts.py) → City (typed by the student).

What this does, all idempotent:
  * creates `districts` and loads the seed: new names added, names no longer in
    the seed deactivated (never deleted — a profile may hold one);
  * adds `user_profiles.district`;
  * backfills it for students whose stored city already is a district of their
    state (Andhra's city list was its 26 districts, so most are), leaving the
    city as it is;
  * installs sp_districts_by_state, sp_district_in_state, sp_profile_set_district;
  * reinstalls the three leaderboard board procedures, whose District scope now
    groups on the district (falling back to the city for anyone without one).

Run from anywhere:
    venv\\Scripts\\python.exe database/migrations/migrate_districts.py
"""
import os
import sys
import uuid

import _bootstrap  # noqa: F401 — puts SKOVO_BACKEND on sys.path and cwd
from sqlalchemy import bindparam, text

sys.path.insert(0, os.path.join('database', 'seeds'))
from india_districts import DISTRICTS, EXPECTED  # noqa: E402

# The leaderboard migration owns the board procedure text; reuse its app too
# rather than building a second one.
import migrate_v1_leaderboard as lb  # noqa: E402
from portal.models import db  # noqa: E402
from portal.helpers.sql_file import apply_sql_file  # noqa: E402

app = lb.app

TABLE = """
CREATE TABLE IF NOT EXISTS `districts` (
  `id` CHAR(36) NOT NULL,
  `state_id` CHAR(36) NOT NULL,
  `name` VARCHAR(120) NOT NULL,
  `sort_order` INT NULL DEFAULT 0,
  `is_active` TINYINT(1) NULL DEFAULT 1,
  `created_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_districts_state_name` (`state_id`, `name`),
  KEY `ix_districts_state_id` (`state_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci"""

BOARD_PROCS = ('sp_lb_board', 'sp_lb_board_count', 'sp_lb_my_rank')


def has_column(table, col):
    return db.session.execute(text(
        "SELECT COUNT(*) FROM information_schema.COLUMNS "
        "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = :t AND COLUMN_NAME = :c"
    ), {'t': table, 'c': col}).scalar() > 0


def main():
    bad = {k: (len(v), EXPECTED.get(k)) for k, v in DISTRICTS.items() if len(v) != EXPECTED.get(k)}
    if bad:
        raise SystemExit(f"Seed counts do not match EXPECTED: {bad}")

    with app.app_context():
        db.session.execute(text(TABLE))
        if not has_column('user_profiles', 'district'):
            db.session.execute(text(
                "ALTER TABLE `user_profiles` ADD COLUMN `district` VARCHAR(120) NULL AFTER `phone`"))
            print("  user_profiles.district added")
        db.session.commit()

        states = {r.code: r.id for r in db.session.execute(text("SELECT id, code FROM states"))}
        missing = sorted(set(DISTRICTS) - set(states))
        if missing:
            raise SystemExit(f"States not in the states table: {missing}")

        before = db.session.execute(text("SELECT COUNT(*) FROM districts")).scalar()
        for code, names in DISTRICTS.items():
            sid = states[code]
            for i, name in enumerate(sorted(names, key=str.casefold), start=1):
                db.session.execute(text(
                    "INSERT INTO districts (id, state_id, name, sort_order, is_active) "
                    "VALUES (:id, :s, :n, :o, 1) "
                    "ON DUPLICATE KEY UPDATE sort_order = VALUES(sort_order), is_active = 1"
                ), {'id': str(uuid.uuid4()), 's': sid, 'n': name, 'o': i})
            # Anything this state holds that the seed no longer lists.
            db.session.execute(text(
                "UPDATE districts SET is_active = 0 WHERE state_id = :s AND name NOT IN :names"
            ).bindparams(bindparam('names', expanding=True)),
                {'s': sid, 'names': list(names)})
        db.session.commit()
        total = db.session.execute(text("SELECT COUNT(*) FROM districts")).scalar()
        active = db.session.execute(text("SELECT COUNT(*) FROM districts WHERE is_active = 1")).scalar()
        print(f"  districts: {total - before} new, {active} active")

        # Students whose city already is a district of their state.
        r = db.session.execute(text("""
            UPDATE user_profiles p
              JOIN states s    ON s.name = p.state
              JOIN districts d ON d.state_id = s.id AND d.name = TRIM(p.city) AND d.is_active = 1
               SET p.district = d.name
             WHERE (p.district IS NULL OR p.district = '')"""))
        db.session.commit()
        print(f"  backfilled district on {r.rowcount} profile(s)")

        n = apply_sql_file('database/stored_procedures/geo.sql', only_containing='`sp_districts_by_state`')
        n += apply_sql_file('database/stored_procedures/geo.sql', only_containing='`sp_district_in_state`')
        n += apply_sql_file('database/stored_procedures/endpoints/profile.sql',
                            only_containing='`sp_profile_set_district`')
        print(f"  {n} statement(s) for the district procedures")

        for name in BOARD_PROCS:
            db.session.execute(text(f"DROP PROCEDURE IF EXISTS `{name}`"))
            db.session.execute(text(lb.PROCS[name].replace('%%', '%')))
        db.session.commit()
        print(f"  {len(BOARD_PROCS)} leaderboard procedures")

        want = ('sp_districts_by_state', 'sp_district_in_state', 'sp_profile_set_district') + BOARD_PROCS
        have = {r[0] for r in db.session.execute(text(
            "SELECT ROUTINE_NAME FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA = DATABASE()"))}
        gone = [w for w in want if w not in have]
        print("  procedures OK" if not gone else f"  MISSING: {gone}")
        if gone:
            raise SystemExit(1)
        print("Done.")


if __name__ == '__main__':
    main()
