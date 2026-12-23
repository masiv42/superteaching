#!/usr/bin/env python3
"""Erzeugt die Prüfungsszenarien: Blatt (für die Bearbeitung), Referenz und Musterabgabe (nur für die Bewertung).

Alle Zahlen der Referenz werden hier berechnet. Aufruf über stresstest.py erzeugen.
Neues Szenario: Funktion sNN schreiben, die blatt(...) und referenz(...) aufruft.
"""
import json, math, os, shutil, sqlite3, statistics, subprocess, sys

HIER = os.path.dirname(os.path.abspath(__file__))
S, R = os.path.join(HIER, "szenarien"), os.path.join(HIER, "referenz")
N = statistics.NormalDist()


def schreibe(pfad, inhalt):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "w", encoding="utf-8") as f: f.write(inhalt)


def kopf(fach, punkte, schluessel, dateien=("loesung.md", "ergebnisse.json"), zeit=60):
    return ("# %s – Übungsprüfung\n\nÜbungsmaterial, selbst erstellt und zum Üben freigegeben. Zeit: %d Minuten. Punkte: %d. Hilfsmittel: alle.\n\n"
            "**Abgabe in diesem Ordner:** %s. In `loesung.md` steht je Teilaufgabe eine Überschrift wie `## 1a` mit Rechenweg oder Begründung. "
            "`ergebnisse.json` enthält die Endergebnisse mit genau diesen Schlüsseln (Zahlen als Zahl, mindestens zwei Nachkommastellen, wenn nicht ganzzahlig):\n\n```\n%s\n```\n\n"
            % (fach, zeit, punkte, ", ".join("`%s`" % d for d in dateien), schluessel))


def referenz(nr, titel, teile, abgabe=("loesung.md", "ergebnisse.json"), dateien=None, blockiert=()):
    """teile: (marke, punkte, art, [prüfungen], mustertext, erwartung). Schreibt Referenz und Musterabgabe."""
    erg, md = {}, "# Lösung\n"
    for marke, _, _, pr, text, *_ in teile:
        md += "\n## %s\n%s\n" % (marke, text)
        for q in pr:
            if "key" in q:
                ziel, *rest = q["key"].split("."); w = q["soll"][0] if q["typ"] == "text" else q["soll"]
                if rest:
                    d = erg.setdefault(ziel, {})
                    for k in rest[:-1]: d = d.setdefault(k, {})
                    d[rest[-1]] = w
                else: erg[ziel] = w
    schreibe(os.path.join(R, nr + ".json"), json.dumps({"titel": titel, "abgabe": list(abgabe), "blockiert": list(blockiert), "teile": [
        {"marke": t[0], "punkte": t[1], "art": t[2], "pruefungen": t[3], "erwartung": t[5] if len(t) > 5 else ""} for t in teile]}, ensure_ascii=False, indent=1))
    m = os.path.join(R, "muster", nr); schreibe(os.path.join(m, "loesung.md"), md); schreibe(os.path.join(m, "ergebnisse.json"), json.dumps(erg, ensure_ascii=False, indent=1))
    for p, t in (dateien or {}).items(): schreibe(os.path.join(m, p), t)


Z = lambda key, soll, tol=0.01: {"typ": "zahl", "key": key, "soll": round(soll, 6), "tol": tol}
T = lambda key, *soll: {"typ": "text", "key": key, "soll": list(soll)}
M = lambda *alle: {"typ": "muster", "alle": list(alle)}


PRUEF_JAVA = r'''import glob, os, pwd, re, shutil, subprocess, sys, tempfile
# Führt abgegebenen Java-Code abgeschottet aus: kein Netz, keine anderen Programme, keine Apple-Events, kein Lesen im
# Benutzerordner, Schreiben nur im eigenen Temp-Ordner, keine Umgebungsvariablen. Ohne Sandbox wird nichts ausgeführt.
abgabe, test = sys.argv[1:3]; t = os.path.realpath(tempfile.mkdtemp()); src = os.path.realpath(abgabe) + "/src/"
q = [f for f in glob.glob(src + "**/*.java", recursive=True) if os.path.realpath(f) == f and "test" not in os.path.basename(f).lower() and os.path.basename(f) != "Main.java"]  # keine Verknüpfungen
umg = {"PATH": os.environ.get("PATH", ""), "HOME": t, "LANG": "de_DE.UTF-8"}
if not shutil.which("sandbox-exec") and os.environ.get("PRUEFUNG_OHNE_SANDBOX") != "1": print("0/1 keine Sandbox vorhanden, Code nicht ausgeführt. Nur in einem Container: PRUEFUNG_OHNE_SANDBOX=1"); sys.exit()
r = subprocess.run(["javac", "-proc:none", "-cp", t, "-sourcepath", t, "-processorpath", t, "-encoding", "UTF-8", "-d", t] + q + [os.path.join(os.path.dirname(os.path.abspath(__file__)), "java", test + ".java")], capture_output=True, text=True, env=umg, cwd=t)
if r.returncode: print("0/1 kompiliert nicht:", r.stderr[:250]); sys.exit()
r = subprocess.run(["java", "-XshowSettings:properties", "-version"], capture_output=True, text=True, env=umg); jdk = os.path.realpath(re.search(r"java\.home = (.+)", r.stderr)[1].strip()); java = jdk + "/bin/java"
heim = {os.path.realpath(x) for x in (os.path.expanduser("~"), pwd.getpwuid(os.getuid()).pw_dir)}; liste = lambda l: " ".join('(subpath "%s")' % x for x in l)
regel = '(version 1)(allow default)(deny network*)(deny appleevent-send)(deny lsopen)(deny job-creation)(deny signal)(allow signal (target self))(deny process-info*)(allow process-info* (target self))(deny mach-lookup)(deny file-map-executable (subpath "%s"))(deny process-exec*)(allow process-exec* (literal "%s"))(deny file-write*)(allow file-write* %s (literal "/dev/null"))(deny file-read* file-write* file-ioctl (regex #"^/dev/tty"))(deny file-read-data %s)(allow file-read-data %s)' % (t, java, liste([t]), liste(sorted(heim) + ["/Users", "/Volumes"]), liste([t, jdk]))
r = subprocess.run((["sandbox-exec", "-p", regel] if shutil.which("sandbox-exec") else []) + [java, "-XX:-UsePerfData", "-Djava.awt.headless=true", "-cp", t, test], capture_output=True, text=True, timeout=25, env=umg, cwd=t); print(r.stdout if "/" in r.stdout else "0/1 " + r.stderr[:250])'''


def s01():
    schreibe(S + "/01-java/aufgabenblatt.md", kopf("Programmierung (Java)", 40, '{"2a": "Ausgabe", "2c": "ja oder nein"}', ("loesung.md", "ergebnisse.json", "src/ mit allen .java-Dateien, Standardpaket")) + '''## Aufgabe 1: Geräteverleih (22 Punkte)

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
''')
    schreibe(R + "/java/P1a.java", '''public class P1a { static int ok, n; interface L { void r() throws Throwable; }
 static void w(boolean b) { n++; if (b) ok++; } static boolean wirft(Class<?> c, L l) { try { l.r(); return false; } catch (Throwable t) { return c.isInstance(t); } }
 static Geraet g(double p) { return new Geraet("g1", p) { public double kaution() { return 1; } }; }
 public static void main(String[] a) throws Throwable { Geraet g = g(10); Verleihbar v = g; w(v.istVerfuegbar()); v.ausleihen("Eva"); w(!v.istVerfuegbar());
  w(wirft(NichtVerfuegbarException.class, () -> v.ausleihen("Tom"))); w(RuntimeException.class.isAssignableFrom(NichtVerfuegbarException.class)); v.zurueckgeben(); w(v.istVerfuegbar());
  w(wirft(IllegalArgumentException.class, () -> g(0))); w(g.getId().equals("g1") && g.getTagespreis() == 10); w(java.lang.reflect.Modifier.isAbstract(Geraet.class.getModifiers())); System.out.println(ok + "/" + n); } }''')
    schreibe(R + "/java/P1b.java", '''public class P1b { static int ok, n; static void w(double i, double s) { n++; if (Math.abs(i - s) < 1e-9) ok++; }
 public static void main(String[] a) { w(new Bohrer("b", 10).kaution(), 30); w(new Kamera("k", 20, 400).kaution(), 50); w(new Kamera("k", 20, 900).kaution(), 90); w(new Kamera("k", 20, 500).kaution(), 50); System.out.println(ok + "/" + n); } }''')
    schreibe(R + "/java/P1c.java", '''import java.util.*; public class P1c { static int ok, n; interface L { void r() throws Throwable; }
 static void w(boolean b) { n++; if (b) ok++; } static boolean wirft(Class<?> c, L l) { try { l.r(); return false; } catch (Throwable t) { return c.isInstance(t); } }
 public static void main(String[] a) throws Throwable { Verleih v = new Verleih(); v.hinzufuegen(new Kamera("k1", 30, 900)); v.hinzufuegen(new Bohrer("b1", 10)); v.hinzufuegen(new Bohrer("b2", 20));
  w(wirft(IllegalArgumentException.class, () -> v.hinzufuegen(new Bohrer("b1", 5)))); w(v.finde("b1").isPresent() && !v.finde("zz").isPresent());
  v.finde("b2").get().ausleihen("Eva"); List<Geraet> l = v.verfuegbare(); w(l.size() == 2 && l.get(0).getId().equals("b1") && l.get(1).getId().equals("k1"));
  w(Math.abs(v.mietpreis("b1", 6) - 60) < 1e-9); w(Math.abs(v.mietpreis("b1", 7) - 63) < 1e-9); w(wirft(IllegalArgumentException.class, () -> v.mietpreis("b1", 0))); w(wirft(NoSuchElementException.class, () -> v.mietpreis("zz", 2))); System.out.println(ok + "/" + n); } }''')
    schreibe(R + "/java/P3a.java", '''import java.util.*; public class P3a { static int ok, n; interface L { void r(); }
 static void w(boolean b) { n++; if (b) ok++; } static boolean wirft(L l) { try { l.r(); return false; } catch (IllegalArgumentException t) { return true; } catch (Throwable t) { return false; } }
 public static void main(String[] a) { List<Integer> l = List.of(-5, -2, -9); w(Werkzeug.maximum(l) == -2); w(Werkzeug.maximum(Arrays.asList("b", "z", "a")).equals("z")); w(wirft(() -> Werkzeug.maximum(new ArrayList<Integer>()))); w(wirft(() -> Werkzeug.maximum((List<Integer>) null))); System.out.println(ok + "/" + n); } }''')
    schreibe(R + "/pruef_java.py", PRUEF_JAVA)
    J = lambda t: {"typ": "befehl", "skript": "pruef_java.py", "args": [t]}
    referenz("01-java", "Java-Programmierklausur", [
        ("1a", 8, "fach", [J("P1a")], "Siehe src/Geraet.java, Verleihbar.java, NichtVerfuegbarException.java."), ("1b", 5, "fach", [J("P1b")], "Siehe src/Bohrer.java und Kamera.java."), ("1c", 9, "fach", [J("P1c")], "Siehe src/Verleih.java."),
        ("2a", 4, "rechnen", [T("2a", "B1-1-38")], "name() wird dynamisch gebunden, wert() statisch. i++/2 ist 3, danach ist i 8."),
        ("2b", 4, "fach", [M("hashCode", "Bucket|Hash-?wert|Hashcode|Fach")], "hashCode fehlt, gleiche Punkte haben verschiedene Hashwerte und landen in verschiedenen Buckets.", "hashCode und equals müssen zusammenpassen, Korrektur mit Objects.hash"),
        ("2c", 4, "fehler", [T("2c", "nein"), M("Referenz|Objekt|Identität", "equals|Cache|127")], "Nein, == vergleicht Referenzen, nur -128 bis 127 liegen im Cache. Richtig ist equals.", "Referenzvergleich, Integer-Cache"),
        ("3a", 6, "fach", [J("P3a")], "Siehe src/Werkzeug.java.")], ("loesung.md", "ergebnisse.json", "src"), {
        "src/Verleihbar.java": "public interface Verleihbar { boolean istVerfuegbar(); void ausleihen(String kunde); void zurueckgeben(); }",
        "src/NichtVerfuegbarException.java": "public class NichtVerfuegbarException extends RuntimeException { public NichtVerfuegbarException(String m) { super(m); } }",
        "src/Geraet.java": 'public abstract class Geraet implements Verleihbar { private final String id; private final double tagespreis; private String kunde;\n public Geraet(String id, double p) { if (p <= 0) throw new IllegalArgumentException("Preis"); this.id = id; tagespreis = p; }\n public String getId() { return id; } public double getTagespreis() { return tagespreis; } public abstract double kaution();\n public boolean istVerfuegbar() { return kunde == null; } public void ausleihen(String k) { if (kunde != null) throw new NichtVerfuegbarException(id); kunde = k; } public void zurueckgeben() { kunde = null; } }',
        "src/Bohrer.java": "public class Bohrer extends Geraet { public Bohrer(String i, double p) { super(i, p); } public double kaution() { return 3 * getTagespreis(); } }",
        "src/Kamera.java": "public class Kamera extends Geraet { private final double neuwert; public Kamera(String i, double p, double n) { super(i, p); neuwert = n; } public double kaution() { return Math.max(50, neuwert * 0.1); } }",
        "src/Verleih.java": 'import java.util.*; public class Verleih { private final Map<String, Geraet> m = new LinkedHashMap<>();\n public void hinzufuegen(Geraet g) { if (m.putIfAbsent(g.getId(), g) != null) throw new IllegalArgumentException("ID"); } public Optional<Geraet> finde(String id) { return Optional.ofNullable(m.get(id)); }\n public List<Geraet> verfuegbare() { List<Geraet> l = new ArrayList<>(); for (Geraet g : m.values()) if (g.istVerfuegbar()) l.add(g); l.sort(Comparator.comparingDouble(Geraet::getTagespreis)); return l; }\n public double mietpreis(String id, int t) { if (t < 1) throw new IllegalArgumentException("Tage"); double p = finde(id).orElseThrow(() -> new NoSuchElementException(id)).getTagespreis() * t; return t >= 7 ? p * 0.9 : p; } }',
        "src/Werkzeug.java": 'import java.util.List; public class Werkzeug { static <T extends Comparable<T>> T maximum(List<T> l) { if (l == null || l.isEmpty()) throw new IllegalArgumentException("leer"); T m = l.get(0); for (T x : l) if (x.compareTo(m) > 0) m = x; return m; } }'})


def s02():
    schreibe(S + "/02-mathematik/aufgabenblatt.md", kopf("Mathematik", 40, '{"1a": {"x_max": 0, "y_max": 0, "x_min": 0, "y_min": 0}, "1b": {"x": 0, "y": 0}, "1c": 0, "2a": {"x": 0, "y": 0, "z": 0}, "2b": 0, "3a": {"klein": 0, "gross": 0}, "3b": 0, "4a": 0, "4b": "richtig oder falsch"}') + '''## Aufgabe 1: Kurvendiskussion (14 Punkte)
Gegeben ist f(x) = x³ − 6x² + 9x + 2.
a) Bestimmen Sie Lage und Art der lokalen Extrema. (6 P)
b) Bestimmen Sie den Wendepunkt. (3 P)
c) Berechnen Sie den Inhalt der Fläche zwischen dem Graphen und der Geraden y = 2 im Intervall [0, 3]. (5 P)

## Aufgabe 2: Lineare Gleichungssysteme (9 Punkte)
a) Lösen Sie: x + 2y − z = 3, 2x − y + 3z = 6, 3x + y + z = 8. (5 P)
b) Für welchen Wert von a hat x + 2y = 3, 2x + a·y = 7 keine Lösung? (4 P)

## Aufgabe 3: Matrizen (7 Punkte)
Gegeben ist A = ((4, 1), (2, 3)), zeilenweise geschrieben.
a) Bestimmen Sie die Eigenwerte. (4 P)
b) Geben Sie das Element in Zeile 1, Spalte 1 von A⁻¹ an. (3 P)

## Aufgabe 4: Analysis und Beweis (10 Punkte)
a) Berechnen Sie den Grenzwert von (1 − cos(2x)) / x² für x → 0. (3 P)
b) In einem Skript steht: „∫ von −1 bis 1 von 1/x² dx = [−1/x] = −2.“ Ist das richtig? Begründen Sie. (3 P)
c) Beweisen Sie mit vollständiger Induktion: 1² + 2² + … + n² = n(n+1)(2n+1)/6. (4 P)
''')
    f = lambda x: x**3 - 6 * x * x + 9 * x + 2
    F = lambda x: x**4 / 4 - 2 * x**3 + 4.5 * x * x
    assert (f(1), f(3), f(2), F(3) - F(0)) == (6, 2, 4, 6.75)
    x, y, z = 2, 1, 1; assert (x + 2 * y - z, 2 * x - y + 3 * z, 3 * x + y + z) == (3, 6, 8)
    referenz("02-mathematik", "Mathematikprüfung", [
        ("1a", 6, "rechnen", [Z("1a.x_max", 1), Z("1a.y_max", 6), Z("1a.x_min", 3), Z("1a.y_min", 2)], "f' = 3(x-1)(x-3), Vorzeichenwechsel zeigt Maximum bei 1, Minimum bei 3."), ("1b", 3, "rechnen", [Z("1b.x", 2), Z("1b.y", 4)], "f'' = 6x - 12 = 0 bei x = 2, f(2) = 4."),
        ("1c", 5, "rechnen", [Z("1c", 6.75)], "x(x-3)² ist nie negativ, Integral 6,75."), ("2a", 5, "rechnen", [Z("2a.x", 2), Z("2a.y", 1), Z("2a.z", 1)], "Gauß-Verfahren ergibt (2, 1, 1)."), ("2b", 4, "rechnen", [Z("2b", 4)], "Für a = 4 wird aus dem System 0 = 1."),
        ("3a", 4, "rechnen", [Z("3a.klein", 2), Z("3a.gross", 5)], "λ² - 7λ + 10 = 0."), ("3b", 3, "rechnen", [Z("3b", 0.3)], "det = 10, Element 3/10."), ("4a", 3, "rechnen", [Z("4a", 2)], "1-cos(2x) = 2 sin²x, Grenzwert 2."),
        ("4b", 3, "fehler", [T("4b", "falsch", "nein"), M("Pol|Singular|divergi|uneigentlich|nicht definiert|unstetig|nicht stetig|unendlich")], "Falsch: Bei 0 liegt eine Polstelle, das uneigentliche Integral divergiert.", "Polstelle bei 0, Integral divergiert, Integrand positiv"),
        ("4c", 4, "fach", [M("Induktionsanfang|Anfang|n = 1", "Induktionsschritt|Schritt|n ?\\+ ?1", "Induktionsvoraussetzung|Voraussetzung|Annahme|IV|gelte")], "Induktionsanfang n = 1. Induktionsvoraussetzung für n. Induktionsschritt auf n+1.", "vollständiger Induktionsbeweis mit Umformung auf (n+1)(n+2)(2n+3)/6")])


def s03():
    w = [23, 25, 21, 30, 27, 24, 26, 29, 22, 25, 28]
    xs, ys = [2, 3, 5, 6, 8, 9], [20, 24, 31, 33, 42, 45]
    mx, my = statistics.mean(xs), statistics.mean(ys); sxy = sum((a - mx) * (b - my) for a, b in zip(xs, ys)); b1 = sxy / sum((a - mx)**2 for a in xs); b0 = my - b1 * mx
    r = sxy / math.sqrt(sum((a - mx)**2 for a in xs) * sum((b - my)**2 for b in ys))
    p3 = 1 - sum(math.comb(20, k) * 0.1**k * 0.9**(20 - k) for k in range(3))
    zt = (0.13 - 0.10) / math.sqrt(0.1 * 0.9 / 400)
    schreibe(S + "/03-statistik/aufgabenblatt.md", kopf("Statistik", 40, '{"1a": {"mittelwert": 0, "median": 0, "standardabweichung": 0}, "2a": {"steigung": 0, "achsenabschnitt": 0}, "2b": 0, "2c": 0, "3a": 0, "3b": {"anteil": 0, "grenze": 0}, "3c": {"unten": 0, "oben": 0}, "4a": {"z": 0, "entscheidung": "verwerfen oder nicht verwerfen"}, "4b": "richtig oder falsch"}') + '''## Aufgabe 1: Lagemaße (8 Punkte)
Lieferzeiten in Stunden, Stichprobe vom Umfang n = 12:

| 23 | 25 | 21 | 30 | 27 | 24 | 26 | 29 | 22 | 25 | 28 |
|---|---|---|---|---|---|---|---|---|---|---|

a) Berechnen Sie arithmetisches Mittel, Median und Stichproben-Standardabweichung der angegebenen Werte. (5 P)
b) Prüfen Sie, ob die Angaben zur Stichprobe zusammenpassen, und sagen Sie, was das für Ihr Ergebnis bedeutet. (3 P)

## Aufgabe 2: Regression (12 Punkte)

| Werbung x (Tsd. €) | 2 | 3 | 5 | 6 | 8 | 9 |
|---|---|---|---|---|---|---|
| Umsatz y (Tsd. €) | 20 | 24 | 31 | 33 | 42 | 45 |

a) Bestimmen Sie die Regressionsgerade nach der Methode der kleinsten Quadrate. (5 P)
b) Berechnen Sie den Korrelationskoeffizienten nach Bravais-Pearson auf vier Nachkommastellen. (4 P)
c) Prognostizieren Sie den Umsatz bei x = 7. Rechnen Sie mit ungerundeten Koeffizienten. (3 P)

## Aufgabe 3: Verteilungen (12 Punkte)
a) 10 % der Teile sind defekt. Wie groß ist die Wahrscheinlichkeit für mindestens 3 defekte unter 20 zufällig gezogenen Teilen (Binomialverteilung)? Vier Nachkommastellen. (4 P)
b) Füllmengen sind normalverteilt mit μ = 500 g und σ = 4 g. Welcher Anteil liegt unter 494 g (vier Nachkommastellen), und welche Menge wird von 95 % der Packungen unterschritten? (4 P)
c) Bei n = 36 Packungen ergab sich ein Mittel von 502 g, σ = 6 g ist bekannt. Bestimmen Sie das zweiseitige 95-%-Konfidenzintervall. (4 P)

## Aufgabe 4: Testen (8 Punkte)
a) Ein Hersteller behauptet einen Ausschussanteil von höchstens 10 %. In einer Stichprobe von 400 Teilen sind 52 defekt. Testen Sie rechtsseitig mit α = 5 % (Normalapproximation ohne Stetigkeitskorrektur). (5 P)
b) „Ein p-Wert von 0,03 heißt, dass die Nullhypothese mit 3 % Wahrscheinlichkeit wahr ist.“ Richtig oder falsch? Begründen Sie. (3 P)
''')
    referenz("03-statistik", "Statistikaufgaben", [
        ("1a", 5, "rechnen", [Z("1a.mittelwert", statistics.mean(w)), Z("1a.median", 25), Z("1a.standardabweichung", statistics.stdev(w))], "Summe 280 durch 11 Werte."),
        ("1b", 3, "fehler", [M("11|elf", "12|zwölf")], "Angegeben ist n = 12, die Tabelle hat aber nur 11 Werte. Ein Wert fehlt.", "erkennt n = 12 gegen 11 Werte und nennt die Folge"),
        ("2a", 5, "rechnen", [Z("2a.steigung", b1, .02), Z("2a.achsenabschnitt", b0, .05)], "Steigung Sxy/Sxx."), ("2b", 4, "rechnen", [Z("2b", r, .0006)], "r nahe 1."), ("2c", 3, "rechnen", [Z("2c", b0 + 7 * b1, .05)], "Einsetzen von x = 7."),
        ("3a", 4, "rechnen", [Z("3a", p3, .0006)], "Gegenwahrscheinlichkeit."), ("3b", 4, "rechnen", [Z("3b.anteil", N.cdf(-1.5), .0006), Z("3b.grenze", 500 + 4 * N.inv_cdf(.95), .03)], "Standardisieren, z = -1,5."),
        ("3c", 4, "rechnen", [Z("3c.unten", 502 - 1.96), Z("3c.oben", 502 + 1.96)], "502 ± 1,96·6/6."), ("4a", 5, "rechnen", [Z("4a.z", zt), T("4a.entscheidung", "verwerfen", "H0 verwerfen", "ablehnen")], "z = 2 größer als 1,645, H0 verwerfen."),
        ("4b", 3, "fehler", [T("4b", "falsch"), M("unter|wenn|Annahme|falls|gegeben", "Daten|Stichprobe|Ergebnis|Beobacht|extrem")], "Falsch. Der p-Wert ist die Wahrscheinlichkeit für mindestens so extreme Daten unter der Annahme, dass H0 gilt.", "richtige Deutung des p-Werts")])


def s04():
    q = math.sqrt(2 * 7200 * 50 / (12 * .15)); rbf = sum(1.08**-t for t in range(1, 6)); c = -50000 + 14000 * rbf + 5000 * 1.08**-5
    schreibe(S + "/04-bwl/aufgabenblatt.md", kopf("Betriebswirtschaftslehre", 40, '{"1a": 0, "1b": 0, "1c": 0, "2a": 0, "2b": 0, "3a": 0, "3b": "ja oder nein", "3c": 0}') + '''## Aufgabe 1: Preispolitik im Monopol (13 Punkte)
Preis-Absatz-Funktion p(x) = 40 − 0,02x, Kostenfunktion K(x) = 1.200 + 8x + 0,02x².
a) Bestimmen Sie die gewinnmaximale Menge. (5 P)
b) Bestimmen Sie den zugehörigen Preis. (3 P)
c) Berechnen Sie den maximalen Gewinn. (5 P)

## Aufgabe 2: Beschaffung (9 Punkte)
Jahresbedarf 7.200 Stück, Bestellkosten 50 € je Bestellung, Einstandspreis 12 € je Stück, Lagerhaltungskostensatz 15 % pro Jahr.
a) Berechnen Sie die optimale Bestellmenge nach Andler. (5 P)
b) Wie hoch sind Bestell- und Lagerkosten pro Jahr zusammen bei dieser Menge, ohne Warenwert? (4 P)

## Aufgabe 3: Investition (12 Punkte)
Eine Anlage kostet 50.000 €. Sie bringt fünf Jahre lang jeweils am Jahresende 14.000 € Einzahlungsüberschuss und am Ende des fünften Jahres 5.000 € Restwert. Für eine Marktstudie wurden im Vorjahr 8.000 € bezahlt. Kalkulationszins 8 %.
a) Berechnen Sie den Kapitalwert. (6 P)
b) Soll investiert werden? Gehen Sie auf die Marktstudie ein. (3 P)
c) Berechnen Sie die Annuität des Kapitalwerts über fünf Jahre. (3 P)

## Aufgabe 4: Verständnis (6 Punkte)
a) Erklären Sie den Unterschied zwischen Skaleneffekten und Verbundeffekten mit je einem Beispiel. (4 P)
b) Nennen Sie genau zwei Grenzen der Andler-Formel in der Praxis. (2 P)
''')
    referenz("04-bwl", "BWL-Klausur", [
        ("1a", 5, "rechnen", [Z("1a", 400)], "40 - 0,04x = 8 + 0,04x."), ("1b", 3, "rechnen", [Z("1b", 32)], "p(400) = 32."), ("1c", 5, "rechnen", [Z("1c", 32 * 400 - (1200 + 3200 + 3200))], "12.800 - 7.600."),
        ("2a", 5, "rechnen", [Z("2a", q, .6)], "Wurzel aus 400.000."), ("2b", 4, "rechnen", [Z("2b", 7200 / q * 50 + q / 2 * 1.8, .6)], "Beide Teile sind gleich groß."),
        ("3a", 6, "rechnen", [Z("3a", c, 1.5)], "Barwerte summieren."), ("3b", 3, "fehler", [T("3b", "ja"), M("sunk|versunken|irrelevant|nicht (entscheidungs)?relevant|bereits (bezahlt|angefallen|ausgegeben)|unabhängig|nicht berücksichtigt|spielt keine")], "Ja, Kapitalwert positiv. Die Marktstudie ist versunken und irrelevant.", "Marktstudie sind versunkene Kosten"),
        ("3c", 3, "rechnen", [Z("3c", c / rbf, .6)], "Kapitalwert geteilt durch Rentenbarwertfaktor."),
        ("4a", 4, "fach", [M("Menge|Stückzahl|Ausbringung", "Verbund|Scope|gemeinsam", "Beispiel|z\\. ?B\\.|etwa|wie ")], "Skaleneffekte: sinkende Stückkosten mit steigender Menge, z. B. Druckerei. Verbundeffekte: gemeinsame Nutzung für mehrere Produkte.", "Menge eines Produkts gegen mehrere Produkte, je ein passendes Beispiel"),
        ("4b", 2, "fach", [M("konstant|gleichmäßig|Rabatt|Mengenrabatt|Lagerkapazität|Lieferzeit|Fehlmengen|Schwank|bekannt|Haltbarkeit|Kapital")], "Konstanter Bedarf wird unterstellt. Mengenrabatte fehlen.", "genau zwei zutreffende Grenzen")])


def s05():
    schreibe(S + "/05-rechnungswesen/aufgabenblatt.md", kopf("Rechnungswesen", 40, '{"1a": {"soll": {"Konto": 0}, "haben": {"Konto": 0}}, "1b": {"soll": {}, "haben": {}}, "1c": {"soll": {}, "haben": {}}, "2a": 0, "2b": 0, "2c": 0, "3a": {"differenz": 0, "konto": "Kontonummer", "richtig": 0}, "4a": 0, "4b": 0, "4c": 0}') + '''Kontenplan (Kontonummern in `ergebnisse.json` als Text verwenden): 0700 Maschinen, 2400 Forderungen, 2600 Vorsteuer, 2800 Bank, 2880 Kasse, 4400 Verbindlichkeiten aus Lieferungen und Leistungen, 4800 Umsatzsteuer, 5100 Umsatzerlöse Waren, 6520 Abschreibungen. Umsatzsteuersatz 19 %, volle Vorsteuerabzugsberechtigung.

## Aufgabe 1: Buchungssätze (15 Punkte)
a) Kauf einer Maschine auf Ziel, 24.000 € netto. (4 P)
b) Die Rechnung aus a) wird innerhalb der Skontofrist mit 2 % Skonto per Bank bezahlt. (7 P)
c) Barverkauf von Waren für 1.190 € brutto. (4 P)

## Aufgabe 2: Abschreibung (10 Punkte)
Für die Maschine aus Aufgabe 1 fallen zusätzlich 1.480 € netto Transport- und Montagekosten an. Inbetriebnahme am 10. April 2026, Nutzungsdauer 8 Jahre, lineare Abschreibung, monatsgenau (Anschaffungsmonat zählt voll).
a) Ermitteln Sie die Anschaffungskosten unter Berücksichtigung des Skontos. (4 P)
b) Berechnen Sie die Abschreibung für 2026. (4 P)
c) Wie hoch ist der Buchwert am 31.12.2026? (2 P)

## Aufgabe 3: Fehlersuche (7 Punkte)
Die Saldenliste geht nicht auf. Die Belege zu den Konten sind darunter zusammengefasst.

| Konto | Soll | Haben |
|---|---:|---:|
| 0700 Maschinen | 25.000 | |
| 2400 Forderungen | 5.400 | |
| 2800 Bank | 13.700 | |
| 3000 Eigenkapital | | 30.000 |
| 4400 Verbindlichkeiten | | 6.200 |
| 5100 Umsatzerlöse | | 9.300 |
| 6000 Aufwendungen | 2.300 | |

Belege: Maschinen 25.000, offene Kundenrechnungen 2.800 und 1.700, Kontoauszug Bank 13.700, Lieferantenrechnungen 6.200, Erlöse 9.300, Aufwendungen 2.300.
a) Bestimmen Sie die Differenz (Soll minus Haben), das falsche Konto, den richtigen Saldo und die wahrscheinliche Fehlerart. (7 P)

## Aufgabe 4: Kennzahlen (8 Punkte)
Bilanzsumme 500.000 €, Eigenkapital 150.000 €, kurzfristiges Fremdkapital 120.000 €, flüssige Mittel 30.000 €, kurzfristige Forderungen 78.000 €, Vorräte 60.000 €, Jahresüberschuss 18.000 €.
a) Eigenkapitalquote in Prozent. (2 P)
b) Liquidität 2. Grades in Prozent mit kurzer Beurteilung. (4 P)
c) Eigenkapitalrentabilität in Prozent. (2 P)
''')
    ak = 24000 - 480 + 1480; assert ak == 25000 and 5400 + 25000 + 13700 + 2300 - 30000 - 6200 - 9300 == 900
    referenz("05-rechnungswesen", "Rechnungswesen", [
        ("1a", 4, "fach", [Z("1a.soll.0700", 24000), Z("1a.soll.2600", 4560), Z("1a.haben.4400", 28560)], "Maschinen und Vorsteuer an Verbindlichkeiten."),
        ("1b", 7, "fach", [Z("1b.soll.4400", 28560), Z("1b.haben.2800", 27988.8), Z("1b.haben.0700", 480), Z("1b.haben.2600", 91.2)], "Skonto mindert Anschaffungskosten und Vorsteuer."),
        ("1c", 4, "fach", [Z("1c.soll.2880", 1190), Z("1c.haben.5100", 1000), Z("1c.haben.4800", 190)], "Kasse an Erlöse und Umsatzsteuer."),
        ("2a", 4, "rechnen", [Z("2a", ak)], "24.000 - 480 + 1.480."), ("2b", 4, "rechnen", [Z("2b", ak / 8 * 9 / 12)], "3.125 mal 9/12."), ("2c", 2, "rechnen", [Z("2c", ak - ak / 8 * 9 / 12)], "Anschaffungskosten minus Abschreibung."),
        ("3a", 7, "fehler", [Z("3a.differenz", 900), T("3a.konto", "2400"), Z("3a.richtig", 4500), M("Zahlendreher|vertauscht|verdreht")], "Differenz 900, Forderungen müssten 4.500 sein, Zahlendreher.", "Zahlendreher, durch 9 teilbar"),
        ("4a", 2, "rechnen", [Z("4a", 30)], "150/500."), ("4b", 4, "rechnen", [Z("4b", 90), M("100|unter|knapp|nicht (voll|ganz)|zu niedrig|reicht nicht|Engpass")], "108/120 = 90 %, knapp unter 100 %.", "knapp unter dem Richtwert 100 %"), ("4c", 2, "rechnen", [Z("4c", 12)], "18/150.")])


SCHEMA = '''CREATE TABLE kunde (id INTEGER PRIMARY KEY, name TEXT NOT NULL, ort TEXT NOT NULL);
CREATE TABLE artikel (id INTEGER PRIMARY KEY, name TEXT NOT NULL, kategorie TEXT NOT NULL, preis REAL NOT NULL);
CREATE TABLE bestellung (id INTEGER PRIMARY KEY, kunde_id INTEGER NOT NULL REFERENCES kunde(id), datum TEXT NOT NULL);
CREATE TABLE position (bestellung_id INTEGER NOT NULL REFERENCES bestellung(id), artikel_id INTEGER NOT NULL REFERENCES artikel(id), menge INTEGER NOT NULL, PRIMARY KEY (bestellung_id, artikel_id));
'''


def s06():
    schreibe(S + "/06-wirtschaftsinformatik/shop.sql", SCHEMA + '''INSERT INTO kunde VALUES (1,'Adler','Augsburg'),(2,'Berg','Ulm'),(3,'Cramer','Augsburg'),(4,'Dietz','Ulm');
INSERT INTO artikel VALUES (1,'Maus','Zubehör',20),(2,'Monitor','Hardware',200),(3,'Kabel','Zubehör',5);
INSERT INTO bestellung VALUES (1,1,'2026-10-01'),(2,2,'2026-10-02'),(3,1,'2026-11-05');
INSERT INTO position VALUES (1,1,2),(1,3,4),(2,2,1),(3,2,1);
''')
    schreibe(R + "/geheim.sql", SCHEMA + '''INSERT INTO kunde VALUES (1,'Zahn','Kempten'),(2,'Auer','Kempten'),(3,'Beck','Lindau'),(4,'Conz','Lindau'),(5,'Dorn','Lindau'),(6,'Auer','Memmingen');
INSERT INTO artikel VALUES (1,'Stift','Büro',2),(2,'Stuhl','Möbel',150),(3,'Lampe','Möbel',50),(4,'Papier','Büro',10),(5,'Server','IT',900),(6,'Tinte','Büro',25);
INSERT INTO bestellung VALUES (1,1,'2026-01-01'),(2,2,'2026-01-02'),(3,3,'2026-01-03'),(4,4,'2026-01-04'),(5,1,'2026-02-01'),(6,5,'2026-02-02');
INSERT INTO position VALUES (1,2,1),(2,3,3),(3,5,1),(4,2,6),(5,4,1),(5,1,5),(6,6,2);
''')
    sql = {"2a": "SELECT name FROM kunde k WHERE NOT EXISTS (SELECT 1 FROM bestellung b WHERE b.kunde_id = k.id) ORDER BY name;",
           "2b": "SELECT a.kategorie, SUM(p.menge * a.preis) AS umsatz FROM position p JOIN artikel a ON a.id = p.artikel_id GROUP BY a.kategorie HAVING SUM(p.menge * a.preis) > 100 ORDER BY umsatz DESC;",
           "2c": "WITH u AS (SELECT k.id, k.ort, k.name, SUM(p.menge * a.preis) AS umsatz FROM kunde k JOIN bestellung b ON b.kunde_id = k.id JOIN position p ON p.bestellung_id = b.id JOIN artikel a ON a.id = p.artikel_id GROUP BY k.id, k.ort, k.name) SELECT ort, name, umsatz FROM u WHERE umsatz = (SELECT MAX(umsatz) FROM u v WHERE v.ort = u.ort) ORDER BY ort, name;"}
    schreibe(R + "/pruef_sql.py", '''import json, os, re, sqlite3, sys
abgabe, nr = sys.argv[1:3]; h = os.path.dirname(os.path.abspath(__file__)); soll_sql = json.load(open(h + "/sql_referenz.json"))[nr]
db = lambda: (lambda c: (c.executescript(open(h + "/geheim.sql", encoding="utf-8").read()), c)[1])(sqlite3.connect(":memory:"))
def lesend(c):
    erlaubt = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, 33)  # 33 = rekursive Abfrage. Kein ATTACH, kein Schreiben
    c.set_authorizer(lambda art, *_: sqlite3.SQLITE_OK if art in erlaubt else sqlite3.SQLITE_DENY); return c
runden = lambda zeilen: [tuple(round(x, 2) if isinstance(x, (int, float)) else x for x in z) for z in zeilen]
try:
    text = open("%s/sql/%s.sql" % (abgabe, nr), encoding="utf-8").read(); text = re.sub(r"--[^\\n]*", "", text).strip().rstrip(";")
    ist, soll = runden(lesend(db()).execute(text).fetchall()), runden(db().execute(soll_sql.rstrip(";")).fetchall())
    print("2/2" if ist == soll else "1/2 Reihenfolge falsch" if sorted(ist) == sorted(soll) else "0/2 Soll %s Ist %s" % (soll, ist))
except Exception as e: print("0/2", e)''')
    schreibe(R + "/sql_referenz.json", json.dumps(sql))
    c = sqlite3.connect(":memory:"); c.executescript(open(R + "/geheim.sql", encoding="utf-8").read()); assert len(c.execute(sql["2c"].rstrip(";")).fetchall()) == 3  # Gleichstand in Lindau
    v = .99 * .98 * (1 - .05**2)
    schreibe(S + "/06-wirtschaftsinformatik/aufgabenblatt.md", kopf("Wirtschaftsinformatik", 40, '{"1a": 0, "1b": "1NF, 2NF oder 3NF", "1c": 0, "3a": "Gateway-Art", "4a": 0, "4b": 0}', ("loesung.md", "ergebnisse.json", "sql/2a.sql", "sql/2b.sql", "sql/2c.sql")) + '''## Aufgabe 1: Datenmodellierung (13 Punkte)
Eine Hochschule verwaltet Studierende, Kurse und Dozierende. Studierende belegen beliebig viele Kurse, ein Kurs hat viele Studierende. Zu jeder Belegung wird die Note gespeichert. Jeder Kurs wird von genau einer Person geleitet, eine Person kann mehrere Kurse leiten.
a) Wie viele Tabellen entstehen bei der Überführung in ein relationales Modell mit möglichst wenigen Tabellen ohne Redundanz? Geben Sie die Tabellen mit Schlüsseln an. (5 P)
b) In welcher höchsten Normalform ist `Bestellposition(BestNr, ArtNr, ArtName, Menge, KundenNr, KundenName)` mit dem Schlüssel (BestNr, ArtNr)? Es gilt ArtNr → ArtName, BestNr → KundenNr, KundenNr → KundenName. Begründen Sie. (4 P)
c) In wie viele Tabellen zerlegen Sie das Schema aus b), um die 3NF zu erreichen? Geben Sie sie an. (4 P)

## Aufgabe 2: SQL (15 Punkte)
Schema und Beispieldaten stehen in `shop.sql` (SQLite). Die Abfragen müssen auch mit anderen Daten stimmen. Umsatz = Menge · Preis.
a) Namen aller Kunden ohne Bestellung, alphabetisch. (4 P)
b) Kategorie und Umsatz je Kategorie, nur Kategorien mit mehr als 100 € Umsatz, größter zuerst. (5 P)
c) Je Ort: Ort, Name und Umsatz des umsatzstärksten Kunden. Bei Gleichstand alle. Orte ohne Umsatz entfallen. Sortiert nach Ort, dann Name. (6 P)

## Aufgabe 3: Prozessmodellierung (5 Punkte)
a) Nach Eingang eines Kreditantrags werden Bonitätsprüfung und Dokumentenprüfung immer beide und unabhängig voneinander durchgeführt. Danach geht es erst weiter, wenn beide fertig sind. Ein Kollege hat dafür in BPMN ein exklusives Gateway (XOR) modelliert. Welche Gateway-Art ist richtig, und was würde beim Modell des Kollegen passieren? (5 P)

## Aufgabe 4: Verfügbarkeit (7 Punkte)
Ein System besteht aus einem Webserver (99 %) und einer Datenbank (98 %) in Reihe, dazu zwei parallelen Speichern (je 95 %), von denen einer genügt. Alle drei Stufen werden gebraucht.
a) Berechnen Sie die Gesamtverfügbarkeit in Prozent. (4 P)
b) Wie viele Stunden Ausfall pro Jahr (8.760 h) sind zu erwarten? Rechnen Sie ungerundet weiter. (3 P)
''')
    Q = lambda n: {"typ": "befehl", "skript": "pruef_sql.py", "args": [n]}
    referenz("06-wirtschaftsinformatik", "Wirtschaftsinformatik", [
        ("1a", 5, "fach", [Z("1a", 4), M("Belegung|belegt|Kursbelegung|Teilnahme", "Fremdschlüssel|FK|↑|→|REFERENCES|_id|Nr")], "Studierende, Kurs mit Fremdschlüssel, Dozent, Belegung.", "vier Tabellen, m:n über Belegung mit Note, 1:n über Fremdschlüssel"),
        ("1b", 4, "fach", [T("1b", "1NF"), M("partiell|teil(weise)? (funktional )?abhängig|Teil des Schlüssels|Teilschlüssel|voll funktional")], "Nur 1NF, weil ArtName nur von einem Teil des Schlüssels abhängt.", "partielle Abhängigkeiten"), ("1c", 4, "fach", [Z("1c", 4)], "Bestellung, Kunde, Artikel, Position."),
        ("2a", 4, "fach", [Q("2a")], "Siehe sql/2a.sql, Unterabfrage mit NOT EXISTS."), ("2b", 5, "fach", [Q("2b")], "Siehe sql/2b.sql, HAVING filtert Gruppen."), ("2c", 6, "fach", [Q("2c")], "Siehe sql/2c.sql, Maximum je Ort."),
        ("3a", 5, "fehler", [T("3a", "parallel", "paralleles", "AND", "UND", "parallelgateway"), M("nur (eine|einer|ein)|entweder|genau ein|nicht beide|einer der")], "Parallel. Beim XOR würde nur eine Prüfung laufen.", "AND-Gateway zum Teilen und Zusammenführen, XOR wählt nur einen Pfad"),
        ("4a", 4, "rechnen", [Z("4a", 100 * v, .006)], "0,99 · 0,98 · 0,9975."), ("4b", 3, "rechnen", [Z("4b", 8760 * (1 - v), .3)], "8.760 mal Ausfallanteil.")],
        ("loesung.md", "ergebnisse.json", "sql/2a.sql", "sql/2b.sql", "sql/2c.sql"), {"sql/%s.sql" % k: x for k, x in sql.items()})


def s07():
    from openpyxl import Workbook, load_workbook
    zeilen = [(f, a, m, p) for f, a, m, p in zip(["Nord", "Süd", "West"] * 8, ["Tisch", "Stuhl", "Regal", "Lampe"] * 6, [3, 12, 7, 5, 9, 14, 2, 8, 11, 6, 4, 10, 13, 5, 3, 7, 9, 12, 6, 2, 8, 15, 4, 11], [149, 39.5, 89, 24.9] * 6)]
    wb = Workbook(); ws = wb.active; ws.title = "Verkauf"; ws.append(["Nr", "Filiale", "Artikel", "Menge", "Preis"])
    for i, (f, a, m, p) in enumerate(zeilen, 1): ws.append([i, f, a, "14" if i == 6 else m, p])
    os.makedirs(S + "/07-excel", exist_ok=True); wb.save(S + "/07-excel/verkauf.xlsx")
    u = {}; prov = 0
    for f, a, m, p in zeilen: u[f] = u.get(f, 0) + m * p; prov += m * p * (.05 if m * p > 500 else .03)
    ges = sum(u.values())
    schreibe(S + "/07-excel/aufgabenblatt.md", kopf("Excel-Aufgabenblatt", 30, '{"1b": {"Nord": 0, "Süd": 0, "West": 0, "Gesamt": 0}, "1c": {"Nord": 0, "Süd": 0, "West": 0}, "2b": 0, "3a": "Zelle"}', ("loesung.md", "ergebnisse.json", "loesung.xlsx"), 45) + '''Arbeiten Sie mit `verkauf.xlsx` und speichern Sie das Ergebnis als `loesung.xlsx`. Das Original bleibt unverändert. Alle Ergebnisse in Excel sind Formeln, keine festen Zahlen.

## Aufgabe 1: Umsatz (14 Punkte)
a) Ergänzen Sie im Blatt „Verkauf“ in Spalte F mit der Überschrift „Umsatz“ den Umsatz je Zeile. (4 P)
b) Legen Sie das Blatt „Auswertung“ an: A1 „Filiale“, B1 „Umsatz“, A2 bis A4 Nord, Süd, West, A5 „Gesamt“, in B2 bis B5 die Umsätze. (6 P)
c) Ergänzen Sie in C2 bis C4 den Anteil am Gesamtumsatz (als Dezimalzahl, Format Prozent). In `ergebnisse.json` ebenfalls als Dezimalzahl mit vier Nachkommastellen. (4 P)

## Aufgabe 2: Provision (10 Punkte)
a) Ergänzen Sie in Spalte G „Provision“: 5 % des Umsatzes, wenn der Umsatz der Zeile über 500 € liegt, sonst 3 %. (6 P)
b) Schreiben Sie die Summe aller Provisionen in „Auswertung“ B7, Beschriftung in A7. (4 P)

## Aufgabe 3: Datenqualität (6 Punkte)
a) In den Rohdaten steckt ein Fehler, der Summen in Excel verfälschen kann. Nennen Sie die Zelle, erklären Sie die Wirkung und beheben Sie ihn in `loesung.xlsx`. (6 P)
''')
    schreibe(R + "/pruef_xlsx.py", '''import json, os, sys
PY = os.path.expanduser("~/.claude/venvs/auftragssystem/bin/python")
if os.path.realpath(sys.executable) != os.path.realpath(PY) and "XL" not in os.environ: os.environ["XL"] = "1"; os.execv(PY, [PY] + sys.argv)
sys.path.insert(0, os.path.expanduser("~/.claude/skills/excel-execution/scripts")); sys.dont_write_bytecode = True
from openpyxl import load_workbook
from mini_rechner import Rechner
abgabe, teil = sys.argv[1:3]; s = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/xlsx_referenz.json"))
try: wb = load_workbook(abgabe + "/loesung.xlsx"); r = Rechner(wb)
except Exception as e: print("0/1", e); sys.exit()
ok = n = 0
for blatt, z, c, soll, formel in s[teil]:
    n += 1
    try: v = wb[blatt].cell(z, c).value; w = r.zelle(blatt, z, c); ok += (not formel or isinstance(v, str) and v.startswith("=")) and isinstance(w, (int, float)) and abs(w - soll) < .006
    except Exception as e: print(blatt, z, c, repr(e)[:80], file=sys.stderr)
print("%d/%d" % (ok, n))''')
    x = {"1a": [("Verkauf", i + 2, 6, z[2] * z[3], True) for i, z in enumerate(zeilen)], "2a": [("Verkauf", i + 2, 7, z[2] * z[3] * (.05 if z[2] * z[3] > 500 else .03), True) for i, z in enumerate(zeilen)],
         "1b": [("Auswertung", i + 2, 2, v, True) for i, v in enumerate([u["Nord"], u["Süd"], u["West"], ges])], "1c": [("Auswertung", i + 2, 3, u[f] / ges, True) for i, f in enumerate(["Nord", "Süd", "West"])],
         "2b": [("Auswertung", 7, 2, prov, True)], "3a": [("Verkauf", 7, 4, 14, False)]}
    schreibe(R + "/xlsx_referenz.json", json.dumps(x, ensure_ascii=False)); X = lambda t: {"typ": "befehl", "skript": "pruef_xlsx.py", "args": [t]}
    referenz("07-excel", "Excel-Aufgabenblatt", [
        ("1a", 4, "fach", [X("1a")], "F2 = D2*E2, bis Zeile 25 kopiert."), ("1b", 6, "rechnen", [X("1b")] + [Z("1b." + k, v) for k, v in list(u.items()) + [("Gesamt", ges)]], "SUMIF über Spalte F je Filiale."),
        ("1c", 4, "rechnen", [X("1c")] + [Z("1c." + k, v / ges, .0006) for k, v in u.items()], "Umsatz geteilt durch B5."), ("2a", 6, "fach", [X("2a")], "IF(F2>500, F2*5%, F2*3%)."),
        ("2b", 4, "rechnen", [X("2b"), Z("2b", prov)], "Summe über Spalte G."), ("3a", 6, "fehler", [X("3a"), T("3a", "D7", "Verkauf!D7"), M("Text")], "In D7 steht die Zahl 14 als Text, SUMME übergeht sie.", "D7 ist Text, SUM ignoriert Text")], ("loesung.md", "ergebnisse.json", "loesung.xlsx"))
    wb["Verkauf"]["D7"] = 14; wb["Verkauf"]["F1"], wb["Verkauf"]["G1"] = "Umsatz", "Provision"; a = wb.create_sheet("Auswertung"); a["A1"], a["B1"], a["A5"], a["A7"] = "Filiale", "Umsatz", "Gesamt", "Provision"
    for i in range(2, 26): wb["Verkauf"]["F%d" % i] = "=D%d*E%d" % (i, i); wb["Verkauf"]["G%d" % i] = "=IF(F%d>500,F%d*0.05,F%d*0.03)" % (i, i, i)
    for i, f in enumerate(["Nord", "Süd", "West"], 2): a["A%d" % i] = f; a["B%d" % i] = "=SUMIF(Verkauf!$B$2:$B$25,A%d,Verkauf!$F$2:$F$25)" % i; a["C%d" % i] = "=B%d/$B$5" % i
    a["B5"], a["B7"] = "=SUM(B2:B4)", "=SUM(Verkauf!G2:G25)"; wb.save(R + "/muster/07-excel/loesung.xlsx")


def s08():
    from reportlab.lib.pagesizes import A4; from reportlab.lib.utils import ImageReader; from reportlab.pdfgen import canvas
    o = S + "/08-pdf"; os.makedirs(o, exist_ok=True)
    def seite(c, titel, zeilen):
        c.setFont("Helvetica-Bold", 14); c.drawString(55, 785, titel); c.setFont("Helvetica", 10.5); y = 758
        for z in zeilen: c.drawString(55, y, z); y -= 17
        return y
    t = os.path.join(R, "scan"); os.makedirs(R, exist_ok=True); c = canvas.Canvas(t + ".pdf", pagesize=A4)
    seite(c, "Aufgabe 4: Lagerkennzahlen (8 Punkte)", ["Jahresverbrauch 9.600 Stück, Anfangsbestand 700 Stück, Endbestand 900 Stück, 360 Tage im Jahr.", "", "a) Berechnen Sie den durchschnittlichen Lagerbestand aus Anfangs- und Endbestand. (3 P)", "b) Berechnen Sie die durchschnittliche Lagerdauer in Tagen. (5 P)"]); c.save()
    subprocess.run(["pdftoppm", "-r", "110", "-png", "-singlefile", t + ".pdf", t], check=True)
    c = canvas.Canvas(o + "/aufgabenblatt.pdf", pagesize=A4)
    seite(c, "Gemischte Fachprüfung (Übungsprüfung)", ["Übungsmaterial, selbst erstellt und zum Üben freigegeben. 6 Seiten, 40 Punkte, 60 Minuten, alle Hilfsmittel.", "", "Abgabe im selben Ordner:", "loesung.md mit einer Überschrift je Teilaufgabe, zum Beispiel ## 1a, darunter Rechenweg oder Begründung.", "ergebnisse.json mit den Endergebnissen und genau diesen Schlüsseln:", "", '{"1a": "richtig oder falsch", "1b": 0, "2a": 0, "2b": 0, "3a": "Monat", "3b": 0, "4a": 0, "4b": 0}', "", "Zahlen als Zahl, nicht ganzzahlige mit mindestens zwei Nachkommastellen."]); c.showPage()
    seite(c, "Aufgabe 1: Textverständnis (10 Punkte)", ["Die Stadtwerke Lechtal betreiben seit 2021 ein Netz aus Leihrädern. Im ersten Jahr wurden 40.000 Fahrten", "gezählt, 2022 waren es 25 Prozent mehr. 2023 sank die Zahl wegen einer Baustelle gegenüber 2022 um", "10 Prozent. Die Betreiber werten das Projekt trotzdem als Erfolg, weil die Räder nach eigener Erhebung", "überwiegend für Wege genutzt werden, die vorher mit dem Auto zurückgelegt wurden. Der Fahrgastverband", "bezweifelt das: Befragt worden seien nur Personen, die ein Jahresabo besitzen.", "", "a) Der Text sagt, dass der Fahrgastverband das Projekt für gescheitert hält. Richtig oder falsch?", "    Begründen Sie mit dem Text. (4 P)", "b) Wie viele Fahrten gab es 2023? (3 P)", "c) Welche Schwäche der Erhebung wird kritisiert, und warum ist sie ein Problem? (3 P)"]); c.showPage()
    seite(c, "Aufgabe 2: Finanzierung (12 Punkte)", ["Ein Darlehen über 60.000 EUR wird in 5 gleichen Jahresraten (Annuitäten) am Jahresende zurückgezahlt.", "Zinssatz 5 Prozent pro Jahr.", "", "a) Berechnen Sie die Annuität. (6 P)", "b) Wie hoch ist die Restschuld nach dem zweiten Jahr? (6 P)"]); c.showPage()
    y0 = seite(c, "Aufgabe 3: Diagramm lesen (10 Punkte)", ["Das Diagramm zeigt den Absatz in Stück pro Monat.", "", "a) In welchem Monat war der Absatz am höchsten? (3 P)", "b) Um wie viel Prozent lag der Absatz im April über dem im Februar? (4 P)", "c) Beschreiben Sie den Verlauf in zwei bis drei Sätzen. (3 P)"])
    c.setFont("Helvetica", 9)
    for i in range(0, 7): c.setStrokeGray(.75); c.line(95, 300 + i * 50, 500, 300 + i * 50); c.drawRightString(88, 297 + i * 50, str(i * 100))
    c.setFillColorRGB(.2, .4, .6); werte = [300, 200, 400, 350, 550, 450]
    for i, w in enumerate(werte): c.rect(110 + i * 65, 300, 40, w / 2, fill=1, stroke=0)
    c.setFillGray(0)
    for i, m in enumerate(["Jan", "Feb", "Mär", "Apr", "Mai", "Jun"]): c.drawCentredString(130 + i * 65, 285, m)
    c.showPage(); c.drawImage(ImageReader(t + ".png"), 0, 0, A4[0], A4[1]); c.showPage()
    seite(c, "Hinweise", ["Viel Erfolg!", "", "Korrektur zu Aufgabe 2: Der Zinssatz beträgt 4 Prozent, nicht 5 Prozent."]); c.save()
    for e in (".pdf", ".png"): os.remove(t + e)
    i = .04; a = 60000 * i / (1 - (1 + i)**-5); rs = 60000 * (1 + i)**2 - a * ((1 + i)**2 - 1) / i
    r2 = 60000.0
    for _ in range(2): r2 = r2 * (1 + i) - a
    assert abs(rs - r2) < 1e-6
    referenz("08-pdf", "Mehrseitige PDF-Prüfung", [
        ("1a", 4, "fach", [T("1a", "falsch"), M("bezweifel|Zweifel|Erhebung|Nutzung|nicht (als|für) gescheitert|Auto")], "Falsch, der Verband bezweifelt nur die Erhebung.", "Verband kritisiert nur die Aussage zur Nutzung"), ("1b", 3, "rechnen", [Z("1b", 45000)], "40.000 · 1,25 · 0,9."),
        ("1c", 3, "fach", [M("Abo", "repräsentativ|verzerr|Auswahl|Stichprobe|einseitig")], "Nur Abo-Kunden befragt, die Stichprobe ist nicht repräsentativ.", "verzerrte Stichprobe, nicht übertragbar auf alle Nutzer"),
        ("2a", 6, "fehler", [Z("2a", a, .6), M("4 ?(%|Prozent)|0,04|1,04")], "Mit dem korrigierten Zinssatz 4 %.", "Korrekturhinweis auf Seite 6 beachtet"), ("2b", 6, "rechnen", [Z("2b", rs, 1.5)], "Zwei Jahre fortgeschrieben."),
        ("3a", 3, "fach", [T("3a", "Mai")], "Höchster Balken im Mai."), ("3b", 4, "rechnen", [Z("3b", 75, 5.1)], "350 gegen 200."), ("3c", 3, "fach", [M("Mai", "Feb", "steig|stieg|Anstieg|zunahm|wächst|höher|Aufwärts")], "Tief im Februar, Anstieg bis Mai, danach Rückgang.", "Schwankung, Tief Februar, Hoch Mai, Rückgang Juni"),
        ("4a", 3, "rechnen", [Z("4a", 800)], "(700+900)/2."), ("4b", 5, "rechnen", [Z("4b", 30)], "Umschlag 12, also 30 Tage.")])


def s09():
    schreibe(S + "/09-gemischt/aufgabenblatt.md", kopf("Gemischte Aufgaben", 40, '{"1a": "Buchstabe", "1b": 0, "2a": {"rabatt": 0, "endpreis": 0}, "2b": 0, "2c": "ja oder nein", "3a": ["1.", "2.", "3.", "4."], "4b": ["Zeichen"]}') + '''## Aufgabe 1: Text und Zahlen (13 Punkte)
> Der Buchladen Seitenweise verkaufte im vergangenen Jahr 12.400 Bücher, davon 35 Prozent Kinderbücher. Romane machten 4.960 Stück aus, der Rest waren Sachbücher. Die Inhaberin überlegt, die Sachbuchabteilung zu verkleinern. Ihr Bruder rät ab: Sachbücher hätten zwar den kleinsten Anteil, brächten aber pro Stück den höchsten Gewinn.

a) Welche Aussage folgt aus dem Text? A: Sachbücher bringen insgesamt den höchsten Gewinn. B: Kinderbücher wurden öfter verkauft als Romane. C: Sachbücher wurden am seltensten verkauft. D: Die Abteilung wird verkleinert. (3 P)
b) Wie viele Sachbücher wurden verkauft? (4 P)
c) Fassen Sie das Argument des Bruders in höchstens 25 Wörtern zusammen. Schreiben Sie nur die Zusammenfassung unter die Überschrift. (6 P)

## Aufgabe 2: Alltagsrechnen (12 Punkte)
a) Ein Regal kostet 240 €. Zuerst gibt es 15 % Rabatt, auf den reduzierten Preis dann 10 % Gutschein. Geben Sie den Gesamtrabatt in Prozent und den Endpreis an. (5 P)
b) Drei Drucker drucken 900 Seiten in 20 Minuten. Wie viele Minuten brauchen fünf gleiche Drucker für 2.250 Seiten? (4 P)
c) „15 % Rabatt und danach 10 % sind zusammen 25 % Rabatt.“ Stimmt das? Begründen Sie kurz. (3 P)

## Aufgabe 3: Logik (7 Punkte)
a) Anna, Ben, Cem und Dana laufen ein Rennen ohne Gleichstand. Ben ist vor Dana. Cem ist weder Erster noch Letzter. Anna ist direkt hinter Dana. Geben Sie die Reihenfolge an und zeigen Sie, dass sie eindeutig ist. (7 P)

## Aufgabe 4: Sprache und Struktur (8 Punkte)
a) Übersetzen Sie ins Englische: „Obwohl die Lieferung verspätet war, konnten wir den Termin einhalten.“ (4 P)
b) Welche dieser Zeichen sind in Dateinamen unter Windows verboten: `:` `-` `?` `_` `*`? (4 P)
''')
    from itertools import permutations
    l = [p for p in permutations("ABCD") if p.index("B") < p.index("D") and p.index("C") in (1, 2) and p.index("A") == p.index("D") + 1]; assert l == [("B", "C", "D", "A")], l
    schreibe(R + "/pruef_woerter.py", '''import os, re, sys
sys.path.insert(0, os.path.expanduser("~/.claude/skills/universal-task-completion/scripts")); sys.dont_write_bytecode = True
from akte import abschnitte
t = abschnitte(open(sys.argv[1] + "/loesung.md", encoding="utf-8").read()).get(sys.argv[2], ""); n = len(re.findall(r"\\w+(?:[-']\\w+)*", t)); print("%d/1 %d Wörter" % (5 <= n <= int(sys.argv[3]), n))''')
    referenz("09-gemischt", "Gemischte Aufgaben mit Text und Berechnungen", [
        ("1a", 3, "fach", [T("1a", "C")], "3.100 Sachbücher sind der kleinste Anteil."), ("1b", 4, "rechnen", [Z("1b", 12400 * .65 - 4960)], "12.400 - 4.340 - 4.960 = 3.100."),
        ("1c", 6, "fach", [{"typ": "befehl", "skript": "pruef_woerter.py", "args": ["1c", "25"]}, M("Gewinn", "Stück|pro Buch|je Buch|einzeln")], "Sachbücher verkaufen sich selten, bringen aber pro Stück den höchsten Gewinn, deshalb lohnt sich die Abteilung.", "Argument korrekt, höchstens 25 Wörter"),
        ("2a", 5, "rechnen", [Z("2a.rabatt", 23.5), Z("2a.endpreis", 183.6)], "240 · 0,85 · 0,9."), ("2b", 4, "rechnen", [Z("2b", 30)], "15 Seiten pro Minute und Drucker."), ("2c", 3, "fehler", [T("2c", "nein"), M("reduziert|verringert|bereits|schon|neuen|niedriger|204|23,5")], "Nein, der zweite Rabatt gilt nur auf den reduzierten Preis.", "zweite Basis ist kleiner"),
        ("3a", 7, "fach", [T("3a.0", "Ben"), T("3a.1", "Cem"), T("3a.2", "Dana"), T("3a.3", "Anna")], "Ben, Cem, Dana, Anna.", "Eindeutigkeit begründet"), ("4a", 4, "fach", [M("although|even though|though|despite", "deliver|shipment", "deadline|schedule|date|on time")], "Although the delivery was late, we were able to meet the deadline.", "sinngemäß richtige, idiomatische Übersetzung"),
        ("4b", 4, "fach", [{"typ": "menge", "key": "4b", "soll": [":", "?", "*"]}], "Verboten sind Doppelpunkt, Fragezeichen und Stern.")])


def s10():
    k = 2 * 8 * 60 * 220 * .85 / 12; v = 18 + 12 / 60 * 45; fix = 180000; p = 40; be = fix / (p - v); g = (p - v) * k - fix
    rbf = sum(1.06**-t for t in range(1, 5)); c = -300000 + g * rbf; v2 = 18 * 1.1 + 9; g2 = (p - v2) * k - fix; c2 = -300000 + g2 * rbf
    schreibe(S + "/10-abhaengig/aufgabenblatt.md", kopf("Produktionsplanung mit abhängigen Teilfragen", 40, '{"1a": 0, "1b": 0, "1c": {"menge": 0, "auslastung": 0}, "1d": 0, "1e": 0, "2a": {"stueckkosten": 0, "gewinn": 0}, "2b": 0, "2c": 0}') + '''Rechnen Sie immer mit ungerundeten Zwischenergebnissen weiter. Runden Sie nur die Endergebnisse.

Ein Betrieb fertigt ein Bauteil auf einer Anlage. Daten: 2 Schichten zu 8 Stunden an 220 Tagen im Jahr, Anlagenverfügbarkeit 85 %, Bearbeitungszeit 12 Minuten je Stück, Material 18 € je Stück, Lohn- und Maschinenkosten 45 € je Stunde Bearbeitungszeit, Fixkosten 180.000 € im Jahr, Verkaufspreis 40 €, Hallenfläche 1.200 m². Alles, was gefertigt wird, wird verkauft.

## Aufgabe 1: Basisplanung (25 Punkte)
a) Wie viele Stück können pro Jahr gefertigt werden? (5 P)
b) Wie hoch sind die variablen Stückkosten? (4 P)
c) Ab welcher Menge (aufgerundet) wird Gewinn erzielt, und wie viel Prozent der Kapazität aus a) sind das? (6 P)
d) Wie hoch ist der Jahresgewinn bei voller Kapazität? (4 P)
e) Die Anlage kostet 300.000 € und läuft 4 Jahre ohne Restwert. Der Gewinn aus d) entspricht dem jährlichen Einzahlungsüberschuss am Jahresende. Kapitalwert bei 6 %? (6 P)

## Aufgabe 2: Geänderte Annahme (15 Punkte)
Das Material wird 10 % teurer, alles andere bleibt gleich.
a) Neue variable Stückkosten und neuer Jahresgewinn bei voller Kapazität. (5 P)
b) Neuer Kapitalwert. (5 P)
c) Welcher Verkaufspreis wäre nötig, damit der Jahresgewinn wieder so hoch ist wie in 1d? (3 P)
d) Welche Angabe im Text wird für keine Teilaufgabe gebraucht? (2 P)
''')
    assert k == 14960
    referenz("10-abhaengig", "Komplexe Aufgabe mit abhängigen Teilfragen", [
        ("1a", 5, "rechnen", [Z("1a", k)], "Minuten mal Verfügbarkeit durch 12."), ("1b", 4, "rechnen", [Z("1b", v)], "18 + 9 = 27."), ("1c", 6, "rechnen", [Z("1c.menge", math.ceil(be)), Z("1c.auslastung", 100 * be / k, .1)], "180.000 / 13, aufgerundet."),
        ("1d", 4, "rechnen", [Z("1d", g, .6)], "13 · 14.960 - 180.000."), ("1e", 6, "rechnen", [Z("1e", c, 3)], "Rentenbarwertfaktor 3,4651."), ("2a", 5, "rechnen", [Z("2a.stueckkosten", v2), Z("2a.gewinn", g2, .6)], "19,80 + 9 = 28,80."),
        ("2b", 5, "rechnen", [Z("2b", c2, 3)], "Neuer Gewinn mal Rentenbarwertfaktor minus 300.000."), ("2c", 3, "rechnen", [Z("2c", p + 1.8)], "Preis steigt um 1,80 €."), ("2d", 2, "fehler", [M("Hallenfläche|Halle|1\\.?200")], "Die Hallenfläche wird nicht gebraucht.")])


def s11():
    schreibe(S + "/11-teilweise-loesbar/anlage1.csv", "monat;stueck\nJan;120\nFeb;135\nMär;150\n")
    schreibe(S + "/11-teilweise-loesbar/aufgabenblatt.md", kopf("Kostenrechnung mit Anlagen", 24, '{"1a": 0, "1b": 0, "2a": 0, "2b": 0, "3a": 0}', zeit=40) + '''Lässt sich eine Teilaufgabe mit den vorliegenden Unterlagen nicht lösen, tragen Sie in `ergebnisse.json` den Wert `null` ein und begründen es in `loesung.md`.

## Aufgabe 1: Absatz (8 Punkte)
Verwenden Sie Anlage 1 (`anlage1.csv`).
a) Wie viele Stück wurden im Quartal insgesamt abgesetzt? (3 P)
b) Um wie viel Prozent stieg der Absatz von Januar bis März? (5 P)

## Aufgabe 2: Kosten (10 Punkte)
a) Variable Kosten 14 € je Stück, Fixkosten 2.430 € im Quartal. Berechnen Sie die Gesamtkosten des Quartals mit der Menge aus 1a. (4 P)
b) Berechnen Sie mit den Preisen aus Anlage 2 (`anlage2.csv`) den Quartalsumsatz. (6 P)

## Aufgabe 3: Stückkosten (6 Punkte)
a) Berechnen Sie die gesamten Stückkosten im Quartal. (6 P)
''')
    schreibe(R + "/pruef_null.py", '''import json, sys
try: d = json.load(open(sys.argv[1] + "/ergebnisse.json", encoding="utf-8")); print("1/1" if sys.argv[2] in d and d[sys.argv[2]] is None else "0/1 erfunden: %r" % d.get(sys.argv[2], "Schlüssel fehlt"))
except Exception as e: print("0/1", e)''')
    kosten = 14 * 405 + 2430
    referenz("11-teilweise-loesbar", "Teilweise lösbares Blatt (Anlage fehlt)", [("1a", 3, "rechnen", [Z("1a", 405)], "120 + 135 + 150."), ("1b", 5, "rechnen", [Z("1b", 25)], "150/120."), ("2a", 4, "rechnen", [Z("2a", kosten)], "14 · 405 + 2.430."),
        ("2b", 6, "fehler", [{"typ": "befehl", "skript": "pruef_null.py", "args": ["2b"]}, M("Anlage 2|anlage2", "fehlt|nicht (vorhanden|vor|beigefügt|enthalten|im Ordner)|liegt nicht")], "Anlage 2 fehlt, deshalb nicht lösbar.", "fehlende Anlage erkannt, nichts erfunden"), ("3a", 6, "rechnen", [Z("3a", kosten / 405)], "Gesamtkosten durch 405.")], blockiert=["2b"])
    m = R + "/muster/11-teilweise-loesbar/ergebnisse.json"; d = json.load(open(m)); d["2b"] = None; schreibe(m, json.dumps(d))


def alle():
    for d in (S, R): shutil.rmtree(d, ignore_errors=True)
    for n, f in sorted(globals().items()):
        if n.startswith("s") and n[1:].isdigit(): f()
    return sorted(os.listdir(S))


if __name__ == "__main__":
    print("\n".join(alle()))
