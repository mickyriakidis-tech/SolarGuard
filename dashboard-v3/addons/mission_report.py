"""
ADDITION 7: mission report as a PDF
Files: solarguard_data/addons/files/SolarGuard_report_<date>.pdf

Made without any extra package.
"""
from datetime import datetime, timezone

TITLE = "Mission report"
VERSION = 1
W, H, LEFT, RIGHT = 595, 842, 50, 545
NAVY, BLUE, GREY, GREEN, AMBER, RED = (.03, .1, .2), (.1, .35, .7), (.4, .45, .5), (.05, .5, .3), (.7, .45, 0), (.75, .12, .15)
TONE = {"HIGH": GREEN, "NORMAL": GREEN, "MEDIUM": AMBER, "LIMITED": AMBER, "LOW": RED, "INVALID": RED, "PROTECTIVE": RED}
# Helvetica letter widths for characters 32 to 126, in 1/1000 of the font size
WIDTHS = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, *[556] * 10, 278, 278, 584, 584, 584, 556, 1015,
          667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611,
          278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278,
          556, 500, 722, 500, 500, 500, 334, 260, 334, 584]


def width(text, size):
    return sum(WIDTHS[ord(c) - 32] if 32 <= ord(c) < 127 else 556 for c in text) * size / 1000 * 1.04


class PDF:
    def __init__(self):
        self.pages, self.y = [], 0
        self.new_page()

    def new_page(self):
        self.pages.append([])
        self.y = 60

    def add(self, code):
        self.pages[-1].append(code)

    def text(self, x, y, text, size=10.5, bold=False, color=NAVY):
        raw = str(text).replace("\u2212", "-").encode("cp1252", "replace")
        raw = raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)").decode("latin-1")
        self.add("BT /F{} {} Tf {:.2f} {:.2f} {:.2f} rg {:.1f} {:.1f} Td ({}) Tj ET".format(2 if bold else 1, size, *color, x, H - y, raw))

    def line(self, points, color=GREY, w=.6, dash=""):
        self.add("{:.2f} {:.2f} {:.2f} RG {} w [{}] 0 d ".format(*color, w, dash) + " ".join(
            f"{x:.1f} {H - y:.1f} {'l' if i else 'm'}" for i, (x, y) in enumerate(points)) + " S")

    def room(self, need):
        if self.y + need > H - 60:
            self.new_page()

    def heading(self, text):
        self.room(60)
        self.y += 16
        self.text(LEFT, self.y, text, 13, True, BLUE)
        self.line([(LEFT, self.y + 5), (RIGHT, self.y + 5)])
        self.y += 21

    def paragraph(self, text, x=LEFT, color=NAVY):
        line = ""
        for word in str(text).split() + [None]:
            if word is None or width(line + " " + word, 10.5) > RIGHT - x:
                self.room(16)
                self.text(x, self.y, line, color=color)
                self.y += 14.5
                line = word or ""
            else:
                line = (line + " " + word).strip()

    def row(self, label, value, color=NAVY):
        self.room(16)
        self.text(LEFT, self.y, label, color=GREY)
        self.text(LEFT + 210, self.y, value, bold=True, color=color)
        self.y += 15.5

    def chart(self, series, low, high, marks, height=130):
        self.room(height + 30)
        top, x0 = self.y, LEFT + 34
        px = lambda i, n: x0 + (RIGHT - x0) * i / max(n - 1, 1)
        py = lambda v: top + height * (high - v) / (high - low)
        for v in marks:
            self.line([(x0, py(v)), (RIGHT, py(v))], (.85, .87, .9))
            self.text(LEFT, py(v) + 3, f"{v:.0f}", 9, color=GREY)
        for data, color, dash in series:
            self.line([(px(i, len(data)), py(v)) for i, v in enumerate(data)], color, 1.4, dash)
        for h in (0, 6, 12, 18, 24):
            self.text(px(h, 25) - 8, top + height + 13, f"+{h} h", 9, color=GREY)
        self.y += height + 28

    def save(self, title):
        n = len(self.pages)
        objects = ["<< /Type /Catalog /Pages 2 0 R >>",
                   f"<< /Type /Pages /Count {n} /Kids [{' '.join(f'{5 + 2 * i} 0 R' for i in range(n))}] >>",
                   "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
                   "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
        for i in range(n):
            self.pages[i].append("BT /F1 9 Tf .4 .45 .5 rg {} 32 Td (SolarGuard research prototype. Not for operational use. Page {} of {}) Tj ET".format(LEFT, i + 1, n))
            body = "\n".join(self.pages[i])
            objects += [f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {6 + 2 * i} 0 R >>",
                        f"<< /Length {len(body.encode('latin-1'))} >>\nstream\n{body}\nendstream"]
        objects.append(f"<< /Title ({title}) >>")
        out, offsets = b"%PDF-1.4\n", []
        for i, body in enumerate(objects):
            offsets.append(len(out))
            out += f"{i + 1} 0 obj\n{body}\nendobj\n".encode("latin-1")
        start = len(out)
        out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode() + "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
        return out + f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R /Info {len(objects)} 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()


def make(sg, state):
    now, D, f = datetime.now(timezone.utc), sg.evaluate(state), sg.fmt
    X, extra, live = sg.TRAINER.results, sg.ADDONS.data, bool(state.get("live"))
    p = PDF()
    p.text(LEFT, p.y, "SolarGuard mission report", 22, True)
    p.y += 20
    p.text(LEFT, p.y, now.strftime("%d %B %Y, %H:%M UTC"), color=GREY)
    p.y += 15
    p.text(LEFT, p.y, "Inputs: live NOAA measurements. The spacecraft is simulated." if live else
           f"Inputs: SIMULATED ({state.get('name', 'custom')}). These are not measurements.", bold=not live, color=GREY if live else RED)
    p.y += 6
    p.heading("Decision")
    p.row("Suggested mode", D["mode"], TONE[D["mode"]])
    p.row("Evidence confidence", D["conf"], TONE[D["conf"]])
    p.row("Risk score", "Withheld" if D["risk"] is None else f"{D['risk']:.1f} of 100")
    p.row("Human review", "Required" if D["review"] else "Not required")
    p.y += 3
    for _, reason in D["why"]:
        p.paragraph("- " + reason)
    p.heading("Space weather")
    for label, value in (("Solar wind speed", f(D["v"], 0, "km/s")), ("Density", f(D["n"], 1, "/cm3")), ("IMF Bz", f(D["bz"], 1, "nT")),
                         ("Total field Bt", f(D["bt"], 1, "nT")), ("Kp" if D["kpMeasured"] else "Kp, estimated", f(D["K"], 1)), ("Dst", f(D["dst"], 0, "nT"))):
        p.row(label, value)
    p.heading("Dst forecast, next 24 hours")
    if D["F"]:
        m, h = D["F"]["mean"], D["F"]["half"]
        lo, hi = [a - b for a, b in zip(m, h)], [a + b for a, b in zip(m, h)]
        step = next(s for s in (10, 20, 25, 50, 100, 200, 500) if (max(hi) - min(lo)) / s <= 6 or s == 500)
        low, high = step * int(min(lo) // step), step * int(max(hi) // step + 1)
        p.chart([(lo, (.6, .75, .9), "3 3"), (hi, (.6, .75, .9), "3 3"), (m, BLUE, "")], low, high, range(low, high + 1, step))
        p.paragraph("Dst in nT, average of two physics equations. The dashed lines are a rough range. This is an estimate, not a confirmed event.", color=GREY)
    else:
        p.paragraph("No forecast: speed, density, Bz or Dst is missing.")
    p.heading("Digital Twin (hypothetical spacecraft)")
    p.row("Battery now", f"{D['twin']['energy'][0]:.0f}%")
    p.row("After 12 steps", f"{D['twin']['energy'][-1]:.0f}%")
    if X:
        p.heading("Model performance, Dst three hours ahead")
        p.paragraph(f"Tested on {X['n'][2]:,} hours of " + ("NASA OMNI measurements." if X["real"] else "SYNTHETIC data, which says nothing about real skill."))
        p.y += 4
        for name, q in X["models"].items():
            p.row(name, f"RMSE {q['rmse']:.1f} nT" + ("" if q["storm"] is None else f", storm hours {q['storm']:.1f} nT"))
    journal, cme = extra("forecast_journal"), extra("cme_catalog")
    if journal and journal.get("scored"):
        p.heading("Live forecast journal")
        p.row("Scored forecasts", str(journal["scored"]))
        p.row("Hybrid RMSE", f"{journal['rmse']['Hybrid']:.1f} nT")
    if cme:
        aimed = [c for c in cme["recent"] if c["arrival"] and c["arrival"] > now.isoformat()][:4]
        p.heading("CMEs that may reach Earth (NASA DONKI)")
        for c in aimed:
            p.row(c["start"][:16].replace("T", " "), f"{c['speed']:.0f} km/s, model arrival {c['arrival'][:16].replace('T', ' ')} UTC")
        if not aimed:
            p.paragraph("None expected from the CMEs of the last 30 days.")
    p.heading("Limits")
    p.paragraph("The risk limits are design choices and have not been validated against spacecraft anomalies. All spacecraft values are hypothetical. "
                "SolarGuard is an independent project that uses open data from NASA and NOAA. It is not endorsed by them.")
    p.heading("Human review")
    p.y += 18
    for label in ("Decision", "Name", "Date"):
        p.room(30)
        p.text(LEFT, p.y, label, color=GREY)
        p.line([(LEFT + 70, p.y + 2), (LEFT + 300, p.y + 2)])
        p.y += 27
    return p.save("SolarGuard mission report")


def create(sg, args):
    state = args.get("state") if isinstance(args.get("state"), dict) else {}
    name = f"SolarGuard_report_{datetime.now(timezone.utc):%Y%m%d_%H%M%S}.pdf"
    (sg.ADDONS.files / name).write_bytes(make(sg, state))
    sg.log("Report saved: " + name)
    return listing(sg)


def listing(sg, args=None):
    files = sorted(sg.ADDONS.files.glob("SolarGuard_report_*.pdf"), reverse=True)
    return {"files": [q.name for q in files[:20]], "folder": str(sg.ADDONS.files)}


ACTIONS = {"create": create, "list": listing}


def check(sg):
    data = make(sg, dict(sg.SCENARIOS["sensor"]))
    return [["The PDF report can be made with missing data", data.startswith(b"%PDF") and data.rstrip().endswith(b"%%EOF")]]
