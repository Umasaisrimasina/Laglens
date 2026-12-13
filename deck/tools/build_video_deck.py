#!/usr/bin/env python3
"""Build deck/LagLens_Video.pptx, the slide deck behind the 2:40 video (stdlib only).

Deck tooling, not product code. Usage (from the repo root):
    python3 deck/tools/build_video_deck.py [--clips DIR] [--out FILE]

One slide per narration segment of video/NARRATION.md, the montage as six slides:
hook, problem, solution, architecture, S1, S2, M1..M6, results, production + limits, end.
Clip slides embed the file from video/clips/ full-screen when it exists. When it is
missing they become a placeholder that names the file to insert. Copy the clips into
video/clips/ and rerun this script to embed them.

Size note: with embedded clips the .pptx is large. Keep that version uncommitted
(video/clips/, *.mp4 and *.mov are git-ignored; the pptx is not, so do not `git add` it
once clips are embedded). The placeholder-only build is tiny.
Every number comes from a committed REPORT/summary file (see build_deck.py).
"""
import argparse
import re
import struct
import sys
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_deck as bd  # noqa: E402  (reuse helpers and the Round 2 slide content)
from build_deck import (Ids, para, shape, text, table, chart_bars, notes_xml, NOTES_MASTER,  # noqa: E402
                        REL_HEAD, RT, rel, slide_xml_content, slide1_xml, banner_pics, NS, E,
                        INK, GREY, MID, LIGHT, WHITE, ACCENT)

ROOT = bd.ROOT
OUT = ROOT / "deck" / "LagLens_Video.pptx"
CLIPS = ROOT / "video" / "clips"
SW, SH = 13.333, 7.5
MEDIA_REL = "http://schemas.microsoft.com/office/2007/relationships/media"
LABEL = "EMULATED lab"


# --------------------------------------------------------------------------- clip slides
def poster_png():
    """A 16x9 solid dark grey PNG, the poster frame shown before the video plays."""
    w, h = 16, 9
    raw = b"".join(b"\x00" + b"\x22\x22\x22" * w for _ in range(h))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def overlay(ids, caption):
    """Corner label and the one-line black-on-light caption bar."""
    return (text(ids, SW - 2.0, 0.15, 1.85, 0.34, para(LABEL, 11, True, INK, "ctr", after=0),
                 fill=LIGHT, line=MID, anchor="ctr", inset=0.05) +
            text(ids, 0.6, 6.7, SW - 1.2, 0.5, para(caption, 16, True, INK, "ctr", after=0),
                 fill=LIGHT, line=MID, anchor="ctr"))


def video_pic(ids):
    i = ids.next()
    return ('<p:pic><p:nvPicPr><p:cNvPr id="%d" name="Video %d"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>'
            '<p:nvPr><a:videoFile r:link="rId20"/><p:extLst><p:ext uri="{DAA4B4D4-6D71-4841-9C94-3DE7FCFB9230}">'
            '<p14:media xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" r:embed="rId21"/></p:ext></p:extLst></p:nvPr></p:nvPicPr>'
            '<p:blipFill><a:blip r:embed="rId22"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            '<p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="12192000" cy="6858000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
            % (i, i))


def bare_slide(body):
    """Full-bleed slide without title placeholder or banner pictures."""
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<p:sld %s><p:cSld><p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            '%s</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>' % (NS, body))


def clip_slide(clip, caption, fallback, clips_dir):
    """Return (xml, media) where media is None (placeholder) or (path, ext)."""
    ids = Ids(30)
    path = None
    for ext in ("mp4", "mov"):
        p = clips_dir / ("%s.%s" % (clip, ext))
        if p.is_file():
            path = p
            break
    if path:
        body = video_pic(ids) + overlay(ids, caption)
        return bare_slide(body), (path, path.suffix[1:])
    body = (shape(ids, 0, 0, SW, SH, fill="262626", name="Backdrop") +
            text(ids, 1.0, 2.2, SW - 2.0, 2.6,
                 para("INSERT video/clips/%s.mp4" % clip, 32, True, WHITE, "ctr", after=14) +
                 para("Placeholder: the clip is not recorded yet. Copy it to that path and rerun "
                      "python3 deck/tools/build_video_deck.py.", 16, False, LIGHT, "ctr", after=10) +
                 para("Fallback if it cannot be recorded: " + fallback, 16, False, LIGHT, "ctr", after=0),
                 anchor="ctr") +
            overlay(ids, caption))
    return bare_slide(body), None


# --------------------------------------------------------------------------- segments
def results_slide(ids):
    """Results segment: content of Round 2 slides 6 and 8 in one slide."""
    o = [chart_bars(ids, 0.6, 1.65, 4.0, 2.3, "S1: added latency p95", "ms",
                    [("none", 493.0, GREY, "493.0"), ("static", 0.4, MID, "about 0"), ("LagLens", 0.4, INK, "about 0")], 500),
         chart_bars(ids, 4.8, 1.65, 3.9, 2.3, "S1: goodput", "Mbps",
                    [("none", 95.5, GREY, "95.5"), ("static", 85.8, MID, "85.8"), ("LagLens", 85.8, INK, "85.8")], 100),
         chart_bars(ids, 8.9, 1.65, 3.9, 2.3, "S2: goodput after drop", "Mbps",
                    [("none", 49.6, GREY, "49.6"), ("static", 45.8, MID, "45.8"), ("LagLens", 30.7, INK, "30.7")], 55)]
    o.append(text(ids, 0.6, 4.15, 6.0, 0.3, para("Classifier macro-F1 (EMULATED generator traffic, 6 folds)", 12, True, ACCENT), inset=0.0))
    o.append(table(ids, 0.6, 4.5, [3.4, 1.5], 0.4,
                   [["Variant", "Macro-F1"], ["Rules (baseline)", "0.458"], ["LightGBM, all features", "0.871"],
                    ["LightGBM, remote_port dropped", "0.595"]], size=12, aligns=["l", "ctr"]))
    o.append(shape(ids, 6.9, 4.15, 5.8, 2.6,
                   para("Read this with care (EMULATED, N=3)", 14, True, INK, after=5) +
                   para("On S1 LagLens only matches a static shaper (about 0 ms for both; raw -1.0 ms).", 13, bullet=True, after=3) +
                   para("S1 goodput costs 85.8 against 95.5 Mbps.", 13, bullet=True, after=3) +
                   para("S2 settle time: LagLens 2.0 s, none and static never (3 of 3).", 13, bullet=True, after=3) +
                   para("The classifier leans on the remote port. REAL HOME results are shown separately.", 13, bullet=True, after=0),
                   fill=LIGHT, line=INK, lw=1.5, inset=0.15))
    return "".join(o)


def production_slide(ids):
    """Corrected REAL HOME result, separate from the EMULATED result slide."""
    label = ("REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, "
             "Airtel 40 Mbps fixed line, N=2, 13 Dec 2026)")
    rows = [["Metric", "none", "LagLens"],
            ["Idle median", "20.8 ms", "20.8 ms"],
            ["Load p50", "100-250 ms", "21-27 ms"],
            ["Load p95 / p99", "220 / 300 ms", "27 / 35 ms"],
            ["Added p95", "199 ms", "6 ms"],
            ["Loss", "0.0-0.5%", "0.0-0.2%"],
            ["Goodput", "38.2 Mbps", "34.3 Mbps"]]
    return (text(ids, 0.6, 1.45, 12.1, 0.7, para(label, 15, True, ACCENT, "ctr", after=0),
                 inset=0.02, anchor="ctr") +
            table(ids, 1.3, 2.25, [3.2, 3.1, 3.1], 0.43, rows, size=12,
                  aligns=["l", "ctr", "ctr"]) +
            text(ids, 1.0, 5.55, 11.3, 0.85,
                 para("Approximate runs: none 180 ms + 38.0 Mbps, 220 ms + 38.4 Mbps; "
                      "LagLens 5 ms + 34.1 Mbps, 7 ms + 34.5 Mbps.",
                      12, False, INK, "ctr", after=0), inset=0.05, anchor="ctr"))


def end_slide(ids):
    return (text(ids, 1.0, 2.4, SW - 2.0, 1.0, para("Team Freaks, GITAM", 40, True, INK, "ctr", after=0), anchor="ctr") +
            text(ids, 1.0, 3.5, SW - 2.0, 0.6, para("Thank you", 24, False, GREY, "ctr", after=0), anchor="ctr") +
            text(ids, 1.0, 4.4, SW - 2.0, 0.5, para("LagLens finds where lag comes from and fixes it at the source.", 16, False, INK, "ctr", after=0)) +
            text(ids, 1.0, 5.0, SW - 2.0, 0.5, para("EMULATED lab and REAL HOME results are labelled separately.", 12, False, GREY, "ctr", after=0)))


V = {  # narration voice text, copied from video/NARRATION.md
    "hook": "One home, one connection. A download starts, and the call freezes.",
    "problem": "Big queues add delay. Fixed rules cannot tell what matters. And Wi-Fi is often the bottleneck: 41 of 47 homes in one study.",
    "solution": "LagLens watches every device, recognises activities without reading content, finds where the lag comes from, fixes it there, checks it helped, and undoes it if not.",
    "arch": "It runs on the home gateway: monitor, understand, locate, adapt, verify, explain, with a dashboard on top.",
    "s1": "A download fills the line's queue. LagLens moves the call to the priority lane and shapes the download. Emulated lab, three runs: the call's added delay is 493 milliseconds with no control, and near zero with LagLens. A static shaper matches it. The cost is goodput: 85.8 against 95.5 megabits.",
    "s2": "The line drops from 100 to 20 megabits. LagLens re-adjusts in 2.0 seconds. The others never settle. Emulated, three runs. Goodput cost: 30.7 against 45.8 for static.",
    "montage": "Six things it does. It explains a verdict in plain words. It boosts a call for a set time. It learns a correction, with its confidence. It rolls back a fix that does not help. It leaves no trace when reset. And it reports what the hardware can do, with advice for Wi-Fi.",
    "results": "Classifier, emulated generator traffic, six folds: LightGBM macro-F1 0.871, rules 0.458. Without the remote port it falls to 0.595, so it leans on that feature. On S1, LagLens only matches a static shaper.",
    "prod": "Real home, two runs per arm. At the ninety-fifth percentile, added delay fell from 199 milliseconds with no control to 6 with LagLens. Goodput was 38.2 versus 34.3 megabits. No scale tests.",
    "end": "Team Freaks, GITAM. Thank you.",
}

MONTAGE = [  # (shot, clip, caption)
    ("M1", "M1_verdict_report", "Located: line is the bottleneck. Plain-language Lag Report."),
    ("M2", "M2_boost_countdown_expiry", "Boost a call for 30 min. Countdown, then it expires."),
    ("M3", "M3_class_correction", "Correct a class. Confidence shown."),
    ("M4", "M4_rollback_or_safe_mode", "A fix that does not help is rolled back. Safe mode on errors."),
    ("M5", "M5_reset_no_trace", "--reset: nothing of ours left (NO_TRACE_OK)."),
    ("M6", "M6_probe_level", "Capability level shown. Wi-Fi: locate and advise (PARTIAL)."),
]
SLIDE_NOTE_CLIP = "Clip file: video/clips/%s.mp4. Label on screen: EMULATED lab. Time %s. "


def plan(clips_dir):
    """List of dicts: kind 'clip' | 'deck' | 'end'."""
    content = bd.slides_content()  # [s2, s3, s4, s5, s6, s7, s8, s9, s10]
    P = []
    P.append(dict(kind="clip", clip="C1_hook_freeze", caption="One home, one connection. A download starts, and the call freezes.",
                  fallback="use the first seconds of C5_s1_dashboard.", time="0:00-0:10",
                  notes="Hook (10 s). Voice: \"%s\" " % V["hook"]))
    for k, key, tm in ((0, "problem", "0:10-0:25"), (1, "solution", "0:25-0:40"), (2, "arch", "0:40-0:50")):
        title, fn, _ = content[k]
        P.append(dict(kind="deck", title=title, fn=fn, notes="Voice (%s): \"%s\"" % (tm, V[key])))
    P.append(dict(kind="clip", clip="C5_s1_dashboard", caption="S1: a download during a call. EMULATED, N=3.",
                  fallback="replay clip B1, or the Round 2 results slide (S1 table).", time="0:50-1:15",
                  notes="S1 (25 s). Voice: \"%s\" Sources: results_n3/20261212/REPORT.md, EMULATED, N=3: added latency p95 none 493.0 ms, laglens -1.0 ms, static -1.0 ms "
                        "(idle-median subtraction, read as near zero); goodput none 95.5, static 85.8, laglens 85.8 Mbps. LagLens and static overlap: no S1 latency win over static is claimed. " % V["s1"]))
    P.append(dict(kind="clip", clip="C6_s2_drop_or_boost", caption="S2: the line drops from 100 to 20 Mbps. EMULATED, N=3.",
                  fallback="a replay of S2, or the Round 2 S2 table.", time="1:15-1:30",
                  notes="S2 (15 s). Voice: \"%s\" Sources: results_s2ts/20261212/REPORT.md (settle time laglens 2.0 s, none and static never settled, 3 of 3) and "
                        "results_s2ts/20261212/emulated/S2/<arm>/run*/summary.json (goodput laglens 30.7, static 45.8 Mbps). The S2 section of results_n3 is superseded and not used. " % V["s2"]))
    for shot, clip, cap in MONTAGE:
        t0 = 30 + 5 * (int(shot[1]) - 1)
        tm = "1:%02d-%s" % (t0, "1:%02d" % (t0 + 5) if t0 < 55 else "2:00")
        P.append(dict(kind="clip", clip=clip, caption=cap, fallback="the caption card only (no screenshot exists).", time=tm,
                      notes="Feature montage, shot %s (about 5 s, %s). Montage voice, whole segment: \"%s\" " % (shot, tm, V["montage"])))
    P.append(dict(kind="deck", title="Results: classifier and S1/S2, emulated", fn=results_slide,
                  notes="Results (20 s, 2:00-2:20). Voice: \"%s\" Sources: results/ml/report.md (EMULATED generator traffic, 6 folds, 30 sessions: rules 0.458, LightGBM 0.871, "
                        "remote_port dropped 0.595); results_n3/20261212/REPORT.md (S1, N=3); results_s2ts/20261212/REPORT.md (S2, N=3)." % V["results"]))
    P.append(dict(kind="deck", title="Corrected REAL HOME rerun", fn=production_slide,
                  notes="Production and limits (15 s, 2:20-2:35). Voice: \"%s\" "
                        "Exact label: REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, "
                        "Airtel 40 Mbps fixed line, N=2, 13 Dec 2026). The earlier 0.0 Mbps attempt was a failed "
                        "load capture and is superseded." % V["prod"]))
    P.append(dict(kind="end", notes="End card (5 s, 2:35-2:40). Voice: \"%s\"" % V["end"]))
    return P


# --------------------------------------------------------------------------- package
def build(clips_dir, out_path):
    zin = zipfile.ZipFile(bd.TEMPLATE)
    parts = {n: zin.read(n) for n in zin.namelist()}
    s1_src = parts["ppt/slides/slide1.xml"].decode("utf8")
    s2_src = parts["ppt/slides/slide2.xml"].decode("utf8")
    pics = banner_pics(s2_src)
    theme = parts["ppt/theme/theme1.xml"]
    s2_rels = parts["ppt/slides/_rels/slide2.xml.rels"].decode("utf8")

    P = plan(clips_dir)
    n = len(P)
    out = {}
    skip = {"ppt/slides/slide1.xml", "ppt/slides/slide2.xml", "ppt/slides/_rels/slide1.xml.rels",
            "ppt/slides/_rels/slide2.xml.rels", "docProps/thumbnail.jpeg"}
    for name, d in parts.items():
        if name not in skip:
            out[name] = d

    media_exts = set()
    embedded, placeholders = [], []
    for k, item in enumerate(P, 1):
        base = s2_rels
        if item["kind"] == "clip":
            xml, media = clip_slide(item["clip"], item["caption"], item["fallback"], clips_dir)
            notes = SLIDE_NOTE_CLIP % (item["clip"], item["time"]) + item["notes"]
            if media:
                path, ext = media
                out["ppt/media/video%d.%s" % (k, ext)] = path.read_bytes()
                out["ppt/media/poster%d.png" % k] = poster_png()
                media_exts.add(ext)
                extra = (rel("rId20", "video", "../media/video%d.%s" % (k, ext)) +
                         '<Relationship Id="rId21" Type="%s" Target="../media/video%d.%s"/>' % (MEDIA_REL, k, ext) +
                         rel("rId22", "image", "../media/poster%d.png" % k))
                base = base.replace("</Relationships>", extra + "</Relationships>")
                embedded.append(item["clip"])
            else:
                placeholders.append(item["clip"])
        elif item["kind"] == "deck":
            xml = slide_xml_content(item["title"], pics + item["fn"](Ids(30)))
            notes = item["notes"]
        else:
            xml = slide_xml_content("LagLens", pics + end_slide(Ids(30)))
            notes = item["notes"]
        notes = notes.strip()
        base = base.replace("</Relationships>", rel("rId9", "notesSlide", "../notesSlides/notesSlide%d.xml" % k) + "</Relationships>")
        out["ppt/slides/slide%d.xml" % k] = xml.encode("utf8")
        out["ppt/slides/_rels/slide%d.xml.rels" % k] = base.encode("utf8")
        out["ppt/notesSlides/notesSlide%d.xml" % k] = notes_xml(notes).encode("utf8")
        out["ppt/notesSlides/_rels/notesSlide%d.xml.rels" % k] = (
            REL_HEAD + rel("rId1", "notesMaster", "../notesMasters/notesMaster1.xml") +
            rel("rId2", "slide", "../slides/slide%d.xml" % k) + "</Relationships>").encode("utf8")
    out["ppt/notesMasters/notesMaster1.xml"] = NOTES_MASTER.encode("utf8")
    out["ppt/notesMasters/_rels/notesMaster1.xml.rels"] = (REL_HEAD + rel("rId1", "theme", "../theme/theme3.xml") + "</Relationships>").encode("utf8")
    out["ppt/theme/theme3.xml"] = theme

    pres = parts["ppt/presentation.xml"].decode("utf8")
    sld_ids = "".join('<p:sldId id="%d" r:id="rId%d"/>' % (260 + k, 100 + k) for k in range(n))
    pres = re.sub(r"<p:sldIdLst>.*?</p:sldIdLst>",
                  '<p:notesMasterIdLst><p:notesMasterId r:id="rId99"/></p:notesMasterIdLst><p:sldIdLst>%s</p:sldIdLst>' % sld_ids, pres, flags=re.S)
    out["ppt/presentation.xml"] = pres.encode("utf8")
    prels = parts["ppt/_rels/presentation.xml.rels"].decode("utf8")
    prels = re.sub(r'<Relationship Id="rId[34]"[^>]*/>', "", prels)
    add = rel("rId99", "notesMaster", "notesMasters/notesMaster1.xml") + "".join(
        rel("rId%d" % (100 + k), "slide", "slides/slide%d.xml" % (k + 1)) for k in range(n))
    out["ppt/_rels/presentation.xml.rels"] = prels.replace("</Relationships>", add + "</Relationships>").encode("utf8")

    ct = parts["[Content_Types].xml"].decode("utf8")
    ct = re.sub(r'<Override PartName="/ppt/slides/slide\d+\.xml"[^>]*/>', "", ct)
    ov = "".join('<Override PartName="/ppt/slides/slide%d.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' % k for k in range(1, n + 1))
    ov += "".join('<Override PartName="/ppt/notesSlides/notesSlide%d.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>' % k for k in range(1, n + 1))
    ov += '<Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml"/>'
    ov += '<Override PartName="/ppt/theme/theme3.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
    mime = {"mp4": "video/mp4", "mov": "video/quicktime"}
    defaults = ""
    for ext in sorted(media_exts | ({"png"} if embedded else set())):
        if not re.search(r'<Default Extension="%s"' % ext, ct, flags=re.I):
            defaults += '<Default Extension="%s" ContentType="%s"/>' % (ext, mime.get(ext, "image/png"))
    ct = ct.replace("<Override", defaults + "<Override", 1) if defaults else ct
    out["[Content_Types].xml"] = ct.replace("</Types>", ov + "</Types>").encode("utf8")

    root_rels = parts["_rels/.rels"].decode("utf8")
    out["_rels/.rels"] = re.sub(r'<Relationship [^>]*thumbnail[^>]*/>', "", root_rels).encode("utf8")
    app = parts["docProps/app.xml"].decode("utf8")
    out["docProps/app.xml"] = re.sub(r"<TitlesOfParts>.*?</TitlesOfParts>|<HeadingPairs>.*?</HeadingPairs>", "", app, flags=re.S).encode("utf8")

    for name, d in out.items():
        if name.endswith(".xml") or name.endswith(".rels"):
            ET.fromstring(d)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    order = ["[Content_Types].xml"] + [x for x in out if x != "[Content_Types].xml"]
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for name in order:
            z.writestr(name, out[name])
    print("wrote %s: %d slides, %d clips embedded, %d placeholders" % (out_path, n, len(embedded), len(placeholders)))
    for c in placeholders:
        print("  placeholder: INSERT video/clips/%s.mp4" % c)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", type=Path, default=CLIPS)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    return build(a.clips, a.out)


if __name__ == "__main__":
    sys.exit(main())
