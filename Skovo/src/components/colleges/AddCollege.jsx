import React, { useEffect, useState } from 'react';
import { api } from '../../services/api';
import { Button, FormSelect, Input, Modal, Textarea } from '../ui/index.jsx';
import { StatusBadge } from '../ui/TableComponents';

const OWNERSHIP = [
  { value: 'private', label: 'Private' },
  { value: 'government', label: 'Government' },
  { value: 'autonomous', label: 'Autonomous' },
];

const EMPTY = { name: '', ownership: '', state: '', district: '', city: '', website_url: '', notes: '' };

/* "My college is not listed": send it to an admin. A college that turns out to
 * be listed already is offered straight back instead of being requested. */
export function AddCollegeModal({ open, onClose, onSubmitted, onPickExisting, defaultName = '', defaultState = '' }) {
  const [form, setForm] = useState(EMPTY);
  const [states, setStates] = useState([]);
  const [districts, setDistricts] = useState([]);
  const [error, setError] = useState({ message: '' });
  const [sending, setSending] = useState(false);

  const set = (key, value) => {
    setForm((f) => ({ ...f, [key]: value, ...(key === 'state' ? { district: '' } : {}) }));
    setError({ message: '' });
  };

  // A fresh form each time it opens, seeded with what the student searched for.
  const [wasOpen, setWasOpen] = useState(false);
  if (open !== wasOpen) {
    setWasOpen(open);
    if (open) {
      setForm({ ...EMPTY, name: defaultName, state: defaultState });
      setError({ message: '' });
    }
  }

  useEffect(() => {
    if (!open) return;
    api.get('/auth/states')
      .then(({ data }) => { if (data.bool) setStates(data.response.states || []); })
      .catch(() => {});
  }, [open]);

  const stateId = states.find((s) => s.name === form.state)?.id;
  useEffect(() => {
    if (!stateId) return undefined;
    let on = true;
    api.get(`/auth/districts?state_id=${stateId}`)
      .then(({ data }) => { if (on && data.bool) setDistricts(data.response.districts || []); })
      .catch(() => {});
    return () => { on = false; };
  }, [stateId]);

  const submit = async () => {
    if (form.name.trim().length < 3) return setError({ field: 'name', message: 'Enter the full college name.' });
    if (!form.ownership) return setError({ field: 'ownership', message: 'Choose Government, Private or Autonomous.' });
    if (!form.state) return setError({ field: 'state', message: 'Choose your state.' });
    if (!form.district) return setError({ field: 'district', message: 'Choose a district.' });
    setSending(true);
    try {
      const { data } = await api.post('/colleges/requests', form);
      if (data.bool) {
        onSubmitted(data.response.request);
      } else {
        const r = data.response || {};
        setError({ field: r.field, message: r.message || 'Could not send your request.', college: r.college });
      }
    } catch {
      setError({ message: 'Could not send your request. Check your connection and try again.' });
    } finally {
      setSending(false);
    }
    return undefined;
  };

  const fieldError = (name) => (error.field === name ? error.message : undefined);

  return (
    <Modal
      isOpen={open}
      onClose={onClose}
      title="Add your college"
      size="lg"
      footer={(
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={onClose}>Cancel</Button>
          <Button onClick={submit} disabled={sending}>{sending ? 'Sending…' : 'Send for approval'}</Button>
        </div>
      )}
    >
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div className="sm:col-span-2">
          <Input label="College name" required value={form.name} maxLength={200}
            placeholder="Full official name" error={fieldError('name')}
            onChange={(e) => set('name', e.target.value)} />
        </div>
        <FormSelect label="College type" required value={form.ownership}
          options={OWNERSHIP} placeholder="Select" error={fieldError('ownership')}
          onChange={(v) => set('ownership', v)} />
        <FormSelect label="State" required value={form.state}
          options={states.map((s) => ({ value: s.name, label: s.name }))}
          placeholder="Select your state" error={fieldError('state')}
          onChange={(v) => set('state', v)} />
        <FormSelect label="District" required value={form.district} disabled={!form.state}
          options={stateId ? districts.map((d) => ({ value: d.name, label: d.name })) : []}
          placeholder={form.state ? 'Select the district' : 'Choose a state first'}
          error={fieldError('district')} onChange={(v) => set('district', v)} />
        <Input label="City or town" value={form.city} maxLength={100} onChange={(e) => set('city', e.target.value)} />
        <div className="sm:col-span-2">
          <Input label="College website" value={form.website_url} maxLength={300} inputMode="url"
            placeholder="https://… (optional)" error={fieldError('website_url')}
            onChange={(e) => set('website_url', e.target.value)} />
        </div>
        <div className="sm:col-span-2">
          <Textarea label="Anything else" rows={2} maxLength={500} value={form.notes}
            placeholder="Courses offered, affiliation… (optional)"
            onChange={(e) => set('notes', e.target.value)} />
        </div>
        {error.message && !error.field && (
          <div role="alert" className="sm:col-span-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
            {error.message}
            {error.college && (
              <button type="button" className="block mt-1 font-bold underline min-h-11"
                onClick={() => onPickExisting(error.college)}>
                Open {error.college.name}
              </button>
            )}
          </div>
        )}
      </div>
    </Modal>
  );
}

/* The student's own requests and where each one stands. */
export function MyCollegeRequests({ requests, onOpen }) {
  if (!requests.length) return null;
  return (
    <section aria-label="My college requests" className="rounded-2xl border border-slate-100 bg-white p-4">
      <h2 className="text-sm font-bold text-slate-900 mb-2">My college requests</h2>
      <ul className="divide-y divide-slate-100">
        {requests.map((r) => (
          <li key={r.id} className="py-2 flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="text-sm font-semibold text-slate-800 break-words">{r.college_name || r.name}</p>
              <p className="text-xs text-slate-500">{[r.city, r.district, r.state].filter(Boolean).join(', ')}</p>
              {r.status === 'rejected' && r.admin_note && (
                <p className="text-xs text-red-600 mt-0.5 break-words">{r.admin_note}</p>
              )}
              {r.status === 'approved' && r.college_id && (
                <button type="button" onClick={() => onOpen(r.college_id)}
                  className="text-xs font-bold underline min-h-9" style={{ color: 'var(--accent)' }}>
                  View college
                </button>
              )}
            </div>
            <StatusBadge status={r.status === 'approved' ? 'completed' : r.status === 'rejected' ? 'cancelled' : 'pending'}
              label={r.status} />
          </li>
        ))}
      </ul>
    </section>
  );
}
