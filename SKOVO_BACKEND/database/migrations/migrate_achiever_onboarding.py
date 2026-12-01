"""Onboarding fixes: one submission rule, and approved applications marked approved.

1. sp_achiever_application_submit was defined in three .sql files. apply_all.py
   loads them alphabetically, so the oldest, hard-coded rule won. It now lives
   only in achiever_doc_types.sql; this installs that definition.
2. Approval never set application_status, so verified achievers stayed
   'submitted' (or 'draft') and their application was never locked. Everyone who
   has been verified is marked 'approved'. Pending and rejected applications are
   not touched.

Idempotent. From SKOVO_BACKEND:
    python database/migrations/migrate_achiever_onboarding.py

The approval procedure that now sets the status is in
database/stored_procedures/business/achiever_lifecycle.sql.
"""
from sqlalchemy import text

import _bootstrap  # noqa: F401 — puts SKOVO_BACKEND on sys.path and cwd
from portal import InitApp
from portal.models import db
from portal.helpers.sql_file import apply_sql_file

app = InitApp().app()

SP_FILE = 'database/stored_procedures/business/achiever_doc_types.sql'


def main():
    with app.app_context():
        n = apply_sql_file(SP_FILE, only_containing='`sp_achiever_application_submit`')
        print(f'  submission rule installed ({n} statements)')
        moved = db.session.execute(text(
            "UPDATE achievers a SET a.application_status = 'approved' "
            " WHERE a.application_status IN ('draft', 'submitted') "
            "   AND (a.state = 'active' OR EXISTS ("
            "         SELECT 1 FROM achiever_state_events e "
            "          WHERE e.achiever_id = a.id AND e.to_state IN ('active', 'probation')))"
        )).rowcount
        db.session.commit()
        print(f'  verified achievers marked approved: {moved}')
        print('migrate_achiever_onboarding: done')


if __name__ == '__main__':
    main()
