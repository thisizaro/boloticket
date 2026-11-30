// Stations, origins and fares for the BoloTicket prototype.
// All data here is SAMPLE data: distances are rounded, platforms are made up,
// and fares are indicative only (not the official Indian Railways fare table).

/** Lowercase, NFC, and drop marks that speech recognisers write inconsistently. */
export function normalizeText(s) {
  return String(s ?? '')
    .normalize('NFC')
    .toLowerCase()
    .replace(/[​-‍­﻿]/g, '') // zero-width chars, soft hyphen
    .replace(/[़়ँঁ]/g, '') // nukta, chandrabindu (Devanagari, Bengali)
    .replace(/['’`´]/g, '');
}

export const ORIGINS = [
  { id: 'sealdah', names: { en: 'Sealdah', bn: 'শিয়ালদহ', hi: 'सियालदह' } },
  { id: 'howrah', names: { en: 'Howrah', bn: 'হাওড়া', hi: 'हावड़ा' } },
];

const S = (id, en, bn, hi, aliases, line, sealdah, howrah, platform) => ({
  id,
  names: { en, bn, hi },
  aliases,
  line,
  from: { sealdah, howrah },
  platform,
});

export const STATIONS = [
  S('barasat', 'Barasat', 'বারাসাত', 'बारासात',
    ['barasat', 'barasaat', 'barasath', 'barasaath', 'barashat', 'barasot', 'barrasat', 'barasad', 'borasat',
     'বারাসাত', 'বারাসত', 'ব্যারাসাত', 'বরাসত', 'बारासात', 'बरासात', 'बारासत', 'बारासाथ'],
    'sealdah-north', 25, null, '5'),
  S('dumdum', 'Dum Dum', 'দমদম', 'दमदम',
    ['dum dum', 'dumdum', 'dam dam', 'damdam', 'dumdam', 'dum-dum',
     'দমদম', 'ডমডম', 'ডামডাম', 'দম দম', 'दमदम', 'डमडम', 'दम दम', 'डम डम', 'डमडमा'],
    'sealdah-main', 8, null, '3'),
  S('barrackpore', 'Barrackpore', 'ব্যারাকপুর', 'बैरकपुर',
    ['barrackpore', 'barrackpur', 'barakpur', 'barakpore', 'barrakpore', 'barakpor', 'barackpore', 'barrackpure',
     'ব্যারাকপুর', 'বারাকপুর', 'ব্যারাকপুরে', 'बैरकपुर', 'बारकपुर', 'बैरकपोर', 'बराकपुर'],
    'sealdah-main', 23, null, '2'),
  S('naihati', 'Naihati', 'নৈহাটি', 'नैहाटी',
    ['naihati', 'naihatti', 'nayhati', 'naihaati', 'nehati', 'naihathi', 'nyhati',
     'নৈহাটি', 'নইহাটি', 'নৈহাটী', 'নৈহাটিতে', 'नैहाटी', 'नैहाटि', 'नइहाटी', 'नेहाटी'],
    'sealdah-main', 37, null, '4'),
  S('kalyani', 'Kalyani', 'কল্যাণী', 'कल्याणी',
    ['kalyani', 'kalyaani', 'kalyanee', 'kalyni', 'kalani', 'kolyani',
     'কল্যাণী', 'কল্যানী', 'কল্যাণি', 'कल्याणी', 'कल्यानी', 'कल्याणि', 'कल्याणि'],
    'sealdah-main', 49, null, '6'),
  S('ranaghat', 'Ranaghat', 'রানাঘাট', 'रानाघाट',
    ['ranaghat', 'ranaghaat', 'ranagat', 'ranaghath', 'ranagaat', 'ranaghad', 'ronaghat',
     'রানাঘাট', 'রাণাঘাট', 'রানাঘাটে', 'रानाघाट', 'राणाघाट', 'रनाघाट', 'राणाघाटा'],
    'sealdah-main', 74, null, '7'),
  S('bangaon', 'Bangaon', 'বনগাঁ', 'बनगांव',
    ['bangaon', 'bongaon', 'bongao', 'bangaw', 'bangao', 'bangaonn', 'bonogaon', 'bangaun', 'bongaw',
     'বনগাঁ', 'বনগাঁও', 'বনগাও', 'বনগাঁয়', 'বঙ্গাঁও', 'बनगांव', 'बंगाँव', 'बनगाँव', 'बनगाव', 'बंगांव', 'बोनगांव'],
    'sealdah-north', 62, null, '8'),
  S('madhyamgram', 'Madhyamgram', 'মধ্যমগ্রাম', 'मध्यमग्राम',
    ['madhyamgram', 'madhyamgram', 'madhomgram', 'modhyomgram', 'madhyamgraam', 'madhyam gram', 'modhyam gram',
     'মধ্যমগ্রাম', 'মধ্যম গ্রাম', 'মধ্যমগ্রামে', 'मध्यमग्राम', 'मध्यम ग्राम', 'मध्यमग्राम', 'मद्यमग्राम'],
    'sealdah-north', 19, null, '5'),
  S('habra', 'Habra', 'হাবড়া', 'हाबरा',
    ['habra', 'habda', 'hobra', 'habara', 'havra', 'habraa',
     'হাবড়া', 'হাবরা', 'হাবড়ায়', 'हाबरा', 'हाबड़ा', 'हबरा', 'हाबडा'],
    'sealdah-north', 38, null, '6'),
  S('ballygunge', 'Ballygunge', 'বালিগঞ্জ', 'बालीगंज',
    ['ballygunge', 'ballygunj', 'balygunge', 'baliganj', 'baligunj', 'bally gunge', 'baliganje', 'baligunge',
     'বালিগঞ্জ', 'বালীগঞ্জ', 'বেলিগঞ্জ', 'बालीगंज', 'बालिगंज', 'बैलीगंज', 'बालीगंजे'],
    'sealdah-south', 5, null, '1'),
  S('jadavpur', 'Jadavpur', 'যাদবপুর', 'जादवपुर',
    ['jadavpur', 'jadavpore', 'jadabpur', 'jadobpur', 'jadavpuur', 'jadhavpur', 'yadavpur',
     'যাদবপুর', 'যাদবপুরে', 'জাদবপুর', 'जादवपुर', 'जादवपूर', 'यादवपुर', 'जाधवपुर'],
    'sealdah-south', 10, null, '2'),
  S('garia', 'Garia', 'গড়িয়া', 'गड़िया',
    ['garia', 'gariya', 'goria', 'gariaa', 'gharia',
     'গড়িয়া', 'গরিয়া', 'গড়িয়ায়', 'गड़िया', 'गरिया', 'गडिया', 'गड़ीया'],
    'sealdah-south', 14, null, '3'),
  S('sonarpur', 'Sonarpur', 'সোনারপুর', 'सोनारपुर',
    ['sonarpur', 'sonarpore', 'sonarpurr', 'sonapur', 'sonarpoor', 'sonarpuur',
     'সোনারপুর', 'সোনারপুরে', 'सोनारपुर', 'सोनापुर', 'सोनारपूर'],
    'sealdah-south', 18, null, '4'),
  S('baruipur', 'Baruipur', 'বারুইপুর', 'बारुईपुर',
    ['baruipur', 'baruipore', 'baruiphur', 'baruipuri', 'baruipoor', 'barui pur', 'baroipur',
     'বারুইপুর', 'বারুইপুরে', 'বারুইপুর', 'बारुईपुर', 'बारुइपुर', 'बारूईपुर', 'बारुईपूर'],
    'sealdah-south', 29, null, '5'),
  S('diamondharbour', 'Diamond Harbour', 'ডায়মন্ড হারবার', 'डायमंड हार्बर',
    ['diamond harbour', 'diamond harbor', 'diamondharbour', 'diamond arbor', 'dimond harbour', 'diamond harbar',
     'daimond harbour', 'diamond habour',
     'ডায়মন্ড হারবার', 'ডায়মন্ডহারবার', 'ডায়মণ্ড হারবার', 'ডায়মন্ড হারবারে', 'डायमंड हार्बर', 'डायमंडहार्बर', 'डायमंड हारबर', 'डायमण्ड हार्बर'],
    'sealdah-south', 51, null, '6'),
  S('canning', 'Canning', 'ক্যানিং', 'कैनिंग',
    ['canning', 'caning', 'kenning', 'kaning', 'cunning', 'canneng',
     'ক্যানিং', 'ক্যানিংয়ে', 'ক্যানিঙ', 'केनिंग', 'कैनिंग', 'कैनिग', 'कैनिन्ग'],
    'sealdah-south', 45, null, '7'),
  S('bandel', 'Bandel', 'ব্যান্ডেল', 'बैंडेल',
    ['bandel', 'bandell', 'bendel', 'bandal', 'bandle', 'bandael',
     'ব্যান্ডেল', 'ব্যাণ্ডেল', 'বান্ডেল', 'ব্যান্ডেলে', 'बैंडेल', 'बांडेल', 'बैन्डेल', 'बैंडल'],
    'howrah-main', null, 39, '4'),
  S('serampore', 'Serampore', 'শ্রীরামপুর', 'श्रीरामपुर',
    ['serampore', 'serampur', 'sreerampur', 'shrirampur', 'srirampur', 'serampor', 'seram pore', 'shreerampur', 'sriampur',
     'শ্রীরামপুর', 'শ্রীরামপুরে', 'শ্রীরামপূর', 'শ্রিরামপুর', 'श्रीरामपुर', 'सेरामपुर', 'श्रीरामपूर', 'सेरामपोर'],
    'howrah-main', null, 15, '3'),
  S('chandannagar', 'Chandannagar', 'চন্দননগর', 'चंदननगर',
    ['chandannagar', 'chandannagore', 'chandernagore', 'chandan nagar', 'chandan nagore', 'chandanagar', 'chandannagor', 'chandernagar',
     'চন্দননগর', 'চন্দন নগর', 'চন্দননগরে', 'চন্দননগড়', 'चंदननगर', 'चन्दननगर', 'चंदन नगर', 'चंदननगरे'],
    'howrah-main', null, 32, '2'),
  S('uttarpara', 'Uttarpara', 'উত্তরপাড়া', 'उत्तरपाड़ा',
    ['uttarpara', 'utarpara', 'uttarpada', 'uttorpara', 'uttarparah', 'uttar para', 'uttarpaara',
     'উত্তরপাড়া', 'উত্তর পাড়া', 'উত্তরপাড়ায়', 'উত্তরপারা', 'उत्तरपाड़ा', 'उत्तरपारा', 'उत्तर पाड़ा', 'उतरपाडा'],
    'howrah-main', null, 12, '1'),
  S('rishra', 'Rishra', 'রিষড়া', 'रिशड़ा',
    ['rishra', 'rishda', 'risra', 'rishara', 'rishraa', 'reeshra',
     'রিষড়া', 'ঋষড়া', 'রিষরা', 'রিষড়ায়', 'रिशड़ा', 'रिषड़ा', 'रिशरा', 'ऋषड़ा', 'रिसरा'],
    'howrah-main', null, 18, '3'),
  S('dankuni', 'Dankuni', 'ডানকুনি', 'डानकुनी',
    ['dankuni', 'dhankuni', 'dankuny', 'dankunee', 'dunkuni', 'dankunni',
     'ডানকুনি', 'ডানকুনী', 'ডানকুনিতে', 'ধানকুনি', 'डानकुनी', 'डानकुनि', 'डंकुनी', 'धानकुनी'],
    'howrah-chord', null, 25, '8'),
  S('uluberia', 'Uluberia', 'উলুবেড়িয়া', 'उलुबेड़िया',
    ['uluberia', 'ulubaria', 'uluberiya', 'ulluberia', 'uluberea', 'ulubera', 'uluberiaa',
     'উলুবেড়িয়া', 'উলুবেরিয়া', 'উলুবেড়িয়ায়', 'উলুবেড়ে', 'उलुबेड़िया', 'उलूबेरिया', 'उलुबेरिया', 'उलुबेडिया'],
    'howrah-kharagpur', null, 33, '9'),
  S('santragachi', 'Santragachi', 'সাঁতরাগাছি', 'सांतरागाछी',
    ['santragachi', 'santragaachi', 'shantragachi', 'santragachhi', 'santragaci', 'santra gachi', 'shantragaachi', 'santaragachi',
     'সাঁতরাগাছি', 'সাতরাগাছি', 'সান্তরাগাছি', 'সাঁতরাগাছী', 'साँतरागाछी', 'सांतरागाछी', 'सांतरागाची', 'संतरागाछी', 'सतरागाछी'],
    'howrah-kharagpur', null, 8, '10'),
];

// Pre-normalise aliases once, de-duplicated, for matching.
const ALIAS_INDEX = [];
for (const st of STATIONS) {
  const seen = new Set();
  for (const a of [...st.aliases, st.names.en, st.names.bn, st.names.hi]) {
    const n = normalizeText(a).trim();
    if (n.length >= 3 && !seen.has(n)) {
      seen.add(n);
      ALIAS_INDEX.push({ st, alias: n, latin: /^[a-z\s-]+$/.test(n) });
    }
  }
}

const NOT_STATION_WORDS = new Set([
  'ticket', 'tickets', 'return', 'single', 'platform', 'please', 'which', 'where', 'three', 'going',
  'price', 'there', 'would', 'train', 'trains', 'about', 'right', 'again', 'first', 'sorry', 'thank', 'thanks',
  'another', 'cancel', 'wrong', 'right', 'karna', 'chahiye', 'chaiye', 'kitna', 'bhara', 'jabo', 'jana', 'jaana',
]);

function editDistance(a, b, max) {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let prev = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const cur = [i];
    let rowMin = i;
    for (let j = 1; j <= b.length; j++) {
      const c = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      cur.push(c);
      if (c < rowMin) rowMin = c;
    }
    if (rowMin > max) return max + 1;
    prev = cur;
  }
  return prev[b.length];
}

/** Find a station in free text (any script). Longest alias wins; small misspellings tolerated. */
export function findStation(text) {
  const t = normalizeText(text).replace(/\s+/g, ' ');
  if (!t.trim()) return null;

  let best = null;
  for (const { st, alias, latin } of ALIAS_INDEX) {
    let from = 0;
    let idx;
    while ((idx = t.indexOf(alias, from)) !== -1) {
      from = idx + 1;
      // Latin aliases must not start in the middle of another Latin word.
      if (latin && idx > 0 && /[a-z]/.test(t[idx - 1])) continue;
      if (!best || alias.length > best.len) best = { st, len: alias.length };
      break;
    }
  }
  if (best) return best.st;

  // Fuzzy: Latin tokens (and adjacent pairs joined) of 5+ letters, same first letter.
  const tokens = t.split(/[^a-z]+/).filter(Boolean);
  const cands = [...tokens];
  for (let i = 0; i + 1 < tokens.length; i++) cands.push(tokens[i] + tokens[i + 1]);
  let fuzzy = null;
  for (const tok of cands) {
    if (tok.length < 5 || NOT_STATION_WORDS.has(tok)) continue;
    const max = tok.length >= 8 ? 2 : 1;
    for (const { st, alias, latin } of ALIAS_INDEX) {
      if (!latin) continue;
      const a = alias.replace(/[\s-]/g, '');
      if (a.length < 5 || a[0] !== tok[0]) continue;
      const d = editDistance(tok, a, max);
      if (d <= max && (!fuzzy || d < fuzzy.d || (d === fuzzy.d && a.length > fuzzy.len))) {
        fuzzy = { st, d, len: a.length };
      }
    }
  }
  return fuzzy ? fuzzy.st : null;
}

// Indicative second-class ordinary suburban slabs by distance (km). Not official fares.
const SLABS = [
  [10, 5], [20, 10], [30, 10], [40, 15], [50, 15], [60, 20], [70, 20], [80, 25], [Infinity, 30],
];

/**
 * Fare for `count` tickets. journey: 'single' | 'return' (return = 2x single).
 * Returns { each, total } in rupees (always multiples of 5), or null when the
 * station is not served from that origin.
 */
export function fareFor(originId, destId, journey, count) {
  const st = STATIONS.find((s) => s.id === destId);
  if (!st || !(originId in st.from)) return null;
  const km = st.from[originId];
  if (km == null) return null;
  const n = Math.max(1, Math.min(6, Math.floor(Number(count) || 1)));
  const slab = SLABS.find(([max]) => km <= max)[1];
  const each = journey === 'return' ? slab * 2 : slab;
  return { each, total: each * n };
}
