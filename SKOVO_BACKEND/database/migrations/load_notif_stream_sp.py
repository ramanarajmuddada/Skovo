"""Install sp_notif_stream_recent only (the notification stream's poll). Idempotent."""
import _bootstrap  # noqa: F401
from sqlalchemy import text
from portal import InitApp
from portal.models import db
from portal.helpers.sql_file import apply_sql_file

app = InitApp().app()
SP_FILE = 'database/stored_procedures/endpoints/notifications.sql'


def main():
    with app.app_context():
        # Only the new procedure; the other notification procedures are left as they are.
        n = apply_sql_file(SP_FILE, only_containing='`sp_notif_stream_recent`')
        print(f"  loaded {n} statement(s)")
        got = db.session.execute(text(
            "SELECT COUNT(*) FROM information_schema.ROUTINES "
            "WHERE ROUTINE_SCHEMA = DATABASE() AND ROUTINE_NAME = 'sp_notif_stream_recent'"
        )).scalar()
        print(f"  sp_notif_stream_recent {'OK' if got else 'MISSING'}")


if __name__ == '__main__':
    main()
