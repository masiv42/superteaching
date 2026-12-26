# superteaching

**Claude kennt die Antwort aus dem Lehrbuch. Deine Klausur will die aus Vorlesung 3.**

Ein Lern-Plugin für Claude. Es antwortet nach deinen Kursunterlagen und nennt die Seite, merkt sich, was du falsch gemacht hast, und sagt dir jeden Tag, was du bis zur Klausur lernen sollst.

[English](README.md) · Deutsch

Du übst Blatt 3 und schreibst: **varianz ist 5**. Dann machst du das Fenster zu. Am nächsten Tag fragst du: **was soll ich heute lernen?**

| Claude allein | Claude mit superteaching |
|---|---|
| **Lern heute Kapitel 7 (Schätzen).** In den Klausuren 2023, 2024 und 2025 bringt die Aufgabe dazu jedes Mal **40 von 90 Punkten**, mehr als jedes andere Thema. […] | **Heute zuerst: Lage und Streuung** (15 Punkte in der Klausur). Beim letzten Mal hast du **die Varianz durch n-1 statt durch n geteilt.**<br><br>**Klausur 2025, Aufgabe 1** (`klausur-2025.pdf`, Seite 1), 15 Punkte, Zeitlimit 15 Minuten: […] Rechne die ganze Aufgabe am Stück und schick mir deinen Rechenweg. |

Und eine einfache Frage im Ordner mit deinen Skripten: **wie groß ist die Varianz von 5, 7, 8, 9 und 11?**

| Claude allein | Claude mit superteaching |
|---|---|
| Die Varianz ist **4**, wenn diese fünf Zahlen die Grundgesamtheit sind, oder **5**, wenn sie eine Stichprobe sind. | Die Varianz ist **4**. […] Dein Kurs teilt immer durch n, auch bei Stichproben. Die Formel mit n − 1 ergäbe 5, aber laut Vorlesung sollst du sie nicht benutzen, auch nicht in der Klausur.<br><br>**Quelle:** lecture-3.pdf, Seite 3 |

<sub>Echte Antworten von Claude Sonnet, gekürzt bei […]. Im ausgelassenen Teil des ersten Paars nennt Claude allein auch die Regel zur Varianz, weiß aber nicht, dass du sie falsch hattest. Das zweite Paar ist aus dem Englischen übersetzt.</sub>

## Installieren

In [Claude Code](https://claude.com/claude-code) (ab 2.1.275, braucht einen bezahlten Claude-Tarif):

```
/plugin install superteaching --marketplace masiv42/superteaching
```

Dann Claude in dem Ordner öffnen, in dem Skripte, Übungsblätter und Altklausuren liegen. Mehr ist nicht nötig. Voraussetzung ist Python 3.9 oder neuer. Auf einem neuen Mac bietet der erste Aufruf von `python3` an, Apples Befehlszeilen-Werkzeuge zu installieren, das einmal bestätigen. Unter Windows, das ich noch nicht getestet habe, brauchst du zusätzlich [Git for Windows](https://git-scm.com/downloads/win), und in dessen Git Bash muss `python3 --version` antworten. Pythons [Installationsprogramm für Windows](https://docs.python.org/3/using/windows.html) bringt den Befehl mit. Das Plugin ist auf Englisch geschrieben und antwortet in deiner Sprache.

Das Plugin startet kleine Python-Skripte auf deinem Rechner. Neuere Versionen von Claude Code starten im Auto-Modus und fragen nicht nach. Fragt deine Version doch, ob sie einen Skill benutzen darf, wähle **Yes, and don't ask again**. Gemerkt wird alles in einer Datei auf deinem Rechner, `study-progress.json`, das Plugin schickt sie nirgendwohin. Beim Start sieht ein kleines Shell-Skript an den Dateinamen nach, ob in deinem Ordner Kursunterlagen liegen.

**Ohne Terminal, in der Claude-App:** [Plugins](https://claude.ai/customize/plugins) öffnen, **Add**, **Add marketplace**, `masiv42/superteaching` eintragen. Danach den Ordner mit deinen Kursunterlagen verbinden. Gemessen habe ich nur in Claude Code. Falls in der App etwas anders ist, [schreib mir](https://github.com/masiv42/superteaching/issues).

## Was du schreiben kannst

| Du schreibst | Du bekommst |
|---|---|
| eine Frage zu deinem Fach | die Antwort nach der Regel deines Kurses, mit Datei und Seite |
| „löse blatt-3.pdf“, oder nur ein Foto | alle Teile gelöst, Zahlen nachgerechnet, Fehlendes und Widersprüche benannt |
| „prüf meine Lösung“ | was stimmt, den ersten Fehler mit seiner Ursache, und er kommt wieder dran, wenn es Zeit ist |
| „erklär mir das“, „hä?“ | die Idee in einfachen Worten, beim zweiten Mal von einer anderen Seite |
| „üb mit mir Blatt 3“ | eine Aufgabe nach der anderen, Rückmeldung nach jedem Schritt, jeder Fehler wird gemerkt |
| „was soll ich heute lernen?“ | einen Plan für den Tag: zuerst was schiefging, dann das Thema mit den meisten Punkten, mit Minuten, Seiten, Blatt und Altklausur |
| „gib mir eine Probeklausur“ | eine ganze Altklausur auf Zeit, bewertet wie in der Klausur, jeder Fehler mit Regel und Seite |
| „mach mir einen Lernplan bis zum 22. Januar“ | Tag für Tag, auch für mehrere Klausuren, nach jedem Ergebnis neu berechnet. Ein neues Thema am Tag, solange Zeit ist, die letzte Altklausur als Generalprobe. Wird es knapp, plant es in allen Klausuren zuerst 60 % und sagt, was nicht mehr passt |
| „wie stehe ich?“ | wie viele Klausurpunkte sitzen, wackeln oder offen sind, auf Wunsch als Seite wie unten, auch auf Deutsch |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/progress-dark.png">
  <img src="assets/progress-light.png" alt="Die Fortschrittsseite für eine Statistikklausur: 15 von 90 Punkten sitzen. Jedes Thema ist eine Reihe Kästchen, ein Kästchen je Klausurpunkt, blau sitzt, schraffiert wackelt, leer ist noch nicht angefangen. Die Fehler stehen rot am Rand. Darunter der Plan für die nächsten Tage." width="760">
</picture>

## Gemessen, nicht versprochen

Dieselben Gespräche, derselbe Ordner, einmal Claude allein und einmal mit Plugin.

| | Claude allein | mit superteaching |
|---|---:|---:|
| Nimmt die Regel deines Kurses und nennt Datei und Seite, in Ordnern mit 30 bis 254 Dateien | 0 von 12 | 24 von 24 |
| Sagt es, wenn deine Unterlagen nichts dazu enthalten | 0 von 8 | 8 von 8 |
| Weiß am nächsten Tag, was du falsch gemacht hast | 0 von 14 | 16 von 16 |
| Punkte in drei ganzen Klausuren | 180 von 180 | 180 von 180 |
| Kosten eines Gesprächs, Listenpreis | 0,12 $ | 0,17 $ |

Die ersten drei Zeilen sind Claude Sonnet und Opus zusammen, die anderen Sonnet. Die Klausurläufe stammen aus einer früheren Fassung. Die Gespräche sind erfunden und kurz, und ich habe sie ebenso geschrieben wie das Plugin.

In einem echten Semester (134 Dateien, zwölf Fragen, Claude Opus, eine frühere Fassung) war der Abstand kleiner. Claude allein sah in 8 von 12 Fällen von selbst in die Dateien. Ich habe aus jedem Paar die bessere Antwort gewählt, ohne gesagt zu bekommen, welche von wem ist: 9-mal das Plugin, 3-mal Claude allein. Meine Schwelle war 10. Ganz blind war es nicht: Nur die Antworten mit Plugin enden mit einer Quellenzeile.

**Was es nicht bringt:** mehr Punkte auf einem Aufgabenblatt. Nicht messbar, denn Claude allein löst Klausuren schon genauso gut: Sonnet 180 von 180 mit und ohne Plugin, Haiku 177,6 mit und 176,8 ohne. [Alle Läufe und wie geprüft wird](benchmark/README.md) (Englisch)

## Vielleicht brauchst du es gar nicht

Claude allein bekam keinen Hinweis, in die Dateien zu sehen. Reichen dir die ersten beiden Zeilen, schreib das in eine Datei namens `CLAUDE.md` in deinem Kursordner:

```
Wenn ich etwas zu einem meiner Fächer frage: Sieh zuerst in den Kursdateien in diesem Ordner nach, rechne nach der Regel des Kurses und nenne Datei und Seite. Steht dort nichts dazu, sag es.
```

Damit war Claude Sonnet in denselben Gesprächen genauso gut wie das Plugin: 16 von 16. Mit einem weiteren Satz, „Wenn ich übe: Schreib jeden Fehler sofort mit Datum in fehler.md. Frage ich, was ich lernen soll, lies zuerst fehler.md und die Altklausuren.“, wusste es den Fehler am nächsten Tag in 5 von 6 Gesprächen.

Was das Plugin dazutut: Du schreibst und pflegst nichts davon, in keinem Ordner. Den Lernplan rechnet ein Programm über alle deine Klausuren aus, und es sagt, was nicht mehr passt. In einem Rechenbeispiel mit vier Klausuren in zwei Wochen brachte er etwas mehr als der von Claude allein, 57 gegen 55 % der Punkte. Geprüfte Lösungen landen im selben Gedächtnis. Und eine Seite zeigt dir, wie viele Punkte schon sitzen.

## In einer Minute ausprobieren

In [examples/](examples/README.md) liegt ein erfundener Statistikkurs auf Englisch. Dort wird die Varianz durch n geteilt, die meisten Lehrbücher teilen durch n − 1.

```bash
git clone --depth 1 https://github.com/masiv42/superteaching.git
cd superteaching/examples/statistics-course
claude
```

Frag „wie groß ist die Varianz von 5, 7, 8, 9 und 11?“ Zum Vergleich das Plugin mit `claude plugin disable superteaching` ausschalten, in einer neuen Sitzung noch einmal fragen und mit `claude plugin enable superteaching` wieder einschalten.

## Warum hier kein Agententeam arbeitet

Zuerst habe ich ein Team aus 17 Agenten gebaut. Dann habe ich gemessen: Besser als Claude Sonnet allein war es nicht. Auf acht selbst erstellten Klausuren holten alle Varianten 478,6 von 480 Punkten, das Team kostete das 1,8-Fache, mit unabhängiger Zweitlösung das 4,2-Fache. Nur dem kleineren Modell Haiku half die Zweitlösung, von 445 auf 470 Punkte, für das Neunfache an Kosten.

Übrig geblieben ist dieses Plugin: zwei Skills, ein paar kleine Skripte, keine zusätzlichen Agenten. Statt Claude besser lösen zu lassen, ergänzt es, was Claude nicht von sich aus tut. Die ganze Geschichte steht auf der [englischen Seite](README.md#why-there-is-no-agent-team-in-here), das Team liegt weiter in `claude/` und hat eine [eigene Anleitung](docs/agentensystem.md).

## Grenzen

- Antworten können falsch sein. Deshalb steht die Seite dabei.
- Alle Klausuren und Gespräche der Messung sind selbst erstellt, Fotos und Handschrift sind nachgemacht. Es sind wenige Läufe.
- Ob man damit mehr lernt, hat niemand gemessen. Die Abstände der Wiederholungen sind aus Forschung zum verteilten Lernen abgeleitet, die Reihenfolge der Themen ist eine Faustregel.
- PDF durchsuchen geht auf dem Mac ohne Zusatzprogramm, sonst mit `poppler`. Fotos entzerren und Text darin lesen klappt am besten auf dem Mac mit den Xcode-Werkzeugen. Windows ist nicht getestet.
- Wer Claude im Benutzerordner startet und sehr viele Skills installiert hat, bei dem kann das Plugin übersehen werden. Dann im Kursordner starten oder `/superteaching:solve` selbst schreiben.
- Es hilft nicht bei laufenden Prüfungen, in denen KI verboten ist, und verbirgt KI-Nutzung nicht.

Was gespeichert wird und welche Programme das Plugin aufruft, steht auf der [Seite des Plugins](plugins/superteaching/README.md) (Englisch).

Fragen und Beiträge gern auf Deutsch oder Englisch. Code und Texte sind größtenteils mit Claude Code geschrieben. Privates Projekt, keine Verbindung zu Anthropic. [MIT-Lizenz](LICENSE).
