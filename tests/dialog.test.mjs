import assert from 'node:assert/strict';
import { Dialog } from '../public/js/dialog.js';
import { CLIP_TEXT } from '../public/js/clips.js';
import { STATIONS, ORIGINS, findStation } from '../public/js/data.js';

let passed = 0;
function test(name, fn) {
  fn();
  passed += 1;
  console.log('ok  ', name);
}
const start = (origin) => {
  const d = new Dialog(origin);
  d.start();
  return d;
};

const sentences = { en: ['Barasat two return tickets', 'yes'], bn: ['বারাসাত দুটো রিটার্ন টিকিট', 'হ্যাঁ'], hi: ['बारासात के दो रिटर्न टिकट', 'हाँ'] };
for (const [lang, [order, yes]] of Object.entries(sentences)) {
  test(`one sentence purchase in ${lang}`, () => {
    const d = start();
    const reply = d.hear(order);
    assert.equal(d.state, 'confirming');
    assert.equal(d.lang, lang);
    assert.deepEqual(d.slots, { destId: 'barasat', count: 2, journey: 'return' });
    assert.ok(reply.say.includes('shall_i_print'));
    d.hear(yes);
    assert.equal(d.state, 'paying');
    d.paid();
    assert.equal(d.state, 'printed');
  });
}

test('assumes one single ticket and reads it back', () => {
  const d = start();
  const reply = d.hear('Barasat');
  assert.equal(d.state, 'confirming');
  assert.ok(reply.say.includes('tickets_1_single'));
  d.hear('two return');
  assert.deepEqual(d.slots, { destId: 'barasat', count: 2, journey: 'return' });
});

test('asks for the station when it is missing', () => {
  const d = start();
  assert.deepEqual(d.hear('two tickets').say, ['ask_dest']);
});

test('correction keeps the rest', () => {
  const d = start();
  d.hear('Barasat two return tickets');
  d.hear('no, three tickets');
  assert.equal(d.state, 'confirming');
  assert.deepEqual(d.slots, { destId: 'barasat', count: 3, journey: 'return' });
});

test('bare no never pays', () => {
  const d = start();
  d.hear('Barasat two return tickets');
  d.hear('no');
  assert.notEqual(d.state, 'paying');
  assert.equal(d.slots.destId, null);
});

test('yes before confirmation never pays', () => {
  const d = start();
  d.hear('yes');
  assert.notEqual(d.state, 'paying');
});

test('cannot print without payment', () => {
  const d = start();
  d.hear('Barasat two return tickets');
  assert.equal(d.paid(), null);
});

test('a correction during payment goes back to confirming', () => {
  const d = start();
  d.hear('Barasat two return tickets');
  d.hear('yes');
  d.hear('three tickets');
  assert.equal(d.state, 'confirming');
  assert.equal(d.slots.count, 3);
});

test('platform question keeps the order', () => {
  const d = start();
  d.hear('Barasat two return tickets');
  const reply = d.hear('which platform for Barasat');
  assert.ok(reply.say.includes('platform_is'));
  assert.equal(d.slots.count, 2);
});

test('later alternatives can win', () => {
  const d = start();
  d.hear(['bar is at two', 'Barasat two return tickets']);
  assert.equal(d.slots.destId, 'barasat');
});

test('a short answer keeps the language', () => {
  const d = start();
  d.hear('Barasat two return tickets');
  d.hear('haan');
  assert.equal(d.state, 'paying');
  assert.equal(d.lang, 'en');
});

test('more than six tickets is never accepted', () => {
  const d = start();
  assert.deepEqual(d.hear('Barasat 10 return tickets').say, ['not_valid', 'ask_count']);
  assert.equal(d.slots.count, null);
  assert.equal(d.state, 'listening');
});

test('a station outside the list is named as unknown', () => {
  const d = start();
  assert.deepEqual(d.hear('Delhi two tickets').say, ['ask_dest']);
  assert.deepEqual(d.hear('Delhi two tickets').say, ['unknown_station']);
});

test('every station is found by its own name in all three scripts', () => {
  for (const s of STATIONS) for (const n of Object.values(s.names)) assert.equal(findStation(n)?.id, s.id, n);
});

test('three misses end the session', () => {
  const d = start();
  d.hear('');
  d.hear('');
  assert.deepEqual(d.hear('').say, ['cancelled']);
  assert.equal(d.state, 'idle');
});

test('every possible reply has a clip in every language', () => {
  const missing = new Set();
  for (const origin of ORIGINS) {
    for (const s of STATIONS.filter((x) => x.from[origin.id] != null)) {
      for (const journey of ['single', 'return']) {
        for (let n = 1; n <= 6; n += 1) {
          const d = start(origin.id);
          const reply = d.fill({ destId: s.id, count: n, journey });
          for (const lang of ['bn', 'hi', 'en']) for (const k of reply.say) if (!CLIP_TEXT[lang][k]) missing.add(`${lang}/${k}`);
        }
      }
      const p = start(origin.id).platform(s.id);
      for (const lang of ['bn', 'hi', 'en']) for (const k of p.say) if (!CLIP_TEXT[lang][k]) missing.add(`${lang}/${k}`);
    }
  }
  for (const lang of ['bn', 'hi', 'en']) for (const k of ['greet', 'ask_dest', 'ask_count', 'ask_journey', 'pay', 'thanks', 'not_valid', 'sorry_repeat', 'cancelled', 'not_served', 'help']) if (!CLIP_TEXT[lang][k]) missing.add(`${lang}/${k}`);
  assert.deepEqual([...missing], []);
});

console.log(`${passed} dialog tests passed`);
