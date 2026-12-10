# 10 · UI style: plain white/black/grey

**Goal:** it should look like a network engineer's tool, not an "AI product". Readable in a 3-minute video, with nothing flashy.

## 1. Tokens (`ui/style.css`)
```css
:root{
  --bg:#FFFFFF; --text:#111111; --text-2:#555555; --muted:#888888;
  --line:#DDDDDD; --panel:#F5F5F5; --strong:#000000;
  --font: system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;
  --mono: ui-monospace,Menlo,Consolas,monospace;
}
body{background:var(--bg);color:var(--text);font:14px/1.45 var(--font);margin:0}
.panel{border:1px solid var(--line);border-radius:2px;background:var(--bg);padding:12px}
.num{font-family:var(--mono)}
.badge{border:1px solid var(--text);padding:0 6px;font-weight:600}
.badge.inverse{background:var(--strong);color:#fff}   /* only for SAFE MODE / ROLLED BACK */
table{border-collapse:collapse;width:100%} td,th{border-bottom:1px solid var(--line);padding:4px 6px;text-align:left}
th{color:var(--text-2);font-weight:600}
```

**Not allowed:**
- blue/purple/teal/neon, gradients, shadows, glows, glass blur;
- emojis, sparkle icons, "AI" badges, chat bubbles;
- large rounded cards, animations beyond a value update;
- external fonts, icons or CDNs.

## 2. Layout (1280 px wide, readable at 1080p video)
```
┌──────────────────────────────────────────────────────────────────────────────┐
│ LagLens   Level: ADDON   WAN-1 SIM  ↓ 36.2 / ↑ 8.1 Mbps   Verdict: LINE_DOWN (0.92)  [SAFE MODE] │
├───────────────────────────────┬───────────────────────────────┬──────────────┤
│ Internet RTT (ms)  ▁▂▇▆▃▁     │ Jitter (ms)                   │ Loss (%)     │
├───────────────────────────────┼───────────────────────────────┼──────────────┤
│ Throughput down/up (Mbps)     │ Queue delay: Voice vs BestEff │ Fairness Jain│
├───────────────────────────────┴───────────────────────────────┴──────────────┤
│ Devices: name · IP · home RTT · jitter · loss · classes                      │
├──────────────────────────────────────────────┬───────────────────────────────┤
│ Lag Reports (newest first)                    │ Boost: [IP ▾] [30 min] [Boost] │
│ 21:04 · Your call lagged (+182 ms)… kept.     │ Active: 10.0.1.2 · 27:41 left  │
│                                               │ Correct class: [flow ▾][voice] │
├──────────────────────────────────────────────┴───────────────────────────────┤
│ Active actions: id · kind · target · TTL · state (VERIFYING / KEPT / ROLLED BACK)│
└──────────────────────────────────────────────────────────────────────────────┘
```

## 3. Charts (`<canvas>`)
- 60-second window.
- 1.5 px **black** line; a second series in **grey `#888` dashed**.
- Grid `#DDD`; axis labels `#555`, 12 px; no fill under lines.
- The latest value is printed in monospace at the top right of each chart.
- Verdict changes appear as a thin vertical **black** line with a 1-word label.

## 4. Words over colours
- **States:** `OK` · `HIGH` · `VERIFYING` · `KEPT` · **`ROLLED BACK`** · **`SAFE MODE`** (inverse badge).
- **Numbers:** always with units (ms, Mbps, %).
- The Lag Report is plain sentences, newest first.
