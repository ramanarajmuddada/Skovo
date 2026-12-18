// On a phone the on-screen keyboard shrinks the window, and the field being typed
// in can end up behind it. Bring it back, and leave the screen alone when the
// field is already fully visible.
const TYPING = 'input:not([type=checkbox]):not([type=radio]):not([type=file]):not([type=range]), textarea, [contenteditable="true"]';

export function keepFieldVisible() {
  if (!window.matchMedia?.('(pointer: coarse)').matches) return;
  let height = window.innerHeight;
  let timer;
  window.addEventListener('resize', () => {
    const shrank = window.innerHeight < height;
    height = window.innerHeight;
    if (!shrank) return;
    clearTimeout(timer);
    timer = setTimeout(() => {
      const field = document.activeElement;
      if (field?.matches?.(TYPING)) field.scrollIntoView({ block: 'nearest', inline: 'nearest' });
    }, 80);
  });
}
