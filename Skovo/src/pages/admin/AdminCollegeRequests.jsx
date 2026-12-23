import useLive from '../../hooks/useLive';
import React, { useCallback, useEffect, useState } from 'react';
import { adminApi as api } from '../../services/api';
import { Button, Input, Modal, Textarea, FormSelect } from '../../components/ui/index.jsx';

const ADMIN = '/skovo-platform-panel-admin';
const TABS = [['pending', 'Pending'], ['approved', 'Approved'], ['rejected', 'Rejected']];
const OWNERSHIP = [
  { value: 'private', label: 'Private' },
  { value: 'government', label: 'Government' },
];
const TYPES = [...OWNERSHIP, { value: 'autonomous', label: 'Autonomous' }];

const when = (iso) => (iso ? new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '');

/* Approve with corrections: a student's spelling should not become the record. */
function ApproveModal({ request, onClose, onDone }) {
  const [form, setForm] = useState({
    name: request.name, type: request.ownership,
    ownership: request.ownership === 'autonomous' ? '' : request.ownership, city: request.city || '',
    district: request.district || '', state: request.state || '', website_url: request.website_url || '',
  });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));

  const approve = async () => {
    setBusy(true); setError('');
    try {
      if (form.type === 'autonomous' && !form.ownership) {
        setError('Choose Government or Private for this autonomous college.');
        setBusy(false);
        return;
      }
      const payload = { ...form, ownership: form.type === 'autonomous' ? form.ownership : form.type };
      const { data } = await api.post(`${ADMIN}/college-requests/${request.id}/approve`, payload);
      if (data.bool) onDone(data.response.message);
      else setError(data.response?.message || 'Could not approve.');
    } catch {
      setError('Could not approve. Try again.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal isOpen onClose={onClose} title="Approve and add college" size="lg"
      footer={(
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={onClose}>Cancel</Button>
          <Button onClick={approve} disabled={busy}>{busy ? 'Adding…' : 'Add to college list'}</Button>
        </div>
      )}>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div className="sm:col-span-2">
          <Input label="College name" required value={form.name} maxLength={200} onChange={(e) => set('name', e.target.value)} />
        </div>
        <FormSelect label="College type" required value={form.type} options={TYPES}
          onChange={(v) => set('type', v)} />
        {form.type === 'autonomous' && (
          <FormSelect label="Government or Private" required value={form.ownership} options={OWNERSHIP}
            onChange={(v) => set('ownership', v)} />
        )}
        <Input label="State" value={form.state} onChange={(e) => set('state', e.target.value)} />
        <Input label="District" value={form.district} onChange={(e) => set('district', e.target.value)} />
        <Input label="City or town" value={form.city} onChange={(e) => set('city', e.target.value)} />
        <div className="sm:col-span-2">
          <Input label="Website" value={form.website_url} onChange={(e) => set('website_url', e.target.value)} />
        </div>
        {error && <p role="alert" className="sm:col-span-2 text-sm text-red-600">{error}</p>}
        <p className="sm:col-span-2 text-xs text-slate-500">
          Fees, courses and other details can be added afterwards on the Colleges page.
        </p>
      </div>
    </Modal>
  );
}

function RejectModal({ request, onClose, onDone }) {
  const [reason, setReason] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const reject = async () => {
    if (!reason.trim()) return setError('Give a reason — the student sees it.');
    setBusy(true); setError('');
    try {
      const { data } = await api.post(`${ADMIN}/college-requests/${request.id}/reject`, { reason });
      if (data.bool) onDone(data.response.message);
      else setError(data.response?.message || 'Could not reject.');
    } catch {
      setError('Could not reject. Try again.');
    } finally {
      setBusy(false);
    }
    return undefined;
  };
  return (
    <Modal isOpen onClose={onClose} title={`Reject “${request.name}”`}
      footer={(
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={onClose}>Cancel</Button>
          <Button variant="danger" onClick={reject} disabled={busy}>{busy ? 'Rejecting…' : 'Reject request'}</Button>
        </div>
      )}>
      <Textarea label="Reason (shown to the student)" required rows={3} maxLength={500}
        value={reason} error={error} onChange={(e) => { setReason(e.target.value); setError(''); }} />
    </Modal>
  );
}

export default function AdminCollegeRequests() {
  const [status, setStatus] = useState('pending');
  const [data, setData] = useState({ requests: [], counts: {} });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [approving, setApproving] = useState(null);
  const [rejecting, setRejecting] = useState(null);

  const load = useCallback((which) => {
    api.get(`${ADMIN}/college-requests`, { status: which })
      .then(({ data: d }) => {
        if (d.bool) { setData(d.response); setError(''); }
        else setError(d.response?.message || 'Could not load the requests.');
      })
      .catch(() => setError('Could not load the requests.'))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => { load(status); }, [status, load]);
  useLive(['colleges', 'notifications'], () => load(status));

  const done = (message) => {
    setApproving(null); setRejecting(null);
    setNotice(message);
    load(status);
  };

  const link = async (request, match) => {
    setNotice(''); setError('');
    try {
      const { data: d } = await api.post(`${ADMIN}/college-requests/${request.id}/approve`, { college_id: match.id });
      if (d.bool) done(d.response.message);
      else setError(d.response?.message || 'Could not link the request.');
    } catch {
      setError('Could not link the request.');
    }
  };

  return (
    <div className="p-4 sm:p-6 space-y-4">
      {approving && <ApproveModal request={approving} onClose={() => setApproving(null)} onDone={done} />}
      {rejecting && <RejectModal request={rejecting} onClose={() => setRejecting(null)} onDone={done} />}

      <div>
        <h1 className="text-2xl font-black text-slate-900">College Requests</h1>
        <p className="text-sm text-slate-500 mt-0.5">Colleges students could not find in the list.</p>
      </div>

      <div className="flex gap-2 flex-wrap" role="group" aria-label="Request status">
        {TABS.map(([value, label]) => (
          <button key={value} type="button" aria-pressed={status === value}
            onClick={() => { if (status !== value) { setLoading(true); setNotice(''); setStatus(value); } }}
            className={`px-4 min-h-11 rounded-xl text-sm font-semibold border ${status === value
              ? 'bg-blue-600 text-white border-blue-600' : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'}`}>
            {label}{data.counts[value] !== undefined ? ` (${data.counts[value]})` : ''}
          </button>
        ))}
      </div>

      {notice && <div role="status" className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{notice}</div>}
      {error && <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      {loading ? (
        <div className="h-32 rounded-2xl bg-white border border-slate-100 animate-pulse" />
      ) : !data.requests.length ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-sm text-slate-500">
          No {status} requests.
        </div>
      ) : (
        <ul className="space-y-3">
          {data.requests.map((r) => {
            const exact = r.matches?.some((m) => m.exact);
            return (
              <li key={r.id} className="bg-white rounded-2xl border border-slate-200 p-4 space-y-3">
                <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-bold text-slate-900 break-words">{r.name}</p>
                    <p className="text-sm text-slate-500">
                      <span className="capitalize">{r.ownership}</span> · {[r.city, r.district, r.state].filter(Boolean).join(', ')}
                    </p>
                    {r.website_url && (
                      <a href={r.website_url} target="_blank" rel="noopener noreferrer" className="text-sm text-blue-600 underline break-all">{r.website_url}</a>
                    )}
                  </div>
                  {r.status === 'pending' && (
                    <div className="flex gap-2 shrink-0">
                      <Button onClick={() => setApproving(r)} disabled={exact}>Approve</Button>
                      <Button variant="secondary" onClick={() => setRejecting(r)}>Reject</Button>
                    </div>
                  )}
                </div>

                {r.matches?.length > 0 && (
                  <div className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-800">
                    <p className="font-semibold">{exact ? 'This college is already listed.' : 'Check these first — it may already be listed:'}</p>
                    {r.matches.map((m) => (
                      <p key={m.id} className="flex flex-wrap items-center gap-x-3">
                        <span>{m.name}{[m.city, m.district].filter(Boolean).length ? ` (${[m.city, m.district].filter(Boolean).join(', ')})` : ''}</span>
                        <button type="button" className="min-h-9 font-bold underline" onClick={() => link(r, m)}>
                          It is this one
                        </button>
                      </p>
                    ))}
                  </div>
                )}

                {r.status === 'approved' && r.college_name && <p className="text-sm text-emerald-700">Listed as {r.college_name}</p>}
                {r.status === 'rejected' && r.admin_note && <p className="text-sm text-red-600 break-words">Reason: {r.admin_note}</p>}

                <details>
                  <summary className="cursor-pointer text-sm font-semibold text-slate-600 min-h-9">
                    Requested by {r.requests.length === 1 ? (r.requests[0].student_name || 'a student') : `${r.requests.length} students`} · {when(r.created_at)}
                  </summary>
                  <ul className="mt-1 space-y-1 text-sm text-slate-600">
                    {r.requests.map((q) => (
                      <li key={q.id} className="break-words">
                        {q.student_name || 'Student'}{q.student_email ? ` (${q.student_email})` : ''} · {when(q.created_at)}
                        {q.notes && <span className="block text-slate-500">“{q.notes}”</span>}
                      </li>
                    ))}
                  </ul>
                </details>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
