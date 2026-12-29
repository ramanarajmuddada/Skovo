"""Starter Speed round questions (founder, 29 Dec 2026).

General quick questions in the 'speed-all' list, which every class draws from. Admins add more
class lists (speed-ug, speed-class10 ...) in the admin portal. Idempotent: a question whose text is
already in the list is skipped. From SKOVO_BACKEND:
    python database/migrations/seed_speed_starter_questions.py
"""
import uuid

import _bootstrap  # noqa: F401
from portal import InitApp
from portal.helpers import quiz as Q
from portal.helpers.sp import call_proc, call_proc_one
from portal.models import db

app = InitApp().app()
OWNER = 'speed-all'

# (type, question, options or None, answer, topic)
MCQ, TF, NUM = 'mcq', 'true_false', 'numeric'
QUESTIONS = [
    (MCQ, 'What is 15% of 200?', ['20', '30', '25', '35'], 'B', 'Maths'),
    (MCQ, 'What comes next: 2, 4, 8, 16, ?', ['18', '24', '32', '20'], 'C', 'Maths'),
    (MCQ, 'What is the square root of 144?', ['10', '12', '14', '16'], 'B', 'Maths'),
    (MCQ, 'What is 7 x 8?', ['54', '56', '58', '64'], 'B', 'Maths'),
    (MCQ, 'Which of these is a prime number?', ['21', '27', '29', '33'], 'C', 'Maths'),
    (MCQ, 'Which fraction is the same as 25%?', ['1/2', '1/3', '1/4', '1/5'], 'C', 'Maths'),
    (MCQ, 'What is the average of 10, 20 and 30?', ['15', '20', '25', '30'], 'B', 'Maths'),
    (MCQ, 'Speed is equal to:', ['distance x time', 'distance / time', 'time / distance', 'distance + time'], 'B', 'Science'),
    (MCQ, 'What is the chemical formula of water?', ['H2O', 'CO2', 'O2', 'NaCl'], 'A', 'Science'),
    (MCQ, 'Which process do plants use to make their food?', ['Respiration', 'Photosynthesis', 'Digestion', 'Evaporation'], 'B', 'Science'),
    (MCQ, 'Which gas do humans need to breathe in to live?', ['Nitrogen', 'Carbon dioxide', 'Oxygen', 'Helium'], 'C', 'Science'),
    (MCQ, 'Which is the largest planet in the Solar System?', ['Earth', 'Jupiter', 'Saturn', 'Mars'], 'B', 'Science'),
    (MCQ, 'Which of these is a renewable energy source?', ['Coal', 'Solar', 'Petrol', 'Diesel'], 'B', 'Science'),
    (MCQ, 'What is the capital of India?', ['Mumbai', 'Kolkata', 'New Delhi', 'Chennai'], 'C', 'General knowledge'),
    (MCQ, 'Who wrote the national anthem of India?', ['Bankim Chandra Chatterjee', 'Rabindranath Tagore', 'Sarojini Naidu', 'Mahatma Gandhi'], 'B', 'General knowledge'),
    (MCQ, 'Who is known as the Father of the Nation in India?', ['Jawaharlal Nehru', 'Sardar Patel', 'Mahatma Gandhi', 'B. R. Ambedkar'], 'C', 'General knowledge'),
    (MCQ, 'Which is the largest ocean on Earth?', ['Atlantic', 'Indian', 'Arctic', 'Pacific'], 'D', 'General knowledge'),
    (MCQ, 'What is the opposite of "ancient"?', ['Modern', 'Old', 'Historic', 'Antique'], 'A', 'English'),
    (MCQ, 'Which word means the same as "rapid"?', ['Slow', 'Quick', 'Late', 'Weak'], 'B', 'English'),
    (MCQ, 'Choose the correct sentence.', ['She go to college every day.', 'She goes to college every day.', 'She going to college every day.', 'She gone to college every day.'], 'B', 'English'),
    (MCQ, 'What does CPU stand for?', ['Central Processing Unit', 'Computer Personal Unit', 'Central Program Utility', 'Control Processing Unit'], 'A', 'Computers'),
    (MCQ, 'Which of these is an output device?', ['Keyboard', 'Mouse', 'Monitor', 'Scanner'], 'C', 'Computers'),
    (MCQ, 'HTML is mainly used to build:', ['Web pages', 'Spreadsheets', 'Operating systems', 'Antivirus software'], 'A', 'Computers'),
    (MCQ, 'What is a good thing to do before an interview?', ['Research the company', 'Arrive very late', 'Skip reading the job post', 'Guess every answer'], 'A', 'Career'),
    (MCQ, 'What does a resume mainly show?', ['Your skills and experience', 'Your favourite films', 'Your bank balance', 'Your exam hall ticket number'], 'A', 'Career'),
    (TF, 'The Earth goes around the Sun.', None, 'true', 'Science'),
    (TF, 'Sound can travel through a vacuum.', None, 'false', 'Science'),
    (TF, 'A triangle has four sides.', None, 'false', 'Maths'),
    (TF, 'India became independent in 1947.', None, 'true', 'General knowledge'),
    (TF, 'Zero is an even number.', None, 'true', 'Maths'),
    (NUM, 'What is 12 + 15 x 2?', None, '42', 'Maths'),
    (NUM, 'How many days are there in a leap year?', None, '366', 'General knowledge'),
    (NUM, 'How many minutes are there in 2 hours?', None, '120', 'Maths'),
]


def main():
    with app.app_context():
        have = {(q.get('text') or '').strip() for q in call_proc('sp_task_questions_list', OWNER) or []}
        pos = len(have)
        added = 0
        for typ, text, options, answer, topic in QUESTIONS:
            if text in have:
                continue
            clean, err = Q.validate_question({'question_type': typ, 'text': text, 'options': options,
                                              'correct_answer': answer, 'topic': topic, 'marks': 1})
            if err:
                raise SystemExit(f"{text!r}: {err}")
            pos += 1
            call_proc_one('sp_task_question_upsert', str(uuid.uuid4()), OWNER, pos, *Q.question_args(clean), None, None)
            added += 1
        db.session.commit()
        print(f"added {added} of {len(QUESTIONS)} starter questions")


if __name__ == '__main__':
    main()
