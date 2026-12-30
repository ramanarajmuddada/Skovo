import React from 'react';
import { FileText, X } from 'lucide-react';

/* Images and PDFs in the 1-on-1 chat: what a message shows, and what is waiting to be sent. */

export const CHAT_FILE_ACCEPT = 'image/png,image/jpeg,image/webp,image/gif,application/pdf,.pdf,.png,.jpg,.jpeg,.webp,.gif';
export const CHAT_MAX_FILES = 3;
const MAX_BYTES = 10 * 1024 * 1024;

const isImage = (f) => /\.(png|jpe?g|gif|webp)(\?|$)/i.test(f?.url || '');

/** Upload one picked file. Returns {url, name}; throws an Error with a plain message. */
export async function uploadChatFile(client, file) {
  const ok = /\.(png|jpe?g|gif|webp|pdf)$/i.test(file.name || '');
  if (!ok) throw new Error('Only images and PDFs can be sent.');
  if (file.size > MAX_BYTES) throw new Error('That file is over 10 MB.');
  const fd = new FormData();
  fd.append('file', file);
  const up = await client.upload('/upload/', fd);
  if (!up?.data?.bool) throw new Error(up?.data?.response?.message || 'Could not upload that file.');
  return { url: up.data.response.url, name: up.data.response.original_name || file.name };
}

/** Files under a message bubble. */
export function ChatFileList({ files, mine }) {
  if (!files?.length) return null;
  return (
    <div className="mt-1.5 space-y-1.5">
      {files.map((f, i) => (isImage(f) ? (
        <a key={i} href={f.url} target="_blank" rel="noopener noreferrer" title={f.name} className="block">
          <img src={f.url} alt={f.name} loading="lazy" className="max-h-44 w-full rounded-lg object-cover" />
        </a>
      ) : (
        <a key={i} href={f.url} target="_blank" rel="noopener noreferrer"
          className={`flex items-center gap-2 rounded-lg px-2.5 py-2 text-xs font-semibold ${mine ? 'bg-white/20 text-white' : 'bg-white text-slate-700 border border-slate-200'}`}>
          <FileText size={14} className="shrink-0" /><span className="truncate">{f.name}</span>
        </a>
      )))}
    </div>
  );
}

/** Files picked but not sent yet. */
export function PendingFiles({ files, onRemove }) {
  if (!files.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5 px-4 pt-2 shrink-0">
      {files.map((f, i) => (
        <span key={i} className="inline-flex items-center gap-1 max-w-[12rem] rounded-lg bg-slate-100 text-slate-700 text-xs px-2 py-1">
          <FileText size={12} className="shrink-0" /><span className="truncate">{f.name}</span>
          <button type="button" onClick={() => onRemove(i)} aria-label={`Remove ${f.name}`} className="text-slate-400 hover:text-red-600"><X size={12} /></button>
        </span>
      ))}
    </div>
  );
}
