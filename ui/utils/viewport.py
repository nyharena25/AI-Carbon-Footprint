"""
ui/utils/viewport.py — 100% automatic screen-size & mobile device detection (no manual buttons).

Works seamlessly across:
  - Real iOS / Android phones (instant server-side User-Agent detection)
  - Mobile Simulator browser extensions & Chrome DevTools emulation (live viewport width <= 768px)
  - Resizing desktop browser windows narrower/wider than 768px (auto-switches both ways)
"""

from __future__ import annotations

import re

import streamlit as st
import streamlit.components.v1 as components

MOBILE_BREAKPOINT_PX = 768

_MOBILE_UA_RE = re.compile(
    r"Android|iPhone|iPod|BlackBerry|IEMobile|Opera Mini|Mobile|webOS",
    re.IGNORECASE,
)


def _is_mobile_user_agent() -> bool:
    try:
        headers = getattr(st, "context", None)
        hdr_map = getattr(headers, "headers", None) or {}
        ua = hdr_map.get("User-Agent") or hdr_map.get("user-agent") or ""
        return bool(_MOBILE_UA_RE.search(ua))
    except Exception:
        return False


def detect_mobile_mode() -> bool:
    """
    Determine whether to render the dedicated Mobile Page and mount a live
    client-side viewport watcher that automatically switches on screen size changes.
    """
    qp = st.query_params
    vp = str(qp.get("vp", "")).lower()

    if vp == "mobile":
        is_mobile = True
    elif vp == "desktop":
        is_mobile = False
    else:
        is_mobile = _is_mobile_user_agent()

    current_mode = "mobile" if is_mobile else "desktop"

    # Always mount a lightweight zero-height watcher against window.parent.innerWidth.
    # Handles Mobile Simulator extensions, DevTools device emulation, and live window resizes.
    components.html(
        f"""
        <script>
        (function() {{
          const BP = {MOBILE_BREAKPOINT_PX};
          const CURRENT = "{current_mode}";
          function syncViewport() {{
            try {{
              const win = window.parent || window;
              const w = win.innerWidth || win.document.documentElement.clientWidth || 0;
              if (!w) return;
              const desired = w <= BP ? "mobile" : "desktop";
              if (desired !== CURRENT) {{
                const url = new URL(win.location.href);
                url.searchParams.delete("view");
                url.searchParams.set("vp", desired);
                win.location.replace(url.toString());
              }}
            }} catch (e) {{}}
          }}
          syncViewport();
          try {{
            const win = window.parent || window;
            if (!win.__carbonosResizeBound) {{
              win.__carbonosResizeBound = true;
              let timer = null;
              win.addEventListener("resize", function() {{
                clearTimeout(timer);
                timer = setTimeout(function() {{
                  const w = win.innerWidth || win.document.documentElement.clientWidth || 0;
                  if (!w) return;
                  const desired = w <= BP ? "mobile" : "desktop";
                  const url = new URL(win.location.href);
                  const active = url.searchParams.get("vp");
                  if (active !== desired) {{
                    url.searchParams.delete("view");
                    url.searchParams.set("vp", desired);
                    win.location.replace(url.toString());
                  }}
                }}, 220);
              }});
            }}
          }} catch (e) {{}}
        }})();
        </script>
        """,
        height=0,
    )

    return is_mobile
