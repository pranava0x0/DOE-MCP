"""Shared masthead and demo styling for the static site."""

FIELD_CASES = {
    "world-desalination-electricity": "water",
    "world-coefficient-gaps": "emissions",
    "world-retirement-parameters": "power",
    "world-crop-rates": "land",
    "world-capture-residual": "power",
    "world-industry-response": "economy",
}


ATLAS_CSS = """
:root{--paper:#fff;--ink:#202630;--muted:#4b5563;--faint:#526070;--line:#cbd2dc;
 --panel:#f3f5f7;--accent:#174ea6;--accent-rgb:23,78,166;--accent-soft:#eaf1fc;--navy:#172b4d;--measure:72rem}
.util{background:#172b4d}.util a{color:#fff}
.toc-brand{font:700 1.05rem var(--sans)}
header{background:#fff;color:var(--ink);padding:clamp(24px,4vw,48px) 0 20px}
header h1{font:700 clamp(2rem,4vw,3rem)/1.15 var(--sans);letter-spacing:-.025em;max-width:24ch;margin:0 0 18px}
header .tagline{color:var(--ink);max-width:64ch;font-size:1.05rem}
header .free{color:var(--muted);max-width:76ch;font-size:.9rem}
.atlas-actions{display:flex;align-items:center;flex-wrap:wrap;gap:1rem;margin:20px 0}
.atlas-actions a{font-weight:600;text-underline-offset:4px}
.atlas-actions .primary{display:inline-block;background:var(--accent);color:white;border-radius:4px;padding:9px 14px;text-decoration:none}
.atlas-inventory{margin-top:24px;padding-top:20px;border-top:1px solid var(--line)}
#genesis-mission{font:700 clamp(1.5rem,3vw,2rem)/1.25 var(--sans);margin:24px 0 0;scroll-margin-top:var(--location-offset,4rem)}
.demo-link{border-radius:4px;box-shadow:none;background:#fff}
.demo-link strong{color:var(--accent);font:650 1.05rem/1.4 var(--sans)}
.demo-link:hover{background:var(--panel)}
@media(max-width:650px){.atlas-actions{gap:12px 20px;font-size:.95rem}.demo-link[data-field] span{display:block}.demo-link[data-field]{gap:7px}}
"""

DEMO_CSS = """
:root{background:#fff;color:#202630}
header{background:#fff;color:#202630;border:0;border-bottom:1px solid #cbd2dc}
header a{color:#174ea6}header h1,article h2{font-family:system-ui,sans-serif;letter-spacing:-.02em}
header h1{font-weight:700;font-size:clamp(1.7rem,4vw,2.4rem)}#picker{background:#fff}
article{border-radius:4px;box-shadow:none}.answer{color:#202630}
.atlas-chart{padding:clamp(14px,2.5vw,26px);background:#f3f5f7;border:1px solid #cbd2dc;border-radius:4px;margin:16px 0}
.atlas-chart figcaption{font:650 1.05rem/1.4 system-ui,sans-serif;margin-bottom:14px}
.atlas-bar{display:grid;grid-template-columns:minmax(6rem,1fr) 2fr 3.5rem;align-items:center;gap:10px;margin:9px 0;font-size:.9rem}
.atlas-track{height:12px;background:#fff}.atlas-track i{display:block;height:100%;background:#174ea6}
.atlas-bar b{font-variant-numeric:tabular-nums;text-align:right}.atlas-chart small{color:#4b5563}
"""
