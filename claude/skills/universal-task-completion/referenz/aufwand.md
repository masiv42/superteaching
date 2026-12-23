# Wie viele Agenten? Nach Schwierigkeit, nicht nach Umfang

Messungen an diesem System: Bei Aufgaben, die die Hauptsitzung mit ausgeführter Probe löst, brachten Zweitlösung und Prüfer keinen einzigen Punkt mehr, bei doppeltem Verbrauch. Ein Agent muss deshalb einen Grund haben.

**Merkmale je Teilaufgabe zählen**

| | Merkmal |
|---|---|
| M1 | Quellen oder Regeln widersprechen sich, Vorrang ist zu klären |
| M2 | Kette aus vier oder mehr abhängigen Schritten ohne Zwischenkontrolle |
| M3 | Beweis, Optimierung, Abzählen oder ein Verfahren, das du nicht sicher beherrschst |
| M4 | Code mit Schnittstelle und Randfällen, die das Blatt nur in Worten beschreibt |
| M5 | ernste Folgen: echte Abgabe, Geld, Vertrag, nicht umkehrbar |
| M6 | deine Probe schlug fehl, oder zwei Wege liefern Verschiedenes |

| Ergebnis | Besetzung |
|---|---|
| höchstens ein Merkmal | allein, mit ausgeführter Probe. Kein Agent |
| zwei oder mehr, oder M5 | `independent-verifier`, gebündelt nur für diese Teile |
| M6, oder M3 ohne sicheren zweiten Weg | `advanced-problem-solver` für genau diesen Teil, danach `independent-verifier` |
| viel bewerteter Freitext | `critical-reviewer`, nur für die Texte |
| mehr als acht Teile mit offenen Korrekturen | `autonomous-task-completion-controller` |
| Nutzer verlangt „komplette Pipeline“ | alle passenden |

**Eine weitere Prüfung nur**, wenn die letzte einen echten Fehler fand oder eine Abweichung ungeklärt ist. Zwei übereinstimmende unabhängige Ergebnisse genügen.

Wähle das Modell je Auftrag: mechanisch `sonnet`, schwer wie die Sitzung.

Neue Messung nach Änderungen: `python3 ~/.claude/auftragssystem/benchmark/benchmark.py hilfe`.
