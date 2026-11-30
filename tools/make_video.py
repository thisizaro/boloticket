#!/usr/bin/env python
"""Build the BoloTicket demo video (1280x720 mp4, about two minutes).

Run with the project venv (playwright, edge-tts, imageio-ffmpeg are installed there):

  "D:/sem 8/hackos_scaler/.tools/venv/Scripts/python.exe" tools/make_video.py [--only a,b] [--out FILE]

The app must be served first:
  "D:/sem 8/hackos_scaler/.tools/venv/Scripts/python.exe" -m http.server 3100 --directory public

What is scripted and what is real
  * Cards: designed in HTML. The narrator is a synthetic voice (edge-tts, en-IN Neerja).
  * Dialogue scenes: the real app, in demo mode, shown in a window beside a speech-bubble panel.
    - PASSENGER lines are synthetic male voices (edge-tts: Bengali, Hindi, English). They are NOT
      recognised by anything: this script types the sentence into the app with
      window.BoloTicket.say(), which feeds the real parser and dialog. The microphone is not used.
    - MACHINE lines are the app's own pre-made reply clips (female voices), played by the app and
      mixed in at the moments the app started them.
    - Every dialogue scene carries the label "Simulated passenger voice. Real app, scripted input."
  * Nothing in the video says or shows live recognition.

Only one headless Chrome runs at a time. Temporary files stay in .tools/video.
"""
import argparse
import asyncio
import base64
import hashlib
import re
import subprocess
import time
from pathlib import Path

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = Path(r"D:\sem 8\hackos_scaler")
WORK = ROOT / ".tools" / "video"
PUBLIC = ROOT / "boloticket" / "public"
OUT = ROOT / "BoloTicket-demo.mp4"
BASE = "http://localhost:3100/?demo=1"

W, H, FPS = 1280, 720, 30
NARRATOR = "en-IN-NeerjaExpressiveNeural"
PASSENGER = {"bn": "bn-IN-BashkarNeural", "hi": "hi-IN-MadhurNeural", "en": "en-IN-PrabhatNeural"}

LABEL = "Simulated passenger voice. Real app, scripted input."

# how the narrator should say things (captions keep the normal spelling)
SAY_AS = {
    "BoloTicket": "Bolo Ticket",
    "Sealdah": "Shealdah",
    "Barasat": "Barasaat",
    "AllThingsGo": "All Things Go",
    "CRIS": "C R I S",
    "78": "seventy eight",
    "Vertex AI": "Vertex A I",
}

# sentences fed to the app (what a recogniser would hand over) and their English subtitles
BN_ORDER = "বারাসাত দুটো রিটার্ন টিকিট"
BN_YES = "হ্যাঁ"
HI_ORDER = "बारासात के दो रिटर्न टिकट"
HI_CORR = "नहीं, तीन टिकट"
HI_YES = "हाँ"
EN_Q = "Which platform for Barasat?"

# ---------------------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------------------
NL = chr(10)


def ff(*args):
    r = subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", *map(str, args)],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("ffmpeg failed: " + " ".join(map(str, args))[:400] + NL + r.stderr[-1500:])


def probe(path):
    r = subprocess.run([FF, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return (int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])) if m else 0.0


def tts_text(s, voice):
    if voice.startswith("en-"):
        for k, v in SAY_AS.items():
            s = s.replace(k, v)
    return s


def speak_file(text, voice, rate="+10%"):
    """Synthesise one line (cached). Returns (path, seconds)."""
    import edge_tts
    d = WORK / "narr"
    d.mkdir(parents=True, exist_ok=True)
    t = tts_text(text, voice)
    p = d / (hashlib.md5((voice + rate + t).encode()).hexdigest()[:12] + ".mp3")
    if not p.exists():
        asyncio.run(edge_tts.Communicate(t, voice, rate=rate).save(str(p)))
    return p, probe(p)


def narrate(text):
    return speak_file(text, NARRATOR, "+8%")


ENC_V = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS)]
ENC_A = ["-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2"]

# ---------------------------------------------------------------------------------------
# card design
# ---------------------------------------------------------------------------------------

CSS = """
:root{--ink:#0B2A5B;--deep:#071d40;--sig:#FFC629;--paper:#FFF8E7;--muted:#9fb3d6;--line:#31528c;--go:#2BB673}
*{box-sizing:border-box;margin:0}
html,body{width:1280px;height:720px;overflow:hidden}
body{background:var(--ink);color:var(--paper);position:relative;
 font-family:"Segoe UI","Nirmala UI","Noto Sans Bengali","Noto Sans Devanagari",sans-serif}
.head{font-family:"Segoe UI Black","Segoe UI",sans-serif;font-weight:900;letter-spacing:-2px;line-height:1}
.stripe{position:absolute;left:0;right:0;top:0;height:16px;
 background:repeating-linear-gradient(-45deg,var(--sig) 0 24px,var(--deep) 24px 48px)}
.stage{position:absolute;left:70px;right:70px;top:56px;bottom:190px;display:flex;flex-direction:column;justify-content:center}
.cap{position:absolute;left:0;right:0;bottom:0;height:170px;background:var(--deep);border-top:6px solid var(--sig);
 padding:0 70px;display:flex;flex-direction:column;justify-content:center}
.cap p{font-size:38px;font-weight:700;line-height:1.22}
.cap p.long{font-size:31px}
.cap .lab{color:var(--sig);font-size:21px;font-weight:700;letter-spacing:.5px;margin-bottom:6px}
.y{color:var(--sig)}
.kicker{font-size:28px;font-weight:700;letter-spacing:5px;color:var(--sig);margin-bottom:18px}
.sub{font-size:44px;font-weight:600;line-height:1.2;color:var(--paper)}
.muted{color:var(--muted)}
.pop{animation:pop .55s cubic-bezier(.2,1.5,.4,1) both;animation-delay:var(--d,0s)}
.fade{animation:fade .6s ease-out both;animation-delay:var(--d,0s)}
@keyframes pop{from{opacity:0;transform:translateY(46px) scale(.88)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
.wipe{position:absolute;inset:0;background:var(--sig);z-index:50;animation:wipe .6s cubic-bezier(.75,0,.25,1) both}
.wipe::after{content:"";position:absolute;top:0;bottom:0;left:-120px;width:120px;background:var(--deep)}
@keyframes wipe{from{transform:translateX(0)}to{transform:translateX(112%)}}
.row{display:flex;gap:22px}
.chip{background:var(--deep);border:3px solid var(--line);border-radius:22px;padding:22px 24px;flex:1}
.chip .n{font-family:"Segoe UI Black","Segoe UI";font-size:56px;color:var(--sig);line-height:1}
.chip .t{font-size:30px;font-weight:700;margin-top:10px;line-height:1.15}
.chip .d{font-size:22px;color:var(--muted);margin-top:8px;line-height:1.2}
.big-card{flex:1;background:var(--paper);color:var(--deep);border-radius:26px;padding:34px 34px;min-height:230px;
 display:flex;flex-direction:column;justify-content:center}
.big-card b{font-size:52px;line-height:1.05;font-family:"Segoe UI Black","Segoe UI";letter-spacing:-1px}
.big-card span{font-size:28px;margin-top:12px;color:#40537a}
.or{align-self:center;font-family:"Segoe UI Black";font-size:44px;color:var(--sig)}
.logo{font-size:186px}
.pill{display:inline-block;border:3px solid var(--sig);color:var(--sig);border-radius:60px;padding:6px 30px;font-size:30px;font-weight:700;margin-right:12px}
.arrow{align-self:center;font-size:40px;color:var(--sig);font-weight:900;flex:none;margin:0 -8px}
.queue{display:flex;align-items:flex-end;gap:14px;margin-top:26px}
.fig{width:54px;flex:none}
.fig i{display:block;width:32px;height:32px;border-radius:50%;background:var(--paper);margin:0 auto 4px}
.fig b{display:block;width:54px;height:80px;border-radius:27px 27px 8px 8px;background:var(--line)}
.fig.hot b{background:var(--sig)}
.counter{background:var(--paper);color:var(--deep);border-radius:16px;padding:14px 22px;font-family:"Segoe UI Black";font-size:30px;line-height:1.05;margin-left:10px;flex:none;text-align:center}
.col{flex:1;border-radius:24px;padding:24px 30px}
.col h3{font-family:"Segoe UI Black","Segoe UI";font-size:40px;margin-bottom:14px;letter-spacing:-1px}
.col li{list-style:none;font-size:27px;font-weight:600;line-height:1.2;margin:10px 0;padding-left:40px;position:relative}
.col li::before{position:absolute;left:0;font-weight:900}
.real{background:var(--deep);border:3px solid var(--go)}
.real h3{color:var(--go)}
.real li::before{content:"\\2713";color:var(--go)}
.simu{background:var(--deep);border:3px solid var(--sig)}
.simu h3{color:var(--sig)}
.simu li::before{content:"\\25C7";color:var(--sig)}
.tag{display:inline-block;background:var(--sig);color:var(--deep);font-family:"Segoe UI Black";font-size:34px;letter-spacing:4px;padding:4px 22px;border-radius:10px;margin-right:18px;vertical-align:middle}
.gc{background:var(--paper);color:var(--deep);border-radius:22px;padding:22px 24px;flex:1}
.gc .t{font-family:"Segoe UI Black","Segoe UI";font-size:32px;line-height:1.05}
.gc .d{font-size:23px;margin-top:8px;color:#40537a;line-height:1.2}
.need{margin-top:20px;background:var(--sig);color:var(--deep);border-radius:18px;padding:16px 26px;font-size:30px;font-weight:800}
"""

MIC_SVG = ('<svg viewBox="0 0 24 24"><path d="M12 15a4 4 0 0 0 4-4V6a4 4 0 0 0-8 0v5a4 4 0 0 0 4 4Z"/>'
           '<path d="M5 11a7 7 0 0 0 14 0M12 18v4"/></svg>')


def page(body, cap, label=None):
    labdiv = f'<div class="lab">{label}</div>' if label else ""
    cls = ' class="long"' if cap and len(re.sub("<[^>]+>", "", cap)) > 92 else ""
    capdiv = f'<div class="cap">{labdiv}<p{cls}>{cap}</p></div>' if cap else ""
    return (f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><body><div class="stripe"></div>'
            f'<div class="stage">{body}</div>{capdiv}<div class="wipe"></div></body>')


def figs(n=13):
    out = []
    for i in range(n):
        hot = " hot" if i in (3, 9) else ""
        out.append(f'<div class="fig pop{hot}" style="--d:{0.2 + i * 0.06:.2f}s"><i></i><b></b></div>')
    return "".join(out)


# Each beat: (key, body html, caption html, narration text, label or None)
CARD_SCENES = {
    "hook": [
        ("h1",
         '<div class="kicker pop">SEALDAH &middot; HOWRAH</div>'
         '<div class="head pop" style="font-size:84px;--d:.15s">Many still queue<br><span class="y">at the counter.</span></div>'
         '<div class="queue">' + figs() + '<div class="counter pop" style="--d:1.0s">TICKET<br>COUNTER</div></div>',
         "At Sealdah and Howrah, many passengers still queue at the counter.",
         "At Sealdah and Howrah, many passengers still queue at the counter.", None),
        ("h2",
         '<div class="head pop" style="font-size:72px;margin-bottom:30px">The machine means <span class="y">tapping</span><br>through screen after screen</div>'
         '<div class="row">'
         '<div class="chip pop" style="--d:.25s"><div class="n">1</div><div class="t">Find the destination in a list</div></div>'
         '<div class="chip pop" style="--d:.45s"><div class="n">2</div><div class="t">Pick the ticket type</div></div>'
         '<div class="chip pop" style="--d:.65s"><div class="n">3</div><div class="t">Set how many</div></div>'
         '<div class="chip pop" style="--d:.85s"><div class="n">4</div><div class="t">Single or return</div></div>'
         '</div>',
         "The ticket machine means tapping through screen after screen, <span class='y'>even in Bengali or Hindi</span>.",
         "The ticket machine means tapping through screen after screen, even in Bengali or Hindi.", None),
        ("h3",
         '<div class="row" style="align-items:stretch">'
         '<div class="big-card pop" style="--d:.1s"><b>Stand in the queue</b><span>for every journey</span></div>'
         '<div class="or fade" style="--d:.5s">or</div>'
         '<div class="big-card pop" style="--d:.35s"><b>Pay a facilitator</b><span>to work the machine for you</span></div>'
         '</div>'
         '<div class="sub fade muted" style="--d:.7s;margin-top:30px;font-size:36px">Railways runs a facilitator scheme for exactly this.</div>',
         "So people pay a facilitator to work it. <span class='y'>Railways runs a facilitator scheme for exactly this.</span>",
         "So people pay a facilitator to work it. Railways runs a facilitator scheme for exactly this.", None),
    ],
    "idea": [
        ("i1",
         '<div class="head logo pop"><span class="y">Bolo</span>Ticket</div>'
         '<div class="sub pop" style="--d:.3s;margin-top:16px">Say where you are going.</div>'
         '<div style="margin-top:34px"><span class="pill fade" style="--d:.7s">Say it</span><span class="pill fade" style="--d:.85s">Hear the fare</span>'
         '<span class="pill fade" style="--d:1.0s">Say yes</span><span class="pill fade" style="--d:1.15s">Take the ticket</span></div>',
         "BoloTicket: say where you are going, hear the fare, say yes, take the ticket.",
         "BoloTicket. Say where you are going. Hear the fare. Say yes. Take the ticket.", None),
    ],
    "how": [
        ("how1",
         '<div class="kicker pop">HOW IT WORKS</div>'
         '<div class="row" style="align-items:stretch">'
         '<div class="chip pop" style="--d:.1s"><div class="n">1</div><div class="t">The browser hears you</div><div class="d">Speech recognition in Chrome</div></div>'
         '<div class="arrow fade" style="--d:.3s">&rsaquo;</div>'
         '<div class="chip pop" style="--d:.3s"><div class="n">2</div><div class="t">Plain rules understand</div><div class="d">Language, destination, count, single or return</div></div>'
         '<div class="arrow fade" style="--d:.5s">&rsaquo;</div>'
         '<div class="chip pop" style="--d:.5s"><div class="n">3</div><div class="t">Fare lookup</div><div class="d">78 stations, indicative fares</div></div>'
         '<div class="arrow fade" style="--d:.7s">&rsaquo;</div>'
         '<div class="chip pop" style="--d:.7s"><div class="n">4</div><div class="t">It answers aloud</div><div class="d">Pre-made clips in your language</div></div>'
         '</div>'
         '<div class="sub fade" style="--d:1.1s;margin-top:30px;font-size:34px"><span class="y">No keys.</span> No build step. One command: docker compose up.</div>',
         "The browser hears you. Plain rules find language, destination, count and trip type. It looks up the fare across 78 stations and answers aloud in your language.",
         "How it works. The browser hears you. Plain rules find the language, destination, number of tickets, and single or return. "
         "It looks up the fare across 78 stations, and answers aloud in your language.", None),
    ],
    "proto": [
        ("p1",
         '<div class="head pop" style="font-size:58px;margin-bottom:20px">A <span class="y">working prototype</span> for the selection round</div>'
         '<div class="row" style="align-items:stretch">'
         '<div class="col real pop" style="--d:.2s"><h3>REAL</h3><ul>'
         '<li>The whole conversation, in three languages</li><li>Corrections by voice</li><li>Understanding by rules, 78 stations</li>'
         '<li>Spoken replies, pre-made clips</li></ul></div>'
         '<div class="col simu pop" style="--d:.45s"><h3>SIMULATED</h3><ul>'
         '<li>Payment, and the ticket (marked SAMPLE)</li><li>Fares are indicative, platforms are sample data</li>'
         '<li>The passenger voice in this video</li><li>Recognition needs Chrome and internet</li></ul></div></div>',
         "A working prototype for the selection round. Real: the conversation, in three languages, with corrections. Simulated: payment, the ticket, and the passenger voice in this video.",
         "This is a working prototype for the selection round. Real: the conversation, in three languages, with corrections. "
         "Simulated: payment, the ticket, and the passenger voice in this video.", LABEL),
    ],
    "plan": [
        ("pl1",
         '<div class="head pop" style="font-size:60px;margin-bottom:22px"><span class="tag">PLAN</span>At the finale, on <span class="y">Google Cloud</span></div>'
         '<div class="row" style="align-items:stretch">'
         '<div class="gc pop" style="--d:.2s"><div class="t">Speech-to-Text and Vertex AI</div><div class="d">Understand what the passenger says</div></div>'
         '<div class="gc pop" style="--d:.4s"><div class="t">Cloud Text-to-Speech</div><div class="d">Speak the replies</div></div>'
         '<div class="gc pop" style="--d:.6s"><div class="t">Cloud Run</div><div class="d">Host the kiosk</div></div></div>'
         '<div class="need fade" style="--d:1.0s">The integration we need: real fares from CRIS</div>',
         "<span class='y'>The plan:</span> Speech-to-Text and Vertex AI to understand, Cloud Text-to-Speech to reply, Cloud Run to host. We need real fares from CRIS.",
         "At the finale, the plan is to build on Google Cloud. Speech-to-Text and Vertex AI to understand, Cloud Text-to-Speech to reply, "
         "and Cloud Run to host it. The integration we need is real fares from CRIS.", "PLAN: not built yet"),
    ],
    "close": [
        ("c1",
         '<div class="head logo pop" style="text-align:center"><span class="y">Bolo</span>Ticket</div>'
         '<div class="sub pop" style="--d:.35s;text-align:center;margin-top:18px;font-size:58px">Say where you are going.</div>'
         '<div class="fade" style="--d:.9s;text-align:center;margin-top:36px;font-size:32px;letter-spacing:3px;color:var(--muted);font-weight:700">TEAM ALLTHINGSGO &nbsp;&middot;&nbsp; INDIA RUNS ON VOICE</div>',
         "BoloTicket. Say where you are going.",
         "BoloTicket. Say where you are going.", None),
    ],
}

SCENE_ORDER = ["hook", "idea", "bn", "hi", "en", "how", "proto", "plan", "close"]
TAIL = {"close": 1.4, "plan": 0.4, "proto": 0.4}  # extra hold after narration of last beat


async def render_cards(wanted):
    """One headless Chrome, sequential screenshots. Writes WORK/cards/<beat>/NNN.png and last.png."""
    from playwright.async_api import async_playwright
    out = WORK / "cards"
    todo = [k for k in wanted if k in CARD_SCENES]
    if not todo:
        return
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        try:
            pg = await b.new_page(viewport={"width": W, "height": H})
            for scene in todo:
                for key, body, cap, _, label in CARD_SCENES[scene]:
                    d = out / key
                    d.mkdir(parents=True, exist_ok=True)
                    for f in d.glob("*.png"):
                        f.unlink()
                    await pg.set_content(page(body, cap, label), wait_until="load")
                    await pg.evaluate("document.fonts.ready")
                    n = 0
                    for i in range(0, int(1.4 * FPS) + 1):
                        t = i * 1000 / FPS
                        await pg.evaluate("t=>document.getAnimations().forEach(a=>{a.pause();a.currentTime=t})", t)
                        await pg.screenshot(path=str(d / f"{i:03d}.png"))
                        n += 1
                    (d / "last.png").write_bytes((d / f"{n-1:03d}.png").read_bytes())
        finally:
            await b.close()


def build_card_scene(scene):
    outs = []
    beats = CARD_SCENES[scene]
    for key, _, _, narr, _ in beats:
        d = WORK / "cards" / key
        n_intro = len(list(d.glob("[0-9][0-9][0-9].png")))
        mp3, nd = narrate(narr)
        lead = 0.25
        tail = 0.35 + (TAIL.get(scene, 0) if key == beats[-1][0] else 0)
        total = lead + nd + tail
        hold = max(total - n_intro / FPS, 0.1)
        v = WORK / f"beat_{key}.mp4"
        fade = ""
        if scene == "close" and key == beats[-1][0]:
            fade = f",fade=t=out:st={total-0.7:.2f}:d=0.7:color=0B2A5B"
        ff("-framerate", FPS, "-i", d / "%03d.png",
           "-loop", "1", "-framerate", FPS, "-t", f"{hold:.3f}", "-i", d / "last.png",
           "-i", mp3,
           "-filter_complex",
           f"[0:v][1:v]concat=n=2:v=1:a=0,format=yuv420p{fade}[v];"
           f"[2:a]adelay={int(lead*1000)}|{int(lead*1000)},apad,aresample=44100,aformat=channel_layouts=stereo[a]",
           "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}", *ENC_V, *ENC_A, v)
        outs.append(v)
    return outs


# ---------------------------------------------------------------------------------------
# dialogue scenes: the real app in a window, a bubble panel beside it
# ---------------------------------------------------------------------------------------

# step vocabulary
#   ("narr", text)                      narrator line (caption in the bottom band)
#   ("click", selector)                 click inside the app
#   ("pass", lang, sentence, subtitle)  passenger speaks (synthetic voice), then the sentence is fed to the app
#   ("mach", max_seconds)               the machine answers: bubble + the app's own clips (cut after max_seconds)
#   ("wait", seconds)
DIALOGUES = {
    "bn": [
        ("narr", "Bengali, start to finish."),
        ("click", "[data-lang=bn]"),
        ("click", "#talk"),
        ("mach", 3),
        ("pass", "bn", BN_ORDER, "Barasat, two return tickets."),
        ("mach", 12),
        ("pass", "bn", BN_YES, "Yes."),
        ("mach", 2.4),
        ("click", "#pay-done"),
        ("mach", 3),
        ("wait", 1.0),
    ],
    "hi": [
        ("narr", "Hindi, with a change of mind."),
        ("click", "[data-lang=hi]"),
        ("click", "#talk"),
        ("mach", 1.0),
        ("pass", "hi", HI_ORDER, "Barasat, two return tickets."),
        ("mach", 6.4),
        ("pass", "hi", HI_CORR, "No, three tickets."),
        ("mach", 7.0),
        ("pass", "hi", HI_YES, "Yes."),
        ("mach", 1.8),
        ("click", "#pay-done"),
        ("mach", 3),
        ("wait", 1.0),
    ],
    "en": [
        ("narr", "And a question, in English."),
        ("click", "[data-lang=en]"),
        ("click", "#talk"),
        ("mach", 1.0),
        ("pass", "en", EN_Q, "Which platform for Barasat?"),
        ("mach", 7),
        ("wait", 0.8),
    ],
}

HOOK_JS = """
window.__plays=[];
const _p=HTMLMediaElement.prototype.play;
HTMLMediaElement.prototype.play=function(){
  try{window.__plays.push({src:this.currentSrc||this.src,t:performance.timeOrigin+performance.now()});}catch(e){}
  return _p.apply(this,arguments)};
"""

HOST_HTML = """<!doctype html><meta charset="utf-8"><style>
:root{--ink:#0B2A5B;--deep:#071d40;--sig:#FFC629;--paper:#FFF8E7;--muted:#9fb3d6;--line:#31528c}
*{box-sizing:border-box;margin:0}
html,body{width:1280px;height:720px;overflow:hidden}
body{background:var(--ink);color:var(--paper);position:relative;font-family:"Segoe UI","Nirmala UI",sans-serif}
.stripe{position:absolute;left:0;right:0;top:0;height:16px;background:repeating-linear-gradient(-45deg,var(--sig) 0 24px,var(--deep) 24px 48px)}
#app{position:absolute;left:30px;top:38px;width:770px;height:548px;border-radius:18px;overflow:hidden;outline:4px solid var(--sig);
 background:var(--ink);transform:translateX(-880px);transition:transform .75s cubic-bezier(.2,.9,.2,1)}
#app iframe{width:1100px;height:783px;border:0;transform:scale(.7);transform-origin:0 0}
#panel{position:absolute;left:826px;top:38px;width:424px;height:548px;transform:translateX(520px);transition:transform .75s cubic-bezier(.2,.9,.2,1) .12s}
.in #app,.in #panel{transform:none}
.out #app{transform:translateX(-880px);transition:transform .55s cubic-bezier(.7,0,.8,.3)}
.out #panel{transform:translateX(520px);transition:transform .55s cubic-bezier(.7,0,.8,.3)}
#bubbles{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:flex-end;gap:12px;overflow:hidden;
 -webkit-mask-image:linear-gradient(to bottom,transparent 0,#000 40px)}
.b{flex:none;border-radius:22px;padding:10px 18px 12px;max-width:94%;color:var(--deep);animation:pop .4s cubic-bezier(.2,1.5,.4,1) both;transition:opacity .4s}
.b.old{opacity:.5}
.b.p{background:var(--paper);align-self:flex-start;border-bottom-left-radius:6px}
.b.m{background:var(--sig);align-self:flex-end;border-bottom-right-radius:6px}
.who{font-size:13px;font-weight:800;letter-spacing:2px;opacity:.65}
.t{font-size:23px;font-weight:700;line-height:1.22}
.s{font-size:17px;line-height:1.2;margin-top:4px;font-weight:600;color:#33476f}
@keyframes pop{from{opacity:0;transform:translateY(30px) scale(.9)}to{opacity:1;transform:none}}
#band{position:absolute;left:0;right:0;bottom:0;height:120px;background:var(--deep);border-top:6px solid var(--sig);padding:12px 40px 0}
#lab{color:var(--sig);font-size:21px;font-weight:700;letter-spacing:.4px}
#cap{font-size:34px;font-weight:700;line-height:1.2;margin-top:6px}
</style><body><div class="stripe"></div>
<div id="app"><iframe src="__URL__"></iframe></div>
<div id="panel"><div id="bubbles"></div></div>
<div id="band"><div id="lab">__LABEL__</div><div id="cap"></div></div>
<script>
window.addB=(side,who,text,sub)=>{const c=document.getElementById('bubbles');
 c.querySelectorAll('.b').forEach(e=>e.classList.add('old'));
 const d=document.createElement('div');d.className='b '+side;
 d.innerHTML='<div class="who"></div><div class="t"></div><div class="s"></div>';
 d.children[0].textContent=who;d.children[1].textContent=text;d.children[2].textContent=sub;c.appendChild(d);};
window.setCap=t=>{document.getElementById('cap').textContent=t};
</script>"""


def clip_file(url):
    rel = re.sub(r"^https?://[^/]+/", "", url).split("?")[0].lstrip("/")
    return PUBLIC / rel


def gloss(urls):
    """English subtitle for the app's own clips, built from the clip names."""
    keys = []
    for u in urls:
        m = re.search(r"audio/(\w+)/(\w+)\.mp3", u)
        if m:
            keys.append(m[2])
    parts, tail = [], []
    platform = None
    for k in keys:
        mm = re.match(r"tickets_(\d+)_(single|return)$", k)
        if k.startswith("station_"):
            parts.append(k[8:].replace("_", " ").title())
        elif mm:
            parts.append(f"{mm[1]} {mm[2]} ticket{'s' if mm[1] != '1' else ''}")
        elif re.match(r"fare_\d+$", k):
            parts.append(f"{k[5:]} rupees in all")
        elif k == "shall_i_print":
            tail.append("Shall I print it?")
        elif k == "greet":
            tail.append("Where do you want to go?")
        elif k == "pay":
            tail.append("Please pay by UPI now.")
        elif k == "thanks":
            tail.append("Please take your ticket. Thank you.")
        elif k == "platform_is":
            platform = ""
        elif re.match(r"platform_\d+$", k):
            platform = k[9:]
        elif k == "ask_count":
            tail.append("How many tickets?")
        elif k == "ask_journey":
            tail.append("Single or return?")
        elif k == "ask_dest":
            tail.append("Where to?")
        elif k == "cancelled":
            tail.append("Cancelled.")
        elif k == "unknown_station":
            tail.append("Sorry, I do not know that station.")
        elif k.startswith("origin_"):
            parts.append("from " + k[7:].title())
        else:
            print("  (no gloss for clip)", k)
    if platform is not None:
        return (parts[0] + ": " if parts else "") + "your train leaves from platform " + platform + "."
    text = ", ".join(parts)
    if text and tail:
        text += ". "
    return (text + " ".join(tail)).strip()


async def record_dialogue(scene, steps):
    """Drive the host page in real time; capture with the DevTools screencast (no video codec needed)."""
    from playwright.async_api import async_playwright
    vdir = WORK / "rec" / scene
    vdir.mkdir(parents=True, exist_ok=True)
    for f in vdir.glob("*.jpg"):
        f.unlink()
    frames, events = [], []
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True,
                                    args=["--autoplay-policy=no-user-gesture-required"])
        try:
            ctx = await b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
            await ctx.add_init_script(HOOK_JS)
            pg = await ctx.new_page()
            await pg.set_content(HOST_HTML.replace("__URL__", BASE).replace("__LABEL__", LABEL), wait_until="load")
            fr = None
            for _ in range(60):
                fr = next((f for f in pg.frames if f != pg.main_frame and f.url.startswith("http")), None)
                if fr:
                    break
                await asyncio.sleep(0.25)
            await fr.wait_for_function("!!(window.BoloTicket && window.BoloTicket.say)", timeout=20000)
            await asyncio.sleep(0.5)
            cdp = await ctx.new_cdp_session(pg)

            def on_frame(ev):
                ts = ev["metadata"].get("timestamp") or time.time()
                path = vdir / f"{len(frames):05d}.jpg"
                path.write_bytes(base64.b64decode(ev["data"]))
                frames.append((ts, path))
                asyncio.ensure_future(cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]}))

            cdp.on("Page.screencastFrame", on_frame)
            await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92,
                                                    "maxWidth": W, "maxHeight": H, "everyNthFrame": 1})
            await asyncio.sleep(0.25)
            origin = frames[0][0] if frames else time.time()
            await pg.evaluate("document.body.classList.add('in')")  # slide in
            await asyncio.sleep(0.8)

            mark = 0

            async def plays():
                return await fr.evaluate("window.__plays")

            for st in steps:
                op = st[0]
                if op == "narr":
                    mp3, d = narrate(st[1])
                    await pg.evaluate("t=>setCap(t)", st[1])
                    events.append((time.time() + 0.05, mp3, "narr"))
                    await asyncio.sleep(d + 0.3)
                    await pg.evaluate("setCap('')")
                elif op == "click":
                    events.append((time.time(), None, "cut"))
                    mark = len(await plays())
                    await fr.click(st[1])
                elif op == "wait":
                    await asyncio.sleep(st[1])
                elif op == "pass":
                    _, lang, text, sub = st
                    mp3, d = speak_file(text, PASSENGER[lang], "+0%")
                    await pg.evaluate("a=>addB('p','PASSENGER (simulated voice)',a[0],a[1])", [text, sub])
                    events.append((time.time(), None, "cut"))  # the machine stops talking when the passenger speaks
                    events.append((time.time() + 0.05, mp3, "pass"))
                    await asyncio.sleep(d + 0.3)
                    events.append((time.time(), None, "cut"))
                    mark = len(await plays())
                    await fr.evaluate("t=>window.BoloTicket.say(t)", text)
                elif op == "mach":
                    limit = st[1]
                    await asyncio.sleep(0.45)
                    urls = await fr.evaluate("window.BoloTicket.lastClips()")
                    pl = (await plays())[mark:]
                    durs = [probe(clip_file(u)) for u in urls]
                    kept, acc = [], 0.0
                    for u, dd in zip(urls, durs):
                        if acc >= limit - 0.05:
                            break
                        kept.append(u)
                        acc += dd
                    reply = (await fr.evaluate("(document.getElementById('reply')||{}).textContent||''")).strip()
                    sub = gloss(kept)
                    if reply or sub:
                        await pg.evaluate("a=>addB('m',\"MACHINE (the app's own voice clips)\",a[0],a[1])", [reply or "...", sub])
                    start = None
                    for pp in pl:
                        t = pp["t"] / 1000
                        if start is None:
                            start = t
                        events.append((t, clip_file(pp["src"]), "clip"))
                    if start is None:
                        start = time.time() - 0.45
                        cur = start
                        for u, dd in zip(urls, durs):
                            events.append((cur, clip_file(u), "clip"))
                            cur += dd
                    end_at = start + min(acc, limit) + 0.15
                    await asyncio.sleep(max(end_at - time.time(), 0.0))
            await asyncio.sleep(0.3)
            await pg.evaluate("document.body.classList.remove('in');document.body.classList.add('out')")
            await asyncio.sleep(0.75)
            t_end = time.time()
            await cdp.send("Page.stopScreencast")
            await ctx.close()
        finally:
            await b.close()
    return frames, origin, t_end, events


def build_dialogue(scene, frames, origin, t_end, events):
    dur = t_end - origin
    out = WORK / f"ui_{scene}.mp4"
    lst = WORK / f"frames_{scene}.txt"
    rows = []
    for i, (ts, path) in enumerate(frames):
        nxt = frames[i + 1][0] if i + 1 < len(frames) else t_end
        rows.append(f"file '{Path(path).as_posix()}'" + NL + f"duration {max(nxt - max(ts, origin), 0.001):.4f}" + NL)
    rows.append(f"file '{Path(frames[-1][1]).as_posix()}'" + NL)
    lst.write_text("".join(rows), encoding="utf-8")
    inputs = ["-f", "concat", "-safe", "0", "-i", lst]
    chains, labels = [], []
    k = 1
    cuts = sorted(t for t, _, kind in events if kind == "cut")
    for t, path, kind in events:
        if kind == "cut":
            continue
        if not Path(path).exists():
            print("  (missing audio, skipped)", path)
            continue
        ms = max(int((t - origin) * 1000), 0)
        full = probe(path)
        trim = ""
        if kind == "clip":
            nxt = [c for c in cuts if c > t - 0.02]
            if nxt:
                gap = nxt[0] - t
                if gap < 0.18:
                    continue  # started right as it was cut off: inaudible
                if gap < full - 0.05:
                    trim = f"atrim=end={gap:.3f},afade=t=out:st={max(gap-0.08,0):.3f}:d=0.08,"
        inputs += ["-i", path]
        gain = {"narr": 1.0, "pass": 1.0, "clip": 1.5}[kind]
        chains.append(f"[{k}:a]{trim}aresample=44100,aformat=channel_layouts=stereo,volume={gain},adelay={ms}|{ms}[a{k}]")
        labels.append(f"[a{k}]")
        k += 1
    if labels:
        fc = ";".join(chains) + ";" + "".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,apad[a]"
    else:
        fc = "anullsrc=r=44100:cl=stereo[a]"
    ff(*inputs, "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
       "-vf", f"scale={W}:{H},fps={FPS},format=yuv420p", "-t", f"{dur:.3f}", *ENC_V, *ENC_A, out)
    return out


# ---------------------------------------------------------------------------------------
# bed (very quiet synthesised pad) and final assembly
# ---------------------------------------------------------------------------------------


def add_bed(src, dst):
    dur = probe(src)
    notes = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63)]
    ch1 = "+".join(f"sin(2*PI*{f}*t)" for f in notes[0])
    ch2 = "+".join(f"sin(2*PI*{f}*t)" for f in notes[1])
    gate = "if(lt(mod(t,12),6),1,0)"
    sig = f"({gate}*({ch1})+(1-{gate})*({ch2}))/3*0.5"
    pulse = "(0.55+0.45*pow(abs(sin(PI*t*95/60)),6))"
    fc = (f"aevalsrc='{sig}*{pulse}':s=44100:d={dur:.2f}:c=stereo[bed0];"
          f"[bed0]volume=0.05,afade=t=in:d=1.5,afade=t=out:st={dur-2:.2f}:d=2[bed];"
          f"[0:a][bed]amix=inputs=2:normalize=0:duration=first[mx];[mx]loudnorm=I=-16:TP=-1.5:LRA=11[a]")
    ff("-i", src, "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", *ENC_A, dst)


def concat(parts, dst):
    lst = WORK / "list.txt"
    lst.write_text("".join(f"file '{Path(p).as_posix()}'" + NL for p in parts), encoding="utf-8")
    ff("-f", "concat", "-safe", "0", "-i", lst, *ENC_V, *ENC_A, "-movflags", "+faststart", dst)


def main():
    global BASE
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--only")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--no-bed", action="store_true")
    a = ap.parse_args()
    BASE = a.base
    WORK.mkdir(parents=True, exist_ok=True)
    wanted = a.only.split(",") if a.only else list(SCENE_ORDER)

    t = time.time()
    asyncio.run(render_cards(wanted))
    print(f"cards rendered {time.time()-t:.0f}s")
    for scene in SCENE_ORDER:
        if scene in CARD_SCENES and scene in wanted:
            build_card_scene(scene)
    for scene in DIALOGUES:
        if scene in wanted:
            print("recording", scene)
            for st in DIALOGUES[scene]:  # synthesise every voice first so the recorder never waits on the network
                if st[0] == "narr":
                    narrate(st[1])
                elif st[0] == "pass":
                    speak_file(st[2], PASSENGER[st[1]], "+0%")
            fr, org, te, ev = asyncio.run(record_dialogue(scene, DIALOGUES[scene]))
            build_dialogue(scene, fr, org, te, ev)

    parts, cursor = [], 0.0
    for scene in SCENE_ORDER:
        if scene in CARD_SCENES:
            files = [WORK / f"beat_{k}.mp4" for k, *_ in CARD_SCENES[scene]]
        else:
            files = [WORK / f"ui_{scene}.mp4"]
        for f in files:
            if not f.exists():
                raise SystemExit(f"missing {f}; run without --only first")
            print(f"  {f.name:14s} starts {cursor:6.1f}s  len {probe(f):5.1f}s")
            cursor += probe(f)
            parts.append(f)
    raw = WORK / "joined.mp4"
    concat(parts, raw)
    out = Path(a.out)
    if a.no_bed:
        ff("-i", raw, "-c", "copy", "-movflags", "+faststart", out)
    else:
        tmp = WORK / "with_bed.mp4"
        add_bed(raw, tmp)
        ff("-i", tmp, "-c", "copy", "-movflags", "+faststart", out)
    d = probe(out)
    print(f"wrote {out}  {d:.1f}s  ({int(d//60)}:{int(d%60):02d})")


if __name__ == "__main__":
    main()
