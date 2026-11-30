// The conversation: what to do and say after each sentence. No DOM, no audio, so it can be tested.
import { STATIONS, fareFor } from './data.js';
import { parse, soundsLikeYes, soundsLikeNo } from './nlu.js';

export const MAX_TICKETS = 6;
// More tickets than the machine sells at once: ask again, never quietly turn ten into one.
const MANY = /(^|\s)(seven|eight|nine|ten|eleven|twelve|saat|aath|das|dosh|সাত|সাতটা|আট|আটটা|নটা|দশ|দশটা|सात|आठ|नौ|दस)(\s|$)/;
function tooMany(text) {
  const t = String(text).toLowerCase()
    .replace(/[০-৯]/g, (c) => String(c.charCodeAt(0) - 0x09e6))
    .replace(/[०-९]/g, (c) => String(c.charCodeAt(0) - 0x0966))
    .replace(/[.,!?।]/g, ' ');
  return MANY.test(t) || (t.match(/\d+/g) || []).some((n) => Number(n) > MAX_TICKETS);
}
const stationById = (id) => STATIONS.find((s) => s.id === id) || null;

export class Dialog {
  constructor(originId = 'sealdah') {
    this.originId = originId;
    this.lang = 'bn';
    this.reset();
  }

  reset() {
    this.state = 'idle';
    this.slots = { destId: null, count: null, journey: null };
    this.misses = 0;
    this.asked = null;
    this.lastSay = [];
  }

  get fare() {
    const { destId, count, journey } = this.slots;
    return destId && count && journey ? fareFor(this.originId, destId, journey, count) : null;
  }

  start() {
    this.reset();
    this.state = 'listening';
    return this.out(['greet']);
  }

  out(say, listen = true) {
    this.lastSay = say;
    return { say, listen, state: this.state, lang: this.lang };
  }

  /** Reads the engine's alternatives in order and keeps the first that makes sense here. */
  understand(texts) {
    const ctx = { lang: this.lang, state: this.asked === 'count' ? 'ask_count' : this.state };
    const parsed = texts.map((text) => parse(text, ctx));
    const score = (p) => {
      if (p.intent === 'unknown') return 0;
      return 1 + Object.keys(p.slots || {}).length + (p.slots?.destId ? 1 : 0);
    };
    const best = parsed.reduce((a, p) => (score(p) > score(a) ? p : a), parsed[0]);
    if (this.state === 'confirming' && !best.slots?.destId && !best.slots?.journey) {
      if (texts.some(soundsLikeNo)) return { ...best, intent: 'no' };
      if (texts.some(soundsLikeYes)) return { ...best, intent: 'yes', slots: {} };
    }
    // The engine may get the station right in one guess and the number in another.
    if (best.intent === 'book') {
      const slots = { ...best.slots };
      for (const p of parsed) for (const k of ['destId', 'count', 'journey']) if (slots[k] == null && p.slots?.[k] != null) slots[k] = p.slots[k];
      return { ...best, slots };
    }
    return best;
  }

  hear(input) {
    const texts = (Array.isArray(input) ? input : [input]).filter(Boolean);
    if (!texts.length) return this.miss();
    if (this.state === 'idle' || this.state === 'printed') {
      this.reset();
      this.state = 'listening';
    }
    const heard = this.understand(texts);
    this.heardText = heard.text || texts[0];
    // Short answers such as "haan" or "no" keep the language the passenger started in.
    if (!['yes', 'no', 'cancel', 'unknown'].includes(heard.intent)) this.lang = heard.lang || this.lang;

    switch (heard.intent) {
      case 'cancel':
        this.reset();
        return this.out(['cancelled'], false);
      case 'help':
        return this.out(['help']);
      case 'platform':
        return this.platform(heard.slots?.destId || this.slots.destId);
      case 'yes':
        if (this.state === 'confirming') return this.toPayment();
        return this.fill(heard.slots || {});
      case 'no':
        return this.refuse();
      case 'book':
      case 'fare':
        return this.fill({ ...heard.slots, ...(heard.slots?.count == null && tooMany(texts[0]) ? { count: 99 } : {}) });
      default:
        return this.miss(true);
    }
  }

  platform(destId) {
    const station = stationById(destId);
    if (!station) return this.next(['ask_dest'], 'destId');
    if (!station.platform || station.from[this.originId] == null) return this.out(['not_served']);
    return this.out([`station_${station.id}`, 'platform_is', `platform_${station.platform}`]);
  }

  fill(slots) {
    const hasNews = ['destId', 'count', 'journey'].some((k) => slots[k] != null);
    if (!hasNews && this.state === 'confirming') return this.miss();
    // In the payment step a new sentence is a correction, so go back and confirm again.
    if (this.state === 'paying') this.state = 'confirming';
    if (slots.destId) {
      const station = stationById(slots.destId);
      if (!station || station.from[this.originId] == null) {
        this.slots.destId = null;
        this.state = 'listening';
        return this.next(['not_served', 'ask_dest'], 'destId');
      }
      this.slots.destId = slots.destId;
    }
    if (slots.journey) this.slots.journey = slots.journey;
    if (slots.count != null && (slots.count < 1 || slots.count > MAX_TICKETS)) {
      this.slots.count = null;
      return this.next(['not_valid', 'ask_count'], 'count');
    }
    if (slots.count) this.slots.count = slots.count;
    this.misses = 0;
    return this.advance();
  }

  advance() {
    // Asked for a station and still none recognised: say it is not in the list.
    if (!this.slots.destId) return this.next([this.asked === 'destId' ? 'unknown_station' : 'ask_dest'], 'destId');
    // Like a clerk: one single ticket unless told otherwise. It is read back, so it can be corrected.
    if (!this.slots.count) this.slots.count = 1;
    if (!this.slots.journey) this.slots.journey = 'single';
    if (!this.fare) return this.next(['not_served', 'ask_dest'], 'destId');
    this.state = 'confirming';
    this.asked = 'confirm';
    const { destId, count, journey } = this.slots;
    return this.out([`station_${destId}`, `tickets_${count}_${journey}`, `fare_${this.fare.total}`, 'shall_i_print']);
  }

  next(say, asked) {
    this.state = 'listening';
    this.asked = asked;
    return this.out(say);
  }

  refuse() {
    if (this.state === 'confirming' || this.state === 'paying') {
      // Ask again from the top: the passenger says what should change, nothing is charged.
      this.slots = { destId: null, count: null, journey: null };
      return this.next(['ask_dest'], 'destId');
    }
    return this.miss();
  }

  toPayment() {
    this.state = 'paying';
    this.asked = 'pay';
    return this.out(['pay'], false);
  }

  paid() {
    if (this.state !== 'paying' || !this.fare) return null;
    this.state = 'printed';
    return this.out(['thanks'], false);
  }

  miss(heardSomething = false) {
    this.misses += 1;
    if (this.misses >= 3) {
      this.reset();
      return this.out(['cancelled'], false);
    }
    // Words were heard, but no station in them: say that, instead of asking for the same sentence.
    if (heardSomething && !this.slots.destId && this.state === 'listening') return this.next(['unknown_station'], 'destId');
    const again = { destId: 'ask_dest', count: 'ask_count', journey: 'ask_journey', confirm: 'shall_i_print' }[this.asked];
    return this.out(['sorry_repeat', ...(again ? [again] : [])]);
  }

  view() {
    return { state: this.state, lang: this.lang, slots: { ...this.slots }, fare: this.fare, dest: stationById(this.slots.destId) };
  }
}
