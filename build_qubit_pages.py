#!/usr/bin/env python3
"""Build one static page per measured qubit from weather.json.

Usage: python3 build_qubit_pages.py weather.json out_dir [--template PATH] [--local-links]

Writes out_dir/q_<n>.html for every qubit that has a measured reading (a finite
number in "e") in at least one round. Standard library only.
"""
import html
import json
import math
import os
import re
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TEMPLATE = os.path.join(HERE, "qubit_template.html")

CHIP = "Rigetti Cepheus-1-108Q"
RADAR_HREF = "/"  # the radar grid lives on the template's "/" page (nav: "qubit forecast")
SITE_HREF = "/q/{n}"  # page route named in BRIEF.md
LOCAL_HREF = "q_{n}.html"  # with --local-links, matches the file names written here

# The three verdict words, and what is shown when there is no usable call.
VERDICT = {"ABOVE": "hot", "CONSISTENT": "matches", "BELOW": "cooler than published"}
NO_VERDICT = "no verdict"


def esc(s):
    return html.escape(str(s), quote=True)


def num(x):
    """Return x as a finite float, or None."""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    x = float(x)
    return x if math.isfinite(x) else None


def pct(x):
    x = num(x)
    return "n/a" if x is None else "%.2f%%" % (100 * x)


def reading_date(rnd):
    """UTC date-time label for a round: from 'ended', else from 'stamp'."""
    ended = rnd.get("ended")
    if isinstance(ended, str) and ended:
        try:
            dt = datetime.fromisoformat(ended.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except ValueError:
            pass
    stamp = rnd.get("stamp")
    if isinstance(stamp, str):
        m = re.fullmatch(r"(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})?Z", stamp)
        if m:
            y, mo, d, h, mi, s = m.groups()
            return datetime(int(y), int(mo), int(d), int(h), int(mi), int(s or 0), tzinfo=timezone.utc)
    return None


def date_label(dt):
    return "date n/a" if dt is None else dt.strftime("%Y-%m-%d %H:%M UTC")


def verdict(call):
    if call in VERDICT:
        return VERDICT[call], call
    if call == "CANNOT_TELL":
        return NO_VERDICT + " (CANNOT_TELL)", "none"
    return NO_VERDICT + " (no call in data)", "none"


def collect(weather):
    """Return ({n: [reading, ...]}, skipped) with readings in round order."""
    per_q, skipped = {}, {}
    for idx, rnd in enumerate(weather.get("rounds") or []):
        if not isinstance(rnd, dict):
            continue
        dt = reading_date(rnd)
        qubits = rnd.get("qubits") or {}
        if not isinstance(qubits, dict):
            continue
        for key, q in qubits.items():
            if not (isinstance(key, str) and key.isascii() and key.isdigit()):
                skipped[str(key)] = "qubit key is not a plain number"
                continue
            n = int(key)
            if not isinstance(q, dict) or num(q.get("e")) is None:
                skipped.setdefault(n, "no measured e in this round")
                continue
            per_q.setdefault(n, []).append({
                "round": idx,
                "dt": dt,
                "stamp": rnd.get("stamp"),
                "shots": rnd.get("shots"),
                "e": num(q.get("e")),
                "e01": num(q.get("e01")),
                "e10": num(q.get("e10")),
                "lo": num(q.get("lo")),
                "hi": num(q.get("hi")),
                "pub": num(q.get("pub")),
                "call": q.get("call") if isinstance(q.get("call"), str) else None,
            })
    for n in per_q:
        skipped.pop(n, None)  # measured in some round: not skipped
    return per_q, skipped


def chart(rs):
    """Inline SVG: band lo..hi, line of e, dashed published line, one circle per reading."""
    W, H, L, R, T, B = 720, 300, 58, 16, 14, 46
    pw, ph = W - L - R, H - T - B
    vals = [v for r in rs for v in (r["e"], r["lo"], r["hi"], r["pub"]) if v is not None]
    ymax = max(vals) * 1.15 if vals and max(vals) > 0 else 0.05
    ts = [r["dt"].timestamp() if r["dt"] else None for r in rs]
    if all(t is not None for t in ts) and len(set(ts)) == len(ts) and len(ts) > 1:
        t0, t1 = min(ts), max(ts)
        xs = [L + pw * (t - t0) / (t1 - t0) for t in ts]
    else:  # fall back to even spacing by round order
        xs = [L + (pw * i / (len(rs) - 1) if len(rs) > 1 else pw / 2) for i in range(len(rs))]

    def y(v):
        return T + ph * (1 - v / ymax)

    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="measured readout error per reading">' % (W, H)]
    # grid and y ticks
    step = ymax / 4
    for k in range(5):
        v = step * k
        yy = y(v)
        out.append('<line class="gl" x1="%d" x2="%d" y1="%.1f" y2="%.1f"/>' % (L, W - R, yy, yy))
        out.append('<text class="tk" x="%d" y="%.1f" text-anchor="end">%s</text>' % (L - 6, yy + 4, esc(pct(v))))
    out.append('<line class="ax" x1="%d" x2="%d" y1="%d" y2="%d"/>' % (L, W - R, T + ph, T + ph))
    # band (only over readings that have both ends)
    band = [(x, r) for x, r in zip(xs, rs) if r["lo"] is not None and r["hi"] is not None]
    if len(band) == 1:
        x, r = band[0]
        out.append('<rect class="band" x="%.1f" y="%.1f" width="8" height="%.1f"/>' % (x - 4, y(r["hi"]), y(r["lo"]) - y(r["hi"])))
    elif band:
        top = ["%.1f,%.1f" % (x, y(r["hi"])) for x, r in band]
        bot = ["%.1f,%.1f" % (x, y(r["lo"])) for x, r in reversed(band)]
        out.append('<polygon class="band" points="%s"/>' % " ".join(top + bot))
    # published (dashed)
    pubs = ["%.1f,%.1f" % (x, y(r["pub"])) for x, r in zip(xs, rs) if r["pub"] is not None]
    if len(pubs) == 1:
        px, py = pubs[0].split(",")
        out.append('<line class="pub" x1="%.1f" x2="%.1f" y1="%s" y2="%s"/>' % (float(px) - 12, float(px) + 12, py, py))
    elif pubs:
        out.append('<polyline class="pub" points="%s"/>' % " ".join(pubs))
    # measured line and points
    if len(rs) > 1:
        out.append('<polyline class="line" points="%s"/>' % " ".join("%.1f,%.1f" % (x, y(r["e"])) for x, r in zip(xs, rs)))
    for x, r in zip(xs, rs):
        word, cls = verdict(r["call"])
        tip = "%s: measured %s (95%%: %s to %s), published %s, %s" % (
            date_label(r["dt"]), pct(r["e"]), pct(r["lo"]), pct(r["hi"]), pct(r["pub"]), word)
        out.append('<circle class="pt %s" cx="%.1f" cy="%.1f" r="4.5"><title>%s</title></circle>' % (esc(cls), x, y(r["e"]), esc(tip)))
    # x labels: first, last, and the rest when there is room
    show = range(len(rs)) if len(rs) <= 8 else sorted({0, len(rs) - 1, *range(0, len(rs), max(1, len(rs) // 6))})
    for i in show:
        dt = rs[i]["dt"]
        a = "%s" % (dt.strftime("%m-%d") if dt else "n/a")
        b = "%s" % (dt.strftime("%H:%M") if dt else "")
        out.append('<text class="tk" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (xs[i], T + ph + 16, esc(a)))
        out.append('<text class="tk" x="%.1f" y="%d" text-anchor="middle">%s</text>' % (xs[i], T + ph + 30, esc(b)))
    out.append('<text class="tk" x="%d" y="%d" text-anchor="end">reading ended (UTC)</text>' % (W - R, H - 2))
    out.append("</svg>")
    return "".join(out)


def stat(value, label, cls=""):
    return '<div class="stat %s"><b>%s</b><span>%s</span></div>' % (cls, esc(value), esc(label))


def render(tpl, n, rs, prev_n, next_n, device, href):
    latest = rs[-1]
    ld = date_label(latest["dt"])
    word, cls = verdict(latest["call"])
    stats = "".join([
        stat(pct(latest["e"]), "measured error · " + ld),
        stat(pct(latest["pub"]), "Rigetti published · " + ld),
        '<div class="stat"><b class="v-%s">%s</b><span>%s</span></div>' % (esc(cls), esc(word), esc("verdict · " + ld)),
    ])
    rows = []
    for r in reversed(rs):
        w, c = verdict(r["call"])
        rows.append("<tr><td>%s</td><td>%s</td><td>%s to %s</td><td>%s</td><td class=\"v-%s\">%s</td></tr>" % (
            esc(date_label(r["dt"])), esc(pct(r["e"])), esc(pct(r["lo"])), esc(pct(r["hi"])),
            esc(pct(r["pub"])), esc(c), esc(w)))
    dirs = stat(pct(latest["e01"]), "prepared 0, read 1 · " + ld) + stat(pct(latest["e10"]), "prepared 1, read 0 · " + ld)

    def link(m, label):
        if m is None:
            return "<span>%s: none</span>" % esc(label)
        return '<a href="%s">%s q%d</a>' % (esc(href.format(n=m)), esc(label), m)

    neighbors = link(prev_n, "previous") + link(next_n, "next")
    rule = ("Previous and next measured qubit by number. This is numbering only, not physical adjacency: "
            "weather.json holds no coupling map. Qubits with no measured reading are skipped.")
    first = date_label(rs[0]["dt"])
    footer = ("Measured on our own Amazon Braket account; each qubit prepared in 0 and in 1. Published figures are "
              "Rigetti's readout fidelity at the time of each reading, shown as 1 minus that fidelity. "
              "Heuremen LLC is not affiliated with Rigetti or Amazon.")
    fills = {
        "TITLE": esc("q%d on %s | Qubit Forecast" % (n, CHIP)),
        "N": esc(n),
        "DEVICE": esc(device),
        "LATEST_DATE": esc(ld),
        "FIRST_DATE": esc(first),
        "COUNT": esc(len(rs)),
        "STATS": stats,
        "CHART": chart(rs),
        "ROWS": "\n".join(rows),
        "DIRECTIONS": dirs,
        "NEIGHBOR_RULE": esc(rule),
        "NEIGHBORS": neighbors,
        "RADAR_HREF": esc(RADAR_HREF),
        "FOOTER": esc(footer).replace("Heuremen LLC", '<a href="https://heuremen.com">Heuremen LLC</a>'),   # 16 Dec 2026: the company name in a footer links to heuremen.com
    }
    # single pass, so text from the json can never be read as another placeholder
    return re.sub(r"__([A-Z_]+?)__", lambda m: fills[m.group(1)] if m.group(1) in fills else m.group(0), tpl)


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    tpl_path = DEFAULT_TEMPLATE
    if "--template" in argv:
        tpl_path = argv[argv.index("--template") + 1]
        args.remove(tpl_path)
    if len(args) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    src, out_dir = args
    href = LOCAL_HREF if "--local-links" in argv else SITE_HREF
    with open(src, encoding="utf-8") as f:
        weather = json.load(f)
    with open(tpl_path, encoding="utf-8") as f:
        tpl = f.read()
    device = weather.get("device") if isinstance(weather.get("device"), str) else CHIP
    per_q, skipped = collect(weather)
    os.makedirs(out_dir, exist_ok=True)
    order = sorted(per_q)
    for i, n in enumerate(order):
        prev_n = order[i - 1] if i > 0 else None
        next_n = order[i + 1] if i + 1 < len(order) else None
        page = render(tpl, n, per_q[n], prev_n, next_n, device, href)
        with open(os.path.join(out_dir, "q_%d.html" % n), "w", encoding="utf-8") as f:
            f.write(page)
    counts = {}
    for n in order:
        counts.setdefault(len(per_q[n]), []).append(n)
    print("pages written: %d -> %s" % (len(order), out_dir))
    for c in sorted(counts):
        print("  %d reading(s): %d qubit(s)" % (c, len(counts[c])))
    rounds = len(weather.get("rounds") or [])
    all_ids = set(range(108))
    never = sorted(all_ids - set(per_q))
    print("rounds in json: %d" % rounds)
    print("qubits 0-107 with no page (no measured reading in any round): %s" % (", ".join("q%d" % n for n in never) or "none"))
    for k, why in sorted(skipped.items(), key=lambda kv: str(kv[0])):
        print("  skipped %s: %s" % (k, why))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
