import React from 'react';

/**
 * How far a Normal achiever is through the 3 free demo sessions that open paid
 * cohorts. Every number comes from the lifecycle call, which is the same count
 * the server enforces.
 */
export default function DemoProgress({ demos, className = '' }) {
  if (!demos) return null;
  const { required, done, awaiting_review: waiting, scheduled, slots_left: left } = demos;

  const next = left > 0
    ? `You can add ${left} more demo${left === 1 ? '' : 's'}: a free cohort, or a free 1-on-1 booked by a student.`
    : waiting > 0
      ? 'All demo places are in use. Ask your students to rate the class so it counts.'
      : 'All demo places are in use. Finish the scheduled demos and collect a review for each.';

  return (
    <div className={`rounded-xl border border-amber-200 bg-amber-50 p-3.5 ${className}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-bold text-amber-900">
          Demo sessions: {done} of {required} reviewed
        </p>
        <div className="flex gap-1.5" aria-hidden="true">
          {Array.from({ length: required }).map((_, i) => (
            <span key={i} className={`h-2 w-8 rounded-full ${
              i < done ? 'bg-emerald-500' : i < done + waiting ? 'bg-amber-400' : i < done + waiting + scheduled ? 'bg-blue-300' : 'bg-white border border-amber-200'}`} />
          ))}
        </div>
      </div>
      <p className="text-xs text-amber-800 mt-1.5">
        {scheduled} scheduled · {waiting} waiting for a review. Paid cohorts open when all {required} are reviewed.
      </p>
      <p className="text-xs text-amber-800 mt-0.5">{next}</p>
    </div>
  );
}
