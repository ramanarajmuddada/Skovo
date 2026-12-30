"""The whiteboard's join request must be answered (it used to be dropped silently)."""
import uuid

from flask_jwt_extended import create_access_token
from sqlalchemy import text

from portal.models import db
from portal.whiteboard_socket import socketio


def test_join_board_is_answered(app, monkeypatch):
    monkeypatch.setattr("portal.helpers.jwt._account_deactivated", lambda p: False)
    with app.app_context():
        sid, stu, men = (str(uuid.uuid4()) for _ in range(3))
        db.session.execute(text(
            "INSERT INTO achiever_sessions (id, student_id, mentor_id, status) VALUES (:i, :s, :m, 'confirmed')"),
            {'i': sid, 's': stu, 'm': men})
        db.session.commit()
        stok = create_access_token(identity=stu, additional_claims={'role': 'student'})
        other = create_access_token(identity=str(uuid.uuid4()), additional_claims={'role': 'student'})
    try:
        c = socketio.test_client(app, auth={'token': stok})
        ack = c.emit('join_board', {'context_type': 'session', 'context_id': sid}, callback=True)
        assert ack and ack.get('ok'), ack
        # someone who is not in the session is refused, not left waiting
        o = socketio.test_client(app, auth={'token': other})
        ack = o.emit('join_board', {'context_type': 'session', 'context_id': sid}, callback=True)
        assert ack and ack.get('ok') is False, ack
    finally:
        with app.app_context():
            db.session.execute(text("DELETE FROM achiever_sessions WHERE id = :i"), {'i': sid})
            db.session.commit()
