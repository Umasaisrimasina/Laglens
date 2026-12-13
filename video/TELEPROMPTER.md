# Teleprompter

One block per segment. Read at a steady pace, pause at clip changes. Total 2:40. All numbers are EMULATED.

---

## HOOK  [0:00-0:10, 10 s]

# One home, one connection. A download starts, and the call freezes.

---

## PROBLEM  [0:10-0:25, 15 s]

# Big queues add delay. Fixed rules cannot tell what matters. And Wi-Fi is often the bottleneck: 41 of 47 homes in one study.

---

## SOLUTION  [0:25-0:40, 15 s]

# LagLens watches every device, recognises activities without reading content, finds where the lag comes from, fixes it there, checks it helped, and undoes it if not.

---

## ARCHITECTURE  [0:40-0:50, 10 s]

# It runs on the home gateway: monitor, understand, locate, adapt, verify, explain, with a dashboard on top.

---

## S1  [0:50-1:15, 25 s]

# A download fills the line's queue. LagLens moves the call to the priority lane and shapes the download. Emulated lab, three runs: the call's added delay is 493 milliseconds with no control, and near zero with LagLens. A static shaper matches it. The cost is goodput: 85.8 against 95.5 megabits.

---

## S2  [1:15-1:30, 15 s]

# The line drops from 100 to 20 megabits. LagLens re-adjusts in 2.0 seconds. The others never settle. Emulated, three runs. Goodput cost: 30.7 against 45.8 for static.

---

## FEATURE MONTAGE  [1:30-2:00, 30 s]

# Six things it does. It explains a verdict in plain words. It boosts a call for a set time. It learns a correction, with its confidence. It rolls back a fix that does not help. It leaves no trace when reset. And it reports what the hardware can do, with advice for Wi-Fi.

---

## RESULTS  [2:00-2:20, 20 s]

# Classifier, emulated generator traffic, six folds: LightGBM macro-F1 0.871, rules 0.458. Without the remote port it falls to 0.595, so it leans on that feature. On S1, LagLens only matches a static shaper, and keeps 89.8 percent of goodput, under our 90 percent target.

---

## PRODUCTION AND LIMITS  [2:20-2:35, 15 s]

# Limits: no scale tests. We also tried a real-home run on a 40 Mbps Airtel line. The gateway worked, but the download load did not register, so it is inconclusive and our numbers stay emulated.

**OPTIONAL REPLACEMENT, INACTIVE UNTIL VERIFIED AND ALL TOKENS ARE RESOLVED:**

> Real home, `{{REAL_N}}` runs per arm: added delay p95 was `{{REAL_NONE_ADDED_P95_MED_MS}}` milliseconds with no control and `{{REAL_LAGLENS_ADDED_P95_MED_MS}}` with LagLens. Goodput was `{{REAL_NONE_GOODPUT_MED_MBPS}}` against `{{REAL_LAGLENS_GOODPUT_MED_MBPS}}` megabits.
>
> Label/date: `{{REAL_LABEL}}`, `{{REAL_DATE}}`. Sources: `{{REAL_REPORT_PATH}}`; `{{REAL_SUMMARY_PATH}}`. Activate only after both arms have nonzero WAN goodput, routing evidence is saved, and the gate in `FINAL_RESULTS_PLACEHOLDERS.md` passes. Until then, read the active paragraph above.

---

## END  [2:35-2:40, 5 s]

# Team Freaks, GITAM. Thank you.

