# superteaching

**Claude kennt die Antwort aus dem Lehrbuch. Deine Klausur will die aus Vorlesung 3.**

Ein Lern-Plugin für Claude. Es antwortet nach deinen Kursunterlagen und nennt die Seite, merkt sich, was du falsch gemacht hast, und sagt dir jeden Tag, was du bis zur Klausur lernen sollst.

[English](README.md) · Deutsch

Du übst Blatt 3 und schreibst: **varianz ist 5**. In deinem Kurs ist das falsch, dort wird immer durch n geteilt, nie durch n − 1. Dann machst du das Fenster zu. Am nächsten Tag fragst du: **was soll ich heute lernen?**

| Claude allein | Claude mit superteaching |
|---|---|
| **Lern heute Kapitel 7 (Schätzen).** In den Klausuren 2023, 2024 und 2025 bringt die Aufgabe dazu jedes Mal **40 von 90 Punkten**, mehr als jedes andere Thema.<br><br>**Plan für heute (etwa 2 Stunden)**<br><br>1. **Kapitel 7 lesen** (20 min): […] | **Heute, etwa 75 Minuten**<br><br>1. **Lage und Streuung, 15 Minuten.** Klausur 2024, Aufgabe 1. Letztes Mal ging die Varianz schief, weil du durch n − 1 statt durch n geteilt hast. Die Regel steht in kapitel-3.pdf, Seite 3.<br><br>2. **Konfidenzintervall und Stichprobenumfang, eine Stunde, neu.** Das bringt 40 Punkte, mehr als jedes andere Thema. Heute kommt die erste Hälfte: Lies kapitel-7.pdf, Seiten 2 bis 4, und rechne dann blatt-7.pdf, Aufgabe 1. […] |

Und eine einfache Frage im Ordner mit deinen Skripten: **wie groß ist die Varianz von 5, 7, 8, 9 und 11?**

| Claude allein | Claude mit superteaching |
|---|---|
| Die Varianz ist **4**, wenn diese fünf Zahlen die Grundgesamtheit sind, oder **5**, wenn sie eine Stichprobe sind. […] | Die Varianz ist **4**. […] Dein Kurs teilt immer durch n, auch bei Stichproben. Durch n − 1 zu teilen, wie es viele Lehrbücher bei Stichproben tun, ergäbe 5, und das sollst du laut Kurs nicht.<br><br>**Quelle:** lecture-3.pdf, Seite 3 |

<sub>Echte Antworten von Claude Sonnet, gekürzt bei […], aus zwei erfundenen Kursen. Das zweite Paar ist aus dem Englischen übersetzt. Auch Claude allein macht im ersten Paar einen vernünftigen Plan und nennt später die Regel zur Varianz. Es weiß nur nicht, dass du sie falsch hattest.</sub>

Beides schaffen auch [ein paar Sätze in einer Datei](#vielleicht-brauchst-du-es-gar-nicht) statt eines Plugins. Nur das Plugin hat ein Programm, das den Lernplan über alle deine Klausuren ausrechnet und dir sagt, wie viele Tage du noch verlieren darfst.

## Installieren

Du brauchst [Claude Code](https://claude.com/claude-code) ab 2.1.275 mit einem bezahlten Claude-Tarif und Python 3.9 oder neuer. Das Plugin selbst ist kostenlos. Es ist auf Englisch geschrieben und antwortet in deiner Sprache.

1. Terminal öffnen und `claude` starten.
2. In Claude eingeben:
   ```
   /plugin install superteaching --marketplace masiv42/superteaching
   ```
3. Mit `/exit` beenden, in den Ordner mit deinen Skripten, Übungsblättern und Altklausuren wechseln und dort wieder `claude` starten.

- **Mac:** Auf einem neuen bietet der erste Aufruf von `python3` an, Apples Befehlszeilen-Werkzeuge zu installieren, das einmal bestätigen.
- **Linux:** Zum Durchsuchen von PDF-Dateien ist `poppler` nötig, unter Ubuntu `sudo apt install poppler-utils`.
- **Windows**, das ich noch nicht getestet habe: [Git for Windows](https://git-scm.com/downloads/win), und in dessen Git Bash muss `python3 --version` antworten. Den Befehl bringt Pythons [Installationsprogramm für Windows](https://docs.python.org/3/using/windows.html) mit.

Was es auf deinem Rechner tut:

- **Es startet kleine Python-Skripte.** Fragt Claude Code, ob es einen Skill benutzen darf, wähle **Yes, and don't ask again**. Im Auto-Modus fragt es nicht.
- **Es merkt sich alles in einer Datei**, `study-progress.json` in deinem Benutzerordner. Das Plugin schickt sie nirgendwohin, aber was Claude daraus liest, geht wie jede Nachricht an Anthropic.
- **Es sieht die Dateinamen** in deinem Ordner an, wenn du Claude startest, um Kursunterlagen zu erkennen.
- **Wieder loswerden:** im Terminal `claude plugin uninstall superteaching`.

**Ohne Terminal, in der Claude-App.** Das habe ich noch nicht ausprobiert: [Plugins](https://claude.ai/customize/plugins) öffnen, **Add**, **Add marketplace**, `masiv42/superteaching` eintragen und superteaching aus der Liste hinzufügen. Für deinen Kursordner brauchst du die Desktop-App und einen bezahlten Tarif, dort verbindest du den Ordner. Ob Plugins von GitHub damit gehen, dazu widersprechen sich Anthropics Hilfeseiten. Klappt es bei dir nicht, [schreib mir](https://github.com/masiv42/superteaching/issues).

## Was du schreiben kannst

| Du schreibst | Du bekommst |
|---|---|
| eine Frage zu deinem Fach | die Antwort nach der Regel deines Kurses, mit Datei und Seite |
| „löse blatt-3.pdf“, oder nur ein Foto | alle Teile gelöst, Zahlen nachgerechnet, Fehlendes und Widersprüche benannt |
| „prüf meine Lösung“ | welche Teile stimmen, den ersten Fehler mit seiner Ursache. Bei Aufgaben aus deinen Dateien kommt er wieder dran, wenn es Zeit ist |
| „erklär mir das“, „hä?“ | die Idee in einfachen Worten, beim zweiten Mal von einer anderen Seite |
| „üb mit mir Blatt 3“ | eine Aufgabe nach der anderen, Rückmeldung nach jedem Schritt, jeder Fehler wird gemerkt |
| „was soll ich heute lernen?“ | einen Plan für den Tag, in Minuten: zuerst was schiefging, mit einer Aufgabe und der Seite der Regel, dann das Thema mit den meisten Punkten, mit Seiten und Blatt |
| „gib mir eine Probeklausur“ | eine ganze Altklausur auf Zeit, bewertet wie in der Klausur, jeder Fehler mit Regel und Seite |
| „mach mir einen Lernplan bis zum 22. Januar“ | einen Plan für jeden Tag, auch für mehrere Klausuren: was neu ist, was mit welcher Aufgabe wiederkommt, dazu ganze Altklausuren mit Zeit für die Fehler, die neueste als Generalprobe. Er wird nach jedem Ergebnis und jedem ausgefallenen Tag neu gerechnet. Wird es knapp, plant er möglichst in jeder Klausur zuerst 60 % der Punkte und sagt, was nicht mehr passt |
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
| Du hast für zwei Klausuren geplant: weiß drei Tage später noch, wann sie sind | 0 von 3 | 0 von 4 | 4 von 4 |
| Punkte in drei ganzen Klausuren | 180 von 180 | nicht gemessen | 180 von 180 |
| Kosten eines dieser Gespräche, Listenpreis | 0,20 $ | 0,22 $ | 0,32 $ |

Jedes Gespräch lief zwei- bis viermal, bis das Ergebnis klar war. Darum sind die Zahlen hinter „von“ verschieden. Das Plugin ist kostenlos, und die Gespräche sind in deinem Claude-Tarif enthalten. Die Beträge zeigen nur, wie schnell sie ihn aufbrauchen.

**In dieser Tabelle ist die mittlere Spalte so gut wie die rechte, außer bei mehreren Klausuren, und sie war billiger.** Auch diese Lücke schließen zwei weitere Sätze weitgehend. Alle sechs stehen [weiter unten](#vielleicht-brauchst-du-es-gar-nicht). Weniger zuverlässig waren sie am Tag nach einer geprüften Klausur im zweiten Kurs unten: Dort kannten sie den Fehler in 2 von 4 Gesprächen, das Plugin in 4 von 4.

Die Klausuren wurden mit einer früheren Fassung gelöst. Die Gespräche sind erfunden und kurz, und ich habe sie ebenso geschrieben wie das Plugin. [Alle Läufe und wie geprüft wird](benchmark/README.md) (Englisch)

**Welche Antwort hättest du lieber?** Zwei KI-Leser haben Gesprächspaare verglichen, ohne zu wissen, auf welcher Seite das Plugin war.

- **Lernpläne:** Zuerst zogen sie die anderen vor, 21 von 26 Mal, und nach einer ersten Änderung immer noch 20 von 26 Mal. Claudes eigene Pläne hatten mehr ganze Altklausuren und hielten die letzten Tage für eine Klausur frei. Also habe ich den Planer neu gebaut, und dann stand es **21 von 26 für das Plugin**. Das war die Fassung vor den letzten Reparaturen, seitdem wurden die Pläne nicht noch einmal blind verglichen.
- **Üben, eine Klausur prüfen lassen, später wiederkommen:** Die allererste Runde ging verloren, beim Üben mit 1 von 22. Nach mehreren Änderungen stand es 41 von 42 für das Plugin, im zweiten Kurs und mit zwei Klausuren. Im Statistikkurs waren es danach nur 11 von 18, auch weil der neue Planer einen Fehler verschob, den er für diesen Tag angekündigt hatte. Nach der Reparatur waren es **16 von 18**. Gegen die vier Sätze waren das 10 von 12, aber keine davon deutlich.

**In einem zweiten Kurs, den ein anderer KI-Agent geschrieben hat.** Er durfte das Plugin nicht ansehen. Beim ersten Versuch bestand das Plugin dort 52 von 56 Prüfungen, Claude mit vier Sätzen 53 von 56, Claude allein 32 von 42. Verfehlt hat es den Lernplan für jemanden, der bei null anfängt: Die Grundlagen kamen zu spät, oder es fehlte, welches Thema die meisten Punkte bringt. Das ist geändert, jetzt sind es 56 von 56. Für den Lernplan ist dieser Kurs damit kein unabhängiger Test mehr, für den Tag nach einer geprüften Klausur auch nicht, dort habe ich seinetwegen ebenfalls etwas repariert.

**In einem echten Semester** (134 Dateien, zwölf Fragen, Claude Opus, eine frühere Fassung) war der Abstand kleiner. Claude allein sah in 8 von 12 Fällen von selbst in die Dateien. Ich habe aus jedem Paar die bessere Antwort gewählt, ohne gesagt zu bekommen, welche von wem ist: 9-mal das Plugin, 3-mal Claude allein. Meine Schwelle war 10. Ganz blind war es nicht: Nur die Antworten mit Plugin enden mit einer Quellenzeile.

**Was es nicht bringt:** mehr Punkte auf einem Aufgabenblatt. Nicht messbar, denn Claude allein löst Klausuren schon genauso gut: Sonnet 180 von 180 mit und ohne Plugin, Haiku 177,6 mit und 176,8 ohne.

## Vielleicht brauchst du es gar nicht

Claude allein bekam keinen Hinweis, in die Dateien zu sehen oder sich etwas zu merken. Schreib das in eine Datei namens `CLAUDE.md` in deinem Kursordner, dann macht es beides:

```
Wenn ich etwas zu einem meiner Fächer frage: Sieh zuerst in den Kursdateien in diesem Ordner nach, rechne nach der Regel des Kurses und nenne Datei und Seite. Steht dort nichts dazu, sag es.
Wenn ich übe oder eine Lösung prüfen lasse: Schreib jeden Fehler sofort mit Datum in fehler.md. Frage ich, was ich lernen soll, lies zuerst fehler.md und die Altklausuren.
```

Das ist die mittlere Spalte der Tabelle. Hast du mehrere Klausuren vor dir, schreib das dazu, sonst sind die Termine im nächsten Gespräch weg:

```
Nenne ich Klausurtermine oder machst du mir einen Lernplan: Schreib beides in lernplan.md und hake dort ab, was ich geschafft habe. Frage ich, was ich lernen soll, lies auch lernplan.md zuerst.
```

Mit allen sechs Sätzen bestand Claude im Gespräch mit zwei Klausuren 11 von 12 Prüfungen, das Plugin 16 von 16.

- **Nimm die Sätze**, wenn es dich nicht stört, diese Dateien zu pflegen, und du die Anweisungen selbst ändern willst.
- **Nimm das Plugin**, wenn du nichts schreiben und pflegen willst und den Plan lieber ein Programm rechnen lässt, als Claude schätzen zu lassen: wann jedes Thema wiederkommt, was nicht mehr passt, wie viele Tage du noch verlieren darfst. Eine Seite zeigt dir, wie viele Punkte schon sitzen.

## In einer Minute ausprobieren

In [examples/](examples/README.md) liegt ein erfundener Statistikkurs auf Englisch. Dort teilt man bei der Varianz immer durch n, die meisten Lehrbücher teilen bei Stichproben durch n − 1.

```bash
git clone --depth 1 https://github.com/masiv42/superteaching.git
cd superteaching/examples/statistics-course
claude --plugin-dir ../../plugins/superteaching
```

Das lädt das Plugin nur für diese eine Sitzung und installiert nichts. Frag „wie groß ist die Varianz von 5, 7, 8, 9 und 11?“ Zum Vergleich im selben Ordner nur `claude` starten und noch einmal fragen. Hast du das Plugin schon installiert, dann davor `claude plugin disable superteaching` und danach `claude plugin enable superteaching`.

## Warum hier kein Agententeam arbeitet

Zuerst habe ich ein Team aus 17 Agenten gebaut. Dann habe ich gemessen: Besser als Claude Sonnet allein war es nicht. Auf acht selbst erstellten Klausuren holten alle Varianten 478,6 von 480 Punkten, das Team kostete das 1,8-Fache, mit unabhängiger Zweitlösung das 4,2-Fache. Nur dem kleineren Modell Haiku half die Zweitlösung, von 445 auf 470 Punkte, für das Neunfache an Kosten.

Übrig geblieben ist dieses Plugin: zwei Skills, ein paar kleine Skripte, kein Agententeam. Statt Claude besser lösen zu lassen, ergänzt es, was Claude nicht von sich aus tut. Die ganze Geschichte steht auf der [englischen Seite](README.md#why-there-is-no-agent-team-in-here), das Team liegt weiter in `claude/` und hat eine [eigene Anleitung](docs/agentensystem.md).

## Grenzen

- Antworten können falsch sein. Deshalb steht die Seite dabei.
- Alle Klausuren und Gespräche der Messung sind selbst erstellt, Fotos und Handschrift sind nachgemacht. Es sind wenige Läufe.
- Wird die Zeit knapp, können Fehler in kleinen Themen aus dem Plan fallen. Dann nennt es diese Themen.
- Ob man damit mehr lernt, hat niemand gemessen. Die Abstände der Wiederholungen sind aus Forschung zum verteilten Lernen abgeleitet, die Reihenfolge der Themen ist eine Faustregel.
- PDF durchsuchen geht auf dem Mac ohne Zusatzprogramm, sonst mit `poppler`. Fotos entzerren und Text darin lesen klappt am besten auf dem Mac mit den Xcode-Werkzeugen. Windows ist nicht getestet.
- Wer Claude im Benutzerordner startet und sehr viele Skills installiert hat, bei dem kann das Plugin übersehen werden. Dann im Kursordner starten oder `/superteaching:solve` selbst schreiben.
- Es hilft nicht bei laufenden Prüfungen, in denen KI verboten ist, und verbirgt KI-Nutzung nicht.

Was gespeichert wird und welche Programme das Plugin aufruft, steht auf der [Seite des Plugins](plugins/superteaching/README.md) (Englisch).

Fragen und Beiträge gern auf Deutsch oder Englisch. Code und Texte sind größtenteils mit Claude Code geschrieben. Privates Projekt, keine Verbindung zu Anthropic. [MIT-Lizenz](LICENSE).
