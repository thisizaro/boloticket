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
    rec.maxAlternatives = 4;
    rec.continuous = false;
    let lastInterim = '';

    rec.onstart = () => onStart && onStart();
    rec.onresult = (event) => {
      const last = event.results[event.results.length - 1];
      if (last.isFinal) {
        finish({ texts: Array.from(last, (alt) => alt.transcript.trim()).filter(Boolean) });
      } else {
        lastInterim = Array.from(event.results, (r) => r[0].transcript).join(' ').trim();
        if (onInterim) onInterim(lastInterim);
      }
    };
    rec.onerror = (event) => {
      const silent = event.error === 'no-speech' || event.error === 'aborted';
      finish({ texts: [], error: silent ? 'silence' : event.error });
    };
    rec.onend = () => finish({ texts: lastInterim ? [lastInterim] : [], error: lastInterim ? undefined : 'silence' });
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
