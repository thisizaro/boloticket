# BoloTicket

Buy a local train ticket by speaking. Press one button, say "Barasat, two return tickets" in Bengali, Hindi or English, hear it back with the fare, say yes, and the ticket prints.

Built by team AllThingsGo for India Runs on Voice (Scaler x Wispr Flow). Theme: public infrastructure and civic services.

Live: https://thisizaro.github.io/boloticket/ (open in Chrome)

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

Choose the language the microphone listens in at the top right. No microphone? Type the same sentence at the bottom.

## What is real and what is simulated

- Real: speech recognition (Chrome's engine), understanding, the spoken conversation, the spoken replies.
- Simulated: payment, the ticket, platform numbers. Fares are indicative. Nothing here is valid for travel.
- Recognition sends audio to the browser's speech service and needs an internet connection.

## Tests

```
docker run --rm -v "$PWD:/w" -w /w node:22-alpine sh -c "node tests/nlu.test.mjs && node tests/dialog.test.mjs"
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
