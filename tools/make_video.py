#!/usr/bin/env python
"""Build the BoloTicket demo video (1280x720 mp4).

Run with the project venv (playwright, edge-tts, imageio-ffmpeg are installed there):

  "D:/sem 8/hackos_scaler/.tools/venv/Scripts/python.exe" tools/make_video.py [options]

Options
  --live FILE     optional real screen recording (with audio) of a person speaking to the app.
                  Without it the LIVE CLIP slot is left out and the label reads
                  "Scripted input for the demo".
  --base URL      app address (default http://localhost:3100/?demo=1)
  --stub          use a tiny stand-in page instead of the app (pipeline test only)
  --only a,b      rebuild only these scenes (hook,idea,bn,hi,live,features,limits,close)
  --out FILE      output path

What is scripted and what is live
  * Cards: designed in HTML, narration is synthetic (edge-tts), captions burned in.
  * Walkthrough scenes: the real app in demo mode. The recognised sentence is typed in by
    this script (window.BoloTicket.say), the microphone is not used. The app's own pre-made
    Bengali/Hindi reply clips are played by the app and mixed in at the moments they started.
  * Live clip: whatever file is passed with --live, used as is (scaled, loudness matched).

Only one headless Chrome runs at a time. Temporary files stay in .tools/video.
"""
import argparse
import asyncio
import hashlib
import re
import subprocess
import sys
import time
from pathlib import Path

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = Path(r"D:\sem 8\hackos_scaler")
WORK = ROOT / ".tools" / "video"
PUBLIC = ROOT / "boloticket" / "public"
OUT = ROOT / "BoloTicket-demo.mp4"

W, H, FPS = 1280, 720, 30
VOICE = "en-IN-PrabhatNeural"
UI_VIEW = {"width": W, "height": H}

LABEL_SCRIPTED = "Scripted input for the demo"
LABEL_SCRIPTED_WITH_LIVE = "Scripted input for the demo; mic recognition shown live in the live clip"

# how the narrator should say things (captions keep the normal spelling)
SAY_AS = {
    "BoloTicket": "Bolo Ticket",
    "Sealdah": "Shealdah",
    "Barasat": "Barasaat",
    "AllThingsGo": "All Things Go",
    ".env": "dot env",
}

# sentences fed to the app in demo mode (what a recogniser would hand over)
BN_ORDER = "বারাসাত দুটো রিটার্ন টিকিট"
BN_YES = "হ্যাঁ"
HI_ORDER = "बारासात के दो रिटर्न टिकट"
HI_CORR = "नहीं, तीन टिकट"
HI_YES = "हाँ"

# ---------------------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------------------


NL = chr(10)


def ff(*args):
    r = subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", *map(str, args)],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("ffmpeg failed: " + " ".join(map(str, args))[:400] + "\n" + r.stderr[-1500:])


def probe(path):
    r = subprocess.run([FF, "-hide_banner", "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    dur = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0.0
    return dur, "Audio:" in r.stderr


def tts_text(s):
    for k, v in SAY_AS.items():
        s = s.replace(k, v)
    return s


def narrate(text):
    """Synthesise one line of narration (cached). Returns (path, seconds)."""
    import edge_tts
    d = WORK / "narr"
    d.mkdir(parents=True, exist_ok=True)
    p = d / (hashlib.md5((VOICE + tts_text(text)).encode()).hexdigest()[:12] + ".mp3")
    if not p.exists():
        asyncio.run(edge_tts.Communicate(tts_text(text), VOICE, rate="+8%").save(str(p)))
    return p, probe(p)[0]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


ENC_V = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS)]
ENC_A = ["-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2"]

# ---------------------------------------------------------------------------------------
# card design
# ---------------------------------------------------------------------------------------

CSS = """
:root{--ink:#0B2A5B;--deep:#071d40;--sig:#FFC629;--paper:#FFF8E7;--muted:#9fb3d6;--line:#31528c}
*{box-sizing:border-box;margin:0}
html,body{width:1280px;height:720px;overflow:hidden}
body{background:var(--ink);color:var(--paper);position:relative;
 font-family:"Segoe UI","Nirmala UI","Noto Sans Bengali","Noto Sans Devanagari",sans-serif}
.head{font-family:"Segoe UI Black","Segoe UI",sans-serif;font-weight:900;letter-spacing:-2px;line-height:1}
.stripe{position:absolute;left:0;right:0;top:0;height:16px;
 background:repeating-linear-gradient(-45deg,var(--sig) 0 24px,var(--deep) 24px 48px)}
.stage{position:absolute;left:70px;right:70px;top:56px;bottom:190px;display:flex;flex-direction:column;justify-content:center}
.cap{position:absolute;left:0;right:0;bottom:0;height:170px;background:var(--deep);border-top:6px solid var(--sig);
 padding:0 70px;display:flex;align-items:center}
.cap p{font-size:38px;font-weight:700;line-height:1.22}
.y{color:var(--sig)}
.kicker{font-size:28px;font-weight:700;letter-spacing:5px;color:var(--sig);margin-bottom:18px}
.sub{font-size:44px;font-weight:600;line-height:1.2;color:var(--paper)}
.muted{color:var(--muted)}
.pop{animation:pop .55s cubic-bezier(.2,1.5,.4,1) both;animation-delay:var(--d,0s)}
.fade{animation:fade .6s ease-out both;animation-delay:var(--d,0s)}
@keyframes pop{from{opacity:0;transform:translateY(46px) scale(.88)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
.row{display:flex;gap:22px}
.chip{background:var(--deep);border:3px solid var(--line);border-radius:22px;padding:22px 24px;flex:1}
.chip .n{font-family:"Segoe UI Black","Segoe UI";font-size:64px;color:var(--sig);line-height:1}
.chip .t{font-size:32px;font-weight:700;margin-top:10px;line-height:1.15}
.big-card{flex:1;background:var(--paper);color:var(--deep);border-radius:26px;padding:34px 34px;min-height:230px;
 display:flex;flex-direction:column;justify-content:center}
.big-card b{font-size:52px;line-height:1.05;font-family:"Segoe UI Black","Segoe UI";letter-spacing:-1px}
.big-card span{font-size:28px;margin-top:12px;color:#40537a}
.or{align-self:center;font-family:"Segoe UI Black";font-size:44px;color:var(--sig)}
.logo{font-size:186px}
.pill{display:inline-block;border:3px solid var(--sig);color:var(--sig);border-radius:60px;padding:6px 30px;font-size:40px;font-weight:700}
.code{background:var(--deep);border:3px solid var(--sig);border-radius:18px;padding:18px 34px;font-family:Consolas,"Cascadia Mono",monospace;
 font-size:54px;color:var(--sig);display:inline-block}
.bubble{background:var(--sig);color:var(--deep);border-radius:36px 36px 36px 8px;padding:20px 38px;font-size:60px;font-weight:800;display:inline-block}
.mic{width:130px;height:130px;border-radius:50%;background:var(--sig);display:grid;place-items:center;flex:none}
.mic svg{width:72px;height:72px;fill:none;stroke:var(--deep);stroke-width:1.8;stroke-linecap:round}
.chipchip{display:inline-block;background:var(--deep);border:3px solid var(--line);border-radius:18px;padding:10px 26px;font-size:46px;font-weight:700;margin-right:16px}
.live{position:absolute;left:36px;top:34px;background:#d6322f;color:#fff;font-weight:800;font-size:26px;letter-spacing:2px;padding:10px 22px;border-radius:12px;font-family:"Segoe UI"}
.live small{display:block;font-weight:600;letter-spacing:0;font-size:20px}
.tick{color:var(--sig);margin-right:14px}
.lim{font-size:46px;font-weight:700;line-height:1.5}
"""

MIC_SVG = ('<svg viewBox="0 0 24 24"><path d="M12 15a4 4 0 0 0 4-4V6a4 4 0 0 0-8 0v5a4 4 0 0 0 4 4Z"/>'
           '<path d="M5 11a7 7 0 0 0 14 0M12 18v4"/></svg>')


MIC_BIG = MIC_SVG.replace("<svg", '<svg style="width:110px;height:110px"')


def page(body, cap):
    capdiv = f'<div class="cap"><p>{cap}</p></div>' if cap else ""
    return (f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><body><div class="stripe"></div>'
            f'<div class="stage">{body}</div>{capdiv}</body>')


# Each beat: (key, body html, caption html, narration text)
CARD_SCENES = {
    "hook": [
        ("h1",
         '<div class="kicker pop">KOLKATA SUBURBAN STATIONS</div>'
         '<div class="head pop" style="font-size:150px;--d:.15s">Sealdah.<br><span class="y">Howrah.</span></div>',
         "At Sealdah and Howrah, ticket machines are there to <span class='y'>skip the counter queue</span>.",
         "At Sealdah and Howrah, ticket machines are there to skip the counter queue."),
        ("h2",
         '<div class="head pop" style="font-size:78px;margin-bottom:34px">Using one means <span class="y">tapping</span><br>through screen after screen</div>'
         '<div class="row">'
         '<div class="chip pop" style="--d:.25s"><div class="n">1</div><div class="t">Find the destination in a list</div></div>'
         '<div class="chip pop" style="--d:.45s"><div class="n">2</div><div class="t">Pick the ticket type</div></div>'
         '<div class="chip pop" style="--d:.65s"><div class="n">3</div><div class="t">Set how many</div></div>'
         '<div class="chip pop" style="--d:.85s"><div class="n">4</div><div class="t">Single or return</div></div>'
         '</div>',
         "But it means reading and tapping through screen after screen, <span class='y'>even in Bengali or Hindi</span>.",
         "But it means reading and tapping through screen after screen, even in Bengali or Hindi."),
        ("h3",
         '<div class="row" style="align-items:stretch">'
         '<div class="big-card pop" style="--d:.1s"><b>Stand in the counter queue</b><span>for every single journey</span></div>'
         '<div class="or fade" style="--d:.5s">or</div>'
         '<div class="big-card pop" style="--d:.35s"><b>Pay a facilitator</b><span>to work the machine for you</span></div>'
         '</div>'
         '<div class="sub fade muted" style="--d:1.0s;margin-top:34px;font-size:36px">Railways runs a facilitator scheme for exactly this.</div>',
         "So many people queue, or pay a facilitator. <span class='y'>Railways runs a facilitator scheme for exactly this.</span>",
         "So many people stand in the counter queue, or pay a facilitator to work the machine for them. "
         "Railways runs a facilitator scheme for exactly this."),
        ("h4",
         '<div class="row" style="align-items:center;gap:44px">'
         '<div class="mic pop" style="width:200px;height:200px">' + MIC_BIG + '</div>'
         '<div class="head pop" style="font-size:96px;--d:.2s">What if you could just <span class="y">say</span> where you are going?</div></div>',
         "What if you could just say where you are going?",
         "What if you could just say where you are going?"),
    ],
    "idea": [
        ("i1",
         '<div class="head logo pop"><span class="y">Bolo</span>Ticket</div>'
         '<div class="sub pop" style="--d:.3s;margin-top:20px">Say where you are going.</div>'
         '<div class="pill fade" style="--d:.7s;margin-top:34px;align-self:flex-start;font-size:32px">A voice ticket machine for Kolkata local trains</div>',
         "This is BoloTicket. A voice ticket machine for Kolkata local trains. One big button.",
         "This is BoloTicket. A voice ticket machine for Kolkata local trains. One big button."),
        ("i2",
         '<div class="row" style="margin-bottom:22px">'
         '<div class="chip pop" style="--d:.05s"><div class="n">1</div><div class="t">Press the button</div></div>'
         '<div class="chip pop" style="--d:.2s"><div class="n">2</div><div class="t">Say it in Bengali, Hindi or English</div></div>'
         '<div class="chip pop" style="--d:.35s"><div class="n">3</div><div class="t">Hear it back with the fare</div></div></div>'
         '<div class="row">'
         '<div class="chip pop" style="--d:.5s"><div class="n">4</div><div class="t">Say yes</div></div>'
         '<div class="chip pop" style="--d:.65s"><div class="n">5</div><div class="t">Pay</div></div>'
         '<div class="chip pop" style="--d:.8s;background:var(--sig);color:var(--deep);border-color:var(--sig)"><div class="n" style="color:var(--deep)">6</div><div class="t">Take the ticket</div></div></div>',
         "Press. Speak in Bengali, Hindi or English. Hear it back with the fare. Say yes. Pay. Take the ticket.",
         "Press. Speak in Bengali, Hindi or English. Hear it back with the fare. Say yes. Pay. Take the ticket."),
    ],
    "features": [
        ("f1",
         '<div class="kicker pop">LANGUAGES</div>'
         '<div class="head pop" style="font-size:130px;--d:.1s"><span class="y">Three</span> languages</div>'
         '<div style="margin-top:34px"><span class="chipchip pop" style="--d:.5s">বাংলা</span><span class="chipchip pop" style="--d:.65s">हिन्दी</span><span class="chipchip pop" style="--d:.8s">English</span></div>',
         "Bengali, Hindi and English, from one sentence.",
         "Three languages. Bengali, Hindi and English, from one sentence."),
        ("f2",
         '<div class="kicker pop">CORRECTIONS</div>'
         '<div class="head pop" style="font-size:110px;--d:.1s">Change your mind,<br><span class="y">out loud</span></div>'
         '<div style="margin-top:30px"><span class="bubble pop" style="--d:.6s">&ldquo;No, three tickets.&rdquo;</span></div>',
         "Say a correction, like <span class='y'>no, three tickets</span>, and it follows.",
         "Say a correction, like no, three tickets, and it follows."),
        ("f3",
         '<div class="kicker pop">WORKS WITHOUT KEYS</div>'
         '<div class="head pop" style="font-size:112px;--d:.1s">No keys.<br><span class="y">No .env.</span></div>'
         '<div style="margin-top:30px"><span class="code pop" style="--d:.6s">docker compose up</span></div>',
         "It starts with docker compose up. No keys, no setup file.",
         "It starts with docker compose up. No keys, no setup file."),
        ("f4",
         '<div class="kicker pop">REPLIES IN YOUR LANGUAGE</div>'
         '<div class="head pop" style="font-size:112px;--d:.1s">It talks back<br>in <span class="y">your</span> language</div>'
         '<div style="margin-top:30px"><span class="chipchip pop" style="--d:.6s">বাংলা</span><span class="chipchip pop" style="--d:.75s">हिन्दी</span><span class="chipchip pop" style="--d:.9s">English</span></div>',
         "And it speaks the answer back in the language you used.",
         "And it speaks the answer back in the language you used."),
    ],
    "live_intro": [
        ("li1",
         '<div class="kicker pop">NOW, FOR REAL</div>'
         '<div class="head pop" style="font-size:112px;--d:.1s">A real voice,<br><span class="y">the real microphone</span></div>',
         "Now the real thing: a real voice, the real microphone, and the browser's speech recognition.",
         "Now the real thing: a real voice, the real microphone, and the browser's speech recognition."),
    ],
    "limits": [
        ("l1",
         '<div class="kicker pop" style="margin-bottom:6px">PROTOTYPE, SO HONESTLY</div>'
         '<div class="head pop" style="font-size:84px;--d:.05s;margin-bottom:22px">What it is <span class="y">not</span> yet</div>'
         '<div class="lim">'
         '<div class="pop" style="--d:.4s"><span class="tick">&#9654;</span>Payment is simulated</div>'
         '<div class="pop" style="--d:.7s"><span class="tick">&#9654;</span>Fares are indicative</div>'
         '<div class="pop" style="--d:1.0s"><span class="tick">&#9654;</span>Needs Chrome and an internet connection</div></div>',
         "Payment is simulated, fares are indicative, and speech recognition needs Chrome and an internet connection.",
         "It is a prototype. Payment is simulated, fares are indicative, and speech recognition needs Chrome and an internet connection."),
    ],
    "close": [
        ("c1",
         '<div class="head logo pop" style="text-align:center"><span class="y">Bolo</span>Ticket</div>'
         '<div class="sub pop" style="--d:.35s;text-align:center;margin-top:18px;font-size:58px">Say where you are going.</div>'
         '<div class="fade" style="--d:.9s;text-align:center;margin-top:36px;font-size:32px;letter-spacing:3px;color:var(--muted);font-weight:700">TEAM ALLTHINGSGO &nbsp;·&nbsp; INDIA RUNS ON VOICE</div>',
         "BoloTicket. Say where you are going.",
         "BoloTicket. Say where you are going."),
    ],
}

SCENE_ORDER = ["hook", "idea", "bn", "hi", "live_intro", "live", "features", "limits", "close"]
TAIL = {"close": 2.2}  # extra hold after narration of last beat


async def render_cards(wanted, has_live):
    """One headless Chrome, sequential screenshots. Writes WORK/cards/<beat>/NNN.png and last.png."""
    from playwright.async_api import async_playwright
    out = WORK / "cards"
    todo = [k for k in wanted if k in CARD_SCENES]
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True)
        try:
            pg = await b.new_page(viewport={"width": W, "height": H})
            for scene in todo:
                for key, body, cap, _ in CARD_SCENES[scene]:
                    d = out / key
                    d.mkdir(parents=True, exist_ok=True)
                    for f in d.glob("*.png"):
                        f.unlink()
                    await pg.set_content(page(body, cap), wait_until="load")
                    await pg.evaluate("document.fonts.ready")
                    n = 0
                    for i in range(0, int(1.3 * FPS) + 1):
                        t = i * 1000 / FPS
                        await pg.evaluate("t=>document.getAnimations().forEach(a=>{a.pause();a.currentTime=t})", t)
                        await pg.screenshot(path=str(d / f"{i:03d}.png"))
                        n += 1
                    (d / "last.png").write_bytes((d / f"{n-1:03d}.png").read_bytes())
            if has_live and "live" in wanted:
                body = '<div class="live">LIVE CLIP<small>real microphone, recognised by the browser speech engine</small></div>'
                await pg.set_content('<!doctype html><meta charset="utf-8"><style>' + CSS +
                                     'html,body{background:transparent}</style><body style="background:transparent">' + body,
                                     wait_until="load")
                await pg.screenshot(path=str(WORK / "live_chip.png"), omit_background=True)
        finally:
            await b.close()


def build_card_scene(scene):
    """Beat videos -> list of mp4 paths."""
    outs = []
    for key, _, _, narr in CARD_SCENES[scene]:
        d = WORK / "cards" / key
        n_intro = len(list(d.glob("[0-9][0-9][0-9].png")))
        mp3, nd = narrate(narr)
        lead, tail = 0.25, 0.55 + (TAIL.get(scene, 0) if key == CARD_SCENES[scene][-1][0] else 0)
        total = lead + nd + tail
        hold = max(total - n_intro / FPS, 0.1)
        v = WORK / f"beat_{key}.mp4"
        fade = ""
        if scene == "close" and key == CARD_SCENES[scene][-1][0]:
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
# app walkthrough scenes (real app in demo mode)
# ---------------------------------------------------------------------------------------

UI_SCENES = {
    "bn": [
        ("narr", "One big button."),
        ("click", "#talk"),
        ("clips", 'The app asks in Bengali: "Where will you go?"'),
        ("narr", "Say it in Bengali: Barasat, two return tickets."),
        ("say", BN_ORDER),
        ("wait", 0.5),
        ("clips", 'It answers in Bengali: "Barasat, two return tickets, 40 rupees in all. Is that right? Shall I print?"'),
        ("narr", "Say yes."),
        ("say", BN_YES),
        ("wait", 0.4),
        ("clips", "It asks for payment. Payment is simulated."),
        ("click", "#pay-done"),
        ("narr", "The ticket prints, marked SAMPLE."),
        ("wait", 0.8),
    ],
    "hi": [
        ("narr", "Now Hindi."),
        ("click", "#talk"),
        ("clips", 'The app asks in Hindi: "Where to?"'),
        ("say", HI_ORDER),
        ("wait", 0.5),
        ("clips", 'It answers in Hindi: "Barasat, two return tickets, 40 rupees. Is that right? Shall I print?"'),
        ("narr", "Wrong number? Just say so."),
        ("say", HI_CORR),
        ("wait", 0.5),
        ("clips", 'It listens: "Barasat, three return tickets, 60 rupees. Is that right?"'),
        ("say", HI_YES),
        ("wait", 0.4),
        ("clips", "Payment is simulated."),
        ("click", "#pay-done"),
        ("wait", 2.2),
    ],
}

HOOK_JS = """
window.__plays=[];
const _p=HTMLMediaElement.prototype.play;
HTMLMediaElement.prototype.play=function(){
  try{window.__plays.push({src:this.currentSrc||this.src,t:performance.timeOrigin+performance.now()});}catch(e){}
  return _p.apply(this,arguments)};
"""

OVERLAY_JS = """
(label)=>{
 const s=document.createElement('style');
 s.textContent=`#vo-band{position:fixed;left:0;right:0;bottom:0;z-index:99999;background:#071d40;border-top:7px solid #FFC629;
   padding:10px 40px 14px;min-height:140px;font-family:"Segoe UI","Nirmala UI",sans-serif;pointer-events:none}
  #vo-label{color:#FFC629;font-size:19px;font-weight:700;letter-spacing:.5px;margin-bottom:6px}
  #vo-cap{color:#FFF8E7;font-size:34px;font-weight:700;line-height:1.2}
  #vo-cap em{color:#FFC629;font-style:normal}`;
 document.head.appendChild(s);
 const b=document.createElement('div');b.id='vo-band';
 b.innerHTML='<div id="vo-label"></div><div id="vo-cap"></div>';
 document.body.appendChild(b);
 document.getElementById('vo-label').textContent=label;
}
"""

STUB_HTML = """<!doctype html><meta charset=utf-8><title>stub</title>
<body style="background:#0B2A5B;color:#FFF8E7;font-family:Segoe UI;margin:0;padding:40px">
<h1 id=prompt>Stub app (pipeline test)</h1><button id=talk style="width:200px;height:200px;border-radius:50%;background:#FFC629">talk</button>
<p id=heard>&nbsp;</p><p id=reply></p><div id=pay hidden><button id=pay-done>pay</button></div><article id=ticket hidden>SAMPLE</article>
<script>let st='idle';
window.BoloTicket={say(t){heard.textContent=t;reply.textContent='stub reply';pay.hidden=false;st='paying'},state(){return{state:st,lang:'bn'}},lastClips(){return[]}};
document.getElementById('pay-done').onclick=()=>{ticket.hidden=false;pay.hidden=true};</script>"""


def clip_file(url):
    rel = re.sub(r"^https?://[^/]+/", "", url).split("?")[0].lstrip("/")
    return PUBLIC / rel


async def record_ui(scene, steps, base, label):
    """Drive the page in real time and capture it with the DevTools screencast (no video codec needed).
    Returns (frames, origin, t_end, events); frames = [(epoch_seconds, jpeg_path)], times in epoch seconds."""
    from playwright.async_api import async_playwright
    import base64
    vdir = WORK / "rec" / scene
    vdir.mkdir(parents=True, exist_ok=True)
    for f in vdir.glob("*.jpg"):
        f.unlink()
    frames, events = [], []
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", headless=True,
                                    args=["--autoplay-policy=no-user-gesture-required"])
        try:
            ctx = await b.new_context(viewport=UI_VIEW, device_scale_factor=1)
            await ctx.add_init_script(HOOK_JS)
            pg = await ctx.new_page()
            await pg.goto(base, wait_until="load")
            await pg.wait_for_function("!!(window.BoloTicket && window.BoloTicket.say)", timeout=15000)
            await pg.evaluate(OVERLAY_JS, label)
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
            await asyncio.sleep(0.8)
            origin = frames[0][0] if frames else time.time()

            async def caption(html):
                await pg.evaluate("h=>{document.getElementById('vo-cap').innerHTML=h}", html)

            seen_plays = 0
            for st in steps:
                op = st[0]
                if op == "narr":
                    mp3, d = narrate(st[1])
                    await caption(esc(st[1]))
                    events.append((time.time() + 0.05, mp3, "narr"))
                    await asyncio.sleep(d + 0.45)
                elif op == "click":
                    await pg.click(st[1])
                elif op == "wait":
                    await asyncio.sleep(st[1])
                elif op == "say":
                    await caption("")
                    await pg.evaluate("t=>window.BoloTicket.say(t)", st[1])
                elif op == "clips":
                    await asyncio.sleep(0.5)
                    urls = await pg.evaluate("window.BoloTicket.lastClips ? window.BoloTicket.lastClips() : []")
                    plays = await pg.evaluate("window.__plays")
                    total = sum(probe(clip_file(u))[0] for u in urls)
                    if len(st) > 1 and st[1]:
                        await caption(esc(st[1]))
                    new = plays[seen_plays:]
                    seen_plays = len(plays)
                    if new:
                        for pl in new:
                            events.append((pl["t"] / 1000, clip_file(pl["src"]), "clip"))
                    else:
                        cur = time.time() - 0.5
                        for u in urls:
                            events.append((cur, clip_file(u), "clip"))
                            cur += probe(clip_file(u))[0]
                    # wait for the reply to finish playing (the app plays clips one after another)
                    await asyncio.sleep(max(total - 0.1, 0.0) + 0.7)
            await asyncio.sleep(0.4)
            t_end = time.time()
            await cdp.send("Page.stopScreencast")
            await ctx.close()
        finally:
            await b.close()
    return frames, origin, t_end, events


def build_ui_scene(scene, frames, origin, t_end, events):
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
    for t, path, kind in events:
        if not Path(path).exists():
            print("  (missing audio, skipped)", path)
            continue
        ms = max(int((t - origin) * 1000), 0)
        inputs += ["-i", path]
        gain = 1.0 if kind == "narr" else 1.6
        chains.append(f"[{k}:a]aresample=44100,aformat=channel_layouts=stereo,volume={gain},adelay={ms}|{ms}[a{k}]")
        labels.append(f"[a{k}]")
        k += 1
    if labels:
        fc = ";".join(chains) + ";" + "".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,apad[a]"
    else:
        fc = "anullsrc=r=44100:cl=stereo[a]"
    ff(*inputs, "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
       "-vf", f"scale={W}:{H},fps={FPS},format=yuv420p", "-t", f"{dur:.3f}", *ENC_V, *ENC_A, out)
    return out


def build_live(live, lead_beat=None):
    chip = WORK / "live_chip.png"
    d, has_a = probe(live)
    cut = min(d, 40.0)
    out = WORK / "live.mp4"
    vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=0B2A5B,"
          f"fps={FPS},format=yuv420p[bg];[bg][1:v]overlay=0:0:format=auto[v]")
    af = "[0:a]aresample=44100,aformat=channel_layouts=stereo,loudnorm=I=-16:TP=-1.5:LRA=11[a]" if has_a \
        else "anullsrc=r=44100:cl=stereo[a]"
    ff("-i", live, "-i", chip, "-filter_complex", vf + ";" + af, "-map", "[v]", "-map", "[a]",
       "-t", f"{cut:.2f}", *ENC_V, *ENC_A, out)
    return out


# ---------------------------------------------------------------------------------------
# bed (very quiet synthesised pad, silent during the live clip) and final assembly
# ---------------------------------------------------------------------------------------


def add_bed(src, dst, silent_from=None, silent_to=None):
    dur, _ = probe(src)
    # two slow chords made of sine waves (Am, F), low level
    notes = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63)]
    parts, labels = [], []
    seg = 6.0
    n = int(dur / seg) + 2
    expr = "+".join(
        f"0.33*sin(2*PI*{f}*t)" for f in (220.0, 261.63, 329.63))
    # amplitude modulated chord, alternating by a slow switch between the two chords
    ch1 = "+".join(f"sin(2*PI*{f}*t)" for f in notes[0])
    ch2 = "+".join(f"sin(2*PI*{f}*t)" for f in notes[1])
    gate = "if(lt(mod(t,12),6),1,0)"
    sig = f"({gate}*({ch1})+(1-{gate})*({ch2}))/3*0.5"
    # soft pulse on every beat (95 bpm) adds some drive
    pulse = "(0.55+0.45*pow(abs(sin(PI*t*95/60)),6))"
    vol = "1"
    if silent_from is not None:
        vol = f"if(between(t,{silent_from:.2f},{silent_to:.2f}),0,1)"
    fc = (f"aevalsrc='{sig}*{pulse}':s=44100:d={dur:.2f}:c=stereo[bed0];"
          f"[bed0]volume='{vol}':eval=frame,volume=0.07,afade=t=in:d=1.5,afade=t=out:st={dur-2:.2f}:d=2[bed];"
          f"[0:a][bed]amix=inputs=2:normalize=0:duration=first[a]")
    ff("-i", src, "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", *ENC_A, dst)


def concat(parts, dst):
    lst = WORK / "list.txt"
    lst.write_text("".join(f"file '{Path(p).as_posix()}'\n" for p in parts), encoding="utf-8")
    ff("-f", "concat", "-safe", "0", "-i", lst, *ENC_V, *ENC_A, "-movflags", "+faststart", dst)


def serve_stub():
    d = WORK / "stub"
    d.mkdir(exist_ok=True)
    (d / "index.html").write_text(STUB_HTML, encoding="utf-8")
    return subprocess.Popen([sys.executable, "-m", "http.server", "3101", "--directory", str(d)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live")
    ap.add_argument("--base", default="http://localhost:3100/?demo=1")
    ap.add_argument("--stub", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--no-bed", action="store_true")
    a = ap.parse_args()

    WORK.mkdir(parents=True, exist_ok=True)
    live = Path(a.live) if a.live else None
    if live and not live.exists():
        print("live clip not found, rendering without it:", live)
        live = None
    wanted = a.only.split(",") if a.only else list(SCENE_ORDER)
    if not live:
        wanted = [w for w in wanted if w not in ("live", "live_intro")]
    label = LABEL_SCRIPTED_WITH_LIVE if live else LABEL_SCRIPTED

    stub = None
    base = a.base
    if a.stub:
        stub = serve_stub()
        base = "http://localhost:3101/"
        time.sleep(1.0)

    try:
        t = time.time()
        asyncio.run(render_cards(wanted, bool(live)))
        print(f"cards rendered {time.time()-t:.0f}s")

        for scene in SCENE_ORDER:
            if scene in CARD_SCENES and scene in wanted:
                build_card_scene(scene)
        for scene in ("bn", "hi"):
            if scene in wanted:
                print("recording", scene)
                for st in UI_SCENES[scene]:
                    if st[0] == "narr":
                        narrate(st[1])  # synthesise first (cached), so the recorder never blocks on the network
                fr, org, te, ev = asyncio.run(record_ui(scene, UI_SCENES[scene], base, label))
                build_ui_scene(scene, fr, org, te, ev)
        if live and "live" in wanted:
            build_live(live)
    finally:
        if stub:
            stub.terminate()

    # assemble in order
    parts, live_span, cursor = [], None, 0.0
    for scene in SCENE_ORDER:
        files = []
        if not live and scene in ("live", "live_intro"):
            continue
        if scene in CARD_SCENES:
            files = [WORK / f"beat_{k}.mp4" for k, *_ in CARD_SCENES[scene]]
        elif scene in UI_SCENES:
            files = [WORK / f"ui_{scene}.mp4"]
        elif scene == "live":
            if not live:
                continue
            files = [WORK / "live.mp4"]
        for f in files:
            if not f.exists():
                raise SystemExit(f"missing {f}; run without --only first")
            d = probe(f)[0]
            if scene == "live":
                live_span = (cursor, cursor + d)
            cursor += d
            parts.append(f)
    raw = WORK / "joined.mp4"
    concat(parts, raw)
    out = Path(a.out)
    if a.no_bed:
        ff("-i", raw, "-c", "copy", "-movflags", "+faststart", out)
    else:
        tmp = WORK / "with_bed.mp4"
        add_bed(raw, tmp, *(live_span or (None, None)))
        ff("-i", tmp, "-c", "copy", "-movflags", "+faststart", out)
    d = probe(out)[0]
    print(f"wrote {out}  {d:.1f}s  ({int(d//60)}:{int(d%60):02d})")


if __name__ == "__main__":
    main()
