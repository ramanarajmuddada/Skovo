"""1-on-1 chat files: one nullable column on session_messages.

Holds a JSON list [{url, name}] of images / PDFs sent with a message. Changes no
existing row. Idempotent. From SKOVO_BACKEND:
    python database/migrations/migrate_session_message_attachments.py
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
            "AND TABLE_NAME = 'session_messages' AND COLUMN_NAME = 'attachments'")).scalar()
        if not has:
            db.session.execute(text("ALTER TABLE `session_messages` ADD COLUMN `attachments` TEXT NULL"))
            db.session.commit()
        print("migrate_session_message_attachments: done")


if __name__ == '__main__':
    main()
