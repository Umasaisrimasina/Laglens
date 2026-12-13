# Edit guide: CapCut desktop (Mac)

Goal: one MP4, 2:40 long, 1080p, 30 fps, at most 45 MB (hard limit 50 MB). Use only cuts and fades. No transitions packs, effects, stickers or music with licence questions.

Never commit a video. `video/clips/` and `*.mp4` are git-ignored.

## Inputs

| Input | Source | Status |
|---|---|---|
| `video/NARRATION.md`, `TELEPROMPTER.md`, `captions.srt` | Agent 1 | exist |
| Clips in `video/clips/` | `RECORDING_CHECKLIST.md` | not recorded when this guide was written |
| Slides `video/assets/slide01/02/03/04/06/08/10.png` | Agent 4 | exist (rendered from the stale PDF; re-render after the PDF is re-exported, see `video/assets/README.md`) |
| Caption cards and corner labels | Agent 4 | exist: `card1.png` to `card6.png` (cards for M1 to M6), `label_emulated_lab.png`, `label_real_home.png`. There is no `label_real_call.png`; for C1 use a CapCut text box (below). |

Clip names (exactly as in `RECORDING_CHECKLIST.md`): `C_S1_none.mp4`, `C_S1_laglens.mp4`, `C_S2_drop.mp4`, `M1_verdict_report.mp4`, `M2_boost_countdown_expiry.mp4`, `M3_class_correction.mp4`, `M4_rollback_or_safe_mode.mp4`, `M5_reset_no_trace.mp4`, `M6_probe_level.mp4`. Real quick test: `R_quick_take.mov` (one continuous take), `R_setup_iphone.mov` (setup B-roll). Optional: `C1_real_call_stutter.mp4` (hook) and `C7_setup_wide.mp4` (B-roll, not in the 2:40 timing).

## Timeline

Total 160 s. (The briefing's 2:50 figure does not match its own segment lengths, which sum to 160 s. This guide follows the segment lengths and `NARRATION.md`.) Set the project to 1920x1080, 30 fps before importing.

| # | Segment | Start-end | Dur | File on the video track | Overlay / label |
|---|---|---|---|---|---|
| 1 | Hook | 0:00-0:10 | 10 s | `C1_real_call_stutter.mp4` (optional). Without it: `slide01.png` for 4 s, then the first 6 s of `C_S1_none.mp4` | If C1 is used: text box "Real home line: the problem, no LagLens" for its whole length. Never present C1 as a LagLens result. |
| 2 | Problem | 0:10-0:25 | 15 s | `slide02.png` | none |
| 3 | Solution | 0:25-0:40 | 15 s | `slide03.png` | none |
| 4 | Architecture | 0:40-0:50 | 10 s | `slide04.png` | none |
| 5a | S1, without LagLens | 0:50-1:00 | 10 s | `C_S1_none.mp4`, first 10 s (or the S1 replay) | `label_emulated_lab.png`, text "S1, no QoS (EMULATED, N=3)" |
| 5b | S1, with LagLens | 1:00-1:15 | 15 s | `C_S1_laglens.mp4`, 15 s: terminal, then the dashboard verdict | `label_emulated_lab.png`, text "S1, vs no QoS (EMULATED)" |
| 6 | S2 drop | 1:15-1:30 | 15 s | `C_S2_drop.mp4` | `label_emulated_lab.png`, text "S2: link drops 100 to 20 Mbps" |
| 7a | Montage M1 | 1:30-1:35 | 5 s | `M1_verdict_report.mp4` | `card1.png` |
| 7b | M2 | 1:35-1:40 | 5 s | `M2_boost_countdown_expiry.mp4` = replay of `fixtures/sample_decisions.jsonl` (its `intent` event). No live countdown was recorded. If this clip is not made, cut M2 and stretch M1 and M3 to 7.5 s each; the montage stays 30 s | `card2.png`, text "Replayed decision log (synthetic example)" |
| 7c | M3 | 1:40-1:45 | 5 s | `M3_class_correction.mp4` | `card3.png` |
| 7d | M4 | 1:45-1:50 | 5 s | `M4_rollback_or_safe_mode.mp4` | `card4.png` (say which one was shown) |
| 7e | M5 | 1:50-1:55 | 5 s | `M5_reset_no_trace.mp4` | `card5.png`. Add "NO_TRACE_OK" as an edit text only after the empty `tc` and `nft` output is on screen; the daemon never prints it |
| 7f | M6 | 1:55-2:00 | 5 s | `M6_probe_level.mp4` | `card6.png` |
| 8a | Results, classifier | 2:00-2:10 | 10 s | `slide06.png` | none (slide already says EMULATED) |
| 8b | Results, S1 table | 2:10-2:20 | 10 s | `slide08.png` | none |
| 9 | Production + limits | 2:20-2:35 | 15 s | `slide10.png` | none |
| 10 | End | 2:35-2:40 | 5 s | `slide01.png` | none |

Rules for labels:

- Segments 5a and 5b remain EMULATED lab clips with `label_emulated_lab.png`.
- The current result is **REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026)**. The production segment and captions state the corrected rerun's added p95 and goodput values.
- Every lab clip (6, and M-clips that came from the VM) gets `label_emulated_lab.png` as the corner label for its whole length.
- Replay clips (M1, M3, M6 from `fixtures/sample_decisions.jsonl`) show a SYNTHETIC EXAMPLE Lag Report. Keep that text visible, or add the label "Synthetic example".
- `label_real_home.png` may label only the corrected successful rerun result. `R_quick_take.mov` came from the earlier failed load capture, so it may appear only as setup B-roll captioned "Earlier setup attempt, load capture failed; superseded", with no result numbers over that footage. If C1 is used, its text box says "Real home line: the problem, no LagLens".

## Segment 5 from lab clips (step by step)

1. Import `C_S1_none.mp4` and `C_S1_laglens.mp4` (or the S1 replay recorded from `results_n3`).
2. Put 10 s of the none clip as 5a and 15 s of the laglens clip as 5b. Add `label_emulated_lab.png` top corner with the texts in the table.
3. Optional B-roll: `R_setup_iphone.mov` or setup and routing parts of `R_quick_take.mov`, no numbers, caption as in the label rules. Not part of the 2:40 timing.
4. Lab clips still to record, with `label_emulated_lab.png` (nothing confirmed recorded yet): M4 (safe mode, not a rollback), M6 (probe level ADDON, airtime not available), `C_S2_drop.mp4`, optional M5 (reset). M1, M3 use the fixture replay; M2 is the fixture replay or cut (see table).

## Steps in CapCut

1. New project. Set ratio 16:9, then check Project settings: 1920x1080, 30 fps. (Menu names differ by version; UNVERIFIED.)
2. Import: Media > Import. Select all of `video/clips/` and `video/assets/`.
3. Drag clips and slides onto the main video track in the table order. For a slide, drag the image, then drag its right edge until the duration matches the table (CapCut shows the duration while dragging; or right-click the clip and use Duration, UNVERIFIED).
4. Trim a clip: put the playhead at the cut point, select the clip, press `Cmd+B` to split, select the unwanted part, press `Delete`. Use "Ripple delete" behaviour so no gap remains (UNVERIFIED; if a gap appears, drag the next clips left). Keep each clip to its table duration.
5. Speed up M2's middle: split out the middle, select it, Speed panel, set 4x to 8x (UNVERIFIED panel name). Keep the final M2 at about 5 s.
6. Voice-over: Media > Record, or import your recorded audio and place it on the audio track from 0:00. Read from `TELEPROMPTER.md`. Align each segment start to the table. If a segment's voice runs long, cut words, not the timeline.
7. Fades: only these two. Fade in on the first clip (about 0.5 s) and fade out on the last (about 0.5 s). Between segments use hard cuts. If you want a transition, use "Dissolve" at 0.3 s at most (UNVERIFIED name).
8. Labels: drag the label PNG to a track above the video, stretch it over the clip, and position it in a top corner. Fallback: Text > Add text, type `EMULATED lab`, font size about 36, white text on a dark background box, place it top left, stretch to the clip length. For C1 use the text `Real home line: the problem, no LagLens`.
9. Caption cards for the montage: drag `card1.png` to `card6.png` (for M1 to M6) onto the overlay track over the lower third of the matching clip. Fallback: a text box with the caption line from `NARRATION.md` (the montage table).
10. Check the playhead at 0:50, 1:00, 1:15, 1:30, 2:00, 2:20, 2:35 and 2:40. The end must be 2:40 (160 s).

## Captions: import `captions.srt`

1. Text (left toolbar) > Captions > Local captions (or "Import captions"). UNVERIFIED: the exact name varies by version.
2. Choose `video/captions.srt`. CapCut places one caption track.
3. Check that the first cue starts at 0:00 and the last ends by 2:40. If timings drift against your voice, drag the whole caption track, or edit single cues.
4. Style once: white text, dark outline or box, bottom center, size so that two lines fit. Apply to all captions (look for "Apply to all", UNVERIFIED).
5. Keep captions out of the area used by caption cards. Move cards or captions up or down so they do not overlap.

Fallback if import fails: Text > Default text, one text box per cue copied from `captions.srt`, placed at the cue start and stretched to the cue end. Slow, so try importing again first (some versions only take `.srt` in UTF-8; save it again as UTF-8 if needed).

## Export

1. Click Export (top right).
2. Name: `LagLens_demo.mp4`. Save outside the repo or in `video/clips/` (ignored).
3. Settings (names UNVERIFIED, they differ by version):
   - Resolution: 1080p.
   - Frame rate: 30 fps.
   - Bitrate: choose "Lower" (not "Recommended" and not "Higher"). If a "Customize" option shows a number, set about 1800 kbps.
   - Codec: H.264. Format: mp4.
   - Audio: AAC. If a bitrate field exists, 96 kbps.
   - Keep "Export audio" on. Keep any "export captions as separate file" option off, so the captions stay in the picture.
4. Export.

Expected size: 160 s at about 1.9 Mbps total (1.8 video plus 96 kbps audio) is about 38 MB. Target 45 MB or less; for 160 s that allows about 2.2 Mbps total.

## Check size and duration

```
ls -lh ~/path/to/LagLens_demo.mp4
mdls -name kMDItemDurationSeconds ~/path/to/LagLens_demo.mp4
```

Pass: size at most 45 MB (never above 50 MB) and duration at most 180 s (aim for 160 s). `ls -lh` uses binary units (`M` is 1,048,576 bytes), so a file shown as 47M is about 49.3 MB decimal. Over 45M means over target: re-export.

Then watch the whole file once, with sound, in QuickTime. Check: no real name, IP, MAC, SSID or token is visible; labels are on every lab clip; audio is not clipped.

## If the file is over 50 MB

1. Re-export from CapCut at 720p (1280x720), 30 fps, "Lower" bitrate. Check again.
2. Or compress the exported file (fallbacks below). Do not re-compress more than once; quality falls each time.

### Fallback A: QuickTime Player

File > Open the MP4 > File > Export As > 720p. (Menu path is standard QuickTime; the resulting bitrate is not controllable.)

### Fallback B: HandBrake

1. Open the file. Preset: "Fast 1080p30".
2. Video tab: Encoder H.264, Framerate 30, Constant framerate, "Avg Bitrate (kbps)" 1800, tick "2-pass encoding" if offered.
3. Audio tab: AAC, bitrate 96, mixdown stereo.
4. Summary: Format MP4. Name the output `LagLens_demo_small.mp4`. Start Encode.
5. Run the size check again.

### Fallback C: ffmpeg (not installed here; only if you install it)

```
ffmpeg -i LagLens_demo.mp4 -c:v libx264 -b:v 1800k -maxrate 2000k -bufsize 4000k -c:a aac -b:a 96k LagLens_demo_small.mp4
```

For 720p add `-vf scale=1280:720` before `-c:v`.

## Final checklist

- [ ] Duration 2:40 (never above 3:00).
- [ ] Size at most 45 MB (never above 50 MB).
- [ ] 1080p 30 fps (or 720p if you had to re-export).
- [ ] "EMULATED lab" on every lab clip; C1 captioned as problem only.
- [ ] The production segment shows the corrected REAL HOME added p95 199/6 ms and goodput 38.2/34.3 Mbps, with N=2 per arm. Any `R_quick_take.mov` footage is explicitly the earlier failed attempt and is captioned superseded.
- [ ] REAL HOME and EMULATED values are visually separate.
- [ ] No personal data on screen.
- [ ] `git status` shows no video file.
