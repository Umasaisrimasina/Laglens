"""Parse `tc -s -j qdisc show dev <if>` JSON into Tin objects (cake qdiscs only)."""
from __future__ import annotations
import json

from laglens.core.contracts import CAKE_TINS_DIFFSERV4, Tin


def parse_cake_json(text: str) -> list[Tin]:
    """Return the tins of the first cake qdisc, named in diffserv4 order. Other qdiscs are ignored.

    Returns [] when there is no cake qdisc or the text is not valid JSON.
    """
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return []
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        return []
    for q in data:
        if not isinstance(q, dict) or q.get("kind") != "cake":
            continue
        tins = []
        for i, t in enumerate(q.get("tins") or []):
            name = CAKE_TINS_DIFFSERV4[i] if i < len(CAKE_TINS_DIFFSERV4) else f"Tin{i}"
            tins.append(Tin(
                name=name,
                sent_bytes=int(t.get("sent_bytes", 0)),
                backlog_bytes=int(t.get("backlog_bytes", 0)),
                peak_delay_us=int(t.get("peak_delay_us", 0)),
                avg_delay_us=int(t.get("avg_delay_us", 0)),
                base_delay_us=int(t.get("base_delay_us", 0)),
                drops=int(t.get("drops", 0)),
                ecn_mark=int(t.get("ecn_mark", 0)),
                sparse_flows=int(t.get("sparse_flows", 0)),
                bulk_flows=int(t.get("bulk_flows", 0)),
            ))
        return tins
    return []
