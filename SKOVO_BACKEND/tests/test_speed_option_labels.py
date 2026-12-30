"""Speed round: labels stay A-D in order, values are shuffled, scoring still right."""
import random
from portal.helpers import speed as P

Q = {'id': 'q1', 'question_type': 'mcq', 'text': 'avg?', 'marks': 1, 'correct_answer': 'B',
     'options_json': [{'key': 'A', 'value': '15'}, {'key': 'B', 'value': '20'},
                      {'key': 'C', 'value': '25'}, {'key': 'D', 'value': '30'}]}


def _run(app, seed):
    random.seed(seed)
    with app.app_context():
        P_settings = lambda: {'speed_enabled': 1, 'speed_questions': 5, 'speed_seconds': 60}
        P.settings, P.owners_for, P.questions_of = P_settings, (lambda u: ['x']), (lambda o: [dict(Q)])
        P._one = lambda sql, **kw: dict(Q)
        P.track = lambda *a, **k: None
        from portal.helpers import score
        score.award = lambda *a, **k: None
        out, _ = P.speed_start('u1')
        opts = out['questions'][0]['options']
        assert [o['key'] for o in opts] == ['A', 'B', 'C', 'D']
        correct_letter = next(o['key'] for o in opts if o['value'] == '20')
        wrong_letter = next(o['key'] for o in opts if o['value'] == '15')
        good, _ = P.speed_submit('u1', out['token'], {'q1': correct_letter})
        bad, _ = P.speed_submit('u1', out['token'], {'q1': wrong_letter})
        return [o['value'] for o in opts], good['correct'], bad['correct']


def test_labels_fixed_values_shuffled_scoring_right(app):
    seen = set()
    for seed in range(12):
        vals, good, bad = _run(app, seed)
        assert good == 1 and bad == 0
        seen.add(tuple(vals))
    assert len(seen) > 1
