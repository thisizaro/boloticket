#!/usr/bin/env python3
"""Generate the spoken reply clips (mp3) and the matching captions file.

One table below drives both public/audio/{bn,hi,en}/<key>.mp3 and
public/js/clips.js (CLIP_TEXT), so spoken audio and on-screen captions never drift.
Existing mp3 files are skipped, so it is safe to re-run.

    python tools/make_clips.py
"""
import asyncio
import json
import re
import sys
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent.parent
AUDIO = ROOT / "public" / "audio"
CLIPS_JS = ROOT / "public" / "js" / "clips.js"
DATA_JS = ROOT / "public" / "js" / "data.js"

VOICES = {
    "bn": "bn-IN-TanishaaNeural",
    "hi": "hi-IN-SwaraNeural",
    "en": "en-IN-NeerjaNeural",
}
CONCURRENCY = 6
RETRIES = 5

# ---------------------------------------------------------------- table ----
BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
HI_DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")

COUNT_WORDS = {
    "bn": ["", "একটা", "দুটো", "তিনটে", "চারটে", "পাঁচটা", "ছটা"],
    "hi": ["", "एक", "दो", "तीन", "चार", "पाँच", "छह"],
    "en": ["", "one", "two", "three", "four", "five", "six"],
}
PLATFORM_WORDS = {
    "bn": ["", "এক", "দুই", "তিন", "চার", "পাঁচ", "ছয়", "সাত", "আট", "নয়", "দশ"],
    "hi": ["", "एक", "दो", "तीन", "चार", "पाँच", "छह", "सात", "आठ", "नौ", "दस"],
    "en": ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"],
}
ORIGINS = {
    "sealdah": {"en": "Sealdah", "bn": "শিয়ালদহ", "hi": "सियालदह"},
    "howrah": {"en": "Howrah", "bn": "হাওড়া", "hi": "हावड़ा"},
}

FIXED = {
    "greet": {
        "bn": "আপনি কোথায় যেতে চান?",
        "hi": "आप कहाँ जाना चाहते हैं?",
        "en": "Where do you want to go?",
    },
    "ask_dest": {
        "bn": "কোন স্টেশনে যাবেন?",
        "hi": "किस स्टेशन जाना है?",
        "en": "Which station would you like to go to?",
    },
    "ask_count": {
        "bn": "কটা টিকিট লাগবে?",
        "hi": "कितने टिकट चाहिए?",
        "en": "How many tickets do you need?",
    },
    "ask_journey": {
        "bn": "সিঙ্গেল না রিটার্ন?",
        "hi": "सिंगल चाहिए या रिटर्न?",
        "en": "Single or return?",
    },
    "shall_i_print": {
        "bn": "ঠিক আছে? টিকিট ছাপাব?",
        "hi": "ठीक है? टिकट छाप दूँ?",
        "en": "Shall I print the ticket?",
    },
    "pay": {
        "bn": "দয়া করে ইউপিআই দিয়ে টাকা দিন।",
        "hi": "कृपया यूपीआई से भुगतान करें।",
        "en": "Please pay by UPI.",
    },
    "thanks": {
        "bn": "আপনার টিকিট নিন। ধন্যবাদ!",
        "hi": "अपना टिकट ले लीजिए। धन्यवाद!",
        "en": "Please take your ticket. Thank you!",
    },
    "sorry_repeat": {
        "bn": "দুঃখিত, আবার বলবেন?",
        "hi": "माफ़ कीजिए, फिर से बोलिए।",
        "en": "Sorry, could you say that again?",
    },
    "cancelled": {
        "bn": "ঠিক আছে, বাতিল করা হয়েছে।",
        "hi": "ठीक है, रद्द कर दिया।",
        "en": "Okay, cancelled.",
    },
    "not_served": {
        "bn": "দুঃখিত, এখান থেকে ওই স্টেশনের টিকিট হয় না।",
        "hi": "माफ़ कीजिए, यहाँ से उस स्टेशन का टिकट नहीं मिलता।",
        "en": "Sorry, tickets to that station are not sold here.",
    },
    "help": {
        "bn": "বলুন কোথায় যাবেন আর কটা টিকিট। যেমন, বারাসাত, দুটো রিটার্ন।",
        "hi": "बोलिए कहाँ जाना है और कितने टिकट। जैसे, बारासात, दो रिटर्न।",
        "en": "Just say where you want to go and how many tickets. For example, Barasat, two return.",
    },
    "platform_is": {
        "bn": "প্ল্যাটফর্ম নম্বর",
        "hi": "प्लेटफ़ॉर्म नंबर",
        "en": "The platform is number",
    },
    "not_valid": {
        "bn": "দুঃখিত, এক থেকে ছটা টিকিট হবে।",
        "hi": "माफ़ कीजिए, एक से छह टिकट ही मिल सकते हैं।",
        "en": "Sorry, you can buy one to six tickets.",
    },
}


def load_stations():
    src = DATA_JS.read_text(encoding="utf-8")
    pat = re.compile(r"S\('([a-z]+)',\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',")
    rows = pat.findall(src)
    if not rows:
        sys.exit("no stations found in data.js")
    return {i: {"en": en, "bn": bn, "hi": hi} for i, en, bn, hi in rows}


def tickets_text(lang, n, journey):
    w = COUNT_WORDS[lang][n]
    if lang == "bn":
        j = "সিঙ্গেল" if journey == "single" else "রিটার্ন"
        return f"{w} {j} টিকিট"
    if lang == "hi":
        j = "सिंगल" if journey == "single" else "रिटर्न"
        return f"{w} {j} टिकट"
    j = "single" if journey == "single" else "return"
    return f"{w} {j} {'ticket' if n == 1 else 'tickets'}"


def fare_text(lang, n):
    if lang == "bn":
        return f"মোট {str(n).translate(BN_DIGITS)} টাকা"
    if lang == "hi":
        return f"कुल {str(n).translate(HI_DIGITS)} रुपये"
    return f"{n} rupees in total"


def build_table():
    table = {lang: {} for lang in VOICES}
    for sid, names in load_stations().items():
        for lang in VOICES:
            table[lang][f"station_{sid}"] = names[lang]
    for oid, names in ORIGINS.items():
        for lang in VOICES:
            table[lang][f"origin_{oid}"] = names[lang]
    for lang in VOICES:
        for n in range(1, 7):
            for j in ("single", "return"):
                table[lang][f"tickets_{n}_{j}"] = tickets_text(lang, n, j)
        for fare in range(5, 305, 5):
            table[lang][f"fare_{fare}"] = fare_text(lang, fare)
        for p in range(1, 11):
            table[lang][f"platform_{p}"] = PLATFORM_WORDS[lang][p]
        for key, texts in FIXED.items():
            table[lang][key] = texts[lang]
    return table


def write_clips_js(table):
    body = json.dumps(table, ensure_ascii=False, indent=2)
    CLIPS_JS.write_text(
        "// Captions for the pre-generated voice clips. Generated by tools/make_clips.py; do not edit by hand.\n"
        f"export const CLIP_TEXT = {body};\n",
        encoding="utf-8",
    )


# ------------------------------------------------------------ generation ----
async def make_one(sem, lang, key, text, stats):
    out = AUDIO / lang / f"{key}.mp3"
    if out.exists() and out.stat().st_size > 0:
        stats["skipped"] += 1
        return
    async with sem:
        tmp = out.with_suffix(".part")
        for attempt in range(1, RETRIES + 1):
            try:
                await edge_tts.Communicate(text, VOICES[lang]).save(str(tmp))
                if tmp.stat().st_size == 0:
                    raise RuntimeError("empty audio")
                tmp.replace(out)
                stats["made"] += 1
                return
            except Exception as exc:  # network hiccups, throttling
                if attempt == RETRIES:
                    stats["failed"].append(f"{lang}/{key}: {exc}")
                    print(f"FAILED {lang}/{key}: {exc}", flush=True)
                    return
                await asyncio.sleep(1.5 * attempt)


async def main():
    table = build_table()
    write_clips_js(table)
    for lang in VOICES:
        (AUDIO / lang).mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(CONCURRENCY)
    stats = {"made": 0, "skipped": 0, "failed": []}
    jobs = [make_one(sem, lang, key, text, stats) for lang, d in table.items() for key, text in d.items()]
    total = len(jobs)
    print(f"{total} clips in table", flush=True)
    done = 0
    for coro in asyncio.as_completed(jobs):
        await coro
        done += 1
        if done % 50 == 0:
            print(f"{done}/{total}", flush=True)
    print(f"made {stats['made']}, skipped {stats['skipped']}, failed {len(stats['failed'])}", flush=True)
    sys.exit(1 if stats["failed"] else 0)


if __name__ == "__main__":
    asyncio.run(main())
