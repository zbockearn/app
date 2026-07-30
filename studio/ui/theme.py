"""Professional dark theme assets for the Gradio studio."""
from __future__ import annotations

CSS = r"""
:root { --glass: rgba(18,24,38,.74); --line: rgba(255,255,255,.12); --accent:#7c5cff; --cyan:#29d3ff; }
.gradio-container { background: radial-gradient(circle at top left,#18213f 0,#090b12 38%,#05060a 100%) !important; color:#eef2ff !important; font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important; }
#app-shell { max-width: 1500px; margin: 0 auto; }
.glass-card { background: linear-gradient(145deg, rgba(255,255,255,.10), rgba(255,255,255,.035)); border: 1px solid var(--line); border-radius: 24px; padding: 20px; box-shadow: 0 24px 70px rgba(0,0,0,.35); backdrop-filter: blur(18px); }
.hero { min-height: 164px; background: linear-gradient(135deg, rgba(124,92,255,.35), rgba(41,211,255,.12)); border-radius: 28px; padding: 28px; border: 1px solid var(--line); }
.hero h1 { font-size: 38px; line-height: 1; margin: 0 0 12px 0; letter-spacing: -.04em; }
.hero p { color: #b8c3e6; font-size: 16px; margin: 0; }
.metric { background: rgba(8,12,22,.72); border: 1px solid var(--line); border-radius: 20px; padding: 16px; }
.metric .label { color:#9ba8ca; font-size: 12px; text-transform: uppercase; letter-spacing: .12em; }
.metric .value { font-size: 26px; font-weight: 800; margin-top: 8px; }
.status-dot { width:10px; height:10px; display:inline-block; border-radius:99px; background:#32d583; box-shadow:0 0 24px #32d583; margin-right:8px; }
.sidebar-note { color:#a9b7dc; font-size: 13px; line-height: 1.55; }
button.primary { background: linear-gradient(135deg,var(--accent),var(--cyan)) !important; border:0 !important; border-radius: 14px !important; box-shadow: 0 16px 36px rgba(124,92,255,.28) !important; }
textarea, input, select { border-radius: 14px !important; background: rgba(8,12,22,.72) !important; border: 1px solid var(--line) !important; color: #eef2ff !important; }
.tabs { border-radius: 22px !important; }
.footer { color:#7d89aa; text-align:center; padding:18px; }
.waveform { min-height: 94px; border-radius: 18px; background: repeating-linear-gradient(90deg, rgba(41,211,255,.18) 0 4px, transparent 4px 14px), linear-gradient(135deg, rgba(124,92,255,.16), rgba(41,211,255,.08)); border: 1px solid var(--line); }
"""
