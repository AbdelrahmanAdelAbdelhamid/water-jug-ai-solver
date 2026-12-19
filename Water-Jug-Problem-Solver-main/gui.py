"""Water Jug AI Studio — MAX EDITION Interactive GUI.

Self-contained replacement for gui.py using Python's standard library
(http.server, json, threading, webbrowser) + HTML5 Canvas 60fps shallow-water
spring physics, animated water-tanker trucks with spinning wheels & headlights,
3-phase physical jug-lifting pour choreography, tank-FULL valve steam bursts,
fireworks goal celebration, rotating conic-gradient hover/before/after effects,
crisp SVG icons, 4 live switchable themes, and studio-grade layered Web Audio
water sound effects.

NO core AI algorithm files are modified and NO extra pip packages required.

Run via:
    python main.py
"""
import base64
import io
import json
import threading
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from problem import Problem, maybe_solvable
from search import ALGORITHMS, run_all, astar
from heuristics import HEURISTICS
from heuristic_check import check_heuristic
from compare import run_instances
from tree_view import draw_tree

_PLOT_LOCK = threading.Lock()


def read_inputs(caps_text, target_text):
    """Turn the text inputs into (caps, target). Raises ValueError with a clear message."""
    try:
        caps = [int(x) for x in str(caps_text).replace(" ", "").split(",") if x]
        target = int(target_text)
    except ValueError:
        raise ValueError("Use whole numbers, e.g. jugs = 4,3 and target = 2")
    if len(caps) not in (2, 3):
        raise ValueError("Enter 2 or 3 jug capacities separated by commas")
    if min(caps) <= 0 or target <= 0:
        raise ValueError("All numbers must be positive")
    return caps, target


def _serialize_result(r):
    return {
        "name": r.name,
        "found": bool(r.found),
        "steps": int(r.steps) if r.found else None,
        "cost": r.cost if r.found else None,
        "expanded": int(r.expanded),
        "time_ms": round(r.time * 1000, 3),
        "note": r.note or "",
        "path": [
            {"action": action, "state": list(state), "cost": cost}
            for action, state, cost in r.path
        ] if r.found else [],
    }


def _render_tree_png_clean(problem):
    """Render tree_view.draw_tree into a crisp PNG encoded as base64."""
    with _PLOT_LOCK:
        fig = plt.figure(figsize=(13.5, 6.8), facecolor="#f8fafc")
        ax = fig.add_axes([0.02, 0.02, 0.96, 0.92], facecolor="#f8fafc")
        draw_tree(problem, ax, depth=3 if problem.n == 2 else 2)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=135, facecolor="#f8fafc", bbox_inches="tight")
        plt.close(fig)
        return base64.b64encode(buf.getvalue()).decode("ascii")


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en" data-theme="ocean">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Water Jug AI Studio • MAX</title>
<style>
  @property --angle {
    syntax: '<angle>';
    initial-value: 0deg;
    inherits: false;
  }

  /* ================= HARMONIZED THEME SYSTEM ================= */
  :root, html[data-theme="ocean"] {
    --bg: #020812;
    --bg-mid: #07162b;
    --card: rgba(8, 21, 40, 0.72);
    --border: rgba(56, 189, 248, 0.22);
    --border-bright: rgba(125, 211, 252, 0.65);
    --text: #f0f7ff;
    --muted: #8ea9c9;
    --accent: #38bdf8;
    --accent2: #2563eb;
    --accent-soft: rgba(56, 189, 248, 0.16);
    --accent-glow: rgba(56, 189, 248, 0.48);
    --emerald: #10b981;
    --rose: #fb7185;
    --amber: #fbbf24;
    --violet: #a78bfa;
    --radius: 18px;
    --shadow: 0 24px 64px rgba(0, 0, 0, 0.56);
  }
  html[data-theme="aurora"] {
    --bg: #060412;
    --bg-mid: #160c36;
    --card: rgba(20, 12, 46, 0.72);
    --border: rgba(167, 139, 250, 0.25);
    --border-bright: rgba(232, 121, 249, 0.65);
    --accent: #c084fc;
    --accent2: #ec4899;
    --accent-soft: rgba(192, 132, 252, 0.16);
    --accent-glow: rgba(192, 132, 252, 0.5);
  }
  html[data-theme="emerald"] {
    --bg: #02100d;
    --bg-mid: #06241d;
    --card: rgba(6, 30, 24, 0.72);
    --border: rgba(52, 211, 153, 0.24);
    --border-bright: rgba(110, 231, 183, 0.65);
    --accent: #34d399;
    --accent2: #0891b2;
    --accent-soft: rgba(52, 211, 153, 0.16);
    --accent-glow: rgba(52, 211, 153, 0.48);
  }
  html[data-theme="sunset"] {
    --bg: #120704;
    --bg-mid: #2a120a;
    --card: rgba(36, 17, 11, 0.72);
    --border: rgba(251, 191, 36, 0.24);
    --border-bright: rgba(253, 224, 71, 0.62);
    --accent: #fbbf24;
    --accent2: #f97316;
    --accent-soft: rgba(251, 191, 36, 0.16);
    --accent-glow: rgba(251, 146, 60, 0.5);
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: radial-gradient(ellipse at 50% 0%, var(--bg-mid), var(--bg) 70%);
    color: var(--text);
    min-height: 100vh;
    overflow-x: hidden;
    position: relative;
  }

  #ambientCanvas {
    position: fixed;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    z-index: 0;
  }

  #cursorGlow {
    position: fixed;
    width: 480px; height: 480px;
    border-radius: 50%;
    pointer-events: none;
    z-index: 1;
    transform: translate(-50%, -50%);
    background: radial-gradient(circle, var(--accent-soft) 0%, transparent 65%);
    opacity: 0.8;
  }

  .grid-overlay {
    position: fixed;
    inset: 0;
    background-image:
      linear-gradient(rgba(255,255,255,0.025) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255,255,255,0.025) 1px, transparent 1px);
    background-size: 44px 44px;
    mask-image: radial-gradient(ellipse at 50% 45%, #000 32%, transparent 88%);
    pointer-events: none;
    z-index: 0;
  }

  .app {
    position: relative;
    z-index: 2;
    max-width: 1620px;
    margin: 0 auto;
    padding: 14px 18px 20px;
    display: flex;
    flex-direction: column;
    gap: 14px;
    min-height: 100vh;
  }

  @keyframes spinBorder { to { --angle: 360deg; } }
  @keyframes sheenSweep {
    0% { transform: translateX(-140%) skewX(-20deg); }
    65%, 100% { transform: translateX(220%) skewX(-20deg); }
  }
  @keyframes floatY {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-4px); }
  }
  @keyframes pulseRing {
    0% { box-shadow: 0 0 0 0 var(--accent-glow); }
    70% { box-shadow: 0 0 0 11px rgba(0,0,0,0); }
    100% { box-shadow: 0 0 0 0 rgba(0,0,0,0); }
  }
  @keyframes goalBounce {
    0% { transform: scale(0.4) rotate(-8deg); opacity: 0; }
    60% { transform: scale(1.14) rotate(2deg); opacity: 1; }
    100% { transform: scale(1) rotate(0deg); opacity: 1; }
  }

  /* ================= HEADER ================= */
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    padding: 12px 20px;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    backdrop-filter: blur(24px) saturate(150%);
    box-shadow: var(--shadow), inset 0 1px 0 rgba(255,255,255,0.1);
    position: relative;
    overflow: hidden;
    flex-wrap: wrap;
  }
  header::after {
    content: "";
    position: absolute;
    left: 0; right: 0; bottom: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--accent), var(--accent2), transparent);
    opacity: 0.85;
  }

  .brand { display: flex; align-items: center; gap: 14px; }
  .logo-box {
    width: 48px; height: 48px;
    border-radius: 15px;
    background: linear-gradient(135deg, var(--accent), var(--accent2));
    display: grid;
    place-items: center;
    box-shadow: 0 0 32px var(--accent-glow), inset 0 1px 1px rgba(255,255,255,0.5);
    animation: floatY 3.4s ease-in-out infinite;
    position: relative;
    overflow: hidden;
  }
  .logo-box::after {
    content: "";
    position: absolute;
    inset: -30%;
    background: linear-gradient(110deg, transparent 35%, rgba(255,255,255,0.5) 50%, transparent 65%);
    animation: sheenSweep 3.8s infinite;
  }
  .brand h1 {
    font-size: 1.28rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    background: linear-gradient(90deg, #fff, var(--accent), #fff);
    background-size: 200% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: gradFlow 5s linear infinite;
  }
  @keyframes gradFlow { to { background-position: 200% center; } }
  .brand p { font-size: 0.76rem; color: var(--muted); margin-top: 2px; }

  .header-right { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .theme-swatches {
    display: flex; align-items: center; gap: 6px;
    padding: 5px 9px; border-radius: 999px;
    background: rgba(0,0,0,0.34); border: 1px solid var(--border);
  }
  .swatch {
    width: 19px; height: 19px; border-radius: 50%;
    border: 2px solid transparent; cursor: pointer;
    transition: transform 0.2s cubic-bezier(.34,1.56,.64,1), border-color 0.2s;
  }
  .swatch:hover { transform: scale(1.28) rotate(12deg); }
  .swatch.active { border-color: #fff; box-shadow: 0 0 12px #fff; }

  .pill-btn {
    display: inline-flex; align-items: center; gap: 7px;
    padding: 7px 14px; border-radius: 999px;
    font-size: 0.76rem; font-weight: 700;
    border: 1px solid var(--border);
    background: rgba(255,255,255,0.06);
    color: var(--text); cursor: pointer;
    transition: all 0.22s cubic-bezier(.22,1,.36,1);
    position: relative; overflow: hidden;
  }
  .pill-btn::after {
    content: ""; position: absolute; inset: 0; width: 45%;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.22), transparent);
    transform: translateX(-160%) skewX(-20deg);
  }
  .pill-btn:hover::after { animation: sheenSweep 0.75s ease; }
  .pill-btn:hover { background: var(--accent-soft); border-color: var(--border-bright); transform: translateY(-2px); }
  .pill-btn.active { border-color: var(--accent); background: var(--accent-soft); box-shadow: 0 0 18px var(--accent-glow); }

  .status-pill {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 7px 13px; border-radius: 999px;
    font-size: 0.74rem; font-weight: 700;
    color: #a7f3d0; background: rgba(16,185,129,0.14);
    border: 1px solid rgba(16,185,129,0.4);
  }
  .dot {
    width: 8px; height: 8px; border-radius: 50%;
    background: var(--emerald); box-shadow: 0 0 12px var(--emerald);
    animation: pulseRing 1.9s infinite;
  }

  /* ================= WORKSPACE GRID ================= */
  .workspace {
    display: grid;
    grid-template-columns: 292px 1fr 380px;
    gap: 14px;
    flex: 1;
  }

  .panel {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    backdrop-filter: blur(22px) saturate(150%);
    box-shadow: var(--shadow), inset 0 1px 0 rgba(255,255,255,0.09);
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 13px;
    position: relative;
    transition: border-color 0.25s ease, transform 0.18s ease, box-shadow 0.25s ease;
  }
  .panel:hover { border-color: rgba(255,255,255,0.22); }

  .section-title {
    font-size: 0.7rem;
    font-weight: 800;
    letter-spacing: 0.11em;
    text-transform: uppercase;
    color: var(--accent);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
  }
  .section-title .st-left { display: inline-flex; align-items: center; gap: 6px; }
  svg.ico { width: 15px; height: 15px; flex-shrink: 0; stroke: currentColor; fill: none; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }

  label { display: flex; align-items: center; gap: 5px; font-size: 0.76rem; color: var(--muted); margin-bottom: 6px; font-weight: 600; }

  input[type="text"], input[type="number"] {
    width: 100%;
    background: rgba(2,8,18,0.72);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 10px 12px;
    color: var(--text);
    font-size: 0.92rem;
    font-family: 'JetBrains Mono', 'Consolas', monospace;
    outline: none;
    transition: all 0.2s ease;
  }
  input:focus {
    border-color: var(--accent);
    box-shadow: 0 0 0 3px var(--accent-soft), 0 0 20px var(--accent-glow);
    transform: translateY(-1px);
  }
  .input-row { display: grid; grid-template-columns: 1.55fr 1fr; gap: 10px; }

  /* Preset chips with ::after sheen */
  .presets { display: flex; flex-wrap: wrap; gap: 6px; }
  .chip {
    background: var(--accent-soft);
    border: 1px solid var(--border);
    color: var(--text);
    font-size: 0.72rem; font-family: 'JetBrains Mono', monospace; font-weight: 600;
    padding: 5px 10px; border-radius: 9px; cursor: pointer;
    position: relative; overflow: hidden;
    transition: all 0.22s cubic-bezier(.34,1.56,.64,1);
  }
  .chip::before {
    content: ""; position: absolute; inset: 0;
    background: linear-gradient(120deg, transparent, rgba(255,255,255,0.28), transparent);
    transform: translateX(-120%); transition: transform 0.5s ease;
  }
  .chip:hover::before { transform: translateX(120%); }
  .chip:hover {
    border-color: var(--accent);
    transform: translateY(-2px) scale(1.06);
    box-shadow: 0 6px 18px var(--accent-glow);
  }

  /* Algorithm buttons with rotating conic-gradient active border */
  .algo-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }
  .algo-btn {
    background: rgba(2,8,18,0.64);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 10px;
    color: var(--text);
    font-size: 0.84rem; font-weight: 700;
    cursor: pointer; text-align: center;
    position: relative; overflow: hidden;
    transition: all 0.22s cubic-bezier(.34,1.56,.64,1);
  }
  .algo-btn::after {
    content: ""; position: absolute; inset: 0;
    background: linear-gradient(120deg, transparent, rgba(255,255,255,0.2), transparent);
    transform: translateX(-120%); transition: transform 0.45s ease;
  }
  .algo-btn:hover::after { transform: translateX(120%); }
  .algo-btn:hover { border-color: var(--border-bright); transform: translateY(-2px) scale(1.02); }
  .algo-btn.active {
    background: linear-gradient(135deg, var(--accent-soft), rgba(255,255,255,0.08));
    border: 2px solid transparent;
    background-clip: padding-box;
    box-shadow: 0 0 24px var(--accent-glow);
    color: #fff;
  }
  .algo-btn.active::before {
    content: "";
    position: absolute;
    inset: -2px;
    border-radius: 13px;
    padding: 2px;
    background: conic-gradient(from var(--angle), var(--accent), var(--accent2), #fff, var(--accent));
    -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
    -webkit-mask-composite: xor;
    mask-composite: exclude;
    animation: spinBorder 3s linear infinite;
    pointer-events: none;
  }

  /* Primary glowing animated button */
  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 8px;
    border: none; border-radius: 14px; padding: 11px 14px;
    font-size: 0.88rem; font-weight: 700; cursor: pointer;
    font-family: inherit; color: #fff;
    position: relative; overflow: hidden;
    transition: all 0.24s cubic-bezier(.34,1.56,.64,1);
  }
  .btn:disabled { opacity: 0.45; cursor: not-allowed; }
  .btn-primary {
    width: 100%; padding: 13px; font-size: 0.94rem;
    background: linear-gradient(135deg, var(--accent), var(--accent2));
    box-shadow: 0 12px 30px var(--accent-glow), inset 0 1px 1px rgba(255,255,255,0.4);
  }
  .btn-primary::before {
    content: ""; position: absolute; inset: 0; width: 42%;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.38), transparent);
    transform: translateX(-160%) skewX(-20deg);
    animation: sheenSweep 3.2s infinite;
  }
  .btn-primary:hover:not(:disabled) {
    transform: translateY(-3px) scale(1.02);
    box-shadow: 0 16px 40px var(--accent-glow);
  }
  .btn-primary:active:not(:disabled) { transform: scale(0.97); }

  .btn-secondary {
    width: 100%;
    background: rgba(255,255,255,0.045);
    border: 1px solid var(--border);
    color: var(--text);
    justify-content: flex-start;
    padding: 10px 13px; font-weight: 600;
  }
  .btn-secondary svg { color: var(--accent); transition: transform 0.22s ease; }
  .btn-secondary::after {
    content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px;
    background: linear-gradient(180deg, var(--accent), var(--accent2));
    transform: scaleY(0); transition: transform 0.22s ease;
  }
  .btn-secondary:hover:not(:disabled) {
    background: var(--accent-soft);
    border-color: var(--border-bright);
    transform: translateX(5px);
    box-shadow: 0 8px 22px rgba(0,0,0,0.3);
  }
  .btn-secondary:hover:not(:disabled)::after { transform: scaleY(1); }
  .btn-secondary:hover:not(:disabled) svg { transform: scale(1.18) rotate(-6deg); }

  .tools-stack { display: flex; flex-direction: column; gap: 8px; margin-top: auto; }

  /* ================= CENTER STAGE ================= */
  .stage-panel { padding: 14px; justify-content: space-between; }
  .stage-hud {
    display: flex; align-items: center; justify-content: space-between;
    flex-wrap: wrap; gap: 10px; padding: 10px 14px;
    background: rgba(2,8,18,0.62); border: 1px solid var(--border); border-radius: 13px;
  }
  .step-badge {
    font-family: 'JetBrains Mono', monospace; font-size: 0.84rem; font-weight: 700;
    color: var(--accent); background: var(--accent-soft);
    border: 1px solid var(--border-bright); padding: 5px 12px; border-radius: 9px;
    animation: pulseRing 2.6s infinite;
  }
  .action-title { font-size: 1.05rem; font-weight: 800; color: #fff; display: flex; align-items: center; gap: 8px; }
  .goal-tag {
    background: linear-gradient(90deg, #10b981, #059669, #34d399);
    background-size: 200% auto;
    color: #fff; font-size: 0.72rem; font-weight: 800;
    padding: 5px 12px; border-radius: 999px; letter-spacing: 0.06em;
    box-shadow: 0 0 26px rgba(16,185,129,0.75);
    animation: goalBounce 0.55s ease, gradFlow 2.2s linear infinite;
  }
  .delta-pill { font-family: 'JetBrains Mono', monospace; font-size: 0.76rem; font-weight: 700; padding: 4px 10px; border-radius: 9px; }
  .delta-pill.pos { background: rgba(16,185,129,0.2); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.45); }
  .delta-pill.neg { background: rgba(244,63,94,0.2); color: #fda4af; border: 1px solid rgba(244,63,94,0.45); }

  .canvas-wrap {
    position: relative;
    flex: 1;
    min-height: 495px;
    border-radius: 16px;
    overflow: hidden;
    background: radial-gradient(ellipse at 50% 70%, rgba(14,165,233,0.14) 0%, rgba(3,9,20,0.88) 64%, rgba(2,6,14,0.96) 100%);
    border: 1px solid var(--border);
    cursor: crosshair;
    box-shadow: inset 0 0 40px rgba(0,0,0,0.55);
  }
  canvas#jugCanvas { width: 100%; height: 100%; display: block; }
  .canvas-hint {
    position: absolute; top: 12px; right: 14px;
    font-size: 0.71rem; color: var(--muted);
    background: rgba(2,8,18,0.62); border: 1px solid rgba(255,255,255,0.1);
    padding: 5px 11px; border-radius: 999px; pointer-events: none;
    backdrop-filter: blur(8px);
  }
  #jugTooltip {
    position: absolute; pointer-events: none;
    background: rgba(4,12,26,0.92); border: 1px solid var(--border-bright);
    border-radius: 11px; padding: 7px 12px;
    font-size: 0.76rem; font-family: 'JetBrains Mono', monospace; color: #fff;
    box-shadow: 0 12px 32px rgba(0,0,0,0.6), 0 0 18px var(--accent-glow);
    opacity: 0; transform: translate(-50%, -120%);
    transition: opacity 0.16s ease; white-space: nowrap; z-index: 6;
  }
  #jugTooltip.show { opacity: 1; }

  /* Controls */
  .controls-bar {
    display: flex; flex-direction: column; gap: 10px;
    padding: 12px 14px; background: rgba(2,8,18,0.65);
    border: 1px solid var(--border); border-radius: 13px;
  }
  .scrubber-row { display: flex; align-items: center; gap: 10px; }
  input[type="range"] {
    flex: 1; -webkit-appearance: none; height: 8px;
    border-radius: 999px; background: rgba(255,255,255,0.12); outline: none; cursor: pointer;
  }
  input[type="range"]::-webkit-slider-thumb {
    -webkit-appearance: none; width: 19px; height: 19px; border-radius: 50%;
    background: linear-gradient(135deg, #fff, var(--accent));
    border: 2px solid var(--accent); box-shadow: 0 0 18px var(--accent-glow);
    cursor: pointer; transition: transform 0.18s;
  }
  input[type="range"]::-webkit-slider-thumb:hover { transform: scale(1.28); }

  .btn-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
  .transport { display: flex; align-items: center; gap: 7px; }
  .icon-btn {
    background: rgba(255,255,255,0.06); border: 1px solid var(--border); color: var(--text);
    height: 40px; min-width: 40px; padding: 0 12px; border-radius: 11px;
    cursor: pointer; font-size: 0.85rem; font-weight: 700;
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    transition: all 0.2s cubic-bezier(.34,1.56,.64,1);
    position: relative; overflow: hidden;
  }
  .icon-btn:hover:not(:disabled) {
    background: var(--accent-soft); border-color: var(--border-bright);
    transform: translateY(-2px) scale(1.04); box-shadow: 0 6px 18px var(--accent-glow);
  }
  .icon-btn.play-btn {
    background: linear-gradient(135deg, var(--accent), var(--accent2));
    border-color: transparent; color: #fff; padding: 0 22px;
    box-shadow: 0 8px 26px var(--accent-glow);
  }
  .icon-btn.play-btn.playing {
    background: linear-gradient(135deg, #f59e0b, #ea580c);
    box-shadow: 0 8px 26px rgba(245,158,11,0.5);
  }
  .speed-group { display: flex; align-items: center; gap: 5px; font-size: 0.75rem; color: var(--muted); }
  .speed-pill {
    padding: 4px 9px; border-radius: 8px; border: 1px solid var(--border);
    background: transparent; color: var(--muted); font-size: 0.73rem;
    cursor: pointer; font-family: 'JetBrains Mono', monospace; transition: all 0.16s;
  }
  .speed-pill:hover { border-color: var(--border-bright); color: #fff; }
  .speed-pill.active { background: var(--accent-soft); border-color: var(--accent); color: #fff; box-shadow: 0 0 12px var(--accent-glow); }

  /* ================= RIGHT PANEL ================= */
  .kpi-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 9px; }
  .kpi {
    background: rgba(2,8,18,0.64); border: 1px solid var(--border);
    border-radius: 14px; padding: 11px 13px; position: relative; overflow: hidden;
    transition: all 0.24s cubic-bezier(.34,1.56,.64,1);
  }
  .kpi::before {
    content: ""; position: absolute; inset: 0;
    background: linear-gradient(125deg, transparent 40%, rgba(255,255,255,0.08) 50%, transparent 60%);
    transform: translateX(-140%); transition: transform 0.6s ease;
  }
  .kpi:hover::before { transform: translateX(140%); }
  .kpi:hover { transform: translateY(-3px) scale(1.02); border-color: var(--border-bright); box-shadow: 0 10px 24px rgba(0,0,0,0.35); }
  .kpi::after {
    content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 2px;
    background: linear-gradient(90deg, transparent, var(--accent), transparent);
  }
  .kpi-label { font-size: 0.68rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; display: flex; align-items: center; gap: 5px; }
  .kpi-val { font-size: 1.4rem; font-weight: 800; margin-top: 3px; font-family: 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }
  .kpi-val.c1 { color: var(--accent); }
  .kpi-val.c2 { color: var(--emerald); }
  .kpi-val.c3 { color: var(--amber); }
  .kpi-val.c4 { color: var(--violet); }

  .mini-table { width: 100%; border-collapse: collapse; font-size: 0.76rem; font-family: 'JetBrains Mono', monospace; }
  .mini-table th { text-align: left; color: var(--muted); font-weight: 700; padding: 6px 5px; border-bottom: 1px solid var(--border); font-size: 0.68rem; text-transform: uppercase; }
  .mini-table td { padding: 7px 5px; border-bottom: 1px solid rgba(255,255,255,0.05); color: #e2e8f0; }
  .mini-table tr.algo-row { cursor: pointer; transition: all 0.18s ease; }
  .mini-table tr.algo-row:hover { background: rgba(255,255,255,0.08); transform: scale(1.01); }
  .mini-table tr.algo-row.selected { background: var(--accent-soft); }
  .mini-table tr.algo-row.selected td:first-child { color: var(--accent); font-weight: 700; }

  .steps-list { display: flex; flex-direction: column; gap: 6px; overflow-y: auto; max-height: 315px; padding-right: 4px; }
  .steps-list::-webkit-scrollbar { width: 5px; }
  .steps-list::-webkit-scrollbar-thumb { background: var(--accent-glow); border-radius: 99px; }

  .step-item {
    display: grid; grid-template-columns: 28px 1fr auto; align-items: center; gap: 9px;
    padding: 8px 10px; border-radius: 11px;
    background: rgba(2,8,18,0.56); border: 1px solid rgba(255,255,255,0.06);
    border-left: 3px solid transparent; cursor: pointer;
    transition: all 0.2s cubic-bezier(.34,1.56,.64,1); font-size: 0.8rem;
  }
  .step-item:hover { border-color: var(--border-bright); transform: translateX(4px); background: rgba(255,255,255,0.06); }
  .step-item.active {
    background: var(--accent-soft); border-color: var(--border-bright);
    border-left-color: var(--accent); box-shadow: 0 0 20px var(--accent-glow);
  }
  .step-num {
    width: 24px; height: 24px; border-radius: 8px; background: rgba(255,255,255,0.09);
    display: grid; place-items: center; font-family: 'JetBrains Mono', monospace; font-size: 0.72rem; font-weight: 700;
  }
  .step-item.active .step-num { background: var(--accent); color: #02101e; }
  .step-meta { display: flex; flex-direction: column; gap: 2px; }
  .step-action { font-weight: 700; color: #f8fafc; }
  .step-state { font-family: 'JetBrains Mono', monospace; font-size: 0.71rem; color: var(--muted); }
  .step-cost { font-family: 'JetBrains Mono', monospace; font-size: 0.71rem; color: var(--accent); background: var(--accent-soft); padding: 3px 7px; border-radius: 7px; }

  /* Toast & Modal */
  .toast {
    position: fixed; bottom: 24px; left: 50%;
    transform: translateX(-50%) translateY(90px);
    background: #1a2436; border: 1px solid var(--rose); color: #ffe4e6;
    padding: 12px 20px; border-radius: 13px; font-size: 0.85rem; font-weight: 600;
    box-shadow: var(--shadow); transition: transform 0.28s cubic-bezier(.22,1,.36,1); z-index: 100;
  }
  .toast.show { transform: translateX(-50%) translateY(0); }

  .modal-backdrop {
    position: fixed; inset: 0; background: rgba(2,7,16,0.84);
    backdrop-filter: blur(12px); display: none; align-items: center; justify-content: center;
    z-index: 50; padding: 20px;
  }
  .modal-backdrop.open { display: flex; }
  .modal {
    background: #0a1426; border: 1px solid var(--border-bright); border-radius: 20px;
    max-width: 1200px; width: 100%; max-height: 90vh; overflow: hidden;
    display: flex; flex-direction: column; box-shadow: 0 32px 90px rgba(0,0,0,0.72);
    animation: goalBounce 0.3s ease;
  }
  .modal-header { padding: 15px 20px; border-bottom: 1px solid var(--border); display: flex; align-items: center; justify-content: space-between; }
  .modal-header h2 { font-size: 1.05rem; font-weight: 700; }
  .modal-close {
    background: rgba(255,255,255,0.08); border: none; color: #fff;
    width: 34px; height: 34px; border-radius: 10px; font-size: 1.1rem; cursor: pointer;
    transition: all 0.2s;
  }
  .modal-close:hover { background: rgba(244,63,94,0.4); transform: rotate(90deg); }
  .modal-body { padding: 18px 20px; overflow-y: auto; }
  .tree-img { width: 100%; height: auto; border-radius: 12px; background: #f8fafc; display: block; }
  .h-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; margin-bottom: 14px; }
  .h-card { background: rgba(2,8,18,0.68); border: 1px solid var(--border); border-radius: 14px; padding: 16px; display: flex; flex-direction: column; gap: 10px; }
  .badge { display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px; font-size: 0.75rem; font-weight: 700; }
  .badge.ok { background: rgba(16,185,129,0.16); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.35); }
  .badge.bad { background: rgba(244,63,94,0.16); color: #fda4af; border: 1px solid rgba(244,63,94,0.35); }
  .chart-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 14px; }
  .chart-card { background: rgba(2,8,18,0.68); border: 1px solid var(--border); border-radius: 14px; padding: 14px; }
  .chart-card h3 { font-size: 0.88rem; color: var(--accent); margin-bottom: 10px; }
  .legend { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 12px; font-size: 0.76rem; color: var(--muted); }
  .legend-item { display: inline-flex; align-items: center; gap: 6px; }
  .legend-swatch { width: 11px; height: 11px; border-radius: 3px; }
  .spinner { width: 36px; height: 36px; border: 3px solid rgba(255,255,255,0.12); border-top-color: var(--accent); border-radius: 50%; animation: spin 0.7s linear infinite; margin: 30px auto; }
  @keyframes spin { to { transform: rotate(360deg); } }

  @media (max-width: 1240px) {
    .workspace { grid-template-columns: 1fr; }
    .canvas-wrap { min-height: 430px; }
  }
</style>
</head>
<body>
<canvas id="ambientCanvas"></canvas>
<div class="grid-overlay"></div>
<div id="cursorGlow"></div>

<div class="app">
  <header>
    <div class="brand">
      <div class="logo-box">
        <svg width="26" height="26" viewBox="0 0 24 24" fill="none">
          <path d="M12 2.4l5.8 5.8a8.2 8.2 0 1 1-11.6 0z" fill="#fff"/>
          <path d="M8.6 14.3a3.9 3.9 0 0 0 3.4 2.8" stroke="rgba(0,0,0,0.3)" stroke-width="2" stroke-linecap="round"/>
        </svg>
      </div>
      <div>
        <h1>Water Jug AI Studio</h1>
        <p>Tanker Dispatch Fleet • Shallow-Water Physics • Full-Valve FX • Studio Audio</p>
      </div>
    </div>

    <div class="header-right">
      <div class="theme-swatches" title="Switch color harmony">
        <button class="swatch active" data-t="ocean" style="background:linear-gradient(135deg,#38bdf8,#2563eb);" title="Ocean Cyan"></button>
        <button class="swatch" data-t="aurora" style="background:linear-gradient(135deg,#c084fc,#ec4899);" title="Aurora Violet"></button>
        <button class="swatch" data-t="emerald" style="background:linear-gradient(135deg,#34d399,#0891b2);" title="Emerald Bio"></button>
        <button class="swatch" data-t="sunset" style="background:linear-gradient(135deg,#fbbf24,#f97316);" title="Solar Amber"></button>
      </div>
      <button id="soundBtn" class="pill-btn active">
        <svg class="ico" viewBox="0 0 24 24"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>
        <span id="soundText">Sound ON</span>
      </button>
      <div class="status-pill"><span class="dot"></span> Python AI Engine</div>
    </div>
  </header>

  <div class="workspace">
    <!-- LEFT PANEL -->
    <aside class="panel tilt-card">
      <div class="section-title">
        <span class="st-left"><svg class="ico" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg> Problem Setup</span>
      </div>
      <div class="input-row">
        <div>
          <label for="capsInput">Jug Capacities</label>
          <input id="capsInput" type="text" value="4,3" placeholder="e.g. 4,3" />
        </div>
        <div>
          <label for="targetInput">Target (L)</label>
          <input id="targetInput" type="number" min="1" value="2" />
        </div>
      </div>

      <div>
        <label>Quick Presets</label>
        <div class="presets">
          <button class="chip" data-caps="4,3" data-target="2">4,3 → 2</button>
          <button class="chip" data-caps="5,3" data-target="4">5,3 → 4</button>
          <button class="chip" data-caps="8,5" data-target="3">8,5 → 3</button>
          <button class="chip" data-caps="3,5,8" data-target="4">3,5,8 → 4</button>
          <button class="chip" data-caps="7,11,15" data-target="5">7,11,15 → 5</button>
        </div>
      </div>

      <div class="section-title">
        <span class="st-left"><svg class="ico" viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/></svg> Search Algorithm</span>
      </div>
      <div id="algoGrid" class="algo-grid"></div>

      <button id="solveBtn" class="btn btn-primary">
        <svg class="ico" viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
        <span>Solve &amp; Launch Fleet</span>
      </button>

      <div class="section-title" style="margin-top:4px;">
        <span class="st-left"><svg class="ico" viewBox="0 0 24 24"><path d="M18 20V10M12 20V4M6 20v-6"/></svg> Analysis Tools</span>
      </div>
      <div class="tools-stack">
        <button id="treeBtn" class="btn btn-secondary">
          <svg class="ico" viewBox="0 0 24 24"><circle cx="12" cy="5" r="2.5"/><circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="M12 7.5V12M12 12L6 15.5M12 12L18 15.5"/></svg>
          View BFS Search Tree
        </button>
        <button id="compareBtn" class="btn btn-secondary">
          <svg class="ico" viewBox="0 0 24 24"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
          Compare 10 Instances
        </button>
        <button id="checkBtn" class="btn btn-secondary">
          <svg class="ico" viewBox="0 0 24 24"><path d="M12 2a7 7 0 0 1 7 7c0 2.6-1.4 4.9-3.5 6.1V17a2 2 0 0 1-2 2h-3a2 2 0 0 1-2-2v-1.9A7 7 0 0 1 12 2z"/><path d="M9 22h6"/></svg>
          Check Heuristics (h1 / h2)
        </button>
      </div>
    </aside>

    <!-- CENTER STAGE -->
    <main class="panel stage-panel">
      <div class="stage-hud">
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <span id="stepBadge" class="step-badge">Step 0 / 0</span>
          <span id="actionTitle" class="action-title">Ready</span>
          <span id="goalTag" class="goal-tag" style="display:none;">🏆 GOAL ACHIEVED</span>
        </div>
        <div id="deltaContainer" style="display:flex; gap:6px; flex-wrap:wrap;"></div>
      </div>

      <div class="canvas-wrap" id="canvasWrap">
        <canvas id="jugCanvas"></canvas>
        <div class="canvas-hint">✨ Swipe jugs to ripple • Click water to splash</div>
        <div id="jugTooltip"></div>
      </div>

      <div class="controls-bar">
        <div class="scrubber-row">
          <span style="font-size:0.74rem; color:var(--muted); font-family:monospace;">0</span>
          <input id="stepSlider" type="range" min="0" max="0" value="0" />
          <span id="maxStepLabel" style="font-size:0.74rem; color:var(--muted); font-family:monospace;">0</span>
        </div>
        <div class="btn-row">
          <div class="transport">
            <button id="resetBtn" class="icon-btn" title="Start"><svg class="ico" viewBox="0 0 24 24"><polygon points="19 20 9 12 19 4 19 20"/><line x1="5" y1="19" x2="5" y2="5"/></svg></button>
            <button id="prevBtn" class="icon-btn" title="Previous"><svg class="ico" viewBox="0 0 24 24"><polyline points="15 18 9 12 15 6"/></svg> Prev</button>
            <button id="playBtn" class="icon-btn play-btn" title="Play / Pause (Space)">
              <svg id="playIco" class="ico" viewBox="0 0 24 24"><polygon points="5 3 19 12 5 21 5 3" fill="currentColor" stroke="none"/></svg>
              <span id="playTxt">Play</span>
            </button>
            <button id="nextBtn" class="icon-btn" title="Next">Next <svg class="ico" viewBox="0 0 24 24"><polyline points="9 18 15 12 9 6"/></svg></button>
            <button id="endBtn" class="icon-btn" title="End"><svg class="ico" viewBox="0 0 24 24"><polygon points="5 4 15 12 5 20 5 4"/><line x1="19" y1="5" x2="19" y2="19"/></svg></button>
          </div>
          <div class="speed-group">
            <span>Speed:</span>
            <button class="speed-pill" data-speed="0.6">0.6x</button>
            <button class="speed-pill active" data-speed="1">1x</button>
            <button class="speed-pill" data-speed="1.5">1.5x</button>
            <button class="speed-pill" data-speed="2.2">2.2x</button>
          </div>
        </div>
      </div>
    </main>

    <!-- RIGHT PANEL -->
    <aside class="panel tilt-card">
      <div class="section-title">
        <span class="st-left"><svg class="ico" viewBox="0 0 24 24"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg> Active Algorithm</span>
        <span id="activeAlgoNote" style="color:var(--muted); font-weight:500; text-transform:none;"></span>
      </div>
      <div class="kpi-grid">
        <div class="kpi"><div class="kpi-label">Steps</div><div id="kpiSteps" class="kpi-val c1">—</div></div>
        <div class="kpi"><div class="kpi-label">Cost (L)</div><div id="kpiCost" class="kpi-val c2">—</div></div>
        <div class="kpi"><div class="kpi-label">Expanded</div><div id="kpiExpanded" class="kpi-val c3">—</div></div>
        <div class="kpi"><div class="kpi-label">Time (ms)</div><div id="kpiTime" class="kpi-val c4">—</div></div>
      </div>

      <div class="section-title">All Algorithms <span style="color:var(--muted); font-weight:500; text-transform:none;">(click row)</span></div>
      <div style="overflow-x:auto;">
        <table class="mini-table">
          <thead><tr><th>Algo</th><th>Steps</th><th>Cost</th><th>Exp.</th><th>ms</th></tr></thead>
          <tbody id="algoTableBody"><tr><td colspan="5" style="color:var(--muted); text-align:center; padding:12px;">Press Solve</td></tr></tbody>
        </table>
      </div>

      <div class="section-title">Solution Timeline</div>
      <div id="stepsList" class="steps-list">
        <div style="color:var(--muted); font-size:0.8rem; padding:10px; text-align:center;">No solution loaded yet.</div>
      </div>
    </aside>
  </div>
</div>

<div id="modalBackdrop" class="modal-backdrop">
  <div class="modal">
    <div class="modal-header">
      <h2 id="modalTitle">Analysis</h2>
      <button id="modalClose" class="modal-close">✕</button>
    </div>
    <div id="modalBody" class="modal-body"></div>
  </div>
</div>
<div id="toast" class="toast"></div>

<script>
// ================= THEMES =================
const THEMES = {
  ocean:   { accent: "#38bdf8", top: "rgba(125,211,252,0.94)", mid: "rgba(14,165,233,0.9)",  deep: "rgba(3,105,161,0.98)",  back: "rgba(56,189,248,0.34)",  crest: "rgba(224,242,254,0.94)", glow: "rgba(56,189,248,0.6)",  truck: "#0284c7", truckHi: "#7dd3fc" },
  aurora:  { accent: "#c084fc", top: "rgba(240,171,252,0.94)", mid: "rgba(139,92,246,0.9)",  deep: "rgba(76,29,149,0.98)",  back: "rgba(192,132,252,0.34)", crest: "rgba(250,232,255,0.94)", glow: "rgba(192,132,252,0.6)", truck: "#7c3aed", truckHi: "#f0abfc" },
  emerald: { accent: "#34d399", top: "rgba(110,231,183,0.94)", mid: "rgba(16,185,129,0.9)",  deep: "rgba(6,95,70,0.98)",    back: "rgba(52,211,153,0.34)",  crest: "rgba(236,253,245,0.94)", glow: "rgba(52,211,153,0.6)",  truck: "#059669", truckHi: "#6ee7b7" },
  sunset:  { accent: "#fbbf24", top: "rgba(253,230,138,0.94)", mid: "rgba(245,158,11,0.9)",  deep: "rgba(154,52,18,0.98)",  back: "rgba(251,146,60,0.34)",  crest: "rgba(254,252,232,0.94)", glow: "rgba(251,146,60,0.6)",  truck: "#d97706", truckHi: "#fde68a" },
};
let activeTheme = "ocean";
const ALGO_COLORS = { "BFS": "#38bdf8", "DFS": "#fb923c", "IDS": "#34d399", "UCS": "#f43f5e", "A*": "#a78bfa" };

// ================= STUDIO WEB AUDIO ENGINE =================
let soundEnabled = true;
let audioCtx = null;
function ensureAudio() {
  if (!soundEnabled) return null;
  if (!audioCtx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (AC) audioCtx = new AC();
  }
  if (audioCtx && audioCtx.state === "suspended") audioCtx.resume().catch(() => {});
  return audioCtx;
}
function playDrop(freq = 560, vol = 0.08) {
  const ac = ensureAudio(); if (!ac) return;
  const now = ac.currentTime;
  const osc = ac.createOscillator(), g = ac.createGain();
  osc.type = "sine";
  osc.frequency.setValueAtTime(freq, now);
  osc.frequency.exponentialRampToValueAtTime(freq * 1.95, now + 0.085);
  g.gain.setValueAtTime(0.0001, now);
  g.gain.exponentialRampToValueAtTime(vol, now + 0.01);
  g.gain.exponentialRampToValueAtTime(0.0001, now + 0.14);
  osc.connect(g).connect(ac.destination);
  osc.start(now); osc.stop(now + 0.16);
}
function playHoverTick() {
  const ac = ensureAudio(); if (!ac) return;
  const now = ac.currentTime;
  const osc = ac.createOscillator(), g = ac.createGain();
  osc.type = "triangle"; osc.frequency.setValueAtTime(920, now);
  osc.frequency.exponentialRampToValueAtTime(640, now + 0.035);
  g.gain.setValueAtTime(0.025, now); g.gain.exponentialRampToValueAtTime(0.0001, now + 0.04);
  osc.connect(g).connect(ac.destination); osc.start(now); osc.stop(now + 0.045);
}
function playRichWaterStream(duration = 0.85, baseFreq = 950, rising = true) {
  const ac = ensureAudio(); if (!ac) return;
  const now = ac.currentTime;
  // Layer 1: filtered water noise
  const bufSize = Math.floor(ac.sampleRate * duration);
  const buffer = ac.createBuffer(1, bufSize, ac.sampleRate);
  const data = buffer.getChannelData(0);
  for (let i = 0; i < bufSize; i++) data[i] = (Math.random() * 2 - 1);
  const src = ac.createBufferSource(); src.buffer = buffer;

  const bp = ac.createBiquadFilter(); bp.type = "bandpass"; bp.Q.value = 1.4;
  bp.frequency.setValueAtTime(baseFreq, now);
  bp.frequency.exponentialRampToValueAtTime(rising ? baseFreq * 1.9 : baseFreq * 0.65, now + duration);

  const g = ac.createGain();
  g.gain.setValueAtTime(0.0001, now);
  g.gain.linearRampToValueAtTime(0.08, now + 0.1);
  g.gain.setValueAtTime(0.075, now + Math.max(0.12, duration - 0.16));
  g.gain.exponentialRampToValueAtTime(0.0001, now + duration);
  src.connect(bp).connect(g).connect(ac.destination);
  src.start(now);

  // Layer 2: bubbly micro-chirps
  const count = Math.floor(duration * 7);
  for (let k = 0; k < count; k++) {
    const t0 = now + 0.05 + Math.random() * Math.max(0.08, duration - 0.12);
    const o = ac.createOscillator(), og = ac.createGain();
    o.type = "sine";
    const f0 = 320 + Math.random() * 480 + (rising ? (k / count) * 260 : 0);
    o.frequency.setValueAtTime(f0, t0);
    o.frequency.exponentialRampToValueAtTime(f0 * 1.65, t0 + 0.055);
    og.gain.setValueAtTime(0.0001, t0);
    og.gain.exponentialRampToValueAtTime(0.025, t0 + 0.008);
    og.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.06);
    o.connect(og).connect(ac.destination); o.start(t0); o.stop(t0 + 0.065);
  }
}
function playTruckWhoosh() {
  const ac = ensureAudio(); if (!ac) return;
  const now = ac.currentTime;
  const dur = 0.42;
  const buf = ac.createBuffer(1, Math.floor(ac.sampleRate * dur), ac.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1);
  const src = ac.createBufferSource(); src.buffer = buf;
  const lp = ac.createBiquadFilter(); lp.type = "lowpass";
  lp.frequency.setValueAtTime(140, now);
  lp.frequency.exponentialRampToValueAtTime(520, now + dur * 0.45);
  lp.frequency.exponentialRampToValueAtTime(160, now + dur);
  const g = ac.createGain();
  g.gain.setValueAtTime(0.0001, now);
  g.gain.linearRampToValueAtTime(0.06, now + 0.08);
  g.gain.exponentialRampToValueAtTime(0.0001, now + dur);
  src.connect(lp).connect(g).connect(ac.destination); src.start(now);
}
function playTankFullValve() {
  const ac = ensureAudio(); if (!ac) return;
  const now = ac.currentTime;
  // Crisp pressure steam hiss
  const dur = 0.28;
  const buf = ac.createBuffer(1, Math.floor(ac.sampleRate * dur), ac.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  const src = ac.createBufferSource(); src.buffer = buf;
  const hp = ac.createBiquadFilter(); hp.type = "highpass"; hp.frequency.value = 3200;
  const g = ac.createGain();
  g.gain.setValueAtTime(0.045, now); g.gain.exponentialRampToValueAtTime(0.0001, now + dur);
  src.connect(hp).connect(g).connect(ac.destination); src.start(now);
  // Metallic lock chime
  [880, 1318.5].forEach((f, idx) => {
    const o = ac.createOscillator(), og = ac.createGain();
    o.type = "triangle"; o.frequency.setValueAtTime(f, now + idx * 0.06);
    og.gain.setValueAtTime(0.0001, now + idx * 0.06);
    og.gain.exponentialRampToValueAtTime(0.065, now + idx * 0.06 + 0.012);
    og.gain.exponentialRampToValueAtTime(0.0001, now + idx * 0.06 + 0.34);
    o.connect(og).connect(ac.destination); o.start(now + idx * 0.06); o.stop(now + idx * 0.06 + 0.36);
  });
}
function playGoalFanfare() {
  const ac = ensureAudio(); if (!ac) return;
  const now = ac.currentTime;
  // Celebratory double horn + sparkling chord arpeggio
  [523.25, 659.25, 783.99, 1046.5, 1318.5].forEach((f, idx) => {
    const t = now + idx * 0.075;
    const o = ac.createOscillator(), g = ac.createGain();
    o.type = "triangle"; o.frequency.setValueAtTime(f, t);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.095, t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.72);
    o.connect(g).connect(ac.destination); o.start(t); o.stop(t + 0.75);
  });
  // Soft happy double truck horn
  [0.12, 0.34].forEach(dt => {
    [392, 493.88].forEach(f => {
      const o = ac.createOscillator(), g = ac.createGain();
      o.type = "sawtooth";
      const lp = ac.createBiquadFilter(); lp.type = "lowpass"; lp.frequency.value = 1100;
      o.frequency.setValueAtTime(f, now + dt);
      g.gain.setValueAtTime(0.0001, now + dt);
      g.gain.linearRampToValueAtTime(0.024, now + dt + 0.015);
      g.gain.exponentialRampToValueAtTime(0.0001, now + dt + 0.16);
      o.connect(lp).connect(g).connect(ac.destination); o.start(now + dt); o.stop(now + dt + 0.18);
    });
  });
}

// ================= CURSOR SPOTLIGHT & 3D TILT =================
const cursorGlow = document.getElementById("cursorGlow");
const pointer = { x: window.innerWidth / 2, y: window.innerHeight / 2, cx: -1, cy: -1, prevCx: -1 };
window.addEventListener("pointermove", (e) => {
  pointer.x = e.clientX; pointer.y = e.clientY;
  cursorGlow.style.left = e.clientX + "px";
  cursorGlow.style.top = e.clientY + "px";
});
document.querySelectorAll(".tilt-card").forEach(card => {
  card.addEventListener("pointermove", (e) => {
    const r = card.getBoundingClientRect();
    const px = (e.clientX - r.left) / r.width - 0.5;
    const py = (e.clientY - r.top) / r.height - 0.5;
    card.style.transform = `perspective(950px) rotateY(${px * 3.8}deg) rotateX(${-py * 3.8}deg)`;
  });
  card.addEventListener("pointerleave", () => {
    card.style.transform = "perspective(950px) rotateY(0deg) rotateX(0deg)";
  });
});

// ================= AMBIENT BACKGROUND CANVAS =================
const ambCanvas = document.getElementById("ambientCanvas");
const ambCtx = ambCanvas.getContext("2d");
const ambOrbs = Array.from({ length: 28 }, () => ({
  x: Math.random(), y: Math.random(), r: 1.5 + Math.random() * 4.8,
  vy: 0.016 + Math.random() * 0.036, vx: (Math.random() - 0.5) * 0.014,
  phase: Math.random() * Math.PI * 2, alpha: 0.15 + Math.random() * 0.38,
}));
function resizeAmb() { ambCanvas.width = window.innerWidth; ambCanvas.height = window.innerHeight; }
resizeAmb();
function drawAmbient(t) {
  const w = ambCanvas.width, h = ambCanvas.height;
  ambCtx.clearRect(0, 0, w, h);
  const th = THEMES[activeTheme];
  const px = (pointer.x / Math.max(w, 1) - 0.5) * 32;
  const py = (pointer.y / Math.max(h, 1) - 0.5) * 20;

  for (let i = 0; i < 3; i++) {
    const sx = w * (0.2 + i * 0.3) + Math.sin(t * 0.35 + i) * 55 + px * 0.4;
    const g = ambCtx.createLinearGradient(sx, 0, sx + 140, h * 0.85);
    g.addColorStop(0, th.back.replace("0.34", "0.11"));
    g.addColorStop(1, "rgba(0,0,0,0)");
    ambCtx.fillStyle = g;
    ambCtx.beginPath();
    ambCtx.moveTo(sx - 55, 0); ambCtx.lineTo(sx + 100, 0);
    ambCtx.lineTo(sx + 280, h); ambCtx.lineTo(sx + 40, h);
    ambCtx.closePath(); ambCtx.fill();
  }
  ambOrbs.forEach(o => {
    o.y -= o.vy * 0.016; o.x += o.vx * 0.016;
    if (o.y < -0.05) { o.y = 1.05; o.x = Math.random(); }
    if (o.x < -0.05) o.x = 1.05; if (o.x > 1.05) o.x = -0.05;
    const x = o.x * w + px * (o.r * 0.2) + Math.sin(t * 1.1 + o.phase) * 11;
    const y = o.y * h + py * (o.r * 0.16);
    ambCtx.beginPath(); ambCtx.arc(x, y, o.r, 0, Math.PI * 2);
    ambCtx.fillStyle = th.top.replace("0.94", (o.alpha * 0.52).toFixed(2));
    ambCtx.fill();
  });
}

// ================= APP STATE & PHYSICS =================
const N_SPRINGS = 30;
let state = { algorithms: [], selectedAlgo: "BFS", problem: null, allResults: {}, step: 0, playing: false, speed: 1.0, playTimer: null };
const anim = {
  displayLevels: [], startLevels: [], targetLevels: [], prevLevels: [],
  springs: [], bubbles: [], particles: [], steam: [], shockwaves: [], confetti: [],
  fullFlag: [], lastFullPlayed: [],
  actionStart: 0, actionDuration: 1450, currentAction: "",
  time: 0, goalCelebrated: false, lastJugRects: [], hoveredJug: -1,
  cruiseX: -140, wheelRot: 0,
};

const canvas = document.getElementById("jugCanvas");
const ctx = canvas.getContext("2d");
const tooltip = document.getElementById("jugTooltip");

function initJugPhysics(n) {
  anim.springs = Array.from({ length: n }, () => Array.from({ length: N_SPRINGS }, () => ({ y: 0, v: 0 })));
  anim.bubbles = Array.from({ length: n }, () => Array.from({ length: 20 }, () => ({
    x: 0.08 + Math.random() * 0.84, y: Math.random(), r: 1.2 + Math.random() * 3.1,
    speed: 0.13 + Math.random() * 0.32, wobble: Math.random() * Math.PI * 2,
  })));
  anim.fullFlag = new Array(n).fill(false);
  anim.lastFullPlayed = new Array(n).fill(false);
}

function splashSpring(jugIdx, normX, strength) {
  const s = anim.springs[jugIdx]; if (!s) return;
  const idx = Math.max(1, Math.min(N_SPRINGS - 2, Math.round(normX * (N_SPRINGS - 1))));
  s[idx].v += strength;
  if (s[idx - 1]) s[idx - 1].v += strength * 0.55;
  if (s[idx + 1]) s[idx + 1].v += strength * 0.55;
}

function stepSprings(dt) {
  const k = 195, damp = 4.4, spread = 0.24;
  anim.springs.forEach(s => {
    for (let i = 0; i < N_SPRINGS; i++) {
      s[i].v += (-k * s[i].y - damp * s[i].v) * dt;
      s[i].y += s[i].v * dt;
    }
    const ld = new Array(N_SPRINGS).fill(0), rd = new Array(N_SPRINGS).fill(0);
    for (let p = 0; p < 3; p++) {
      for (let i = 0; i < N_SPRINGS; i++) {
        if (i > 0) { ld[i] = spread * (s[i].y - s[i - 1].y); s[i - 1].v += ld[i] * 26 * dt; }
        if (i < N_SPRINGS - 1) { rd[i] = spread * (s[i].y - s[i + 1].y); s[i + 1].v += rd[i] * 26 * dt; }
      }
      for (let i = 0; i < N_SPRINGS; i++) {
        if (i > 0) s[i - 1].y += ld[i];
        if (i < N_SPRINGS - 1) s[i + 1].y += rd[i];
      }
    }
  });
}

function spawnParticles(x, y, count, color, speed = 130) {
  for (let i = 0; i < count; i++) {
    const a = -Math.PI * (0.1 + Math.random() * 0.8), sp = speed * (0.35 + Math.random() * 0.85);
    anim.particles.push({ x, y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, r: 1.8 + Math.random() * 3, life: 0.45 + Math.random() * 0.45, maxLife: 0.9, color });
  }
}
function spawnSteamBurst(x, y) {
  for (let i = 0; i < 16; i++) {
    const dir = i % 2 === 0 ? -1 : 1;
    anim.steam.push({
      x: x + dir * 24, y,
      vx: dir * (45 + Math.random() * 90), vy: -(35 + Math.random() * 85),
      r: 4 + Math.random() * 7, life: 0.65 + Math.random() * 0.5, maxLife: 1.15,
    });
  }
}
function spawnFirework(cx, cy, color) {
  for (let i = 0; i < 36; i++) {
    const a = Math.random() * Math.PI * 2, sp = 75 + Math.random() * 210;
    anim.confetti.push({ x: cx, y: cy, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 70, r: 2.2 + Math.random() * 4.2, color, life: 1.0 + Math.random() * 0.9, maxLife: 1.9 });
  }
}
function spawnGoalCelebration(w, h) {
  anim.shockwaves.push({ x: w * 0.5, y: h * 0.42, r: 16, maxR: 340, life: 1.15, maxLife: 1.15, col: "#34d399" });
  setTimeout(() => anim.shockwaves.push({ x: w * 0.5, y: h * 0.42, r: 10, maxR: 260, life: 1.0, maxLife: 1.0, col: "#fde68a" }), 180);
  setTimeout(() => anim.shockwaves.push({ x: w * 0.5, y: h * 0.42, r: 10, maxR: 190, life: 0.85, maxLife: 0.85, col: "#38bdf8" }), 340);
  spawnFirework(w * 0.30, h * 0.34, "#34d399");
  spawnFirework(w * 0.70, h * 0.34, "#fde68a");
  setTimeout(() => spawnFirework(w * 0.50, h * 0.25, "#7dd3fc"), 220);
}

// ================= DRAW ANIMATED WATER TANKER TRUCK =================
function drawTankerTruck(x, roadY, dir, color, hiColor, isDrain, waterFrac, wheelRot, lightsOn, beaconPhase) {
  ctx.save();
  ctx.translate(x, roadY);
  if (dir < 0) ctx.scale(-1, 1);

  // Soft ground shadow
  ctx.fillStyle = "rgba(0,0,0,0.48)";
  ctx.beginPath(); ctx.ellipse(0, -1, 56, 7, 0, 0, Math.PI * 2); ctx.fill();

  // Headlight volumetric beam
  if (lightsOn) {
    const beam = ctx.createLinearGradient(54, -20, 175, -16);
    beam.addColorStop(0, isDrain ? "rgba(251,191,36,0.42)" : "rgba(224,242,254,0.42)");
    beam.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = beam;
    ctx.beginPath();
    ctx.moveTo(52, -24);
    ctx.lineTo(175, -48);
    ctx.lineTo(175, 4);
    ctx.lineTo(52, -14);
    ctx.closePath();
    ctx.fill();
  }

  // Chassis bar
  ctx.fillStyle = "#1e293b";
  roundRectPath(ctx, -54, -18, 108, 10, 4); ctx.fill();

  // Glass water tank cargo cylinder
  roundRectPath(ctx, -52, -46, 68, 30, 12);
  ctx.fillStyle = "rgba(15, 23, 42, 0.85)"; ctx.fill();
  ctx.save();
  roundRectPath(ctx, -50, -44, 64, 26, 10); ctx.clip();
  const wf = Math.max(0.12, Math.min(0.95, waterFrac));
  const wh = 26 * wf;
  const wy = -18 - wh;
  ctx.fillStyle = isDrain ? "rgba(244,63,94,0.75)" : color;
  ctx.beginPath();
  ctx.moveTo(-52, -16);
  for (let px = -52; px <= 18; px += 6) {
    ctx.lineTo(px, wy + Math.sin(px * 0.2 + anim.time * 7) * 1.8);
  }
  ctx.lineTo(18, -16); ctx.closePath(); ctx.fill();
  ctx.fillStyle = "rgba(255,255,255,0.22)";
  ctx.fillRect(-46, -42, 56, 5);
  ctx.restore();
  roundRectPath(ctx, -52, -46, 68, 30, 12);
  ctx.strokeStyle = isDrain ? "#fda4af" : hiColor; ctx.lineWidth = 2; ctx.stroke();

  // Cab
  ctx.fillStyle = isDrain ? "#334155" : "#0f172a";
  ctx.strokeStyle = hiColor; ctx.lineWidth = 1.6;
  roundRectPath(ctx, 18, -44, 34, 29, 7); ctx.fill(); ctx.stroke();
  // Windshield
  ctx.fillStyle = "rgba(125,211,252,0.72)";
  roundRectPath(ctx, 32, -39, 16, 14, 3); ctx.fill();
  // Headlight & tail light
  ctx.fillStyle = "#fef08a"; ctx.beginPath(); ctx.arc(52, -21, 3.2, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#f43f5e"; ctx.beginPath(); ctx.arc(-53, -15, 2.5, 0, Math.PI * 2); ctx.fill();

  // Flashing beacon on cab roof
  const bOn = Math.sin(beaconPhase * 12) > 0;
  ctx.fillStyle = isDrain ? (bOn ? "#fbbf24" : "#78350f") : (bOn ? "#38bdf8" : "#0c4a6e");
  ctx.beginPath(); ctx.arc(32, -47, 3.8, 0, Math.PI * 2); ctx.fill();
  if (bOn && lightsOn) {
    ctx.fillStyle = isDrain ? "rgba(251,191,36,0.35)" : "rgba(56,189,248,0.35)";
    ctx.beginPath(); ctx.arc(32, -47, 11, 0, Math.PI * 2); ctx.fill();
  }

  // Spinning wheels
  [-36, -12, 34].forEach(wx => {
    ctx.save(); ctx.translate(wx, -9); ctx.rotate(wheelRot);
    ctx.fillStyle = "#0b1120"; ctx.beginPath(); ctx.arc(0, 0, 9.5, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#94a3b8"; ctx.lineWidth = 2; ctx.stroke();
    ctx.fillStyle = hiColor; ctx.beginPath(); ctx.arc(0, 0, 3.4, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#cbd5e1"; ctx.lineWidth = 1.4;
    ctx.beginPath(); ctx.moveTo(-6, 0); ctx.lineTo(6, 0); ctx.moveTo(0, -6); ctx.lineTo(0, 6); ctx.stroke();
    ctx.restore();
  });

  ctx.restore();
}

// ================= HELPERS =================
function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg; el.classList.add("show");
  clearTimeout(showToast._t); showToast._t = setTimeout(() => el.classList.remove("show"), 3600);
}
function openModal(title, html) { document.getElementById("modalTitle").textContent = title; document.getElementById("modalBody").innerHTML = html; document.getElementById("modalBackdrop").classList.add("open"); }
function closeModal() { document.getElementById("modalBackdrop").classList.remove("open"); }
function getActiveResult() { return state.allResults[state.selectedAlgo] || null; }
function parseAction(str) {
  if (!str) return { type: "start" };
  let m = str.match(/Fill jug (\d+)/i); if (m) return { type: "fill", to: parseInt(m[1], 10) - 1 };
  m = str.match(/Empty jug (\d+)/i); if (m) return { type: "empty", from: parseInt(m[1], 10) - 1 };
  m = str.match(/Pour (\d+)\s*->\s*(\d+)/i); if (m) return { type: "pour", from: parseInt(m[1], 10) - 1, to: parseInt(m[2], 10) - 1 };
  return { type: "other" };
}
function actionIcon(str) {
  const p = parseAction(str);
  if (p.type === "fill") return "🚛";
  if (p.type === "empty") return "🌀";
  if (p.type === "pour") return "🫗";
  return "🏁";
}
function animateCounter(el, targetVal, decimals = 0) {
  if (targetVal === null || targetVal === undefined || isNaN(targetVal)) { el.textContent = "—"; return; }
  const start = parseFloat(el.textContent) || 0, t0 = performance.now(), dur = 380;
  function tick(now) {
    const t = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - t, 3);
    el.textContent = decimals ? (start + (targetVal - start) * e).toFixed(decimals) : Math.round(start + (targetVal - start) * e);
    if (t < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

// ================= UI RENDER =================
function renderAlgoButtons() {
  const grid = document.getElementById("algoGrid"); grid.innerHTML = "";
  state.algorithms.forEach(name => {
    const btn = document.createElement("button");
    btn.className = "algo-btn" + (name === state.selectedAlgo ? " active" : "");
    btn.textContent = name;
    btn.onmouseenter = () => playHoverTick();
    btn.onclick = () => {
      playDrop(620, 0.06); state.selectedAlgo = name; stopPlaying(); state.step = 0;
      renderAlgoButtons(); syncStepToAnimation(true); updateRightPanel();
    };
    grid.appendChild(btn);
  });
}
function updateRightPanel() {
  const r = getActiveResult(), tbody = document.getElementById("algoTableBody"); tbody.innerHTML = "";
  const names = Object.keys(state.allResults);
  if (!names.length) { tbody.innerHTML = '<tr><td colspan="5" style="color:var(--muted); text-align:center; padding:12px;">Press Solve</td></tr>'; return; }
  names.forEach(name => {
    const res = state.allResults[name], tr = document.createElement("tr");
    tr.className = "algo-row" + (name === state.selectedAlgo ? " selected" : "");
    tr.innerHTML = `<td><span style="display:inline-block;width:7px;height:7px;border-radius:50%;background:${ALGO_COLORS[name]||'#38bdf8'};margin-right:6px;"></span>${res.name}</td>
      <td>${res.found ? res.steps : "—"}</td><td>${res.found ? res.cost : "—"}</td><td>${res.expanded}</td><td>${res.time_ms.toFixed(2)}</td>`;
    tr.onclick = () => { playDrop(580, 0.05); state.selectedAlgo = name; stopPlaying(); state.step = 0; renderAlgoButtons(); syncStepToAnimation(true); updateRightPanel(); };
    tbody.appendChild(tr);
  });
  if (r && r.found) {
    animateCounter(document.getElementById("kpiSteps"), r.steps, 0);
    animateCounter(document.getElementById("kpiCost"), r.cost, 0);
    animateCounter(document.getElementById("kpiExpanded"), r.expanded, 0);
    animateCounter(document.getElementById("kpiTime"), r.time_ms, 2);
    document.getElementById("activeAlgoNote").textContent = r.note || "";
    renderStepsList(r);
  }
}
function renderStepsList(r) {
  const list = document.getElementById("stepsList"); list.innerHTML = "";
  r.path.forEach((p, idx) => {
    const div = document.createElement("div");
    div.className = "step-item" + (idx === state.step ? " active" : "");
    div.innerHTML = `<div class="step-num">${idx}</div>
      <div class="step-meta"><span class="step-action">${actionIcon(p.action)} ${idx === 0 ? "Start State" : p.action}</span><span class="step-state">(${p.state.join(", ")})</span></div>
      <div class="step-cost">${p.cost ? "+" + p.cost + " L" : "0 L"}</div>`;
    div.onclick = () => { stopPlaying(); state.step = idx; syncStepToAnimation(false); };
    list.appendChild(div);
  });
  const act = list.querySelector(".step-item.active"); if (act) act.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

function syncStepToAnimation(instant = false) {
  const r = getActiveResult();
  const slider = document.getElementById("stepSlider"), maxLabel = document.getElementById("maxStepLabel");
  if (!r || !r.found || !state.problem) return;
  const n = state.problem.caps.length;
  slider.max = r.steps; slider.value = state.step; maxLabel.textContent = r.steps;
  document.getElementById("stepBadge").textContent = `Step ${state.step} / ${r.steps}`;

  const cur = r.path[state.step], prev = state.step > 0 ? r.path[state.step - 1] : cur;
  const isGoal = state.step === r.steps && cur.state.includes(state.problem.target);
  document.getElementById("actionTitle").textContent = state.step === 0 ? "Start State" : `${actionIcon(cur.action)} ${cur.action}`;
  document.getElementById("goalTag").style.display = isGoal ? "inline-flex" : "none";

  const deltaBox = document.getElementById("deltaContainer"); deltaBox.innerHTML = "";
  if (state.step > 0) {
    for (let i = 0; i < n; i++) {
      const diff = cur.state[i] - prev.state[i];
      if (diff !== 0) {
        const sp = document.createElement("span");
        sp.className = "delta-pill " + (diff > 0 ? "pos" : "neg");
        sp.textContent = `J${i + 1}: ${diff > 0 ? "+" : ""}${diff} L`;
        deltaBox.appendChild(sp);
      }
    }
  }

  if (anim.displayLevels.length !== n) {
    anim.displayLevels = cur.state.slice(); anim.startLevels = cur.state.slice(); anim.targetLevels = cur.state.slice();
    initJugPhysics(n);
  }
  anim.prevLevels = prev.state.slice();
  anim.startLevels = instant ? cur.state.slice() : anim.displayLevels.slice();
  anim.targetLevels = cur.state.slice();
  if (instant) anim.displayLevels = cur.state.slice();
  anim.actionStart = performance.now();
  anim.actionDuration = Math.max(700, 1520 / state.speed);
  anim.currentAction = (!instant && state.step > 0) ? cur.action : "";

  for (let i = 0; i < n; i++) {
    if (cur.state[i] < state.problem.caps[i]) anim.lastFullPlayed[i] = false;
  }

  if (!instant && state.step > 0) {
    const p = parseAction(cur.action);
    if (p.type === "fill") { playTruckWhoosh(); setTimeout(() => playRichWaterStream(anim.actionDuration / 1000 * 0.62, 850, true), 180); }
    else if (p.type === "pour") playRichWaterStream(anim.actionDuration / 1000 * 0.62, 1200, true);
    else if (p.type === "empty") { playTruckWhoosh(); setTimeout(() => playRichWaterStream(anim.actionDuration / 1000 * 0.56, 620, false), 140); }
  }

  if (isGoal && !anim.goalCelebrated) {
    anim.goalCelebrated = true;
    const w = canvas.parentElement.clientWidth, h = canvas.parentElement.clientHeight;
    setTimeout(() => { spawnGoalCelebration(w, h); if (!instant) playGoalFanfare(); }, instant ? 60 : anim.actionDuration * 0.72);
  } else if (!isGoal) { anim.goalCelebrated = false; }

  document.querySelectorAll(".step-item").forEach((el, idx) => el.classList.toggle("active", idx === state.step));
  const act = document.querySelector(".step-item.active"); if (act) act.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

// ================= PLAYBACK & API =================
function startPlaying() {
  const r = getActiveResult(); if (!r || !r.found) return;
  ensureAudio();
  if (state.step >= r.steps) { state.step = 0; syncStepToAnimation(false); }
  state.playing = true;
  const playBtn = document.getElementById("playBtn");
  playBtn.classList.add("playing");
  document.getElementById("playTxt").textContent = "Pause";
  document.getElementById("playIco").innerHTML = '<rect x="6" y="4" width="4" height="16" fill="currentColor" stroke="none"/><rect x="14" y="4" width="4" height="16" fill="currentColor" stroke="none"/>';

  clearInterval(state.playTimer);
  state.playTimer = setInterval(() => {
    const res = getActiveResult();
    if (!res || state.step >= res.steps) { stopPlaying(); return; }
    state.step++; syncStepToAnimation(false);
    if (state.step >= res.steps) stopPlaying();
  }, Math.max(820, 1780 / state.speed));
}
function stopPlaying() {
  state.playing = false; clearInterval(state.playTimer);
  const playBtn = document.getElementById("playBtn");
  playBtn.classList.remove("playing");
  document.getElementById("playTxt").textContent = "Play";
  document.getElementById("playIco").innerHTML = '<polygon points="5 3 19 12 5 21 5 3" fill="currentColor" stroke="none"/>';
}

async function loadMeta() {
  const data = await (await fetch("/api/meta")).json();
  state.algorithms = data.algorithms;
  state.selectedAlgo = data.algorithms.includes("BFS") ? "BFS" : data.algorithms[0];
  renderAlgoButtons();
}
async function solveProblem(autoPlay = false) {
  stopPlaying();
  const caps = document.getElementById("capsInput").value.trim();
  const target = document.getElementById("targetInput").value.trim();
  const btn = document.getElementById("solveBtn"); btn.disabled = true;
  try {
    const res = await fetch("/api/solve", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ caps, target }) });
    const data = await res.json();
    if (!res.ok) { showToast(data.error || "Invalid input."); return; }
    state.problem = { caps: data.caps, target: data.target };
    state.allResults = data.results; state.step = 0; anim.goalCelebrated = false; anim.displayLevels = [];
    initJugPhysics(data.caps.length); syncStepToAnimation(true); updateRightPanel();
    if (autoPlay) setTimeout(() => startPlaying(), 220);
  } catch { showToast("Could not connect to Python engine."); }
  finally { btn.disabled = false; }
}

async function showTreeModal() {
  if (!state.problem) await solveProblem(false); if (!state.problem) return;
  openModal("🌳 BFS Search Tree", '<div class="spinner"></div>');
  const res = await fetch("/api/tree", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(state.problem) });
  const data = await res.json();
  if (!res.ok) { openModal("🌳 BFS Search Tree", `<p style="color:#fda4af;">${data.error}</p>`); return; }
  openModal(`🌳 BFS Search Tree — (${state.problem.caps.join(", ")}), Target ${state.problem.target} L`, `<img class="tree-img" src="data:image/png;base64,${data.image}" />`);
}
async function showCheckModal() {
  if (!state.problem) await solveProblem(false); if (!state.problem) return;
  openModal("🧠 Heuristic Check", '<div class="spinner"></div>');
  const res = await fetch("/api/check_heuristics", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(state.problem) });
  const data = await res.json();
  if (!res.ok) { openModal("🧠 Heuristic Check", `<p style="color:#fda4af;">${data.error}</p>`); return; }
  let html = `<p style="color:var(--muted);margin-bottom:14px;font-size:0.86rem;">Jugs: <strong style="color:#fff;">(${data.caps.join(", ")})</strong> • Target: <strong style="color:#fff;">${data.target} L</strong></p><div class="h-grid">`;
  data.checks.forEach(c => {
    html += `<div class="h-card"><div style="display:flex;justify-content:space-between;"><h3 style="color:#fff;">${c.name}</h3><span style="color:var(--muted);font-family:monospace;font-size:0.74rem;">${c.states} states</span></div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;"><span class="badge ${c.admissible?"ok":"bad"}">${c.admissible?"✓ Admissible":"✕ Not Admissible"}</span><span class="badge ${c.consistent?"ok":"bad"}">${c.consistent?"✓ Consistent":"✕ Not Consistent"}</span></div>
      <div style="font-size:0.82rem;color:#cbd5e1;font-family:monospace;">A* with ${c.name}: ${c.found ? `Cost <b>${c.cost} L</b> • Steps <b>${c.steps}</b> • Exp. <b>${c.expanded}</b>` : "Not found"}</div></div>`;
  });
  html += `</div>`;
  openModal("🧠 Heuristic Admissibility & Consistency Check", html);
}
function buildGroupedSvg(rows, key, title, isLog) {
  const names = state.algorithms, W = 520, H = 225, padL = 44, padR = 12, padT = 14, padB = 46;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const vals = []; rows.forEach(row => names.forEach(n => { const r = row.results[n]; if (r && r.found) vals.push(Math.max(key === "time_ms" ? r.time_ms : r[key], 0)); }));
  const maxV = Math.max(...vals, 1), minPos = Math.max(Math.min(...vals.filter(v => v > 0), 0.05), 0.01);
  const scaleY = v => v <= 0 ? padT + plotH : (isLog ? padT + plotH - ((Math.log10(Math.max(v, minPos)) - Math.log10(minPos)) / Math.max(Math.log10(maxV) - Math.log10(minPos), 0.001)) * plotH : padT + plotH - (v / maxV) * plotH);
  let svg = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;display:block;">`;
  for (let t = 0; t <= 4; t++) svg += `<line x1="${padL}" y1="${padT + plotH*t/4}" x2="${W-padR}" y2="${padT + plotH*t/4}" stroke="rgba(255,255,255,0.08)" stroke-dasharray="3 3"/>`;
  const gw = plotW / rows.length, bw = Math.max(3, gw * 0.78 / names.length);
  rows.forEach((row, gi) => {
    const gx = padL + gi * gw + gw * 0.11;
    names.forEach((n, ni) => { const r = row.results[n], v = (r && r.found) ? (key === "time_ms" ? r.time_ms : r[key]) : 0, y = scaleY(v); svg += `<rect x="${(gx+ni*bw).toFixed(1)}" y="${y.toFixed(1)}" width="${(bw-0.8).toFixed(1)}" height="${Math.max(2,padT+plotH-y).toFixed(1)}" rx="2" fill="${ALGO_COLORS[n]||'#38bdf8'}"><title>${n}: ${v}</title></rect>`; });
    const ll = row.label.split("\n"), cx = padL + gi * gw + gw / 2;
    svg += `<text x="${cx}" y="${H-22}" text-anchor="middle" fill="#94a3b8" font-size="8.5" font-family="monospace">${ll[0]}</text><text x="${cx}" y="${H-10}" text-anchor="middle" fill="#7dd3fc" font-size="8.5" font-family="monospace">${ll[1]||""}</text>`;
  });
  return `<div class="chart-card"><h3>${title}</h3>${svg}</svg></div>`;
}
async function showCompareModal() {
  openModal("📊 Comparison Over 10 Instances", '<div class="spinner"></div>');
  const res = await fetch("/api/compare", { method: "POST" }); const data = await res.json();
  if (!res.ok) { openModal("📊 Comparison", `<p style="color:#fda4af;">${data.error}</p>`); return; }
  const legend = state.algorithms.map(n => `<span class="legend-item"><span class="legend-swatch" style="background:${ALGO_COLORS[n]||'#38bdf8'}"></span>${n}</span>`).join("");
  openModal("📊 Comparison Over 10 Benchmark Instances", `<div class="legend">${legend}</div><div class="chart-grid">
    ${buildGroupedSvg(data.rows, "expanded", "Expanded Nodes (log scale)", true)}
    ${buildGroupedSvg(data.rows, "time_ms", "Time in ms (log scale)", true)}
    ${buildGroupedSvg(data.rows, "cost", "Solution Cost (liters)", false)}
    ${buildGroupedSvg(data.rows, "steps", "Solution Length (steps)", false)}</div>`);
}

// ================= MAIN 60FPS CANVAS ENGINE =================
function resizeCanvas() {
  const wrap = canvas.parentElement, dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.max(1, Math.floor(wrap.clientWidth * dpr));
  canvas.height = Math.max(1, Math.floor(wrap.clientHeight * dpr));
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
function easeInOutCubic(t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }
function roundRectPath(c, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  c.beginPath(); c.moveTo(x + r, y); c.lineTo(x + w - r, y); c.quadraticCurveTo(x + w, y, x + w, y + r);
  c.lineTo(x + w, y + h - r); c.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  c.lineTo(x + r, y + h); c.quadraticCurveTo(x, y + h, x, y + h - r);
  c.lineTo(x, y + r); c.quadraticCurveTo(x, y, x + r, y); c.closePath();
}

const canvasWrap = document.getElementById("canvasWrap");
canvasWrap.addEventListener("pointermove", (e) => {
  const r = canvasWrap.getBoundingClientRect();
  pointer.prevCx = pointer.cx; pointer.cx = e.clientX - r.left; pointer.cy = e.clientY - r.top;
  const vel = Math.max(-20, Math.min(20, (pointer.cx - pointer.prevCx) * 1.15));
  let hit = -1;
  anim.lastJugRects.forEach(j => {
    if (pointer.cx >= j.x && pointer.cx <= j.x + j.w && pointer.cy >= j.y && pointer.cy <= j.y + j.h) {
      hit = j.i;
      if (Math.abs(pointer.cy - j.waterY) < 46 && j.waterH > 6) {
        splashSpring(j.i, (pointer.cx - j.x) / j.w, Math.abs(vel) * 18 + 80);
        if (Math.random() < 0.3) spawnParticles(pointer.cx, j.waterY, 2, THEMES[activeTheme].crest, 95);
      }
      const pct = Math.round((j.lvl / j.cap) * 100);
      tooltip.textContent = `Jug ${j.i + 1} • ${j.lvl.toFixed(1)}/${j.cap} L (${pct}%)`;
      tooltip.style.left = `${j.x + j.w / 2}px`; tooltip.style.top = `${j.y - 10}px`;
      tooltip.classList.add("show");
    }
  });
  anim.hoveredJug = hit;
  if (hit === -1) tooltip.classList.remove("show");
});
canvasWrap.addEventListener("pointerleave", () => { anim.hoveredJug = -1; tooltip.classList.remove("show"); });
canvasWrap.addEventListener("pointerdown", (e) => {
  const r = canvasWrap.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  let hit = false;
  anim.lastJugRects.forEach(j => {
    if (x >= j.x && x <= j.x + j.w && y >= j.y && y <= j.y + j.h && j.waterH > 4) {
      splashSpring(j.i, (x - j.x) / j.w, 360); spawnParticles(x, j.waterY, 16, THEMES[activeTheme].crest, 175);
      playDrop(480 + Math.random() * 240, 0.09); hit = true;
    }
  });
  if (!hit) { anim.shockwaves.push({ x, y, r: 4, maxR: 85, life: 0.45, maxLife: 0.45, col: THEMES[activeTheme].accent }); playDrop(720, 0.05); }
});

function drawFrame(now) {
  const dt = Math.min(0.05, (now - (drawFrame._last || now)) / 1000);
  drawFrame._last = now; anim.time += dt;
  drawAmbient(anim.time); stepSprings(dt);

  const w = canvas.parentElement.clientWidth, h = canvas.parentElement.clientHeight;
  const th = THEMES[activeTheme];
  ctx.clearRect(0, 0, w, h);

  const roadY = h - 18;
  const floorY = h - 118;

  // ===== HIGHWAY ROAD FOR WATER TANKER FLEET =====
  ctx.fillStyle = "rgba(8, 15, 28, 0.9)";
  ctx.fillRect(0, floorY + 56, w, h - (floorY + 56));
  const laneY = roadY - 18;
  ctx.save();
  ctx.setLineDash([22, 18]); ctx.lineDashOffset = -anim.time * 42;
  ctx.strokeStyle = "rgba(255,255,255,0.16)"; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(0, laneY); ctx.lineTo(w, laneY); ctx.stroke();
  ctx.restore();

  // Stage shelf above road
  const shelfGrad = ctx.createLinearGradient(w * 0.05, 0, w * 0.95, 0);
  shelfGrad.addColorStop(0, "rgba(255,255,255,0)"); shelfGrad.addColorStop(0.5, th.accent); shelfGrad.addColorStop(1, "rgba(255,255,255,0)");
  ctx.strokeStyle = shelfGrad; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(w * 0.05, floorY); ctx.lineTo(w * 0.95, floorY); ctx.stroke();

  if (!state.problem) { requestAnimationFrame(drawFrame); return; }

  const caps = state.problem.caps, target = state.problem.target, n = caps.length, maxCap = Math.max(...caps);
  const rawT = Math.min(1, Math.max(0, (now - anim.actionStart) / anim.actionDuration));
  const parsed = parseAction(anim.currentAction), activeRes = getActiveResult();

  let pourT = rawT;
  if (parsed.type === "pour") pourT = Math.min(1, Math.max(0, (rawT - 0.22) / 0.54));
  else if (parsed.type === "fill") pourT = Math.min(1, Math.max(0, (rawT - 0.16) / 0.68));
  const easedLvl = easeInOutCubic(pourT);
  for (let i = 0; i < n; i++) anim.displayLevels[i] = anim.startLevels[i] + (anim.targetLevels[i] - anim.startLevels[i]) * easedLvl;

  const jugW = n === 2 ? Math.min(156, w * 0.22) : Math.min(130, w * 0.18);
  const gap = n === 2 ? Math.min(170, w * 0.2) : Math.min(104, w * 0.12);
  const startX = (w - (n * jugW + (n - 1) * gap)) / 2;
  const maxJugH = Math.min(238, h - 240);

  const jugs = caps.map((cap, i) => {
    const jh = Math.max(92, maxJugH * (cap / maxCap));
    const bx = startX + i * (jugW + gap), by = floorY - jh;
    const lvl = Math.max(0, Math.min(cap, anim.displayLevels[i] || 0));
    const waterH = (lvl / cap) * jh;
    const isFull = lvl >= cap - 0.04;
    const isGoalJug = Math.abs((anim.targetLevels[i] || 0) - target) < 0.001 && rawT > 0.75 && state.step === (activeRes?.steps || -1);
    const diff = (anim.targetLevels[i] || 0) - (anim.prevLevels[i] || 0);
    return { i, cap, bx, by, x: bx, y: by, w: jugW, h: jh, lvl, waterH, waterY: by + jh - waterH, isFull, isGoalJug, diff, tilt: 0 };
  });

  // Trigger TANK FULL steam & chime once when a jug fills up
  jugs.forEach(j => {
    if (j.isFull && !anim.lastFullPlayed[j.i] && rawT > 0.45 && state.step > 0) {
      anim.lastFullPlayed[j.i] = true;
      spawnSteamBurst(j.bx + j.w / 2, j.by + 2);
      playTankFullValve();
    }
  });

  // ===== DISPATCH TANKER TRUCK ON ROAD =====
  const truckBusy = (parsed.type === "fill" || parsed.type === "empty") && rawT > 0.02 && rawT < 0.98;
  if (truckBusy) {
    const targetJ = parsed.type === "fill" ? jugs[parsed.to] : jugs[parsed.from];
    const isDrain = parsed.type === "empty";
    if (targetJ) {
      const stopX = targetJ.bx + targetJ.w / 2;
      let tx = stopX;
      if (rawT < 0.18) tx = -90 + (stopX + 90) * easeInOutCubic(rawT / 0.18);
      else if (rawT > 0.82) tx = stopX + (w + 110 - stopX) * easeInOutCubic((rawT - 0.82) / 0.18);
      const wheelRot = (rawT < 0.18 || rawT > 0.82) ? anim.time * 16 : anim.wheelRot;
      anim.wheelRot = wheelRot;
      const wf = isDrain ? (0.2 + 0.7 * rawT) : (0.95 - 0.7 * rawT);
      drawTankerTruck(tx, roadY, 1, th.truck, th.truckHi, isDrain, wf, wheelRot, true, anim.time);

      // Connected flexible hose during active transfer
      if (rawT > 0.18 && rawT < 0.82) {
        const hx = targetJ.bx + targetJ.w / 2;
        ctx.save();
        ctx.strokeStyle = isDrain ? "#fda4af" : th.crest;
        ctx.lineWidth = 7; ctx.lineCap = "round";
        ctx.setLineDash([10, 8]);
        ctx.lineDashOffset = isDrain ? -anim.time * 110 : anim.time * 110;
        ctx.beginPath(); ctx.moveTo(hx - 14, roadY - 46); ctx.lineTo(hx, floorY); ctx.stroke();
        ctx.restore();
      }
    }
  } else {
    // Background cruising tanker truck so the world is always alive!
    anim.cruiseX += dt * 78;
    if (anim.cruiseX > w + 110) anim.cruiseX = -110;
    drawTankerTruck(anim.cruiseX, roadY, 1, th.truck, th.truckHi, false, 0.65, anim.time * 9, true, anim.time);
  }

  // ===== 3-PHASE PHYSICAL POUR CHOREOGRAPHY =====
  const pourActive = parsed.type === "pour" && rawT > 0.20 && rawT < 0.78 && jugs[parsed.from] && jugs[parsed.to];
  if (parsed.type === "pour" && rawT > 0.01 && rawT < 0.99 && jugs[parsed.from] && jugs[parsed.to]) {
    const src = jugs[parsed.from], dst = jugs[parsed.to], goingRight = dst.bx > src.bx, dir = goingRight ? 1 : -1;
    let moveEnv = rawT < 0.22 ? easeInOutCubic(rawT / 0.22) : (rawT <= 0.76 ? 1 : 1 - easeInOutCubic((rawT - 0.76) / 0.24));
    let tiltEnv = rawT > 0.14 && rawT < 0.28 ? easeInOutCubic((rawT - 0.14) / 0.14) : (rawT >= 0.28 && rawT <= 0.74 ? 1 : (rawT > 0.74 && rawT < 0.90 ? 1 - easeInOutCubic((rawT - 0.74) / 0.16) : 0));
    const targetPosX = goingRight ? (dst.bx - src.w * 0.62) : (dst.bx + dst.w - src.w * 0.38);
    src.x = src.bx + (targetPosX - src.bx) * moveEnv;
    src.y = src.by + (Math.min(src.by, dst.by) - 68 - src.by) * moveEnv;
    src.waterY = src.y + src.h - src.waterH;
    src.tilt = dir * tiltEnv * 0.68;
  }

  anim.lastJugRects = jugs.map(j => ({ i: j.i, x: j.x, y: j.y, w: j.w, h: j.h, lvl: j.lvl, cap: j.cap, waterH: j.waterH, waterY: j.waterY }));

  // Overhead chrome pump faucet on FILL
  if (parsed.type === "fill" && rawT > 0.04 && rawT < 0.96 && jugs[parsed.to]) {
    const j = jugs[parsed.to];
    const dropEnv = rawT < 0.14 ? easeInOutCubic(rawT / 0.14) : (rawT > 0.86 ? 1 - easeInOutCubic((rawT - 0.86) / 0.14) : 1);
    const fx = j.x + j.w / 2, fy = (j.y - 48) * dropEnv + (-36) * (1 - dropEnv);
    ctx.fillStyle = "#64748b"; ctx.fillRect(fx - 5, 0, 10, Math.max(0, fy));
    ctx.fillStyle = "#94a3b8"; roundRectPath(ctx, fx - 18, fy - 12, 36, 18, 6); ctx.fill();
    ctx.fillStyle = th.accent; ctx.fillRect(fx - 8, fy + 4, 16, 6);
    if (rawT > 0.14 && rawT < 0.86) {
      const sw = 10 + Math.sin(anim.time * 34) * 2.2;
      const sg = ctx.createLinearGradient(fx - sw, fy, fx + sw, fy);
      sg.addColorStop(0, th.back); sg.addColorStop(0.5, th.crest); sg.addColorStop(1, th.back);
      ctx.fillStyle = sg; ctx.fillRect(fx - sw / 2, fy + 9, sw, Math.max(0, j.waterY - (fy + 9) + 8));
      splashSpring(j.i, 0.5, 65 + Math.sin(anim.time * 22) * 25);
      if (Math.random() < 0.7) spawnParticles(fx, j.waterY, 2, th.crest, 120);
    }
  }

  // Drain vortex on EMPTY
  if (parsed.type === "empty" && rawT > 0.06 && rawT < 0.92 && jugs[parsed.from]) {
    const j = jugs[parsed.from], ex = j.x + j.w / 2;
    ctx.fillStyle = "rgba(244,63,94,0.68)"; ctx.fillRect(ex - 6, floorY - 2, 12, 60);
    splashSpring(j.i, 0.5, -36 + Math.sin(anim.time * 18) * 18);
    if (Math.random() < 0.6) spawnParticles(ex, floorY + 20, 2, th.crest, 90);
  }

  // ===== DRAW JUGS =====
  const order = jugs.slice().sort((a, b) => (Math.abs(a.tilt) > 0.01 ? 1 : 0) - (Math.abs(b.tilt) > 0.01 ? 1 : 0));
  order.forEach(j => {
    const hovered = anim.hoveredJug === j.i;
    ctx.save();
    const cx = j.x + j.w / 2, cy = j.y + j.h / 2;
    if (Math.abs(j.tilt) > 0.001) { ctx.translate(cx, cy); ctx.rotate(j.tilt); ctx.translate(-cx, -cy); }

    // Goal rotating spotlight rays
    if (j.isGoalJug) {
      ctx.save(); ctx.translate(cx, cy); ctx.rotate(anim.time * 0.45);
      for (let r = 0; r < 8; r++) {
        ctx.rotate(Math.PI / 4);
        ctx.fillStyle = "rgba(16,185,129,0.08)";
        ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-18, -220); ctx.lineTo(18, -220); ctx.closePath(); ctx.fill();
      }
      ctx.restore();
      ctx.shadowColor = "rgba(16,185,129,0.9)"; ctx.shadowBlur = 34 + Math.sin(anim.time * 6) * 10;
    } else if (j.isFull) {
      ctx.shadowColor = th.glow; ctx.shadowBlur = 24 + Math.sin(anim.time * 7) * 6;
    } else if (hovered) {
      ctx.shadowColor = th.glow; ctx.shadowBlur = 24;
    }

    roundRectPath(ctx, j.x, j.y, j.w, j.h, 18);
    const glassBg = ctx.createLinearGradient(j.x, j.y, j.x + j.w, j.y);
    glassBg.addColorStop(0, "rgba(255,255,255,0.13)"); glassBg.addColorStop(0.5, "rgba(255,255,255,0.03)"); glassBg.addColorStop(1, "rgba(255,255,255,0.09)");
    ctx.fillStyle = glassBg; ctx.fill(); ctx.shadowBlur = 0;

    ctx.save();
    roundRectPath(ctx, j.x + 2, j.y + 2, j.w - 4, j.h - 4, 16); ctx.clip();
    if (j.waterH > 1) {
      const springs = anim.springs[j.i] || [], baseWY = j.y + j.h - j.waterH;
      ctx.beginPath(); ctx.moveTo(j.x, j.y + j.h + 4);
      for (let s = 0; s < N_SPRINGS; s++) ctx.lineTo(j.x + (s / (N_SPRINGS - 1)) * j.w, baseWY + Math.sin(s * 0.45 + anim.time * 3.8 + j.i) * 2.4 - (springs[s]?.y || 0) * 0.5);
      ctx.lineTo(j.x + j.w, j.y + j.h + 4); ctx.closePath();
      ctx.fillStyle = j.isGoalJug ? "rgba(52,211,153,0.45)" : th.back; ctx.fill();

      ctx.beginPath(); ctx.moveTo(j.x, j.y + j.h + 4);
      for (let s = 0; s < N_SPRINGS; s++) ctx.lineTo(j.x + (s / (N_SPRINGS - 1)) * j.w, baseWY + Math.sin(s * 0.5 + anim.time * 4.6 + j.i * 2) * 1.9 + (springs[s]?.y || 0));
      ctx.lineTo(j.x + j.w, j.y + j.h + 4); ctx.closePath();
      const wg = ctx.createLinearGradient(0, baseWY, 0, j.y + j.h);
      if (j.isGoalJug) { wg.addColorStop(0, "rgba(110,231,183,0.96)"); wg.addColorStop(0.5, "rgba(16,185,129,0.92)"); wg.addColorStop(1, "rgba(6,95,70,0.98)"); }
      else { wg.addColorStop(0, th.top); wg.addColorStop(0.45, th.mid); wg.addColorStop(1, th.deep); }
      ctx.fillStyle = wg; ctx.fill();

      // Internal caustic shimmer
      ctx.save(); ctx.globalAlpha = 0.18;
      for (let k = 0; k < 3; k++) {
        const sx = j.x + ((anim.time * 26 + k * 48) % (j.w + 40)) - 20;
        ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.moveTo(sx, baseWY); ctx.lineTo(sx + 18, baseWY); ctx.lineTo(sx - 12, j.y + j.h); ctx.lineTo(sx - 28, j.y + j.h); ctx.closePath(); ctx.fill();
      }
      ctx.restore();

      // Foam crest
      ctx.beginPath();
      for (let s = 0; s < N_SPRINGS; s++) {
        const px = j.x + (s / (N_SPRINGS - 1)) * j.w, py = baseWY + Math.sin(s * 0.5 + anim.time * 4.6 + j.i * 2) * 1.9 + (springs[s]?.y || 0);
        if (s === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.strokeStyle = j.isGoalJug ? "#ecfdf5" : th.crest; ctx.lineWidth = 2.6; ctx.stroke();

      // Bubbles
      (anim.bubbles[j.i] || []).forEach(b => {
        b.y -= b.speed * dt; if (b.y < 0) { b.y = 1; b.x = 0.08 + Math.random() * 0.84; }
        const bx = j.x + b.x * j.w + Math.sin(anim.time * 3.1 + b.wobble) * 3.5, by = baseWY + 12 + b.y * Math.max(0, j.waterH - 14);
        if (by > baseWY + 4 && by < j.y + j.h - 4) { ctx.beginPath(); ctx.arc(bx, by, b.r, 0, Math.PI * 2); ctx.fillStyle = "rgba(255,255,255,0.36)"; ctx.fill(); }
      });
    }
    ctx.restore();

    // Ticks & Target line
    ctx.strokeStyle = "rgba(255,255,255,0.34)"; ctx.lineWidth = 1.1;
    for (let t = (j.cap > 10 ? 2 : 1); t < j.cap; t += (j.cap > 10 ? 2 : 1)) {
      const ty = j.y + j.h - (t / j.cap) * j.h; ctx.beginPath(); ctx.moveTo(j.x + 2, ty); ctx.lineTo(j.x + 12, ty); ctx.stroke();
    }
    if (target <= j.cap && Math.abs(j.tilt) < 0.05) {
      const ty = j.y + j.h - (target / j.cap) * j.h;
      ctx.save(); ctx.setLineDash([6, 5]); ctx.strokeStyle = j.isGoalJug ? "#34d399" : "#fbbf24"; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.moveTo(j.x - 10, ty); ctx.lineTo(j.x + j.w + 10, ty); ctx.stroke(); ctx.restore();
      ctx.fillStyle = j.isGoalJug ? "#34d399" : "#fbbf24"; ctx.font = "700 10px 'JetBrains Mono', monospace"; ctx.textAlign = "right";
      ctx.fillText(`T=${target}L`, j.x - 14, ty + 3.5);
    }

    roundRectPath(ctx, j.x + 10, j.y + 14, 11, j.h - 28, 6); ctx.fillStyle = "rgba(255,255,255,0.14)"; ctx.fill();
    let bc = hovered ? "#fff" : "rgba(226,232,240,0.68)";
    if (j.isGoalJug) bc = "#34d399"; else if (j.isFull) bc = th.accent;
    else if (state.step > 0 && j.diff > 0) bc = "#6ee7b7"; else if (state.step > 0 && j.diff < 0) bc = "#fb7185";
    roundRectPath(ctx, j.x, j.y, j.w, j.h, 18); ctx.strokeStyle = bc; ctx.lineWidth = hovered || j.isGoalJug ? 3.2 : 2.5; ctx.stroke();
    ctx.beginPath(); ctx.moveTo(j.x + 14, j.y + 1); ctx.lineTo(j.x + j.w - 14, j.y + 1); ctx.strokeStyle = "rgba(255,255,255,0.88)"; ctx.lineWidth = 3.2; ctx.stroke();
    ctx.restore();

    // Labels below jug
    ctx.textAlign = "center"; ctx.fillStyle = "#fff"; ctx.font = "700 14px Inter, sans-serif";
    ctx.fillText(`Jug ${j.i + 1}`, j.bx + j.w / 2, floorY + 24);
    ctx.fillStyle = j.isGoalJug ? "#6ee7b7" : th.accent; ctx.font = "600 13px 'JetBrains Mono', monospace";
    ctx.fillText(`${Math.abs(j.lvl - Math.round(j.lvl)) < 0.05 ? Math.round(j.lvl) : j.lvl.toFixed(1)} / ${j.cap} L`, j.bx + j.w / 2, floorY + 44);

    // FULL 100% neon badge
    if (j.isFull && Math.abs(j.tilt) < 0.08) {
      const fy = j.by - 20 - Math.sin(anim.time * 6) * 3;
      ctx.font = "800 10px 'JetBrains Mono', monospace";
      const txt = "FULL 100%", tw = ctx.measureText(txt).width + 16;
      ctx.fillStyle = j.isGoalJug ? "rgba(16,185,129,0.28)" : "rgba(56,189,248,0.25)";
      ctx.strokeStyle = j.isGoalJug ? "#34d399" : th.accent; ctx.lineWidth = 1.4;
      roundRectPath(ctx, j.bx + j.w / 2 - tw / 2, fy - 10, tw, 20, 8); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#fff"; ctx.fillText(txt, j.bx + j.w / 2, fy + 3.5);
    } else if (state.step > 0 && j.diff !== 0 && Math.abs(j.tilt) < 0.08) {
      const fy = j.by - 18 - Math.sin(anim.time * 4.2) * 3;
      const txt = `${j.diff > 0 ? "+" : ""}${j.diff} L`, tw = ctx.measureText(txt).width + 18;
      ctx.fillStyle = j.diff > 0 ? "rgba(16,185,129,0.22)" : "rgba(244,63,94,0.22)";
      ctx.strokeStyle = j.diff > 0 ? "#34d399" : "#fb7185"; ctx.lineWidth = 1.3;
      roundRectPath(ctx, j.bx + j.w / 2 - tw / 2, fy - 11, tw, 22, 9); ctx.fill(); ctx.stroke();
      ctx.fillStyle = j.diff > 0 ? "#a7f3d0" : "#fecdd3"; ctx.fillText(txt, j.bx + j.w / 2, fy + 4);
    }
  });

  // Parabolic pour stream
  if (pourActive) {
    const src = jugs[parsed.from], dst = jugs[parsed.to], goingRight = dst.bx > src.bx;
    const scx = src.x + src.w / 2, scy = src.y + src.h / 2;
    const lx = goingRight ? src.w / 2 - 4 : -src.w / 2 + 4, ly = -src.h / 2 + 8;
    const mx = scx + lx * Math.cos(src.tilt) - ly * Math.sin(src.tilt);
    const my = scy + lx * Math.sin(src.tilt) + ly * Math.cos(src.tilt);
    const ex = dst.x + dst.w / 2, ey = Math.max(dst.y + 10, dst.waterY);
    const cpx = (mx + ex) / 2 + (goingRight ? 12 : -12), cpy = Math.min(my, ey) - 18;
    ctx.save(); ctx.beginPath(); ctx.moveTo(mx, my); ctx.quadraticCurveTo(cpx, cpy, ex, ey);
    ctx.strokeStyle = th.back.replace("0.34", "0.56"); ctx.lineWidth = 15 + Math.sin(anim.time * 28) * 2; ctx.lineCap = "round"; ctx.stroke();
    ctx.beginPath(); ctx.moveTo(mx, my); ctx.quadraticCurveTo(cpx, cpy, ex, ey);
    ctx.strokeStyle = th.crest; ctx.lineWidth = 6.5; ctx.setLineDash([14, 9]); ctx.lineDashOffset = -anim.time * 145; ctx.stroke(); ctx.restore();
    splashSpring(dst.i, 0.5, 62 + Math.sin(anim.time * 24) * 28);
    if (Math.random() < 0.78) spawnParticles(ex, ey, 2, th.crest, 138);
  }

  // Steam puffs
  anim.steam = anim.steam.filter(s => s.life > 0);
  anim.steam.forEach(s => {
    s.life -= dt; s.x += s.vx * dt; s.y += s.vy * dt; s.r += 9 * dt;
    ctx.globalAlpha = Math.max(0, (s.life / s.maxLife) * 0.52);
    ctx.fillStyle = "#e0f2fe"; ctx.beginPath(); ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2); ctx.fill();
  }); ctx.globalAlpha = 1;

  // Shockwaves, particles, confetti
  anim.shockwaves = anim.shockwaves.filter(s => s.life > 0);
  anim.shockwaves.forEach(s => {
    s.life -= dt; const p = 1 - Math.max(0, s.life / s.maxLife);
    ctx.globalAlpha = (1 - p) * 0.75; ctx.strokeStyle = s.col || th.accent; ctx.lineWidth = 3.5 * (1 - p) + 0.5;
    ctx.beginPath(); ctx.arc(s.x, s.y, s.r + (s.maxR - s.r) * p, 0, Math.PI * 2); ctx.stroke();
  }); ctx.globalAlpha = 1;

  anim.particles = anim.particles.filter(p => p.life > 0);
  anim.particles.forEach(p => {
    p.life -= dt; p.vy += 380 * dt; p.x += p.vx * dt; p.y += p.vy * dt;
    ctx.globalAlpha = Math.max(0, p.life / p.maxLife); ctx.fillStyle = p.color;
    ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
  }); ctx.globalAlpha = 1;

  anim.confetti = anim.confetti.filter(c => c.life > 0);
  anim.confetti.forEach(c => {
    c.life -= dt; c.vy += 210 * dt; c.x += c.vx * dt; c.y += c.vy * dt;
    ctx.globalAlpha = Math.max(0, c.life / c.maxLife); ctx.fillStyle = c.color;
    ctx.beginPath(); ctx.arc(c.x, c.y, c.r, 0, Math.PI * 2); ctx.fill();
  }); ctx.globalAlpha = 1;

  requestAnimationFrame(drawFrame);
}

// ================= EVENTS =================
document.querySelectorAll(".swatch").forEach(sw => {
  sw.onclick = () => {
    activeTheme = sw.dataset.t; document.documentElement.setAttribute("data-theme", activeTheme);
    document.querySelectorAll(".swatch").forEach(s => s.classList.remove("active")); sw.classList.add("active");
    playDrop(700, 0.05);
  };
});
document.getElementById("soundBtn").onclick = () => {
  soundEnabled = !soundEnabled;
  const b = document.getElementById("soundBtn"); b.classList.toggle("active", soundEnabled);
  document.getElementById("soundText").textContent = soundEnabled ? "Sound ON" : "Sound OFF";
  if (soundEnabled) playDrop(660, 0.07);
};
document.getElementById("solveBtn").onclick = () => { ensureAudio(); solveProblem(true); };
document.getElementById("treeBtn").onclick = showTreeModal;
document.getElementById("compareBtn").onclick = showCompareModal;
document.getElementById("checkBtn").onclick = showCheckModal;
document.getElementById("modalClose").onclick = closeModal;
document.getElementById("modalBackdrop").onclick = (e) => { if (e.target.id === "modalBackdrop") closeModal(); };
document.querySelectorAll(".chip").forEach(ch => {
  ch.onmouseenter = () => playHoverTick();
  ch.onclick = () => { ensureAudio(); document.getElementById("capsInput").value = ch.dataset.caps; document.getElementById("targetInput").value = ch.dataset.target; solveProblem(true); };
});
document.getElementById("resetBtn").onclick = () => { stopPlaying(); state.step = 0; syncStepToAnimation(false); };
document.getElementById("endBtn").onclick = () => { const r = getActiveResult(); if (!r) return; stopPlaying(); state.step = r.steps; syncStepToAnimation(false); };
document.getElementById("prevBtn").onclick = () => { stopPlaying(); state.step = Math.max(0, state.step - 1); syncStepToAnimation(false); };
document.getElementById("nextBtn").onclick = () => { const r = getActiveResult(); if (!r) return; stopPlaying(); state.step = Math.min(r.steps, state.step + 1); syncStepToAnimation(false); };
document.getElementById("playBtn").onclick = () => { if (state.playing) stopPlaying(); else startPlaying(); };
document.getElementById("stepSlider").oninput = (e) => { stopPlaying(); state.step = parseInt(e.target.value, 10); syncStepToAnimation(false); };
document.querySelectorAll(".speed-pill").forEach(pill => {
  pill.onclick = () => { state.speed = parseFloat(pill.dataset.speed); document.querySelectorAll(".speed-pill").forEach(p => p.classList.remove("active")); pill.classList.add("active"); if (state.playing) { stopPlaying(); startPlaying(); } };
});
window.addEventListener("keydown", (e) => {
  if (e.target.tagName === "INPUT") return;
  if (e.key === "ArrowRight") document.getElementById("nextBtn").click();
  else if (e.key === "ArrowLeft") document.getElementById("prevBtn").click();
  else if (e.key === " ") { e.preventDefault(); document.getElementById("playBtn").click(); }
  else if (e.key === "Escape") closeModal();
});
window.addEventListener("resize", () => { resizeCanvas(); resizeAmb(); });

(async function boot() {
  resizeCanvas(); resizeAmb(); requestAnimationFrame(drawFrame);
  await loadMeta(); await solveProblem(false);
})();
</script>
</body>
</html>
"""


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args): pass

    def _send_json(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/meta":
            self._send_json(200, {"algorithms": list(ALGORITHMS), "heuristics": list(HEURISTICS)})
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            data = self._read_json()
            if path == "/api/solve":
                caps, target = read_inputs(data.get("caps", ""), data.get("target", ""))
                if not maybe_solvable(caps, target):
                    self._send_json(400, {"error": f"NO SOLUTION: {target} L cannot be measured with jugs {tuple(caps)}"})
                    return
                all_results = run_all(Problem(caps, target))
                if all_results is None:
                    self._send_json(400, {"error": "NO SOLUTION (explored every state)."})
                    return
                self._send_json(200, {"caps": caps, "target": target, "results": {n: _serialize_result(r) for n, r in all_results.items()}})
            elif path == "/api/tree":
                caps = [int(x) for x in data.get("caps", [])]; target = int(data.get("target", 0))
                self._send_json(200, {"image": _render_tree_png_clean(Problem(caps, target))})
            elif path == "/api/check_heuristics":
                caps = [int(x) for x in data.get("caps", [])]; target = int(data.get("target", 0))
                p = Problem(caps, target); checks = []
                for hname in HEURISTICS:
                    c = check_heuristic(p, hname); r = astar(p, hname)
                    checks.append({"name": hname, "states": int(c["states"]), "admissible": bool(c["admissible"]),
                                   "consistent": bool(c["consistent"]), "found": bool(r.found),
                                   "cost": r.cost if r.found else None, "steps": int(r.steps) if r.found else None,
                                   "expanded": int(r.expanded)})
                self._send_json(200, {"caps": caps, "target": target, "checks": checks})
            elif path == "/api/compare":
                rows = run_instances()
                self._send_json(200, {"rows": [{"label": lbl, "results": {n: _serialize_result(r) for n, r in res.items()}} for lbl, res in rows]})
            else:
                self._send_json(404, {"error": "Unknown endpoint"})
        except ValueError as err:
            self._send_json(400, {"error": str(err)})
        except Exception as err:
            traceback.print_exc(); self._send_json(500, {"error": f"Server error: {err}"})


def run_gui():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    url = f"http://127.0.0.1:{server.server_address[1]}"
    print("\n" + "=" * 62)
    print("  Water Jug AI Studio MAX is running!")
    print(f"  Open in browser: {url}")
    print("  Press Ctrl+C in this terminal to stop.")
    print("=" * 62 + "\n")
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nShutting down...")
    finally: server.server_close()


if __name__ == "__main__":
    run_gui()