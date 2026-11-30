// Rule-based understanding for Bengali, Hindi and English kiosk speech.
// Words are matched in any script, because a bn-IN recogniser may write Hindi or
// English words in Bengali script and a hi-IN one writes everything in Devanagari.
import { findStation, normalizeText } from './data.js';

const set = (s) => new Set(s.split(/\s+/).filter(Boolean).map((w) => normalizeText(w)));

function renorm(re) { return new RegExp(normalizeText(re.source), re.flags); }

// ---- count words (1-6). "ambiguous" ones need a ticket/journey word next to them. ----
const COUNT_WORDS = {
  1: 'one ek ekta ekti ekkhana একটা একটি একটে এক একখানা एक एकटा वन ওয়ান',
  2: 'two দুখানা দুখানি দুইখানা দুইজন দুজনের duto dui duti dutho duita dujon dutu দুটো দুটি দুই দুটা দুইটা দু দুজন দো दो दुइ दू दुगना टू টু दोनों',
  3: 'three তিনখানা তিনজনের teen tin tinte tinta tinti tinjon তিন তিনটে তিনটা তিনটি তিনজন তীন तीन तिन थ्री থ্রি তিনো',
  4: 'four চারখানা চারজনের char chaar charte charta chari charjon চার চারটে চারটা চারটি চারজন चार फोर ফোর',
  5: 'five পাঁচখানা panch paanch pach pachta pachti panchjon পাঁচ পাঁচটা পাঁচটি পাঁচটে পাচ পাঁচজন পান্চ पाँच पांच पाच फाइव ফাইভ',
  6: 'six chhoy choy chhe che chhoyta chhota chhe chhoti ছয় ছয়টা ছটা ছটি ছয়টি ছ ছে छह छः छे छ: सिक्स সিক্স',
};
const COUNT_MAP = new Map();
for (const [n, words] of Object.entries(COUNT_WORDS)) {
  for (const w of set(words)) COUNT_MAP.set(w, Number(n));
}
// Tokens that only count as 2 when next to a ticket/journey word ("do tickets", "to return").
const AMBIGUOUS_TWO = set('do to too tu');

let TICKET_RE = /^(tickets?|tiket|tikit|tikot|tikkat|tickit|tkt|টিকিট|টিকেট|টিকিটের|টিকিটে|टिकट|टिकिट|टिकेट|टिकटें|टिकटे)/;
const isTicketWord = (t) => !!t && TICKET_RE.test(t);
const MONEY = set('rupees rupee rupaye rs taka tk টাকা रुपये रुपया रुपए ₹ rupiya');
const PEOPLE = set('लोग जने जन व्यक्ति লোগ জনে people persons log');
const GIVE_STEM = set('दे काट निकाल बना कर छाप দে কাট নিকাল বনা কর de kaat nikal bana kar');
const JOURNEY_WORDS = set('return single রিটার্ন रिटर्न');

// ---- journey ----
let RETURN_RE = new RegExp(
  [
    '\\breturn', '\\bround\\s?trip', '\\bro(u)?nd\\b', '\\bwa?pa?si\\b', '\\bva?pa?si\\b', '\\bwapas\\b', '\\bphirti\\b', '\\bferot\\b', '\\bferat\\b',
    '\\b(jawa|jaoa|jaua|jaowa|yawa)\\s*(asha|aasha|ashha)\\b', '\\b(asha|aasha)\\s*(jawa|jaoa|jaua|jaowa)\\b',
    '\\b(aana|ana|aane)\\s*(jaana|jana|jaane)\\b', '\\b(jaana|jana|jaane)\\s*(aana|ana|aane)\\b',
    '\\bto and fro\\b', '\\bboth ways?\\b', '\\bup\\s*down\\b',
    '\\band\\s*back\\b', '\\bcome\\s*back\\b', '\\bboth\\s*sides?\\b', 'আপ\\s*ডাউন', 'যাবো?\\s*আসবো?', 'ফেরার', 'ফিরে\s*আস', 'ফিরব', 'যাওয়া\\s*ফেরা', 'दोनों\\s*तरफ', 'अप\\s*डाउन', 'जाना\\s*(और|व)\\s*आना', 'जाने\\s*(और|व)?\\s*आने', 'आना\\s*(और|व)\\s*जाना', 'রিটার্ন', 'রিটার্ণ', 'ফেরত', 'ফিরতি', 'ওয়াপসি', 'ওয়াপস',
    'যাওয়া\\s*আসা', 'আসা\\s*যাওয়া', 'যেতে\\s*আসতে', 'যাওয়া\\s*আসার',
    'रिटर्न', 'रीटर्न', 'वापसी', 'वापिसी', 'वापस', 'आना\\s*जाना', 'आने\\s*जाने', 'जाना\\s*आना', 'आना\\s*जाना',
  ].join('|'),
  'u'
);
let SINGLE_RE = new RegExp(
  [
    '\\bsingle\\b', '\\bone\\s?way\\b', '\\bek\\s?tarfa\\b', '\\bektarfa\\b', '\\bek\\s?taraf\\b', '\\bshudhu\\s+(jawa|jaoa|jabo)\\b', '\\bsirf\\s+jana\\b',
    'সিঙ্গেল', 'সিংগেল', 'সিংগল', 'সিঙ্গল', 'একতরফা', 'একমুখী', 'শুধু\\s*যাওয়া', 'শুধু\\s*যাব',
    'सिंगल', 'सिंगिल', 'एकतरफा', 'एक\\s*तरफा', 'वन\\s*वे', 'ওয়ান\\s*ওয়ে', 'सिर्फ\\s*जाना',
  ].join('|'),
  'u'
);

// ---- intent word lists ----
const YES = set('yes yeah yep yup ya ok okay sure correct right confirm proceed haan han haa ha ji hanji jihaan theek thik sahi hya hyan hyaan hyaa ' +
  'হ্যাঁ হ্যা হাঁ হা হ্যান ঠিক ওকে ঠিকাছে হ্যাঁ। ইয়েস ইয়া ' +
  'हाँ हां हा जी ठीक सही ओके यस हान हाँजी');
const NO = set('no nope nah na nahi nahin nai noy nay wrong galat ' +
  'না নাহ নয় নেই ভুল নো নহি নাহি নহী নাহিঁ ' +
  'नहीं नही ना नो गलत नाह');
let CANCEL_RE = /\b(cancel|stop|quit|exit|abort|batil|rod|rad|chhoro|chhere\s*dao|thak|rehne\s*do|rahne\s*do|bandh\s*karo|leave\s*it|never\s*mind|nevermind)\b|বাতিল|ক্যানসেল|ক্যান্সেল|ক্যানসেল|থাক|ছেড়ে\s*দাও|ছাড়ো|ছেড়ে\s*দিন|বন্ধ\s*করো|रद्द|कैंसिल|कैन्सल|रहने\s*दो|बंद\s*करो|छोड़\s*दो|छोड़ो|छोडो|रोको|ক্যান্সল/u;
let HELP_RE = /\b(help|madad|sahayata|sahayta|sahaj?ya|kaise|ki\s*korbo|ki\s*kore|kya\s*karun|kya\s*karu)\b|হেল্প|সাহায্য|সাহায্|কী\s*করব|কি\s*করব|কীভাবে|কিভাবে|हेल्प|मदद|सहायता|कैसे|क्या\s*करूँ|क्या\s*करूं/u;
let PLATFORM_RE = /\bpl[ae]t\s?e?f[oa]r?m|\bpletform|প্ল.{0,3}টফ|প্লেটফ|প্ল্যাট|प्ल.{0,2}टफ|प्लेट\s?फ|प्लैट\s?फ|प्लेटफार्म|\bপ্লাটফ/u;
let FARE_RE = /\b(fares?|how\s*much|price|cost|kitna|kitne|kitni|kiraya|kirayah|bhara|bhada|kato|koto|daam|dam|rate)\b|ভাড়া|ভাড়াটা|কত\s*টাকা|কতো|কত|कितना|कितने|कितनी|किराया|किराए|दाम|कीमत|कित/u;

const BOOK_VERB = set('want need chai chahiye chaiye chahie chahiyye jabo jaunga jaaunga jaoonga jana jaana jayenge jayega jaaenge go going ' +
  'jete jachhi jachchi jaachhi buy book take dao dijiye dena den ' +
  'চাই যাব যাবো যেতে যাচ্ছি যাচ্ছি দাও দিন চাহিয়ে চাহিএ চাহিয়ে জানা যাউঙ্গা ' +
  'चाहिए चाहिये चाहिऐ जाना जाऊँगा जाऊंगा जाएंगे जाउंगा जाना दीजिए दीजिये देना ले लेना');

// Patterns are matched against normalised text (nukta and chandrabindu removed), so normalise them too.
for (const _re of ['TICKET', 'RETURN', 'SINGLE', 'CANCEL', 'HELP', 'PLATFORM', 'FARE']) void _re;
TICKET_RE = renorm(TICKET_RE); RETURN_RE = renorm(RETURN_RE); SINGLE_RE = renorm(SINGLE_RE);
CANCEL_RE = renorm(CANCEL_RE); HELP_RE = renorm(HELP_RE); PLATFORM_RE = renorm(PLATFORM_RE); FARE_RE = renorm(FARE_RE);

// ---- language word lists (neutral words like "return", "ticket" score nothing) ----
const LANG_WORDS = {
  bn: set('duto dui duti dutho dujon tinte tinta tinti tinjon charte charta chartha pachta pachti chhoyta jabo jabe jete jachhi jachchi chai dao din ' +
    'ekta ekti kon kothay koto kato lagbe taka tomar amar ami bolo jawa asha noy ni nai phirti ferot ' +
    'দুটো দুটি দুই দুটা দুইটা দুজন তিনটে তিনটা তিনটি তিনজন চারটে চারটা চারটি পাঁচটা পাঁচটি পাঁচটে ছটা ছটি ছয়টা ছয়টি একটা একটি একটে চাই যাব যাবো যেতে যাচ্ছি ' +
    'দাও দিন হ্যাঁ হ্যা ঠিক নয় আমি আমার কোন কোথায় কত কতো ভাড়া লাগবে টাকা জন্য ছেড়ে বাতিল থাক ভুল টা টে টি তিন চার ছয় ছটা ফেরত ফিরতি যাওয়া আসা নেই হ্যান hya hyan hyaan'),
  hi: set('chahiye chaiye chahie chahiyye jana jaana jaunga jaaunga jayenge jayega ke ka ki haan han haa nahi nahin mujhe hai kaun kitna kitne kitni kahan kahaan dena dijiye kripya ' +
    'wapsi vapsi wapasi vapasi liye lie mera meri main hum aap teen paanch panch chhe kiraya aana ' +
    'दो तीन पाँच पांच छह चाहिए चाहिये जाना जाऊँगा जाऊंगा जाएंगे के का की हाँ हां नहीं नही मुझे है कौन कितना कितने कितनी कहाँ दीजिए वापसी लिए मैं हम आप किराया आना जी ठीक सही ' +
    'দো চাহিয়ে চাহিএ চাহিয়ে জানা কে কা মুঝে হ্যায় কিতনা কিতনে নহি নাহি নহী তীন পান্চ হাঁ ওয়াপসি ' +
    'दुइ'),
  en: set('one two three four five six please yes yeah yep sure okay no nope not want need which what where is going go buy book tickets fare price how much for from the a an i me my to ' +
    'টু থ্রি ফোর ফাইভ সিক্স ওয়ান প্লিজ ইয়েস নো ওয়ান্ট ' +
    'टू थ्री फोर फाइव सिक्स वन प्लीज यस नो वांट'),
};
// "to", "no", "for", "the", "a", "an", "i" etc are too common across scripts to be a safe signal alone.
for (const w of ['to', 'no', 'a', 'an', 'i', 'me', 'my', 'is', 'go', 'the', 'one', 'for', 'from', 'what', 'much', 'how', 'fare', 'price', 'one']) LANG_WORDS.en.delete(w);
for (const w of ['for', 'from', 'what', 'much', 'how', 'fare', 'price']) LANG_WORDS.en.add(w);
LANG_WORDS.en.add('one');
// A few Latin short words are shared between Bengali and Hindi: keep them out of both.
for (const w of ['ke', 'ka', 'ki', 'hai', 'ha', 'han']) { if (!/[^\x00-\x7f]/.test(w)) { /* kept: handled below */ } }
// "ke" "ka" "ki": Hindi markers, but Bengali "কে" also exists; only Latin/Devanagari forms count for Hindi.
LANG_WORDS.hi.delete('কে'); LANG_WORDS.hi.delete('কা');
// Bengali words that only help when not also Hindi.
LANG_WORDS.bn.delete('ni');

function tokenize(text) {
  let t = normalizeText(text);
  // Bengali / Devanagari digits -> ASCII
  t = t.replace(/[০-৯]/g, (c) => String(c.charCodeAt(0) - 0x09e6));
  t = t.replace(/[०-९]/g, (c) => String(c.charCodeAt(0) - 0x0966));
  t = t.replace(/[-–—_/]+/g, ' ');
  // split digits from letters ("2টা" -> "2 টা")
  t = t.replace(/(\d)(\D)/g, '$1 $2').replace(/(\D)(\d)/g, '$1 $2');
  t = t.replace(/[.,!?;:"()\[\]{}।|]+/g, ' ').replace(/\s+/g, ' ').trim();
  return t;
}

function detectLang(tokens, raw, ctxLang) {
  const score = { bn: 0, hi: 0, en: 0 };
  for (const tok of tokens) {
    for (const l of ['bn', 'hi', 'en']) if (LANG_WORDS[l].has(tok)) score[l] += 1;
  }
  const hasBn = /[ঀ-৿]/.test(raw);
  const hasHi = /[ऀ-ॿ]/.test(raw);
  const top = Math.max(score.bn, score.hi, score.en);
  if (top > 0) {
    const leaders = ['bn', 'hi', 'en'].filter((l) => score[l] === top);
    if (leaders.length === 1) return leaders[0];
    // tie: script, then context
    if (hasHi && leaders.includes('hi')) return 'hi';
    if (hasBn && leaders.includes('bn')) return 'bn';
    if (leaders.includes(ctxLang)) return ctxLang;
    return leaders[0];
  }
  if (hasHi) return 'hi';
  if (hasBn) return 'bn';
  return ctxLang && ['bn', 'hi', 'en'].includes(ctxLang) ? ctxLang : 'bn';
}

function extractCount(tokens, state) {
  const cands = []; // {n, i, prio}
  for (let i = 0; i < tokens.length; i++) {
    const tok = tokens[i];
    const next = tokens[i + 1];
    const next2 = tokens[i + 2];
    const prev = tokens[i - 1];
    let n = null;
    if (/^[1-6]$/.test(tok)) {
      n = Number(tok);
      if (MONEY.has(next) || (prev && PLATFORM_RE.test(prev))) n = null; // "5 rupees", "platform 5"
    } else if (COUNT_MAP.has(tok)) {
      n = COUNT_MAP.get(tok);
      // Hindi/Bengali "do" can mean "give": "ticket do" -> not a count
      if ((tok === 'দো' || tok === 'दो') && isTicketWord(prev) && !isTicketWord(next) && !PEOPLE.has(next)) n = null;
      // "काट दो", "दे दो", "बना दो": the verb, not the number
      if ((tok === 'দো' || tok === 'दो') && GIVE_STEM.has(prev)) n = null;
      if (MONEY.has(next)) n = null;
      // "ছ" / "ছে" / "che" "chhe" are short: need a ticket word around to count
      if (['ছ', 'ছে', 'che', 'chhe', 'छे', 'দু'].includes(tok) && !(isTicketWord(next) || isTicketWord(next2))) n = null;
    } else if (AMBIGUOUS_TWO.has(tok)) {
      const nextOk = isTicketWord(next) || JOURNEY_WORDS.has(next) || (next && RETURN_RE.test(next)) ||
        (next === 'chahiye' || next === 'chaiye' || next === 'chahie') || (isTicketWord(next2) && JOURNEY_WORDS.has(next));
      const only = tokens.length === 1;
      if (nextOk || (only && /count|number|how/.test(state || '')) ) {
        if (tok === 'do' && isTicketWord(prev) && !isTicketWord(next)) n = null; // "ticket do"
        else n = 2;
      }
    }
    if (n) {
      let prio = 0;
      if (isTicketWord(next) || ((JOURNEY_WORDS.has(next) || (next && RETURN_RE.test(next))) && isTicketWord(next2))) prio = 1;
      cands.push({ n, i, prio });
    }
  }
  if (!cands.length) return null;
  const pri = cands.filter((c) => c.prio);
  const pool = pri.length ? pri : cands;
  return pool[pool.length - 1].n;
}

/**
 * Parse one utterance.
 * @returns {{lang:'bn'|'hi'|'en', intent:string, slots:{destId?:string,count?:number,journey?:'single'|'return'}, text:string}}
 */
export function parse(text, ctx = { lang: 'bn', state: 'listening' }) {
  const raw = String(text ?? '');
  const ctxLang = ctx && ctx.lang;
  const state = (ctx && ctx.state) || '';
  const norm = tokenize(raw);
  const tokens = norm ? norm.split(' ') : [];
  const lang = detectLang(tokens, norm, ctxLang);
  const out = (intent, slots = {}) => ({ lang, intent, slots, text: raw });

  if (!tokens.length) return out('unknown');

  // Journey is read from the full text, then removed so "one way" is not read as a count of one.
  let journey;
  let working = norm;
  if (SINGLE_RE.test(working)) { journey = 'single'; working = working.replace(SINGLE_RE, ' '); }
  if (RETURN_RE.test(norm)) { journey = 'return'; }
  // Re-tokenise the remainder for counting (remove journey phrases but keep return-ish tokens harmlessly).
  const countTokens = working.replace(/\s+/g, ' ').trim().split(' ').filter(Boolean);

  // A later mention wins, so "no not Barasat, Habra" resolves to Habra.
  let station = null;
  for (const seg of raw.split(/[,;।]+/)) station = findStation(seg) || station;
  station = station || findStation(raw);
  const hasTicket = tokens.some(isTicketWord);

  if (CANCEL_RE.test(norm)) return out('cancel');
  if (HELP_RE.test(norm) && !station) return out('help');
  if (PLATFORM_RE.test(norm)) {
    const slots = {};
    if (station) slots.destId = station.id;
    return out('platform', slots);
  }

  const count = extractCount(countTokens, state);

  if (FARE_RE.test(norm) && count == null && !hasTicket) {
    const slots = {};
    if (station) slots.destId = station.id;
    if (journey) slots.journey = journey;
    return out('fare', slots);
  }

  const slots = {};
  if (station) slots.destId = station.id;
  if (count != null) slots.count = count;
  if (journey) slots.journey = journey;
  if (Object.keys(slots).length) return out('book', slots);
  if (hasTicket) return out('book', slots);

  let firstYes = -1;
  let firstNo = -1;
  tokens.forEach((t, i) => {
    if (firstYes < 0 && YES.has(t)) firstYes = i;
    if (firstNo < 0 && NO.has(t)) firstNo = i;
  });
  if (firstNo >= 0 && (firstYes < 0 || firstNo < firstYes)) return out('no');
  if (firstYes >= 0) return out('yes');
  if (tokens.some((t) => BOOK_VERB.has(t))) return out('book', slots);
  return out('unknown');
}

// ---- "yes" without the word yes: "কেটে দাও", "निकाल दो", "go ahead". Only used while confirming. ----
const AFFIRM = [
  /(কেটে|করে|দিয়ে|ছেপে|ছাপিয়ে|বের করে)\s*(দাও|দিন|দেন|দে)/, /^(দিন|দাও|দেন|ছাপান|ছাপাও|কাটুন|কাটো|কাটেন|হুম|হুঁ|আচ্ছা|একদম)( |$)/,
  /(काट|निकाल|बना|छाप|कर|दे)\s*(दो|दीजिए|दीजिये|दें|दे)/, /^(हम्म|अच्छा|बिल्कुल|दीजिए|दे दो)( |$)/,
  /\b(go ahead|print it|do it|fine|perfect|alright|all right|kete dao|kore dao|diye din|nikal do|kaat do|bana do|kar do|accha|achha|hmm)\b/,
];
const NEGATIVE = /(^|\s)(না|নয়|নাহ|ভুল|नहीं|नही|ना|मत|गलत|no|not|don'?t|nahi|nahin|na|wrong)(\s|$)/;

export function soundsLikeYes(text) {
  const t = String(text).normalize('NFC').toLowerCase().replace(/[.,!?।]/g, ' ').replace(/\s+/g, ' ').trim();
  return !NEGATIVE.test(t) && AFFIRM.some((re) => re.test(t) || re.test(t.normalize('NFD')));
}

/** A bare refusal such as "not that". */
export function soundsLikeNo(text) {
  return /\b(not (that|this|right)|dont|don't)\b/.test(String(text).toLowerCase());
}
