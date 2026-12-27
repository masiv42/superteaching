# superteaching

**Claude kennt die Antwort aus dem Lehrbuch. Deine Klausur will die aus Vorlesung 3.**

Ein Lern-Plugin für Claude. Es antwortet nach deinen Kursunterlagen und nennt die Seite, merkt sich, was du falsch gemacht hast, und sagt dir jeden Tag, was du bis zur Klausur lernen sollst.

[English](README.md) · Deutsch

Du übst Blatt 3 und schreibst: **varianz ist 5**. Dann machst du das Fenster zu. Am nächsten Tag fragst du: **was soll ich heute lernen?**

| Claude allein | Claude mit superteaching |
|---|---|
| **Lern heute Kapitel 7 (Schätzen).** In den Klausuren 2023, 2024 und 2025 bringt die Aufgabe dazu jedes Mal **40 von 90 Punkten**, mehr als jedes andere Thema. […] | **Heute, etwa 75 Minuten**<br><br>1. **Lage und Streuung, 15 Minuten.** Klausur 2024, Aufgabe 1. Letztes Mal hast du bei der Varianz durch n-1 statt durch n geteilt. Die Regel steht in kapitel-3.pdf, Seite 3.<br><br>2. **Konfidenzintervall und Stichprobenumfang, eine Stunde, neu.** 40 von 90 Punkten, mehr als jedes andere Thema. Lies kapitel-7.pdf ganz (5 Seiten), dann mach blatt-7.pdf. […]<br><br>**Fang mit 1 an** […] |

Und eine einfache Frage im Ordner mit deinen Skripten: **wie groß ist die Varianz von 5, 7, 8, 9 und 11?**

| Claude allein | Claude mit superteaching |
|---|---|
| Die Varianz ist **4**, wenn diese fünf Zahlen die Grundgesamtheit sind, oder **5**, wenn sie eine Stichprobe sind. | Die Varianz ist **4**. […] Dein Kurs teilt immer durch n, auch bei Stichproben. Durch n − 1 zu teilen, wie es viele Lehrbücher bei Stichproben tun, ergäbe 5, und das sollst du laut Kurs nicht.<br><br>**Quelle:** lecture-3.pdf, Seite 3 |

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
| „prüf meine Lösung“ | welche Teile stimmen, den ersten Fehler mit seiner Ursache, und er kommt wieder dran, wenn es Zeit ist |
| „erklär mir das“, „hä?“ | die Idee in einfachen Worten, beim zweiten Mal von einer anderen Seite |
| „üb mit mir Blatt 3“ | eine Aufgabe nach der anderen, Rückmeldung nach jedem Schritt, jeder Fehler wird gemerkt |
| „was soll ich heute lernen?“ | einen Plan für den Tag, in Minuten: zuerst was schiefging, mit einer Aufgabe und der Seite der Regel, dann das Thema mit den meisten Punkten, mit Seiten und Blatt |
| „gib mir eine Probeklausur“ | eine ganze Altklausur auf Zeit, bewertet wie in der Klausur, jeder Fehler mit Regel und Seite |
| „mach mir einen Lernplan bis zum 22. Januar“ | Tag für Tag, auch für mehrere Klausuren, nach jedem Ergebnis neu berechnet. Ein neues Thema am Tag, solange Zeit ist, das mit den meisten Punkten zuerst, und die neueste Altklausur, die du noch nicht abgegeben hast, als Generalprobe. Wird es knapp, plant es in allen Klausuren zuerst 60 % und sagt, was nicht mehr passt |
| „wie stehe ich?“ | wie viele Klausurpunkte sitzen, wackeln oder offen sind, auf Wunsch als Seite wie unten, auch auf Deutsch |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/progress-dark.png">
  <img src="assets/progress-light.png" alt="Die Fortschrittsseite für eine Statistikklausur: 15 von 90 Punkten sitzen. Jedes Thema ist eine Reihe Kästchen, ein Kästchen je Klausurpunkt, blau sitzt, schraffiert wackelt, leer ist noch nicht angefangen. Die Fehler stehen rot am Rand. Darunter der Plan für die nächsten Tage." width="760">
</picture>

## Gemessen, nicht versprochen

Dieselben Gespräche in denselben Ordnern, dreimal: Claude allein, Claude mit vier Sätzen Anleitung in einer Datei und Claude mit dem Plugin.

| Claude Sonnet | allein | mit vier Sätzen | mit superteaching |
|---|---:|---:|---:|
| Nimmt die Regel deines Kurses und nennt Datei und Seite, in Ordnern mit 30 bis 254 Dateien | 0 von 6 | 12 von 12 | 12 von 12 |
| Sagt es, wenn deine Unterlagen nichts dazu enthalten | 0 von 4 | 4 von 4 | 4 von 4 |
| Du hast geübt: weiß am nächsten Tag, was falsch war | 0 von 6 | 8 von 8 | 8 von 8 |
| Du hast eine Lösung prüfen lassen: weiß am nächsten Tag, was falsch war | 0 von 3 | 3 von 3 | 4 von 4 |
| Punkte in drei ganzen Klausuren | 180 von 180 | nicht gemessen | 180 von 180 |
| Kosten eines dieser Gespräche, Listenpreis | 0,15 $ | 0,18 $ | 0,23 $ |

**Die mittlere Spalte ist so gut wie die rechte, und billiger.** Die vier Sätze stehen [weiter unten](#vielleicht-brauchst-du-es-gar-nicht), nimm sie, wenn dir diese Tabelle reicht.

Die Klausuren wurden mit einer früheren Fassung gelöst. Die Gespräche sind erfunden und kurz, und ich habe sie ebenso geschrieben wie das Plugin. [Alle Läufe und wie geprüft wird](benchmark/README.md) (Englisch)

{{BLIND}}

**In einem Kurs, an dem es nie verbessert wurde.** {{UNSEEN}}

**In einem echten Semester** (134 Dateien, zwölf Fragen, Claude Opus, eine frühere Fassung) war der Abstand kleiner. Claude allein sah in 8 von 12 Fällen von selbst in die Dateien. Ich habe aus jedem Paar die bessere Antwort gewählt, ohne gesagt zu bekommen, welche von wem ist: 9-mal das Plugin, 3-mal Claude allein. Meine Schwelle war 10. Ganz blind war es nicht: Nur die Antworten mit Plugin enden mit einer Quellenzeile.

**Was es nicht bringt:** mehr Punkte auf einem Aufgabenblatt. Nicht messbar, denn Claude allein löst Klausuren schon genauso gut: Sonnet 180 von 180 mit und ohne Plugin, Haiku 177,6 mit und 176,8 ohne.

## Vielleicht brauchst du es gar nicht

Claude allein bekam keinen Hinweis, in die Dateien zu sehen oder sich etwas zu merken. Schreib das in eine Datei namens `CLAUDE.md` in deinem Kursordner, dann macht es beides:

```
Wenn ich etwas zu einem meiner Fächer frage: Sieh zuerst in den Kursdateien in diesem Ordner nach, rechne nach der Regel des Kurses und nenne Datei und Seite. Steht dort nichts dazu, sag es.
Wenn ich übe oder eine Lösung prüfen lasse: Schreib jeden Fehler sofort mit Datum in fehler.md. Frage ich, was ich lernen soll, lies zuerst fehler.md und die Altklausuren.
```

Das ist die mittlere Spalte der Tabelle, beim Fragen, beim Üben und beim Prüfen. Was das Plugin dazutut:

- Du schreibst und pflegst nichts davon, in keinem Ordner.
- Ein Programm rechnet den Lernplan über alle deine Klausuren aus und sagt, was nicht mehr passt.
- Eine Seite zeigt, wie viele Punkte schon sitzen.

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
- Der Lernplan nimmt die Themen mit den meisten Punkten zuerst. Er weiß nicht, welches Thema auf welchem aufbaut. Fängst du bei null an, sag dazu, womit du beginnen willst.
- Ob man damit mehr lernt, hat niemand gemessen. Die Abstände der Wiederholungen sind aus Forschung zum verteilten Lernen abgeleitet, die Reihenfolge der Themen ist eine Faustregel.
- PDF durchsuchen geht auf dem Mac ohne Zusatzprogramm, sonst mit `poppler`. Fotos entzerren und Text darin lesen klappt am besten auf dem Mac mit den Xcode-Werkzeugen. Windows ist nicht getestet.
- Wer Claude im Benutzerordner startet und sehr viele Skills installiert hat, bei dem kann das Plugin übersehen werden. Dann im Kursordner starten oder `/superteaching:solve` selbst schreiben.
- Es hilft nicht bei laufenden Prüfungen, in denen KI verboten ist, und verbirgt KI-Nutzung nicht.

Was gespeichert wird und welche Programme das Plugin aufruft, steht auf der [Seite des Plugins](plugins/superteaching/README.md) (Englisch).

Fragen und Beiträge gern auf Deutsch oder Englisch. Code und Texte sind größtenteils mit Claude Code geschrieben. Privates Projekt, keine Verbindung zu Anthropic. [MIT-Lizenz](LICENSE).
