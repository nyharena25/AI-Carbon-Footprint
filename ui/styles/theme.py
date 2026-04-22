"""
ui/styles/theme.py — Inject the CarbonOS design system CSS into Streamlit.

Design tokens (CSS variables):
  --bg, --surf, --surf2          background layers
  --brd, --brd2                  border colors
  --t1, --t2, --t3               text hierarchy
  --brand, --blt, --bmid         primary green
  --s1c/l, --s2c/l, --s3c/l     scope accent colors
  --ok/l, --wn/l, --er/l         semantic colors
"""
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=DM+Mono:wght@400;500&display=swap');
:root{
  --bg:#F7F6F3;--surf:#FFF;--surf2:#F0EEE9;
  --brd:#E2DED8;--brd2:#C8C3BB;
  --t1:#1C1B18;--t2:#5C574F;--t3:#9B9589;
  --brand:#1A5C35;--blt:#EBF5EE;--bmid:#2D7A4A;
  --s1c:#C0392B;--s1l:#FDF0EE;
  --s2c:#B7770D;--s2l:#FEF9EE;
  --s3c:#1D4ED8;--s3l:#EFF4FF;
  --ok:#15803D;--okl:#DCFCE7;
  --wn:#B45309;--wnl:#FEF3C7;
  --er:#B91C1C;--erl:#FEE2E2;
  --r:10px;
  --sh:0 1px 3px rgba(0,0,0,.07),0 1px 2px rgba(0,0,0,.05);
  --shm:0 4px 12px rgba(0,0,0,.08),0 2px 4px rgba(0,0,0,.05);
}
html,body,[class*="css"]{font-family:'Outfit',sans-serif;color:var(--t1);}
.stApp{background:var(--bg);}
.hdr{display:flex;align-items:center;gap:12px;padding-bottom:16px;border-bottom:1px solid var(--brd);margin-bottom:20px;}
.hlogo{width:34px;height:34px;background:var(--brand);border-radius:8px;display:flex;align-items:center;justify-content:center;flex-shrink:0;}
.hname{font-size:1.15rem;font-weight:700;color:var(--t1);letter-spacing:-.02em;}
.htag{font-size:.68rem;color:var(--t3);}
.sbar{display:flex;align-items:center;margin-bottom:24px;}
.sitem{display:flex;align-items:center;flex:1;}
.sbub{width:26px;height:26px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:.7rem;font-weight:600;flex-shrink:0;background:var(--surf);border:1.5px solid var(--brd2);color:var(--t3);transition:all .2s;}
.sbub.done{background:var(--brand);border-color:var(--brand);color:#fff;}
.sbub.active{background:var(--blt);border-color:var(--brand);color:var(--brand);}
.slbl{font-size:.7rem;font-weight:500;margin-left:7px;color:var(--t3);}
.slbl.active{color:var(--brand);font-weight:600;}
.slbl.done{color:var(--t2);}
.sconn{flex:1;height:1.5px;background:var(--brd);margin:0 6px;}
.sconn.done{background:var(--brand);}
.pgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:14px 0;}
.pc{background:var(--surf);border:2px solid var(--brd);border-radius:12px;padding:20px 16px;box-shadow:var(--sh);transition:border-color .15s;}
.pc.sel{border-color:var(--brand);background:var(--blt);}
.piwrap{width:40px;height:40px;background:var(--surf2);border-radius:9px;display:flex;align-items:center;justify-content:center;margin-bottom:10px;}
.pc.sel .piwrap{background:rgba(26,92,53,.12);}
.pt{font-size:.9rem;font-weight:600;margin-bottom:3px;}
.pd{font-size:.73rem;color:var(--t2);line-height:1.5;}
.pck{font-size:.7rem;font-weight:600;color:var(--brand);margin-top:8px;display:flex;align-items:center;gap:4px;}
.gibadge{display:inline-flex;align-items:center;gap:5px;background:var(--blt);color:var(--brand);border:1px solid rgba(26,92,53,.2);border-radius:6px;padding:4px 10px;font-size:.75rem;font-weight:500;}
.ctxbar{background:var(--surf);border:1px solid var(--brd);border-radius:8px;padding:9px 14px;display:flex;gap:18px;flex-wrap:wrap;margin:8px 0;}
.ctxi{font-size:.74rem;color:var(--t2);}
.ctxi strong{color:var(--t1);font-weight:600;}
.scard{background:var(--surf);border:1px solid var(--brd);border-radius:8px;padding:9px 13px;margin:3px 0;}
.scrow{display:flex;align-items:center;justify-content:space-between;}
.sclbl{font-size:.79rem;color:var(--t2);}
.scval{font-family:'DM Mono';font-size:.84rem;font-weight:500;color:var(--brand);}
.prev{background:var(--blt);border:1px solid rgba(26,92,53,.2);border-radius:8px;padding:9px 14px;display:flex;justify-content:space-between;align-items:center;margin:9px 0;}
.prevl{font-size:.77rem;color:var(--brand);}
.prevv{font-family:'DM Mono';font-size:.9rem;font-weight:500;color:var(--brand);}
.rtot{background:var(--brand);border-radius:10px;padding:13px 16px;margin-bottom:10px;}
.rtlbl{font-size:.67rem;text-transform:uppercase;letter-spacing:.08em;color:rgba(255,255,255,.6);margin-bottom:2px;}
.rtval{font-family:'DM Mono';font-size:1.55rem;font-weight:500;color:#fff;}
.rtsub{font-size:.7rem;color:rgba(255,255,255,.5);margin-top:2px;}
.p1{background:var(--s1l);color:var(--s1c);padding:2px 7px;border-radius:20px;font-size:.66rem;font-weight:600;}
.p2{background:var(--s2l);color:var(--s2c);padding:2px 7px;border-radius:20px;font-size:.66rem;font-weight:600;}
.p3{background:var(--s3l);color:var(--s3c);padding:2px 7px;border-radius:20px;font-size:.66rem;font-weight:600;}
.krow{display:grid;grid-template-columns:repeat(4,1fr);gap:11px;margin:13px 0;}
.kc{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:14px 15px;box-shadow:var(--sh);}
.kl{font-size:.66rem;text-transform:uppercase;letter-spacing:.08em;color:var(--t3);margin-bottom:5px;}
.kv{font-family:'DM Mono';font-size:1.15rem;font-weight:500;}
.ks{font-size:.67rem;color:var(--t3);margin-top:2px;}
.kt{border-top:3px solid var(--brand);}.kt .kv{color:var(--brand);}
.ks1{border-top:3px solid var(--s1c);}.ks1 .kv{color:var(--s1c);}
.ks2{border-top:3px solid var(--s2c);}.ks2 .kv{color:var(--s2c);}
.ks3{border-top:3px solid var(--s3c);}.ks3 .kv{color:var(--s3c);}
.gwrap{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:16px 18px;box-shadow:var(--sh);margin:11px 0;}
.gtrack{position:relative;height:8px;border-radius:4px;background:linear-gradient(to right,#16a34a,#84cc16,#f59e0b,#ef4444);margin:9px 0 5px;}
.gneedle{position:absolute;top:-4px;width:16px;height:16px;background:white;border:2px solid var(--t1);border-radius:50%;transform:translateX(-50%);box-shadow:0 2px 4px rgba(0,0,0,.18);}
.gticks{display:flex;justify-content:space-between;font-size:.62rem;color:var(--t3);}
.glevel{font-size:.92rem;font-weight:700;margin-top:9px;}
.gmsg{font-size:.76rem;color:var(--t2);margin-top:3px;}
.bench{background:var(--surf);border:1px solid var(--brd);border-radius:8px;padding:11px 15px;margin:4px 0;}
.bh{display:flex;justify-content:space-between;margin-bottom:5px;}
.bl{font-size:.74rem;color:var(--t2);}
.bp{font-family:'DM Mono';font-size:.78rem;color:var(--t1);}
.btrack{height:6px;background:var(--surf2);border-radius:3px;}
.bfill{height:100%;border-radius:3px;}
.imp{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:15px 14px;text-align:center;box-shadow:var(--sh);}
.impv{font-family:'DM Mono';font-size:1.05rem;font-weight:500;color:var(--t1);}
.impl{font-size:.76rem;font-weight:600;color:var(--t2);margin:2px 0;}
.imps{font-size:.67rem;color:var(--t3);line-height:1.4;}
.airep{background:var(--surf);border:1px solid var(--brd);border-radius:var(--r);padding:20px 24px;box-shadow:var(--shm);margin:11px 0;font-size:.82rem;line-height:1.8;color:var(--t2);}
.airep h2,.airep h3{color:var(--brand);font-size:.86rem;font-weight:600;margin:1rem 0 .3rem;border-bottom:1px solid var(--brd);padding-bottom:3px;}
.airep p{margin:.3rem 0;}
.airep ul{padding-left:1.2rem;}
.airep li{margin:.2rem 0;}
.airep strong{color:var(--t1);font-weight:600;}
.aibadge{display:inline-flex;align-items:center;gap:5px;background:var(--blt);color:var(--brand);padding:2px 9px;border-radius:20px;font-size:.68rem;font-weight:600;margin-bottom:12px;}
.bok{background:var(--okl);border-left:3px solid var(--ok);color:#14532d;padding:8px 12px;border-radius:0 7px 7px 0;font-size:.78rem;margin:6px 0;}
.bwn{background:var(--wnl);border-left:3px solid var(--wn);color:#78350f;padding:8px 12px;border-radius:0 7px 7px 0;font-size:.78rem;margin:6px 0;}
.ber{background:var(--erl);border-left:3px solid var(--er);color:#7f1d1d;padding:8px 12px;border-radius:0 7px 7px 0;font-size:.78rem;margin:6px 0;}
.binf{background:var(--s3l);border-left:3px solid var(--s3c);color:#1e3a8a;padding:8px 12px;border-radius:0 7px 7px 0;font-size:.78rem;margin:6px 0;}
.tip{background:var(--surf2);border-left:3px solid var(--brand);padding:7px 12px;border-radius:0 6px 6px 0;font-size:.75rem;color:var(--t2);margin:7px 0;}
.vbadge-ok{background:var(--okl);color:var(--ok);border:1px solid rgba(21,128,61,.3);padding:2px 8px;border-radius:20px;font-size:.68rem;font-weight:600;}
.vbadge-wn{background:var(--wnl);color:var(--wn);border:1px solid rgba(180,83,9,.3);padding:2px 8px;border-radius:20px;font-size:.68rem;font-weight:600;}
.vbadge-er{background:var(--erl);color:var(--er);border:1px solid rgba(185,28,28,.3);padding:2px 8px;border-radius:20px;font-size:.68rem;font-weight:600;}
.stitle{font-size:.85rem;font-weight:600;color:var(--t1);margin:16px 0 6px;display:flex;align-items:center;gap:8px;}
.stitle::after{content:'';flex:1;height:1px;background:var(--brd);}
.ustat{display:inline-block;margin-right:14px;font-size:.75rem;color:var(--t2);}
.ustat strong{color:var(--t1);}
.empty{text-align:center;padding:30px 16px;border:2px dashed var(--brd2);border-radius:12px;color:var(--t3);font-size:.8rem;background:var(--surf);}
.stick{position:sticky;bottom:0;background:var(--bg);border-top:1px solid var(--brd);padding:10px 0;z-index:100;}
.stButton>button{background:var(--brand)!important;color:#fff!important;border:none!important;border-radius:8px!important;font-family:'Outfit',sans-serif!important;font-weight:500!important;font-size:.82rem!important;}
.stButton>button:hover{background:var(--bmid)!important;}
.stButton>button[kind="secondary"]{background:var(--surf)!important;color:var(--t2)!important;border:1px solid var(--brd2)!important;}
.stButton>button:disabled{background:var(--surf2)!important;color:var(--t3)!important;border:1px solid var(--brd)!important;}
div[data-testid="stExpander"]{background:var(--surf)!important;border:1px solid var(--brd)!important;border-radius:var(--r)!important;}
label{color:var(--t2)!important;font-size:.77rem!important;font-weight:500!important;}
</style>
"""


def inject_css() -> None:
    """Call once at app startup to inject the design system."""
    st.markdown(CSS, unsafe_allow_html=True)
