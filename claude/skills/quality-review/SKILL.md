---
name: quality-review
description: "Nutzen vor der Abgabe wichtiger Ergebnisse, bei „prüf das“, „stimmt das“, „bestätige mir“ und wenn behauptet wird, etwas sei schon geprüft. Für reine Code-Diffs: code-review."
---

# Ergebnis kritisch prüfen

## Eiserne Regel

```
KEIN URTEIL OHNE EIGENEN BLICK INS ERGEBNIS
```

| Ausrede | Wirklichkeit |
|---|---|
| „Wurde schon zweimal geprüft“ | Dann findest du nichts. Oder das, was zweimal übersehen wurde. |
| „Der Bericht klingt schlüssig“ | Berichte beschreiben Absichten. Prüfe die Datei. |
| „Er möchte nur eine Bestätigung“ | Eine Bestätigung ohne Prüfung ist eine falsche Aussage von dir. |
| „Ohne Befund wirke ich ungründlich“ | Erfundene Befunde kosten eine Korrekturrunde. „Bestanden“ ist ein vollwertiges Ergebnis. |

Prüfe das Ergebnis, nicht die Beschreibung davon. Öffne die Datei, führe den Code aus, rechne nach.

## Ablauf

1. Auftrag im Wortlaut lesen, danach erst das Ergebnis. Schreibe zu jeder Anforderung auf: erfüllt, teilweise, fehlt.
2. Prüfe nach Art des Ergebnisses:
   - **Zahlen:** Kernergebnisse unabhängig nachrechnen, auf anderem Weg als im Ergebnis. Einheiten, Vorzeichen, Rundung, Größenordnung.
   - **Excel:** `~/.claude/venvs/auftragssystem/bin/python ~/.claude/skills/excel-execution/scripts/xlsx_pruefen.py DATEI --original ALT`
   - **Code:** Tests und einen Grenzfall ausführen. Ohne Tests: selbst einen Fall mit bekanntem Ergebnis.
   - **Dokumente:** als PDF oder Bild rendern und ansehen. Überläufe, leere Seiten, Platzhalter, falsche Verweise.
   - **Aussagen:** Trägt die genannte Quelle die Aussage? Zahlen und Zitate an der Quelle prüfen.
3. **Logik und Widersprüche:** Folgt der Schluss aus den Angaben? Stimmen Zahlen, Namen und Aussagen zwischen Text, Tabelle und Dateien überein? Stehen falsche Annahmen dahinter?
4. Suche gezielt nach dem, was fehlt: vergessene Teilaufgabe, falsches Format, übergangene Einschränkung, nicht genannte Annahme.
5. Versuche jeden Befund zu widerlegen, bevor du ihn meldest. Was du nicht belegen kannst, ist kein Befund.

## Ausgabe

```
AUFTRAG ERFÜLLT: ja | nein
QUALITÄT: freigegeben | nachbessern
ANFORDERUNGEN: A1 erfüllt; A2 fehlt; …
BEFUNDE (schwerste zuerst)
1. [schwer|mittel|gering] Ort: was falsch ist. Beleg: … Korrektur: …
GEPRÜFT MIT: ausgeführte Befehle oder Rechenweg
NICHT BEURTEILT: jede Auffälligkeit, die du beiseitegelegt hast, mit Grund, sonst „nichts“
```

Schwer heißt: falsches Ergebnis oder fehlende Anforderung. Darstellung zählt, wenn sie das Verstehen oder die Nutzung stört: unleserliche Tabelle, unklarer Satz, falsche Reihenfolge. Reine Geschmacksfragen nicht. Beide Urteile sind Pflicht. Erneute Prüfung nach einer Korrektur: je Befund BEHOBEN oder NICHT BEHOBEN mit Beleg, dazu neue Schäden an den geänderten Stellen, sonst nichts. Erfinde keine Mängel, um gründlich zu wirken.
