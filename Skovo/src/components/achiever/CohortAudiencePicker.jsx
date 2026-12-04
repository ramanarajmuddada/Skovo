import React, { useEffect, useMemo, useState } from 'react';
import { Check } from 'lucide-react';
import { achieverApi } from '../../services/api';
import FormMultiSelect from '../ui/FormMultiSelect';

/**
 * "Who is this cohort for?" on the achiever's cohort form.
 *
 * One tap per student group (Engineering, MBA, BBA, ...), optional engineering
 * branches, and a search for any other degree. The groups and their values come
 * from the server (GET /achievers/portal/cohort-audience), which reads the same
 * lists a student's profile is filled from, so a cohort for "Engineering"
 * matches a student whose profile says Engineering.
 *
 * Choosing nothing means everyone. Otherwise only students in the chosen groups
 * see and can join the cohort (enforced by the server); they see it marked "For you".
 */
const AUDIENCE_FIELDS = ['target_categories', 'target_degree_cats', 'target_degrees', 'target_branches'];
const ENGINEERING = 'Engineering';

const uniq = (a) => [...new Set(a)];

export default function CohortAudiencePicker({ value, onChange }) {
  const [opts, setOpts] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let alive = true;
    achieverApi.get('/achievers/portal/cohort-audience')
      .then(({ data }) => { if (alive) { if (data?.bool) setOpts(data.response); else setFailed(true); } })
      .catch(() => { if (alive) setFailed(true); });
    return () => { alive = false; };
  }, []);

  const v = useMemo(() => Object.fromEntries(AUDIENCE_FIELDS.map((f) => [f, value?.[f] || []])), [value]);
  const everyone = AUDIENCE_FIELDS.every((f) => v[f].length === 0);
  const isOn = (g) => Object.entries(g.values).every(([f, vs]) => vs.every((x) => v[f].includes(x)));
  const engineering = v.target_degree_cats.includes(ENGINEERING);

  const toggle = (g) => {
    const next = { ...v };
    const on = isOn(g);
    for (const [f, vs] of Object.entries(g.values)) {
      next[f] = on ? next[f].filter((x) => !vs.includes(x)) : uniq([...next[f], ...vs]);
    }
    if (!next.target_degree_cats.includes(ENGINEERING)) next.target_branches = [];
    onChange(next);
  };

  // Degrees already covered by a selected group are not offered again in "Other".
  const groupDegrees = new Set((opts?.groups || []).flatMap((g) => g.values.target_degrees || []));
  const otherDegrees = v.target_degrees.filter((d) => !groupDegrees.has(d));

  const chip = (active) => `inline-flex items-center gap-1 min-h-9 px-3 py-1.5 text-xs font-bold rounded-xl border-2 transition-all ${
    active ? 'chip-active' : 'border-slate-200 text-slate-600 hover:border-slate-300'}`;

  return (
    <div>
      <p className="block text-xs font-semibold text-slate-600 mb-1">Who is this cohort for?</p>
      <p className="text-[11px] text-slate-400 mb-2">
        Pick one or more groups. Only students in these groups will see and join it. Leave it on Everyone to show it to all students.
      </p>

      {failed && <p className="text-xs text-amber-600 mb-2">Could not load the student groups. It will be open to everyone.</p>}

      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Student groups">
        <button type="button" aria-pressed={everyone} className={chip(everyone)}
                onClick={() => onChange(Object.fromEntries(AUDIENCE_FIELDS.map((f) => [f, []])))}>
          {everyone && <Check size={12} />} Everyone
        </button>
        {!opts && !failed && <span className="text-xs text-slate-400 self-center">Loading groups…</span>}
        {(opts?.groups || []).map((g) => {
          const on = isOn(g);
          return (
            <button key={g.key} type="button" aria-pressed={on} className={chip(on)} onClick={() => toggle(g)}>
              {on && <Check size={12} />} {g.label}
            </button>
          );
        })}
      </div>

      {engineering && opts && (
        <div className="mt-3">
          <FormMultiSelect
            label="Engineering branches (optional)"
            values={v.target_branches}
            onChange={(b) => onChange({ ...v, target_branches: b })}
            options={(opts.engineering_branches || []).map((b) => ({ value: b, label: b }))}
            placeholder="All branches"
            hint="Leave empty for every branch." />
        </div>
      )}

      {opts && (
        <div className="mt-3">
          <FormMultiSelect
            label="Other degree courses (optional)"
            values={otherDegrees}
            onChange={(picked) => onChange({ ...v, target_degrees: uniq([...v.target_degrees.filter((d) => groupDegrees.has(d)), ...picked]) })}
            options={(opts.degrees || []).filter((d) => !groupDegrees.has(d)).map((d) => ({ value: d, label: d }))}
            placeholder="Search any degree, e.g. B.Arch, BHM, B.Des" />
        </div>
      )}
    </div>
  );
}
