"""A payment cancelled at checkout shows in the student's Payments history as 'Cancelled'."""
import uuid

from sqlalchemy import text

from portal.helpers.sp import call_proc, call_proc_one


def _order(db, user, status, reason=None):
    oid = str(uuid.uuid4())
    db.session.execute(text(
        "INSERT INTO payment_orders (id, order_no, kind, student_id, currency, gross, discount, status, failure_reason, "
        "commission_rate, platform_fee, achiever_earning, created_at, updated_at) "
        "VALUES (:i, :n, 'subscription', :u, 'INR', 100, 0, :s, :r, 0, 0, 0, UTC_TIMESTAMP(), UTC_TIMESTAMP())"),
        {'i': oid, 'n': f'CT-{oid[:12].upper()}', 'u': user, 's': status, 'r': reason})
    db.session.commit()
    return oid


def test_cancelled_at_checkout_is_listed(db, user):
    from portal.helpers.sql_file import apply_sql_file
    apply_sql_file('database/stored_procedures/business/payments_history.sql')
    cancelled = _order(db, user, 'created', 'cancelled_by_user')
    dropped = _order(db, user, 'failed', 'PAYMENT_USER_DROPPED_WEBHOOK')
    abandoned = _order(db, user, 'created')                 # never reached the gateway: stays hidden
    real_fail = _order(db, user, 'failed', 'PAYMENT_FAILED_WEBHOOK')
    try:
        got = {r['id']: r['status'] for r in call_proc('sp_payment_history_student', user, 50, 0)}
        assert got[cancelled] == 'cancelled' and got[dropped] == 'cancelled'
        assert abandoned not in got
        assert got[real_fail] == 'failed'
        s = call_proc_one('sp_payment_history_summary', user)
        assert int(s['failed']) == 1                        # a cancelled payment is not counted as a failure
    finally:
        db.session.execute(text("DELETE FROM payment_orders WHERE id IN (:a,:b,:c,:d)"),
                           {'a': cancelled, 'b': dropped, 'c': abandoned, 'd': real_fail})
        db.session.commit()
