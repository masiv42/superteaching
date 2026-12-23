# Korrekturschleife

Eine Runde ist eine Korrektur plus eine erneute Prüfung der geänderten Stellen. Höchstens fünf je Aufgabe.

**Vorher aussortieren**
- Geringe Befunde kommen nicht in die Schleife: `notiz --art gering`. Das Gate legt sie am Ende vor, dann entscheidest du über jeden.
- Widerspricht ein Befund dem Auftrag, entscheidet der Wortlaut. Falsche Befunde: `pruefung … --ergebnis ok --widerlegt --beleg "Probe, die ihn widerlegt"`.

**Runde 1 bis 3:** derselbe Agent, der gelöst hat, mit den Befunden im Wortlaut (per SendMessage, sonst neu mit Berichtspfad). Einzelne kleine Fehler behebst du selbst.

**Runde 4 und 5:** ein frischer Agent auf einem stärkeren Modell (`model` im Agentenaufruf setzen, etwa `opus`). Sein Auftrag beginnt mit: „Bisher N gescheiterte Versuche. Lies zuerst den Bericht, was versucht wurde. Du übernimmst jetzt.“ Wer dreimal scheitert, sieht sein eigenes Problem nicht.

**Derselbe Befund zweimal:** nicht noch einmal gleich korrigieren. `solution-strategist` sucht einen anderen Weg.

**Erneute Prüfung:** nur die Befunde und die geänderten Stellen, je Befund BEHOBEN oder NICHT BEHOBEN, dazu neu entstandene Schäden.

**Nach Runde 5:** Schluss. Prüfe jeden offenen Befund selbst: Ist er falsch, mit Probe entkräften (`--ergebnis ok --widerlegt`, das geht auch nach dem Limit). Ist er echt, bleibt die Aufgabe BLOCKED: richtige Teile behalten, Ursache und offenen Fehler in der Antwort nennen, zulässige andere Wege vorschlagen.
