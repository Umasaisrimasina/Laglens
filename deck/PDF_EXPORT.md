# PDF export of the Round 2 deck (manual step)

`deck/LagLens_Round2.pdf` must be re-exported by hand after every `python3 deck/tools/build_deck.py`. No LibreOffice is installed, and `qlmanage` is blocked in the build sandbox, so the build environment cannot render or export.

The portal accepts one file, PDF or presentation, max 10 MB. The upload target is `deck/LagLens_Round2.pdf`, kept at 9.5 MB or less.

Steps (about 2 minutes):

1. Open `deck/LagLens_Round2.pptx` in PowerPoint or Keynote.
2. Look at every slide once. Slides 4, 5, 6 and 8 are the densest; the generator sizes text by estimate, not by rendering. Fix by hand if text runs outside a box.
3. Export: PowerPoint, File > Save As > PDF. Keynote, File > Export To > PDF (Image quality: Better).
4. Save as `deck/LagLens_Round2.pdf`.
5. Check the size: `ls -l deck/LagLens_Round2.pdf`. The previous export was about 1.7 MB.
6. If it is over 9.5 MB: re-export from Keynote with "Image quality: Good", or open the PDF in Preview > File > Export > Quartz Filter "Reduce File Size".
7. Notes pages are not needed in the PDF.

Regenerate the pptx at any time with `python3 deck/tools/build_deck.py` (stdlib only).
