/**
 * The student's city is typed (their district is picked from a list). Same
 * rule as the server (portal/routes/Profile/profile.py clean_city): letters in
 * any script with their vowel signs, spaces and . - ' ( ) , — at most 100.
 */
const CITY = /^\p{L}[\p{L}\p{M} .\-'(),]*$/u;

export const tidyCity = (v) => String(v || '').replace(/\s+/g, ' ').trim();

/** '' when fine (or empty), otherwise the message to show under the field. */
export function cityError(v) {
  const t = tidyCity(v);
  if (!t) return '';
  if (t.length > 100) return 'Keep it under 100 characters.';
  return CITY.test(t) ? '' : 'Use letters only — no numbers or symbols.';
}
