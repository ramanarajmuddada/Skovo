"""Reinstall sp_admin_dashboard only (cancelled sessions apart, last sign-up). Idempotent."""
import _bootstrap  # noqa: F401
from sqlalchemy import text
from portal import InitApp
from portal.models import db
from portal.helpers.sql_file import apply_sql_file

app = InitApp().app()
SP_FILE = 'database/stored_procedures/business/console_dashboards.sql'


def main():
    with app.app_context():
        # Only the admin procedure; sp_super_dashboard in the same file is left alone.
        n = apply_sql_file(SP_FILE, only_containing='`sp_admin_dashboard`')
        print(f"  loaded {n} statement(s)")
        row = db.session.execute(text("CALL sp_admin_dashboard(NULL, NULL)")).mappings().fetchone()
        ok = row is not None and 'sessions_cancelled_today' in row and 'last_student_at' in row
        print(f"  sp_admin_dashboard {'OK' if ok else 'MISSING NEW COLUMNS'}")


if __name__ == '__main__':
    main()
