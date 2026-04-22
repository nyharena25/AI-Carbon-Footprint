"""
ui/utils/icons.py — Abstract SVG icon library (no emojis)
All icons are inline SVG strings, safe for st.markdown(unsafe_allow_html=True).
"""


def ico(name: str, size: int = 16, color: str = "currentColor") -> str:
    a = (
        f'width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"'
    )
    P = {
        "leaf":     f'<svg {a}><path d="M17 8C8 10 5.9 16.17 3.82 19c0 0 5.18-1 9.18-5 0 0-3 4-7 4 3 1 9-1 13-10a10 10 0 000-8 10 10 0 00-2 8z"/></svg>',
        "building": f'<svg {a}><rect x="3" y="3" width="18" height="18" rx="1"/><path d="M9 22V12h6v10M3 9h18M3 15h18"/></svg>',
        "person":   f'<svg {a}><circle cx="12" cy="7" r="4"/><path d="M6 21v-2a6 6 0 0112 0v2"/></svg>',
        "family":   f'<svg {a}><circle cx="7" cy="8" r="3"/><circle cx="17" cy="8" r="3"/><path d="M4 21v-2a4 4 0 018 0v2M13 21v-2a4 4 0 018 0v2"/></svg>',
        "zap":      f'<svg {a}><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
        "flame":    f'<svg {a}><path d="M12 2c0 0-2 4-2 8a4 4 0 008 0c0-2-1-4-2-5 0 0-1 2-3 2-1 0-1-1-1-5z"/><path d="M12 22c-4 0-6-2-6-5s2-5 6-5 6 2 6 5-2 5-6 5z"/></svg>',
        "plane":    f'<svg {a}><path d="M22 2L11 13"/><path d="M22 2L15 22l-4-9-9-4 20-7z"/></svg>',
        "car":      f'<svg {a}><rect x="2" y="11" width="20" height="8" rx="2"/><path d="M6 11V9a2 2 0 012-2h8a2 2 0 012 2v2"/><circle cx="7" cy="19" r="1.5"/><circle cx="17" cy="19" r="1.5"/></svg>',
        "cloud":    f'<svg {a}><path d="M18 10h-1.26A8 8 0 105 20h13a5 5 0 000-10z"/></svg>',
        "trash":    f'<svg {a}><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2"/></svg>',
        "file":     f'<svg {a}><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
        "check":    f'<svg {a}><polyline points="20 6 9 17 4 12"/></svg>',
        "x":        f'<svg {a}><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
        "arrow-r":  f'<svg {a}><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>',
        "sparkle":  f'<svg {a}><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>',
        "tree":     f'<svg {a}><path d="M12 22V16"/><path d="M9 16l3-3 3 3"/><path d="M6 12l6-6 6 6"/><path d="M3 8l9-7 9 7"/></svg>',
        "globe":    f'<svg {a}><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 010 20M12 2a15.3 15.3 0 000 20"/></svg>',
        "clock":    f'<svg {a}><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
        "map-pin":  f'<svg {a}><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0118 0z"/><circle cx="12" cy="10" r="3"/></svg>',
        "target":   f'<svg {a}><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>',
        "download": f'<svg {a}><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>',
        "briefcase":f'<svg {a}><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 00-2-2h-4a2 2 0 00-2 2v2"/></svg>',
        "bar-chart":f'<svg {a}><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>',
        "calendar": f'<svg {a}><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>',
        "repeat":   f'<svg {a}><polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 014-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 01-4 4H3"/></svg>',
    }
    return P.get(name, P["sparkle"])
