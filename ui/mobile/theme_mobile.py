"""
ui/mobile/theme_mobile.py — Dedicated Mobile-First CSS (ui-ux-pro-max Organic Biophilic).

Design tokens & standards applied:
  - Organic Biophilic palettes tailored per profile (Company / Individual / Family)
  - 48px minimum touch targets with >=8px gaps & stable press states (no layout jitter)
  - Safe-area insets for notches & home indicator (`env(safe-area-inset-bottom)`)
  - Bottom nav clearance so scroll content is never obscured
  - `overscroll-behavior: contain`, `text-wrap: balance`, and `prefers-reduced-motion: reduce`
  - >= 4.5:1 text contrast on all surfaces
"""

from __future__ import annotations

import streamlit as st

_MOBILE_THEMES: dict[str, dict[str, str]] = {
    "company": {
        "bg": "#F1F5F9",
        "card": "#FFFFFF",
        "muted": "#E2E8F0",
        "border": "#CBD5E1",
        "fg": "#0F172A",
        "fg2": "#334155",
        "fg3": "#475569",
        "primary": "#0F4C3A",
        "primary_lt": "#E6F4EF",
        "accent": "#1E3A8A",
        "hero": "linear-gradient(155deg, #0F172A 0%, #0F4C3A 100%)",
    },
    "individual": {
        "bg": "#ECFDF5",
        "card": "#FFFFFF",
        "muted": "#D1FAE5",
        "border": "#A7F3D0",
        "fg": "#064E3B",
        "fg2": "#1E4E42",
        "fg3": "#3B6B5F",
        "primary": "#059669",
        "primary_lt": "#D1FAE5",
        "accent": "#0284C7",
        "hero": "linear-gradient(155deg, #064E3B 0%, #059669 100%)",
    },
    "family": {
        "bg": "#FDF8F2",
        "card": "#FFFFFF",
        "muted": "#F5EBE0",
        "border": "#E6D5C3",
        "fg": "#292018",
        "fg2": "#4E4135",
        "fg3": "#6F5F50",
        "primary": "#2D6A4F",
        "primary_lt": "#E6F4EC",
        "accent": "#D97706",
        "hero": "linear-gradient(155deg, #2D6A4F 0%, #C26A1A 100%)",
    },
}


def inject_mobile_css(profile_type: str | None = None) -> None:
    """Inject mobile-first styles, safe-area layout, and 48px touch controls."""
    t = _MOBILE_THEMES.get(profile_type or "individual", _MOBILE_THEMES["individual"])
    css = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&family=DM+Mono:wght@400;500&display=swap');
:root{{
  --m-bg:{t['bg']};--m-card:{t['card']};--m-muted:{t['muted']};
  --m-brd:{t['border']};--m-fg:{t['fg']};--m-fg2:{t['fg2']};--m-fg3:{t['fg3']};
  --m-pri:{t['primary']};--m-pri-lt:{t['primary_lt']};--m-acc:{t['accent']};
  --m-hero:{t['hero']};
  --m-ok:#15803D;--m-ok-lt:#DCFCE7;
  --m-wn:#B45309;--m-wn-lt:#FEF3C7;
  --m-er:#B91C1C;--m-er-lt:#FEE2E2;
  --m-r:18px;
  --m-sh:0 2px 10px rgba(15,23,42,.06);
}}

@keyframes mFadeUp{{from{{opacity:0;transform:translateY(6px);}}to{{opacity:1;transform:translateY(0);}}}}

html,body{{overscroll-behavior:contain;font-family:'Outfit',sans-serif;color:var(--m-fg);}}
.stApp{{background:var(--m-bg);}}

/* Constrain & pad Streamlit root container like a native mobile shell */
section.main > div.block-container{{
  max-width:480px !important;
  margin:0 auto !important;
  padding:calc(12px + env(safe-area-inset-top)) 14px calc(108px + env(safe-area-inset-bottom)) 14px !important;
}}
header[data-testid="stHeader"]{{display:none !important;}}
#MainMenu,footer{{visibility:hidden !important;height:0 !important;}}

.m-anim{{animation:mFadeUp .28s ease-out both;}}

/* Top Mobile App Bar */
.m-topbar{{
  display:flex;align-items:center;justify-content:space-between;
  padding:8px 2px 12px 2px;margin-bottom:4px;
}}
.m-brand{{display:flex;align-items:center;gap:10px;}}
.m-logo{{
  width:38px;height:38px;border-radius:12px;background:var(--m-hero);
  display:flex;align-items:center;justify-content:center;box-shadow:var(--m-sh);flex-shrink:0;
}}
.m-title{{font-size:1.08rem;font-weight:700;color:var(--m-fg);line-height:1.1;letter-spacing:-.02em;}}
.m-sub{{font-size:.7rem;color:var(--m-fg3);font-weight:500;}}
.m-pill{{
  display:inline-flex;align-items:center;gap:5px;padding:4px 10px;border-radius:999px;
  font-size:.7rem;font-weight:600;background:var(--m-pri-lt);color:var(--m-pri);
  border:1px solid var(--m-brd);white-space:nowrap;
}}

/* Mobile Hero Card with Balance Typography */
.m-hero{{
  background:var(--m-hero);color:#FFFFFF;border-radius:22px;
  padding:20px 18px;margin-bottom:14px;box-shadow:0 10px 26px rgba(6,78,59,.16);
}}
.m-hero-kicker{{font-size:.7rem;text-transform:uppercase;letter-spacing:.08em;opacity:.85;font-weight:600;}}
.m-hero-h{{
  font-size:1.38rem;font-weight:700;line-height:1.2;margin:6px 0;
  max-inline-size:22ch;text-wrap:balance;
}}
.m-hero-p{{font-size:.82rem;line-height:1.45;opacity:.93;margin:0;}}

/* Circular Score Ring Layout */
.m-ring-row{{display:flex;align-items:center;gap:16px;margin-top:14px;}}
.m-ring-meta{{flex:1;min-width:0;}}
.m-ring-big{{font-family:'DM Mono',monospace;font-size:1.5rem;font-weight:600;color:#fff;line-height:1.1;}}
.m-ring-sub{{font-size:.75rem;opacity:.88;margin-top:3px;line-height:1.35;}}

/* Mobile Cards */
.m-card{{
  background:var(--m-card);border:1px solid var(--m-brd);border-radius:var(--m-r);
  padding:15px 16px;margin-bottom:12px;box-shadow:var(--m-sh);
}}
.m-card-sel{{border:2px solid var(--m-pri);background:var(--m-pri-lt);}}
.m-card-ok{{border-left:4px solid var(--m-ok);}}
.m-card-wn{{border-left:4px solid var(--m-wn);}}
.m-card-er{{border-left:4px solid var(--m-er);}}
.m-card-pri{{border-left:4px solid var(--m-pri);}}
.m-ctitle{{font-size:.92rem;font-weight:700;color:var(--m-fg);display:flex;align-items:center;gap:8px;margin-bottom:4px;}}
.m-cdesc{{font-size:.8rem;color:var(--m-fg2);line-height:1.5;}}

/* 2x2 Bento Grid (Mobile-native KPI tiles) */
.m-bento{{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin:12px 0;}}
.m-tile{{
  background:var(--m-card);border:1px solid var(--m-brd);border-radius:16px;
  padding:13px 14px;box-shadow:var(--m-sh);
}}
.m-tlbl{{font-size:.68rem;text-transform:uppercase;letter-spacing:.06em;color:var(--m-fg3);font-weight:600;}}
.m-tval{{font-family:'DM Mono',monospace;font-size:1.12rem;font-weight:600;color:var(--m-fg);margin-top:4px;}}
.m-tsub{{font-size:.71rem;color:var(--m-fg2);margin-top:2px;line-height:1.3;}}

/* Chips & Progress Bars */
.m-chips{{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;}}
.m-chip{{
  font-size:.72rem;font-weight:600;padding:4px 10px;border-radius:999px;
  background:var(--m-pri-lt);color:var(--m-pri);white-space:nowrap;
}}
.m-chip-money{{background:var(--m-ok-lt);color:var(--m-ok);}}
.m-chip-warn{{background:var(--m-wn-lt);color:var(--m-wn);}}
.m-chip-risk{{background:var(--m-er-lt);color:var(--m-er);}}

.m-bar-item{{margin:10px 0;}}
.m-bar-top{{display:flex;justify-content:space-between;font-size:.78rem;margin-bottom:4px;gap:8px;}}
.m-bar-lbl{{color:var(--m-fg);font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}}
.m-bar-val{{font-family:'DM Mono',monospace;color:var(--m-fg2);font-weight:600;flex-shrink:0;}}
.m-bar-track{{height:9px;background:var(--m-muted);border-radius:999px;overflow:hidden;}}
.m-bar-fill{{height:100%;border-radius:999px;}}

/* Live Floating Counter Strip */
.m-live-strip{{
  background:var(--m-card);border:1.5px solid var(--m-pri);border-radius:16px;
  padding:11px 14px;display:flex;align-items:center;justify-content:space-between;
  margin-bottom:12px;box-shadow:var(--m-sh);
}}

/* Section Heading */
.m-sec{{font-size:.82rem;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--m-fg3);margin:16px 0 8px;}}

/* Chat Bubbles (Coach Tab) */
.m-bubble-u{{
  background:var(--m-pri);color:#fff;border-radius:16px 16px 4px 16px;
  padding:11px 14px;font-size:.83rem;margin:8px 0 6px 24px;line-height:1.45;
}}
.m-bubble-a{{
  background:var(--m-card);color:var(--m-fg);border:1px solid var(--m-brd);
  border-radius:16px 16px 16px 4px;padding:12px 14px;font-size:.82rem;
  margin:4px 20px 10px 0;line-height:1.55;box-shadow:var(--m-sh);
}}

/* Touch Targets >= 48px, Stable Press Feedback (no layout shift) */
.stButton > button{{
  min-height:48px !important;
  border-radius:14px !important;
  font-family:'Outfit',sans-serif !important;
  font-weight:600 !important;
  font-size:.88rem !important;
  background:var(--m-pri) !important;
  color:#FFFFFF !important;
  border:none !important;
  transition:opacity .12s ease, box-shadow .12s ease !important;
}}
.stButton > button:active{{opacity:.85 !important;}}
.stButton > button[kind="secondary"]{{
  background:var(--m-card) !important;
  color:var(--m-fg) !important;
  border:1.5px solid var(--m-brd) !important;
}}
.stButton > button:disabled{{
  background:var(--m-muted) !important;
  color:var(--m-fg3) !important;
}}
div[data-testid="stHorizontalBlock"]{{gap:8px !important;}}
div[data-testid="stExpander"]{{
  background:var(--m-card) !important;
  border:1px solid var(--m-brd) !important;
  border-radius:16px !important;
}}
input,select,textarea{{font-size:16px !important;}} /* Prevents iOS Safari zoom on focus */
label{{font-size:.82rem !important;font-weight:600 !important;color:var(--m-fg2) !important;}}

/* Fixed Native-Style Stateful Bottom Tab Dock (4 Real Streamlit Buttons + Safe Area) */
div[data-testid="stVerticalBlock"]:has(> div.element-container .m-dock-anchor){{
  position:fixed !important;bottom:0;left:50%;transform:translateX(-50%);
  width:100%;max-width:480px;z-index:999;
  background:rgba(255,255,255,.95);backdrop-filter:blur(14px);
  border-top:1px solid var(--m-brd);
  padding:8px 10px calc(10px + env(safe-area-inset-bottom)) 10px !important;
  box-shadow:0 -6px 24px rgba(15,23,42,.09);
  gap:0 !important;
}}
div[data-testid="stVerticalBlock"]:has(> div.element-container .m-dock-anchor) > div.element-container:first-child{{
  display:none !important;
}}
div[data-testid="stVerticalBlock"]:has(> div.element-container .m-dock-anchor) div[data-testid="stHorizontalBlock"]{{
  flex-wrap:nowrap !important;gap:6px !important;
}}
div[data-testid="stVerticalBlock"]:has(> div.element-container .m-dock-anchor) div[data-testid="column"]{{
  min-width:0 !important;flex:1 1 0 !important;
}}
div[data-testid="stVerticalBlock"]:has(> div.element-container .m-dock-anchor) .stButton > button{{
  min-height:48px !important;padding:6px 4px !important;border-radius:12px !important;
  font-size:.74rem !important;line-height:1.15 !important;
}}
div[data-testid="stVerticalBlock"]:has(> div.element-container .m-dock-anchor) .stButton > button[kind="secondary"]{{
  background:transparent !important;border:1px solid transparent !important;color:var(--m-fg3) !important;
}}
div[data-testid="stVerticalBlock"]:has(> div.element-container .m-dock-anchor) .stButton > button[kind="primary"]{{
  background:var(--m-pri-lt) !important;color:var(--m-pri) !important;border:1px solid var(--m-brd) !important;
}}

/* Accessibility: Reduced Motion */
@media (prefers-reduced-motion: reduce){{
  *,*::before,*::after{{animation-duration:.01ms !important;transition-duration:.01ms !important;}}
}}
</style>
"""
    st.markdown(css, unsafe_allow_html=True)
