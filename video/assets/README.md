# Video assets

- `slide01,02,03,04,06,08,10.png`: 1920x1080, rendered from `deck/LagLens_Round2.pdf` (page number = slide number).
- `card1..6.png`: caption cards, black on white, one line each.
- `label_emulated_lab.png`, `label_real_home.png`: small transparent corner labels (360x72 and 300x72).

Regenerate everything (macOS, needs `swift`; re-export the PDF from the deck first):

    swift deck/tools/render_slides.swift deck/LagLens_Round2.pdf video/assets 1,2,3,4,6,8,10 && swift deck/tools/render_cards.swift video/assets
