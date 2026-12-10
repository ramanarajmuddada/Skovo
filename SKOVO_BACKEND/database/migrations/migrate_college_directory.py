"""
Migration: the college directory.

  * colleges.ownership (government | private) and colleges.district;
  * ownership filled in for colleges already typed government or private
    (deemed / autonomous ones are left for the admin to say);
  * user_profiles.preferred_college_id — the college a student picked;
  * college_requests — students asking for a college that is not listed;
  * the procedures behind them, and sp_colleges_browse with its district filter.

Idempotent. Run from anywhere:
    venv\\Scripts\\python.exe database/migrations/migrate_college_directory.py
"""
import re

import _bootstrap  # noqa: F401 — puts SKOVO_BACKEND on sys.path and cwd
from sqlalchemy import text

from portal import InitApp
from portal.models import db
from portal.helpers.sql_file import add_column, apply_sql_file

app = InitApp().app()

DIRECTORY = 'database/stored_procedures/business/college_directory.sql'
BROWSE = 'database/stored_procedures/business/colleges_browse.sql'


def main():
    with app.app_context():
        if add_column('colleges', 'district', 'VARCHAR(120) NULL AFTER `location_state`'):
            print('  colleges.district added')
        if add_column('colleges', 'ownership', 'VARCHAR(20) NULL AFTER `type`'):
            print('  colleges.ownership added')
        if add_column('user_profiles', 'preferred_college_id', 'CHAR(36) NULL'):
            print('  user_profiles.preferred_college_id added')

        table = open('database/tables/college_requests.sql', encoding='utf-8').read()
        db.session.execute(text(re.sub(r'^--.*$', '', table, flags=re.M).strip().rstrip(';')))
        db.session.commit()

        r = db.session.execute(text(
            "UPDATE colleges SET ownership = type "
            "WHERE ownership IS NULL AND type IN ('government', 'private')"))
        db.session.commit()
        print(f'  ownership filled on {r.rowcount} existing college(s)')

        n = apply_sql_file(DIRECTORY)
        n += apply_sql_file(BROWSE, only_containing='`sp_colleges_browse`')
        print(f'  {n} procedure statement(s)')

        want = set(re.findall(r'CREATE PROCEDURE `(\w+)`', open(DIRECTORY, encoding='utf-8').read()))
        want.add('sp_colleges_browse')
        have = {row[0] for row in db.session.execute(text(
            'SELECT ROUTINE_NAME FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA = DATABASE()'))}
        if want - have:
            raise SystemExit(f'MISSING: {sorted(want - have)}')
        print('Done.')


if __name__ == '__main__':
    main()
