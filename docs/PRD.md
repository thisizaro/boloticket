# BoloTicket: product requirements

Theme: Public infrastructure and civic services. Round 2, India Runs on Voice (Scaler x Wispr Flow). Team AllThingsGo.

## Problem

Kolkata suburban stations such as Sealdah and Howrah have ticket vending machines (ATVMs) so that people can skip the counter queue. Using one means reading and tapping through several screens, even with Bengali or Hindi on the display. Many passengers queue at the counter instead, or hand cash to a facilitator who works the machine for them. Railways runs a facilitator scheme for exactly this, so it already knows the machine alone does not work for many people.

## Who it is for

People buying unreserved local-train tickets who find reading the screen hard: older passengers, people with little schooling, and first-time visitors. First setting: busy Sealdah and Howrah division stations.

## Status

This is the Round 2 selection prototype: one flow, end to end. The full version is planned for the finale on Google Cloud (Speech-to-Text, Vertex AI, Text-to-Speech, Cloud Run). None of that is built yet.

## The one core flow

Press one button, say "Barasat, two return tickets", hear it repeated with the fare, say yes, pay, take the ticket.

## Requirements

| # | Requirement | Must / nice |
|---|---|---|
| 1 | Start with one large button, or with a language button, then speak in Bengali, Hindi or English | Must |
| 2 | Work out destination, number of tickets, single or return from one sentence | Must |
| 3 | Ask for the station if it is missing; assume one single ticket if not told, and read it back | Must |
| 4 | Say the request and fare back in the speaker's language | Must |
| 5 | Accept spoken yes, no and corrections ("no, three tickets") | Must |
| 6 | Payment step (simulated) and a printed ticket marked SAMPLE | Must |
| 7 | Start with `docker compose up`, no keys, no .env | Must |
| 8 | Answer "which platform for Barasat?" from sample data | Nice |
| 9 | Show a clear message when the microphone or speech engine is missing | Must |

## Out of scope for the prototype

Real payment, real tickets, live train data, cash, season passes, and ATVM hardware.

## Honesty rules

Payment is simulated, fares are indicative, platforms are sample data, and no Railways logos are used. Speech recognition uses the browser engine, which needs Chrome and an internet connection.

## Done when

A stranger clones the repo, runs `docker compose up`, opens port 3000 and buys a sample ticket by voice without touching a menu.
