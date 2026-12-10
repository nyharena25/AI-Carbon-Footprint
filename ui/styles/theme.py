"""
ui/styles/theme.py — Profile-adaptive design system CSS with smooth animations.

Three tailored visual identities:
  - company    : Executive slate & deep emerald, sharp technical precision
  - individual : Bright airy mint/teal, clean beginner-friendly cards
  - family     : Warm linen, forest green & coral/amber accents, family-friendly feel
"""

from __future__ import annotations

import streamlit as st

_THEMES: dict[str, dict[str, str]] = {
    "company": {
        "bg": "#F4F6F9",
        "surf": "#FFFFFF",
        "surf2": "#EDF1F5",
        "brd": "#D8E0E8",
        "brd2": "#B8C4D0",
        "t1": "#0F172A",
        "t2": "#475569",
        "t3": "#64748B",
        "brand": "#0F4C3A",
        "blt": "#E6F4EF",
        "bmid": "#16654E",
        "accent": "#1E3A8A",
        "radius": "8px",
        "hero_grad": "linear-gradient(135deg, #0F172A 0%, #0F4C3A 100%)",
    },
    "individual": {
        "bg": "#F4FAF8",
        "surf": "#FFFFFF",
        "surf2": "#E8F4F1",
        "brd": "#D1E7E2",
        "brd2": "#A7D3C9",
        "t1": "#132A27",
        "t2": "#3E5C57",
        "t3": "#64827D",
        "brand": "#0D7A6F",
        "blt": "#E6F7F5",
        "bmid": "#0F9487",
        "accent": "#0284C7",
        "radius": "14px",
        "hero_grad": "linear-gradient(135deg, #0D7A6F 0%, #0284C7 100%)",
    },
    "family": {
        "bg": "#FDF9F4",
        "surf": "#FFFFFF",
        "surf2": "#F6EFE6",
        "brd": "#E9DFD2",
        "brd2": "#D6C5B0",
        "t1": "#26211B",
        "t2": "#5E5347",
        "t3": "#87796A",
        "brand": "#2D6A4F",
        "blt": "#EAF5EE",
        "bmid": "#40916C",
        "accent": "#D97706",
        "radius": "16px",
        "hero_grad": "linear-gradient(135deg, #2D6A4F 0%, #D97706 100%)",
    },
}


def inject_css(profile_type: str | None = None) -> None:
    """Inject profile-adapted design tokens, components, and smooth animations."""
    t = _THEMES.get(profile_type or "company", _THEMES["company"])
    css = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=DM+Mono:wght@400;500&display=swap');
:root{{
  --bg:{t['bg']};--surf:{t['surf']};--surf2:{t['surf2']};
  --brd:{t['brd']};--brd2:{t['brd2']};
  --t1:{t['t1']};--t2:{t['t2']};--t3:{t['t3']};
  --brand:{t['brand']};--blt:{t['blt']};--bmid:{t['bmid']};--accent:{t['accent']};
  --s1c:#C0392B;--s1l:#FDF0EE;
  --s2c:#B7770D;--s2l:#FEF9EE;
  --s3c:#1D4ED8;--s3l:#EFF4FF;
  --ok:#15803D;--okl:#DCFCE7;
  --wn:#B45309;--wnl:#FEF3C7;
  --er:#B91C1C;--erl:#FEE2E2;
  --r:{t['radius']};
  --hero:{t['hero_grad']};
  --sh:0 1px 3px rgba(0,0,0,.06),0 1px 2px rgba(0,0,0,.04);
  --shm:0 8px 24px rgba(0,0,0,.08),0 2px 6px rgba(0,0,0,.04);
}}
@keyframes fadeSlideIn{{from{{opacity:0;transform:translateY(8px);}}to{{opacity:1;transform:translateY(0);}}}}
@keyframes barGrow{{from{{width:0;}}to{{width:var(--w);}}}}
@keyframes pulseSoft{{0%,100%{{opacity:1;}}50%{{opacity:.55;}}}}

html,body,[class*="css"]{{font-family:'Outfit',sans-serif;color:var(--t1);}}
.stApp{{background:var(--bg);transition:background .3s ease;}}
.anim-in{{animation:fadeSlideIn .38s ease-out both;}}

/* Header & Stepper */
.hdr{{display:flex;align-items:center;gap:12px;}}
.hlogo{{width:38px;height:38px;background:var(--hero);border-radius:10px;display:flex;align-items:center;justify-content:center;flex-shrink:0;box-shadow:var(--sh);}}
.hname{{font-size:1.18rem;font-weight:700;color:var(--t1);letter-spacing:-.02em;}}
.htag{{font-size:.7rem;color:var(--t3);}}
.pbadge{{display:inline-flex;align-items:center;gap:5px;padding:3px 10px;border-radius:999px;font-size:.68rem;font-weight:600;background:var(--blt);color:var(--brand);border:1px solid var(--brd);}}
.sbar{{display:flex;align-items:center;margin-bottom:22px;}}
.sitem{{display:flex;align-items:center;flex:1;}}
.sbub{{width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:.72rem;font-weight:600;flex-shrink:0;background:var(--surf);border:1.5px solid var(--brd2);color:var(--t3);transition:all .25s ease;}}
.sbub.done{{background:var(--brand);border-color:var(--brand);color:#fff;}}
.sbub.active{{background:var(--blt);border-color:var(--brand);color:var(--brand);box-shadow:0 0 0 3px rgba(15,120,100,.14);}}
.slbl{{font-size:.72rem;font-weight:500;margin-left:7px;color:var(--t3);}}
.slbl.active{{color:var(--brand);font-weight:600;}}
.slbl.done{{color:var(--t2);}}
.sconn{{flex:1;height:2px;background:var(--brd);margin:0 8px;border-radius:2px;transition:background .3s ease;}}
.sconn.done{{background:var(--brand);}}

/* Profile cards */
.pc{{background:var(--surf);border:2px solid var(--brd);border-radius:var(--r);padding:20px 18px;box-shadow:var(--sh);transition:transform .2s ease,border-color .2s ease,box-shadow .2s ease;min-height:178px;}}
.pc:hover{{transform:translateY(-2px);box-shadow:var(--shm);border-color:var(--brd2);}}
.pc.sel{{border-color:var(--brand);background:var(--blt);box-shadow:var(--shm);}}
.piwrap{{width:42px;height:42px;background:var(--surf2);border-radius:10px;display:flex;align-items:center;justify-content:center;margin-bottom:10px;}}
.pc.sel .piwrap{{background:var(--brand);}}
.pt{{font-size:.96rem;font-weight:700;margin-bottom:4px;color:var(--t1);}}
.pd{{font-size:.76rem;color:var(--t2);line-height:1.5;}}
.ptag{{display:inline-block;margin-top:8px;font-size:.66rem;font-weight:600;padding:2px 8px;border-radius:999px;background:var(--surf2);color:var(--t2);}}
.pck{{font-size:.72rem;font-weight:700;color:var(--brand);margin-top:8px;display:flex;align-items:center;gap:4px;}}

/* Hero Banner */
.hero{{background:var(--hero);color:#fff;border-radius:var(--r);padding:20px 24px;margin-bottom:14px;box-shadow:var(--shm);animation:fadeSlideIn .35s ease-out;}}
.hero-sub{{font-size:.72rem;text-transform:uppercase;letter-spacing:.08em;opacity:.8;margin-bottom:4px;}}
.hero-title{{font-size:1.35rem;font-weight:700;letter-spacing:-.02em;margin-bottom:4px;}}
.hero-desc{{font-size:.82rem;opacity:.92;line-height:1.5;}}

/* Context bar & badges */
.gibadge{{display:inline-flex;align-items:center;gap:5px;background:var(--blt);color:var(--brand);border:1px solid var(--brd);border-radius:999px;padding:4px 10px;font-size:.74rem;font-weight:600;}}
.ctxbar{{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:10px 14px;display:flex;gap:16px;flex-wrap:wrap;margin:8px 0;box-shadow:var(--sh);}}
.ctxi{{font-size:.75rem;color:var(--t2);display:inline-flex;align-items:center;gap:4px;}}
.ctxi strong{{color:var(--t1);font-weight:600;}}

/* Source & Preview cards */
.scard{{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:9px 13px;margin:4px 0;transition:border-color .15s;}}
.scard:hover{{border-color:var(--brd2);}}
.scrow{{display:flex;align-items:center;justify-content:space-between;}}
.sclbl{{font-size:.79rem;color:var(--t1);font-weight:500;}}
.scval{{font-family:'DM Mono';font-size:.84rem;font-weight:500;color:var(--brand);}}
.prev{{background:var(--blt);border:1px solid var(--brd);border-radius:var(--r);padding:10px 14px;display:flex;justify-content:space-between;align-items:center;margin:9px 0;}}
.prevl{{font-size:.78rem;color:var(--brand);font-weight:500;}}
.prevv{{font-family:'DM Mono';font-size:.92rem;font-weight:600;color:var(--brand);}}
.rtot{{background:var(--hero);border-radius:var(--r);padding:15px 18px;margin-bottom:10px;box-shadow:var(--sh);}}
.rtlbl{{font-size:.68rem;text-transform:uppercase;letter-spacing:.08em;color:rgba(255,255,255,.72);margin-bottom:2px;}}
.rtval{{font-family:'DM Mono';font-size:1.55rem;font-weight:600;color:#fff;}}
.rtsub{{font-size:.72rem;color:rgba(255,255,255,.82);margin-top:3px;}}

/* Scope pills */
.p1{{background:var(--s1l);color:var(--s1c);padding:2px 8px;border-radius:999px;font-size:.66rem;font-weight:600;}}
.p2{{background:var(--s2l);color:var(--s2c);padding:2px 8px;border-radius:999px;font-size:.66rem;font-weight:600;}}
.p3{{background:var(--s3l);color:var(--s3c);padding:2px 8px;border-radius:999px;font-size:.66rem;font-weight:600;}}

/* KPI & Benefit Cards */
.krow{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:13px 0;}}
.krow3{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:13px 0;}}
.kc{{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:15px 16px;box-shadow:var(--sh);transition:transform .2s ease;animation:fadeSlideIn .35s ease-out both;}}
.kc:hover{{transform:translateY(-2px);}}
.kl{{font-size:.67rem;text-transform:uppercase;letter-spacing:.07em;color:var(--t3);margin-bottom:5px;font-weight:600;}}
.kv{{font-family:'DM Mono';font-size:1.2rem;font-weight:600;color:var(--t1);}}
.ks{{font-size:.7rem;color:var(--t2);margin-top:3px;}}
.kt{{border-top:3px solid var(--brand);}}.kt .kv{{color:var(--brand);}}
.ks1{{border-top:3px solid var(--s1c);}}.ks1 .kv{{color:var(--s1c);}}
.ks2{{border-top:3px solid var(--s2c);}}.ks2 .kv{{color:var(--s2c);}}
.ks3{{border-top:3px solid var(--s3c);}}.ks3 .kv{{color:var(--s3c);}}

/* Benefit / Action / Legal Cards */
.bcard{{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:16px 18px;box-shadow:var(--sh);margin-bottom:10px;animation:fadeSlideIn .4s ease-out both;}}
.bcard-accent{{border-left:4px solid var(--brand);}}
.bcard-warn{{border-left:4px solid var(--wn);}}
.bcard-danger{{border-left:4px solid var(--er);}}
.bcard-ok{{border-left:4px solid var(--ok);}}
.btitle{{font-size:.88rem;font-weight:700;color:var(--t1);margin-bottom:4px;display:flex;align-items:center;gap:7px;}}
.bdesc{{font-size:.8rem;color:var(--t2);line-height:1.55;}}
.bmeta{{display:flex;gap:10px;flex-wrap:wrap;margin-top:8px;}}
.bchip{{font-size:.7rem;font-weight:600;padding:3px 9px;border-radius:999px;background:var(--blt);color:var(--brand);}}
.bchip-money{{background:#DCFCE7;color:#15803D;}}
.bchip-health{{background:#E0F2FE;color:#0369A1;}}
.bchip-warn{{background:#FEF3C7;color:#B45309;}}
.bchip-risk{{background:#FEE2E2;color:#B91C1C;}}

/* Gauge & Benchmarks */
.gwrap{{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:16px 18px;box-shadow:var(--sh);margin:11px 0;}}
.gtrack{{position:relative;height:10px;border-radius:5px;background:linear-gradient(to right,#16a34a,#84cc16,#f59e0b,#ef4444);margin:10px 0 6px;}}
.gneedle{{position:absolute;top:-4px;width:18px;height:18px;background:white;border:2.5px solid var(--t1);border-radius:50%;transform:translateX(-50%);box-shadow:0 2px 6px rgba(0,0,0,.22);transition:left .5s ease;}}
.gticks{{display:flex;justify-content:space-between;font-size:.64rem;color:var(--t3);}}
.glevel{{font-size:.98rem;font-weight:700;margin-top:9px;}}
.gmsg{{font-size:.79rem;color:var(--t2);margin-top:3px;}}
.bench{{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:11px 15px;margin:5px 0;}}
.bh{{display:flex;justify-content:space-between;margin-bottom:5px;}}
.bl{{font-size:.76rem;color:var(--t1);font-weight:500;}}
.bp{{font-family:'DM Mono';font-size:.8rem;color:var(--t1);font-weight:600;}}
.btrack{{height:7px;background:var(--surf2);border-radius:4px;overflow:hidden;}}
.bfill{{height:100%;border-radius:4px;animation:barGrow .6s ease-out both;}}

/* Impact tiles & AI report */
.imp{{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:16px 14px;text-align:center;box-shadow:var(--sh);}}
.impv{{font-family:'DM Mono';font-size:1.08rem;font-weight:600;color:var(--t1);}}
.impl{{font-size:.77rem;font-weight:600;color:var(--t2);margin:2px 0;}}
.imps{{font-size:.68rem;color:var(--t3);line-height:1.4;}}
.airep{{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:20px 24px;box-shadow:var(--shm);margin:11px 0;font-size:.84rem;line-height:1.75;color:var(--t2);}}
.airep h2,.airep h3{{color:var(--brand);font-size:.9rem;font-weight:700;margin:1rem 0 .35rem;border-bottom:1px solid var(--brd);padding-bottom:4px;}}
.airep p{{margin:.35rem 0;}}
.airep ul,.airep ol{{padding-left:1.3rem;}}
.airep li{{margin:.25rem 0;}}
.airep strong{{color:var(--t1);font-weight:600;}}
.aibadge{{display:inline-flex;align-items:center;gap:5px;background:var(--blt);color:var(--brand);padding:3px 10px;border-radius:999px;font-size:.69rem;font-weight:600;margin-bottom:10px;}}

/* Alerts & Helpers */
.bok{{background:var(--okl);border-left:3.5px solid var(--ok);color:#14532d;padding:9px 13px;border-radius:0 8px 8px 0;font-size:.79rem;margin:6px 0;}}
.bwn{{background:var(--wnl);border-left:3.5px solid var(--wn);color:#78350f;padding:9px 13px;border-radius:0 8px 8px 0;font-size:.79rem;margin:6px 0;}}
.ber{{background:var(--erl);border-left:3.5px solid var(--er);color:#7f1d1d;padding:9px 13px;border-radius:0 8px 8px 0;font-size:.79rem;margin:6px 0;}}
.binf{{background:var(--s3l);border-left:3.5px solid var(--s3c);color:#1e3a8a;padding:9px 13px;border-radius:0 8px 8px 0;font-size:.79rem;margin:6px 0;}}
.tip{{background:var(--surf2);border-left:3px solid var(--brand);padding:8px 12px;border-radius:0 7px 7px 0;font-size:.76rem;color:var(--t2);margin:7px 0;}}
.vbadge-ok{{background:var(--okl);color:var(--ok);border:1px solid rgba(21,128,61,.3);padding:2px 8px;border-radius:999px;font-size:.69rem;font-weight:600;}}
.vbadge-wn{{background:var(--wnl);color:var(--wn);border:1px solid rgba(180,83,9,.3);padding:2px 8px;border-radius:999px;font-size:.69rem;font-weight:600;}}
.vbadge-er{{background:var(--erl);color:var(--er);border:1px solid rgba(185,28,28,.3);padding:2px 8px;border-radius:999px;font-size:.69rem;font-weight:600;}}
.stitle{{font-size:.88rem;font-weight:700;color:var(--t1);margin:18px 0 8px;display:flex;align-items:center;gap:8px;}}
.stitle::after{{content:'';flex:1;height:1px;background:var(--brd);}}
.empty{{text-align:center;padding:30px 16px;border:2px dashed var(--brd2);border-radius:var(--r);color:var(--t3);font-size:.81rem;background:var(--surf);}}
.stick{{position:sticky;bottom:0;background:var(--bg);border-top:1px solid var(--brd);padding:10px 0;z-index:100;}}
.stButton>button{{background:var(--brand)!important;color:#fff!important;border:none!important;border-radius:8px!important;font-family:'Outfit',sans-serif!important;font-weight:600!important;font-size:.82rem!important;transition:all .15s ease!important;}}
.stButton>button:hover{{background:var(--bmid)!important;transform:translateY(-1px);}}
.stButton>button[kind="secondary"]{{background:var(--surf)!important;color:var(--t2)!important;border:1px solid var(--brd2)!important;}}
.stButton>button:disabled{{background:var(--surf2)!important;color:var(--t3)!important;border:1px solid var(--brd)!important;}}
div[data-testid="stExpander"]{{background:var(--surf)!important;border:1px solid var(--brd)!important;border-radius:var(--r)!important;}}
label{{color:var(--t2)!important;font-size:.78rem!important;font-weight:500!important;}}
@media(max-width:768px){{.krow,.krow3{{grid-template-columns:repeat(2,1fr);}}}}
</style>
"""
    st.markdown(css, unsafe_allow_html=True)
