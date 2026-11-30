/* Category: which way an achiever starts earning. Same words at approval and on
 * the Manage tab. */
export const CATEGORY_OPTIONS = [
  { value: 'high_profile', label: 'High-Profile Achiever',
    hint: 'Can create paid cohorts as soon as they are approved. No demo sessions.' },
  { value: 'normal', label: 'Normal Achiever',
    hint: 'First runs 3 free demo sessions with a student review each, then paid cohorts open.' },
];

// NULL means approved before categories existed: they keep paid access.
export const categoryLabel = (category, state) =>
  CATEGORY_OPTIONS.find((o) => o.value === category)?.label
  || (state && state !== 'pending' ? 'Not set (full access)' : 'Not decided');
