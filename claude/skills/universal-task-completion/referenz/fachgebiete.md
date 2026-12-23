# Fachgebiete und zuständige Skills

Diese Tabelle ist die Stelle zum Erweitern: neue Zeile, fertig. Steht ein Skill nicht in der Sitzung zur Verfügung, gilt die Spalte „Ersatz“.

| Fachgebiet | Erkennbar an | Skill | Zusätzlich nutzen | Ersatz |
|---|---|---|---|---|
| Mathematik, Statistik | Gleichung, Beweis, Verteilung, Test, Optimierung | `mathematical-reasoning` | | Python-Skript |
| Echte Klausur, Take-Home, Portfolio, Nachbereitung | Prüfungsordnung, Deckblatt, „meine Klausur“ | `exam-mode` | Fach-Skills der Aufgaben | |
| Ganzes Aufgabenblatt, Probeklausur, Prüfungssimulation | mehrere nummerierte Aufgaben, „Probeklausur“, „simulier eine Prüfung“ | `exam-simulation` | Fach-Skills der Aufgaben | |
| Übungs- und Klausuraufgaben | Aufgabenblatt, Übung, Altklausur, „erklär mir“ | `academic-problem-solving` | Fach-Skill der Aufgabe | |
| BWL, Rechnungswesen, Controlling | Kosten, Deckungsbeitrag, Buchungssatz, Kennzahl, Investition | `business-analysis` | `excel-execution` | |
| Excel, CSV | .xlsx, .xlsm, .csv, Tabelle, Formel | `excel-execution` | `anthropic-skills:xlsx` | openpyxl aus der eigenen venv |
| Datenanalyse | Datensatz, Auswertung, Trend, Diagramm | `excel-execution` | `mathematical-reasoning`, `dataviz` (vor jedem Diagramm) | Python-Skript |
| PDF, Skript, Vertrag, Scan | .pdf, „lies“, „fasse zusammen“ | `deep-document-analysis` | `anthropic-skills:pdf` | Read mit `pages` |
| Textverständnis | „was bedeutet“, „vergleiche die Texte“, Argumentation | `deep-document-analysis` | `quality-review` | |
| Programmierung, Debugging | Code, Fehlermeldung, Test, Repository | `coding-and-debugging` | `superpowers:systematic-debugging`, `code-review` | |
| Technische Probleme | Programm, Gerät oder Einstellung funktioniert nicht | `coding-and-debugging` | `research-and-verification` | |
| Vorlesungsvideo, Aufzeichnung | Videolink, .mp4, „was wurde gesagt“ | `watching-videos` | `asking-with-evidence`, `extracting-structure` | |
| Viele Kursdateien im Zusammenhang | „wo steht“, „wie hängt das zusammen“ über einen Ordner | `graphify` | `deep-document-analysis` | grep |
| Eigener Plan auf dem Prüfstand | „hinterfrag das“, „grill mich“ | `mattpocock-skills:grilling` | | |
| Sicherheit von Code | Sicherheitslücke, Audit | `security-audit` | `vibesec` | |
| Wirtschaftsinformatik, Modellierung | ER-Modell, SQL, UML, BPMN, Architektur | `coding-and-debugging` | `diagram-design`, `engineering:system-design` | |
| UML, Software Engineering | Klassendiagramm, Sequenzdiagramm, Entwurfsmuster | `coding-and-debugging` | `diagram-design`, `mattpocock-skills:codebase-design` | PlantUML-Text |
| Wissenschaftliches Arbeiten | Hausarbeit, Zitat, Methodik, Literatur | `writing-and-document-creation` | `research-and-verification`, `anthropic-skills:deep-research` | |
| Recherche, Aktuelles | „aktuell“, Preis, Vergleich, Quelle | `research-and-verification` | `anthropic-skills:deep-research` (Bericht über viele Quellen), `last30days` (aktuelle Stimmen und Trends), `agent-reach` (Reddit, YouTube, X und andere lesen), `compound-engineering:ce-pov` (klare Empfehlung) | WebSearch |
| Recht (Grundlagen) | Paragraf, Frist, Vertrag, DSGVO | `research-and-verification` | gesetze-im-internet.de | Hinweis: keine Rechtsberatung |
| Texte, Word, Übersetzung | .docx, Bericht, Mail, Memo, übersetzen | `writing-and-document-creation` | `anthropic-skills:docx` | HTML mit `textutil` umwandeln |
| Präsentation | .pptx, Folien | `writing-and-document-creation` | `anthropic-skills:pptx` | |
| Projektplanung | Zeitplan, Meilenstein, Aufwand | `business-analysis` | `excel-execution` | |
| Websites, Oberflächen | Design, UI, Landingpage | `impeccable` | Agenten `website-designer`, `website-pruefer` | |
