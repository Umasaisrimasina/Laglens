#!/usr/bin/env python3
"""Build deck/LagLens_Round2.pptx from the Tata Elxsi template (stdlib only).

Deck tooling, not product code. Usage (from the repo root):
    python3 deck/tools/build_deck.py

Slide 1 reuses the template title slide. Slides 2-10 reuse the template content slide
(logo pictures plus the title placeholder) and add plain black/grey shapes. Speaker
notes are written as notesSlide parts with a minimal notesMaster.
Every number on a slide is copied from a committed REPORT/summary file (see NUMBERS).
"""
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / "deck" / "Teliport S4_Submission Template.pptx"
OUT = ROOT / "deck" / "LagLens_Round2.pptx"

EMU = 914400
INK, GREY, MID, LIGHT, WHITE = "1A1A1A", "595959", "A6A6A6", "E7E6E6", "FFFFFF"
ACCENT = "1F5F99"  # the one accent: muted blue
FONT = "Calibri"

NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')


def E(inches):
    return int(round(inches * EMU))


class Ids:
    def __init__(self, start=30):
        self.n = start

    def next(self):
        self.n += 1
        return self.n


def run(text, size, bold=False, color=INK, italic=False, hyperlink=None):
    hyperlink_x = '<a:hlinkClick r:id="%s"/>' % hyperlink if hyperlink else ""
    return ('<a:r><a:rPr lang="en-US" sz="%d" b="%d" i="%d" dirty="0"><a:solidFill><a:srgbClr val="%s"/></a:solidFill>'
            '<a:latin typeface="%s"/><a:cs typeface="%s"/>%s</a:rPr><a:t>%s</a:t></a:r>'
            % (int(size * 100), 1 if bold else 0, 1 if italic else 0, color, FONT, FONT,
               hyperlink_x, escape(text)))


def para(text, size=14, bold=False, color=INK, align="l", bullet=False, italic=False, after=4,
         hyperlink=None):
    """text may be a string or a list of (text, bold, color) runs."""
    runs = text if isinstance(text, list) else [(text, bold, color)]
    body = "".join(run(t, size, b, c, italic, hyperlink) for t, b, c in runs)
    if bullet:
        ppr = ('<a:pPr marL="228600" indent="-228600" algn="%s"><a:spcAft><a:spcPts val="%d"/></a:spcAft>'
               '<a:buFont typeface="Arial"/><a:buChar char="&#8226;"/></a:pPr>' % (align, after * 100))
    else:
        ppr = '<a:pPr marL="0" indent="0" algn="%s"><a:spcAft><a:spcPts val="%d"/></a:spcAft><a:buNone/></a:pPr>' % (align, after * 100)
    return "<a:p>%s%s</a:p>" % (ppr, body)


def shape(ids, x, y, w, h, paras="", fill=None, line=None, anchor="t", name="Shape", prst="rect",
          inset=0.08, lw=1.0):
    fill_x = '<a:solidFill><a:srgbClr val="%s"/></a:solidFill>' % fill if fill else "<a:noFill/>"
    line_x = ('<a:ln w="%d"><a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:ln>' % (int(lw * 12700), line)
              if line else "<a:ln><a:noFill/></a:ln>")
    i = ids.next()
    body = paras or '<a:p><a:endParaRPr lang="en-US"/></a:p>'
    return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s %d"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="%s"><a:avLst/></a:prstGeom>%s%s</p:spPr>'
            '<p:txBody><a:bodyPr wrap="square" lIns="%d" tIns="%d" rIns="%d" bIns="%d" anchor="%s" rtlCol="0"><a:noAutofit/></a:bodyPr>'
            '<a:lstStyle/>%s</p:txBody></p:sp>'
            % (i, name, i, E(x), E(y), E(w), E(h), prst, fill_x, line_x,
               E(inset), E(inset / 2), E(inset), E(inset / 2), anchor, body))


def text(ids, x, y, w, h, paras, **kw):
    return shape(ids, x, y, w, h, paras, name="Text", **kw)


def arrow(ids, x1, y1, x2, y2):
    i = ids.next()
    x, y = min(x1, x2), min(y1, y2)
    return ('<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="%d" name="Arrow %d"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
            '<a:ln w="19050"><a:solidFill><a:srgbClr val="%s"/></a:solidFill><a:tailEnd type="triangle"/></a:ln></p:spPr></p:cxnSp>'
            % (i, i, E(x), E(y), E(abs(x2 - x1)), E(abs(y2 - y1)), GREY))


def table(ids, x, y, colw, rowh, rows, size=11, header_fill=INK, bold_first_col=False, aligns=None):
    """a:tbl in a graphicFrame. rows[0] is the header."""
    grid = "".join('<a:gridCol w="%d"/>' % E(w) for w in colw)
    trs = []
    for ri, row in enumerate(rows):
        tcs = []
        for ci, cell in enumerate(row):
            hdr = ri == 0
            col = WHITE if hdr else INK
            fill = header_fill if hdr else (LIGHT if ri % 2 == 0 else WHITE)
            al = (aligns[ci] if aligns else "l")
            b = hdr or (bold_first_col and ci == 0)
            tcs.append(
                '<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>%s</a:txBody>'
                '<a:tcPr marL="%d" marR="%d" marT="%d" marB="%d" anchor="ctr">'
                '<a:lnL w="6350"><a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:lnL>'
                '<a:lnR w="6350"><a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:lnR>'
                '<a:lnT w="6350"><a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:lnT>'
                '<a:lnB w="6350"><a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:lnB>'
                '<a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:tcPr></a:tc>'
                % (para(cell, size, b, col, al, after=0), E(0.06), E(0.06), E(0.03), E(0.03),
                   MID, MID, MID, MID, fill))
        trs.append('<a:tr h="%d">%s</a:tr>' % (E(rowh), "".join(tcs)))
    i = ids.next()
    return ('<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="%d" name="Table %d"/><p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
            '<p:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></p:xfrm>'
            '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl><a:tblPr firstRow="1"/>'
            '<a:tblGrid>%s</a:tblGrid>%s</a:tbl></a:graphicData></a:graphic></p:graphicFrame>'
            % (i, i, E(x), E(y), E(sum(colw)), E(rowh * len(rows)), grid, "".join(trs)))


def title_ph(title):
    return ('<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title 1"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm></p:spPr>'
            '<p:txBody><a:bodyPr anchor="ctr"><a:noAutofit/></a:bodyPr><a:lstStyle/><a:p>%s</a:p></p:txBody></p:sp>'
            % (E(0.6), E(0.88), E(12.1), E(0.6), run(title, 28, True, INK)))


def chart_bars(ids, x, y, w, h, title, unit, series, maxv, note=None):
    """Horizontal bars drawn as shapes. series = [(label, value, shade, value_text)]."""
    out = [text(ids, x, y, w, 0.3, para(title, 12, True), inset=0.0)]
    out.append(text(ids, x, y + 0.3, w, 0.26, para("EMULATED, N=3 (" + unit + ")", 10, True, ACCENT), inset=0.0))
    lab_w, bar_x0 = 1.15, x + 1.2
    bar_w = w - 1.2 - 1.0
    rowh = (h - 0.65) / len(series)
    for k, (lab, val, shade, vt) in enumerate(series):
        yy = y + 0.65 + k * rowh
        out.append(text(ids, x, yy, lab_w, rowh * 0.7, para(lab, 11, False, INK), anchor="ctr", inset=0.0))
        bw = max(0.02, bar_w * val / maxv)
        out.append(shape(ids, bar_x0, yy + rowh * 0.08, bw, rowh * 0.55, fill=shade, name="Bar"))
        out.append(text(ids, bar_x0 + bw + 0.05, yy, 1.0, rowh * 0.7, para(vt, 11, True), anchor="ctr", inset=0.0))
    out.append(shape(ids, bar_x0, y + 0.65, 0.01, h - 0.65, fill=GREY, name="Axis"))
    if note:
        out.append(text(ids, x, y + h, w, 0.4, para(note, 10, False, GREY), inset=0.0))
    return "".join(out)


# --------------------------------------------------------------------------- slide content
REPO = "https://github.com/Umasaisrimasina/Laglens"

# REAL HOME and EMULATED results are shown separately. Slide 7 uses only the
# supplied REAL HOME aggregate values and keeps approximate per-run values in notes.

LABEL = "EMULATED (lab network namespaces in a VM, 100/20 Mbps, base RTT 10 ms)"


def slides_content():
    S = []  # list of (title or None, shapes_fn, notes)

    # ---- 2 Problem
    def s2(ids):
        o = []
        paras = "".join([
            para("A download, upload or backup fills the line's queue. A video call in the same home waits behind it and freezes.", 16, bullet=True, after=10),
            para("Big queues add delay. Fixed shaping rules cannot tell which flow matters now, and do not follow a line whose rate changes.", 16, bullet=True, after=10),
            para("The line is not always the culprit. Wi-Fi is often the bottleneck: 41 of 47 measured homes [1]. BLADE (NSDI 2026) also finds the home Wi-Fi access point to be the main delay point for real-time apps [2].", 16, bullet=True, after=10),
            para("A speed test does not say where the lag comes from.", 16, bullet=True, after=10),
        ])
        o.append(text(ids, 0.6, 1.8, 7.9, 4.6, paras))
        o.append(shape(ids, 9.0, 2.2, 3.7, 2.6, para("41 of 47", 44, True, INK, "ctr", after=2) +
                       para("homes had a Wi-Fi bottleneck", 15, False, INK, "ctr", after=2) +
                       para("Published study [1], not our measurement", 12, False, GREY, "ctr"),
                       fill=LIGHT, line=MID, anchor="ctr"))
        o.append(text(ids, 0.6, 6.45, 12.1, 0.7,
                      para("[1] Measuring the Prevalence of WiFi Bottlenecks in Home Access Networks, arXiv:2311.05499.   "
                           "[2] Guo et al., BLADE: Adaptive Wi-Fi Contention Control for Next-Generation Real-Time Communication, USENIX NSDI 2026, arXiv:2603.16119.", 10, False, GREY)))
        return "".join(o)
    S.append(("The problem: one connection, mixed traffic, no idea where the lag is", s2,
              "Voice: \"Big queues add delay. Fixed rules cannot tell what matters. And Wi-Fi is often the bottleneck: 41 of 47 homes in one study.\" "
              "(41 of 47 homes, arXiv:2311.05499, a published measurement, not our result.)"))

    # ---- 3 Solution
    def s3(ids):
        o = []
        steps = ["Monitor", "Understand", "Locate", "Decide", "Adapt", "Verify", "Explain"]
        subs = ["probes, flows", "class, no payload", "line, Wi-Fi, host", "policy, limits", "CAKE, marks", "keep or undo", "Lag Report"]
        bw, gap, x0, y0 = 1.5, 0.27, 0.6, 1.8
        for k, (s, sub) in enumerate(zip(steps, subs)):
            xx = x0 + k * (bw + gap)
            o.append(shape(ids, xx, y0, bw, 1.0, para(s, 15, True, WHITE, "ctr", after=2) + para(sub, 11, False, LIGHT, "ctr", after=0),
                           fill=INK, anchor="ctr", name="Step"))
            if k < len(steps) - 1:
                o.append(arrow(ids, xx + bw, y0 + 0.5, xx + bw + gap, y0 + 0.5))
        o.append(text(ids, 0.6, 2.85, 12.1, 0.4,
                      para("If the delay did not improve, Verify undoes the fix (rollback). Errors drop the daemon into safe mode.", 12, False, GREY, italic=True)))
        o.append(text(ids, 0.6, 3.35, 12.1, 0.4, para("What is new compared with open tools (CAKE + cake-autorate)", 16, True, ACCENT)))
        new = "".join([
            para([("Locate before acting. ", True, INK), ("Open QoS manages the line only and cannot see Wi-Fi.", False, INK)], 14, bullet=True, after=6),
            para([("Cross-layer actions ", True, INK), ("(line, Wi-Fi airtime, path) from one decision. Airtime control needs supported hardware (PARTIAL otherwise).", False, INK)], 14, bullet=True, after=6),
            para([("Verify or roll back, ", True, INK), ("judged by the activity's own delay.", False, INK)], 14, bullet=True, after=6),
            para([("Plain-English Lag Report ", True, INK), ("for every decision.", False, INK)], 14, bullet=True, after=6),
            para([("Works on every gateway ", True, INK), ("through capability levels, with an operator path (RDK-B, prplOS, USP).", False, INK)], 14, bullet=True, after=6),
        ])
        o.append(text(ids, 0.6, 3.8, 12.1, 3.0, new))
        return "".join(o)
    S.append(("The solution: a loop that finds where lag comes from and fixes it there", s3,
              "Voice: \"LagLens watches every device, recognises activities without reading content, finds where the lag comes from, fixes it there, checks it helped, and undoes it if not.\""))

    # ---- 4 Architecture
    def s4(ids):
        o = []
        layers = [
            ("Device", "Clients: call, game, video, download. Lab: namespaces on one machine."),
            ("Edge (gateway)", "Sense: collector, parsers\nBrain: classifier, estimator, locator\nDecide: policy\nAct: enforcer, probe\nVerify: keep or roll back"),
            ("Network", "Line (WAN) with CAKE + IFB, nft marks. Wi-Fi station data via iw where available."),
            ("Data", "Decision log (JSON lines)\nFlows CSV for training\nResult folders with REPORT files"),
            ("Analytics", "Line-rate estimator\nLightGBM vs rules classifier\nBottleneck locator\nLag Report"),
            ("UI", "Dashboard (latency, jitter, loss, throughput, queue, fairness)\nIntent API: boost, correct, cancel"),
        ]
        bw, bh, gx, gy = 3.9, 2.15, 0.2, 0.2
        for k, (name, body) in enumerate(layers):
            col, row = k % 3, k // 3
            xx, yy = 0.6 + col * (bw + gx), 1.75 + row * (bh + gy)
            fill = INK if name == "Edge (gateway)" else LIGHT
            tc = WHITE if name == "Edge (gateway)" else INK
            paras = para(name, 16, True, tc, after=4) + "".join(para(l, 12, False, tc, after=2) for l in body.split("\n"))
            o.append(shape(ids, xx, yy, bw, bh, paras, fill=fill, line=MID, name="Layer", inset=0.12))
        o.append(text(ids, 0.6, 6.4, 12.1, 0.8,
                      para("Runs on the home gateway. Prototype gateway: Linux namespaces on a Mac-hosted VM (EMULATED). "
                           "Module names: laglens/sense, brain, act, ui, core.", 12, False, GREY)))
        return "".join(o)
    S.append(("Architecture: device, edge, network, data, analytics, UI", s4,
              "Voice: \"It runs on the home gateway: monitor, understand, locate, adapt, verify, explain, with a dashboard on top.\""))

    # ---- 5 Modules, safety, levels, what works
    def s5(ids):
        o = []
        mods = [["Module", "Does", "If it fails"],
                ["Collector", "conntrack, tc, iw, ping/irtt samples", "no sample, no action"],
                ["Classifier", "5 classes from flow stats, no payload", "rules fallback, abstain"],
                ["Estimator", "follows the line rate", "static rate"],
                ["Locator", "line, Wi-Fi station, host, ISP path", "NONE verdict"],
                ["Enforcer", "CAKE + IFB + nft marks, boost", "safe mode, reset"],
                ["Verify", "keep only if delay improved", "roll back"]]
        o.append(table(ids, 0.6, 1.75, [1.2, 3.0, 2.2], 0.34, mods, size=11, bold_first_col=True))
        o.append(text(ids, 0.6, 4.25, 6.2, 0.3, para("Safety", 14, True, ACCENT)))
        o.append(text(ids, 0.6, 4.55, 6.2, 1.4, "".join([
            para("Rollback when a fix does not help (backs off after 3).", 12, bullet=True, after=2),
            para("Safe mode on SIGINT/SIGTERM, 3 errors in 30 s, or --safe-mode.", 12, bullet=True, after=2),
            para("--reset removes only what LagLens created.", 12, bullet=True, after=2),
            para("Boost has a TTL, max 2 at once.", 12, bullet=True, after=2)])))
        o.append(text(ids, 0.6, 6.0, 6.2, 1.2, "".join([
            para("Capability levels (probe, --level override)", 12, True, after=2),
            para("FULL, PARTIAL, ADDON, DIAGNOSE. Wi-Fi airtime control: PARTIAL here (locate and advise).", 12, after=0)])))
        wk = [["What works", "Status"],
              ["Monitor (conntrack, tc, iw, probes)", "built, demo-able"],
              ["Classifier, confidence, abstain", "built; measured offline"],
              ["User correction of a class", "built, live only"],
              ["Locator verdicts", "bench N=1; 1 of 3 missed"],
              ["Estimator (follows line)", "measured, S2"],
              ["Enforcer (CAKE, IFB, nft)", "measured, S1/S2"],
              ["Enforcer on IPv6", "S1v6 lab run, N=1"],
              ["Verify and rollback, safe mode", "built, demo-able"],
              ["--reset", "built, demo-able"],
              ["Capability levels", "built, demo-able"],
              ["Wi-Fi airtime control", "not available here"],
              ["Dashboard, boost, Lag Report", "built, demo-able"],
              ["Decision log, deploy scripts", "built; not run in a home"],
              ["Lab runner and matrix", "measured"],
              ["CPU of the daemon (EMULATED, N=3)", "S1 0.25 %, S2 0.17 %"]]
        o.append(table(ids, 7.1, 1.75, [2.85, 2.75], 0.31, wk, size=10, aligns=["l", "l"]))
        o.append(text(ids, 7.1, 6.85, 5.6, 0.4, para("Source: FEATURES.md. Built = unit-tested code, not a measured result.", 10, False, GREY), inset=0.0))
        return "".join(o)
    S.append(("Modules, safety, capability levels, and what works", s5,
              "Modules and safety summary. Capability levels let LagLens run on any gateway and say plainly what it can do there. "
              "Table is from FEATURES.md: built means unit-tested code, measured means a committed REPORT file has the number (EMULATED)."))

    # ---- 6 AI vs deterministic
    def s6(ids):
        o = []
        o.append(text(ids, 0.6, 1.7, 7.0, 0.3, para("Classifier: rules vs LightGBM", 15, True, ACCENT), inset=0.0))
        o.append(text(ids, 0.6, 2.0, 7.0, 0.3, para("EMULATED generator traffic, 30 sessions, 6 folds (macro-F1 mean)", 11, False, GREY), inset=0.0))
        t = [["Variant", "Macro-F1", "Abstain rate"],
             ["Rules (baseline)", "0.458", "0.951"],
             ["LightGBM, all features", "0.871", "0.056"],
             ["LightGBM, remote_port dropped", "0.595", "0.928"]]
        o.append(table(ids, 0.6, 2.4, [3.4, 1.5, 1.8], 0.4, t, size=13, aligns=["l", "ctr", "ctr"]))
        o.append(text(ids, 0.6, 4.15, 7.0, 2.6, "".join([
            para("Caveat: LightGBM leans on the remote port. Without it, the lead over rules shrinks and it abstains on 92.8 % of flows.", 13, bullet=True, after=6),
            para("The rules baseline reads the port too and was not dropped in that test.", 13, bullet=True, after=6),
            para("Generator traffic, not real-device traffic. Trained on this generator; real devices are untested.", 13, bullet=True, after=6),
            para("Locator: rules only, no model. Fault bench N=1: HOME_UPLOADER missed (slide 8).", 13, bullet=True, after=6)])))
        o.append(text(ids, 8.0, 1.7, 4.8, 0.3, para("Estimator vs static and none", 15, True, ACCENT), inset=0.0))
        o.append(text(ids, 8.0, 2.0, 4.8, 0.3, para("S2, line drops 100 to 20 Mbps. EMULATED, N=3", 11, False, GREY), inset=0.0))
        t2 = [["Arm", "Settled after drop"],
              ["none", "never (3 of 3)"],
              ["static CAKE", "never (3 of 3)"],
              ["LagLens", "2.0 s (2.0 to 2.0)"]]
        o.append(table(ids, 8.0, 2.4, [1.9, 2.8], 0.4, t2, size=13))
        o.append(text(ids, 8.0, 4.15, 4.8, 2.6, "".join([
            para("Estimator error 2.0 % (1.9 to 2.0), EMULATED, N=3.", 13, bullet=True, after=6),
            para("Added delay p95 after the drop: 0.1 ms with LagLens, 498.9 ms none, 499.8 ms static.", 13, bullet=True, after=6),
            para("The autorate arm (cake-autorate) was not run, so no comparison is made.", 13, bullet=True, after=6)])))
        return "".join(o)
    S.append(("AI vs a deterministic baseline", s6,
              "Voice: \"Classifier, emulated generator traffic, six folds: LightGBM macro-F1 0.871, rules 0.458. Without the remote port it falls to 0.595, so it leans on that feature.\" "
              "Sources: results/ml/report.md (6 folds, 30 sessions) and results_s2ts/20261212/REPORT.md (N=3)."))

    # ---- 7 Prototype + testbed
    def s7(ids):
        o = []
        o.append(text(ids, 0.6, 1.7, 12.1, 0.3, para("Lab topology: Linux network namespaces on one machine, inside a VM (EMULATED)", 15, True, ACCENT), inset=0.0))
        boxes = [("cli", "client\ncall probe + bulk download"), ("rtr", "router under test\nnone / static CAKE / LagLens"),
                 ("isp", "ISP line\n100/20 Mbps, oversized buffer\nbase RTT 10 ms"), ("srv", "server\nprobe + iperf3")]
        bw, gap = 2.6, 0.57
        for k, (n, d) in enumerate(boxes):
            xx = 0.6 + k * (bw + gap)
            fill = INK if n == "rtr" else LIGHT
            tc = WHITE if n == "rtr" else INK
            lines = d.split("\n")
            p = para(n, 14, True, tc, "ctr", after=2) + "".join(para(l, 10, False, tc, "ctr", after=0) for l in lines)
            o.append(shape(ids, xx, 2.05, bw, 1.1, p, fill=fill, line=MID, anchor="ctr", name="Node"))
            if k < 3:
                o.append(arrow(ids, xx + bw, 2.6, xx + bw + gap, 2.6))
        o.append(text(ids, 0.6, 3.25, 6.0, 0.3, para("Scenarios and arms", 13, True, ACCENT), inset=0.0))
        o.append(text(ids, 0.6, 3.52, 6.0, 1.15, "".join([
            para("Measured: S1 and S2, N=3. Also S3, F and S1v6 on slide 8.", 10.5, bullet=True, after=1),
            para("Arms: none, static CAKE, LagLens. S1 to S3 N=3; F N=1; S1v6 N=1.", 10.5, bullet=True, after=1),
            para("Defined, not measured: S4, S5. Autorate arm not run.", 10.5, bullet=True, after=0)])))
        o.append(text(ids, 6.9, 3.25, 5.8, 0.3, para("How a run is scored", 13, True, ACCENT), inset=0.0))
        o.append(text(ids, 6.9, 3.52, 5.8, 1.15, "".join([
            para("Probe RTT is sampled idle first, then under load.", 10.5, bullet=True, after=1),
            para("Added latency = loaded p95 minus the same run's idle median.", 10.5, bullet=True, after=1),
            para("VM timing noise applies to every latency number.", 10.5, bullet=True, after=0)])))
        real_label = ("REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, "
                      "Airtel 40 Mbps fixed line, N=2, 13 Dec 2026)")
        o.append(shape(ids, 0.6, 4.78, 12.1, 0.43, para(real_label, 10.5, True, ACCENT, "ctr", after=0),
                       fill=LIGHT, line=ACCENT, anchor="ctr", name="Real Home Label", inset=0.05))
        real = [["Metric", "None", "LagLens"],
                ["Idle median", "20.8 ms", "20.8 ms"],
                ["Load p50", "100-250 ms", "21-27 ms"],
                ["Load p95", "220 ms", "27 ms"],
                ["Load p99", "300 ms", "35 ms"],
                ["Added p95", "199 ms", "6 ms"],
                ["Loss", "0.0-0.5%", "0.0-0.2%"],
                ["Goodput", "38.2 Mbps", "34.3 Mbps"]]
        o.append(table(ids, 0.6, 5.28, [3.0, 4.55, 4.55], 0.235, real, size=10.5,
                       bold_first_col=True, aligns=["l", "ctr", "ctr"]))
        return "".join(o)
    S.append(("Prototype and testbed", s7,
              "Voice (REAL HOME): \"Real home, two runs per arm. At the ninety-fifth percentile, added delay fell from 199 milliseconds with no control to 6 with LagLens. Goodput was 38.2 versus 34.3 megabits. No scale tests.\" "
              "REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026). "
              "Aggregate none / LagLens: idle median 20.8 / 20.8 ms; load p50 100-250 / 21-27 ms; load p95 220 / 27 ms; load p99 300 / 35 ms; added p95 199 / 6 ms; loss 0.0-0.5% / 0.0-0.2%; goodput 38.2 / 34.3 Mbps. "
              "Approximate per-run added p95 and goodput: none run 1 about 180 ms and 38.0 Mbps; none run 2 about 220 ms and 38.4 Mbps; LagLens run 1 about 5 ms and 34.1 Mbps; LagLens run 2 about 7 ms and 34.5 Mbps. "
              "The EMULATED topology and metrics above are separate from this REAL HOME result."))

    # ---- 8 Results
    def s8(ids):
        o = []
        o.append(chart_bars(ids, 0.6, 1.6, 4.0, 1.85, "S1: added latency p95", "ms",
                            [("none", 493.0, GREY, "493.0"), ("static", 0.4, MID, "about 0"), ("LagLens", 0.4, INK, "about 0")], 500))
        o.append(chart_bars(ids, 4.8, 1.6, 3.9, 1.85, "S1: goodput", "Mbps",
                            [("none", 95.5, GREY, "95.5"), ("static", 85.8, MID, "85.8"), ("LagLens", 85.8, INK, "85.8")], 100))
        o.append(chart_bars(ids, 8.9, 1.6, 3.9, 1.85, "S2: goodput after drop", "Mbps",
                            [("none", 49.6, GREY, "49.6"), ("static", 45.8, MID, "45.8"), ("LagLens", 30.7, INK, "30.7")], 55))
        o.append(text(ids, 0.6, 3.5, 12.1, 0.4,
                      para("S1 and S2: EMULATED, N=3. S1 'about 0 ms' is a raw -1.0 ms (negative = measurement artifact, cause UNVERIFIED). "
                           "S2 settle time: LagLens 2.0 s, none and static never (3 of 3); added p95 after drop 0.1 / 498.9 / 499.8 ms (LagLens / none / static). "
                           "Daemon CPU, mean of one core: S1 0.25 %, S2 0.17 %.", 9, False, GREY), inset=0.0))
        o.append(text(ids, 0.6, 3.95, 12.1, 1.2, "".join([
            para("S3, 3 TVs + game (EMULATED, N=3): game added p95 none 11.7, static 1.0, LagLens 0.6 ms. Each TV 33.5 Mbps in every arm, Jain 1.000. Light-load fairness check.", 10.5, bullet=True, after=2),
            para("F, locator fault bench (EMULATED, N=1, LagLens arm): LINE_DOWN P/R/F1 1.00, 0.1 s to verdict. ISP_PATH 1.00, 0.2 s. HOME_UPLOADER missed (recall 0.00). Per-kind detections, not an accuracy claim.", 10.5, bullet=True, after=2),
            para("S1v6, S1 over IPv6 (EMULATED, N=1 per arm): added p95 none 493.5 ms, static and LagLens about 0 ms. Goodput 94.2 / 84.6 / 84.7 Mbps. IPv6 enforcement works in the lab.", 10.5, bullet=True, after=0)])))
        o.append(shape(ids, 0.6, 5.2, 12.1, 2.0,
                       para("Results that do not favour us (EMULATED)", 12, True, INK, after=2) +
                       para("S1 (N=3): LagLens equals static CAKE (same latency, same goodput). Goodput 89.8% of none (85.8 / 95.5; report rounds to 90%), below the 90% target.", 10, bullet=True, after=1) +
                       para("S2 (N=3): the latency gain cost goodput: 30.7 Mbps against 45.8 Mbps for static CAKE.", 10, bullet=True, after=1) +
                       para("S3 (N=3): LagLens and static ranges overlap (0.5 to 1.6 vs 0.9 to 1.8 ms); none shows only 11.7 ms, so no win over static is claimed.", 10, bullet=True, after=1) +
                       para("F (N=1): the locator missed HOME_UPLOADER (recall 0.00). WIFI_STATION cannot be injected in netns, so it is not measured.", 10, bullet=True, after=1) +
                       para("S1v6 (N=1): goodput 89.9% of none (84.7 / 94.2), below the 90% target. N=1 says nothing about LagLens against static.", 10, bullet=True, after=1) +
                       para("All results on this slide are emulated lab runs. The separate REAL HOME result is on slide 7. S4 and S5 are not measured.", 10, bullet=True, after=0),
                       fill=LIGHT, line=INK, lw=1.5, inset=0.1))
        return "".join(o)
    S.append(("Results: S1, S2, S3, F, S1v6, emulated", s8,
              "Voice (S1): \"Emulated lab, three runs: the call's added delay is 493 milliseconds with no control, and near zero with LagLens. A static shaper matches it. The cost is goodput: 85.8 against 95.5 megabits.\" "
              "Voice (S2): \"The line drops from 100 to 20 megabits. LagLens re-adjusts in 2.0 seconds. The others never settle. Goodput cost: 30.7 against 45.8 for static.\" "
              "Voice (results): \"On S1, LagLens only matches a static shaper.\" "
              "Raw S1 added latency p95 is -1.0 ms for laglens and static (idle-median subtraction; cause of the negative sign UNVERIFIED). "
              "Voice (new runs): \"Three more emulated runs. S3 with three TVs and a game: fair, but the load barely queues, so no win over static. The locator bench found a line drop and an ISP path fault but missed the home uploader, with one run. IPv6 enforcement works in the lab, one run.\" "
              "Sources: results_n3/20261212/REPORT.md (S1, N=3), results_s2ts/20261212/REPORT.md and results_s2ts/20261212/emulated/S2/<arm>/run*/summary.json (S2, N=3), results_s3/20261212/REPORT.md (S3, N=3), results_f/20261212/REPORT.md (F, N=1), results_s1v6/20261212/REPORT.md (S1v6, N=1). The S2 section of results_n3 is superseded and not used."))

    # ---- 9 Dashboard, intent, Lag Report
    def s9(ids):
        o = []
        o.append(text(ids, 0.6, 1.7, 5.9, 0.3, para("Dashboard", 15, True, ACCENT), inset=0.0))
        o.append(text(ids, 0.6, 2.05, 5.9, 2.3, "".join([
            para("Latency, jitter, loss, throughput, queue, fairness, devices, actions.", 13, bullet=True, after=5),
            para("Capability level badge; verdict banner with confidence.", 13, bullet=True, after=5),
            para("Read-only replay of a decision log, or live from the daemon.", 13, bullet=True, after=5)])))
        o.append(text(ids, 0.6, 4.2, 5.9, 0.3, para("Intent", 15, True, ACCENT), inset=0.0))
        o.append(text(ids, 0.6, 4.55, 5.9, 2.4, "".join([
            para("Boost a call for a set time (up to 2 at once). It expires by itself.", 13, bullet=True, after=5),
            para("Correct a traffic class; the confidence is shown.", 13, bullet=True, after=5),
            para("Boost and correction work on the live dashboard only; replay is read-only.", 13, bullet=True, after=5)])))
        o.append(text(ids, 6.9, 1.7, 5.8, 0.3, para("Lag Report", 15, True, ACCENT), inset=0.0))
        o.append(shape(ids, 6.9, 2.05, 5.8, 2.0,
                       para("Example wording (not a measurement):", 11, True, GREY, after=4) +
                       para("The laptop was uploading and added about 180 ms to your call. LagLens moved it to the bulk lane. The call's delay is now about 22 ms, fix kept.", 13, False, INK, italic=True, after=0),
                       fill=LIGHT, line=MID, inset=0.15))
        o.append(text(ids, 6.9, 4.25, 5.8, 2.7, "".join([
            para("One plain sentence per verdict, action and outcome.", 13, bullet=True, after=5),
            para("Wi-Fi verdicts add advice, for example moving a device to 5 GHz.", 13, bullet=True, after=5),
            para("No screenshot is included in this deck; the clips for it are recorded.", 13, bullet=True, after=5),
            para("Names on screen are synthetic.", 13, bullet=True, after=5)])))
        return "".join(o)
    S.append(("Dashboard, intent and Lag Report", s9,
              "Voice (montage): \"Six things it does. It explains a verdict in plain words. It boosts a call for a set time. It learns a correction, with its confidence. "
              "It rolls back a fix that does not help. It leaves no trace when reset. And it reports what the hardware can do, with advice for Wi-Fi.\" "
              "The Lag Report text on this slide is example wording, not a measured result. There is no recorded footage of the Boost button on the real-home setup; boost appears only in the replayed decision log (fixtures/sample_decisions.jsonl, intent event labelled SYNTHETIC EXAMPLE)."))

    # ---- 10 Production path
    def s10(ids):
        o = []
        o.append(text(ids, 0.6, 1.7, 5.9, 0.3, para("Production path", 15, True, ACCENT), inset=0.0))
        flow = [("ISP", "operator back end"), ("TR-369 / USP", "push and configure"), ("Gateway", "RDK-B or prplOS, LagLens in an LCM container")]
        for k, (n, d) in enumerate(flow):
            yy = 2.1 + k * 1.05
            o.append(shape(ids, 0.6, yy, 5.9, 0.75, para(n, 14, True, WHITE if k == 1 else INK, "ctr", after=0) + para(d, 11, False, LIGHT if k == 1 else GREY, "ctr", after=0),
                           fill=INK if k == 1 else LIGHT, line=MID, anchor="ctr", name="Flow"))
            if k < 2:
                o.append(arrow(ids, 3.55, yy + 0.75, 3.55, yy + 1.05))
        o.append(text(ids, 0.6, 5.3, 5.9, 1.2, "".join([
            para("TR-181 vendor extension for settings. Production needs vendor Wi-Fi HAL integration and an operator rollout.", 12, bullet=True, after=4),
            para("Complements experience-measurement tools: they measure, LagLens fixes on the gateway.", 12, bullet=True, after=0)])))
        o.append(text(ids, 6.9, 1.7, 5.8, 0.3, para("Limitations", 15, True, ACCENT), inset=0.0))
        o.append(text(ids, 6.9, 2.05, 5.8, 3.6, "".join([
            para("REAL HOME result is N=2 per arm. No scale or certification testing.", 13, bullet=True, after=4),
            para("Wi-Fi airtime control is PARTIAL: it needs supported hardware and driver, and is downlink only.", 13, bullet=True, after=4),
            para("S4, S5 not measured; F and S1v6 are N=1. Autorate arm not run. Simultaneous up and down upload estimator untested.", 13, bullet=True, after=4),
            para("Problems inside the ISP network can only be reported.", 13, bullet=True, after=4),
            para("No scale or certification testing.", 13, bullet=True, after=4)])))
        o.append(shape(ids, 6.9, 5.75, 5.8, 1.2,
                       para("Code, setup and results", 12, True, INK, after=3) +
                       para(REPO, 13, True, ACCENT, after=0, hyperlink="rId10"),
                       fill=LIGHT, line=MID, anchor="ctr", inset=0.12))
        return "".join(o)
    S.append(("Production path, limitations, repository", s10, 
              "Voice: \"In production an ISP would push it to gateways over TR-369. Limits: the real-home result has two runs per arm, Wi-Fi control needs driver support, and there are no scale tests.\" "
              "Closing: \"Team Freaks, GITAM. Thank you.\""))
    return S


NOTE_S1 = ("Voice (hook): \"One home, one connection. A download starts, and the call freezes.\" "
           "REAL HOME results are on slide 7 and remain separate from the EMULATED lab results. Closing: \"Team Freaks, GITAM. Thank you.\" Claim: LagLens finds where lag comes from and fixes it at the source.")


# --------------------------------------------------------------------------- package
def slide_xml_content(title, body):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<p:sld %s><p:cSld><p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            '%s%s</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>' % (NS, title_ph(title), body))


def banner_pics(src):
    """Return the two <p:pic> elements of template slide 2 (banner and logo)."""
    return "".join(re.findall(r"<p:pic>.*?</p:pic>", src, flags=re.S))


def slide1_xml(src):
    ids = Ids(40)
    s = src.replace("Case Study No.  ", "Case Study 3").replace("Team Details", "LagLens")
    s = re.sub(r'<p:sp><p:nvSpPr><p:cNvPr id="19" name="Subtitle 2">.*?</p:sp>', "", s, flags=re.S)
    claim = text(ids, 1.4, 4.05, 10.5, 0.5, para("LagLens finds where lag comes from and fixes it at the source.", 20, True, INK, "ctr"))
    team = text(ids, 1.0, 4.65, 11.3, 1.6, "".join([
        para("Team Freaks, Case Study 3", 14, True, ACCENT, "ctr", after=4),
        para("Uma Sai Sri Masina (Team Lead), 2023000511, B.Tech CSE (Cyber Security), 4th year", 14, False, INK, "ctr", after=3),
        para("Movva Chenna Kesav, 2023000452, B.Tech CSE (AI & ML), 4th year", 14, False, INK, "ctr", after=3),
        para("GITAM, Visakhapatnam", 14, False, INK, "ctr", after=0)]))
    return s.replace("</p:spTree>", claim + team + "</p:spTree>")


def notes_xml(txt):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<p:notes %s><p:cSld><p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide Image Placeholder 1"/><p:cNvSpPr><a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/></p:cNvSpPr><p:nvPr><p:ph type="sldImg"/></p:nvPr></p:nvSpPr><p:spPr/></p:sp>'
            '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder 2"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr/>'
            '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" dirty="0"/><a:t>%s</a:t></a:r></a:p></p:txBody></p:sp>'
            '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>' % (NS, escape(txt)))


NOTES_MASTER = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<p:notesMaster %s><p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg><p:spTree>'
                '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
                '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
                '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide Image Placeholder 1"/><p:cNvSpPr><a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/></p:cNvSpPr><p:nvPr><p:ph type="sldImg" idx="2"/></p:nvPr></p:nvSpPr>'
                '<p:spPr><a:xfrm><a:off x="685800" y="1143000"/><a:ext cx="5486400" cy="3086100"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln w="12700"><a:solidFill><a:prstClr val="black"/></a:solidFill></a:ln></p:spPr></p:sp>'
                '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder 2"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="body" sz="quarter" idx="3"/></p:nvPr></p:nvSpPr>'
                '<p:spPr><a:xfrm><a:off x="685800" y="4400550"/><a:ext cx="5486400" cy="3600450"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
                '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:pPr lvl="0"/><a:r><a:rPr lang="en-US"/><a:t>Notes</a:t></a:r></a:p></p:txBody></p:sp>'
                '</p:spTree></p:cSld>'
                '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
                '<p:notesStyle><a:lvl1pPr marL="0" algn="l" defTabSz="914400" rtl="0" eaLnBrk="1" latinLnBrk="0" hangingPunct="1"><a:defRPr sz="1200" kern="1200"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill><a:latin typeface="+mn-lt"/><a:ea typeface="+mn-ea"/><a:cs typeface="+mn-cs"/></a:defRPr></a:lvl1pPr></p:notesStyle>'
                '</p:notesMaster>' % NS)

REL_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
RT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"


def rel(i, typ, target):
    return '<Relationship Id="%s" Type="%s%s" Target="%s"/>' % (i, RT, typ, target)


def external_rel(i, typ, target):
    return ('<Relationship Id="%s" Type="%s%s" Target="%s" TargetMode="External"/>'
            % (i, RT, typ, escape(target)))


def build():
    zin = zipfile.ZipFile(TEMPLATE)
    parts = {n: zin.read(n) for n in zin.namelist()}
    s1_src = parts["ppt/slides/slide1.xml"].decode("utf8")
    s2_src = parts["ppt/slides/slide2.xml"].decode("utf8")
    pics = banner_pics(s2_src)
    theme = parts["ppt/theme/theme1.xml"]

    content = slides_content()
    slides = [(slide1_xml(s1_src), NOTE_S1)]
    for title, fn, notes in content:
        ids = Ids(30)
        body = fn(ids)
        xml = slide_xml_content(title, pics + body)  # pics keep ids 5 and 7 from the template
        slides.append((xml, notes))
    assert len(slides) == 10, len(slides)

    out = {}
    skip = {"ppt/slides/slide1.xml", "ppt/slides/slide2.xml", "ppt/slides/_rels/slide1.xml.rels",
            "ppt/slides/_rels/slide2.xml.rels", "docProps/thumbnail.jpeg"}
    for n, d in parts.items():
        if n not in skip:
            out[n] = d
    s1_rels = parts["ppt/slides/_rels/slide1.xml.rels"].decode("utf8")
    s2_rels = parts["ppt/slides/_rels/slide2.xml.rels"].decode("utf8")

    for k, (xml, notes) in enumerate(slides, 1):
        out["ppt/slides/slide%d.xml" % k] = xml.encode("utf8")
        base = s1_rels if k == 1 else s2_rels
        base = base.replace("</Relationships>", rel("rId9", "notesSlide", "../notesSlides/notesSlide%d.xml" % k) + "</Relationships>")
        if k == 10:
            base = base.replace("</Relationships>", external_rel("rId10", "hyperlink", REPO) + "</Relationships>")
        out["ppt/slides/_rels/slide%d.xml.rels" % k] = base.encode("utf8")
        out["ppt/notesSlides/notesSlide%d.xml" % k] = notes_xml(notes).encode("utf8")
        out["ppt/notesSlides/_rels/notesSlide%d.xml.rels" % k] = (
            REL_HEAD + rel("rId1", "notesMaster", "../notesMasters/notesMaster1.xml") +
            rel("rId2", "slide", "../slides/slide%d.xml" % k) + "</Relationships>").encode("utf8")
    out["ppt/notesMasters/notesMaster1.xml"] = NOTES_MASTER.encode("utf8")
    out["ppt/notesMasters/_rels/notesMaster1.xml.rels"] = (REL_HEAD + rel("rId1", "theme", "../theme/theme3.xml") + "</Relationships>").encode("utf8")
    out["ppt/theme/theme3.xml"] = theme

    # presentation.xml and rels
    pres = parts["ppt/presentation.xml"].decode("utf8")
    sld_ids = "".join('<p:sldId id="%d" r:id="rId%d"/>' % (260 + k, 100 + k) for k in range(10))
    pres = re.sub(r"<p:sldIdLst>.*?</p:sldIdLst>", "<p:notesMasterIdLst><p:notesMasterId r:id=\"rId99\"/></p:notesMasterIdLst><p:sldIdLst>%s</p:sldIdLst>" % sld_ids, pres, flags=re.S)
    out["ppt/presentation.xml"] = pres.encode("utf8")
    prels = parts["ppt/_rels/presentation.xml.rels"].decode("utf8")
    prels = re.sub(r'<Relationship Id="rId[34]"[^>]*/>', "", prels)
    add = rel("rId99", "notesMaster", "notesMasters/notesMaster1.xml") + "".join(
        rel("rId%d" % (100 + k), "slide", "slides/slide%d.xml" % (k + 1)) for k in range(10))
    out["ppt/_rels/presentation.xml.rels"] = prels.replace("</Relationships>", add + "</Relationships>").encode("utf8")

    # content types
    ct = parts["[Content_Types].xml"].decode("utf8")
    ct = re.sub(r'<Override PartName="/ppt/slides/slide\d+\.xml"[^>]*/>', "", ct)
    ov = "".join('<Override PartName="/ppt/slides/slide%d.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' % k for k in range(1, 11))
    ov += "".join('<Override PartName="/ppt/notesSlides/notesSlide%d.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>' % k for k in range(1, 11))
    ov += '<Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml"/>'
    ov += '<Override PartName="/ppt/theme/theme3.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
    out["[Content_Types].xml"] = ct.replace("</Types>", ov + "</Types>").encode("utf8")

    # drop the thumbnail relationship (the old thumbnail shows the template, not this deck)
    root_rels = parts["_rels/.rels"].decode("utf8")
    root_rels = re.sub(r'<Relationship [^>]*thumbnail[^>]*/>', "", root_rels)
    out["_rels/.rels"] = root_rels.encode("utf8")
    app = parts["docProps/app.xml"].decode("utf8")
    out["docProps/app.xml"] = re.sub(r"<TitlesOfParts>.*?</TitlesOfParts>|<HeadingPairs>.*?</HeadingPairs>", "", app, flags=re.S).encode("utf8")
    core = parts["docProps/core.xml"].decode("utf8")
    out["docProps/core.xml"] = core.encode("utf8")

    for n, d in out.items():
        if n.endswith(".xml") or n.endswith(".rels"):
            ET.fromstring(d)  # every XML part must parse
    OUT.parent.mkdir(parents=True, exist_ok=True)
    order = ["[Content_Types].xml"] + [n for n in out if n != "[Content_Types].xml"]
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for n in order:
            z.writestr(n, out[n])
    print("wrote", OUT, len(slides), "slides")


if __name__ == "__main__":
    sys.exit(build())
