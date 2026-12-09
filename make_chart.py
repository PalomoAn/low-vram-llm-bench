#!/usr/bin/env python3
"""Draw docs/decode-speed.svg from a results.jsonl: decode speed per model and engine.

    python3 make_chart.py                                  # bench-results/results.jsonl
    python3 make_chart.py results/results.jsonl -o docs/decode-speed.svg

Standard library only. The SVG follows the viewer's light/dark setting.
"""
import argparse, json, os, statistics
from html import escape

CONFIGS = ["bench_config.nodl.json", "bench_config.35b.json"]
ENGINES = [("ollama", "Ollama"), ("magnitude", "Magnitude")]
THRESHOLD = 8.0   # usable decode speed, tok/s (bench_config "thresholds")
BASE_CTX = 1536   # ladder context used for the bars

def load_models(here):
    seen, models = set(), []
    for c in CONFIGS:
        p = os.path.join(here, c)
        if not os.path.exists(p):
            continue
        for m in json.load(open(p))["ladder"]["models"]:
            if m["label"] not in seen:
                seen.add(m["label"]); models.append(m)
    return sorted(models, key=lambda m: m.get("size_gb") or 0)

def summarize(rows, label, engine, contexts):
    # Same rows as the report: Magnitude's extra drafter-off round is a separate experiment.
    rs = [r for r in rows if r.get("phase") == "ladder" and r.get("label") == label and r.get("engine") == engine
          and r.get("drafter", "auto") == "auto"]
    if not rs:
        return None
    ok = [r["decode_tps"] for r in rs if r.get("status") == "ok" and r.get("decode_tps") and r.get("target_ctx") == BASE_CTX]
    # Describe only what was measured: the first context with failures, else the largest one that worked.
    note, max_ok = "", None
    for c in contexts:
        at = [r for r in rs if r.get("target_ctx") == c]
        if not at:
            continue
        n_ok = sum(1 for r in at if r.get("status") == "ok")
        if n_ok == 0:
            note = f"fails at {kctx(c)} context"; break
        if n_ok < len(at):
            note = f"{len(at) - n_ok} of {len(at)} runs fail at {kctx(c)}"; break
        max_ok = c
    if not note and max_ok:
        note = f"ok up to {kctx(max_ok)} context" + ("" if max_ok == contexts[-1] else " (larger not run)")
    err = next((r.get("status", "") for r in rs if r.get("status") != "ok"), "")
    return {"tps": statistics.median(ok) if ok else None, "note": note, "err": err}

def short_err(err):
    e = err.lower()
    if "404" in e or "not_found" in e: return "not supported (no kernels for this model family)"
    if "nonfinite" in e or "device lost" in e: return "failed (GPU driver timeouts)"
    if "timed out" in e or "timeout" in e: return "failed (timeout)"
    return "failed"

def kctx(c): return f"{c / 1024:g}k" if c >= 1024 else str(c)

def render(models, rows, contexts):
    W, left, right = 780, 200, 250
    plot_w = W - left - right
    xmax = 30.0
    x = lambda v: left + plot_w * min(v, xmax) / xmax
    bar_h, bar_gap, group_gap = 16, 2, 20
    top = 108
    group_h = 2 * bar_h + bar_gap
    H = top + len(models) * (group_h + group_gap) + 72
    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">')
    o.append('''<style>
  .bg{fill:#ffffff} .t1{fill:#191919} .t2{fill:#666666} .grid{stroke:#e4e4e4} .axis{stroke:#bdbdbd}
  .s1{fill:#257de0} .s2{fill:#f47230} .thr{stroke:#191919}
  .halo{paint-order:stroke;stroke:#ffffff;stroke-width:5px;stroke-linejoin:round}
  @media (prefers-color-scheme: dark){
    .bg{fill:#191919} .t1{fill:#efefef} .t2{fill:#9c9c9c} .grid{stroke:#2e2e2e} .axis{stroke:#4a4a4a}
    .s1{fill:#338ced} .s2{fill:#e76624} .thr{stroke:#efefef}
    .halo{stroke:#191919}
  }
  text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
</style>''')
    o.append(f'<title id="t">Decode speed by model and engine</title>')
    o.append(f'<desc id="d">Median tokens per second at a 1.5k-token prompt on an RX 560X 4 GB capped at 35 W, Ollama vs Magnitude.</desc>')
    o.append(f'<rect class="bg" width="{W}" height="{H}" rx="8"/>')
    o.append(f'<text class="t1" x="24" y="34" font-size="18" font-weight="600">Decode speed, Ollama vs Magnitude</text>')
    o.append(f'<text class="t2" x="24" y="56" font-size="13">RX 560X 4 GB laptop, GPU capped at 35 W, thinking off. Median tok/s at a 1.5k-token prompt; higher is better.</text>')
    # legend
    lx = 24
    for i, (_, name) in enumerate(ENGINES):
        o.append(f'<rect class="s{i+1}" x="{lx}" y="72" width="12" height="12" rx="2"/>')
        o.append(f'<text class="t1" x="{lx+18}" y="82" font-size="13">{name}</text>')
        lx += 110
    plot_top, plot_bot = top - 8, H - 72
    # grid + axis ticks
    for v in range(0, int(xmax) + 1, 5):
        cls = "axis" if v == 0 else "grid"
        o.append(f'<line class="{cls}" x1="{x(v):.1f}" y1="{plot_top}" x2="{x(v):.1f}" y2="{plot_bot}" stroke-width="1"/>')
        o.append(f'<text class="t2" x="{x(v):.1f}" y="{plot_bot + 18}" font-size="12" text-anchor="middle">{v}</text>')
    o.append(f'<text class="t2" x="{left + plot_w / 2:.1f}" y="{plot_bot + 36}" font-size="12" text-anchor="middle">tokens per second</text>')
    # threshold
    o.append(f'<line class="thr" x1="{x(THRESHOLD):.1f}" y1="{plot_top - 6}" x2="{x(THRESHOLD):.1f}" y2="{plot_bot}" stroke-width="1.5" stroke-dasharray="4 4" opacity="0.6"/>')
    o.append(f'<text class="t2" x="{x(THRESHOLD) + 6:.1f}" y="{plot_top - 4}" font-size="12">usable: {THRESHOLD:g} tok/s</text>')
    y = top
    for m in models:
        cy = y + group_h / 2
        o.append(f'<text class="t1" x="{left - 12}" y="{cy - 2:.1f}" font-size="13" text-anchor="end" font-weight="500">{escape(m["label"])}</text>')
        if m.get("size_gb"):
            o.append(f'<text class="t2" x="{left - 12}" y="{cy + 14:.1f}" font-size="12" text-anchor="end">{m["size_gb"]:g} GB file</text>')
        for i, (eng, name) in enumerate(ENGINES):
            by = y + i * (bar_h + bar_gap)
            s = summarize(rows, m["label"], eng, contexts)
            tip = f'{m["label"]}, {name}'
            if s and s["tps"]:
                v = s["tps"]; x0, x1 = x(0) + 1, x(v)
                r = min(4, (x1 - x0) / 2)
                o.append(f'<path class="s{i+1}" d="M{x0:.1f},{by} H{x1 - r:.1f} Q{x1:.1f},{by} {x1:.1f},{by + r} V{by + bar_h - r} Q{x1:.1f},{by + bar_h} {x1 - r:.1f},{by + bar_h} H{x0:.1f} Z"><title>{escape(tip)}: {v:.1f} tok/s</title></path>')
                o.append(f'<text class="halo" x="{x1 + 6:.1f}" y="{by + bar_h - 3}" font-size="12"><tspan class="t1" font-weight="600">{v:.1f}</tspan><tspan class="t2" dx="8">{escape(s["note"])}</tspan></text>')
            else:
                why = "not tested" if s is None else short_err(s["err"])
                o.append(f'<text class="t2 halo" x="{x(0) + 6:.1f}" y="{by + bar_h - 3}" font-size="12" font-style="italic">{name}: {why}</text>')
        y += group_h + group_gap
    o.append(f'<text class="t2" x="24" y="{H - 12}" font-size="11">Source: results.jsonl (ladder phase, 3+ runs per bar). Bars past 30 tok/s are clipped.</text>')
    o.append('</svg>')
    return "\n".join(o)

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("results", nargs="?", default=os.path.join(here, "bench-results", "results.jsonl"))
    ap.add_argument("-o", "--out", default=os.path.join(here, "docs", "decode-speed.svg"))
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.results) if l.strip()]
    models = load_models(here)
    contexts = json.load(open(os.path.join(here, CONFIGS[0])))["ladder"]["contexts"]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, "w").write(render(models, rows, contexts))
    print(f"wrote {a.out}")

if __name__ == "__main__":
    main()
