# ElevenLabs voice-over script for the PPT

Generate one audio block per section. Paste only the sentence below each timestamp into ElevenLabs. Use a steady, natural pace and a short pause between sentences. Total target: 2:40.

## 0:00-0:10

One home, one connection. A download starts, and the call freezes.

## 0:10-0:25

Big queues add delay. Fixed rules cannot tell what matters. And Wi-Fi is often the bottleneck: 41 of 47 homes in one study.

## 0:25-0:40

LagLens watches every device, recognises activities without reading content, finds where the lag comes from, fixes it there, checks it helped, and undoes it if not.

## 0:40-0:50

It runs on the home gateway: monitor, understand, locate, adapt, verify, explain, with a dashboard on top.

## 0:50-1:15

A download fills the line's queue. LagLens moves the call to the priority lane and shapes the download. Emulated lab, three runs: the call's added delay is 493 milliseconds with no control, and near zero with LagLens. A static shaper matches it. The cost is goodput: 85.8 against 95.5 megabits.

## 1:15-1:30

The line drops from 100 to 20 megabits. LagLens re-adjusts in 2.0 seconds. The others never settle. Emulated, three runs. Goodput cost: 30.7 against 45.8 for static.

## 1:30-2:00

Six things it does. It explains a verdict in plain words. It boosts a call for a set time. It learns a correction, with its confidence. It rolls back a fix that does not help. It leaves no trace when reset. And it reports what the hardware can do, with advice for Wi-Fi.

## 2:00-2:20

Classifier, emulated generator traffic, six folds: LightGBM macro-F1 0.871, rules 0.458. Without the remote port it falls to 0.595, so it leans on that feature. On S1, LagLens only matches a static shaper, and keeps 89.8 percent of goodput, under our 90 percent target.

## 2:20-2:35

Real home, two runs per arm. At the ninety-fifth percentile, added delay fell from 199 milliseconds with no control to 6 with LagLens. Goodput was 38.2 versus 34.3 megabits. No scale tests.

## 2:35-2:40

Team Freaks, GITAM. Thank you.

## Production note, not spoken

The final segment is **REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026)**. Earlier segments explicitly say EMULATED where they quote lab results. The earlier quick attempt with 0.0 Mbps goodput was a failed load capture and is superseded.
