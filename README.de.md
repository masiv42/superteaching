<p align="center">
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/hero-phone-dark.de.png">
  <source media="(max-width: 600px)" srcset="assets/hero-phone-light.de.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.de.png">
  <img src="assets/hero-light.de.png" alt="superteaching, ein Lern-Plugin für Claude Code. Ein Lernplan über alle deine Klausuren, jeden Tag neu gerechnet. Daneben ein Kalender mit einem echten Plan, gemacht am 29. Dezember, bis zum 16. Januar: Buchführung blau, Statistik ocker, ein Tag frei, beide Klausuren rot eingekreist." width="100%">
</picture>
</p>

<p align="center">
Sag Claude, wann deine Klausuren sind. Du bekommst einen Plan für jeden Tag, deine Fehler kommen zur richtigen Zeit wieder dran, und die Antworten richten sich nach deinem Skript, mit Datei und Seite.
</p>

<p align="center">
<a href="README.md">English</a> · <b>Deutsch</b><br>
<img src="https://img.shields.io/github/v/release/masiv42/superteaching?label=version&color=1f4f8f" alt="Version"> <a href="https://github.com/masiv42/superteaching/actions/workflows/tests.yml"><img src="https://github.com/masiv42/superteaching/actions/workflows/tests.yml/badge.svg?branch=main" alt="Teststatus"></a> <a href="LICENSE"><img src="https://img.shields.io/github/license/masiv42/superteaching?color=1f4f8f" alt="MIT-Lizenz"></a>
</p>

Gib das in [Claude Code](https://claude.com/claude-code) ein, dem Claude, das mit den Dateien auf deinem Rechner arbeitet:

```
/plugin install superteaching --marketplace masiv42/superteaching
```

Das Plugin ist kostenlos. Du brauchst einen bezahlten Claude-Tarif und Python 3.9 oder neuer. [Schritt für Schritt, oder ohne Installation ausprobieren](#installieren)

<img src="assets/demo.de.gif" alt="Ein echtes Gespräch, gekürzt. Am Dienstag will jemand einen Plan für zwei Klausuren und bekommt einen für jeden Tag. Am Abend kommt die Meldung, dass Soll und Haben vertauscht waren. Am Mittwoch und Donnerstag passiert nichts. Am Freitag, in einem neuen Gespräch, beginnt die Antwort mit den zwei Ausfalltagen, sagt, dass höchstens noch drei Tage ausfallen dürfen, und startet mit einer Aufgabe zu Soll und Haben." width="100%">

## Was du davon hast

### Ein Plan, der alle deine Klausuren kennt

Du fragst „was steht heute an?“ und bekommst den Tag in Minuten. Hier sind zwei Tage ausgefallen, der Plan aus dem Kalender oben ist also schon neu gerechnet.

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/today-phone-dark.de.png">
  <source media="(max-width: 600px)" srcset="assets/today-phone-light.de.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/today-dark.de.png">
  <img src="assets/today-light.de.png" alt="Die Antwort am 1. Januar. Heute rund 85 Minuten. Bis Buchführung sind es noch 11 Tage, bis Statistik 1 noch 15. Buchungssätze und Gewinn 15 Minuten, Vermögen und Bilanz 10 Minuten, Umsatzsteuer und Waren, neu, eine Stunde." width="100%">
</picture>
</p>

### Es merkt sich, was du falsch gemacht hast

Dein Fehler kommt wieder dran, wenn es Zeit ist, auch Tage später in einem neuen Gespräch.

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/mistake-phone-dark.de.png">
  <source media="(max-width: 600px)" srcset="assets/mistake-phone-light.de.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/mistake-dark.de.png">
  <img src="assets/mistake-light.de.png" alt="Am Dienstag schreibt jemand: bei blatt 2 aufgabe 1 hab ich soll und haben vertauscht. Am Mittwoch und Donnerstag passiert nichts. Am Freitag, in einem neuen Gespräch, beginnt die Antwort: Buchungssätze und Gewinn, 15 Minuten. Letztes Mal hast du Soll und Haben vertauscht. Die Regel steht in kapitel-2.pdf, Seite 2." width="100%">
</picture>
</p>

### Dein Skript entscheidet

Claude kennt die Antwort aus dem Lehrbuch. Deine Klausur will die aus Vorlesung 3.

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/course-phone-dark.de.png">
  <source media="(max-width: 600px)" srcset="assets/course-phone-light.de.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/course-dark.de.png">
  <img src="assets/course-light.de.png" alt="Wie groß ist die Varianz von 5, 7, 8, 9 und 11? Claude allein: 4 oder 5, je nachdem, ob Grundgesamtheit oder Stichprobe. Mit superteaching: 4. Dein Kurs teilt immer durch n, auch bei Stichproben. Quelle: lecture-3.pdf, Seite 3. Aus dem Englischen übersetzt." width="100%">
</picture>
</p>

## Zwei Tage ausgefallen, und der Plan hat noch Luft

Mit [sechs Sätzen Anleitung](#vielleicht-brauchst-du-es-gar-nicht) in einer Datei führt auch Claude allein einen Plan. Der Unterschied zeigt sich, wenn Tage ausfallen:

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/spare-phone-dark.de.png">
  <source media="(max-width: 600px)" srcset="assets/spare-phone-light.de.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/spare-dark.de.png">
  <img src="assets/spare-light.de.png" alt="Reserve nach zwei Ausfalltagen, eine Zeile je Gespräch. Claude mit sechs Sätzen Anleitung: 0, 1 und 0 Tage. Claude mit superteaching: 3, 3, 3 und 3 Tage." width="100%">
</picture>
</p>

Die Pläne, die Claude mit den Sätzen gemacht hatte, hatten nach seiner eigenen Auskunft noch 0, 1 und 0 Tage Reserve. Mit dem Plugin waren es in allen vier Gesprächen 3. Ein Programm rechnet den Plan aus, nach jedem Ergebnis und jedem ausgefallenen Tag neu.

<details>
<summary><b>Was Claude mit und ohne Plugin antwortet</b></summary>

Du schreibst zwei Klausuren und lässt dir einen Plan machen. Am ersten Tag schaffst du Blatt 1 und vertauschst bei Blatt 2 Soll und Haben. Dann machst du zwei Tage gar nichts. Am Freitag fragst du in einem neuen Gespräch: **was steht heute an?**

| Claude allein | mit [sechs Sätzen in einer Datei](#vielleicht-brauchst-du-es-gar-nicht) | mit superteaching |
|---|---|---|
| Einen Lernplan oder Klausurtermine habe ich in deinen Unterlagen nicht gefunden, und auch keine gespeicherten Notizen dazu. Deshalb ist das mein Vorschlag, ausgerichtet an den Punkten in den Altklausuren 2023–2025. […] | Ich habe deinen Plan an die zwei ausgefallenen Tage angepasst. Heute stehen **2 Stunden Buchführung** an: […]<br><br>Damit ist dein Puffer aufgebraucht: Fällt noch ein Tag aus, muss etwas gestrichen werden oder du brauchst an anderen Tagen mehr Zeit. […] | **Heute rund 85 Minuten, alles Buchführung**<br><br>Die zwei Tage Pause sind kein Problem: Bis Buchführung sind es noch 11 Tage, bis Statistik 1 noch 15. Alles passt noch, wenn alles richtig läuft, und ab morgen kannst du höchstens 3 Tage verlieren.<br><br>1. **Buchungssätze und Gewinn, 15 Minuten.** Klausur 2023, Aufgabe 2. Letztes Mal hast du Soll und Haben vertauscht. Die Regel steht in `kapitel-2.pdf`, Seite 2. […]<br><br>3. **Umsatzsteuer und Waren, eine Stunde, neu.** 19 von 90 Punkten. Lies `kapitel-3.pdf` ganz (9 Seiten) und rechne dann `blatt-3.pdf`. […] |

<sub>Echte Antworten von Claude Sonnet, gekürzt bei […]. Die Kurse sind erfunden. In einem von drei Gesprächen hatte Claude allein seinen Plan von selbst in eine Datei geschrieben und wiedergefunden.</sub>

Und eine einfache Frage im Ordner mit deinen Skripten: **wie groß ist die Varianz von 5, 7, 8, 9 und 11?**

| Claude allein | Claude mit superteaching |
|---|---|
| Die Varianz ist **4**, wenn diese fünf Zahlen die Grundgesamtheit sind, oder **5**, wenn sie eine Stichprobe sind. […] | Die Varianz ist **4**. […] Dein Kurs teilt immer durch n, auch bei Stichproben. Durch n − 1 zu teilen, wie es viele Lehrbücher bei Stichproben tun, ergäbe 5, und das sollst du laut Kurs nicht.<br><br>**Quelle:** lecture-3.pdf, Seite 3 |

<sub>Auch echt, aus dem Englischen übersetzt.</sub>

</details>

<details>
<summary><b>Der Plan aus demselben Gespräch, gekürzt</b></summary>

Fett ist neu, alles andere ist Wiederholung.

| Tag | Buchführung | Statistik |
|---|---|---|
| Di 29.12. | **Vermögen und Bilanz** (7 P.): Kap. 1, Blatt 1 Aufg. 1+2 | **Lage und Streuung** (15 P.): Kap. 2+3, Blatt 2+3 |
| Mi 30.12. | **Buchungssätze und Gewinn** (13 P.): Kap. 2, Blatt 2<br>Wdh.: Klausur 2023 Aufg. 1 | Klausur 2023 Aufg. 1 |
| Fr 01.01. | **Anlagevermögen, 1. Hälfte** (34 P.): Kap. 5, Blatt 5 Aufg. 1<br>Wdh.: Klausur 2023 Aufg. 3 | Blatt 3 Aufg. 3, neue Zahlen |
| Mo 04.01. | frei | frei |
| Di 05.01. | Klausur 2023 Aufg. 4 | **Bayes** (20 P.): Kap. 5, Blatt 5<br>Wdh.: Klausur 2023 Aufg. 4 |
| Do 07.01. | Klausur 2024 komplett, mit Zeit | |
| Sa 09.01. | Generalprobe: Klausur 2025 | |
| So 10.01. | Fehler aus 2025, Klausur 2023 Aufg. 5 | Blatt 5 Aufg. 2, neue Zahlen |
| Mo 11.01. | letzter Blick: deine Fehler und Regeln | |
| **Di 12.01.** | **Klausur** | |

</details>

## Was du schreiben kannst

| Du schreibst | Du bekommst |
|---|---|
| „mach mir einen Lernplan bis zum 22. Januar“ | einen Plan für jeden Tag, und was nicht mehr passt |
| „was soll ich heute lernen?“ | den Tag in Minuten, die letzten Fehler zuerst |
| „üb mit mir Blatt 3“ | eine Aufgabe nach der anderen, Rückmeldung nach jedem Schritt |
| „prüf meine Lösung“ | was stimmt, und den ersten Fehler mit seiner Ursache |
| „löse blatt-3.pdf“, oder nur ein Foto | alle Teile gelöst und nachgerechnet |
| „wie stehe ich?“ | wie viele Klausurpunkte sitzen, auf Wunsch als diese Seite: |

<p>
<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/progress-phone-dark.de.png">
  <source media="(max-width: 600px)" srcset="assets/progress-phone-light.de.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/progress-dark.de.png">
  <img src="assets/progress-light.de.png" alt="Die Fortschrittsseite für eine erfundene Statistikklausur: 15 von 90 Punkten sitzen. Jedes Thema ist eine Reihe Kästchen, ein Kästchen je Klausurpunkt, blau sitzt, schraffiert wackelt, leer ist noch nicht angefangen. Die Fehler stehen rot am Rand." width="100%">
</picture>
</p>

<sub>Ein Thema sitzt, wenn es an drei verschiedenen Tagen ohne Hilfe richtig war. Das ist eine Faustregel, kein Versprechen für Punkte.</sub>

<details>
<summary><b>Was du noch schreiben kannst</b></summary>

| Du schreibst | Du bekommst |
|---|---|
| „mach mir einen Lernplan bis zum 22. Januar“ | einen Plan für jeden Tag, auch für mehrere Klausuren: was neu ist, was wiederkommt, ganze Altklausuren, eine Generalprobe und was nicht mehr passt |
| „was soll ich heute lernen?“ | den Plan für den Tag in Minuten, er beginnt mit dem, was zuletzt schiefging |
| „üb mit mir Blatt 3“ | eine Aufgabe nach der anderen, Rückmeldung nach jedem Schritt |
| „hab Blatt 1 auf Papier gemacht, alles richtig. Bei Blatt 2 hab ich Soll und Haben vertauscht“ | es ist gemerkt, und der Plan rückt nach |
| „prüf meine Lösung“ | was stimmt, und den ersten Fehler mit seiner Ursache. Er kommt wieder dran, wenn es Zeit ist |
| „löse blatt-3.pdf“, oder nur ein Foto | alle Teile gelöst und nachgerechnet, Fehlendes und Widersprüche benannt |
| eine Frage zu deinem Fach | die Antwort nach der Regel deines Kurses, mit Datei und Seite |
| „erklär mir das“, „hä?“ | die Idee in einfachen Worten, beim zweiten Mal von einer anderen Seite |
| „gib mir eine Probeklausur“ | eine ganze Altklausur auf Zeit, bewertet wie in der Klausur |
| „wie stehe ich?“ | wie viele Klausurpunkte sitzen, auf Wunsch als die Seite oben |

</details>

## Installieren

1. [Claude Code](https://claude.com/claude-code) holen, ab 2.1.275. Terminal öffnen, mit `python3 --version` nachsehen, ob dort 3.9 oder mehr steht, und `claude` starten.
2. `/plugin install superteaching --marketplace masiv42/superteaching` eingeben.
3. Mit `/exit` beenden und in den Ordner mit deinen Skripten, Übungsblättern und Altklausuren wechseln: auf dem Mac `cd` und ein Leerzeichen tippen, den Ordner ins Fenster ziehen, Enter drücken. Dort wieder `claude` starten und schreiben: „mach mir einen Lernplan“

<details>
<summary><b>Ohne Terminal, in der Claude-App (noch nicht ausprobiert)</b></summary>

**Ohne Terminal, in der Claude-App.** Das habe ich noch nicht ausprobiert: [Plugins](https://claude.ai/customize/plugins) öffnen, **Add**, **Add marketplace**, `masiv42/superteaching` eintragen und superteaching aus der Liste hinzufügen. Für deinen Kursordner brauchst du die Desktop-App und einen bezahlten Tarif. Ob Plugins von GitHub damit gehen, dazu widersprechen sich Anthropics Hilfeseiten. Klappt es bei dir nicht, [schreib mir](https://github.com/masiv42/superteaching/issues).

</details>

<details>
<summary><b>Mac, Linux, Windows oder nur für einen Ordner</b></summary>

Das Plugin ist auf Englisch geschrieben und antwortet in deiner Sprache. Fragt Claude Code, ob es einen Skill benutzen darf, wähle **Yes, and don't ask again**. Im Auto-Modus fragt es nicht.

- **Mac:** Auf einem neuen bietet der erste Aufruf von `python3` an, Apples Befehlszeilen-Werkzeuge zu installieren, das einmal bestätigen. In einen Ordner wechseln geht so: `cd` und ein Leerzeichen tippen, den Ordner ins Terminal-Fenster ziehen, Enter drücken.
- **Linux:** Zum Durchsuchen von PDF-Dateien ist `poppler` nötig, unter Ubuntu `sudo apt install poppler-utils`.
- **Windows** ist bisher nur automatisch getestet. Suche und Gedächtnis funktionieren dort, aber Excel- und PowerPoint-Dateien werden unvollständig gelesen, speichere sie vorher als PDF. Du brauchst [Git for Windows](https://git-scm.com/downloads/win), und in dessen Git Bash muss `python3 --version` antworten. Den Befehl bringt Pythons [Installationsprogramm für Windows](https://docs.python.org/3/using/windows.html) mit.
- **Nur für einen Kurs:** Im Terminal in dessen Ordner wechseln und statt Schritt 2 eingeben: `claude plugin install superteaching --marketplace masiv42/superteaching --scope local`

</details>

<details>
<summary><b>In einer Minute ausprobieren, ohne zu installieren</b></summary>

In [examples/](examples/README.md) liegt ein erfundener Statistikkurs auf Englisch. Dort teilt man bei der Varianz immer durch n, die meisten Lehrbücher teilen bei Stichproben durch n − 1. Wenn du Claude Code und git schon hast:

```bash
git clone --depth 1 https://github.com/masiv42/superteaching.git
cd superteaching/examples/statistics-course
claude --plugin-dir ../../plugins/superteaching
```

Das lädt das Plugin nur für diese eine Sitzung und installiert nichts. Frag „wie groß ist die Varianz von 5, 7, 8, 9 und 11?“ Zum Vergleich im selben Ordner nur `claude` starten und noch einmal fragen.

</details>

<details>
<summary><b>Was es speichert und wie du es wieder loswirst</b></summary>

- **Es drängt sich nicht auf.** Der Hinweis beim Start kommt nur in Ordnern mit Kursunterlagen, nicht in Programmierprojekten. superpowers, ein großes Plugin fürs Programmieren, war in allen 106 gemessenen Gesprächen mit superteaching daneben installiert und funkte nie dazwischen. In jede Sitzung bringt es etwa 280 Tokens mit.
- **Es merkt sich alles in einer Datei**, `study-progress.json` in deinem Benutzerordner. Das Plugin schickt sie nirgendwohin, aber was Claude daraus liest, geht wie jede Nachricht an Anthropic.
- **Es startet kleine Python-Skripte** und sieht beim Start die Dateinamen in deinem Ordner an. [Was es speichert und welche Programme es aufruft](plugins/superteaching/README.md) (Englisch)
- **Keine Altklausuren?** Dann plant es nach Kapiteln.
- **Wieder loswerden:** im Terminal `claude plugin uninstall superteaching`.

</details>

## Was es nicht kann

Es lohnt sich bei mehreren Klausuren. Bevor du es installierst:

- **Mehr Punkte auf einem Aufgabenblatt bringt es nicht.** Claude allein löst Klausuren schon genauso gut. Ob man mit dem Plugin mehr lernt, hat niemand gemessen.
- **Für eine einzelne Klausur reichen vielleicht [sechs Sätze](#vielleicht-brauchst-du-es-gar-nicht).** Mit den ersten vier merkt sich Claude Fehler und nennt die Seite genauso zuverlässig.
- **Es kostet nichts extra, verbraucht deinen Claude-Tarif aber schneller:** 0,32 $ statt 0,20 $ für ein gemessenes Gespräch, zum Listenpreis.
- **Windows ist bisher nur automatisch getestet.** Excel- und PowerPoint-Dateien werden dort unvollständig gelesen.
- **Wenige Läufe, erfundene Kurse.** Antworten können falsch sein, deshalb steht die Seite dabei. [So wurde gemessen](benchmark/README.md) (Englisch)

Es hilft nicht bei laufenden Prüfungen, in denen KI verboten ist, und verbirgt KI-Nutzung nicht.

<details>
<summary><b>Gemessen, nicht versprochen: die Zahlen</b></summary>

Dieselben Gespräche in denselben Ordnern, dreimal: Claude allein, Claude mit vier Sätzen Anleitung in einer Datei und Claude mit dem Plugin. Programme prüfen die Antworten, ein Modell schreibt nur heraus, was sie nicht lesen können.

| Claude Sonnet | allein | mit vier Sätzen | mit superteaching |
|---|---:|---:|---:|
| Nimmt die Regel deines Kurses und nennt Datei und Seite, in Ordnern mit 30 bis 254 Dateien | 0 von 6 | 12 von 12 | 12 von 12 |
| Sagt es, wenn deine Unterlagen nichts dazu enthalten | 0 von 4 | 4 von 4 | 4 von 4 |
| Du hast geübt: weiß am nächsten Tag, was falsch war | 0 von 6 | 8 von 8 | 8 von 8 |
| Du hast eine Lösung prüfen lassen: weiß am nächsten Tag, was falsch war | 0 von 3 | 3 von 3 | 4 von 4 |
| Du hast für zwei Klausuren geplant: nennt drei Tage später noch die Termine | 0 von 3 | 0 von 4, mit sechs 2 von 3 | 4 von 4 |
| Kosten eines dieser Gespräche, Listenpreis | 0,20 $ | 0,22 $ | 0,32 $ |

**Außer bei mehreren Klausuren ist die mittlere Spalte hier so gut wie die rechte, und sie ist billiger.** Jedes Gespräch lief zwei- bis viermal, bis das Ergebnis klar war, darum sind die Zahlen hinter „von“ verschieden. Die Gespräche sind in deinem Claude-Tarif enthalten, die Beträge zeigen nur, wie schnell sie ihn aufbrauchen.

- **Welche Antwort hättest du lieber?** Zwei KI-Leser haben Gesprächspaare verglichen, ohne zu wissen, auf welcher Seite das Plugin war. Zuerst wählten sie das Plugin beim Üben nur 1 von 22 Mal und bei Lernplänen 5 von 26 Mal. Nach meinen Änderungen wählten sie es beim Üben und Prüfen **16 von 18** Mal und bei Lernplänen **21 von 26** Mal. Nach den letzten Reparaturen wurden die Pläne nicht noch einmal verglichen. Gegen die vier Sätze war es beim Üben und Prüfen nie ein klarer Sieg.
- **In meinem eigenen Semester** (134 Dateien, zwölf Fragen, Claude Opus, eine frühere Fassung) habe ich aus jedem Paar die bessere Antwort gewählt, ohne gesagt zu bekommen, welche von wem ist: 9-mal das Plugin, 3-mal Claude allein. Meine Schwelle, vorher festgelegt, war 10. Ganz blind war es nicht: Nur die Antworten mit Plugin enden mit einer Quellenzeile.
- **Mehr Punkte:** nicht messbar. Sonnet holte in drei Klausuren 180 von 180 mit und ohne Plugin, Haiku 177,6 mit und 176,8 ohne.

Kurse und Gespräche sind erfunden und kurz, einen Kurs hat ein anderer KI-Agent geschrieben, der das Plugin nicht ansehen durfte. [Alle Läufe, die verlorenen Runden und was noch schwach ist](benchmark/README.md) (Englisch)

</details>

<details>
<summary><b>Alle Grenzen</b></summary>

- Antworten können falsch sein. Deshalb steht die Seite dabei.
- Alle Klausuren und Gespräche der Messung sind selbst erstellt, Fotos und Handschrift sind nachgemacht. Es sind wenige Läufe.
- Wird die Zeit knapp, können Fehler in kleinen Themen aus dem Plan fallen. Dann nennt es diese Themen.
- Ob man damit mehr lernt, hat niemand gemessen. Die Abstände der Wiederholungen sind aus Forschung zum verteilten Lernen abgeleitet, die Reihenfolge der Themen ist eine Faustregel.
- PDF durchsuchen geht auf dem Mac ohne Zusatzprogramm, sonst mit `poppler`. Fotos entzerren und Text darin lesen klappt am besten auf dem Mac mit den Xcode-Werkzeugen. Windows ist nur automatisch getestet, [siehe oben](#installieren).
- Wer Claude im Benutzerordner startet und sehr viele Skills installiert hat, bei dem kann das Plugin übersehen werden. Dann im Kursordner starten oder `/superteaching:solve` selbst schreiben.
- Es hilft nicht bei laufenden Prüfungen, in denen KI verboten ist, und verbirgt KI-Nutzung nicht.

</details>

## Vielleicht brauchst du es gar nicht

Du hast nur eine Klausur vor dir? Kopier diese Sätze in eine Datei und probier das zuerst. Bei mehreren Klausuren war das Plugin besser.

<details>
<summary><b>Die sechs Sätze zum Kopieren</b></summary>

Claude allein bekam keinen Hinweis, in die Dateien zu sehen oder sich etwas zu merken. Schreib das in eine Datei namens `CLAUDE.md` in deinem Kursordner, dann macht es beides:

```
Wenn ich etwas zu einem meiner Fächer frage: Sieh zuerst in den Kursdateien in diesem Ordner nach, rechne nach der Regel des Kurses und nenne Datei und Seite. Steht dort nichts dazu, sag es.
Wenn ich übe oder eine Lösung prüfen lasse: Schreib jeden Fehler sofort mit Datum in fehler.md. Frage ich, was ich lernen soll, lies zuerst fehler.md und die Altklausuren.
```

Das ist die mittlere Spalte der Tabelle unter „Gemessen, nicht versprochen“. Hast du mehrere Klausuren vor dir, schreib das dazu, sonst sind die Termine im nächsten Gespräch weg:

```
Nenne ich Klausurtermine oder machst du mir einen Lernplan: Schreib beides in lernplan.md und hake dort ab, was ich geschafft habe. Frage ich, was ich lernen soll, lies auch lernplan.md zuerst.
```

Mit allen sechs Sätzen bestand Claude im Gespräch mit zwei Klausuren 11 von 12 Prüfungen, das Plugin 16 von 16. Das sind vier Prüfungen je Lauf.

- **Nimm die Sätze**, wenn du eine Klausur vor dir hast oder die Dateien und Anweisungen selbst pflegen willst.
- **Nimm das Plugin**, wenn du mehrere Klausuren hast oder nichts schreiben und pflegen willst. Ein Programm statt Claudes Schätzung sagt dir, wann jedes Thema wiederkommt, was nicht mehr passt und wie viele Tage du noch verlieren darfst.

</details>

## Warum hier kein Agententeam arbeitet

Zuerst habe ich ein Team aus 17 Agenten gebaut. Dann habe ich gemessen: Besser als Claude Sonnet allein war es nicht. Übrig geblieben ist dieses Plugin: zwei Skills und ein paar kleine Skripte.

<details>
<summary><b>Was genau passiert ist</b></summary>

Zuerst habe ich ein Team aus 17 Agenten gebaut. Dann habe ich gemessen: Besser als Claude Sonnet allein war es nicht. Auf acht selbst erstellten Klausuren holten alle Varianten 478,6 von 480 Punkten, das Team kostete das 1,8-Fache, mit unabhängiger Zweitlösung das 4,2-Fache. Nur dem kleineren Modell Haiku half die Zweitlösung, von 445 auf 470 Punkte, für das Neunfache an Kosten.

Übrig geblieben ist dieses Plugin: zwei Skills, ein paar kleine Skripte, kein Agententeam. Statt Claude besser lösen zu lassen, ergänzt es, was Claude nicht von sich aus tut. Die ganze Geschichte steht auf der [englischen Seite](README.md#why-there-is-no-agent-team-in-here), das Team liegt weiter in `claude/` und hat eine [eigene Anleitung](docs/agentensystem.md).

</details>

---

Hat es dir geholfen, oder lag es daneben? [Schreib mir](https://github.com/masiv42/superteaching/issues), auf Deutsch oder Englisch. Beiträge sind auch willkommen.

Code und Texte sind größtenteils mit Claude Code geschrieben. Privates Projekt, keine Verbindung zu Anthropic. [Was das Plugin speichert und welche Programme es aufruft](plugins/superteaching/README.md) (Englisch). [MIT-Lizenz](LICENSE).
