---
name: coding-and-debugging
description: "Nutzen beim Schreiben, Ändern oder Reparieren von Code und SQL: Bug, Fehlermeldung, Exception, roter Test, kompiliert nicht."
---

# Code umsetzen und Fehler beheben

**Pflicht, wenn verfügbar:** Fehler beheben mit `superpowers:systematic-debugging`, neue Logik mit `superpowers:test-driven-development`, vor der Fertigmeldung `superpowers:verification-before-completion`. Diese Skills gehen dem Text hier vor, der nur Lücken füllt. Konkrete Aufträge brauchen keine vorgeschaltete Ideenrunde.

## Umsetzen

1. Projektregeln, Aufbau, Testbefehl und Stil lesen. Gibt es `.codegraph/`, dort zuerst nachfragen.
2. Anforderungen als Verhalten notieren: Eingabe, erwartete Ausgabe, Grenzfälle.
3. Kleinste vollständige Änderung im Stil des Projekts. Keine Platzhalter, keine Umbauten nebenbei.
4. Ausführen: Tests, Linter, dazu ein echter Aufruf mit einem normalen Fall und einem Grenzfall.

## Fehler beheben

1. **Nachstellen.** Exakter Befehl und exakte Meldung. Ohne Nachstellung keine Behauptung, der Fehler sei behoben.
2. **Eingrenzen.** Erste eigene Zeile im Stacktrace, letzte Änderung (`git log -p`), Eingabe halbieren.
3. **Ursache in einem Satz:** „X passiert, weil Y.“ Mit einer Beobachtung belegen.
4. **Ursache beheben, nicht das Symptom.** Kein leeres `catch`, kein übersprungener Test, keine angepasste Erwartung.
5. **Nachweis.** Derselbe Befehl läuft jetzt, die übrigen Tests auch. Einen Test ergänzen, der vorher rot war.
6. Zwei Versuche ohne Erfolg: Annahmen aufschreiben und einzeln prüfen, statt weiter zu probieren.

## Sicherheit

Keine Zugangsdaten in Code oder Ausgabe. Vor Löschen oder Überschreiben nachsehen, was dort liegt. Commit, Push und Deployment nur auf Wunsch.

## Ergebnis

Was jetzt funktioniert, geänderte Dateien mit Zeile, ausgeführte Prüfung mit Ausgabe. Fehlgeschlagene Tests offen nennen.
