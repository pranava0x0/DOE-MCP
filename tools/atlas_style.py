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
header{background:#edf4ff;color:var(--ink);padding:20px 0 12px;border:0;box-shadow:inset 0 3px #174ea6}
header h1{font:700 clamp(1.55rem,3vw,2.1rem)/1.2 var(--sans);letter-spacing:-.02em;margin:0 0 8px;max-width:none}
header .tagline{color:var(--ink);max-width:65ch;font-size:1rem;margin:0 0 6px}
.independent{font-size:.8rem;color:var(--muted);margin:0}
#overview{padding:8px 0 24px}#overview-demos{margin:0;font-size:1.2rem}
.demo-note{font-size:.9rem;color:var(--muted);margin:4px 0 12px}
.demo-search{margin:12px 0}.demo-search label{font-size:.9rem}.demo-search input{padding:10px 12px}
#demo-count{font-size:.8rem;color:var(--muted);margin:4px 0}
.demo-link{border-radius:4px;box-shadow:none;background:#fff;border-left:3px solid #0e7490}
.demo-link strong{color:#155e75;font:650 1.05rem/1.4 var(--sans)}
.demo-link:hover{background:#edf9f7;border-color:#0e7490}
"""

DEMO_CSS = """
:root{background:#fff;color:#202630}
header{background:#edf4ff;color:#202630;border:0;border-bottom:1px solid #cbd2dc}
header a{color:#174ea6}header h1,article h2{font-family:system-ui,sans-serif;letter-spacing:-.02em}
header h1{font-weight:700;font-size:clamp(1.7rem,4vw,2.4rem)}#picker{background:#fff}
article{border-radius:4px;box-shadow:none}.answer{color:#202630}
.atlas-chart{padding:clamp(14px,2.5vw,26px);background:#f3f5f7;border:1px solid #cbd2dc;border-radius:4px;margin:16px 0}
.atlas-chart figcaption{font:650 1.05rem/1.4 system-ui,sans-serif;margin-bottom:14px}
.atlas-bar{display:grid;grid-template-columns:minmax(6rem,1fr) 2fr 3.5rem;align-items:center;gap:10px;margin:9px 0;font-size:.9rem}
.atlas-track{height:12px;background:#fff}.atlas-track i{display:block;height:100%;background:#174ea6}
.atlas-bar b{font-variant-numeric:tabular-nums;text-align:right}.atlas-chart small{color:#4b5563}
"""
