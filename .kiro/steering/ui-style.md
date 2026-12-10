---
inclusion: fileMatch
fileMatchPattern: "laglens/ui/**"
---
# UI style: plain, white/black/grey, not "AI-looking" (full guide: `docs/10_UI_STYLE.md`)

- **Colours only:**
  - background `#FFFFFF`;
  - text `#111111`;
  - secondary text `#555555`;
  - muted `#888888`;
  - borders/grid `#DDDDDD`;
  - panel `#F5F5F5`;
  - emphasis = **black bold**.
  - **No** blue, purple, teal, neon, gradients, glows, glassmorphism, emojis, sparkles, rounded "AI cards" or shadows.
- **Font:** `system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif`. Numbers in `ui-monospace, Menlo, Consolas, monospace`. Sizes 13–15 px body, 18 px headers.
- **Layout:** top bar (name, level, verdict as plain text); a grid of simple bordered panels; plain HTML tables; `<canvas>` line charts with black lines, grey grid and no fill. 1 px borders, 2 px corner radius max.
- **States** are shown with words and weight, not colour: `OK`, `HIGH`, **`ROLLED BACK`**, **`SAFE MODE`** (black background, white text, the only inverted element).
- **No external assets** (fonts, CDNs, icon packs). Total UI < 50 KB.
