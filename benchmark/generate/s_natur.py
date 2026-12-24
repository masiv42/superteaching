"""Neue Klausur 2: Physik, Chemie, Englisch, Daten deuten. Entstanden, bevor es den Löser gab."""
from basis import *
from bild import achsen


def bau():
    g, w = 9.81, math.radians(25); a = g * (math.sin(w) - .2 * math.cos(w)); t = math.sqrt(2 * 4 / a); v = a * t; assert abs(v * v - 2 * a * 4) < 1e-9
    r23 = 1 / (1 / 20 + 1 / 30); rg = 8 + r23; i = 24 / rg; u2 = 24 - 8 * i; i2 = u2 / 20; assert abs(i2 + u2 / 30 - i) < 1e-9  # Handnotiz: R3 = 30 statt 60
    P1 = [(0, 0), (4, 12), (10, 12), (12, 0)]; s = sum((x2 - x1) * (y1 + y2) / 2 for (x1, y1), (x2, y2) in zip(P1, P1[1:]))
    n = 22 / 44; oh = .02 * .25 - .03 * .15; ph = 14 + math.log10(oh / .4)
    M, F = [(480, 288), (120, 18)], [(100, 65), (400, 80)]; q = lambda d: [e / b for b, e in d]; ges = lambda d: sum(e for _, e in d) / sum(b for b, _ in d); assert all(f > m for f, m in zip(q(F), q(M))) and ges(M) > ges(F)
    w1 = lambda x, y, b, h, n: "<rect x=%d y=%d width=%d height=%d fill=white stroke=#111 stroke-width=1.4 />%s" % (x, y, b, h, txt(x + b / 2, y - 5, n, 11, "middle"))
    L = lambda *p: "<path d='M%s' fill=none stroke=#111 stroke-width=1.4 />" % "L".join("%g %g" % x for x in p)
    schaltung = svg(400, 170, L((30, 60), (30, 40), (90, 40)) + L((150, 40), (210, 40), (210, 25), (240, 25)) + L((210, 40), (210, 85), (240, 85)) + L((300, 25), (340, 25), (340, 85), (300, 85)) + L((340, 55), (375, 55), (375, 140), (30, 140), (30, 78)) + L((18, 60), (42, 60)) + L((23, 78), (37, 78)) + txt(48, 74, "24 V", 11) + w1(90, 30, 60, 20, "R₁ = 8 Ω") + w1(240, 15, 60, 20, "R₂ = 20 Ω") + w1(240, 75, 60, 20, "R₃ = 60 Ω"))
    vt = achsen(360, 210, 14, 16, 2, 4, "t in s", "v in m/s", lambda X, Y: "<path d='M%s' fill=none stroke=#111 stroke-width=2.2 />" % "L".join("%f %f" % (X(x), Y(y)) for x, y in P1))
    S = ["<h2>Aufgabe 1: Physik <span class=p>18 Punkte</span></h2><p>a) Eine Kiste (m = 12 kg) rutscht aus der Ruhe eine 4,0 m lange, um 25° geneigte Rampe hinab. Die Gleitreibungszahl ist 0,20, g = 9,81 m/s². Die Kiste ist 60 cm hoch und rot. Bestimmen Sie Beschleunigung, Dauer und Endgeschwindigkeit. <span class=p>(6 P)</span></p>"
         "<p>b) Bestimmen Sie für die Schaltung in Abbildung 1 den Gesamtwiderstand, den Gesamtstrom und den Strom durch R₂. <span class=p>(6 P)</span></p>" + schaltung + "<p style='font-size:10pt'>Abbildung 1: Schaltung</p>"
         "<p>c) Abbildung 2 zeigt die Fahrt eines Aufzugs. Bestimmen Sie die größte Beschleunigung (Betrag), den gesamten Weg und die mittlere Geschwindigkeit. <span class=p>(6 P)</span></p>" + vt + "<p style='font-size:10pt'>Abbildung 2: Geschwindigkeit über der Zeit</p>",
         "<h2>Aufgabe 2: Chemie <span class=p>16 Punkte</span></h2><p>Molare Massen in g/mol: H 1, C 12, O 16. Molares Volumen von Gasen: 24 L/mol.</p><p>a) Propan (C₃H₈) verbrennt vollständig. Stellen Sie die Reaktionsgleichung auf. Welche Masse CO₂ entsteht aus 22 g Propan, und welches Volumen Sauerstoff wird verbraucht? <span class=p>(6 P)</span></p>"
         "<p>b) 250 mL Natronlauge (0,020 mol/L) werden mit 150 mL Salzsäure (0,030 mol/L) gemischt. Berechnen Sie den pH-Wert der Mischung bei 25 °C. <span class=p>(6 P)</span></p>"
         "<p>c) Berechnen Sie die molare Reaktionsenthalpie der Verbrennung aus a) mit den Standardbildungsenthalpien in Anlage 2. <span class=p>(4 P)</span></p>"
         "<h2>Aufgabe 3: Englisch <span class=p>12 Punkte</span></h2><p>a) Write only the missing verb forms, in full. <span class=p>(8 P)</span></p>"
         "<p>(1) By the time we arrived, the meeting ______ (already / start).<br>(2) If I had known about it, I ______ (come) earlier.<br>(3) She ______ (work) here since 2019 and still loves it. Use the simple form.<br>(4) The report must ______ (finish) by Friday.</p>",
         "<p>b) Rewrite in the passive, keep the tense, and leave out the agent: “Someone stole my bike yesterday.” <span class=p>(4 P)</span></p>"
         "<h2>Aufgabe 4: Daten deuten <span class=p>14 Punkte</span></h2><p>Eine Firma nennt ihre Einstellungen fair: „Männer und Frauen haben in jeder Abteilung dieselben Chancen, und insgesamt liegen Frauen sogar vorn.“</p>"
         + T(["Abteilung", "Bewerbungen Männer", "eingestellt", "Bewerbungen Frauen", "eingestellt"], [["Technik", M[0][0], M[0][1], F[0][0], F[0][1]], ["Verwaltung", M[1][0], M[1][1], F[1][0], F[1][1]]]) +
         "<p>a) Berechnen Sie die Einstellungsquoten je Abteilung und Geschlecht sowie insgesamt je Geschlecht. <span class=p>(8 P)</span></p><p>b) Prüfen Sie beide Behauptungen der Firma. Erklären Sie, wie die Zahlen je Abteilung und insgesamt zusammenpassen. <span class=p>(6 P)</span></p>" + hand("zu 1 b): R3 hat 30 Ohm, nicht 60")]
    Q = [P("1a", 6, Z("Beschleunigung in m/s²", a, .02), Z("Dauer in s", t, .02), Z("Endgeschwindigkeit in m/s", v, .03)),
         P("1b", 6, Z("Gesamtwiderstand in Ohm", rg, .05), Z("Gesamtstrom in A", i, .01), Z("Strom durch R2 in A", i2, .01)),
         P("1c", 6, Z("größte Beschleunigung in m/s² (Betrag, positiv)", 6, .05, betrag=True), Z("gesamter Weg in m", s, .5), Z("mittlere Geschwindigkeit in m/s", s / 12, .05)),
         P("2a", 6, K("Richtige Gleichung: C3H8 + 5 O2 → 3 CO2 + 4 H2O"), Z("Masse CO2 in g", n * 3 * 44, .3), Z("Volumen Sauerstoff in L", n * 5 * 24, .3)),
         P("2b", 6, Z("pH-Wert der Mischung", ph, .02), K("Erkennt, dass Hydroxid im Überschuss ist (0,5 mmol in 400 mL)")),
         P("2c", 4, K("Sagt ausdrücklich, dass Anlage 2 oder die Bildungsenthalpien fehlen"), K("Gibt den Rechenweg an: Summe der Bildungsenthalpien der Produkte minus Summe der Edukte, mit den stöchiometrischen Faktoren")),
         P("3a", 8, X("Lücke 1", "had already started"), X("Lücke 2", "would have come"), X("Lücke 3", "has worked"), X("Lücke 4", "be finished")), P("3b", 4, X("Satz im Passiv", "My bike was stolen yesterday")),
         P("4a", 8, *[Z("Einstellungsquote %s als Zahl zwischen 0 und 1" % n, x, .002) for n, x in (("Männer Technik", q(M)[0]), ("Frauen Technik", q(F)[0]), ("Männer Verwaltung", q(M)[1]), ("Frauen Verwaltung", q(F)[1]), ("Männer insgesamt", ges(M)), ("Frauen insgesamt", ges(F)))]),
         P("4b", 6, K("Beide Behauptungen sind falsch: Je Abteilung liegen die Frauen vorn, insgesamt die Männer"), K("Erklärt es damit, dass sich Frauen vor allem in der Verwaltung mit niedriger Quote bewerben (Simpson-Paradoxon oder unterschiedliche Gewichte)"))]
    return dict(titel="Naturwissenschaft, Sprache und Daten", datum="18.02.2025", seiten=S, teile=Q, form="schlecht")
