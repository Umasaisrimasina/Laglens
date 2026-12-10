"""Decision log: JSON lines, last 500 events in memory, size rotation (docs/02 section 4).

Disk errors never raise: the event stays in memory and one warning is emitted
per failure streak.
"""
import collections
import json
import os
import threading
import time
import warnings

MEMORY_EVENTS = 500
MAX_BYTES = 50 * 1024 * 1024


class DecisionLog:
    def __init__(self, path, max_bytes=MAX_BYTES, memory=MEMORY_EVENTS):
        self.path = str(path)
        self.max_bytes = max_bytes
        self._events = collections.deque(maxlen=memory)
        self._lock = threading.Lock()
        self._disk_failed = False

    def write(self, type, **fields):
        """Append one event. `ts` may be passed in fields, else the current time."""
        ts = fields.pop("ts", None)
        event = {"ts": float(time.time() if ts is None else ts), "type": type}
        event.update(fields)
        with self._lock:
            self._events.append(event)
            self._append(event)
        return event

    def tail(self, n=50):
        with self._lock:
            events = list(self._events)
        return events[-n:] if n > 0 else []

    def since(self, ts):
        with self._lock:
            return [e for e in self._events if e["ts"] > ts]

    def _append(self, event):
        try:
            line = json.dumps(event, separators=(", ", ": ")) + "\n"
            parent = os.path.dirname(self.path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            self._rotate_if_needed(len(line.encode("utf-8")))
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(line)
            self._disk_failed = False
        except (OSError, TypeError, ValueError) as exc:
            if not self._disk_failed:
                warnings.warn("decision log write failed: %s" % exc, RuntimeWarning)
            self._disk_failed = True

    def _rotate_if_needed(self, incoming):
        try:
            size = os.path.getsize(self.path)
        except FileNotFoundError:
            return
        if size + incoming > self.max_bytes:
            os.replace(self.path, self.path + ".1")
