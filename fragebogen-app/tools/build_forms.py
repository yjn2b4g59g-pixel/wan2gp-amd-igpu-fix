#!/usr/bin/env python3
"""
Liest die PDFs in ../pdfs aus (Formularfelder bzw. Positionen von Kästchen/Zahlen)
und erzeugt ../forms-data.js mit allen Fragebögen (Texte + PDF-Zuordnung).

Aufruf:  python3 tools/build_forms.py
Benötigt: pypdf, pdfplumber
"""
import collections
import json
import os
import re

import pdfplumber
from pypdf import PdfReader

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PDFS = os.path.join(ROOT, "pdfs")


# ---------------------------------------------------------------- Helfer
def widgets(pdf_name):
    """Alle Formularfelder (Widgets) mit vollem Feldnamen, Seite, Rechteck."""
    r = PdfReader(os.path.join(PDFS, pdf_name))
    out = []
    for pi, page in enumerate(r.pages):
        for a in page.get("/Annots", []) or []:
            a = a.get_object()
            if a.get("/Subtype") != "/Widget":
                continue
            parts, node, ft = [], a, None
            while node is not None:
                if "/T" in node:
                    parts.append(str(node["/T"]))
                ft = ft or node.get("/FT")
                node = node["/Parent"].get_object() if "/Parent" in node else None
            rect = [float(x) for x in a["/Rect"]]
            out.append(dict(page=pi, name=".".join(reversed(parts)), ft=str(ft),
                            x=rect[0], y=rect[1], x2=rect[2], y2=rect[3]))
    return out


def rows_of(ws, tol=5):
    """Checkboxen zu Zeilen gruppieren: seitenweise von oben nach unten, links nach rechts."""
    rows = []
    for pi in sorted({w["page"] for w in ws}):
        pw = sorted([w for w in ws if w["page"] == pi], key=lambda w: -w["y"])
        cur = []
        for w in pw:
            if cur and abs(w["y"] - cur[0]["y"]) > tol:
                rows.append(sorted(cur, key=lambda c: c["x"]))
                cur = []
            cur.append(w)
        if cur:
            rows.append(sorted(cur, key=lambda c: c["x"]))
    return rows


def C(name):
    return ["c", name]


def T(name, multi=False):
    return ["t", name, 1] if multi else ["t", name]


def opt(v, label, ops=None, extra=None):
    d = {"v": v, "label": label}
    if ops:
        d["ops"] = ops
    if extra:
        d["extra"] = extra
    return d


def scale_opts(labels, start=0, ops_rows=None):
    return [opt(str(start + i), l) for i, l in enumerate(labels)]


def with_ops(opts, ops):
    return [dict(o, ops=ops[i]) for i, o in enumerate(opts)]


# ---------------------------------------------------------------- BAI
def build_bai():
    ws = [w for w in widgets("bai.pdf") if w["ft"] == "/Btn"]
    rows = rows_of(ws)
    assert len(rows) == 21 and all(len(r) == 4 for r in rows), [len(r) for r in rows]
    items_txt = [
        "Taubheit oder Kribbeln", "Hitzegefühl", "Weiche Knie oder Beine",
        "Unfähig, mich zu entspannen", "Befürchtung des Schlimmsten",
        "Schwindlig oder benommen", "Herzrasen oder Herzklopfen",
        "Wacklig oder schwankend", "Schrecken", "Nervös", "Erstickungsgefühle",
        "Zitternde Hände", "Zittrig", "Angst, Kontrolle zu verlieren",
        "Atembeschwerden", "Angst zu sterben", "Furchtsam",
        "Magen- und Darmbeschwerden", "Schwächegefühl", "Glühendes Gesicht",
        "Schwitzen (nicht wegen Hitze)",
    ]
    scale = [("0", "Überhaupt nicht", ""), ("1", "Wenig", "stört mich nicht sehr"),
             ("2", "Mittel", "unangenehm, aber erträglich"), ("3", "Stark", "kaum auszuhalten")]
    items = []
    for i, t in enumerate(items_txt):
        items.append({"id": f"q{i+1}", "text": t, "type": "single",
                      "opts": [opt(v, l, [C(rows[i][j]["name"])]) | ({"sub": s} if s else {})
                               for j, (v, l, s) in enumerate(scale)]})
    return {
        "id": "bai", "title": "BAI – Beck-Angst-Inventar", "short": "BAI", "group": "Angst",
        "pdf": "pdfs/bai.pdf", "file": "BAI_Angst",
        "minutes": 3,
        "intro": "Hier steht eine Liste von Empfindungen, die vorkommen können, wenn man ängstlich ist. "
                 "Wie sehr haben Sie diese in der letzten Woche, einschließlich heute, belastet?",
        "items": items,
        "header": [{"k": "datum", "ops": [T("Text1")]}, {"k": "name", "ops": [T("Text3")]},
                   {"k": "alter", "ops": [T("Text4")]}],
    }


# ---------------------------------------------------------------- BDI-II
BDI = """
Traurigkeit
0 Ich bin nicht traurig.
1 Ich bin oft traurig.
2 Ich bin ständig traurig.
3 Ich bin so traurig oder unglücklich, dass ich es nicht aushalte.
Pessimismus
0 Ich sehe nicht mutlos in die Zukunft.
1 Ich sehe mutloser in die Zukunft als sonst.
2 Ich bin mutlos und erwarte nicht, dass meine Situation besser wird.
3 Ich glaube, dass meine Zukunft hoffnungslos ist und nur noch schlechter wird.
Versagensgefühle
0 Ich fühle mich nicht als Versager.
1 Ich habe häufiger Versagensgefühle.
2 Wenn ich zurückblicke, sehe ich eine Menge Fehlschläge.
3 Ich habe das Gefühl, als Mensch ein völliger Versager zu sein.
Verlust von Freude
0 Ich kann die Dinge genauso gut genießen wie früher.
1 Ich kann die Dinge nicht mehr so genießen wie früher.
2 Dinge, die mir früher Freude gemacht haben, kann ich kaum mehr genießen.
3 Dinge, die mir früher Freude gemacht haben, kann ich überhaupt nicht mehr genießen.
Schuldgefühle
0 Ich habe keine besonderen Schuldgefühle.
1 Ich habe oft Schuldgefühle wegen Dingen, die ich getan habe oder hätte tun sollen.
2 Ich habe die meiste Zeit Schuldgefühle.
3 Ich habe ständig Schuldgefühle.
Bestrafungsgefühle
0 Ich habe nicht das Gefühl, für etwas bestraft zu sein.
1 Ich habe das Gefühl, vielleicht bestraft zu werden.
2 Ich erwarte, bestraft zu werden.
3 Ich habe das Gefühl, bestraft zu sein.
Selbstablehnung
0 Ich halte von mir genauso viel wie immer.
1 Ich habe Vertrauen in mich verloren.
2 Ich bin von mir enttäuscht.
3 Ich lehne mich völlig ab.
Selbstvorwürfe
0 Ich kritisiere oder tadle mich nicht mehr als sonst.
1 Ich bin mir gegenüber kritischer als sonst.
2 Ich kritisiere mich für all meine Mängel.
3 Ich gebe mir die Schuld für alles Schlimme, was passiert.
Selbstmordgedanken
0 Ich denke nicht daran, mir etwas anzutun.
1 Ich denke manchmal an Selbstmord, aber ich würde es nicht tun.
2 Ich möchte mich am liebsten umbringen.
3 Ich würde mich umbringen, wenn ich die Gelegenheit dazu hätte.
Weinen
0 Ich weine nicht öfter als früher.
1 Ich weine jetzt mehr als früher.
2 Ich weine beim geringsten Anlass.
3 Ich möchte gerne weinen, aber ich kann nicht.
Unruhe
0 Ich bin nicht unruhiger als sonst.
1 Ich bin unruhiger als sonst.
2 Ich bin so unruhig, dass es mir schwerfällt, still zu sitzen.
3 Ich bin so unruhig, dass ich mich ständig bewegen oder etwas tun muss.
Interessenverlust
0 Ich habe das Interesse an den anderen Menschen oder an Tätigkeiten nicht verloren.
1 Ich habe weniger Interesse an anderen Menschen oder an Dingen als sonst.
2 Ich habe das Interesse an anderen Menschen oder Dingen zum größten Teil verloren.
3 Es fällt mir schwer, mich überhaupt für irgend etwas zu interessieren.
Entschlussunfähigkeit
0 Ich bin so entschlussfreudig wie immer.
1 Es fällt mir schwerer als sonst, Entscheidungen zu treffen.
2 Es fällt mir sehr viel schwerer als sonst, Entscheidungen zu treffen.
3 Ich habe Mühe, überhaupt Entscheidungen zu treffen.
Wertlosigkeit
0 Ich fühle mich nicht wertlos.
1 Ich halte mich für weniger wertvoll und nützlich als sonst.
2 Verglichen mit anderen Menschen fühle ich mich viel weniger wert.
3 Ich fühle mich völlig wertlos.
Energieverlust
0 Ich habe so viel Energie wie immer.
1 Ich habe weniger Energie als sonst.
2 Ich habe so wenig Energie, dass ich kaum noch etwas schaffe.
3 Ich habe keine Energie mehr, um überhaupt noch etwas zu tun.
Veränderung der Schlafgewohnheiten
0 Meine Schlafgewohnheiten haben sich nicht verändert.
1a Ich schlafe etwas mehr als sonst.
1b Ich schlafe etwas weniger als sonst.
2a Ich schlafe viel mehr als sonst.
2b Ich schlafe viel weniger als sonst.
3a Ich schlafe fast den ganzen Tag.
3b Ich wache 1-2 Stunden früher auf als gewöhnlich und kann dann nicht mehr einschlafen.
Reizbarkeit
0 Ich bin nicht reizbarer als sonst.
1 Ich bin reizbarer als sonst.
2 Ich bin viel reizbarer als sonst.
3 Ich fühle mich dauernd gereizt.
Veränderungen des Appetits
0 Mein Appetit hat sich nicht verändert.
1a Mein Appetit ist etwas schlechter als sonst.
1b Mein Appetit ist etwas größer als sonst.
2a Mein Appetit ist viel schlechter als sonst.
2b Mein Appetit ist viel größer als sonst.
3a Ich habe überhaupt keinen Appetit.
3b Ich habe ständig Heißhunger.
Konzentrationsschwierigkeiten
0 Ich kann mich so gut konzentrieren wie immer.
1 Ich kann mich nicht mehr so gut konzentrieren wie sonst.
2 Es fällt mir schwer, mich längere Zeit auf irgend etwas zu konzentrieren.
3 Ich kann mich überhaupt nicht mehr konzentrieren.
Ermüdung oder Erschöpfung
0 Ich fühle mich nicht müder oder erschöpfter als sonst.
1 Ich werde schneller müde oder erschöpft als sonst.
2 Für viele Dinge, die ich üblicherweise tue, bin ich zu müde oder erschöpft.
3 Ich bin so müde oder erschöpft, dass ich fast nichts mehr tun kann.
Verlust an sexuellem Interesse
0 Mein Interesse an Sexualität hat sich in letzter Zeit nicht verändert.
1 Ich interessiere mich weniger für Sexualität als früher.
2 Ich interessiere mich jetzt viel weniger für Sexualität als früher.
3 Ich habe das Interesse an Sexualität völlig verloren.
"""


def build_bdi():
    ws = widgets("bdi2.pdf")
    btn = [w for w in ws if w["ft"] == "/Btn"]
    # Reihenfolge: Seite, dann von oben nach unten
    btn.sort(key=lambda w: (w["page"], -w["y"]))
    assert len(btn) == 90, len(btn)
    groups, cur = [], None
    for line in BDI.strip().splitlines():
        m = re.match(r"^([0-3][ab]?) (.+)$", line)
        if m:
            cur["opts"].append((m.group(1), m.group(2)))
        else:
            cur = {"title": line, "opts": []}
            groups.append(cur)
    assert len(groups) == 21 and sum(len(g["opts"]) for g in groups) == 90
    items, k = [], 0
    for gi, g in enumerate(groups):
        os_ = []
        for v, t in g["opts"]:
            os_.append(opt(v, t, [C(btn[k]["name"])]))
            k += 1
        items.append({"id": f"q{gi+1}", "title": g["title"], "text": "", "type": "single", "opts": os_,
                      "sensitive": gi + 1 == 9})
    txt = {w["name"]: w for w in ws if w["ft"] == "/Tx"}
    by_x = sorted(txt.values(), key=lambda w: w["x"])
    return {
        "id": "bdi2", "title": "BDI-II – Beck-Depressions-Inventar", "short": "BDI-II", "group": "Depression",
        "pdf": "pdfs/bdi2.pdf", "file": "BDI-II_Depression", "minutes": 5,
        "intro": "21 Gruppen von Aussagen. Wähle in jeder Gruppe die Aussage, die am besten beschreibt, "
                 "wie du dich in den letzten zwei Wochen, einschließlich heute, gefühlt hast. "
                 "Wenn mehrere gleich gut passen, nimm die mit der höheren Zahl.",
        "items": items,
        "header": [{"k": "name", "ops": [T(by_x[0]["name"])]}, {"k": "alter", "ops": [T(by_x[1]["name"])]},
                   {"k": "gtext", "ops": [["t", by_x[2]["name"], 0, 7]]}, {"k": "datum", "ops": [T(by_x[3]["name"])]}],
    }


# ---------------------------------------------------------------- Angsterfassung
def build_angst():
    ws = widgets("angst.pdf")
    btn = sorted([w for w in ws if w["ft"] == "/Btn"], key=lambda w: (-round(w["y"] / 20), w["x"]))
    txt = [w for w in ws if w["ft"] == "/Tx"]
    # Beispiel-Felder: groß (Höhe > 30)
    big = sorted([w for w in txt if w["y2"] - w["y"] > 30], key=lambda w: -w["y"])
    head = [w for w in txt if w["y2"] - w["y"] <= 30]
    assert len(big) == 7 and len(head) == 4 and len(btn) == 14, (len(big), len(head), len(btn))
    q = [
        "Hatten Sie jemals in Ihrem Leben einen Angstanfall, bei dem Sie ganz plötzlich in panischen Schrecken gerieten oder starke Angst hatten?",
        "Hatten Sie jemals Angst, allein das Haus zu verlassen, sich in einer Menschenmenge zu befinden, in einer Schlange anzustehen oder mit dem Zug oder Bus zu fahren?",
        "Hatten Sie schon einmal Angst davor oder war es Ihnen unangenehm, in Gegenwart anderer Menschen zu sprechen, zu essen oder zu schreiben?",
        "Gibt es noch andere Dinge, vor denen Sie besonders Angst haben, wie z. B. in einem Flugzeug zu sitzen, Blut zu sehen, sich in geschlossenen Räumen aufzuhalten, vor bestimmten Tieren oder vor Höhen?",
        "Haben Sie jemals unter Gedanken gelitten, die unsinnig waren und immer wieder kamen, auch wenn Sie es gar nicht wollten?",
        "Ist es schon einmal vorgekommen, dass Sie bestimmte Dinge immer und immer wieder tun mussten, wie z. B. sich immer wieder die Hände zu waschen oder etwas mehrmals zu kontrollieren, um sicherzugehen, dass Sie es richtig gemacht haben?",
        "Waren Sie in den letzten 6 Monaten besonders nervös und ängstlich?",
    ]
    items = []
    for i, t in enumerate(q):
        ja, nein = btn[2 * i], btn[2 * i + 1]
        assert ja["x"] < nein["x"]
        items.append({"id": f"q{i+1}", "text": t, "type": "single",
                      "opts": [opt("ja", "Ja", [C(ja["name"])],
                                   extra={"label": "Wenn ja, Beispiel (optional)", "ops": [T(big[i]["name"], True)],
                                          "multiline": True}),
                               opt("nein", "Nein", [C(nein["name"])])]})
    hb = sorted(head, key=lambda w: (-round(w["y"] / 10), w["x"]))
    # Zeile 1: Name | Vorname, Zeile 2: Datum | Alter
    return {
        "id": "angst", "title": "Fragen zur Angsterfassung", "short": "Angsterfassung", "group": "Angst",
        "pdf": "pdfs/angst.pdf", "file": "Angsterfassung", "minutes": 3,
        "intro": "Sieben kurze Fragen zu Ängsten. Bei „Ja“ kannst du ein Beispiel dazuschreiben.",
        "items": items,
        "header": [{"k": "nachname", "ops": [T(hb[0]["name"])]}, {"k": "vorname", "ops": [T(hb[1]["name"])]},
                   {"k": "datum", "ops": [T(hb[2]["name"])]}, {"k": "alter", "ops": [T(hb[3]["name"])]}],
    }


# ---------------------------------------------------------------- HEALTH-49
def build_health():
    ws = widgets("health49.pdf")
    btn = [w for w in ws if w["ft"] == "/Btn"]
    rows = rows_of(btn)
    assert len(rows) == 49 and all(len(r) == 5 for r in rows), (len(rows), [len(r) for r in rows])
    BEL = ["nicht", "wenig", "mittel", "ziemlich", "sehr"]
    HAEUF = ["nie", "selten", "gelegentlich", "oft", "immer"]
    STIMMT = ["stimmt nicht", "stimmt wenig", "stimmt mittelmäßig", "stimmt ziemlich", "stimmt sehr"]
    sections = [
        ("A", "Beschwerden", "Wie sehr litten Sie in den letzten zwei Wochen unter …?", BEL, [
            "Angst oder Furcht, alleine aus dem Haus zu gehen", "Niedergeschlagenheit oder Traurigkeit",
            "Rückenschmerzen", "dem Gefühl, wertlos zu sein",
            "Angst oder Furcht, sich in größere Menschenmengen zu begeben", "Schuldgefühlen oder Selbstvorwürfen",
            "Bauchschmerzen oder Verdauungsproblemen",
            "Gedanken, dass Sie lieber tot wären oder Ihr Leben beenden möchten",
            "einem Schwächegefühl in einzelnen Körperteilen",
            "Angst oder Furcht vor offenen Plätzen oder auf die Straße zu gehen",
            "fehlendem Interesse und geringer Freude an Ihren Tätigkeiten",
            "einem Gefühl von Schwere in den Armen und Beinen", "Schmerzen in Muskeln oder Gelenken",
            "einem Gefühl der Hoffnungslosigkeit", "Kopfschmerzen oder Gesichtsschmerzen",
            "Angst oder Furcht vor Fahrten in Bus, Straßenbahn, U-Bahn oder Zug",
            "Taubheit oder Kribbeln in einzelnen Körperteilen",
            "Angst oder Furcht vor geschlossenen Räumen (z.B. Fahrstuhl, Tunnel, Kino)"]),
        ("B", "Wohlbefinden", "Wie oft haben Sie sich in den letzten zwei Wochen so gefühlt?", HAEUF, [
            "Ich fühle mich gelöst", "Ich fühle mich wohl", "Ich bin entspannt", "Ich fühle mich ausgeruht",
            "Ich kann genießen"]),
        ("C", "Kontakt mit anderen Menschen",
         "Wie sehr litten Sie in den letzten zwei Wochen …? (Probleme im Kontakt mit anderen Menschen)", BEL, [
            "unter Schwierigkeiten, anderen Menschen Ihre Gefühle zu zeigen",
            "unter der mangelnden Fähigkeit, anderen gegenüber bestimmt aufzutreten, wenn es die Lage erfordert",
            "unter Schwierigkeiten, Ihre wichtigen Anliegen anderen gegenüber durchzusetzen",
            "unter Schwierigkeiten, andere wissen zu lassen, dass Sie wütend sind",
            "unter Schwierigkeiten, jemandem zu sagen, dass er Sie nicht weiter belästigen soll",
            "darunter, dass Sie sich zu sehr von anderen ausnutzen lassen",
            "unter der Angst, etwas Falsches zu sagen oder zu tun"]),
        ("D", "Bewältigung", "Trotz meiner Beschwerden bin ich in den letzten zwei Wochen in der Lage …", STIMMT, [
            "mit meinen Schwierigkeiten und Problemen gut umzugehen",
            "meine persönlichen Ziele, die ich mir setze, zu erreichen", "schwierige Probleme zu lösen",
            "einen normalen Lebensstil aufrechtzuerhalten", "mir neue Fertigkeiten und Kompetenzen anzueignen"]),
        ("E", "Beeinträchtigung",
         "Beeinträchtigungen in Beruf, Haushalt, Freizeit oder sozialen Beziehungen aufgrund von seelischen oder körperlichen Beschwerden in den letzten zwei Wochen.", None, [
            ("Wie oft hatten Sie Schwierigkeiten bei der Arbeit oder anderen alltäglichen Tätigkeiten? – Ich habe weniger geschafft als ich wollte", HAEUF),
            ("Wie oft hatten Sie Schwierigkeiten bei der Arbeit oder anderen alltäglichen Tätigkeiten? – Ich konnte nicht so sorgfältig wie üblich arbeiten", HAEUF),
            ("Wie sehr waren Ihre normalen Kontakte zu Familienangehörigen, Freunden, Nachbarn oder zum Bekanntenkreis beeinträchtigt?", BEL),
            ("Wie stark waren Sie darin beeinträchtigt, sich selbst zu versorgen (z.B. Einkaufen, Waschen, Kochen)?", BEL),
            ("Wie oft waren Sie in Ihrer Freizeit beeinträchtigt? – Ich konnte nicht so lange wie gewohnt meinen Freizeitbeschäftigungen und Hobbys nachgehen", HAEUF),
            ("Wie oft waren Sie in Ihrer Freizeit beeinträchtigt? – Ich konnte nicht meinen gewohnten Freizeitbeschäftigungen und Hobbys nachgehen", HAEUF)]),
        ("F", "Menschen, die Ihnen nahe stehen",
         "Wie häufig von den Menschen, die Ihnen nahe stehen, jemand …?", HAEUF, [
            "Ihre Schwierigkeiten und Probleme herunter spielt", "für Sie da ist, wenn Sie ihn/sie brauchen",
            "sich unbehaglich zu fühlen scheint, wenn er/sie mit Ihnen über Ihre Probleme spricht",
            "wichtige Entscheidungen mit Ihnen bespricht", "mehr von Ihnen erwartet, als Sie leisten können",
            "Sie aufmuntert oder tröstet", "sich ärgert, wenn Sie seinen/ihren Rat nicht annehmen",
            "einen Teil seiner/ihrer Zeit oder Energie opfert, um etwas für Sie zu erledigen"]),
    ]
    items, n = [], 0
    for sid, stitle, prompt, scale, texts in sections:
        for j, t in enumerate(texts):
            sc = scale
            if isinstance(t, tuple):
                t, sc = t
            row = rows[n]
            items.append({"id": f"{sid}{j+1}", "section": f"{sid} · {stitle}", "prompt": prompt, "text": t,
                          "type": "single", "sensitive": (sid == "A" and j == 7),
                          "opts": [opt(str(k), sc[k], [C(row[k]["name"])]) for k in range(5)]})
            n += 1
    txt = sorted([w for w in ws if w["ft"] == "/Tx"], key=lambda w: -w["y"])
    return {
        "id": "health49", "title": "HEALTH-49 – Hamburger Module", "short": "HEALTH-49", "group": "Gesundheit",
        "pdf": "pdfs/health49.pdf", "file": "HEALTH-49_Gesundheit", "minutes": 8,
        "intro": "49 Aussagen in sechs Teilen (A–F) zu Beschwerden, Wohlbefinden, Kontakt zu anderen, "
                 "Bewältigung, Beeinträchtigung und Unterstützung. Alles bezieht sich auf die letzten zwei Wochen.",
        "items": items,
        "header": [{"k": "name", "ops": [T(txt[0]["name"])]}, {"k": "datum", "ops": [T(txt[1]["name"])]}],
    }


# ---------------------------------------------------------------- PCL-5 / CTQ (Zahlen einkreisen)
def digit_rows(pdf_name, xmin, digits):
    out = []
    with pdfplumber.open(os.path.join(PDFS, pdf_name)) as pdf:
        for pi, p in enumerate(pdf.pages):
            d = [c for c in p.chars if c["text"] in digits and c["x0"] > xmin]
            rows = collections.defaultdict(list)
            for c in d:
                rows[round(c["top"] / 3)].append(c)
            for k, v in sorted(rows.items()):
                v = sorted(v, key=lambda c: c["x0"])
                if len(v) == 5 and [c["text"] for c in v] == list(digits):
                    out.append((pi, v))
    return out


def circ(pi, c, rx=7.5, ry=8.5):
    cx = (c["x0"] + c["x1"]) / 2
    cy = (c["top"] + c["bottom"]) / 2
    return ["o", pi, round(cx, 1), round(cy, 1), rx, ry]


PCL = [
    "Wiederholte, beunruhigende und ungewollte Erinnerungen an das belastende Erlebnis?",
    "Wiederholte, beunruhigende Träume von dem belastenden Erlebnis?",
    "Sich plötzlich fühlen oder sich verhalten, als ob das belastende Erlebnis tatsächlich wieder stattfinden würde (als ob Sie tatsächlich wieder dort wären und es wiedererleben würden)?",
    "Sich emotional sehr belastet fühlen, wenn Sie etwas an das Erlebnis erinnert hat?",
    "Starke körperliche Reaktionen, wenn Sie etwas an das belastende Erlebnis erinnert hat (z.B. Herzklopfen, Schwierigkeiten beim Atmen, schwitzen)?",
    "Vermeidung von Erinnerungen, Gedanken oder Gefühlen in Bezug auf das belastende Erlebnis?",
    "Vermeidung äußerer Auslöser für Erinnerungen an das belastende Erlebnis (z.B. Personen, Plätze, Gespräche, Aktivitäten, Gegenstände oder Situationen)?",
    "Schwierigkeiten, sich an wichtige Teile des belastenden Erlebnisses zu erinnern?",
    "Starke negative Überzeugungen über sich selbst, andere Menschen oder die Welt (z.B. Gedanken wie: Ich bin schlecht, mit mir stimmt ernsthaft etwas nicht, man kann niemandem vertrauen, die Welt ist absolut gefährlich)?",
    "Sich selbst oder jemand anderem Vorwürfe machen in Bezug auf das belastende Erlebnis oder was danach passiert ist?",
    "Starke negative Gefühle, wie zum Beispiel Angst, Schrecken, Ärger, Schuld oder Scham?",
    "Verlust von Interesse an Aktivitäten, die Ihnen früher Spaß gemacht haben?",
    "Sich von anderen Menschen entfernt oder wie abgeschnitten fühlen?",
    "Schwierigkeiten, positive Gefühle zu erleben (z.B. keine Freude empfinden können oder keine liebevollen Gefühle haben können gegenüber Menschen, die Ihnen nahestehen)?",
    "Reizbares Verhalten, Wutausbrüche oder aggressives Verhalten?",
    "Zu viele Risiken eingehen oder Dinge tun, die Ihnen Schaden zufügen könnten?",
    "In erhöhter Alarmbereitschaft, wachsam oder auf der Hut sein?",
    "Sich nervös oder schreckhaft fühlen?",
    "Konzentrationsschwierigkeiten?",
    "Schwierigkeiten, ein- oder durchzuschlafen?",
]


def build_pcl():
    rows = digit_rows("pcl5.pdf", 350, "01234")
    assert len(rows) == 20, len(rows)
    labels = ["überhaupt nicht", "ein wenig", "ziemlich", "stark", "sehr stark"]
    items = []
    for i, t in enumerate(PCL):
        pi, cs = rows[i]
        items.append({"id": f"q{i+1}", "text": t, "type": "single",
                      "opts": [opt(str(k), labels[k], [circ(pi, cs[k], 6.5, 7.5)]) for k in range(5)]})
    return {
        "id": "pcl5", "title": "PCL-5 – PTBS-Checkliste (LEC-5, Teil 3)", "short": "PCL-5", "group": "Trauma",
        "pdf": "pdfs/pcl5.pdf", "file": "PCL-5_Trauma", "minutes": 4,
        "intro": "Probleme, die Menschen manchmal nach einem sehr belastenden Erlebnis haben. "
                 "Denke dabei an dein schlimmstes Ereignis (aus dem LEC-5) und gib an, wie stark dich das "
                 "im letzten Monat belastet hat.",
        "prompt": "Im letzten Monat, wie sehr waren Sie belastet durch:",
        "items": items, "header": [],
    }


CTQ = [
    ("hatte ich nicht genug zu essen", 1), ("wußte ich, dass sich jemand um mich sorgte und mich beschützte.", 1),
    ("bezeichneten mich Personen aus meiner Familie als „dumm“, „faul“ oder „hässlich“.", 1),
    ("waren meine Eltern zu betrunken oder von anderen Drogen „high“, um für die Familie zu sorgen.", 1),
    ("gab es jemand in der Familie, der mir das Gefühl gab, wichtig und jemand Besonderes zu sein.", 1),
    ("musste ich dreckige Kleidung tragen.", 1), ("hatte ich das Gefühl, geliebt zu werden.", 1),
    ("glaubte ich, dass meine Eltern wünschten, ich wäre nie geboren.", 1),
    ("wurde ich von jemandem aus meiner Familie so stark geschlagen, dass ich zum Arzt oder ins Krankenhaus musste.", 1),
    ("gab es nichts, was ich an meiner Familie ändern wollte.", 1),
    ("schlugen mich Personen aus meiner Familie so stark, dass ich blaue Flecken oder Schrammen davontrug.", 1),
    ("wurde ich mit einem Gürtel, einem Stock, einem Riemen oder mit einem harten Gegenstand bestraft.", 1),
    ("gaben meine Familienangehörigen auf einander acht.", 1),
    ("sagten Personen aus meiner Familie verletzende oder beleidigende Dinge zu mir.", 1),
    ("Ich glaube, ich bin körperlich misshandelt worden, als ich aufwuchs.", 0),
    ("hatte ich eine perfekte Kindheit.", 1),
    ("wurde ich so stark geschlagen oder verprügelt, dass es jemandem (z.B. Lehrer, Nachbar oder Arzt) auffiel.", 1),
    ("hatte ich das Gefühl, es hasste mich jemand in meiner Familie.", 1),
    ("fühlten sich meine Familienangehörigen einander nah.", 1),
    ("versuchte jemand, mich sexuell zu berühren oder mich dazu zu bringen, sie oder ihn sexuell zu berühren.", 1),
    ("drohte mir jemand, mir weh zu tun oder Lügen über mich zu erzählen, wenn ich keine sexuellen Handlungen mit ihm oder ihr ausführen würde.", 1),
    ("hatte ich die beste Familie der Welt.", 1),
    ("versuchte jemand, mich dazu zu bringen, sexuelle Dinge zu tun oder bei sexuellen Dingen zuzusehen.", 1),
    ("belästigte mich jemand sexuell.", 1),
    ("Ich glaube, ich bin emotional (gefühlsmäßig) missbraucht worden, als ich aufwuchs.", 0),
    ("gab es jemanden, der mich zum Arzt brachte, wenn ich es brauchte.", 1),
    ("Ich glaube, ich bin sexuell missbraucht worden, als ich aufwuchs.", 0),
    ("war meine Familie mir eine Quelle der Unterstützung.", 1),
]


def build_ctq():
    rows = digit_rows("ctq.pdf", 250, "12345")
    assert len(rows) == 28, len(rows)
    labels = ["Überhaupt nicht", "Sehr selten", "Einige Male", "Häufig", "Sehr häufig"]
    items = []
    for i, (t, lead) in enumerate(CTQ):
        pi, cs = rows[i]
        d = {"id": f"q{i+1}", "text": t, "type": "single",
             "opts": [opt(str(k + 1), labels[k], [circ(pi, cs[k], 6.5, 8)]) for k in range(5)]}
        if lead:
            d["lead"] = "Als ich aufwuchs …"
        items.append(d)
    # Kopfzeile "Pat. Name: ___  Datum ___"
    with pdfplumber.open(os.path.join(PDFS, "ctq.pdf")) as pdf:
        p = pdf.pages[0]
        us = sorted([c for c in p.chars if c["text"] == "_" and c["top"] < 80], key=lambda c: c["x0"])
        g, cur = [], None
        for c in us:
            if cur and c["x0"] - cur["x1"] < 1.5:
                cur["x1"] = c["x1"]
            else:
                cur = {"x0": c["x0"], "x1": c["x1"], "bottom": c["bottom"]}
                g.append(cur)
        assert len(g) == 2, g
    name_g, date_g = g
    return {
        "id": "ctq", "title": "CTQ – Childhood Trauma Questionnaire", "short": "CTQ", "group": "Trauma",
        "pdf": "pdfs/ctq.pdf", "file": "CTQ_Trauma", "minutes": 6,
        "intro": "Fragen zu deinen Erfahrungen in Kindheit und Jugend. Auch wenn die Fragen sehr persönlich sind: "
                 "Antworte so ehrlich wie möglich, wie du die Situation rückblickend einschätzt. "
                 "Du kannst jederzeit pausieren.",
        "items": items,
        "header": [{"k": "name", "ops": [["s", 0, round(name_g["x0"] + 2, 1), [round(name_g["bottom"] - 3, 1)], 10, round(name_g["x1"] - name_g["x0"] - 4, 1)]]},
                   {"k": "datum", "ops": [["s", 0, round(date_g["x0"] + 2, 1), [round(date_g["bottom"] - 3, 1)], 10, round(date_g["x1"] - date_g["x0"] - 4, 1)]]}],
    }


# ---------------------------------------------------------------- PSSI
def build_pssi():
    path = os.path.join(PDFS, "pssi.pdf")
    items, glyph_rows = [], []
    with pdfplumber.open(path) as pdf:
        for pi, p in enumerate(pdf.pages):
            # Text: Aussagen nach Nummern sammeln (Zeilen links vom Kästchenbereich)
            words = [w for w in p.extract_words(keep_blank_chars=False, use_text_flow=False) if w["x0"] < 430]
            lines = collections.defaultdict(list)
            for w in words:
                lines[round(w["top"] / 3)].append(w)
            cur = None
            for k in sorted(lines):
                txt = " ".join(w["text"] for w in sorted(lines[k], key=lambda w: w["x0"]))
                m = re.match(r"^(\d{1,3})\.\s+(.*)$", txt)
                if m and 1 <= int(m.group(1)) <= 140:
                    cur = {"n": int(m.group(1)), "t": m.group(2)}
                    items.append(cur)
                elif cur and lines[k][0]["x0"] < 100 and not re.search(r"trifft|wiegend|sprochen|nicht zu|gar|etwas", txt) \
                        and not txt.startswith(("Fragebogen", "Geschlecht", "Untersuchungs", "In diesem", "Bitte", "für ", "„", "welche", "Sie persönlich", "mit der")):
                    cur["t"] += " " + txt
            gl = [c for c in p.chars if c["text"] == ""]
            rows = collections.defaultdict(list)
            for c in gl:
                rows[round(c["top"] / 4)].append(c)
            for k in sorted(rows):
                glyph_rows.append((pi, sorted(rows[k], key=lambda c: c["x0"])))
    for it in items:
        it["t"] = re.sub(r"\s*[.…]{2,}.*$", "", it["t"]).strip()
        it["t"] = re.sub(r"\s+", " ", it["t"])
        it["t"] = re.sub(r"([a-zäöüß])- (?=[a-zäöüß])", r"\1", it["t"])  # Zeilenumbruch-Trennstriche entfernen
        it["t"] = it["t"].replace("abruft", "abrupt")  # Tippfehler der Vorlage
    items.sort(key=lambda d: d["n"])
    assert [d["n"] for d in items] == list(range(1, 141)), [d["n"] for d in items][:20]
    # Geschlecht-Zeile (2 Kästchen) abtrennen
    assert len(glyph_rows[0][1]) == 2, glyph_rows[0]
    gender = glyph_rows.pop(0)
    assert len(glyph_rows) == 140 and all(len(r[1]) == 4 for r in glyph_rows), (len(glyph_rows), [len(r[1]) for r in glyph_rows][:20])

    def box(pi, c):
        # Mittelpunkt des Kästchens relativ zum Glyph (am Rasterbild gemessen)
        if c["x1"] - c["x0"] < 12:       # kleine Kästchen (Geschlecht)
            return ["x", pi, round(c["x0"] + 4.75, 1), round(c["top"] + 4.5, 1), 2.6]
        return ["x", pi, round(c["x0"] + 6.9, 1), round(c["top"] + 6.6, 1), 3.7]

    labels = ["trifft gar nicht zu", "trifft etwas zu", "trifft überwiegend zu", "trifft ausgesprochen zu"]
    out = []
    for i, it in enumerate(items):
        pi, cs = glyph_rows[i]
        out.append({"id": f"q{i+1}", "text": it["t"], "type": "single",
                    "opts": [opt(str(k), labels[k], [box(pi, cs[k])]) for k in range(4)]})
    # Kopfzeile: Unterstriche auf Seite 1 (Fragebogen-Nr., Name, Alter, Datum)
    with pdfplumber.open(path) as pdf:
        p = pdf.pages[0]
        us = sorted([c for c in p.chars if c["text"] == "_" and c["top"] < 200], key=lambda c: (round(c["top"] / 3), c["x0"]))
        g, cur = [], None
        for c in us:
            if cur and abs(c["top"] - cur["top"]) < 2 and c["x0"] - cur["x1"] < 1.5:
                cur["x1"] = c["x1"]
            else:
                cur = {"x0": c["x0"], "x1": c["x1"], "top": c["top"], "bottom": c["bottom"]}
                g.append(cur)
    assert len(g) == 4, g
    # Reihenfolge: Nr. (links oben), Name (rechts oben), Alter, Datum
    g.sort(key=lambda d: (round(d["top"] / 5), d["x0"]))
    nr, name, alter, datum = g

    def tx(grp, size=10):
        return ["s", 0, round(grp["x0"] + 2, 1), [round(grp["bottom"] - 3, 1)], size, round(grp["x1"] - grp["x0"] - 4, 1)]

    return {
        "id": "pssi", "title": "PSSI – Persönlichkeits-Stil- und Störungs-Inventar", "short": "PSSI",
        "group": "Persönlichkeit", "pdf": "pdfs/pssi.pdf", "file": "PSSI_Persoenlichkeitsstile", "minutes": 15,
        "intro": "140 Aussagen. Beurteile spontan, ob sie im Allgemeinen auf dich „gar nicht“, „etwas“, "
                 "„überwiegend“ oder „ausgesprochen“ zutreffen. Antworte so, wie es für dich persönlich gilt – "
                 "nicht so, wie es den „besten Eindruck“ macht. Der längste Fragebogen: Du kannst jederzeit pausieren, "
                 "alles wird automatisch gespeichert.",
        "items": out,
        "header": [{"k": "nr", "ops": [tx(nr)]}, {"k": "name", "ops": [tx(name)]}, {"k": "alter", "ops": [tx(alter)]},
                   {"k": "datum", "ops": [tx(datum)]},
                   {"k": "gm", "ops": [box(0, gender[1][0])]}, {"k": "gw", "ops": [box(0, gender[1][1])]}],
    }


# ---------------------------------------------------------------- LEC-5
LEC = [
    "Naturkatastrophe (z.B. Überschwemmung, Orkan, Tornado, Erdbeben)",
    "Feuer oder Explosion",
    "Verkehrsunfall (z.B. Autounfall, Schiffsunglück, Zugunglück, Flugzeugabsturz)",
    "Schwerer Unfall bei der Arbeit, zuhause oder während einer Freizeitaktivität",
    "Einem Schadstoff ausgesetzt sein (z.B. gefährliche Chemikalien, Strahlung)",
    "Gewalttätiger Angriff (z.B. überfallen, geschlagen, getreten oder zusammengeschlagen werden)",
    "Angriff mit einer Waffe (z.B. verletzt oder bedroht werden mit einer Schusswaffe, einem Messer oder einer Bombe)",
    "Sexueller Übergriff (Vergewaltigung, versuchte Vergewaltigung, zu irgendeiner Art von sexueller Handlung durch Gewalt oder Androhung von Gewalt gezwungen werden)",
    "Andere unerwünschte oder unangenehme sexuelle Erfahrung",
    "Kampfhandlungen oder Aufenthalt in einem Kriegsgebiet (beim Militär oder als Zivilist)",
    "Gefangenschaft (z.B. gekidnappt, entführt, als Geisel genommen werden, Kriegsgefangener)",
    "Lebensbedrohliche Erkrankung oder Verletzung",
    "Schweres menschliches Leid",
    "Plötzlicher gewalttätiger Tod (z.B. Mord, Suizid)",
    "Plötzlicher Unfalltod",
    "Schwere Verletzung, Schaden oder Tod, die/den Sie jemand anderem zugefügt haben",
    "Irgendein anderes sehr belastendes Ereignis oder Erlebnis",
]


def build_lec():
    path = os.path.join(PDFS, "lec5.pdf")
    colx = [255, 312, 362, 411, 468, 525, 574]
    rowy = [257, 286, 303, 333, 362, 392, 433, 475, 529, 558, 587, 617, 646, 663, 693, 710, 740, 769]
    assert len(rowy) == 18
    cols = [("a", "Mir persönlich zugestoßen"), ("b", "Zeuge davon gewesen"),
            ("c", "Davon erfahren (nahe Angehörige / enge Freunde)"),
            ("d", "Im Rahmen meines Berufs (z.B. Rettungskräfte, Polizei, Militär)"),
            ("e", "Unsicher"), ("f", "Trifft nicht zu")]
    items = [{"id": "intro1", "kind": "info", "section": "Teil 1 · Ereignisse",
              "text": "Nachfolgend sind schwierige oder belastende Dinge aufgelistet, die Menschen manchmal zustoßen. "
                      "Kreuze bei jedem Ereignis alle Möglichkeiten an, die zutreffen. Berücksichtige dein "
                      "gesamtes Leben (Kindheit/Jugend und Erwachsenenalter)."}]
    for i, t in enumerate(LEC):
        cy = (rowy[i] + rowy[i + 1]) / 2
        os_ = []
        for j, (v, l) in enumerate(cols):
            cx = (colx[j] + colx[j + 1]) / 2
            os_.append(opt(v, l, [["x", 0, round(cx, 1), round(cy, 1), 5.5]]))
        items.append({"id": f"e{i+1}", "section": "Teil 1 · Ereignisse", "text": f"{i+1}. {t}", "type": "multi",
                      "excl": "f", "opts": os_,
                      "prompt": "Wie hängt das Ereignis mit dir zusammen? (mehrere möglich)"})

    # Teil 2: Positionen der Unterstriche
    with pdfplumber.open(path) as pdf:
        p = pdf.pages[1]
        us = sorted([c for c in p.chars if c["text"] == "_"], key=lambda c: (round(c["top"] / 3), c["x0"]))
        g, cur = [], None
        for c in us:
            if cur and abs(c["top"] - cur["top"]) < 2 and c["x0"] - cur["x1"] < 1.5:
                cur["x1"] = c["x1"]
            else:
                cur = {"x0": c["x0"], "x1": c["x1"], "top": c["top"], "bottom": c["bottom"]}
                g.append(cur)
    # g-Indizes (Reihenfolge von oben nach unten) – siehe Analyse
    #  0 A-Linie, 1+2 B1-Linien, 3 B2, 4-7 B3 (4 Optionen), 8 B3 sonstiges Kästchen, 9 B3 sonstiges Text,
    # 10-12 B4, 13-15 B5, 16/17 B6 (ja/nein), 18-20 B7, 21/22 B8, 23 B8 Anzahl
    assert len(g) == 24, len(g)

    def xm(gr):
        return ["x", 1, round((gr["x0"] + gr["x1"]) / 2, 1), round(gr["top"] + 4.6, 1), 4]

    def line(gr, size=10):
        return round(gr["x0"] + 2, 1), round(gr["bottom"] - 3.2, 1), round(gr["x1"] - gr["x0"] - 4, 1), size

    def wtext(grs, size=10):
        x, _, w, _ = line(grs[0])
        return ["s", 1, x, [round(gr["bottom"] - 3.2, 1) for gr in grs], size, w]

    def stext(gr, size=10):
        x, b, w, _ = line(gr)
        return ["s", 1, x, [b], size, w]

    teil2 = [
        {"id": "p2a", "section": "Teil 2 · Das schlimmste Ereignis", "type": "text", "multiline": True,
         "text": "A. Falls du bei Nr. 17 etwas angekreuzt hast: Benenne kurz das Ereignis, an das du gedacht hast.",
         "showIf": {"q": "e17", "any": ["a", "b", "c", "d", "e"]}, "ops": [wtext([g[0]])], "optional": True},
        {"kind": "info", "id": "p2info", "section": "Teil 2 · Das schlimmste Ereignis",
         "text": "B. Falls du mehr als eines der Ereignisse erlebt hast, denke an das, das du als das schlimmste "
                 "betrachtest – das, das dich zurzeit am meisten belastet. Falls nur eines, nimm dieses. "
                 "Die folgenden Fragen beziehen sich darauf."},
        {"id": "p2b1", "section": "Teil 2 · Das schlimmste Ereignis", "type": "text", "multiline": True,
         "text": "B1. Beschreibe kurz das schlimmste Ereignis (z.B. was passierte, wer beteiligt war, usw.)",
         "ops": [wtext([g[1], g[2]])], "maxlines": 2, "hint": "Im PDF ist nur Platz für zwei Zeilen – schreib dich kurz."},
        {"id": "p2b2", "section": "Teil 2 · Das schlimmste Ereignis", "type": "text",
         "text": "B2. Wie lange ist es her? (Bitte schätzen, falls du dich nicht sicher bist)",
         "ops": [stext(g[3])], "placeholder": "z.B. 3 Jahre"},
        {"id": "p2b3", "section": "Teil 2 · Das schlimmste Ereignis", "type": "multi",
         "text": "B3. Auf welche Weise hast du es erlebt? (mehrere möglich)", "opts": [
             opt("a", "Es ist mir selbst passiert.", [xm(g[4])]),
             opt("b", "Ich habe es beobachtet.", [xm(g[5])]),
             opt("c", "Ich habe erfahren, dass es einem nahen Angehörigen oder engen Freund passiert ist.", [xm(g[6])]),
             opt("d", "Ich wurde im Rahmen meines Berufes wiederholt mit Details des Ereignisses konfrontiert (z.B. Rettungssanitäter, Polizist, Soldat oder anderer Ersthelfer).", [xm(g[7])]),
             opt("e", "Sonstiges", [xm(g[8])], extra={"label": "Bitte beschreiben", "ops": [stext(g[9])]})]},
        {"id": "p2b4", "section": "Teil 2 · Das schlimmste Ereignis", "type": "single",
         "text": "B4. War jemand in Lebensgefahr?", "opts": [
             opt("ich", "Ja, ich", [xm(g[10])]), opt("andere", "Ja, jemand anderes", [xm(g[11])]),
             opt("nein", "Nein", [xm(g[12])])]},
        {"id": "p2b5", "section": "Teil 2 · Das schlimmste Ereignis", "type": "single",
         "text": "B5. Wurde jemand schwer verletzt oder getötet?", "opts": [
             opt("ich", "Ja, ich wurde schwer verletzt", [xm(g[13])]),
             opt("andere", "Ja, jemand anderes wurde schwer verletzt oder getötet", [xm(g[14])]),
             opt("nein", "Nein", [xm(g[15])])]},
        {"id": "p2b6", "section": "Teil 2 · Das schlimmste Ereignis", "type": "single",
         "text": "B6. Beinhaltete es sexuelle Gewalt?", "opts": [
             opt("ja", "Ja", [xm(g[16])]), opt("nein", "Nein", [xm(g[17])])]},
        {"id": "p2b7", "section": "Teil 2 · Das schlimmste Ereignis", "type": "single",
         "text": "B7. Falls das Ereignis den Tod eines nahen Angehörigen oder engen Freundes beinhaltete: War das die Folge eines Unfalls oder von Gewalt, oder war es die Folge natürlicher Umstände?",
         "opts": [opt("unfall", "Unfall oder Gewalt", [xm(g[18])]), opt("natuerlich", "Natürliche Umstände", [xm(g[19])]),
                  opt("nz", "Nicht zutreffend (das Ereignis beinhaltete nicht den Tod eines nahen Angehörigen oder Freundes)", [xm(g[20])])]},
        {"id": "p2b8", "section": "Teil 2 · Das schlimmste Ereignis", "type": "single",
         "text": "B8. Wie häufig hast du insgesamt ein ähnliches Ereignis erlebt, das genauso belastend oder fast genauso belastend war wie das schlimmste Ereignis?",
         "opts": [opt("einmal", "Nur einmal", [xm(g[21])]),
                  opt("mehr", "Mehr als einmal", [xm(g[22])],
                      extra={"label": "Anzahl (nennen oder schätzen)", "ops": [stext(g[23])]})]},
    ]
    return {
        "id": "lec5", "title": "LEC-5 – Belastende Lebensereignisse", "short": "LEC-5", "group": "Trauma",
        "pdf": "pdfs/lec5.pdf", "file": "LEC-5_Trauma", "minutes": 8,
        "intro": "Teil 1: Liste belastender Ereignisse. Teil 2: Fragen zum schlimmsten Ereignis. "
                 "(Teil 3 ist der PCL-5, den du separat ausfüllst.) Du musst nichts im Detail erzählen, "
                 "wenn du nicht möchtest – kurze Stichworte reichen.",
        "items": items + teil2, "header": [],
    }


# ---------------------------------------------------------------- Ausgabe
def main():
    forms = [build_lec(), build_pcl(), build_ctq(), build_bdi(), build_angst(), build_bai(), build_pssi(), build_health()]
    for f in forms:
        n = len([i for i in f["items"] if i.get("kind") != "info"])
        print(f"{f['id']:9s} {n:3d} Fragen")
    out = os.path.join(ROOT, "forms-data.js")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("/* automatisch erzeugt von tools/build_forms.py */\nwindow.FORMS = ")
        json.dump(forms, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write(";\n")
    print("geschrieben:", out, os.path.getsize(out), "Bytes")


if __name__ == "__main__":
    main()
