// Plays the pre-generated reply clips one after another.
import { CLIP_TEXT } from './clips.js';

let current = null;
let run = 0;
let last = [];

export const lastClips = () => last.slice();

export function captionFor(lang, keys) {
  return keys.map((key) => CLIP_TEXT[lang]?.[key] || '').filter(Boolean).join(' ');
}

export function stopVoice() {
  run += 1;
  if (current) {
    current.pause();
    current.dispatchEvent(new Event('ended'));
    current = null;
  }
}

function playOne(url) {
  return new Promise((resolve) => {
    const audio = new Audio(url);
    const timer = setTimeout(resolve, 9000);
    const done = () => {
      clearTimeout(timer);
      resolve();
    };
    current = audio;
    audio.onended = done;
    audio.onerror = done;
    audio.play().catch(done);
  });
}

/** Resolves true when every clip finished, false when it was interrupted. */
export async function speak(lang, keys) {
  stopVoice();
  const mine = run;
  const known = keys.filter((key) => CLIP_TEXT[lang]?.[key]);
  last = known.map((key) => `audio/${lang}/${key}.mp3`);
  for (const url of last) {
    if (mine !== run) return false;
    await playOne(url);
  }
  return mine === run;
}
