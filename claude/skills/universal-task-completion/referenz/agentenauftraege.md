# Agentenaufträge

Ein Agent kennt das Gespräch nicht. Du baust genau das, was er braucht, und nichts weiter. Alles, was du in einen Auftrag schreibst und was zurückkommt, bleibt in deinem Kontext: Umfangreiches als Datei übergeben.

**Ein Auftrag enthält, in dieser Reihenfolge**
1. Ein Satz, wo die Aufgabe im Ganzen steht, und die Punktnummern der Akte.
2. „Lies zuerst PFAD, das sind deine Anforderungen.“ Genaue Werte stehen nur dort.
3. Entscheidungen und Schnittstellen aus früheren Teilen, die dort nicht stehen.
4. Ausgabepfad und Pfad für den Bericht.
5. Bei unabhängiger Lösung oder Prüfung: was er nicht öffnen darf. Kein Ergebnis und keine Vermutung nennen.

**Modell ausdrücklich wählen** (`model` im Aufruf): mechanische Arbeit mit klarer Vorgabe `sonnet`, Prüfung und Urteil wie die Sitzung, Runde 4 und 5 das stärkste. Die billigste Stufe braucht oft doppelt so viele Schritte und ist selten günstiger.

**Statusmeldungen behandeln**

| Status | Du |
|---|---|
| FERTIG | Ergebnis öffnen, dann prüfen lassen. Nie direkt abhaken. |
| FERTIG_MIT_BEDENKEN | Bedenken zuerst lesen. Betrifft es die Richtigkeit, vor der Prüfung klären. |
| BRAUCHT_KONTEXT | Fehlendes liefern, denselben Agenten fortsetzen. |
| BLOCKIERT | Ursache ändern, bevor du neu beauftragst: mehr Kontext, stärkeres Modell, kleinere Teile oder `entfaellt`. Derselbe Auftrag noch einmal ist verboten. |

**Zwei Agenten nie an derselben Datei.** Prüfer und Ausführende starten keine eigenen Agenten, das machst nur du oder der Controller.

## Wer macht was?

Für jede Rolle gibt es genau eine Stelle. Bei gewöhnlichen Aufgaben übernimmt die Hauptsitzung alles, und die Skripte prüfen. Gemessen in 104 Läufen: Von den 17 Agenten starteten nur zwei Arten, und bei Sonnet brachten sie keinen Punkt.

| Rolle | Normalfall | Agent, wenn es sich lohnt |
|---|---|---|
| Aufgabe zerlegen | `intake.py` und Abschnitt 1 bis 2 aus `aufgaben-loesen` | `intent-analyst` bei langen, verschachtelten Aufträgen |
| Lösungsweg wählen | Tabelle in `aufgaben-loesen`, `fachgebiete.md` | `domain-router` ab drei unklaren Fachgebieten |
| Hauptlösung | Hauptsitzung | `full-solution-agent` für große unabhängige Blöcke gleichzeitig |
| Unabhängige Zweitlösung | zweiter Rechenweg mit Python | `independent-verifier` nach `aufwand.md` |
| Fachliche Prüfung | Probe je Teil | `critical-reviewer` bei viel bewertetem Freitext |
| Rechnen | Python, `check.py --claims` | keiner |
| Fotos und Scans lesen | `intake.py`, dann Bilder ansehen | `exam-input-agent` bei sehr langen Unterlagen |
| Format | Hauptsitzung | `answer-optimizer` bei langen gemischten Abgaben |
| Vollständigkeit | `check.py` | `completion-auditor` ab etwa zehn Anforderungen |
| Korrektur | Hauptsitzung | `refinement-agent` bei vielen Befunden |

**Modell:** Einordnen, Abschreiben und Formatieren `haiku` oder `sonnet`, Lösen und Urteilen wie die Sitzung, festgefahrene Teile das stärkste. Ein zweites Modell findet eher einen Fehler als dasselbe noch einmal. **Kontext:** Der Aufgabentext geht als Datei weiter, nie als Zusammenfassung.
