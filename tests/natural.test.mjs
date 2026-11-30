// Everyday ways of asking, written the way people talk. Expected: destination, count, journey.
import { Dialog } from '../public/js/dialog.js';

const ORDERS = [
  // Bengali
  ['বারাসাতের একটা টিকিট দিন', 'barasat', 1, 'single'],
  ['দাদা বারাসাত যাব', 'barasat', 1, 'single'],
  ['আমাকে দুটো বারাসাতের টিকিট দেবেন', 'barasat', 2, 'single'],
  ['দমদম যাওয়া আসার টিকিট দুটো', 'dumdum', 2, 'return'],
  ['সোনারপুর আপ ডাউন একটা', 'sonarpur', 1, 'return'],
  ['তিনজন যাব নৈহাটি', 'naihati', 3, 'single'],
  ['আমি কল্যাণী যেতে চাই', 'kalyani', 1, 'single'],
  ['ব্যারাকপুর যাবো আসবো দুজন', 'barrackpore', 2, 'return'],
  ['একটা ক্যানিং', 'canning', 1, 'single'],
  ['বনগাঁ লোকালের দুখানা টিকিট', 'bangaon', 2, 'single'],
  ['যাদবপুরের জন্য চারটে রিটার্ন দাও', 'jadavpur', 4, 'return'],
  ['আমরা পাঁচজন ডায়মন্ড হারবার যাচ্ছি', 'diamondharbour', 5, 'single'],
  ['গড়িয়া যাওয়ার টিকিট লাগবে দুইটা', 'garia', 2, 'single'],
  ['ফেরার টিকিট সহ হাবড়া একটা', 'habra', 1, 'return'],
  ['আমার বউ আর আমি বারাসাত যাব', 'barasat', 1, 'single'],
  ['সোদপুর ২টা টিকিট', 'sodepur', 2, 'single'],
  ['এক টা বারাসাত', 'barasat', 1, 'single'],
  ['বারাসত দুটি যাওয়া-আসা', 'barasat', 2, 'return'],
  // Bengali recogniser hearing Hindi and English
  ['বারাসাত কা দো টিকট দে দো', 'barasat', 2, 'single'],
  ['মুঝে বারাসাত জানা হ্যায়', 'barasat', 1, 'single'],
  ['টু টিকেটস টু বারাসাত', 'barasat', 2, 'single'],
  // Hindi
  ['बारासात का एक टिकट देना', 'barasat', 1, 'single'],
  ['भैया बारासात जाना है', 'barasat', 1, 'single'],
  ['मुझे दो टिकट चाहिए बारासात के लिए', 'barasat', 2, 'single'],
  ['दमदम आने जाने का टिकट दो लोग', 'dumdum', 2, 'return'],
  ['बारासात के लिए तीन टिकट दे दो', 'barasat', 3, 'single'],
  ['सोनारपुर जाना और आना है', 'sonarpur', 1, 'return'],
  ['हम चार लोग नैहाटी जा रहे हैं', 'naihati', 4, 'single'],
  ['कल्याणी का टिकट दे दीजिए', 'kalyani', 1, 'single'],
  ['एक बैरकपुर', 'barrackpore', 1, 'single'],
  ['कैनिंग की दो टिकट वापसी वाली', 'canning', 2, 'return'],
  ['जादवपुर तक का पाँच टिकट बना दो', 'jadavpur', 5, 'single'],
  ['बनगांव लोकल का दो टिकट काट दो', 'bangaon', 2, 'single'],
  ['टिकट दो बारासात का', 'barasat', 1, 'single'],
  ['मैं और मेरी माँ दो जने बारासात', 'barasat', 2, 'single'],
  ['अप डाउन सोदपुर दो', 'sodepur', 2, 'return'],
  // Romanised
  ['barasat ka do ticket dena', 'barasat', 2, 'single'],
  ['ami barasat jabo duto ticket', 'barasat', 2, 'single'],
  ['dada ekta barasat din to', 'barasat', 1, 'single'],
  ['mujhe barasat jana hai', 'barasat', 1, 'single'],
  ['barasat jawa asha duto', 'barasat', 2, 'return'],
  // English
  ['I want to go to Barasat', 'barasat', 1, 'single'],
  ['can I get two tickets to Barasat please', 'barasat', 2, 'single'],
  ['a ticket for Dum Dum', 'dumdum', 1, 'single'],
  ['give me a return to Sonarpur for three people', 'sonarpur', 3, 'return'],
  ['two for Naihati and back', 'naihati', 2, 'return'],
  ['we are four people going to Kalyani', 'kalyani', 4, 'single'],
  ['round trip to Canning for two', 'canning', 2, 'return'],
  ['Barasat to and fro one person', 'barasat', 1, 'return'],
  ['I need to go to Barrackpore and come back', 'barrackpore', 1, 'return'],
  ['to Barasat two', 'barasat', 2, 'single'],
];

const YES = ['হ্যাঁ', 'হ্যাঁ কাটুন', 'ঠিক আছে', 'হ্যাঁ দিয়ে দিন', 'কেটে দাও', 'হুম', 'আচ্ছা', 'করে দিন', 'হ্যাঁ হ্যাঁ', 'দিন', 'ছাপান',
  'हाँ', 'हाँ जी', 'जी हाँ', 'ठीक है', 'निकाल दो', 'हाँ निकाल दीजिए', 'काट दो', 'बना दो', 'सही है', 'जी', 'कर दो', 'हां भाई',
  'yes', 'yes please', 'ok', 'okay print it', 'sure', 'go ahead', 'correct', 'haan ji', 'thik ache', 'yeah', 'that is right', 'yep'];
const NO = ['না', 'না না', 'না লাগবে না', 'ভুল', 'नहीं', 'नहीं चाहिए', 'ना', 'गलत है', 'no', 'nope', 'no thanks', 'not that', 'wrong', 'na', 'nahi'];
const FIX = [
  ['না তিনটে দিন', { count: 3 }], ['না রিটার্ন', { journey: 'return' }], ['না সোদপুর', { destId: 'sodepur' }], ['একটা নয় দুটো', { count: 2 }],
  ['नहीं तीन चाहिए', { count: 3 }], ['नहीं आना जाना', { journey: 'return' }], ['दो नहीं चार', { count: 4 }], ['नहीं सोदपुर', { destId: 'sodepur' }],
  ['no make it three', { count: 3 }], ['not two, four', { count: 4 }], ['actually return', { journey: 'return' }], ['no, Sodepur', { destId: 'sodepur' }], ['I said Dum Dum', { destId: 'dumdum' }],
];

let ok = 0;
const fails = [];
const check = (name, got, want) => {
  if (JSON.stringify(got) === JSON.stringify(want)) ok += 1;
  else fails.push(`${name}: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
};
for (const [text, destId, count, journey] of ORDERS) {
  const d = new Dialog('sealdah');
  d.start();
  d.hear(text);
  check(text, [d.state, d.slots.destId, d.slots.count, d.slots.journey], ['confirming', destId, count, journey]);
}
const ready = () => {
  const d = new Dialog('sealdah');
  d.start();
  d.fill({ destId: 'barasat', count: 1, journey: 'single' });
  return d;
};
for (const text of YES) {
  const d = ready();
  d.hear(text);
  check(`yes: ${text}`, d.state, 'paying');
}
for (const text of NO) {
  const d = ready();
  d.hear(text);
  check(`no: ${text}`, [d.state, d.slots.destId], ['listening', null]);
}
for (const [text, change] of FIX) {
  const d = ready();
  d.hear(text);
  check(`fix: ${text}`, [d.state, d.slots], ['confirming', { destId: 'barasat', count: 1, journey: 'single', ...change }]);
}
for (const f of fails) console.log('FAIL', f);
console.log(`${ok} of ${ok + fails.length} natural sentences understood`);
process.exit(fails.length ? 1 : 0);
