import React, { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, ChevronRight, Plus, Trash2 } from 'lucide-react';
import { api } from '../../services/api';
import { Card, Modal, useToast } from '../ui/index.jsx';
import useLive from '../../hooks/useLive';
import FormSelect from '../ui/FormSelect';

/* Readiness v2.1 — the tasks a student does inside the app.
   Every task is checked on the server; points come back in the reply. */

const PILLAR_LABEL = { clarity: 'Clarity', skill: 'Skill', proof: 'Proof' };
const INPUT = 'mt-1 w-full min-h-11 rounded-xl border border-slate-200 px-3 text-sm';
const BTN = 'min-h-11 px-5 rounded-xl bg-violet-600 text-white text-sm font-semibold disabled:opacity-50';
const OPT = (on) => `w-full min-h-11 text-left px-3 py-2 rounded-xl border text-sm ${on ? 'border-violet-500 bg-violet-50 text-violet-800 font-semibold' : 'border-slate-200 text-slate-700'}`;

const QUIZ_KINDS = ['stream_explorer', 'skill_quiz', 'skill_test', 'advanced_skill_test'];
const GOAL_KEYS = ['set_goal', 'goal_update'];
const DOMAIN_KEYS = ['pick_domain', 'domain_change'];

async function send(path, payload) {
  try {
    const { data } = await api.post(`/readiness/v21/${path}`, payload || {});
    return { ok: !!data?.bool, data: data?.response || {} };
  } catch {
    return { ok: false, data: { message: 'Could not reach the server. Try again.' } };
  }
}

const lines = (s) => (s || '').split(/[\n,]/).map((x) => x.trim()).filter(Boolean);

// Finished by doing it elsewhere in the app: shown as completed and switched off.
const ACTIVITY = ['finished_onboarding', 'completed_profile', 'uploaded_document', 'joined_community', 'created_community',
  'attended_cohort', 'applied_opportunity'];

function isDone(t, meta) {
  const k = t.action_key;
  if (k === 'interest_check') return !!meta.interest_result;
  if (k === 'readiness_check') return (meta.parts_done || []).length >= 4;
  if (k === 'set_goal') return !!meta.goal;
  if (k === 'pick_domain') return !!meta.domain;
  if (k === 'exam_roadmap') return meta.has_exam_roadmap;
  if (k === 'college_shortlist') return meta.has_shortlist;
  if (k === 'career_plan') return meta.has_career_plan;
  if (k === 'portfolio') return meta.has_portfolio;
  if (k === 'skill_roadmap') return !!meta.roadmap?.milestones?.some((m) => m.done);
  if (ACTIVITY.includes(k)) return (meta.earned || []).includes(k);
  return false;
}

// Finished one-time tasks leave the list. The roadmap stays until every step is done,
// because its steps are ticked off from inside it.
function isHidden(t, meta) {
  const k = t.action_key;
  if (k === 'set_goal') return !!meta.goal;
  if (k === 'pick_domain') return !!meta.domain;
  if (k === 'skill_roadmap') { const m = meta.roadmap?.milestones; return !!m?.length && m.every((x) => x.done); }
  return false;
}

function note(t, meta) {
  const k = t.action_key;
  if (k === 'stream_explorer') return `${(meta.passed?.stream_explorer || []).length} of ${t.limit_value} modules passed`;
  if (k === 'skill_test' || k === 'advanced_skill_test') return `${(meta.passed?.[k] || []).length} of ${t.limit_value} passed`;
  if (k === 'readiness_check') return `${(meta.parts_done || []).length} of 4 parts`;
  if (k === 'skill_quiz') return `up to ${t.limit_value} a month`;
  if (k === 'goal_update' && !meta.goal) return 'Set a goal first';
  if (k === 'domain_change' && !meta.domain) return 'Pick a domain first';
  return '';
}

export default function ReadinessTasks({ onChanged }) {
  const [data, setData] = useState(null);
  const [open, setOpen] = useState(null);

  const load = useCallback(() => {
    api.get('/readiness/v21/tasks').then(({ data: d }) => d?.bool && setData(d.response)).catch(() => {});
  }, []);
  useEffect(() => { load(); }, [load]);
  useLive(['readiness'], load);

  if (!data?.tasks?.length) return null;
  const { meta } = data;
  const close = () => setOpen(null);
  const done = () => { load(); onChanged?.(); };

  return (
    <Card className="p-4">
      <p className="text-sm font-bold text-slate-800">Tasks you can do here</p>
      <p className="text-xs text-slate-500 mb-2">Finish them in the app and points are added straight away.</p>
      <ul className="divide-y divide-slate-100">
        {data.tasks.filter((t) => !isHidden(t, meta)).map((t) => {
          const finished = isDone(t, meta);
          const blocked = (t.action_key === 'goal_update' && !meta.goal) || (t.action_key === 'domain_change' && !meta.domain)
                          || (ACTIVITY.includes(t.action_key) && finished);
          return (
            <li key={t.action_key}>
              <button type="button" disabled={blocked} onClick={() => setOpen(t)}
                      className="w-full min-h-14 py-2 flex items-center gap-3 text-left disabled:opacity-50">
                {finished ? <CheckCircle2 size={18} className="text-emerald-600 shrink-0" /> : <span className="w-[18px] h-[18px] rounded-full border-2 border-slate-300 shrink-0" />}
                <span className="flex-1 min-w-0">
                  <span className="block text-sm font-semibold text-slate-800">{t.label}</span>
                  <span className="block text-xs text-slate-500">{PILLAR_LABEL[t.pillar]} +{t.points}{note(t, meta) ? ` · ${note(t, meta)}` : ''}</span>
                </span>
                <ChevronRight size={16} className="text-slate-400 shrink-0" />
              </button>
            </li>
          );
        })}
      </ul>
      {open && <TaskModal key={open.action_key} task={open} meta={meta} onClose={close} onDone={done} />}
    </Card>
  );
}

function TaskModal({ task, meta, onClose, onDone }) {
  const k = task.action_key;
  let body = null;
  if (k === 'interest_check') body = <InterestForm meta={meta} onDone={onDone} onClose={onClose} />;
  else if (k === 'readiness_check') body = <ReadinessForm meta={meta} onDone={onDone} />;
  else if (GOAL_KEYS.includes(k)) body = <GoalForm meta={meta} update={k === 'goal_update'} onDone={onDone} onClose={onClose} />;
  else if (DOMAIN_KEYS.includes(k)) body = <DomainForm meta={meta} onDone={onDone} onClose={onClose} />;
  else if (k === 'exam_roadmap') body = <ExamForm onDone={onDone} onClose={onClose} />;
  else if (k === 'college_shortlist') body = <ShortlistForm onDone={onDone} onClose={onClose} />;
  else if (k === 'skill_roadmap') body = <RoadmapForm meta={meta} onDone={onDone} onClose={onClose} />;
  else if (k === 'career_plan') body = <CareerForm onDone={onDone} onClose={onClose} />;
  else if (k === 'portfolio') body = <PortfolioForm onDone={onDone} onClose={onClose} />;
  else if (QUIZ_KINDS.includes(k)) body = <QuizPicker kind={k} meta={meta} onDone={onDone} onClose={onClose} />;
  return (
    <Modal isOpen onClose={onClose} title={task.label}>
      <p className="text-xs text-slate-500 mb-3">{task.evidence} · {PILLAR_LABEL[task.pillar]} +{task.points}</p>
      {body}
    </Modal>
  );
}

/* Shared: send, show the server's message, close on success. */
function useSubmit(path, onDone, onClose) {
  const toast = useToast();
  const [saving, setSaving] = useState(false);
  const run = async (payload, keepOpen) => {
    setSaving(true);
    const r = await send(path, payload);
    setSaving(false);
    if (r.ok) { toast.success(r.data.message || 'Saved.'); onDone(); if (!keepOpen) onClose?.(); } else toast.error(r.data.message || 'Could not save.');
    return r;
  };
  return [run, saving];
}

function InterestForm({ meta, onDone, onClose }) {
  const [a, setA] = useState(Array(12).fill(null));
  const [run, saving] = useSubmit('tasks/interest', onDone, null);
  const [res, setRes] = useState(meta.interest_result ? { interest: meta.interest_result } : null);
  const items = meta.interest_items || [];
  if (res) {
    return (
      <div className="space-y-3 text-sm">
        <p className="font-semibold text-slate-800">Your top interests</p>
        <ol className="list-decimal pl-5 text-slate-700">{res.interest.top.map((t) => <li key={t.key}>{t.label}</li>)}</ol>
        <button type="button" onClick={onClose} className={BTN}>Done</button>
      </div>
    );
  }
  const labels = ['Not for me', 'Okay', 'Love it'];
  return (
    <div className="space-y-4 text-sm">
      {items.map((it, i) => (
        <div key={it.i}>
          <p className="text-slate-800 mb-1.5">{i + 1}. {it.text}</p>
          <div className="grid grid-cols-3 gap-2">
            {labels.map((l, v) => (
              <button key={l} type="button" className={OPT(a[i] === v)} onClick={() => setA(a.map((x, j) => (j === i ? v : x)))}>{l}</button>
            ))}
          </div>
        </div>
      ))}
      <button type="button" className={BTN} disabled={saving || a.some((x) => x === null)}
              onClick={async () => { const r = await run({ answers: a }, true); if (r.ok) setRes(r.data); }}>
        See my interests
      </button>
    </div>
  );
}

function ReadinessForm({ meta, onDone }) {
  const [part, setPart] = useState(null);
  const [a, setA] = useState([]);
  const [run, saving] = useSubmit('tasks/readiness-part', onDone, null);
  const parts = meta.readiness_parts || [];
  const done = meta.parts_done || [];
  if (!part) {
    return (
      <div className="space-y-2">
        {parts.map((p) => (
          <button key={p.key} type="button" className={OPT(false)} disabled={done.includes(p.key)}
                  onClick={() => { setPart(p); setA(Array(p.questions.length).fill(0)); }}>
            {p.label}{done.includes(p.key) ? ' · done ✓' : ''}
          </button>
        ))}
      </div>
    );
  }
  const scale = ['Not yet', 'A little', 'Mostly', 'Fully'];
  return (
    <div className="space-y-4 text-sm">
      {part.questions.map((q, i) => (
        <div key={q}>
          <p className="text-slate-800 mb-1.5">{q}</p>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {scale.map((l, v) => (
              <button key={l} type="button" className={OPT(a[i] === v + 1)} onClick={() => setA(a.map((x, j) => (j === i ? v + 1 : x)))}>{l}</button>
            ))}
          </div>
        </div>
      ))}
      <button type="button" className={BTN} disabled={saving || a.some((x) => !x)}
              onClick={async () => { const r = await run({ part: part.key, answers: a }, true); if (r.ok) setPart(null); }}>
        Save this part
      </button>
    </div>
  );
}

function GoalForm({ meta, update, onDone, onClose }) {
  const [f, setF] = useState({ goal_type: meta.goal?.goal_type || '', target: '', why: '' });
  const [run, saving] = useSubmit('tasks/goal', onDone, onClose);
  const types = Object.entries(meta.goal_types || {}).map(([value, label]) => ({ value, label }));
  return (
    <div className="space-y-3 text-sm">
      {meta.goal && <p className="text-xs text-slate-500">Current goal: <b>{meta.goal.target}</b></p>}
      <label className="block"><span className="text-xs font-semibold text-slate-600">What kind of goal?</span>
        <FormSelect value={f.goal_type} onChange={(v) => setF({ ...f, goal_type: v })} placeholder="Choose" options={types} />
      </label>
      <label className="block"><span className="text-xs font-semibold text-slate-600">{update ? 'New target' : 'Your target'}</span>
        <input className={INPUT} value={f.target} maxLength={120} onChange={(e) => setF({ ...f, target: e.target.value })}
               placeholder="e.g. B.Tech Computer Science, or Data Analyst" aria-label="Target" />
      </label>
      <label className="block"><span className="text-xs font-semibold text-slate-600">Why? (optional)</span>
        <input className={INPUT} value={f.why} maxLength={300} onChange={(e) => setF({ ...f, why: e.target.value })} aria-label="Why" />
      </label>
      <button type="button" className={BTN} disabled={saving || !f.goal_type || f.target.trim().length < 3} onClick={() => run(f)}>
        {update ? 'Update goal' : 'Save goal'}
      </button>
    </div>
  );
}

function DomainForm({ meta, onDone, onClose }) {
  const [domain, setDomain] = useState('');
  const [run, saving] = useSubmit('tasks/domain', onDone, onClose);
  return (
    <div className="space-y-2 text-sm">
      {meta.domain && <p className="text-xs text-slate-500">Current domain: <b>{meta.domains?.[meta.domain]}</b></p>}
      {Object.entries(meta.domains || {}).map(([k, l]) => (
        <button key={k} type="button" className={OPT(domain === k)} onClick={() => setDomain(k)}>{l}</button>
      ))}
      <button type="button" className={BTN} disabled={saving || !domain} onClick={() => run({ domain })}>Save domain</button>
    </div>
  );
}

function ExamForm({ onDone, onClose }) {
  const [exam, setExam] = useState('');
  const [steps, setSteps] = useState([{ title: '', date: '' }, { title: '', date: '' }, { title: '', date: '' }]);
  const [run, saving] = useSubmit('tasks/exam-roadmap', onDone, onClose);
  const set = (i, patch) => setSteps(steps.map((s, j) => (j === i ? { ...s, ...patch } : s)));
  const ok = exam.trim().length >= 2 && steps.filter((s) => s.title.trim().length >= 3 && s.date).length >= 3
    && steps.every((s) => (!s.title && !s.date) || (s.title.trim().length >= 3 && s.date));
  return (
    <div className="space-y-3 text-sm">
      <label className="block"><span className="text-xs font-semibold text-slate-600">Which exam?</span>
        <input className={INPUT} value={exam} onChange={(e) => setExam(e.target.value)} placeholder="e.g. JEE Main" aria-label="Exam" /></label>
      <p className="text-xs font-semibold text-slate-600">Steps with dates, in order (at least 3)</p>
      {steps.map((s, i) => (
        <div key={i} className="grid grid-cols-[1fr_auto] gap-2 items-end">
          <input className={INPUT} value={s.title} onChange={(e) => set(i, { title: e.target.value })} placeholder="e.g. Finish the syllabus" aria-label={`Step ${i + 1}`} />
          <input type="date" className={INPUT} value={s.date} min={new Date().toISOString().slice(0, 10)} onChange={(e) => set(i, { date: e.target.value })} aria-label={`Date ${i + 1}`} />
        </div>
      ))}
      <button type="button" className="text-xs font-semibold text-violet-700 inline-flex items-center gap-1 min-h-11" onClick={() => setSteps([...steps, { title: '', date: '' }])}><Plus size={14} /> Add a step</button>
      <div><button type="button" className={BTN} disabled={saving || !ok}
                   onClick={() => run({ exam, milestones: steps.filter((s) => s.title && s.date) })}>Save roadmap</button></div>
    </div>
  );
}

function ShortlistForm({ onDone, onClose }) {
  const [rows, setRows] = useState(Array.from({ length: 5 }, () => ({ name: '', reason: '' })));
  const [run, saving] = useSubmit('tasks/shortlist', onDone, onClose);
  const set = (i, patch) => setRows(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  const full = rows.filter((r) => r.name.trim().length >= 3 && r.reason.trim().length >= 10);
  return (
    <div className="space-y-3 text-sm">
      <p className="text-xs text-slate-500">Add at least 5 colleges and say why each one fits you.</p>
      {rows.map((r, i) => (
        <div key={i} className="rounded-xl border border-slate-100 p-2 space-y-1.5">
          <div className="flex gap-2">
            <input className={INPUT} value={r.name} onChange={(e) => set(i, { name: e.target.value })} placeholder={`College ${i + 1}`} aria-label={`College ${i + 1}`} />
            {rows.length > 5 && <button type="button" className="min-h-11 px-2 text-slate-400" aria-label="Remove" onClick={() => setRows(rows.filter((_, j) => j !== i))}><Trash2 size={16} /></button>}
          </div>
          <input className={INPUT} value={r.reason} onChange={(e) => set(i, { reason: e.target.value })} placeholder="Why this college? (10+ letters)" aria-label={`Reason ${i + 1}`} />
        </div>
      ))}
      <button type="button" className="text-xs font-semibold text-violet-700 inline-flex items-center gap-1 min-h-11" onClick={() => setRows([...rows, { name: '', reason: '' }])}><Plus size={14} /> Add a college</button>
      <div><button type="button" className={BTN} disabled={saving || full.length < 5} onClick={() => run({ colleges: full })}>Save shortlist</button></div>
    </div>
  );
}

function RoadmapForm({ meta, onDone, onClose }) {
  const [domain, setDomain] = useState('');
  const [text, setText] = useState('');
  const [run, saving] = useSubmit('tasks/skill-roadmap', onDone, onClose);
  const [finish, finishing] = useSubmit('tasks/skill-roadmap-done', onDone, onClose);
  const rm = meta.roadmap;
  if (rm) {
    return (
      <div className="space-y-2 text-sm">
        <p className="text-xs text-slate-500">{rm.label} roadmap. Finish your first milestone to earn the points.</p>
        {rm.milestones.map((m, i) => (
          <div key={m.title} className="flex items-center gap-2 rounded-xl border border-slate-100 p-2">
            {m.done ? <CheckCircle2 size={17} className="text-emerald-600 shrink-0" /> : <span className="w-[17px] h-[17px] rounded-full border-2 border-slate-300 shrink-0" />}
            <span className="flex-1 min-w-0 text-slate-700">{m.title}</span>
            {!m.done && <button type="button" disabled={finishing} onClick={() => finish({ index: i })} className="min-h-11 px-3 rounded-xl bg-violet-50 text-violet-700 text-xs font-semibold">Mark done</button>}
          </div>
        ))}
      </div>
    );
  }
  const milestones = lines(text);
  return (
    <div className="space-y-3 text-sm">
      <label className="block"><span className="text-xs font-semibold text-slate-600">Domain</span>
        <FormSelect value={domain} onChange={setDomain} placeholder="Choose"
                    options={Object.entries(meta.domains || {}).map(([value, label]) => ({ value, label }))} /></label>
      <label className="block"><span className="text-xs font-semibold text-slate-600">Milestones, one per line (at least 3)</span>
        <textarea className={`${INPUT} py-2`} rows={5} value={text} onChange={(e) => setText(e.target.value)}
                  placeholder={'Learn the basics\nBuild a small project\nTake a skill test'} aria-label="Milestones" /></label>
      <button type="button" className={BTN} disabled={saving || !domain || milestones.length < 3} onClick={() => run({ domain, milestones })}>Save roadmap</button>
    </div>
  );
}

function CareerForm({ onDone, onClose }) {
  const [roles, setRoles] = useState('');
  const [emps, setEmps] = useState('');
  const [run, saving] = useSubmit('tasks/career-plan', onDone, onClose);
  return (
    <div className="space-y-3 text-sm">
      <label className="block"><span className="text-xs font-semibold text-slate-600">Target roles (at least 2, one per line)</span>
        <textarea className={`${INPUT} py-2`} rows={3} value={roles} onChange={(e) => setRoles(e.target.value)} aria-label="Target roles" /></label>
      <label className="block"><span className="text-xs font-semibold text-slate-600">Target employers (at least 2, one per line)</span>
        <textarea className={`${INPUT} py-2`} rows={3} value={emps} onChange={(e) => setEmps(e.target.value)} aria-label="Target employers" /></label>
      <button type="button" className={BTN} disabled={saving || lines(roles).length < 2 || lines(emps).length < 2}
              onClick={() => run({ roles: lines(roles), employers: lines(emps) })}>Save plan</button>
    </div>
  );
}

function PortfolioForm({ onDone, onClose }) {
  const [run, saving] = useSubmit('tasks/portfolio', onDone, onClose);
  return (
    <div className="space-y-3 text-sm">
      <p className="text-slate-600">You need 2 projects passed by an achiever, and at least one document made public in your vault.</p>
      <button type="button" className={BTN} disabled={saving} onClick={() => run({})}>Check my portfolio</button>
    </div>
  );
}

/* ── Quizzes ─────────────────────────────────────────────────────────────── */

function QuizPicker({ kind, meta, onDone, onClose }) {
  const toast = useToast();
  const [quiz, setQuiz] = useState(null);
  const [starting, setStarting] = useState(false);
  const passed = meta.passed?.[kind] || [];
  const start = async (key) => {
    setStarting(true);
    const r = await send('quiz/start', { kind, key });
    setStarting(false);
    if (r.ok) setQuiz(r.data); else toast.error(r.data.message || 'Could not start.');
  };
  if (quiz) return <QuizRun quiz={quiz} onDone={onDone} onClose={onClose} onRetry={() => { setQuiz(null); }} />;
  let choices = null;
  if (kind === 'stream_explorer') choices = (meta.streams || []).map((s) => ({ key: s.key, label: s.label, info: s.summary }));
  else if (kind !== 'skill_quiz') choices = Object.entries(meta.domains || {}).map(([key, label]) => ({ key, label }));
  if (!choices) {
    return (
      <div className="space-y-3 text-sm">
        <p className="text-slate-600">5 quick questions. Get 3 right to pass.</p>
        <button type="button" className={BTN} disabled={starting} onClick={() => start('')}>Start quiz</button>
      </div>
    );
  }
  return <ChoiceList choices={choices} passed={passed} starting={starting} onStart={start} />;
}

function ChoiceList({ choices, passed, starting, onStart }) {
  const [sel, setSel] = useState(null);
  const cur = choices.find((c) => c.key === sel);
  return (
    <div className="space-y-2 text-sm">
      {choices.map((c) => (
        <button key={c.key} type="button" className={OPT(sel === c.key)} disabled={passed.includes(c.key)} onClick={() => setSel(c.key)}>
          {c.label}{passed.includes(c.key) ? ' · passed ✓' : ''}
        </button>
      ))}
      {cur?.info && <p className="text-xs text-slate-600 bg-slate-50 rounded-xl p-3">{cur.info}</p>}
      <button type="button" className={BTN} disabled={starting || !sel} onClick={() => onStart(sel)}>
        {cur?.info ? 'I have read it — start the quiz' : 'Start the test'}
      </button>
    </div>
  );
}

function QuizRun({ quiz, onDone, onClose, onRetry }) {
  const toast = useToast();
  const [a, setA] = useState({});
  const [saving, setSaving] = useState(false);
  const [res, setRes] = useState(null);
  const submit = async () => {
    setSaving(true);
    const r = await send('quiz/submit', { attempt_id: quiz.attempt_id, answers: a });
    setSaving(false);
    if (r.ok) { setRes(r.data); onDone(); } else toast.error(r.data.message || 'Could not submit.');
  };
  if (res) {
    return (
      <div className="space-y-3 text-sm">
        <p className={`font-bold ${res.passed ? 'text-emerald-700' : 'text-red-600'}`}>{res.passed ? 'Passed' : 'Not passed'} · {res.correct} of {res.total}</p>
        <p className="text-slate-600">{res.message}</p>
        {res.passed
          ? <button type="button" className={BTN} onClick={onClose}>Done</button>
          : <button type="button" className={BTN} onClick={onRetry}>Try again</button>}
      </div>
    );
  }
  return (
    <div className="space-y-4 text-sm">
      {quiz.questions.map((q, n) => (
        <div key={q.q}>
          <p className="text-slate-800 mb-1.5">{n + 1}. {q.text}</p>
          <div className="space-y-1.5">
            {q.options.map((o, i) => <button key={o} type="button" className={OPT(a[q.q] === i)} onClick={() => setA({ ...a, [q.q]: i })}>{o}</button>)}
          </div>
        </div>
      ))}
      <button type="button" className={BTN} disabled={saving || Object.keys(a).length < quiz.questions.length} onClick={submit}>Submit answers</button>
    </div>
  );
}
