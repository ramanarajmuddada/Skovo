"""Achiever category: High-Profile or Normal.

    high_profile  approved -> paid cohorts at once
    normal        approved -> 3 free demo sessions with student reviews -> paid
    NULL          approved before categories existed; keeps paid access

Adds one nullable column and changes no existing row, so nobody's access moves
until an admin picks a category for them.

Idempotent. From SKOVO_BACKEND:
    python database/migrations/migrate_achiever_category.py

The stored procedures that read it are in
database/stored_procedures/business/achiever_lifecycle.sql.
"""
from sqlalchemy import text

import _bootstrap  # noqa: F401 — puts SKOVO_BACKEND on sys.path and cwd
from portal import InitApp
from portal.models import db

app = InitApp().app()


def main():
    with app.app_context():
        has = db.session.execute(text(
            "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
            "AND TABLE_NAME = 'achievers' AND COLUMN_NAME = 'category'")).scalar()
        if not has:
            db.session.execute(text("ALTER TABLE `achievers` ADD COLUMN `category` VARCHAR(20) NULL"))
            db.session.commit()
        print("migrate_achiever_category: done")


if __name__ == '__main__':
    main()
