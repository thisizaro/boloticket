# Builds BoloTicket-pitch-deck.pdf (landscape 16:9, real selectable text).
# Run: "D:\sem 8\hackos_scaler\.tools\venv\Scripts\python.exe" make_deck.py
import os
import re
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "BoloTicket-pitch-deck.pdf")

pdfmetrics.registerFont(TTFont("Body", r"C:\Windows\Fonts\arial.ttf"))
pdfmetrics.registerFont(TTFont("Bold", r"C:\Windows\Fonts\arialbd.ttf"))

W, H = 960.0, 540.0
BLUE = (0x0B / 255, 0x2A / 255, 0x5B / 255)
YEL = (1.0, 0xC6 / 255, 0x29 / 255)
WARM = (1.0, 0xF8 / 255, 0xE7 / 255)
WHITE = (1, 1, 1)
PALE = (0xE8 / 255, 0xEE / 255, 0xF8 / 255)
MX = 48.0
BOTTOM = 52.0  # lowest y body content may reach

c = canvas.Canvas(OUT, pagesize=(W, H))
c.setTitle("BoloTicket pitch deck")
c.setAuthor("AllThingsGo")
c.setCreator("AllThingsGo")
c.setSubject("BoloTicket: buy a local-train ticket by speaking. India Runs on Voice, Scaler x Wispr Flow")

TOTAL = 14
page_no = 0
problems = []


def sw(t, f, s):
    return pdfmetrics.stringWidth(t, f, s)


def wrap_rich(segs, size, width, first_indent=0.0):
    """segs: list of (text, fontname). Returns list of lines, each a list of (word, font)."""
    words = []
    for text, font in segs:
        for w in text.split(" "):
            if w:
                words.append((w, font))
    lines, cur, cw = [], [], first_indent
    sp = sw(" ", "Body", size)
    for w, f in words:
        ww = sw(w, f, size)
        if ww > width:  # very long token (URL): break by characters
            if cur:
                lines.append(cur)
                cur, cw = [], 0.0
            piece = ""
            for ch in w:
                if sw(piece + ch, f, size) > width:
                    lines.append([(piece, f)])
                    piece = ch
                else:
                    piece += ch
            cur, cw = [(piece, f)], sw(piece, f, size)
            continue
        add = ww if not cur else sp + ww
        if cw + add > width and cur:
            lines.append(cur)
            cur, cw = [(w, f)], ww
        else:
            cw += add
            cur.append((w, f))
    if cur:
        lines.append(cur)
    return lines


def draw_lines(lines, x, y, size, color, lead):
    for ln in lines:
        cx = x
        for i, (w, f) in enumerate(ln):
            if i > 0:
                cx += sw(" ", "Body", size)
            c.setFont(f, size)
            c.setFillColorRGB(*color)
            c.drawString(cx, y, w)
            cx += sw(w, f, size)
        y -= lead
    return y


def rich(item):
    if isinstance(item, tuple):
        return [(item[0] + " ", "Bold"), (item[1], "Body")]
    return [(item, "Body")]


def text_block(items, x, y, width, size=20, color=BLUE, gap=10, bullet=True, lead_k=1.28):
    lead = size * lead_k
    for it in items:
        segs = rich(it)
        ind = 18 if bullet else 0
        lines = wrap_rich(segs, size, width - ind)
        if bullet:
            c.setFillColorRGB(*YEL)
            c.rect(x, y + size * 0.1, 7, 7, stroke=0, fill=1)
        y = draw_lines(lines, x + ind, y, size, color, lead)
        y -= gap
    return y


def block_height(items, width, size, gap=10, bullet=True, lead_k=1.28):
    lead = size * lead_k
    h = 0
    for it in items:
        lines = wrap_rich(rich(it), size, width - (18 if bullet else 0))
        h += len(lines) * lead + gap
    return h


def new_page(title, minutes=None, dark=False):
    global page_no
    if page_no:
        c.showPage()
    page_no += 1
    c.setFillColorRGB(*(BLUE if dark else WARM))
    c.rect(0, 0, W, H, stroke=0, fill=1)
    if not dark:
        c.setFillColorRGB(*BLUE)
        c.rect(0, H - 92, W, 92, stroke=0, fill=1)
        c.setFillColorRGB(*YEL)
        c.rect(0, H - 98, W, 6, stroke=0, fill=1)
        ts = 34
        while sw(title, "Bold", ts) > W - 2 * MX and ts > 20:
            ts -= 1
        c.setFont("Bold", ts)
        c.setFillColorRGB(*WHITE)
        c.drawString(MX, H - 62, title)
    # footer
    fc = (0.8, 0.85, 0.95) if dark else (0.35, 0.42, 0.58)
    c.setFont("Body", 11)
    c.setFillColorRGB(*fc)
    c.drawString(MX, 24, "BoloTicket  |  Team AllThingsGo  |  India Runs on Voice")
    right = f"Page {page_no} of {TOTAL}"
    c.drawRightString(W - MX, 24, right)
    return H - 98 - 38  # starting y for body


def box(x, y_top, w, h, fill, stroke=None):
    c.setFillColorRGB(*fill)
    if stroke:
        c.setStrokeColorRGB(*stroke)
        c.setLineWidth(1.5)
    c.roundRect(x, y_top - h, w, h, 8, stroke=1 if stroke else 0, fill=1)


def card(x, y_top, w, h, head, body, size=16, head_size=20, fill=WHITE, head_color=BLUE, body_color=BLUE):
    box(x, y_top, w, h, fill, stroke=BLUE)
    c.setFillColorRGB(*YEL)
    c.rect(x, y_top - 8, w, 8, stroke=0, fill=1)
    y = y_top - 14 - head_size
    hl = wrap_rich([(head, "Bold")], head_size, w - 28)
    y = draw_lines(hl, x + 14, y, head_size, head_color, head_size * 1.2)
    y -= 4
    bl = wrap_rich(rich(body) if not isinstance(body, list) else [(body[0], "Body")], size, w - 28)
    y = draw_lines(bl, x + 14, y, size, body_color, size * 1.28)
    if y < y_top - h + 2:
        problems.append(f"card overflow p{page_no}: {head}")
    return y


def table(x, y_top, col_w, header, rows, size=14, head_size=14, pad=7):
    """Draws a table; returns bottom y."""
    lead = size * 1.25
    y = y_top
    # header
    hh = head_size * 1.25 + 2 * pad
    c.setFillColorRGB(*BLUE)
    c.rect(x, y - hh, sum(col_w), hh, stroke=0, fill=1)
    cx = x
    for i, h in enumerate(header):
        c.setFont("Bold", head_size)
        c.setFillColorRGB(*WHITE)
        c.drawString(cx + pad, y - pad - head_size, h)
        cx += col_w[i]
    y -= hh
    for ri, row in enumerate(rows):
        cells = []
        rh = 0
        for i, cell in enumerate(row):
            segs = [(cell, "Bold" if i == 0 else "Body")]
            lines = wrap_rich(segs, size, col_w[i] - 2 * pad)
            cells.append(lines)
            rh = max(rh, len(lines) * lead)
        rh += 2 * pad
        c.setFillColorRGB(*(WHITE if ri % 2 == 0 else PALE))
        c.rect(x, y - rh, sum(col_w), rh, stroke=0, fill=1)
        cx = x
        for i, lines in enumerate(cells):
            draw_lines(lines, cx + pad, y - pad - size * 0.9, size, BLUE, lead)
            cx += col_w[i]
        y -= rh
    c.setStrokeColorRGB(*BLUE)
    c.setLineWidth(1)
    c.rect(x, y, sum(col_w), y_top - y, stroke=1, fill=0)
    if y < BOTTOM:
        problems.append(f"table overflow p{page_no}: bottom {y:.0f}")
    return y


def check(y, label):
    if y < BOTTOM:
        problems.append(f"text overflow p{page_no} ({label}): y={y:.0f}")


CW = W - 2 * MX


def U(t):
    return re.sub(r'(?<![/\w.])((?:[a-z0-9-]+\.)+(?:in|com|org)/[^\s;,)]+)', lambda m: 'https://' + m.group(1), t)


# ---------------------------------------------------------------- 1 Title
new_page("", dark=True)
c.setFillColorRGB(*YEL)
c.rect(MX, 352, 90, 8, stroke=0, fill=1)
c.setFont("Bold", 80)
c.setFillColorRGB(*WHITE)
c.drawString(MX, 402, "BoloTicket")
c.setFont("Body", 28)
c.setFillColorRGB(*WARM)
c.drawString(MX, 312, "Buy a local-train ticket by speaking to the machine.")
c.setFont("Body", 18)
y = 262
y = text_block(
    ["This is the Round 2 selection prototype, one flow working end to end. It is not the final product.",
     "India Runs on Voice (Scaler x Wispr Flow). Theme: public infrastructure and civic services.",
     "Team AllThingsGo: Aranya Dutta and Kingsuk.",
     "First setting: Kolkata suburban stations, Sealdah and Howrah."],
    MX, y, CW, size=18, color=WARM, gap=6, bullet=False)
y -= 8
c.setFont("Bold", 16)
c.setFillColorRGB(*YEL)
c.drawString(MX, y, "In this deck")
y -= 24
y = text_block(
    ["1. Problem and solution.  2. Who it is for and how many.  3. What it depends on, and what we do if that changes.  4. Launch plan.",
     "Payment, tickets and platforms are simulated and fares are indicative (page 8). Planned finale work is on page 13."],
    MX, y, CW, size=14, color=WARM, gap=5, bullet=False)
check(y, "title")

# ---------------------------------------------------------------- 2 Problem
y = new_page("1. The problem", 1.5)
colw = 590
items = [
    ("What exists:", "Kolkata suburban stations such as Sealdah and Howrah have ticket vending machines (ATVMs), so people can skip the counter queue."),
    ("What goes wrong:", "Using one means reading and tapping through several screens: destination, ticket type, number of people, single or return. The machines already show Hindi, English and the regional language, so the barrier is the menus themselves, not only the language."),
    ("What people do instead:", "They queue at the counter, or hand cash to a facilitator who works the machine for them. Kingsuk has seen this at Howrah and Sealdah."),
    ("Railways already knows:", "It runs an ATVM facilitator scheme, in place since about 2011-12. Facilitators collect the fare, operate the machine and explain it. So the machine alone does not work for many passengers."),
]
yy = text_block(items, MX, y, colw, size=16, gap=10)
check(yy, "problem")
card(MX + colw + 30, y + 8, CW - colw - 30, 360, "Who has this problem",
     "People buying unreserved local-train tickets who find reading the screen hard: older passengers, people with little schooling, and first-time visitors to the city. It happens on every journey that needs a ticket, which is every day for anyone without a season pass, at stations that handle lakhs of people a day.",
     size=17, head_size=22)

# ---------------------------------------------------------------- 3 Solution
y = new_page("1. The solution: one sentence instead of many screens", 1.5)
steps = [
    ("1  Press", "One large button, or your language button, starts it."),
    ("2  Speak", "Say it in Bengali, Hindi or English, in one sentence: \"Barasat, two return tickets\"."),
    ("3  Understand", "The machine works out the destination, number of tickets, and single or return. It asks only if the station is missing. Not told how many? It assumes one single ticket and reads it back."),
    ("4  Confirm", "It says the request and the fare back in the speaker's language. The passenger says yes, no, or a correction such as \"no, three tickets\"."),
    ("5  Pay and take", "Payment step, then a printed ticket. In the prototype both are simulated and the ticket is marked SAMPLE."),
]
bw = (CW - 4 * 14) / 5
for i, (h, b) in enumerate(steps):
    card(MX + i * (bw + 14), y + 8, bw, 300, h, b, size=15, head_size=20)
c.setFont("Body", 16)
c.setFillColorRGB(*BLUE)
yy = y + 8 - 300 - 26
yy = text_block(["Optional extra: ask \"which platform for Barasat?\" and get an answer from sample data (not live train data)."],
                MX, yy, CW, size=16, gap=4)
check(yy, "solution")

# ---------------------------------------------------------------- 4 Why voice
y = new_page("Why voice is the main way in", 1)
items = [
    ("What already works is talking to a person:", "the counter clerk or the facilitator. The machine fails because it makes you read and tap."),
    ("One spoken sentence replaces four or five screens.", "Someone who cannot read the screen can still say where they are going."),
    ("Take the voice away and you are back to today's machine,", "which is exactly what many people already avoid. Voice is the whole point, not a feature added on top."),
    ("The test we set ourselves:", "a stranger buys a sample ticket by voice without touching a menu."),
    ("What we found about others:", "IRCTC's AskDISHA 2.0 books online reserved tickets by voice. We searched and found nothing for unreserved tickets at a station machine. This was a search, not a full survey."),
]
yy = text_block(items, MX, y, CW, size=20, gap=14)
check(yy, "why voice")

# ---------------------------------------------------------------- 5 Who and how many
y = new_page("2. Who it is for, and how many there could be", 1)
c.setFont("Body", 16)
yy = text_block(["A simple bottom-up estimate for one station, Sealdah. Every line marked ASSUMPTION is our guess, not a measured number."],
                MX, y, CW, size=17, gap=8, bullet=False)
rows_y = yy - 6
cw3 = (CW - 3 * 30) / 4
labels = [
    ("Travellers a day at Sealdah", "10 lakh", "ASSUMPTION. Cautious: Wikipedia is often cited at about 15 lakh (1.5 million). Exact suburban share not confirmed."),
    ("Share buying a paper unreserved ticket that day", "25%", "ASSUMPTION. Leaves out season-pass holders. Gives about 2.5 lakh buyers."),
    ("Share who find the screen hard", "10% to 20%", "ASSUMPTION. Older, little schooling, first visit. To be replaced by pilot counts."),
    ("Ticket purchases a day that BoloTicket could help with", "25,000 to 50,000", "Result of 10 lakh x 25% x 10% to 20%. About 90 lakh to 1.8 crore ticket purchases a year."),
]
h = 240
for i, (a, b, d) in enumerate(labels):
    x = MX + i * (cw3 + 30)
    fill = YEL if i == 3 else WHITE
    box(x, rows_y, cw3, h, fill, stroke=BLUE)
    yy2 = draw_lines(wrap_rich([(a, "Bold")], 15, cw3 - 24), x + 12, rows_y - 28, 15, BLUE, 18)
    yy2 -= 8
    yy2 = draw_lines(wrap_rich([(b, "Bold")], 24 if i < 3 else 22, cw3 - 24), x + 12, yy2 - 6, 24 if i < 3 else 22, BLUE, 28)
    yy2 -= 6
    yy2 = draw_lines(wrap_rich([(d, "Body")], 13, cw3 - 24), x + 12, yy2, 13, BLUE, 16.5)
    if yy2 < rows_y - h:
        problems.append(f"estimate card overflow {i}")
    if i < 3:
        c.setFont("Bold", 26)
        c.setFillColorRGB(*BLUE)
        c.drawString(x + cw3 + 6, rows_y - h / 2, "x" if i < 2 else "=")
yy = rows_y - h - 34
yy = text_block(["Estimate covers Sealdah only; we have not estimated the total market. Howrah and the smaller stations would add to it. Treat this as a planning range, not a forecast. The pilot replaces each assumption with a count."],
                MX, yy, CW, size=15, gap=4, bullet=False)
check(yy, "estimate")

# ---------------------------------------------------------------- 6 Evidence for numbers
y = new_page("2. Where the numbers come from", 1.5)
rows = [
    ["Sealdah station, travellers a day", "About 15 lakh (1.5 million), often cited", "en.wikipedia.org/wiki/Sealdah_railway_station and en.wikipedia.org/wiki/Kolkata_Suburban_Railway. Station figure, not suburban only. We say \"lakhs of people a day\"."],
    ["Payment on machines", "Smart card or UPI QR; UPI added at Howrah division in March 2024", "Millennium Post, 27 March 2024 (pressreader.com/india/millennium-post-kolkata/20240327/281651080109669)."],
]
rows = [[r[0], r[1], U(r[2])] for r in rows]
yy = table(MX, y, [210, 250, CW - 460], ["Figure", "What the source says", "Source and caveat"], rows, size=13, head_size=14, pad=4)
yy = text_block(["Station counts differ between sources (for example 348 and 400+), so we do not use a total station count."],
                MX, yy - 30, CW, size=14, gap=2, bullet=False)
check(yy, "numbers")

# ---------------------------------------------------------------- 7 How the prototype works
y = new_page("How the prototype works today", 1.5)
names = [("Passenger speaks", ""), ("speech.js", "browser speech recognition"), ("nlu.js", "language, intent, slots"),
         ("dialog.js", "state machine"), ("data.js", "stations and fares")]
bw = (CW - 4 * 22) / 5
top = y + 4
for i, (a, b) in enumerate(names):
    x = MX + i * (bw + 22)
    box(x, top, bw, 86, BLUE if i in (0,) else WHITE, stroke=BLUE)
    col = WHITE if i == 0 else BLUE
    draw_lines(wrap_rich([(a, "Bold")], 17, bw - 16), x + 8, top - 30, 17, col, 20)
    if b:
        draw_lines(wrap_rich([(b, "Body")], 13, bw - 16), x + 8, top - 54, 13, col, 16)
    if i < 4:
        c.setFillColorRGB(*YEL)
        c.setStrokeColorRGB(*BLUE)
        p = c.beginPath()
        ax = x + bw + 3
        p.moveTo(ax, top - 36); p.lineTo(ax + 16, top - 43); p.lineTo(ax, top - 50); p.close()
        c.drawPath(p, fill=1, stroke=0)
# second row: outputs
top2 = top - 86 - 12
for i, (a, b) in enumerate([("voice.js", "plays pre-generated reply clips"), ("app.js", "draws the kiosk screen")]):
    x = MX + 3 * (bw + 22) - (bw + 22) * 0 + i * (bw + 22)
    box(x, top2, bw, 70, WHITE, stroke=BLUE)
    draw_lines(wrap_rich([(a, "Bold")], 17, bw - 16), x + 8, top2 - 28, 17, BLUE, 20)
    draw_lines(wrap_rich([(b, "Body")], 13, bw - 16), x + 8, top2 - 48, 13, BLUE, 16)
c.setFont("Body", 13)
c.setFillColorRGB(*BLUE)
c.drawString(MX, top2 - 30, "dialog.js sends replies to voice.js and the screen,")
c.drawString(MX, top2 - 48, "and both reach the passenger.")
yy = top2 - 70 - 14
items = [
    ("States:", "idle, listening, asking, confirming, paying, printed. A cancel returns to idle."),
    ("Rules, not a language model, for understanding:", "works with no key, instant, easy to test."),
    ("Replies are clips shipped in the repo:", "many PCs have no Bengali voice."),
    ("Runs with docker compose up, no keys, no .env.", "A small Python standard-library server only serves files, so the same public folder also deploys as a static site."),
    ("If the microphone or speech engine is missing,", "the screen shows a clear message. Screen text is fully in Bengali, Hindi or English."),
    ("Limits:", "it knows 78 stations, uses fixed rules, will not understand every sentence, and listens in one microphone language chosen at a time."),
]
yy = text_block(items, MX, yy, CW, size=14, gap=4)
check(yy, "prototype")

# ---------------------------------------------------------------- 8 Real vs simulated
y = new_page("What is real and what is simulated", 1)
rows = [
    ["Listening to the passenger", "Real. Chrome's built-in speech recognition, one chosen language at a time (needs Chrome and internet)."],
    ["Understanding the sentence", "Real. Fixed rules find destination (78 stations), number of tickets, single or return. Not every sentence is understood."],
    ["Spoken replies", "Real. Pre-generated voice clips, played by the browser."],
    ["Fares", "Simulated. Indicative sample fares, not official."],
    ["Platform answers", "Simulated. Sample data, not live train data."],
    ["Payment", "Simulated. No money moves."],
    ["Ticket", "Simulated. Printed page marked SAMPLE; not valid for travel."],
]
yy = table(MX, y, [300, CW - 300], ["Part", "Status today"], rows, size=14, head_size=15, pad=6)
yy = text_block(["Out of scope for the prototype: real payment, real tickets, live train data, cash, season passes and ATVM hardware. No Railways logos are used. Limits: 78 stations, fixed rules, not every sentence understood, one microphone language chosen at a time."],
                MX, yy - 28, CW, size=14, gap=2, bullet=False)
check(yy, "real vs sim")

# ---------------------------------------------------------------- 9 Dependencies
y = new_page("3. What it depends on", 1.5)
rows = [
    ["Chrome speech recognition", "Hears the passenger. Audio goes to Google. Needs internet. No key and free, but no service guarantee.", "Prototype and real machine"],
    ["edge-tts (Microsoft neural voices)", "Used once to make the reply clips. Access is unofficial, so we treat it as replaceable. Not used while the app runs.", "Making clips only"],
    ["Hosting: Vercel (free tier) or any static host; Python standard-library server", "Serves the files. No database and no keys. Also runs locally with docker compose up.", "Prototype"],
    ["CRIS", "Official fares and ticket issue on a real machine. The prototype uses sample fares instead.", "Real machine only"],
    ["A UPI provider", "Takes the payment on a real machine. The prototype simulates it.", "Real machine only"],
    ["Google Cloud (planned, not built)", "Speech-to-Text, Vertex AI, Text-to-Speech and Cloud Run. We plan to use its free credits. Cost and risk: billed use once credits end; audio and requests go to Google; keys must stay on the server.", "Finale only"],
]
yy = table(MX, y, [250, CW - 250 - 190, 190], ["Dependency", "What it does and its terms", "Needed for"], rows, size=13.5, head_size=14, pad=6)
check(yy, "dependencies")

# ---------------------------------------------------------------- 10 If it changes
y = new_page("3. If one gets costly or stops", 1.5)
rows = [
    ["Chrome speech recognition", "Replace speech.js with Bhashini or Sarvam. It is the only file that knows about the engine.", "A typed fallback on screen lets a passenger still finish."],
    ["edge-tts voices", "Make clips with another voice tool.", "The clips ship in the repo, so replies keep working."],
    ["Host", "Move the public folder to any static host, or run the Python server anywhere.", "The app is the same files wherever it is served."],
    ["CRIS", "We cannot issue real tickets without it. This cannot be swapped by us.", "Prototype keeps working on sample fares."],
    ["UPI provider", "Choose another provider. Payment is one step in the flow.", "Prototype keeps its simulated payment."],
    ["Google Cloud (planned)", "If it gets costly, speech.js and nlu.js stay as the fallback. Bhashini or Sarvam are the alternatives.", "The prototype as it is today."],
]
yy = table(MX, y, [210, 380, CW - 590], ["If this changes", "What we do", "What keeps working"], rows, size=13.5, head_size=14, pad=5)
yy = text_block(["Only CRIS and the payment provider need permission from others. That is why the launch plan starts with CRIS."],
                MX, yy - 34, CW, size=15, gap=2, bullet=False)
check(yy, "swap")

# ---------------------------------------------------------------- 11 Launch plan
y = new_page("4. Launch plan: how we reach the first users", 1.5)
stages = [
    ("Stage 1: Sealdah pilot",
     ["One ATVM line at Sealdah, with a facilitator standing by.",
      "Reach it through CRIS and the Bhashini route. Bhashini and CRIS signed an agreement in June 2025 to bring voice in 22 languages to railway apps, websites, kiosks and call centres.",
      "Measure two things: time per ticket, and the share of passengers who finish alone."]),
    ("Stage 2: Howrah",
     ["Move to Howrah once the Sealdah numbers are in.",
      "Howrah machines already take UPI QR payment, so the same plan fits.",
      "Fix what the pilot showed before adding machines."]),
    ("Stage 3: small stations",
     ["Stations with a machine but no facilitator and one counter, where the machine often sits unused.",
      "Cash is more common there. Cash passengers go to the counter, because we do not handle cash."]),
]
sw3 = (CW - 2 * 18) / 3
for i, (h, its) in enumerate(stages):
    x = MX + i * (sw3 + 18)
    box(x, y + 8, sw3, 285, WHITE, stroke=BLUE)
    c.setFillColorRGB(*YEL)
    c.rect(x, y + 8 - 8, sw3, 8, stroke=0, fill=1)
    draw_lines(wrap_rich([(h, "Bold")], 19, sw3 - 24), x + 12, y - 28, 19, BLUE, 22)
    yy = text_block(its, x + 12, y - 62, sw3 - 24, size=14, gap=6, lead_k=1.25)
    if yy < y + 8 - 285:
        problems.append(f"stage overflow {i}")
yy = y + 8 - 285 - 30
yy = text_block(["Status: no agreement with Railways or CRIS exists today. We need their permission and a line to test on. The facilitator stays during the pilot. We set the success bar with them before starting; we have not set targets yet."],
                MX, yy, CW, size=14, gap=2, bullet=False)
check(yy, "launch")

# ---------------------------------------------------------------- 12 What is next
y = new_page("What is next, and what we do not claim", 1)
colw = (CW - 30) / 2
card(MX, y + 8, colw, 330, "Next steps",
     "1. Speak to CRIS about a Sealdah pilot.  2. Try Bhashini or Sarvam for speech in place of Chrome's engine.  3. Replace sample fares with official fares and the simulated payment with a real UPI step.  4. Test with real passengers speaking Bengali, Hindi and English.  5. Measure time per ticket and share finishing alone.",
     size=17, head_size=24)
card(MX + colw + 30, y + 8, colw, 330, "What we do not claim",
     "Not tested on a real machine or with passengers at a station yet. It knows 78 stations, uses fixed rules, will not understand every sentence, and listens in one chosen microphone language at a time. Station noise may hurt recognition and we have not measured it. The population figures are our assumptions, not data. Audio goes to Google in the prototype. No agreement with Railways, CRIS or Bhashini exists. Payment, tickets and platforms are simulated and fares are indicative.",
     size=16, head_size=24)

# ---------------------------------------------------------------- 13 Finale plan
y = new_page("What we will build for the finale (planned, not built)", 1)
rows = [
    ["Hearing", "Chrome speech recognition, one chosen language", "Google Cloud Speech-to-Text with language detection"],
    ["Understanding", "Rules in nlu.js, 78 stations", "Vertex AI model that returns the same slots, checked against the station list"],
    ["Speaking", "Clips shipped in the repo", "Google Cloud Text-to-Speech, whole sentences"],
    ["Backend", "Static file server", "API on Cloud Run, keys kept on the server"],
    ["Fares and tickets", "Indicative sample", "CRIS integration, which needs their permission"],
]
yy = table(MX, y, [200, 340, CW - 540], ["Part", "Today", "Planned (nothing here exists yet)"], rows, size=14, head_size=15, pad=6)
yy = text_block(["The rules still decide when to confirm and pay, so a wrong guess is read back to the passenger before any money moves. The model only fills slots.",
                 "The team plans to use Google Cloud and its free credits."],
                MX, yy - 30, CW, size=16, gap=8)
check(yy, "finale")

# ---------------------------------------------------------------- 14 Sources
y = new_page("Sources", 0)
srcs = [
    "Thinvent, railways ATVM project (machines show Hindi, English and the regional language): thinvent.in/a/railways-atvm-project",
    "Central Railway, engagement of ATVM facilitators: cr.indianrailways.gov.in/cris//uploads/files/1744710564800-Engagement%20of%20Facilitators.pdf",
    "South Western Railway, ATVM facilitator notice: swr.indianrailways.gov.in/uploads/files/1755517101619-ATVM%20Facilitator%20from%20RRE%20and%20GP.pdf",
    "Millennium Post, 27 March 2024, UPI/QR at Howrah division: pressreader.com/india/millennium-post-kolkata/20240327/281651080109669",
    "Business Today, IRCTC AskDISHA 2.0: businesstoday.in/personal-finance/news/story/irctc-askdisha-2-ai-assistant-train-ticket-booking-refund-cancellation-478255-2025-05-29",
    "Analytics India Magazine, Bhashini and CRIS agreement: analyticsindiamag.com/ai-news-updates/bhashini-and-cris-sign-mou-to-build-ai-solutions-for-indian-railways",
    "Wikipedia, Kolkata Suburban Railway: en.wikipedia.org/wiki/Kolkata_Suburban_Railway; Sealdah railway station: en.wikipedia.org/wiki/Sealdah_railway_station",
]
yy = text_block([U(x) for x in srcs], MX, y + 6, CW, size=12.5, gap=7, lead_k=1.22)
check(yy, "sources")

c.save()
size_mb = os.path.getsize(OUT) / 1e6
print(f"wrote {OUT} pages={page_no} size={size_mb:.3f} MB")
if page_no != TOTAL:
    problems.append(f"page count {page_no} != TOTAL {TOTAL}")
for p in problems:
    print("PROBLEM:", p)
