"""Adds the B.Sc subject combinations students asked for under "What are you studying?".

B.Sc - MPCs, MCCs, MECs, MSCs, MPC, MPSt   (UG)

B.Com is already in the UG list (15 branches), so it is not touched.

Adds only these rows. A row already in the table is skipped, so re-running adds
nothing. Nothing existing is edited.

From SKOVO_BACKEND:
    python database/migrations/seed_course_catalogue_bsc_combinations.py
"""
from sqlalchemy import text

import _bootstrap  # noqa: F401
from portal import InitApp
from portal.models import db

app = InitApp().app()

DASH = '\u2014'
LEVEL, DEGREE = 'ug', 'B.Sc'
BRANCHES = ['MPCs', 'MCCs', 'MECs', 'MSCs', 'MPC', 'MPSt']


def main():
    with app.app_context():
        row = db.session.execute(text(
            "SELECT MAX(degree_category) cat, MAX(sort_order) mx, MAX(duration_years) yrs "
            "FROM course_catalogue WHERE level = :lv AND degree = :d"),
            {'lv': LEVEL, 'd': DEGREE}).mappings().first()
        if not row or not row['cat']:
            print("B.Sc is not in the UG list; nothing added.")
            return
        order, added = row['mx'] or 0, 0
        for b in BRANCHES:
            if db.session.execute(text(
                    "SELECT 1 FROM course_catalogue WHERE level = :lv AND degree = :d AND branch = :b LIMIT 1"),
                    {'lv': LEVEL, 'd': DEGREE, 'b': b}).first():
                continue
            order += 10
            db.session.execute(text(
                "INSERT INTO course_catalogue (id, level, degree_category, degree, branch, display_name,"
                " search_text, duration_years, sort_order, is_active) "
                "VALUES (UUID(), :lv, :cat, :d, :b, :disp, :srch, :yrs, :ord, 1)"),
                {'lv': LEVEL, 'cat': row['cat'], 'd': DEGREE, 'b': b,
                 'disp': f"{DEGREE} {DASH} {b}",
                 'srch': f"bsc b sc bachelor of science {b.lower()} {row['cat'].lower()}",
                 'yrs': row['yrs'] or 3.0, 'ord': order})
            added += 1
        db.session.commit()
        print(f"added {added} of {len(BRANCHES)} B.Sc combinations")


if __name__ == '__main__':
    main()
