import React, { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, ChevronDown, FileUp, Loader2 } from 'lucide-react';
import { adminApi as api } from '../../services/api';
import { Button } from '../../components/ui/index.jsx';

const ADMIN = '/skovo-platform-panel-admin';
const INPUT = 'w-full min-h-11 px-3 py-2 border border-slate-200 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-blue-500';
const TYPES = ['government', 'private', 'deemed', 'autonomous'];
const PER_PAGE = 20;

// Everything extracted, so nothing is published unseen.
const DETAILS = [
  ['established_year', 'Established'], ['naac_grade', 'NAAC grade'], ['nirf_ranking', 'NIRF rank'],
  ['accreditation', 'Accreditation'], ['annual_fees_min', 'Fees min (₹)'], ['annual_fees_max', 'Fees max (₹)'],
  ['hostel_fee', 'Hostel fee (₹)'], ['placement_rate', 'Placement %'], ['avg_package', 'Avg package (LPA)'],
  ['highest_package', 'Highest package (LPA)'], ['website_url', 'Website'], ['logo_url', 'Logo URL'],
  ['banner_url', 'Banner URL'], ['contact_info', 'Contact', 'long'],
  ['entrance_exams_accepted', 'Entrance exams', 'list'], ['facilities', 'Facilities', 'list'],
  ['top_recruiters', 'Top recruiters', 'list'], ['admission_process', 'Admission process', 'long'],
  ['about', 'About', 'long'],
];

const needsChoice = (r) => !r.name?.trim() || !r.ownership;

function Row({ row, onChange }) {
  const [open, setOpen] = useState(false);
  const set = (key, value) => onChange({ ...row, [key]: value });
  const setOwnership = (value) => onChange({
    ...row, ownership: value,
    // "Government" and "Private" are the type too, unless it is deemed or autonomous.
    type: !row.type || row.type === 'government' || row.type === 'private' ? value : row.type,
  });
  const tags = [
    row.existing && ['Already listed', 'bg-amber-50 text-amber-700 border-amber-200'],
    row.repeat_of && ['Repeated in file', 'bg-amber-50 text-amber-700 border-amber-200'],
    row.possible_duplicate && ['Possible duplicate', 'bg-amber-50 text-amber-700 border-amber-200'],
    needsChoice(row) && ['Needs attention', 'bg-red-50 text-red-600 border-red-200'],
  ].filter(Boolean);

  return (
    <li className="p-3 sm:p-4">
      <div className="flex items-start gap-3">
        <input type="checkbox" checked={row.include} onChange={(e) => set('include', e.target.checked)}
          aria-label={`Include ${row.name}`} className="mt-3.5 h-4 w-4 shrink-0" />
        <div className="min-w-0 flex-1 grid grid-cols-2 lg:grid-cols-12 gap-2">
          <input className={`${INPUT} col-span-2 lg:col-span-4`} value={row.name || ''} aria-label="College name"
            onChange={(e) => set('name', e.target.value)} />
          <select className={`${INPUT} lg:col-span-2 ${row.ownership ? '' : 'border-red-400'}`} value={row.ownership || ''}
            aria-label="Government or Private" onChange={(e) => setOwnership(e.target.value)}>
            <option value="">Choose…</option>
            <option value="government">Government</option>
            <option value="private">Private</option>
          </select>
          <select className={`${INPUT} lg:col-span-2 capitalize`} value={row.type || ''} aria-label="College type"
            onChange={(e) => set('type', e.target.value)}>
            <option value="">Type…</option>
            {TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <input className={`${INPUT} lg:col-span-2`} value={row.district || ''} aria-label="District" placeholder="District"
            onChange={(e) => set('district', e.target.value)} />
          <input className={`${INPUT} lg:col-span-2`} value={row.city || ''} aria-label="City" placeholder="City"
            onChange={(e) => set('city', e.target.value)} />
        </div>
        <button type="button" onClick={() => setOpen((o) => !o)} aria-expanded={open}
          aria-label={`${open ? 'Hide' : 'Show'} details of ${row.name}`}
          className="min-h-11 min-w-9 flex items-center justify-center text-slate-400 hover:text-slate-700 shrink-0">
          <ChevronDown size={18} className={open ? 'rotate-180' : ''} />
        </button>
      </div>
      <div className="pl-7 mt-1.5 text-xs text-slate-500 space-y-0.5">
        <p className="flex flex-wrap items-center gap-1.5">
          <span>{row.sno ? `#${row.sno}` : `Row ${row.row}`}</span>
          {row.type_text && <span>· {row.type_text}</span>}
          {tags.map(([label, cls]) => (
            <span key={label} className={`px-2 py-0.5 rounded-full border font-semibold ${cls}`}>{label}</span>
          ))}
        </p>
        {row.problems?.map((p) => <p key={p} className="text-red-600">{p}</p>)}
        {row.notes?.map((n) => <p key={n}>{n}</p>)}
      </div>
      {open && (
        <div className="pl-7 mt-3 grid grid-cols-1 sm:grid-cols-3 gap-3">
          {DETAILS.map(([key, label, kind]) => (
            <label key={key} className={`block text-xs font-semibold text-slate-600 ${kind ? 'sm:col-span-3' : ''}`}>
              {label}{kind === 'list' && <span className="font-normal text-slate-400"> (separate with ;)</span>}
              {kind === 'long' ? (
                <textarea rows={2} className={`${INPUT} mt-1 font-normal`} value={row[key] ?? ''}
                  onChange={(e) => set(key, e.target.value)} />
              ) : (
                <input className={`${INPUT} mt-1 font-normal`}
                  value={Array.isArray(row[key]) ? row[key].join('; ') : row[key] ?? ''}
                  onChange={(e) => set(key, e.target.value)} />
              )}
            </label>
          ))}
        </div>
      )}
    </li>
  );
}

export default function AdminCollegeUpload() {
  const fileRef = useRef(null);
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState('');      // '', 'extract', 'publish'
  const [error, setError] = useState('');
  const [summary, setSummary] = useState(null);
  const [rows, setRows] = useState([]);
  const [onlyFlagged, setOnlyFlagged] = useState(false);
  const [updateExisting, setUpdateExisting] = useState(false);
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);

  const extract = async () => {
    if (!file) return setError('Choose a PDF file first.');
    setBusy('extract'); setError(''); setResult(null); setSummary(null); setRows([]);
    try {
      const body = new FormData();
      body.append('file', file);
      const { data } = await api.upload(`${ADMIN}/college-upload/extract`, body, { timeout: 180000 });
      if (!data.bool) setError(data.response?.message || 'Could not read that file.');
      else {
        setSummary(data.response.summary);
        // Repeats and likely duplicates start unticked: the admin opts them
        // in. Colleges already listed are skipped unless "update" is chosen.
        setRows(data.response.colleges.map((r) => ({ ...r, include: !r.repeat_of && !r.possible_duplicate })));
        setPage(1); setOnlyFlagged(false);
      }
    } catch (e) {
      setError(e?.message || 'Could not upload the file.');
    } finally {
      setBusy('');
    }
    return undefined;
  };

  const chosen = rows.filter((r) => r.include && (updateExisting || !r.existing));
  const blocked = chosen.filter(needsChoice);

  const publish = async () => {
    setBusy('publish'); setError('');
    try {
      const colleges = chosen.map(({ include, existing, repeat_of, possible_duplicate, problems, notes, type_text, status_text, ...rec }) => rec);
      const { data } = await api.post(`${ADMIN}/college-upload/publish`, { colleges, update_existing: updateExisting });
      if (!data.bool) setError(data.response?.message || 'Could not publish.');
      else {
        setResult(data.response);
        setRows([]); setSummary(null); setFile(null);
        if (fileRef.current) fileRef.current.value = '';
        window.scrollTo(0, 0);
      }
    } catch {
      setError('Could not publish. Check your connection and try again — colleges already added will be skipped.');
    } finally {
      setBusy('');
    }
  };

  const flagged = (r) => needsChoice(r) || r.existing || r.repeat_of || r.problems?.length || r.notes?.length;
  const shown = onlyFlagged ? rows.filter(flagged) : rows;
  const pages = Math.max(1, Math.ceil(shown.length / PER_PAGE));
  const current = Math.min(page, pages);
  const visible = shown.slice((current - 1) * PER_PAGE, current * PER_PAGE);

  return (
    <div className="p-4 sm:p-6 space-y-4">
      <Link to={`${ADMIN}/colleges`} className="inline-flex items-center gap-1.5 min-h-11 text-sm font-medium text-slate-500 hover:text-slate-800">
        <ArrowLeft size={15} /> Colleges
      </Link>
      <div>
        <h1 className="text-2xl font-black text-slate-900">Upload college list</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Upload a PDF table with a “College Name” column. Check what was read, then publish. Nothing is saved before that.
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 p-4 flex flex-col sm:flex-row gap-3 sm:items-center">
        <input ref={fileRef} type="file" accept="application/pdf,.pdf" aria-label="College list PDF"
          onChange={(e) => { setFile(e.target.files?.[0] || null); setError(''); }}
          className="min-w-0 flex-1 text-sm file:mr-3 file:min-h-11 file:px-4 file:rounded-xl file:border-0 file:bg-blue-600 file:text-white file:font-semibold" />
        <Button onClick={extract} disabled={!file || !!busy}>
          {busy === 'extract' ? <><Loader2 size={16} className="animate-spin" /> Reading…</> : <><FileUp size={16} /> Extract colleges</>}
        </Button>
      </div>
      {busy === 'extract' && <p className="text-sm text-slate-500" role="status">A long PDF can take up to a minute.</p>}
      {error && <div role="alert" className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}

      {result && (
        <div role="status" className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800 space-y-2">
          <p className="font-bold">{result.message}</p>
          {result.skipped_rows?.length > 0 && (
            <details>
              <summary className="cursor-pointer min-h-9 font-semibold">Skipped rows</summary>
              <ul className="mt-1 list-disc pl-5">
                {result.skipped_rows.map((s) => <li key={`${s.row}-${s.name}`}>{s.name || `Row ${s.row}`}: {s.reason}</li>)}
              </ul>
            </details>
          )}
          <Link to={`${ADMIN}/colleges`} className="inline-block font-bold underline">See the college list</Link>
        </div>
      )}

      {summary && (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {[['Colleges found', summary.found], ['Government', summary.government], ['Private', summary.private],
              ['Already listed', summary.already_listed]].map(([label, value]) => (
              <div key={label} className="bg-white border border-slate-200 rounded-xl p-3">
                <p className="text-xs text-slate-500">{label}</p>
                <p className="text-xl font-black text-slate-900">{value}</p>
              </div>
            ))}
          </div>
          {summary.last_serial && (
            <p className={`text-sm ${summary.missing_serials.length ? 'text-red-600 font-semibold' : 'text-slate-600'}`}>
              {summary.missing_serials.length
                ? `Serial numbers missing from the extraction: ${summary.missing_serials.join(', ')}. Check these in the PDF.`
                : `Serial numbers ${summary.first_serial}–${summary.last_serial} are all present.`}
            </p>
          )}

          <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
            <label className="flex items-center gap-2 min-h-11">
              <input type="checkbox" checked={onlyFlagged} onChange={(e) => { setOnlyFlagged(e.target.checked); setPage(1); }} />
              Show only rows with notes
            </label>
            {summary.already_listed > 0 && (
              <label className="flex items-center gap-2 min-h-11">
                <input type="checkbox" checked={updateExisting} onChange={(e) => setUpdateExisting(e.target.checked)} />
                Update colleges already listed with the file’s details
              </label>
            )}
          </div>

          <ul className="bg-white rounded-2xl border border-slate-200 divide-y divide-slate-100">
            {visible.map((r) => (
              <Row key={r.row} row={r}
                onChange={(next) => setRows((all) => all.map((x) => (x.row === next.row ? next : x)))} />
            ))}
            {!visible.length && <li className="p-6 text-sm text-slate-500">No rows to show.</li>}
          </ul>

          {pages > 1 && (
            <div className="flex items-center justify-center gap-3 text-sm">
              <Button variant="secondary" disabled={current === 1} onClick={() => setPage(current - 1)}>Previous</Button>
              <span>Page {current} of {pages}</span>
              <Button variant="secondary" disabled={current === pages} onClick={() => setPage(current + 1)}>Next</Button>
            </div>
          )}

          <div className="sticky bottom-0 -mx-4 sm:-mx-6 px-4 sm:px-6 py-3 bg-white/95 border-t border-slate-200 flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-slate-600">
              {blocked.length
                ? <span className="text-red-600 font-semibold">{blocked.length} selected row(s) need a name and Government or Private.</span>
                : `${chosen.length} of ${rows.length} will be published.`}
            </p>
            <Button onClick={publish} disabled={!!busy || !chosen.length || blocked.length > 0}>
              {busy === 'publish' ? <><Loader2 size={16} className="animate-spin" /> Publishing…</> : `Publish ${chosen.length} colleges`}
            </Button>
          </div>
        </>
      )}
    </div>
  );
}
