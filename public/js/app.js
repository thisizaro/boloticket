// Connects the dialog to the screen, the microphone and the reply clips.
import { ORIGINS, STATIONS } from './data.js';
import { TEXT } from './text.js';
import { Dialog } from './dialog.js';
import { listen, speechSupported, SPEECH_ERRORS } from './speech.js';
import { speak, stopVoice, captionFor, lastClips } from './voice.js';

const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const demo = params.has('demo');
const dialog = new Dialog(params.get('origin') || 'sealdah');
let micLang = params.get('lang') || 'bn';
let session = null;
let turn = 0;
let quietTurns = 0;
let shown = {};

function setSlot(name, value, empty) {
  const row = document.querySelector(`[data-slot="${name}"]`);
  const changed = shown[name] !== value;
  row.classList.toggle('set', value != null);
  row.classList.toggle('new', value != null && changed);
  row.querySelector('dd').textContent = value ?? empty;
  shown[name] = value;
}

function notice(message) {
  $('notice').hidden = !message;
  $('notice').textContent = message || '';
}

function render() {
  const v = dialog.view();
  const t = TEXT[v.lang];
  document.body.dataset.state = v.state;
  document.documentElement.lang = v.lang;
  $('prompt').textContent = TEXT[v.state === 'idle' ? micLang : v.lang].prompt;
  $('prompt-sub').textContent = TEXT[v.state === 'idle' ? micLang : v.lang].sub;
  $('talk-label').textContent = document.body.dataset.mic === 'on' ? TEXT[micLang].listening : TEXT[micLang].talk;
  const ui = v.state === 'idle' ? micLang : v.lang;
  for (const el of document.querySelectorAll('[data-t]')) el.textContent = TEXT[ui][el.dataset.t];
  document.body.dataset.unknown = dialog.lastSay?.includes('unknown_station') ? 'yes' : 'no';
  $('station-list').replaceChildren(...STATIONS.filter((x) => x.from[dialog.originId] != null).map((x) => {
    const li = document.createElement('li');
    li.textContent = x.names[ui];
    return li;
  }));
  for (const o of $('origin').options) o.textContent = ORIGINS.find((x) => x.id === o.value).names[ui];
  setSlot('dest', v.dest ? v.dest.names[v.lang] : null, '·····');
  setSlot('count', v.slots.count ? String(v.slots.count) : null, '··');
  setSlot('journey', v.slots.journey ? t[v.slots.journey] : null, '·····');
  setSlot('fare', v.fare ? `₹ ${v.fare.total}` : null, '₹ ··');
  $('pay').hidden = v.state !== 'paying';
  if (v.state === 'paying') {
    $('pay-total').textContent = `₹ ${v.fare.total}`;
    drawSamplePattern();
  }
  $('ticket').hidden = v.state !== 'printed';
  $('again').hidden = v.state !== 'printed';
  for (const b of document.querySelectorAll('.langs button')) b.setAttribute('aria-pressed', String(b.dataset.lang === micLang));
}

// A QR-like picture with a SAMPLE band across it, so nobody can scan it.
function drawSamplePattern() {
  const c = $('qr');
  const g = c.getContext('2d');
  const n = 21;
  const px = c.width / n;
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  g.fillStyle = '#fff';
  g.fillRect(0, 0, c.width, c.height);
  g.fillStyle = '#0B2A5B';
  for (let y = 0; y < n; y += 1) for (let x = 0; x < n; x += 1) if (rnd() > 0.52) g.fillRect(x * px, y * px, px, px);
  g.fillStyle = '#FFC629';
  g.fillRect(0, c.height / 2 - 24, c.width, 48);
  g.fillStyle = '#0B2A5B';
  g.font = '700 30px "Segoe UI", sans-serif';
  g.textAlign = 'center';
  g.fillText('SAMPLE', c.width / 2, c.height / 2 + 11);
}

function fillTicket() {
  const v = dialog.view();
  const t = TEXT[v.lang];
  const origin = ORIGINS.find((o) => o.id === dialog.originId);
  $('t-from').textContent = origin.names[v.lang];
  $('t-to').textContent = v.dest.names[v.lang];
  $('t-count').textContent = v.slots.count;
  $('t-journey').textContent = t[v.slots.journey];
  $('t-fare').textContent = `₹ ${v.fare.total}`;
  $('t-time').textContent = new Date().toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
  $('t-no').textContent = `BT-${Date.now().toString(36).slice(-6).toUpperCase()}`;
}

function setMic(on) {
  document.body.dataset.mic = on ? 'on' : 'off';
  $('talk-label').textContent = on ? TEXT[micLang].listening : TEXT[micLang].talk;
}

function stopListening() {
  if (session) session.stop();
  session = null;
  setMic(false);
}

/** Speaks the reply, then opens the microphone again if the dialog wants an answer. */
async function respond(reply) {
  if (!reply) return;
  const mine = ++turn;
  stopListening();
  render();
  $('reply').textContent = captionFor(reply.lang, reply.say);
  const finished = await speak(reply.lang, reply.say);
  if (finished && mine === turn && reply.listen && !demo) openMic();
}

async function openMic() {
  stopListening();
  const mine = ++turn;
  const mic = listen(micLang, {
    onStart: () => mine === turn && setMic(true),
    onInterim: (text) => {
      if (mine !== turn) return;
      $('heard').textContent = text;
      $('heard').classList.add('interim');
    },
  });
  session = mic;
  const { texts, error } = await mic.result;
  if (mine !== turn) return;
  setMic(false);
  $('heard').classList.remove('interim');
  // Silence is not a mistake: listen again before saying anything.
  if (error === 'silence' && quietTurns < 2) {
    quietTurns += 1;
    return openMic();
  }
  quietTurns = 0;
  if (error && error !== 'silence') {
    notice(SPEECH_ERRORS[error] || 'Speech recognition stopped. Please press the button again.');
    return;
  }
  take(texts);
}

function take(texts) {
  notice('');
  const list = Array.isArray(texts) ? texts : [texts];
  const reply = dialog.hear(list);
  if (list.length) {
    $('heard').textContent = dialog.heardText || list[0];
    $('heard').classList.remove('interim');
  }
  respond(reply);
}

$('talk').addEventListener('click', () => {
  notice('');
  // Pressing while the microphone is open closes it.
  if (document.body.dataset.mic === 'on') {
    turn += 1;
    return stopListening();
  }
  stopVoice();
  if (!speechSupported && !demo) return notice(SPEECH_ERRORS.unsupported);
  if (dialog.state === 'idle' || dialog.state === 'printed') {
    $('heard').textContent = ' ';
    dialog.lang = micLang;
    return respond(dialog.start());
  }
  if (!demo) openMic();
});

for (const b of document.querySelectorAll('.langs button')) {
  b.addEventListener('click', () => {
    // Choosing a language also starts the conversation in it, so nobody speaks Hindi to a Bengali ear.
    micLang = b.dataset.lang;
    turn += 1;
    quietTurns = 0;
    stopVoice();
    stopListening();
    notice('');
    dialog.reset();
    dialog.lang = micLang;
    $('heard').textContent = '\u00a0';
    if (!speechSupported && !demo) { render(); return notice(SPEECH_ERRORS.unsupported); }
    respond(dialog.start());
  });
}

$('pay-done').addEventListener('click', () => {
  const reply = dialog.paid();
  if (!reply) return;
  fillTicket();
  respond(reply);
});

$('again').addEventListener('click', () => {
  turn += 1;
  stopVoice();
  stopListening();
  dialog.reset();
  dialog.lang = micLang;
  $('heard').textContent = ' ';
  $('reply').textContent = '';
  render();
});

$('typed').addEventListener('submit', (event) => {
  event.preventDefault();
  const text = $('typed-text').value.trim();
  if (!text) return;
  $('typed-text').value = '';
  turn += 1;
  stopListening();
  take(text);
});

for (const o of ORIGINS) $('origin').add(new Option(o.names.en, o.id, false, o.id === dialog.originId));
$('origin').addEventListener('change', (event) => {
  turn += 1;
  stopVoice();
  stopListening();
  dialog.originId = event.target.value;
  dialog.reset();
  render();
});

if (!speechSupported) notice(SPEECH_ERRORS.unsupported);
setMic(false);
dialog.lang = micLang;
render();

if (demo) {
  window.BoloTicket = {
    say: (text) => take(text),
    state: () => ({ state: dialog.state, lang: dialog.lang }),
    lastClips,
  };
}
