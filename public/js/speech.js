// The only file that knows about the speech engine. Swap this one for Bhashini or Sarvam.
const Engine = window.SpeechRecognition || window.webkitSpeechRecognition;
const LOCALE = { bn: 'bn-IN', hi: 'hi-IN', en: 'en-IN' };

export const speechSupported = Boolean(Engine);

export const SPEECH_ERRORS = {
  unsupported: 'This browser has no speech recognition. Please open BoloTicket in Chrome, or type the sentence below.',
  'not-allowed': 'The microphone is blocked. Allow it in the address bar and press the button again.',
  'service-not-allowed': 'Speech recognition is blocked in this browser. Please use Chrome.',
  'audio-capture': 'No microphone was found.',
  network: 'Speech recognition needs an internet connection.',
};

/** Listens for one sentence. Resolves { texts, error }; texts holds the engine's alternatives. */
export function listen(lang, { onInterim, onStart } = {}) {
  let rec = null;
  let settled = false;
  const result = new Promise((resolve) => {
    const finish = (value) => {
      if (settled) return;
      settled = true;
      resolve(value);
    };
    if (!Engine) return finish({ texts: [], error: 'unsupported' });

    rec = new Engine();
    rec.lang = LOCALE[lang] || LOCALE.bn;
    rec.interimResults = true;
    rec.maxAlternatives = 5;
    rec.continuous = true; // people pause in the middle of a sentence, so wait for real silence
    const finals = [];
    let interim = '';
    let quiet = null;

    const guesses = () => {
      const width = Math.max(0, ...finals.map((f) => f.length));
      const list = [];
      for (let k = 0; k < width; k += 1) list.push(finals.map((f) => f[k] || f[0]).join(' ').trim());
      if (!list.length && interim) list.push(interim);
      return [...new Set(list)].filter(Boolean);
    };
    const done = () => {
      clearTimeout(quiet);
      const texts = guesses();
      finish({ texts, error: texts.length ? undefined : 'silence' });
      rec.abort();
    };

    rec.onstart = () => onStart && onStart();
    rec.onresult = (event) => {
      interim = '';
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const r = event.results[i];
        if (r.isFinal) finals.push(Array.from(r, (alt) => alt.transcript.trim()));
        else interim += r[0].transcript;
      }
      if (onInterim) onInterim(`${finals.map((f) => f[0]).join(' ')} ${interim}`.trim());
      clearTimeout(quiet);
      quiet = setTimeout(done, interim ? 2200 : 1100);
    };
    rec.onerror = (event) => {
      clearTimeout(quiet);
      const texts = guesses();
      if (texts.length) return finish({ texts });
      const silent = event.error === 'no-speech' || event.error === 'aborted';
      return finish({ texts: [], error: silent ? 'silence' : event.error });
    };
    rec.onend = done;
    try {
      rec.start();
    } catch (err) {
      finish({ texts: [], error: 'audio-capture' });
    }
  });
  return {
    result,
    stop() {
      if (rec && !settled) rec.abort();
    },
  };
}
