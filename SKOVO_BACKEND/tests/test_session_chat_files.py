"""1-on-1 chat: images and PDFs can be sent with (or without) text."""
import json
import uuid

from flask_jwt_extended import create_access_token
from sqlalchemy import text

from portal.models import db

OWN = 'http://localhost/uploads/'


def _seed(app):
    with app.app_context():
        has = db.session.execute(text(
            "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
            "AND TABLE_NAME = 'session_messages' AND COLUMN_NAME = 'attachments'")).scalar()
        if not has:
            db.session.execute(text("ALTER TABLE session_messages ADD COLUMN attachments TEXT NULL"))
        sid, stu, men = (str(uuid.uuid4()) for _ in range(3))
        db.session.execute(text(
            "INSERT INTO achiever_sessions (id, student_id, mentor_id, status) VALUES (:i, :s, :m, 'confirmed')"),
            {'i': sid, 's': stu, 'm': men})
        db.session.commit()
        return sid, stu, men, create_access_token(identity=stu, additional_claims={'role': 'student'}), \
            create_access_token(identity=men, additional_claims={'role': 'achiever'})


def _cleanup(app, sid):
    with app.app_context():
        db.session.execute(text("DELETE FROM session_messages WHERE session_id = :i"), {'i': sid})
        db.session.execute(text("DELETE FROM achiever_sessions WHERE id = :i"), {'i': sid})
        db.session.commit()


def test_files_sent_and_received(app, monkeypatch):
    monkeypatch.setattr("portal.helpers.jwt._account_deactivated", lambda payload: False)
    sid, stu, men, st, mt = _seed(app)
    try:
        c = app.test_client()
        url = f'/v1/chat/sessions/{sid}/messages'
        pdf = {'url': f'{OWN}{uuid.uuid4().hex}.pdf', 'name': 'resume.pdf'}
        img = {'url': f'{OWN}{uuid.uuid4().hex}.png', 'name': 'photo.png'}
        # file with no text
        r = c.post(url, json={'attachments': [pdf, img]}, headers={'Authorization': f'Bearer {st}'}).get_json()
        assert r['bool'], r
        assert [a['name'] for a in r['response']['attachments']] == ['resume.pdf', 'photo.png']
        # text only still works, and has no files
        r = c.post(url, json={'body': 'hello'}, headers={'Authorization': f'Bearer {mt}'}).get_json()
        assert r['bool'] and r['response']['attachments'] == []
        # the achiever receives the file; the student receives the text
        got = c.get(url, headers={'Authorization': f'Bearer {mt}'}).get_json()['response']['messages']
        assert got[0]['attachments'][0]['url'] == pdf['url'] and got[1]['body'] == 'hello'
        # nothing at all is still refused
        assert not c.post(url, json={}, headers={'Authorization': f'Bearer {st}'}).get_json()['bool']
        # other file types and other sites' links are refused
        for bad in ({'url': f'{OWN}{uuid.uuid4().hex}.exe', 'name': 'x.exe'},
                    {'url': 'https://evil.example/uploads/abc.pdf', 'name': 'x.pdf'}):
            r = c.post(url, json={'body': 'x', 'attachments': [bad]}, headers={'Authorization': f'Bearer {st}'}).get_json()
            assert not r['bool'], bad
    finally:
        _cleanup(app, sid)
