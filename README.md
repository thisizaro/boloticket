# BoloTicket

Buy a local train ticket by speaking. Press one button, say "Barasat, two return tickets" in Bengali, Hindi or English, hear it back with the fare, say yes, and the ticket prints.

Built by team AllThingsGo for India Runs on Voice (Scaler x Wispr Flow). Theme: public infrastructure and civic services.

Live: https://boloticket.vercel.app (open in Chrome)

## Run it

```
docker compose up
```

Open http://localhost:3000 in Chrome and allow the microphone. No keys and no `.env` file are needed.

Without Docker: `python server.py` (Python 3.9 or newer, nothing to install).

## Try saying

| Language | Sentence |
|---|---|
| Bengali | "বারাসাত, দুটো রিটার্ন টিকিট" |
| Hindi | "बारासात के दो रिटर्न टिकट" |
| English | "Barasat, two return tickets" |
| Correction | "no, three tickets" |
| Question | "which platform for Barasat?" |

Press the language button you will speak in; it starts the conversation. If you only say the station, it assumes one single ticket and reads that back. No microphone? Type the same sentence at the bottom.

## This is a prototype

This is the Round 2 selection prototype, not the final product. It shows one core flow working end to end: one spoken sentence becomes a ticket request, is read back, confirmed and printed as a sample. It knows the stations listed on its screen and uses fixed rules, so it will not understand every sentence.

For the finale we plan to build the full version on Google Cloud, with a proper backend. Nothing in this table exists yet:

| Part | Today | Planned |
|---|---|---|
| Hearing | Chrome speech recognition, one chosen language | Google Cloud Speech-to-Text with language detection |
| Understanding | Rules in `nlu.js`, 78 stations | Vertex AI model that returns the same slots, checked against the station list |
| Speaking | Clips shipped in the repo | Google Cloud Text-to-Speech, whole sentences |
| Backend | Static file server | API on Cloud Run, keys kept on the server |
| Fares and tickets | Indicative sample | CRIS integration, which needs their permission |

## What is real and what is simulated

- Real: speech recognition (Chrome's engine), understanding, the spoken conversation, the spoken replies.
- Simulated: payment, the ticket, platform numbers. Fares are indicative. Nothing here is valid for travel.
- Recognition sends audio to the browser's speech service and needs an internet connection.

## Tests

```
docker run --rm -v "$PWD:/w" -w /w node:22-alpine sh -c "node tests/nlu.test.mjs && node tests/dialog.test.mjs && node tests/natural.test.mjs"
```

## Where things are

| Path | What |
|---|---|
| `public/js/nlu.js` | Language, intent and slots from one sentence |
| `public/js/dialog.js` | The conversation |
| `public/js/speech.js` | The speech engine, the one file to swap |
| `public/js/voice.js`, `clips.js` | Spoken replies |
| `public/js/data.js` | Stations and indicative fares |
| `tools/make_clips.py` | Generates the reply clips |
| `docs/` | PRD, architecture, decision and incident log |
