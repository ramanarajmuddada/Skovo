"""Live updates over Socket.IO: which rooms a connected app joins.

Shares the whiteboard's Socket.IO server and its connect handler, which checks
the JWT once and keeps the identity on the connection. `join_live` puts the
connection in the person's own room (all their devices) and their role's room.
Nothing here carries data -- see helpers/live.py.
"""
from flask import session
from flask_socketio import join_room

from portal.whiteboard_socket import socketio


@socketio.on('join_live')
def handle_join_live(_data=None):
    user_id = session.get('wb_user_id')
    if not user_id:
        return {'ok': False}
    join_room(f'user:{user_id}')
    role = session.get('wb_role')
    if role:
        join_room(f'role:{role}')
    return {'ok': True}
