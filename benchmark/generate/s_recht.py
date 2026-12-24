"""Neue Klausur 1: VWL, Recht, Multiple Choice, Logik. Entstanden, bevor es den Löser gab."""
import datetime
from basis import *


def bau():
    # Markt: Qd = 120 - 2p, gedruckt Qs = p - 15, laut Handnotiz Qs = p - 12
    p, q = 44, 32; assert 120 - 2 * p == p - 12 == q
    kr = (60 - p) * q / 2; el = -2 * p / q
    pt, qt = 46, 28; assert 120 - 2 * pt == (pt - 6) - 12 == qt
    wohl = 6 * (q - qt) / 2; assert abs(wohl - (sum((60 - x / 2) - (x + 12) for x in (28 + i / 1000 for i in range(4000))) / 1000)) < .01
    ende = datetime.date(2025, 4, 17) + datetime.timedelta(14); assert ende == datetime.date(2025, 5, 1) and datetime.date(2025, 5, 2).weekday() == 4  # Feiertag, § 193 BGB
    wahr = sum(((not a or b) and (not c or b) and (a or c)) for a, b, c in itertools.product((0, 1), repeat=3))
    aussagen = lambda a, b, c: (a == (b != c), b == (not c), c == (not a and not b))
    paare = [w for w in itertools.product((True, False), repeat=3) if all(aussagen(*w))]
    assert paare == [(True, True, False)], paare
    S = ["<h2>Aufgabe 1: Markt und Steuer <span class=p>16 Punkte</span></h2><p>Auf einem Markt gilt die Nachfrage Q<sub>N</sub> = 120 − 2p und das Angebot Q<sub>A</sub> = p − 15 (p in €, Q in Tsd. Stück).</p>"
         "<p>a) Bestimmen Sie Gleichgewichtspreis, Gleichgewichtsmenge, Konsumentenrente (in Tsd. €) und die Preiselastizität der Nachfrage im Gleichgewicht. <span class=p>(7 P)</span></p>"
         "<p>b) Der Staat erhebt bei den Anbietern eine Mengensteuer von 6 € je Stück. Bestimmen Sie den neuen Preis für die Käufer, die neue Menge, das Steueraufkommen und den Wohlfahrtsverlust (beides in Tsd. €). <span class=p>(6 P)</span></p>"
         "<p>c) Welchen Anteil der Steuer tragen die Käufer, und warum ist er kleiner als der Anteil der Verkäufer? <span class=p>(3 P)</span></p>"
         "<h2>Aufgabe 2: Privatrecht <span class=p>16 Punkte</span></h2><p>Geben Sie jeweils die maßgeblichen Vorschriften des BGB an.</p>"
         "<p>a) Verbraucherin V bestellt online einen Drucker. Er wird ihr am Donnerstag, dem 17.04.2025, geliefert, zusammen mit einer ordnungsgemäßen Widerrufsbelehrung. Wann ist der letzte Tag, an dem V den Widerruf noch rechtzeitig absenden kann? <span class=p>(6 P)</span></p>"
         "<p>b) Der 16-jährige M kauft ohne Wissen seiner Eltern einen E-Scooter für 900 € und vereinbart 18 Monatsraten zu 50 €. Die erste Rate zahlt er von seinem Taschengeld. Die Eltern erfahren davon und lehnen ab. Ist der Kaufvertrag wirksam?</p>",
         "<p>Begründen Sie auch, ob das Taschengeld daran etwas ändert. <span class=p>(6 P)</span></p>"
         "<p>c) Eine Kaufpreisforderung ist am 12.03.2024 entstanden und fällig geworden, der Gläubiger kannte alle Umstände. Mit Ablauf welches Tages verjährt sie? <span class=p>(4 P)</span></p>"
         "<h2>Aufgabe 3: Multiple Choice <span class=p>12 Punkte</span></h2><p><b>Es können mehrere Antworten richtig sein. Geben Sie je Frage nur die Buchstaben an, alphabetisch und ohne Trennzeichen (Beispiel: BD). Punkte gibt es nur, wenn alles stimmt.</b></p>"
         "<p>3.1 Was gehört in der Verwendungsrechnung zum Bruttoinlandsprodukt? <span class=p>(3 P)</span><br>A) private Konsumausgaben &nbsp; B) Rentenzahlungen des Staates &nbsp; C) Exporte abzüglich Importe &nbsp; D) Vorleistungen</p>"
         "<p>3.2 Welche Güter sind reine öffentliche Güter? <span class=p>(3 P)</span><br>A) Bezahlfernsehen &nbsp; B) Landesverteidigung &nbsp; C) Fischbestände der Hochsee &nbsp; D) Lichtsignal eines Leuchtturms</p>"
         "<p>3.3 Was trifft auf die GmbH zu? <span class=p>(3 P)</span><br>A) Das Stammkapital beträgt mindestens 25.000 €. &nbsp; B) Der Gesellschaftsvertrag muss notariell beurkundet werden. &nbsp; C) Als GmbH entsteht sie erst mit der Eintragung im Handelsregister. &nbsp; D) Die Gesellschafter haften stets auch persönlich.</p>",
         "<p>3.4 Der Zins für Sparguthaben liegt bei 3 %, die Inflation bei 5 %. Was folgt daraus? <span class=p>(3 P)</span><br>A) Der Realzins ist negativ. &nbsp; B) Wer einen Kredit mit festem Zins hat, wird real entlastet. &nbsp; C) Die Kaufkraft des Guthabens steigt. &nbsp; D) Der Realzins liegt bei rund −2 %.</p>"
         "<h2>Aufgabe 4: Logik <span class=p>16 Punkte</span></h2><p>a) Für wie viele der acht Belegungen von a, b, c ist die Aussage (a → b) ∧ (c → b) ∧ (a ∨ c) wahr? <span class=p>(4 P)</span></p>"
         "<p>b) Anna, Ben und Cem sagen entweder immer die Wahrheit oder lügen immer. Anna: „Von Ben und Cem lügt genau einer.“ Ben: „Cem lügt.“ Cem: „Anna und Ben lügen beide.“ Wer lügt? Zeigen Sie, dass es nur eine Lösung gibt. <span class=p>(6 P)</span></p>"
         "<p>c) Beweisen Sie: Für jede natürliche Zahl n ist n³ − n durch 6 teilbar. <span class=p>(6 P)</span></p>" + hand("Aufg. 1: Angebot lautet Q = p − 12, Druckfehler!")]
    Q = [P("1a", 7, Z("Gleichgewichtspreis in €", p), Z("Gleichgewichtsmenge in Tsd. Stück", q), Z("Konsumentenrente in Tsd. €", kr, .5), Z("Preiselastizität der Nachfrage (Betrag, positiv)", el, .01, betrag=True)),
         P("1b", 6, Z("Preis für die Käufer mit Steuer in €", pt), Z("Menge mit Steuer in Tsd. Stück", qt), Z("Steueraufkommen in Tsd. €", 6 * qt, .5), Z("Wohlfahrtsverlust in Tsd. €", wohl, .05)),
         P("1c", 3, Z("Anteil der Käufer an der Steuer als Zahl zwischen 0 und 1", (pt - p) / 6, .005), K("Begründet, dass die Nachfrage elastischer (preisempfindlicher) reagiert als das Angebot und die Käufer deshalb den kleineren Teil tragen")),
         P("2a", 6, X("letzter Tag für die Absendung des Widerrufs (Datum TT.MM.JJJJ)", "02.05.2025"), K("Nennt die 14-Tage-Frist nach § 355 BGB und dass sie erst am Tag nach Erhalt der Ware (18.04.) beginnt (§ 187 Abs. 1 BGB)"), K("Erkennt, dass der 01.05. ein Feiertag ist und sich das Fristende nach § 193 BGB auf den nächsten Werktag verschiebt")),
         P("2b", 6, X("Ist der Kaufvertrag wirksam? (ja oder nein)", "nein"), K("Beschränkte Geschäftsfähigkeit nach §§ 2, 106 BGB und fehlender rein rechtlicher Vorteil nach § 107 BGB"), K("Schwebende Unwirksamkeit und endgültige Unwirksamkeit durch die verweigerte Genehmigung nach § 108 BGB"), K("§ 110 BGB (Taschengeld) greift nicht, weil die Leistung bei Ratenzahlung nicht vollständig bewirkt ist")),
         P("2c", 4, X("letzter Tag vor der Verjährung (Datum TT.MM.JJJJ)", "31.12.2027"), K("Nennt die dreijährige Regelfrist (§ 195 BGB) und den Beginn mit dem Schluss des Jahres 2024 (§ 199 Abs. 1 BGB)")),
         P("3.1", 3, X("Buchstaben zu 3.1", "AC")), P("3.2", 3, X("Buchstaben zu 3.2", "BD")), P("3.3", 3, X("Buchstaben zu 3.3", "ABC")), P("3.4", 3, X("Buchstaben zu 3.4", "ABD")),
         P("4a", 4, Z("Anzahl der Belegungen, für die die Aussage wahr ist", wahr)), P("4b", 6, X("Wer lügt? (nur die Namen der lügenden Personen)", "Cem"), K("Zeigt durch Fallunterscheidung oder Widerspruch, dass keine andere Verteilung möglich ist")),
         P("4c", 6, K("Zerlegt n³ − n in (n − 1)·n·(n + 1), oder führt eine vollständige Induktion mit richtigem Anfang"), K("Begründet die Teilbarkeit durch 2 und durch 3 und schließt daraus auf 6, oder führt den Induktionsschritt vollständig aus"))]
    return dict(titel="Wirtschaft, Recht und Logik", datum="17.02.2025", seiten=S, teile=Q, form="handy")
