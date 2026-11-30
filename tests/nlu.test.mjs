import assert from 'node:assert/strict';
import { parse } from '../public/js/nlu.js';
import { findStation, fareFor, STATIONS } from '../public/js/data.js';

let pass = 0;
const failures = [];
function t(name, fn) {
  try { fn(); pass++; } catch (e) { failures.push(`${name}: ${e.message.split('\n')[0]}`); }
}
// check(text, expected, ctx): expected is a partial {lang,intent,slots}; slots compared exactly.
function check(text, exp, ctx) {
  t(`"${text}"`, () => {
    const r = parse(text, ctx);
    if (exp.intent !== undefined) assert.equal(r.intent, exp.intent, `intent ${r.intent} (want ${exp.intent})`);
    if (exp.lang !== undefined) assert.equal(r.lang, exp.lang, `lang ${r.lang} (want ${exp.lang})`);
    if (exp.slots !== undefined) assert.deepEqual(r.slots, exp.slots, `slots ${JSON.stringify(r.slots)}`);
  });
}
const B = (slots, lang) => ({ intent: 'book', slots, lang });

// ---- English
check('Barasat, two return tickets', B({ destId: 'barasat', count: 2, journey: 'return' }, 'en'));
check('I want one single ticket to Dum Dum please', B({ destId: 'dumdum', count: 1, journey: 'single' }, 'en'));
check('three tickets to Kalyani', B({ destId: 'kalyani', count: 3 }, 'en'));
check('Naihati one way two tickets', B({ destId: 'naihati', count: 2, journey: 'single' }, 'en'));
check('I do', { intent: 'unknown' }, { lang: 'en', state: 'listening' });
check('I do want to go to Bandel', B({ destId: 'bandel' }, 'en'));
check('to return tickets for Garia', B({ destId: 'garia', count: 2, journey: 'return' }, 'en'));
check('six tickets Ranaghat round trip', B({ destId: 'ranaghat', count: 6, journey: 'return' }, 'en'));
check('yes please', { intent: 'yes', lang: 'en', slots: {} });
check('yeah okay', { intent: 'yes' });
check('no', { intent: 'no', slots: {} });
check('no, three tickets', B({ count: 3 }, 'en'));
check('no not Barasat, Habra', B({ destId: 'habra' }, 'en'));
check('which platform for Barasat', { intent: 'platform', slots: { destId: 'barasat' }, lang: 'en' });
check('how much is the fare to Canning', { intent: 'fare', slots: { destId: 'canning' } });
check('cancel', { intent: 'cancel' });
check('help', { intent: 'help' });
check('blah blah', { intent: 'unknown' });
check('', { intent: 'unknown' });
check('barasath two tickets', B({ destId: 'barasat', count: 2 }));
check('serampur 4 tickets', B({ destId: 'serampore', count: 4 }));

// ---- Bengali (Bengali script)
check('বারাসাত, দুটো রিটার্ন টিকিট', B({ destId: 'barasat', count: 2, journey: 'return' }, 'bn'));
check('বারাসাত যাব', B({ destId: 'barasat' }, 'bn'));
check('আমি তিনটে টিকিট চাই কল্যাণী', B({ destId: 'kalyani', count: 3 }, 'bn'));
check('হ্যাঁ', { intent: 'yes', lang: 'bn', slots: {} });
check('না', { intent: 'no', lang: 'bn', slots: {} });
check('না, তিনটে', B({ count: 3 }, 'bn'));
check('বারাসাতের ট্রেন কোন প্ল্যাটফর্মে', { intent: 'platform', slots: { destId: 'barasat' }, lang: 'bn' });
check('বাতিল', { intent: 'cancel' });
check('ব্যারাকপুর একটা সিঙ্গেল', B({ destId: 'barrackpore', count: 1, journey: 'single' }, 'bn'));
check('ডায়মন্ড হারবার চারটে যাওয়া আসা টিকিট', B({ destId: 'diamondharbour', count: 4, journey: 'return' }, 'bn'));
check('bengali ২টা টিকিট', B({ count: 2 }));
check('২টা রিটার্ন', B({ count: 2, journey: 'return' }));
check('বারাসাতের ভাড়া কত', { intent: 'fare', slots: { destId: 'barasat' } });
// Latin transliterated Bengali
check('Barasat duto return ticket', B({ destId: 'barasat', count: 2, journey: 'return' }, 'bn'), { lang: 'bn', state: 'listening' });
check('Barasat jabo, tinte ticket', B({ destId: 'barasat', count: 3 }, 'bn'));
check('hyan', { intent: 'yes', slots: {} });
check('jawa asha dui ta ticket', B({ count: 2, journey: 'return' }, 'bn'));
check('Madhyamgram jawa-asha', B({ destId: 'madhyamgram', journey: 'return' }));

// ---- Hindi (Devanagari)
check('बारासात, दो रिटर्न टिकट', B({ destId: 'barasat', count: 2, journey: 'return' }, 'hi'));
check('मुझे तीन टिकट चाहिए नैहाटी के लिए', B({ destId: 'naihati', count: 3 }, 'hi'));
check('हाँ', { intent: 'yes', lang: 'hi', slots: {} });
check('नहीं', { intent: 'no', lang: 'hi', slots: {} });
check('नहीं, चार टिकट', B({ count: 4 }, 'hi'));
check('बारासात किस प्लेटफॉर्म पर', { intent: 'platform', slots: { destId: 'barasat' } });
check('रद्द करो', { intent: 'cancel' });
check('हावड़ा से बंदेल के लिए वापसी', { intent: 'book' });
check('एक सिंगल टिकट कल्याणी', B({ destId: 'kalyani', count: 1, journey: 'single' }, 'hi'));
check('आना-जाना पाँच टिकट', B({ count: 5, journey: 'return' }));
check('बारासात का किराया कितना है', { intent: 'fare', slots: { destId: 'barasat' }, lang: 'hi' });
check('दो टिकट दो', B({ count: 2 }, 'hi'));
// Latin transliterated Hindi
check('Barasat do ticket chahiye', B({ destId: 'barasat', count: 2 }, 'hi'));
check('haan', { intent: 'yes', lang: 'hi' }, { lang: 'hi', state: 'confirming' });
check('nahi', { intent: 'no', lang: 'hi' }, { lang: 'hi', state: 'confirming' });
check('Barasat ka kitna', { intent: 'fare', slots: { destId: 'barasat' }, lang: 'hi' });
check('do return wapsi', B({ count: 2, journey: 'return' }));

// ---- cross-script: recogniser writes another language in the wrong script
check('দো টিকিট চাহিয়ে বারাসাত', B({ destId: 'barasat', count: 2 }, 'hi'), { lang: 'bn', state: 'listening' });
check('টু রিটার্ন টিকিট প্লিজ', B({ count: 2, journey: 'return' }, 'en'), { lang: 'bn', state: 'listening' });
check('ইয়েস', { intent: 'yes' });
check('हाँ बारासात', B({ destId: 'barasat' }));
check('बारासात जाबो', B({ destId: 'barasat' }));
check('थ्री टिकट बारासात', B({ destId: 'barasat', count: 3 }, 'en'));

// ---- context and single-word replies
check('two', B({ count: 2 }, 'en'), { lang: 'en', state: 'asking_count' });
check('do', B({ count: 2 }), { lang: 'hi', state: 'asking_count' });
check('3', B({ count: 3 }), { lang: 'en', state: 'asking_count' });
check('return', B({ journey: 'return' }), { lang: 'en', state: 'asking_journey' });
check('single', B({ journey: 'single' }), { lang: 'en', state: 'asking_journey' });
check('platform 5', { intent: 'platform' });
check('5 rupees', { intent: 'unknown' });

// ---- data.js
t('findStation fuzzy', () => assert.equal(findStation('barackpore')?.id, 'barrackpore'));
t('findStation none', () => assert.equal(findStation('hello there'), null));
t('findStation dev', () => assert.equal(findStation('उत्तरपाड़ा')?.id, 'uttarpara'));
t('findStation bn', () => assert.equal(findStation('সাঁতরাগাছি যাব')?.id, 'santragachi'));
t('station count', () => assert.ok(STATIONS.length >= 24));
t('fare howrah-only from sealdah null', () => assert.equal(fareFor('sealdah', 'bandel', 'single', 1), null));
t('fare sealdah ok', () => {
  const f = fareFor('sealdah', 'barasat', 'return', 2);
  assert.ok(f && f.total === f.each * 2 && f.total % 5 === 0);
});
t('fare all multiples of 5 and <= 300', () => {
  for (const s of STATIONS) for (const o of ['sealdah', 'howrah']) for (const j of ['single', 'return']) for (let n = 1; n <= 6; n++) {
    const f = fareFor(o, s.id, j, n);
    if (f) { assert.equal(f.total % 5, 0); assert.ok(f.total >= 5 && f.total <= 300, `${s.id} ${f.total}`); }
  }
});
t('every station served by exactly one origin', () => {
  for (const s of STATIONS) assert.equal([s.from.sealdah, s.from.howrah].filter((x) => x != null).length, 1, s.id);
});

console.log(`${pass} passed, ${failures.length} failed`);
for (const f of failures) console.log('  FAIL ' + f);
process.exit(failures.length ? 1 : 0);
