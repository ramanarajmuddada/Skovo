"""Each 1-on-1 gets its own time window: achiever_offerings.time_from / time_to.

Before, a 1-on-1 had only days; its bookable times were every one of the
achiever's hours on those days. Two 1-on-1s on the same day shared all of
them, so adding hours for one (Spoken English, 2:15 PM) also opened that time
for the other (Resume writing, 11:15 AM). With a window, students can book a
1-on-1 only inside its own time (and inside the achiever's hours).

Two nullable columns. No existing row changes: a 1-on-1 without a window keeps
working as before (any of the achiever's hours) until the achiever sets one.

Idempotent. From SKOVO_BACKEND:
    python database/migrations/migrate_offering_times.py
"""
from sqlalchemy import text

import _bootstrap  # noqa: F401 — puts SKOVO_BACKEND on sys.path and cwd
from portal import InitApp
from portal.models import db

app = InitApp().app()


def main():
    with app.app_context():
        for col in ('time_from', 'time_to'):
            has = db.session.execute(text(
                "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
                "AND TABLE_NAME = 'achiever_offerings' AND COLUMN_NAME = :c"), {'c': col}).scalar()
            if not has:
                db.session.execute(text(f"ALTER TABLE `achiever_offerings` ADD COLUMN `{col}` TIME NULL"))
                db.session.commit()
                print(f"  added achiever_offerings.{col}")
        print("migrate_offering_times: done")


if __name__ == '__main__':
    main()
