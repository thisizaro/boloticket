# BoloTicket: architecture

No build step and no keys. The browser does the work; a small Python standard-library server only serves files, so the same `public/` folder also deploys as a static site.

```mermaid
flowchart LR
  P[Passenger speaks] --> S[speech.js<br/>browser speech recognition]
  S --> N[nlu.js<br/>language, intent, slots]
  N --> D[dialog.js<br/>state machine]
  D --> F[data.js<br/>stations and fares]
  D --> V[voice.js<br/>pre-generated clips]
  D --> U[app.js<br/>kiosk screen]
  V --> P
  U --> P
```

## Conversation states

```mermaid
stateDiagram-v2
  [*] --> idle
  idle --> listening: press button
  listening --> asking: no station heard
  asking --> listening: ask by voice
  listening --> confirming: station known, defaults read back
  confirming --> confirming: correction
  confirming --> paying: yes
  confirming --> listening: no
  paying --> printed: paid (simulated)
  printed --> idle: new passenger
  listening --> idle: cancel
```

## One purchase

```mermaid
sequenceDiagram
  actor P as Passenger
  participant K as Kiosk
  participant R as Speech engine
  P->>K: presses the button
  K->>R: listen
  P->>R: "Barasat, duto return ticket"
  R-->>K: text
  K->>K: parse, look up fare
  K-->>P: says it back with the fare
  P->>K: "hyan"
  K-->>P: sample payment, then sample ticket
```

## Main choices

- Rules instead of an LLM for understanding: works with no key, instant, testable.
- Clips shipped in the repo for replies: many PCs have no Bengali voice.
- Browser speech recognition for input: no key. Cost: Chrome and internet needed. `speech.js` is the only file that knows about the engine, so Bhashini or Sarvam can replace it.
- Every decision and incident is logged in `docs/log.jsonl`.

## Planned for the finale (not built yet)

The prototype proves the flow. The full version keeps the same dialog and replaces the parts around it.

```mermaid
flowchart LR
  P[Passenger] --> K[Kiosk screen]
  K --> API[API on Cloud Run]
  API --> STT[Speech-to-Text<br/>language detection]
  API --> V[Vertex AI<br/>returns slots]
  V --> C[Station list check]
  C --> D[dialog.js rules<br/>decide what happens]
  D --> TTS[Text-to-Speech]
  TTS --> K
  D -. needs permission .-> CRIS[CRIS fares and tickets]
```

The model only fills slots. The rules still decide when to confirm and pay, so a wrong guess is read back to the passenger before any money moves.
