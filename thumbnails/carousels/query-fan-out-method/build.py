#!/usr/bin/env python3
"""Instagram carousel: "Get your page picked by AI" (the query fan-out method: AI splits one question into many
searches; find those searches for free; cover each one), 5 slides at 1080x1350 (4:5). Goes with the Day 19 and
Day 20 Reels.

Same look as the Reel covers (thumbnails/STYLE.md): pastel radial background, Playfair Display titles,
Montserrat body, Instrument Serif big numbers, official logos. Slide 1 is the cover with Vaibhav's cut-out.

    python3 thumbnails/carousels/query-fan-out-method/build.py   -> slide-01.png ... slide-05.png
"""
import glob, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
TH = HERE.parent.parent  # thumbnails/
A = (TH / "assets").as_uri()
BG_C, BG_E, INK, BIG = "#fdf6dc", "#f2dea0", "#4a3a10", "#e3c463"  # butter theme
ACC = "#b45309"
CHIP, LINE = "#fcefc7", "#f4ead0"
N = 5


def browser():
    p = glob.glob(str(Path.home() / ".cache/hyperframes/chrome/*/*/*/chrome-headless-shell"))
    p += glob.glob("/opt/pw-browsers/chromium_headless_shell-*/*/headless_shell")
    return p[0]


CSS = f"""
@font-face {{ font-family: "PF"; src: url("{A}/fonts/PlayfairDisplay-var.woff2"); font-weight: 400 900; }}
@font-face {{ font-family: "IS"; src: url("{A}/fonts/InstrumentSerif-400.woff2"); }}
@font-face {{ font-family: "MS"; src: url("{A}/fonts/Montserrat-var.woff2"); font-weight: 100 900; }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: 1080px; height: 1350px; overflow: hidden; }}
body {{ position: relative; font-family: "MS"; color: {INK};
       background: radial-gradient(ellipse 85% 65% at 50% 48%, {BG_C} 0%, {BG_E} 100%); }}
.arc {{ position: absolute; inset: 0; }}
.top {{ position: absolute; left: 70px; right: 70px; top: 56px; display: flex; justify-content: space-between; align-items: center;
        font-weight: 700; font-size: 28px; letter-spacing: 1px; opacity: .8; }}
.num {{ position: absolute; right: 70px; top: 130px; font-family: "IS"; font-size: 260px; line-height: .8; color: {BIG}; }}
.kick {{ position: absolute; left: 80px; top: 170px; font-weight: 700; font-size: 30px; letter-spacing: 5px; color: {ACC}; }}
h1 {{ position: absolute; left: 80px; right: 250px; top: 220px; font-family: "PF"; font-weight: 700; font-size: 66px; line-height: 1.08; letter-spacing: -1px; }}
.body {{ position: absolute; left: 80px; right: 90px; font-weight: 500; font-size: 36px; line-height: 1.45; }}
.body b {{ font-weight: 800; }}
.card {{ position: absolute; left: 80px; right: 80px; background: #fff; border-radius: 34px; padding: 34px 40px;
         box-shadow: 0 24px 60px rgba(74,58,16,.16); }}
.tip {{ position: absolute; left: 80px; right: 80px; bottom: 110px; display: flex; gap: 18px; align-items: flex-start;
        background: rgba(255,255,255,.55); border: 2px solid rgba(255,255,255,.9); border-radius: 26px; padding: 22px 28px;
        font-weight: 600; font-size: 30px; line-height: 1.35; }}
.tip i {{ font-style: normal; font-size: 36px; }}
.swipe {{ position: absolute; right: 70px; bottom: 44px; font-weight: 700; font-size: 26px; letter-spacing: 3px; opacity: .7; }}
.row {{ display: flex; align-items: center; gap: 18px; font-weight: 600; font-size: 36px; padding: 16px 0; border-bottom: 2px solid {LINE}; }}
.row:last-child {{ border-bottom: none; }}
.ck {{ width: 44px; height: 44px; border-radius: 12px; background: #e3f6ea; color: #12a150; display: grid; place-items: center; font-weight: 900; font-size: 28px; flex: none; }}
.lg {{ height: 52px; }}
.chip {{ display: inline-block; font-weight: 700; font-size: 29px; padding: 10px 18px; border-radius: 14px; background: {CHIP}; color: {ACC}; margin: 7px 10px 7px 0; white-space: nowrap; }}
.tree {{ margin: 6px 0 0 44px; }}
.br {{ position: relative; padding-left: 34px; }}
.br::before {{ content: ""; position: absolute; left: 0; top: 50%; width: 26px; border-top: 3px solid #ecd9a0; }}
.br::after {{ content: ""; position: absolute; left: 0; top: 0; bottom: 0; border-left: 3px solid #ecd9a0; }}
.br:last-child::after {{ bottom: calc(50% - 3px); }}
.q {{ display: flex; align-items: center; gap: 14px; background: #f7f7f8; border-radius: 22px; padding: 16px 22px; font-weight: 700; font-size: 31px; }}
.mono {{ font-family: ui-monospace, "DejaVu Sans Mono", monospace; font-size: 25px; line-height: 1.45; color: #5b4a1a;
         background: #faf5e6; border-radius: 14px; padding: 10px 16px; margin-top: 8px; white-space: normal; }}
"""

ARC = """<svg class="arc" width="1080" height="1350" viewBox="0 0 1080 1350"><defs><filter id="g" x="-20%" y="-20%" width="140%" height="140%">
<feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
<ellipse cx="540" cy="{cy}" rx="620" ry="240" transform="rotate(-14 540 {cy})" fill="none" stroke="#fff" stroke-width="4" stroke-opacity=".85" filter="url(#g)"/></svg>"""


def chrome(i, extra=""):
    return (f'<div class="top"><span>@aiseovaibhav</span><span>{i:02d} / {N:02d}</span></div>' +
            (f'<div class="swipe">SWIPE →</div>' if i < N else "") + extra)


def logo(n, h=52):
    return f'<img class="lg" style="height:{h}px" src="{A}/logos/{n}">'


SLIDES = []

# 1 cover
SLIDES.append(f"""
<style>
.c-logos {{ position: absolute; top: 70px; left: 0; right: 0; display: flex; justify-content: center; align-items: center; gap: 40px; }}
.c-logos img {{ height: 84px; }} .c-logos .r {{ width: 3px; height: 74px; background: {INK}; opacity: .5; }}
.c-title {{ position: absolute; top: 196px; width: 100%; text-align: center; font-family: "PF"; font-weight: 700; font-size: 62px; line-height: 1.05; letter-spacing: -1px; }}
.c-sub {{ position: absolute; top: 284px; width: 100%; display: flex; justify-content: center; align-items: center; gap: 24px; font-weight: 600; font-size: 34px; letter-spacing: 4px; }}
.c-sub .l {{ width: 110px; height: 2px; background: {INK}; opacity: .6; }}
.c-big {{ position: absolute; top: 340px; width: 100%; text-align: center; font-family: "IS"; font-size: 520px; line-height: .8; color: {BIG}; letter-spacing: 6px; white-space: nowrap; }}
.person {{ position: absolute; bottom: 0; left: 50%; transform: translateX(-50%); width: 690px; filter: drop-shadow(0 24px 40px rgba(20,40,70,.22)); }}
.c-sw {{ position: absolute; right: 40px; bottom: 300px; font-weight: 800; font-size: 30px; letter-spacing: 2px; color: #fff; background: {INK}; padding: 14px 26px; border-radius: 40px; box-shadow: 0 14px 30px rgba(74,58,16,.3); }}
</style>
<div class="c-big" style="font-size:224px;top:348px;letter-spacing:2px">FAN-OUT</div>{ARC.format(cy=980)}
<img class="person" src="{A}/vaibhav_suit_cutout.png">
<div class="c-logos">{logo("google-color.svg", 84)}<span class="r"></span>{logo("openai.svg", 84)}<span class="r"></span>{logo("gemini-color.svg", 84)}<span class="r"></span>{logo("perplexity-color.svg", 84)}</div>
<div class="c-title">Get Your Page Picked by AI</div>
<div class="c-sub"><span class="l" style="width:80px"></span><span>1 QUESTION = MANY SEARCHES</span><span class="l" style="width:80px"></span></div>
<div class="c-sw">SWIPE →</div>
""")


def item(i, k, title, body, visual, tip, vis_top=640):
    return (ARC.format(cy=1180) + chrome(i) + f'<div class="num">{k}</div><div class="kick">PART {k} OF 3</div><h1>{title}</h1>'
            f'<div class="body" style="top:440px">{body}</div><div class="card" style="top:{vis_top}px">{visual}</div>'
            f'<div class="tip"><i>💡</i><div>{tip}</div></div>')


# 2 what AI does with one question
SLIDES.append(item(2, 1, "AI splits every question",
    "Your customer asks AI <b>one question</b>. AI quietly runs <b>many smaller searches</b> and answers from the pages that cover them.",
    f"""<div class="q">{logo("openai.svg", 42)}<span>"Best dentist for a root canal in Indore?"</span></div>
      <div class="tree"><div class="br"><span class="chip">🔎 root canal cost in Indore</span></div><div class="br"><span class="chip">🔎 painless root canal</span></div><div class="br"><span class="chip">🔎 top-rated dentists in Indore</span></div><div class="br"><span class="chip">🔎 root canal vs tooth extraction</span></div></div>""",
    "Cover only <b>1 of these</b> and AI takes the other answers from <b>your competitors</b>."))

# 3 find them
TOOLS = [
    ('<span style="font-size:44px">🛠️</span>', '<b>Query Fan-Out Generator</b> (free, by Wellows): keyword + website + location → every query with its intent &amp; tier'),
    (logo("openai.svg", 44), '<b>Ask ChatGPT:</b><div class="mono">"What would you search to answer: [your customer\'s question]?"</div>'),
    (logo("google-color.svg", 44), 'Google\'s <b>"People also ask"</b> box for your keyword'),
]
SLIDES.append(item(3, 2, "Find your fan-out queries",
    "See the searches behind your customer's question, <b>free and in minutes</b>.",
    "".join(f'<div class="row" style="font-size:30px;line-height:1.35;padding:16px 0;align-items:flex-start">'
            f'<span style="width:60px;display:flex;justify-content:center;flex:none;padding-top:2px">{ic}</span><span>{t}</span></div>' for ic, t in TOOLS),
    "Start with the <b>Tier 1</b> queries: they matter most, so cover them <b>first</b>.", vis_top=600))

# 4 cover them
SLIDES.append(item(4, 3, "Cover every query on your site",
    "Give AI a <b>clear, quotable answer</b> for each query.",
    "".join(f'<div class="row" style="font-size:32px;padding:13px 0"><span class="ck">✓</span><span>{t}</span></div>' for t in [
        "<b>Big queries</b> get their own page", "<b>Small ones:</b> an H2 section or FAQ", "<b>Answer first</b>, in 1–2 lines",
        "Add <b>real details:</b> price, time, city", "<b>Link</b> these pages to each other"]),
    "After a few weeks, ask ChatGPT the question again and check the <b>sources</b>: is your site there?", vis_top=560))

# 5 CTA
SLIDES.append(f"""
<style>
.cta-h {{ position: absolute; left: 70px; right: 70px; top: 150px; text-align: center; font-family: "PF"; font-weight: 700; font-size: 68px; line-height: 1.08; }}
.cta-s {{ position: absolute; left: 90px; right: 90px; top: 340px; text-align: center; font-weight: 600; font-size: 33px; line-height: 1.45; }}
.btn {{ position: absolute; left: 50%; transform: translateX(-50%); white-space: nowrap; font-weight: 800; font-size: 38px; padding: 22px 44px; border-radius: 60px; }}
.p2 {{ position: absolute; bottom: 0; left: 50%; transform: translateX(-50%); width: 430px; filter: drop-shadow(0 24px 40px rgba(20,40,70,.22)); }}
</style>
{ARC.format(cy=1150)}{chrome(5)}
<div class="cta-h">Is AI answering your customers without you?</div>
<div class="cta-s">Let's find your fan-out queries and get <b>your pages</b> picked. Full walkthrough in my <b>Day 19 &amp; 20</b> Reels.</div>
<div class="btn" style="top:580px;background:{INK};color:#fff">DM me "FAN-OUT" 📩</div>
<div class="btn" style="top:690px;background:#fff;color:{INK}">💾 Save · 📤 Share with a business owner</div>
<img class="p2" src="{A}/vaibhav_suit_cutout.png">
<div class="btn" style="bottom:40px;background:{ACC};color:#fff;font-size:32px;padding:16px 34px">Follow @aiseovaibhav</div>
""")


def main():
    b = browser()
    for i, s in enumerate(SLIDES, 1):
        page = HERE / f"_s{i}.html"
        page.write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{s}</body></html>')
        out = HERE / f"slide-{i:02d}.png"
        subprocess.run([b, "--headless", "--no-sandbox", "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--allow-file-access-from-files", "--virtual-time-budget=3000", "--window-size=1080,1350",
                        f"--screenshot={out}", page.as_uri()], check=True, capture_output=True)
        page.unlink()
        print("Wrote", out.name)


if __name__ == "__main__":
    main()
