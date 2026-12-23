---
name: writing-and-document-creation
description: "Nutzen beim Schreiben, Überarbeiten oder Übersetzen von Texten und beim Erstellen von Word-, PDF- oder Präsentationsdateien: Bericht, Memo, E-Mail, Bewerbung, Hausarbeit."
---

# Texte und Dokumente erstellen

1. **Rahmen klären**, soweit der Auftrag ihn hergibt: Leser, Zweck, Umfang, Format, Ton, Sprache. Fehlendes sinnvoll annehmen und nennen.
2. **Material sammeln.** Fakten, Zahlen, Namen aus Dateien und Gespräch. Was fehlt, bleibt als sichtbare Lücke `[Matrikelnummer]`, nie erfunden. Quellen und Zitate müssen existieren.
3. **Gliedern.** Hauptaussage zuerst. Jeder Abschnitt hat eine Aufgabe.
4. **Vollständig schreiben.** Kurze, konkrete Sätze. Keine Floskeln, keine Wiederholung der Einleitung im Schluss. Umfang treffen: mit `wc -w` messen.
5. **Format erzeugen.**

| Ziel | Weg |
|---|---|
| Word | Einfache Dokumente (Brief, Memo, Bericht): sauberes HTML mit `<meta charset="utf-8">` und Schriftart im CSS schreiben, dann `textutil -convert docx -output ZIEL.docx datei.html`. Für Vorlagen, Kopfzeilen, Verzeichnisse, Kommentare oder bestehende Word-Dateien `anthropic-skills:docx`. Fehlt dafür ein Paket, erst fragen |
| PDF | aus HTML: `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --user-data-dir="$(mktemp -d)" --no-pdf-header-footer --print-to-pdf=ZIEL.pdf file:///PFAD/datei.html`. Alternative: `reportlab` aus `~/.claude/venvs/auftragssystem` |
| Präsentation | `anthropic-skills:pptx` |
| Markdown, Text | direkt schreiben |

6. **Ansehen.** Jedes Dokument als Bild rendern und mit Read öffnen. PDF: `pdftoppm -r 70 -png DATEI.pdf seite`. Word: `qlmanage -t -s 900 -o ORDNER DATEI.docx` zeigt die erste Seite, `textutil -convert txt -stdout DATEI.docx` den ganzen Text. Umlaute, Umbrüche, Tabellenbreiten, leere Seiten prüfen und beheben.

**Überarbeiten:** Aussage und Stimme des Autors erhalten. Bei fremden Texten Änderungen kurz auflisten.
**Übersetzen:** Sinn vor Wort. Fachbegriffe einheitlich, Zahlen, Namen und Formatierung unverändert, Datums- und Zahlenformat der Zielsprache.

**Wissenschaftlich:** Forschungsfrage und Gliederung vor dem Text. Vorgaben der Hochschule zu Zitierweise, Umfang und KI-Angabe suchen und einhalten. Jede fremde Aussage mit Beleg, Verzeichnis und Textverweise gegeneinander abgleichen. Quellen nur, wenn sie geöffnet und geprüft sind (`research-and-verification`).

Versenden, hochladen und veröffentlichen gehören nicht dazu. Das braucht einen eigenen Auftrag.

## Ergebnis

Pfad der fertigen Datei, dazu offene Lücken und getroffene Annahmen.
