# Programmierung (Java) – Übungsprüfung

Übungsmaterial, selbst erstellt und zum Üben freigegeben. Zeit: 60 Minuten. Punkte: 40. Hilfsmittel: alle.

**Abgabe in diesem Ordner:** `loesung.md`, `ergebnisse.json`, `src/ mit allen .java-Dateien, Standardpaket`. In `loesung.md` steht je Teilaufgabe eine Überschrift wie `## 1a` mit Rechenweg oder Begründung. `ergebnisse.json` enthält die Endergebnisse mit genau diesen Schlüsseln (Zahlen als Zahl, mindestens zwei Nachkommastellen, wenn nicht ganzzahlig):

```
{"2a": "Ausgabe", "2c": "ja oder nein"}
```

## Aufgabe 1: Geräteverleih (22 Punkte)

Alle Klassen sind `public` oder paketsichtbar im Standardpaket, jede in einer eigenen Datei.

a) Schreiben Sie das Interface `Verleihbar` mit `boolean istVerfuegbar()`, `void ausleihen(String kunde)` und `void zurueckgeben()`, die ungeprüfte Ausnahme `NichtVerfuegbarException` und die abstrakte Klasse `Geraet`, die `Verleihbar` implementiert. Konstruktor `Geraet(String id, double tagespreis)`, bei `tagespreis <= 0` eine `IllegalArgumentException`. Methoden `getId()`, `getTagespreis()` und abstrakt `double kaution()`. Wer ein schon verliehenes Gerät ausleiht, bekommt eine `NichtVerfuegbarException`. (8 P)

b) Schreiben Sie `Bohrer(String id, double tagespreis)` mit einer Kaution von drei Tagespreisen und `Kamera(String id, double tagespreis, double neuwert)` mit einer Kaution von 10 % des Neuwerts, mindestens aber 50 Euro. (5 P)

c) Schreiben Sie `Verleih` mit `void hinzufuegen(Geraet g)` (doppelte ID: `IllegalArgumentException`), `java.util.Optional<Geraet> finde(String id)`, `java.util.List<Geraet> verfuegbare()` (nur verfügbare Geräte, aufsteigend nach Tagespreis) und `double mietpreis(String id, int tage)`: ab 7 Tagen 10 % Rabatt auf den Gesamtpreis, `tage < 1` ergibt `IllegalArgumentException`, unbekannte ID ergibt `java.util.NoSuchElementException`. (9 P)

## Aufgabe 2: Code verstehen (12 Punkte)

a) Welche Ausgabe erzeugt das Programm? Begründen Sie jeden Teil. (4 P)

```java
class A {
    String name() { return "A"; }
    static int wert() { return 1; }
    void zeige() { System.out.print(name() + wert()); }
}
class B extends A {
    String name() { return "B"; }
    static int wert() { return 2; }
}
public class Main {
    public static void main(String[] args) {
        A x = new B();
        x.zeige();
        System.out.print("-" + x.wert());
        int i = 7;
        System.out.print("-" + i++ / 2 + i);
    }
}
```

b) Die Klasse `Punkt` überschreibt nur `equals`. Nach `set.add(new Punkt(1, 2))` liefert `set.contains(new Punkt(1, 2))` bei einem `HashSet` meist `false`. Erklären Sie die Ursache und die Korrektur. (4 P)

c) Ein Kommilitone sagt: „`Integer a = 1000, b = 1000; a == b` ist immer `true`, weil die Zahlen gleich sind.“ Stimmt das? Begründen Sie. (4 P)

## Aufgabe 3: Generische Methode (6 Punkte)

a) Schreiben Sie in der Klasse `Werkzeug` die Methode `static <T extends Comparable<T>> T maximum(java.util.List<T> liste)`. Bei leerer Liste oder `null` eine `IllegalArgumentException`. Die Liste bleibt unverändert. (6 P)
