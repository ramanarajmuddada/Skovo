"""The readiness configuration equals the Readiness Score Playbook v2.1 (29 Oct 2026), table by table."""
import json

from sqlalchemy import text

BUCKETS = {  # clarity, skill, proof
    'class10': (35, 21, 14), 'inter': (28, 25, 17), 'degree_foundation': (18, 28, 24),
    'degree_readiness': (7, 25, 38), 'skill': (5, 30, 35),
}
BANDS = {'top': (70, 30), 'strong': (60, 25), 'good': (50, 22), 'pass': (0, 18), 'not_yet': (None, 0)}
CARRIED = {'finished_onboarding', 'completed_profile', 'uploaded_document', 'joined_community',
           'created_community', 'attended_cohort', 'completed_cohort', 'applied_opportunity'}
ALL = {'class10', 'inter', 'degree_foundation', 'degree_readiness', 'skill'}
# key: (pillar, points, bonus, limit_type, limit_value, cards)
ACTIONS = {
    'readiness_check': ('clarity', 1, None, 'per_card', 4, ALL),
    'set_goal': ('clarity', 2, None, 'per_card', 1, ALL),
    'goal_update': ('clarity', 1, None, 'per_card', 1, ALL),
    'cohort_task': ('skill', 2, 3, 'each', None, ALL),
    'free_challenge': ('skill', 2, None, 'per_month', 2, ALL),
    'certificate': ('proof', 3, None, 'per_card', 4, ALL),
    'shortlisted': ('proof', 6, None, 'each', None, ALL),
    'selected': ('proof', 8, None, 'each', None, ALL),
    'interest_check': ('clarity', 3, None, 'per_card', 1, {'class10'}),
    'stream_explorer': ('clarity', 1, None, 'per_card', 8, {'class10'}),
    'cohort_reflection_c10': ('clarity', 2, None, 'per_card', 6, {'class10'}),
    'stream_decision': ('clarity', 5, None, 'per_card', 1, {'class10'}),
    'skill_quiz': ('skill', 1, None, 'per_month', 4, {'class10'}),
    'competition': ('proof', 4, None, 'per_card', 3, {'class10', 'inter'}),
    'exam_roadmap': ('clarity', 3, None, 'per_card', 1, {'inter'}),
    'college_shortlist': ('clarity', 3, None, 'per_card', 1, {'inter'}),
    'cohort_reflection_inter': ('clarity', 2, None, 'per_card', 5, {'inter'}),
    'course_decision': ('clarity', 5, None, 'per_card', 1, {'inter'}),
    'mock_test': ('skill', 2, None, 'per_month', 4, {'inter'}),
    'exam_registration': ('proof', 3, None, 'per_card', 3, {'inter'}),
    'pick_domain': ('clarity', 3, None, 'per_card', 1, {'degree_foundation'}),
    'domain_change': ('clarity', 1, None, 'per_card', 1, {'degree_foundation'}),
    'skill_roadmap': ('clarity', 3, None, 'per_card', 1, {'degree_foundation'}),
    'cohort_reflection_df': ('clarity', 2, None, 'per_card', 3, {'degree_foundation'}),
    'skill_test': ('skill', 3, None, 'per_card', 4, {'degree_foundation', 'degree_readiness'}),
    'project': ('proof', 4, None, 'per_card', 4, {'degree_foundation', 'degree_readiness', 'skill'}),
    'hackathon': ('proof', 4, None, 'per_card', 3, {'degree_foundation', 'degree_readiness'}),
    'gig_completed': ('proof', 5, None, 'each', None, {'degree_foundation', 'degree_readiness', 'skill'}),
    'career_plan': ('clarity', 1, None, 'per_card', 1, {'degree_readiness'}),
    'mock_interview': ('skill', 4, None, 'per_card', 4, {'degree_readiness'}),
    'resume': ('proof', 4, None, 'per_card', 1, {'degree_readiness'}),
    'portfolio': ('proof', 2, None, 'per_card', 1, {'degree_readiness'}),
    'internship_completed': ('proof', 8, None, 'each', None, {'degree_readiness', 'skill'}),
    'advanced_skill_test': ('skill', 3, None, 'per_card', 6, {'skill'}),
    'mock_interview_role': ('skill', 4, None, 'per_card', 6, {'skill'}),
}
SP = {
    'app_open': (10, 'daily', 1), 'daily_task': (20, 'daily', 1), 'weekly_plan_done': (100, 'weekly', 1),
    'streak_7': (50, 'each', None), 'streak_30': (200, 'each', None), 'streak_100': (1000, 'each', None),
    'community_post': (5, 'daily', 3), 'post_reactions': (5, 'daily', 2), 'community_join': (10, 'total', 5),
    'cohort_attended': (30, 'each', None), 'opportunity_apply': (10, 'weekly', 5),
    'profile_complete': (50, 'total', 1), 'document_upload': (5, 'total', 10),
    'referral_joined': (100, 'monthly', 10),
}


def rows(db, sql):
    return db.session.execute(text(sql)).mappings().all()


def test_buckets_add_to_70_and_match(db):
    got = {}
    for r in rows(db, "SELECT card_type, pillar, bucket_size FROM card_pillar_config"):
        got.setdefault(r['card_type'], {})[r['pillar']] = r['bucket_size']
    for card, (c, s, p) in BUCKETS.items():
        assert (got[card]['clarity'], got[card]['skill'], got[card]['proof']) == (c, s, p), card
        assert c + s + p == 70


def test_completion_bands(db):
    got = {r['band']: (None if r['min_percent'] is None else float(r['min_percent']), r['points'])
           for r in rows(db, "SELECT band, min_percent, points FROM completion_bands")}
    assert got == {k: (None if v[0] is None else float(v[0]), v[1]) for k, v in BANDS.items()}


def test_settings(db):
    s = rows(db, "SELECT * FROM readiness_settings")[0]
    assert (s['earned_max'], s['completion_max'], s['monthly_cap'], s['cap_months']) == (70, 30, 20, 3)
    assert (s['unlock_score'], s['premium_score'], s['boost_threshold'], s['boost_bands']) == (60, 65, 65, 1)
    assert (s['max_action_points'], s['max_employer_points'], s['pass_mark'], s['skill_card_months']) == (5, 8, 5, 12)


def test_points_list_matches_playbook(db):
    got = {r['action_key']: r for r in rows(db, "SELECT * FROM score_actions")}
    # The playbook's actions exactly: everything else is switched off (everyday activity earns Streak Points).
    assert {k for k in got if got[k]['is_active']} - set(ACTIONS) == set()
    assert not {k for k in CARRIED if k in got and got[k]['is_active']}
    assert set(ACTIONS) <= set(got)
    assert all(got[k]['is_active'] for k in ACTIONS), 'a playbook action is switched off'
    for key, (pillar, pts, bonus, lt, lv, cards) in ACTIONS.items():
        r = got[key]
        assert (r['pillar'], r['points'], r['bonus_points'], r['limit_type'], r['limit_value']) == (pillar, pts, bonus, lt, lv), key
        assert set(json.loads(r['card_types']) if isinstance(r['card_types'], str) else r['card_types']) == cards, key
        if bonus:
            assert r['bonus_min_mark'] == 7


def test_streak_points_match_playbook_and_have_no_multiplier(db):
    got = {r['sp_action']: (r['points'], r['limit_type'], r['limit_value']) for r in rows(db, "SELECT * FROM sp_actions")}
    assert got == SP
    steps = rows(db, "SELECT multiplier_steps FROM sp_settings")[0]['multiplier_steps']
    steps = json.loads(steps) if isinstance(steps, str) else steps
    assert all(float(st['x']) == 1.0 for st in steps)
