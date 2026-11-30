"""High-Profile and Normal achievers.

The rule itself lives in sp_achiever_capabilities (`can_charge`, `demo_only`
and the demo counts), so every route asks one place. This module holds what the
routes need around it: the wording, the three-demo limit under concurrency, and
telling a Normal achiever when paid cohorts open.
"""
import logging
from contextlib import contextmanager

from flask import g, has_request_context
from sqlalchemy import text

from portal.models import db
from portal.helpers.sp import call_proc_one

logger = logging.getLogger("skovo")

HIGH_PROFILE, NORMAL = 'high_profile', 'normal'
CATEGORIES = (HIGH_PROFILE, NORMAL)

UNLOCK_REF = 'paid_unlocked'


def capabilities(achiever_id):
    return call_proc_one('sp_achiever_capabilities', achiever_id) or {}


def summary(caps):
    """What the screens show about category and demo progress."""
    return {
        'category': caps.get('category'),
        'demo_only': bool(caps.get('demo_only')),
        'demos': {
            'required': int(caps.get('demos_required') or 3),
            'done': int(caps.get('demos_done') or 0),
            'awaiting_review': int(caps.get('demos_awaiting_review') or 0),
            'scheduled': int(caps.get('demos_scheduled') or 0),
            'slots_left': int(caps.get('demo_slots_left') or 0),
        },
    }


def paid_locked_message(caps, otherwise):
    """Why charging is refused, in the achiever's words."""
    if caps.get('demo_only'):
        d = summary(caps)['demos']
        return (f"Paid cohorts open after {d['required']} free demo sessions with student reviews. "
                f"You have {d['done']} of {d['required']}.")
    return otherwise


def demo_ids():
    """Achievers who may only teach free right now, so students are never shown
    a price for them. Cached for the request."""
    if has_request_context() and 'demo_achiever_ids' in g:
        return g.demo_achiever_ids
    ids = {r[0] for r in db.session.execute(
        text("SELECT id FROM achievers WHERE category = 'normal' AND state = 'active'")).fetchall()}
    ids = {i for i in ids if capabilities(i).get('demo_only')}
    if has_request_context():
        g.demo_achiever_ids = ids
    return ids


class _Gate:
    def __init__(self, is_demo=False, error=None):
        self.is_demo = is_demo   # the class being created is one of the demos
        self.error = error       # why it cannot be created, or None


FULL = ('All 3 of your free demo sessions are scheduled or waiting for a student review. '
        'A place frees up only if a demo is cancelled, missed or has no students. '
        'Paid cohorts open once all 3 are reviewed.')


@contextmanager
def demo_gate(achiever_id):
    """Hold while creating a class, so an achiever never ends up with a fourth demo.

    For anyone not in the demo phase this does nothing. Otherwise a named MySQL
    lock (on its own connection, so commits inside do not release it) makes two
    requests for the last place queue up: the second counts after the first has
    committed. The caller must commit before leaving the block.
    """
    if not capabilities(achiever_id).get('demo_only'):
        yield _Gate()
        return
    conn = db.engine.connect()
    name = f'skovo_demo_{str(achiever_id)[:40]}'
    got = False
    try:
        got = conn.execute(text("SELECT GET_LOCK(:n, 10)"), {'n': name}).scalar() == 1
        if not got:
            yield _Gate(True, 'Another booking is being saved. Please try again.')
            return
        db.session.commit()      # a fresh snapshot: count what others just committed
        caps = capabilities(achiever_id)
        if not caps.get('demo_only'):
            yield _Gate()
        elif int(caps.get('demo_slots_left') or 0) <= 0:
            yield _Gate(True, FULL)
        else:
            yield _Gate(True)
    finally:
        try:
            if got:
                conn.execute(text("SELECT RELEASE_LOCK(:n)"), {'n': name})
        finally:
            conn.close()


def announce_unlock(achiever_id):
    """Tell a Normal achiever, once, that the third review opened paid cohorts.
    Never raises: a saved review must not fail over a notice."""
    try:
        caps = capabilities(achiever_id)
        if caps.get('category') != NORMAL or not caps.get('can_charge'):
            return False
        if db.session.execute(text(
                "SELECT 1 FROM notification_logs WHERE user_id = :u AND reference_type = :t LIMIT 1"),
                {'u': str(achiever_id), 't': UNLOCK_REF}).first():
            return False
        from portal.helpers.achiever_notify import tell_achiever, achiever_url, PORTAL_PATH
        tell_achiever(
            achiever_id, 'Paid cohorts are now open for you',
            'You have completed your 3 demo sessions and students have reviewed them.\n\n'
            'You can now create paid cohorts from your portal.',
            button_url=achiever_url(PORTAL_PATH + '/cohorts'), button_label='Create a cohort',
            type='system', reference_type=UNLOCK_REF, reference_id=str(achiever_id))
        db.session.commit()
        return True
    except Exception as e:                                   # noqa: BLE001
        db.session.rollback()
        logger.warning(f"paid-unlock notice failed for {achiever_id}: {e}")
        return False
