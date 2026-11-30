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
CONCURRENCY = 12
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
    "unknown_station": {
        "bn": "এই স্টেশনটা এখনও আমার তালিকায় নেই। নিচের তালিকা থেকে একটা স্টেশনের নাম বলুন।",
        "hi": "यह स्टेशन अभी मेरी सूची में नहीं है। नीचे की सूची से कोई स्टेशन बताइए।",
        "en": "I do not have that station yet. Please say one from the list below.",
    },
    "greet": {
        "bn": "নমস্কার। কোথায় যাবেন, বলুন।",
        "hi": "नमस्ते। बताइए, कहाँ जाना है?",
        "en": "Hello. Where would you like to go?",
    },
    "ask_dest": {
        "bn": "কোন স্টেশনে যাবেন?",
        "hi": "आपको किस स्टेशन जाना है?",
        "en": "Which station are you going to?",
    },
    "ask_count": {
        "bn": "কটা টিকিট দেব?",
        "hi": "कितने टिकट चाहिए?",
        "en": "How many tickets?",
    },
    "ask_journey": {
        "bn": "শুধু যাওয়ার টিকিট, না যাওয়া-আসার?",
        "hi": "सिर्फ़ जाने का टिकट, या आने-जाने का?",
        "en": "Single or return?",
    },
    "shall_i_print": {
        "bn": "টিকিট কাটব?",
        "hi": "टिकट निकाल दूँ?",
        "en": "Shall I print it?",
    },
    "pay": {
        "bn": "এবার ইউপিআই দিয়ে টাকাটা দিয়ে দিন।",
        "hi": "अब यूपीआई से पैसे दे दीजिए।",
        "en": "Please pay by UPI now.",
    },
    "thanks": {
        "bn": "টিকিটটা নিয়ে নিন। আপনার যাত্রা শুভ হোক।",
        "hi": "अपना टिकट ले लीजिए। आपकी यात्रा शुभ हो।",
        "en": "Please take your ticket. Have a good journey.",
    },
    "sorry_repeat": {
        "bn": "বুঝতে পারলাম না। আর একবার বলবেন?",
        "hi": "मैं समझ नहीं पाई। एक बार फिर बोलिए।",
        "en": "Sorry, I did not catch that. Please say it again.",
    },
    "cancelled": {
        "bn": "ঠিক আছে, বাতিল করে দিলাম।",
        "hi": "ठीक है, रद्द कर दिया है।",
        "en": "All right, I have cancelled it.",
    },
    "not_served": {
        "bn": "এই স্টেশন থেকে ওখানকার টিকিট দিতে পারছি না।",
        "hi": "इस स्टेशन से वहाँ का टिकट नहीं दे सकती।",
        "en": "I cannot sell a ticket to that station from here.",
    },
    "help": {
        "bn": "কোথায় যাবেন আর কটা টিকিট লাগবে, সেটা বলুন। যেমন, বারাসাত, দুটো রিটার্ন টিকিট।",
        "hi": "बताइए कहाँ जाना है और कितने टिकट चाहिए। जैसे, बारासात, दो रिटर्न टिकट।",
        "en": "Tell me where you are going and how many tickets. For example, Barasat, two return tickets.",
    },
    "platform_is": {
        "bn": "ট্রেন ছাড়বে",
        "hi": "ट्रेन मिलेगी",
        "en": "your train leaves from",
    },
    "not_valid": {
        "bn": "একবারে ছটা পর্যন্ত টিকিট দিতে পারি।",
        "hi": "एक बार में छह टिकट तक दे सकती हूँ।",
        "en": "I can give up to six tickets at a time.",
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
        j = "সিঙ্গল" if journey == "single" else "রিটার্ন"
        return f"{w} {j} টিকিট।"
    if lang == "hi":
        j = "सिंगल" if journey == "single" else "रिटर्न"
        return f"{w} {j} टिकट।"
    j = "single" if journey == "single" else "return"
    return f"{w} {j} {'ticket' if n == 1 else 'tickets'}."


def fare_text(lang, n):
    if lang == "bn":
        return f"মোট ভাড়া {str(n).translate(BN_DIGITS)} টাকা।"
    if lang == "hi":
        return f"कुल किराया {str(n).translate(HI_DIGITS)} रुपये।"
    return f"The total fare is {n} rupees."


def build_table():
    table = {lang: {} for lang in VOICES}
    for sid, names in load_stations().items():
        for lang in VOICES:
            table[lang][f"station_{sid}"] = {"bn": names["bn"] + " যাওয়ার", "hi": names["hi"] + " के लिए", "en": "To " + names["en"] + ","}[lang]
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
            w = PLATFORM_WORDS[lang][p]
            table[lang][f"platform_{p}"] = {"bn": f"{w} নম্বর প্ল্যাটফর্ম থেকে।", "hi": f"प्लेटफ़ॉर्म नंबर {w} पर।", "en": f"platform {w}."}[lang]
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
