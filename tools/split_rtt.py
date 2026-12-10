#!/usr/bin/env python3
"""Split passive TCP round-trip time into a home side and an internet side.

Run it on a capture taken at the router, or at a laptop hotspot acting as the router.
It uses the passive-ping method (TCP timestamps; see pping/ePPing):

  * A packet A->B carries TSval=v and is seen at time t.
  * The first packet B->A that echoes TSecr=v is seen at time t'.
  * t' - t is the RTT from the capture point to B and back.

When B is inside --lan, the sample is home-side delay (Wi-Fi/LAN plus the client
stack). Otherwise it is internet-side delay (WAN, the ISP queue and the server).
No payload is read; only IP/TCP headers.

Input is a classic pcap (tcpdump -w). Convert pcapng first with `editcap -F pcap in out`.
Delayed ACKs inflate single samples, so the summary uses per-second minimums.

Usage:
  python3 split_rtt.py capture.pcap --lan 192.168.1.0/24 [--lan fd00::/8] [--csv out.csv]
"""
import argparse
import csv
import ipaddress
import statistics
import struct
import sys
from collections import defaultdict

LINKTYPE_ETHERNET, LINKTYPE_RAW, LINKTYPE_RAW_ALT = 1, 101, 12
LINKTYPE_LINUX_SLL, LINKTYPE_LINUX_SLL2 = 113, 276


def read_pcap(path):
    """Yield (timestamp_seconds, linktype, frame_bytes) from a classic pcap file."""
    with open(path, "rb") as f:
        header = f.read(24)
        if len(header) < 24:
            sys.exit("file too short to be a pcap")
        magic = header[:4]
        formats = {
            b"\xd4\xc3\xb2\xa1": ("<", 1e-6), b"\xa1\xb2\xc3\xd4": (">", 1e-6),
            b"\x4d\x3c\xb2\xa1": ("<", 1e-9), b"\xa1\xb2\x3c\x4d": (">", 1e-9),
        }
        if magic not in formats:
            sys.exit("not a classic pcap (pcapng?): convert with `editcap -F pcap in.pcapng out.pcap`")
        endian, frac = formats[magic]
        linktype = struct.unpack(endian + "I", header[20:24])[0] & 0x0FFFFFFF
        while True:
            rec = f.read(16)
            if len(rec) < 16:
                return
            sec, sub, incl, _orig = struct.unpack(endian + "IIII", rec)
            data = f.read(incl)
            if len(data) < incl:
                return
            yield sec + sub * frac, linktype, data


def ip_payload(linktype, frame):
    """Return the IP packet inside a link-layer frame, or None."""
    if len(frame) < 20:
        return None
    if linktype == LINKTYPE_ETHERNET:
        off, ethertype = 14, struct.unpack("!H", frame[12:14])[0]
        while ethertype in (0x8100, 0x88A8) and len(frame) >= off + 4:  # VLAN tags
            ethertype = struct.unpack("!H", frame[off + 2:off + 4])[0]
            off += 4
        return frame[off:] if ethertype in (0x0800, 0x86DD) else None
    if linktype == LINKTYPE_LINUX_SLL:
        return frame[16:] if struct.unpack("!H", frame[14:16])[0] in (0x0800, 0x86DD) else None
    if linktype == LINKTYPE_LINUX_SLL2:
        return frame[20:] if struct.unpack("!H", frame[0:2])[0] in (0x0800, 0x86DD) else None
    if linktype in (LINKTYPE_RAW, LINKTYPE_RAW_ALT):
        return frame
    return None


def parse_tcp(packet):
    """Return (src, dst, sport, dport, tsval, tsecr) for TCP with timestamps, else None."""
    if not packet:
        return None
    version = packet[0] >> 4
    if version == 4 and len(packet) >= 20:
        ihl = (packet[0] & 0x0F) * 4
        if packet[9] != 6 or struct.unpack("!H", packet[6:8])[0] & 0x1FFF:  # not TCP, or a fragment
            return None
        src, dst = ipaddress.IPv4Address(packet[12:16]), ipaddress.IPv4Address(packet[16:20])
        tcp = packet[ihl:]
    elif version == 6 and len(packet) >= 40:
        if packet[6] != 6:  # extension headers are not followed; rare for TCP
            return None
        src, dst = ipaddress.IPv6Address(packet[8:24]), ipaddress.IPv6Address(packet[24:40])
        tcp = packet[40:]
    else:
        return None
    if len(tcp) < 20:
        return None
    sport, dport = struct.unpack("!HH", tcp[0:4])
    data_off = (tcp[12] >> 4) * 4
    opts, i = tcp[20:data_off], 0
    while i < len(opts):
        kind = opts[i]
        if kind == 0:
            break
        if kind == 1:
            i += 1
            continue
        if i + 1 >= len(opts) or opts[i + 1] < 2:
            break
        length = opts[i + 1]
        if kind == 8 and length == 10 and i + 10 <= len(opts):
            tsval, tsecr = struct.unpack("!II", opts[i + 2:i + 10])
            return src, dst, sport, dport, tsval, tsecr
        i += length
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pcap")
    ap.add_argument("--lan", action="append", required=True, help="home-side prefix, repeatable")
    ap.add_argument("--csv", help="write per-second min RTT per side to this CSV")
    ap.add_argument("--max-rtt-ms", type=float, default=5000, help="discard samples above this")
    args = ap.parse_args()
    lans = [ipaddress.ip_network(p, strict=False) for p in args.lan]

    def is_home(addr):
        return any(addr.version == n.version and addr in n for n in lans)

    pending = {}  # (src, dst, sport, dport, tsval) -> first time seen
    samples = []  # (t, home_device, side, rtt_ms)
    t0 = None
    for ts, linktype, frame in read_pcap(args.pcap):
        t0 = ts if t0 is None else t0
        parsed = parse_tcp(ip_payload(linktype, frame))
        if not parsed:
            continue
        src, dst, sport, dport, tsval, tsecr = parsed
        pending.setdefault((src, dst, sport, dport, tsval), ts)
        if tsecr:
            sent = pending.pop((dst, src, dport, sport, tsecr), None)
            if sent is not None:
                rtt_ms = (ts - sent) * 1000
                # The echo came back from `src`: the sample covers capture point <-> src.
                # Delay is attributed per home device so one device's Wi-Fi trouble is not
                # hidden behind another device's healthy samples.
                device = src if is_home(src) else dst if is_home(dst) else None
                if device is not None and 0 <= rtt_ms <= args.max_rtt_ms:
                    side = "home" if device == src else "internet"
                    samples.append((ts - t0, device, side, rtt_ms))
        if len(pending) > 500_000:  # bound memory on long captures
            pending.clear()

    if not samples:
        sys.exit("no RTT samples: check --lan and that TCP timestamps are in use")

    # (device, second) -> per-side minimum, which filters delayed-ACK inflation
    per_second = defaultdict(lambda: {"home": None, "internet": None})
    for t, device, side, rtt in samples:
        cell = per_second[(device, int(t))]
        cell[side] = rtt if cell[side] is None else min(cell[side], rtt)

    print(f"{len(samples)} RTT samples, {len({d for d, _ in per_second})} home devices")
    for device in sorted({d for d, _ in per_second}, key=str):
        cells = [c for (d, _), c in per_second.items() if d == device]
        print(f"device {device}")
        for side in ("home", "internet"):
            mins = [c[side] for c in cells if c[side] is not None]
            if mins:
                p95 = statistics.quantiles(mins, n=20)[18] if len(mins) > 1 else mins[0]
                print(f"  {side:8s} per-second min RTT: p50 {statistics.median(mins):7.1f} ms   "
                      f"p95 {p95:7.1f} ms   max {max(mins):7.1f} ms   ({len(mins)} s)")
        both = [c for c in cells if c["home"] is not None and c["internet"] is not None]
        if both:
            home_worse = sum(c["home"] > c["internet"] for c in both)
            print(f"  seconds where home-side delay exceeded internet-side: {home_worse}/{len(both)}")

    if args.csv:
        with open(args.csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["device", "second", "home_min_rtt_ms", "internet_min_rtt_ms"])
            for device, s in sorted(per_second, key=lambda k: (str(k[0]), k[1])):
                c = per_second[(device, s)]
                w.writerow([device, s, "" if c["home"] is None else f"{c['home']:.2f}",
                            "" if c["internet"] is None else f"{c['internet']:.2f}"])
        print(f"wrote {args.csv}")


if __name__ == "__main__":
    main()
