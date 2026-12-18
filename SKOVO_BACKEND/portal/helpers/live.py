"""Live updates -- tell connected apps that something changed, so they re-read it.

The server never pushes the data itself. It sends a small `live` event naming the
topics that changed ({'topics': ['cohorts', 'dashboard']}); each open screen that
shows one of those topics quietly refetches through the normal, permission-checked
API. So nothing private rides on the socket.

Rooms (joined in live_socket.py): user:<id>, role:<role>.
Emits go through the Socket.IO Redis queue, so they reach every gunicorn worker.
Never raises: a failed push must not fail the request that caused it.
"""
import logging

logger = logging.getLogger("skovo")

# What else a change on one area usually moves on a dashboard or list.
ALSO = {
    'tasks': ['readiness', 'dashboard', 'notifications'],
    'cohorts': ['dashboard', 'bookings', 'notifications'],
    'bookings': ['dashboard', 'cohorts', 'notifications'],
    'document-vault': ['readiness', 'dashboard'],
    'profile': ['readiness', 'dashboard'],
    'assemble': ['dashboard'],
    'payments': ['cohorts', 'bookings', 'dashboard', 'notifications'],
    'billing': ['cohorts', 'bookings', 'dashboard'],
    'subscription': ['dashboard'],
    'readiness': ['dashboard'],
    'gamification': ['readiness', 'dashboard'],
    'engagement': ['readiness', 'dashboard'],
    'achiever-reviews': ['achiever', 'dashboard'],
    'achiever-payouts': ['achiever', 'dashboard'],
    'achiever-availability': ['bookings'],
    'mock-tests': ['readiness', 'dashboard'],
}
# Areas everyone sees the same way: a change goes to every signed-in student and achiever.
SHARED = {'cohorts', 'assemble', 'colleges', 'opportunities', 'courses', 'achievers', 'forum', 'market',
          'exam-resources', 'coaching-centres', 'bookings', 'tasks', 'achiever-availability'}
ADMIN_ROLES = ('admin', 'super_admin')
# Namespaces that are not data (or would only create noise).
SKIP = {'auth', 'upload', 'webhooks', 'public', 'bhaai', 'cg', 'chat'}


def _socketio():
    from portal.whiteboard_socket import socketio
    return socketio


def _send(room, topics):
    try:
        _socketio().emit('live', {'topics': sorted(set(topics))}, room=room)
    except Exception as e:                                    # noqa: BLE001
        logger.warning(f"live emit to {room} failed: {e}")


def emit_user(user_id, topics):
    """Tell one person's open apps (every device) that these topics changed."""
    if user_id and topics:
        _send(f'user:{user_id}', topics)


def defer_user(user_id, topics):
    """Send after the current database transaction commits (so a refetch sees the new data)."""
    try:
        from portal.models import db
        db.session.info.setdefault('live_pending', []).append((str(user_id), list(topics)))
    except Exception as e:                                    # noqa: BLE001
        logger.warning(f"live defer failed: {e}")


def _install_commit_hook():
    from sqlalchemy import event
    from sqlalchemy.orm import Session

    @event.listens_for(Session, 'after_commit')
    def _flush(session):
        for user_id, topics in session.info.pop('live_pending', []):
            emit_user(user_id, topics)

    @event.listens_for(Session, 'after_rollback')
    def _drop(session):
        session.info.pop('live_pending', None)


_install_commit_hook()


def emit_role(role, topics):
    if role and topics:
        _send(f'role:{role}', topics)


def topics_for(namespace):
    if not namespace or namespace in SKIP:
        return []
    return [namespace] + ALSO.get(namespace, [])


def namespace_of(path):
    """/v1/cohorts/abc -> 'cohorts'"""
    parts = [p for p in (path or '').split('/') if p]
    if parts and parts[0] == 'v1':
        parts = parts[1:]
    return parts[0] if parts else ''


def after_write(path, actor_id, actor_role):
    """Called after a successful POST/PUT/PATCH/DELETE."""
    ns = namespace_of(path)
    if ns == 'auth':                                          # a new sign-up or verification: admins see it at once
        if any(w in (path or '') for w in ('register', 'verify')):
            for r in ADMIN_ROLES:
                emit_role(r, ['users', 'dashboard'])
        return
    topics = topics_for(ns)
    if not topics or not actor_id:
        return
    emit_user(actor_id, topics)                                # the person's other devices
    if actor_role not in ADMIN_ROLES:
        for r in ADMIN_ROLES:                                  # admin screens see new work arrive
            emit_role(r, topics)
    if actor_role in ADMIN_ROLES or ns in SHARED:
        for r in ('student', 'achiever', 'mentor'):
            emit_role(r, topics)


# Notification kinds -> the screens they change besides the bell.
NOTIF_TOPICS = {
    'cohort': ['cohorts', 'dashboard'], 'session': ['bookings', 'cohorts', 'dashboard'],
    'booking': ['bookings', 'dashboard'], 'enrollment': ['cohorts', 'dashboard'],
    'task': ['tasks', 'readiness', 'dashboard'], 'task_submission': ['tasks', 'readiness'],
    'submission': ['tasks', 'readiness'],
    'readiness': ['readiness', 'dashboard'], 'streak': ['readiness', 'dashboard'],
    'review': ['achiever-reviews', 'dashboard'], 'cohort_review': ['achiever-reviews', 'dashboard'],
    'payout': ['achiever-payouts', 'dashboard'], 'earning': ['achiever-payouts', 'dashboard'],
    'refund': ['payments', 'achiever-payouts', 'dashboard'],
    'community': ['assemble'], 'group': ['assemble'],
    'achiever': ['achiever', 'achiever-application'], 'achiever_application': ['achiever', 'achiever-application'],
    'achiever_document': ['achiever-application'],
    'college_request': ['colleges'], 'support_issue': ['support'],
    'course': ['courses'], 'challenge': ['engagement'], 'achievement': ['gamification', 'dashboard'],
}


def on_notification(user_id, reference_type):
    emit_user(user_id, ['notifications', 'dashboard'] + NOTIF_TOPICS.get(reference_type or '', []))
