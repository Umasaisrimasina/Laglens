"use strict";
// Polls /api/state every second, draws 60 s canvas charts, posts intents with the token.
var WINDOW = 60, hist = [], token = sessionStorage.getItem("laglens_token") || "";
var lastVerdict = null, marks = [], lastSnap = null, lastAt = 0, npoll = 0;

function $(id) { return document.getElementById(id); }
function fmt(v, d) { return (v === null || v === undefined) ? "-" : Number(v).toFixed(d === undefined ? 1 : d); }
function hdrs() { var h = {"Content-Type": "application/json"}; if (token) h["Authorization"] = "Bearer " + token; return h; }
function say(t) { $("msg").textContent = t; }
function mmss(s) { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2); }

function cell(tr, text, cls) { var td = document.createElement("td"); td.textContent = text; if (cls) td.className = cls; tr.appendChild(td); return td; }
function fill(tbody, rows) {
  tbody.textContent = "";
  rows.forEach(function (r) { var tr = document.createElement("tr"); r.forEach(function (c) { cell(tr, c, "num"); }); tbody.appendChild(tr); });
}

function chart(id, series, unit) {
  var cv = $(id), dpr = window.devicePixelRatio || 1, w = cv.clientWidth, h = cv.clientHeight;
  cv.width = w * dpr; cv.height = h * dpr;
  var g = cv.getContext("2d"); g.scale(dpr, dpr); g.clearRect(0, 0, w, h);
  var left = 34, bottom = h - 14, top = 6, right = w - 4, max = 0;
  series.forEach(function (s) { s.v.forEach(function (p) { if (p !== null && p > max) max = p; }); });
  max = max > 0 ? max * 1.2 : 1;
  g.font = "12px system-ui, sans-serif"; g.strokeStyle = "#DDD"; g.fillStyle = "#555"; g.lineWidth = 1;
  for (var i = 0; i <= 2; i++) {
    var y = bottom - (bottom - top) * i / 2;
    g.beginPath(); g.moveTo(left, y); g.lineTo(right, y); g.stroke();
    g.fillText((max * i / 2).toFixed(max < 10 ? 1 : 0), 2, y + 4);
  }
  g.fillText("-60 s", left, h - 1); g.fillText("now", right - 24, h - 1);
  var step = (right - left) / (WINDOW - 1);
  marks.forEach(function (m) {
    var age = npoll - m.n; if (age >= hist.length) return;
    var x = right - age * step;
    g.strokeStyle = "#000"; g.lineWidth = 1; g.beginPath(); g.moveTo(x, top); g.lineTo(x, bottom); g.stroke();
    g.fillStyle = "#000"; g.fillText(m.label, Math.min(x + 2, right - 60), top + 10); g.fillStyle = "#555";
  });
  series.forEach(function (s, k) {
    g.strokeStyle = k === 0 ? "#000" : "#888"; g.lineWidth = 1.5; g.setLineDash(k === 0 ? [] : [4, 3]);
    g.beginPath(); var pen = false;
    s.v.forEach(function (p, j) {
      if (p === null) { pen = false; return; }
      var x = right - (s.v.length - 1 - j) * step, y = bottom - (bottom - top) * p / max;
      if (pen) g.lineTo(x, y); else { g.moveTo(x, y); pen = true; }
    });
    g.stroke(); g.setLineDash([]);
  });
}

function col(f) { return hist.map(f); }

function draw() {
  chart("c-rtt", [{v: col(function (p) { return p.rtt; })}]);
  chart("c-jit", [{v: col(function (p) { return p.jit; })}]);
  chart("c-loss", [{v: col(function (p) { return p.loss; })}]);
  chart("c-thr", [{v: col(function (p) { return p.down; })}, {v: col(function (p) { return p.up; })}]);
  chart("c-q", [{v: col(function (p) { return p.qv; })}, {v: col(function (p) { return p.qb; })}]);
  chart("c-jain", [{v: col(function (p) { return p.jain; })}]);
}

function tin(s, name) {
  var worst = null;
  (s.queues || []).forEach(function (q) { if (q.tin === name && (worst === null || q.avg_delay_ms > worst)) worst = q.avg_delay_ms; });
  return worst;
}

function render(s) {
  var w = (s.wans && s.wans[0]) || {};
  $("level").textContent = s.level || "-";
  $("wan").textContent = (w.name || "WAN") + "  down " + fmt(w.rx_mbps) + " / up " + fmt(w.tx_mbps) + " Mbps";
  var v = s.verdict || {kind: "NONE"};
  $("verdict").textContent = v.kind + (v.kind !== "NONE" ? " (" + fmt(v.confidence, 2) + ")" : "");
  $("safe").classList.toggle("hidden", !s.safe_mode);
  if (lastVerdict !== null && v.kind !== lastVerdict) marks.push({n: npoll + 1, label: v.kind.split("_")[0]});
  lastVerdict = v.kind; npoll++;
  hist.push({rtt: w.rtt_ms === undefined ? null : w.rtt_ms, jit: w.jitter_ms === undefined ? null : w.jitter_ms,
    loss: w.loss_pct === undefined ? null : w.loss_pct, down: w.rx_mbps === undefined ? null : w.rx_mbps,
    up: w.tx_mbps === undefined ? null : w.tx_mbps, qv: tin(s, "Voice"), qb: tin(s, "Best Effort"),
    jain: s.fairness ? s.fairness.jain_hosts_down : null});
  while (hist.length > WINDOW) { hist.shift(); }
  marks = marks.filter(function (m) { return npoll - m.n < hist.length; });
  var last = hist[hist.length - 1];
  $("v-rtt").textContent = fmt(last.rtt) + " ms"; $("v-jit").textContent = fmt(last.jit) + " ms";
  $("v-loss").textContent = fmt(last.loss) + " %"; $("v-thr").textContent = fmt(last.down) + " / " + fmt(last.up) + " Mbps";
  $("v-q").textContent = fmt(last.qv) + " / " + fmt(last.qb) + " ms"; $("v-jain").textContent = fmt(last.jain, 2);
  fill($("devices"), (s.devices || []).map(function (d) {
    return [d.name, d.ip, fmt(d.rtt_ms) + " ms", fmt(d.jitter_ms) + " ms", fmt(d.loss_pct) + " %",
      Object.keys(d.classes || {}).map(function (k) { return k + " " + d.classes[k]; }).join(", ")];
  }));
  var feed = $("reports"); feed.textContent = "";
  (s.reports || []).forEach(function (t) { var li = document.createElement("li"); li.textContent = t; feed.appendChild(li); });
  lastSnap = s; lastAt = Date.now(); tick();
  var ab = $("actions"); ab.textContent = "";
  (s.actions_active || []).forEach(function (a) {
    var tr = document.createElement("tr");
    cell(tr, a.id, "num"); cell(tr, a.kind); cell(tr, a.target, "num");
    cell(tr, a.expires_in_s === null ? "-" : mmss(a.expires_in_s), "num"); cell(tr, a.state);
    var td = document.createElement("td"), b = document.createElement("button");
    b.textContent = "Cancel"; b.onclick = function () { post("cancel", {action_id: a.id}); };
    td.appendChild(b); tr.appendChild(td); ab.appendChild(tr);
  });
}

function tick() {   // boost countdowns update every second between polls
  if (!lastSnap) return;
  var el = (Date.now() - lastAt) / 1000, bx = $("boosts"); bx.textContent = "";
  (lastSnap.boosts || []).forEach(function (b) {
    var d = document.createElement("div"); d.className = "num";
    d.textContent = b.ip + " \u00b7 " + mmss(b.expires_in_s - el) + " left"; bx.appendChild(d);
  });
}

function post(name, body) {
  fetch("/api/intent/" + name, {method: "POST", headers: hdrs(), body: JSON.stringify(body)})
    .then(function (r) { return r.json().then(function (j) { return [r.status, j]; }); })
    .then(function (x) { say(x[0] === 200 ? "Sent." : x[0] + ": " + (x[1].error || "failed")); })
    .catch(function () { say("Request failed."); });
}

function poll() {
  fetch("/api/state", {headers: hdrs()}).then(function (r) {
    if (r.status === 401) { say("Token needed: enter it below."); return null; }
    return r.json();
  }).then(function (s) { if (s) render(s); draw(); }).catch(function () { say("Daemon not reachable."); });
}

$("boost").onsubmit = function (e) {
  e.preventDefault(); post("boost", {ip: $("b-ip").value.trim(), minutes: parseInt($("b-min").value, 10)});
};
$("correct").onsubmit = function (e) {
  e.preventDefault();
  var t = $("c-target").value.trim(), b = {cls: $("c-cls").value};
  if (t.indexOf("|") >= 0) b.flow = t; else b.ip = t;
  post("correct", b);
};
$("tok").onsubmit = function (e) {
  e.preventDefault(); token = $("t-val").value.trim(); sessionStorage.setItem("laglens_token", token); $("t-val").value = ""; say("Token saved for this tab."); poll();
};
setInterval(poll, 1000); setInterval(tick, 1000); poll();
