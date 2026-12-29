import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { CheckCircle2, XCircle, Clock } from 'lucide-react';
import { api } from '../services/api';
import { StudentPage, Button } from '../components/ui/index.jsx';

// Where every checkout ends, on the website and in the apps. It shows only what
// the server reports after asking Cashfree.

const NEXT = {
  session:      { to: '/bookings',  label: 'View my bookings' },
  cohort:       { to: '/bookings',  label: 'View my bookings' },
  subscription: { to: '/skovo-pro', label: 'View Skovo Pro' },
};
const HISTORY = { to: '/payments', label: 'View my payments' };
const TRIES = 40;            // one every 3 seconds, about two minutes

function outcome(order) {
  const { status, attempt } = order;
  if (status === 'paid' || status === 'settled') return 'paid';
  if (status === 'refunded') return 'refunded';
  if (status === 'failed' || status === 'expired') return 'failed';
  return attempt || 'none';   // still unpaid: pending, failed, cancelled or none
}

const VIEWS = {
  checking:  { icon: Clock,        tone: 'text-amber-500',   title: 'Checking your payment', text: 'Please wait a moment.' },
  pending:   { icon: Clock,        tone: 'text-amber-500',   title: 'Payment is being confirmed', text: 'Your bank has not confirmed it yet. Do not pay again. Check again in a few minutes.' },
  paid:      { icon: CheckCircle2, tone: 'text-emerald-500', title: 'Payment successful', text: 'Your payment is confirmed.' },
  refunded:  { icon: CheckCircle2, tone: 'text-emerald-500', title: 'Payment refunded', text: 'This payment was returned to you.' },
  failed:    { icon: XCircle,      tone: 'text-red-500',     title: 'Payment failed', text: 'If money left your account, your bank returns it, usually in 5 to 7 working days.' },
  cancelled: { icon: XCircle,      tone: 'text-slate-400',   title: 'Payment cancelled', text: 'The payment was not completed.' },
  none:      { icon: XCircle,      tone: 'text-slate-400',   title: 'Payment not completed', text: 'No payment has been received for this order.' },
};

export default function PaymentResult() {
  const [params] = useSearchParams();
  const orderId = params.get('order');
  const [order, setOrder] = useState(null);
  const [error, setError] = useState('');
  const [round, setRound] = useState(0);
  const [done, setDone] = useState(false);

  useEffect(() => {
    if (!orderId) return undefined;
    let live = true;
    let timer;
    let count = 0;
    const check = async () => {
      let state = null;
      try {
        const { data } = await api.get(`/payments/orders/${orderId}?returned=1`);
        if (!live) return;
        if (data.bool) { setOrder(data.response); setError(''); state = outcome(data.response); }
        else setError(data.response?.message || 'Could not check this payment.');
      } catch {
        if (!live) return;
        setError('Could not check this payment. Check your connection.');
      }
      count += 1;
      if (state === 'paid' || state === 'refunded' || count >= TRIES) setDone(true);
      else timer = setTimeout(check, 3000);
    };
    check();
    return () => { live = false; clearTimeout(timer); };
  }, [orderId, round]);

  let state = order ? outcome(order) : 'checking';
  // An attempt can take a few seconds to reach Cashfree, so do not say "not
  // completed" until the checks have run for a while.
  if (state === 'none' && !done) state = 'checking';
  const view = VIEWS[state] || VIEWS.checking;
  const Icon = view.icon;
  const next = (state === 'paid' && NEXT[order?.kind]) || HISTORY;

  return (
    <StudentPage>
      <div role="status" className="max-w-md mx-auto bg-white border border-slate-200 rounded-2xl p-6 text-center space-y-3">
        <Icon size={48} className={`mx-auto ${view.tone}`} />
        <h1 className="text-xl font-bold text-slate-900">{orderId ? view.title : 'No payment to show'}</h1>
        {orderId && <p className="text-sm text-slate-600">{view.text}</p>}
        {order && <p className="text-sm font-semibold text-slate-800">₹{Number(order.amount).toLocaleString('en-IN')} · {order.order_no}</p>}
        {error && <p className="text-sm text-red-600">{error}</p>}
        {orderId && done && state !== 'paid' && state !== 'refunded' && (
          <Button onClick={() => { setDone(false); setRound(r => r + 1); }}>Check again</Button>
        )}
        <div><Link to={next.to} className="inline-flex min-h-11 items-center font-bold underline" style={{ color: 'var(--accent)' }}>{next.label}</Link></div>
      </div>
    </StudentPage>
  );
}
