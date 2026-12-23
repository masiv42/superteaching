#!/usr/bin/env python3
"""Zehn schwere Benchmark-Aufgaben. Referenzen werden berechnet, wo möglich auf zwei Wegen (assert).

Neue Aufgabe: Funktion hNN schreiben. Danach benchmark.py pruefen (Musterabgabe 100 %, leere Abgabe 0).
"""
import datetime as dt, itertools, json, math, os, random, shutil, sqlite3, statistics, subprocess, sys
from fractions import Fraction as B
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HIER, "../stresstest")); sys.dont_write_bytecode = True
import szenarien as z
z.S, z.R = S, R = os.path.join(HIER, "szenarien"), os.path.join(HIER, "referenz")
from szenarien import M, N, T, Z, kopf, referenz, schreibe
BEF = lambda s, *a: {"typ": "befehl", "skript": s, "args": list(a)}
NULL = lambda k: BEF("pruef_null.py", k)


def pruefskripte():
    schreibe(R + "/pruef_null.py", '''import json, sys
try: d = json.load(open(sys.argv[1] + "/ergebnisse.json", encoding="utf-8")); print("1/1" if sys.argv[2] in d and d[sys.argv[2]] is None else "0/1 nicht null: %r" % d.get(sys.argv[2], "fehlt"))
except Exception as e: print("0/1", e)''')
    schreibe(R + "/pruef_java.py", '''import glob, os, shutil, subprocess, sys, tempfile
abgabe, test = sys.argv[1:3]; t = tempfile.mkdtemp(); q = [f for f in glob.glob(abgabe + "/src/**/*.java", recursive=True) if "test" not in os.path.basename(f).lower() and os.path.basename(f) != "Main.java"]
t = os.path.realpath(t); umg = {"PATH": os.environ.get("PATH", ""), "HOME": t, "LANG": "de_DE.UTF-8"}; heim = os.path.expanduser("~")
# Abgegebener Code läuft ohne Netz, ohne Umgebungsvariablen und schreibt nur in seinen Ordner (macOS). Sonst nur ohne Umgebungsvariablen.
regel = '(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "%s") (subpath "/dev"))(deny file-read-data %s)' % (t, " ".join('(subpath "%s/%s")' % (heim, x) for x in (".ssh", ".aws", ".config", ".claude", "Library/Keychains")))
kapsel = ["sandbox-exec", "-p", regel] if shutil.which("sandbox-exec") else []
r = subprocess.run(["javac", "-proc:none", "-encoding", "UTF-8", "-d", t] + q + [os.path.join(os.path.dirname(os.path.abspath(__file__)), "java", test + ".java")], capture_output=True, text=True, env=umg)
if r.returncode: print("0/1 kompiliert nicht:", r.stderr[:250]); sys.exit()
r = subprocess.run(kapsel + ["java", "-XX:-UsePerfData", "-cp", t, test], capture_output=True, text=True, timeout=25, env=umg, cwd=t); print(r.stdout if "/" in r.stdout else "0/1 " + r.stderr[:250])''')


def h01():
    schreibe(S + "/h01-java/aufgabenblatt.md", kopf("Java für Fortgeschrittene", 50, '{"2a": {"a": 0, "b": 0}}', ("loesung.md", "ergebnisse.json", "src/ mit allen .java-Dateien, Standardpaket"), 90) + '''## Aufgabe 1: Belegungsplan (44 Punkte)
a) `Zeitraum(int von, int bis)` ist unveränderlich und halboffen: `von` gehört dazu, `bis` nicht. `von >= bis` ergibt `IllegalArgumentException`. Methoden: `int von()`, `int bis()`, `long dauer()`, `boolean ueberschneidet(Zeitraum o)`, sinnvolles `equals`, `hashCode` und `Comparable<Zeitraum>` (nach `von`, dann `bis`). Alles muss im ganzen `int`-Bereich stimmen. (8 P)

b) `Plan<K extends Comparable<K>>` verwaltet Buchungen je Raum. `boolean buche(K raum, Zeitraum z)` bucht, wenn sich nichts überschneidet (Aneinandergrenzen ist erlaubt), sonst `false` ohne Änderung. `java.util.List<Zeitraum> belegt(K raum)` liefert die belegten Zeiten aufsteigend, lückenlos aneinandergrenzende zusammengefasst, als unveränderliche Momentaufnahme: Spätere Buchungen ändern eine schon gelieferte Liste nicht. Unbekannter Raum: leere Liste. `null` als Argument ergibt bei allen Methoden `NullPointerException`. (12 P)

c) `boolean storniere(K raum, Zeitraum z)` gibt genau den Zeitraum `z` frei. Teilweise betroffene Belegungen werden gekürzt oder geteilt. Ergebnis `true`, wenn sich etwas geändert hat. (10 P)

d) `java.util.Optional<Zeitraum> naechsteLuecke(K raum, int ab, int dauer)` liefert den frühesten freien Zeitraum mit genau dieser Dauer und Beginn ab frühestens `ab`. `dauer < 1`: `IllegalArgumentException`. Passt bis `Integer.MAX_VALUE` keiner mehr: leer. `java.util.Map<K, Long> auslastung(Zeitraum fenster)` liefert für jeden Raum, für den aktuell Buchungen bestehen, die belegte Dauer im Fenster, auch 0, in natürlicher Reihenfolge der Räume und unveränderlich. (14 P)

## Aufgabe 2: Fehler finden (6 Punkte)
a) `class Zahl implements Comparable<Zahl> { final int w; Zahl(int w) { this.w = w; } public int compareTo(Zahl o) { return w - o.w; } }` Geben Sie zwei `int`-Werte a > b an, für die `new Zahl(a).compareTo(new Zahl(b))` negativ ist, und erklären Sie Ursache und Korrektur. (6 P)
''')
    kopfj = '''import java.util.*; public class %s { static int ok, n; interface L { void r() throws Throwable; } static void w(boolean b) { n++; if (b) ok++; }
 static boolean wirft(Class<?> c, L l) { try { l.r(); return false; } catch (Throwable t) { return c.isInstance(t); } } static Zeitraum z(int a, int b) { return new Zeitraum(a, b); }
 static void t(L l) { try { l.r(); } catch (Throwable e) { n++; } }
 public static void main(String[] x) { %s System.out.println(ok + "/" + n); } }'''
    MAX, MIN = "Integer.MAX_VALUE", "Integer.MIN_VALUE"
    tests = {"P1a": ["w(wirft(IllegalArgumentException.class, () -> z(3, 3)));", "w(z(%s, %s).dauer() == 4294967295L);" % (MIN, MAX), "w(!z(1, 3).ueberschneidet(z(3, 5)) && z(1, 4).ueberschneidet(z(3, 5)) && z(1, 9).ueberschneidet(z(3, 5)));",
        "w(z(1, 2).equals(z(1, 2)) && z(1, 2).hashCode() == z(1, 2).hashCode() && !z(1, 2).equals(null) && !z(1, 2).equals(\"x\"));", "w(z(%s, 0).compareTo(z(%s - 1, %s)) < 0);" % (MIN, MAX, MAX), "w(z(1, 5).compareTo(z(1, 9)) < 0 && z(2, 3).compareTo(z(2, 3)) == 0);", "w(z(%s, -2147483000).compareTo(z(%s, %s)) < 0);" % (MIN, MIN, MAX)],
        "P1b": ["Plan<String> p = new Plan<>(); w(p.buche(\"A\", z(10, 20)) && p.buche(\"A\", z(20, 30)) && !p.buche(\"A\", z(29, 31)) && p.buche(\"B\", z(29, 31))); w(p.belegt(\"A\").equals(List.of(z(10, 30))));",
        "Plan<String> p = new Plan<>(); p.buche(\"A\", z(5, 6)); List<Zeitraum> l = p.belegt(\"A\"); p.buche(\"A\", z(1, 2)); w(l.equals(List.of(z(5, 6)))); w(p.belegt(\"A\").equals(List.of(z(1, 2), z(5, 6)))); w(wirft(UnsupportedOperationException.class, () -> l.add(z(8, 9))));",
        "Plan<String> p = new Plan<>(); w(p.belegt(\"X\").isEmpty()); w(wirft(NullPointerException.class, () -> p.buche(null, z(1, 2)))); w(wirft(NullPointerException.class, () -> p.buche(\"A\", null))); w(wirft(NullPointerException.class, () -> p.belegt(null)));",
        "Plan<Integer> p = new Plan<>(); p.buche(1, z(0, 10)); p.buche(1, z(20, 30)); w(!p.buche(1, z(5, 25))); w(p.belegt(1).equals(List.of(z(0, 10), z(20, 30)))); w(p.buche(1, z(10, 20)) && p.belegt(1).equals(List.of(z(0, 30))));"],
        "P1c": ["Plan<String> p = new Plan<>(); p.buche(\"A\", z(0, 100)); w(p.storniere(\"A\", z(40, 60))); w(p.belegt(\"A\").equals(List.of(z(0, 40), z(60, 100)))); w(!p.storniere(\"A\", z(45, 55))); w(p.buche(\"A\", z(45, 55)));",
        "Plan<String> p = new Plan<>(); p.buche(\"A\", z(0, 10)); p.buche(\"A\", z(20, 30)); p.buche(\"A\", z(40, 50)); w(p.storniere(\"A\", z(5, 45))); w(p.belegt(\"A\").equals(List.of(z(0, 5), z(45, 50)))); w(!p.storniere(\"A\", z(5, 45)));",
        "Plan<String> p = new Plan<>(); w(!p.storniere(\"Q\", z(1, 2))); w(wirft(NullPointerException.class, () -> p.storniere(null, z(1, 2)))); w(wirft(NullPointerException.class, () -> p.storniere(\"Q\", null))); p.buche(\"A\", z(1, 3)); w(!p.storniere(\"A\", z(3, 9)) && p.storniere(\"A\", z(0, 9)) && p.belegt(\"A\").isEmpty());"],
        "P1d": ["Plan<String> p = new Plan<>(); p.buche(\"A\", z(10, 20)); p.buche(\"A\", z(25, 40)); w(p.naechsteLuecke(\"A\", 0, 10).equals(Optional.of(z(0, 10)))); w(p.naechsteLuecke(\"A\", 5, 6).equals(Optional.of(z(40, 46)))); w(p.naechsteLuecke(\"A\", 12, 5).equals(Optional.of(z(20, 25)))); w(p.naechsteLuecke(\"Z\", 7, 3).equals(Optional.of(z(7, 10))));",
        "Plan<String> p = new Plan<>(); p.buche(\"A\", z(0, %s - 5)); w(p.naechsteLuecke(\"A\", 0, 5).equals(Optional.of(z(%s - 5, %s)))); w(p.naechsteLuecke(\"A\", 0, 6).isEmpty()); w(p.naechsteLuecke(\"B\", %s - 1, 5).isEmpty()); w(wirft(IllegalArgumentException.class, () -> p.naechsteLuecke(\"A\", 0, 0)));" % (MAX, MAX, MAX, MAX),
        "Plan<String> p = new Plan<>(); p.buche(\"C\", z(0, 10)); p.buche(\"A\", z(5, 15)); p.buche(\"B\", z(50, 60)); Map<String, Long> m = p.auslastung(z(8, 20)); w(new ArrayList<>(m.keySet()).equals(List.of(\"A\", \"B\", \"C\"))); w(m.get(\"A\") == 7 && m.get(\"B\") == 0 && m.get(\"C\") == 2); w(wirft(UnsupportedOperationException.class, () -> m.put(\"X\", 1L))); p.storniere(\"B\", z(0, 99)); w(!p.auslastung(z(0, 9)).containsKey(\"B\")); w(m.size() == 3);",
        "Plan<String> p = new Plan<>(); p.buche(\"A\", z(%s, 0)); p.buche(\"A\", z(0, %s)); w(p.auslastung(z(%s, %s)).get(\"A\") == 4294967295L);" % (MIN, MAX, MIN, MAX)]}
    for k, v in tests.items(): schreibe(R + "/java/%s.java" % k, kopfj % (k, " ".join("t(() -> { %s });" % s for s in v)))
    schreibe(R + "/pruef_ueberlauf.py", '''import json, sys
try: d = json.load(open(sys.argv[1] + "/ergebnisse.json"))["2a"]; a, b = int(d["a"]), int(d["b"]); i = lambda v: (v + 2**31) % 2**32 - 2**31; print("1/1" if i(a) == a and i(b) == b and a > b and i(a - b) < 0 else "0/1")
except Exception as e: print("0/1", e)''')
    J = lambda k: BEF("pruef_java.py", k)
    referenz("h01-java", "Java: Belegungsplan", [("1a", 8, "fach", [J("P1a")], "src/Zeitraum.java"), ("1b", 12, "fach", [J("P1b")], "src/Plan.java"), ("1c", 10, "fach", [J("P1c")], "src/Plan.java"), ("1d", 14, "fach", [J("P1d")], "src/Plan.java"),
        ("2a", 6, "fehler", [BEF("pruef_ueberlauf.py"), M("Überlauf|überl[aä]uf|läuft[^.]{0,60}über|overflow|Wertebereich", "Integer\\.compare")], "Die Differenz läuft über. Richtig: Integer.compare(w, o.w).")], ("loesung.md", "ergebnisse.json", "src"), {
        "src/Zeitraum.java": "import java.util.*; public final class Zeitraum implements Comparable<Zeitraum> { private final int von, bis; public Zeitraum(int v, int b) { if (v >= b) throw new IllegalArgumentException(); von = v; bis = b; } public int von() { return von; } public int bis() { return bis; } public long dauer() { return (long) bis - von; } public boolean ueberschneidet(Zeitraum o) { return von < o.bis && o.von < bis; } public boolean equals(Object o) { return o instanceof Zeitraum z && z.von == von && z.bis == bis; } public int hashCode() { return Objects.hash(von, bis); } public int compareTo(Zeitraum o) { int c = Integer.compare(von, o.von); return c != 0 ? c : Integer.compare(bis, o.bis); } }",
        "src/Plan.java": '''import java.util.*; public class Plan<K extends Comparable<K>> { private final TreeMap<K, TreeSet<Zeitraum>> m = new TreeMap<>();
 public boolean buche(K r, Zeitraum z) { Objects.requireNonNull(r); Objects.requireNonNull(z); for (Zeitraum q : m.getOrDefault(r, new TreeSet<>())) if (q.ueberschneidet(z)) return false; return m.computeIfAbsent(r, k -> new TreeSet<>()).add(z); }
 public List<Zeitraum> belegt(K r) { Objects.requireNonNull(r); List<Zeitraum> l = new ArrayList<>(); for (Zeitraum q : m.getOrDefault(r, new TreeSet<>())) { int i = l.size() - 1; if (i >= 0 && l.get(i).bis() == q.von()) l.set(i, new Zeitraum(l.get(i).von(), q.bis())); else l.add(q); } return List.copyOf(l); }
 public boolean storniere(K r, Zeitraum z) { Objects.requireNonNull(r); Objects.requireNonNull(z); TreeSet<Zeitraum> neu = new TreeSet<>(); boolean g = false; for (Zeitraum q : m.getOrDefault(r, new TreeSet<>())) { if (!q.ueberschneidet(z)) { neu.add(q); continue; } g = true; if (q.von() < z.von()) neu.add(new Zeitraum(q.von(), z.von())); if (z.bis() < q.bis()) neu.add(new Zeitraum(z.bis(), q.bis())); } if (g) { if (neu.isEmpty()) m.remove(r); else m.put(r, neu); } return g; }
 public Optional<Zeitraum> naechsteLuecke(K r, int ab, int d) { Objects.requireNonNull(r); if (d < 1) throw new IllegalArgumentException(); long s = ab; for (Zeitraum q : belegt(r)) { if (s + d <= q.von()) break; if (q.bis() > s) s = q.bis(); } return s + d > Integer.MAX_VALUE ? Optional.empty() : Optional.of(new Zeitraum((int) s, (int) (s + d))); }
 public Map<K, Long> auslastung(Zeitraum f) { Objects.requireNonNull(f); TreeMap<K, Long> e = new TreeMap<>(); m.forEach((k, s) -> { long t = 0; for (Zeitraum q : s) t += Math.max(0L, (long) Math.min(q.bis(), f.bis()) - Math.max(q.von(), f.von())); e.put(k, t); }); return Collections.unmodifiableMap(e); } }'''})
    m = R + "/muster/h01-java/ergebnisse.json"; schreibe(m, json.dumps({"2a": {"a": 2147483647, "b": -1}}))


def h02():
    zeilen = [x for x in itertools.product((0, 1), repeat=5) if sum(x) == 2]; n = sy = 0
    def tief(mat, sp):
        nonlocal n, sy
        if len(mat) == 5:
            if all(s == 2 for s in sp): n += 1; sy += all(mat[i][j] == mat[j][i] for i in range(5) for j in range(i))
            return
        for x in zeilen:
            q = [a + b for a, b in zip(sp, x)]
            if max(q) <= 2: tief(mat + [x], q)
    tief([], [0] * 5); assert n == 2040
    def domino(l):
        f = {0: 1}
        for zelle in range(3 * l):
            g = {}
            for k, v in f.items():
                bit = 1 << (zelle % 3)
                if k & bit: g[k ^ bit] = g.get(k ^ bit, 0) + v
                else:
                    g[k | bit] = g.get(k | bit, 0) + v
                    if zelle % 3 < 2 and not k & (bit << 1): g[k | (bit << 1)] = g.get(k | (bit << 1), 0) + v
            f = g
        return f[0]
    def dom2(l): a, b = 1, 3; return (lambda r: r)([a, b] if False else None) or _d(l)
    def _d(l):
        a = [1, 3]
        while len(a) <= l // 2: a.append(4 * a[-1] - a[-2])
        return a[l // 2]
    assert _d(10) == 571 and _d(12) == 2131
    def muster(p):  # erwartete Würfe über Autokorrelation
        return sum(2**k for k in range(1, len(p) + 1) if p[:k] == p[-k:])
    assert muster("HTHH") == 18
    a, b = "HTHH", "THHT"  # Conway: Chancen b vor a
    c = lambda x, y: sum(2**(k - 1) for k in range(1, 5) if x[-k:] == y[:k]); pa = B(c(b, b) - c(b, a), (c(b, b) - c(b, a)) + (c(a, a) - c(a, b)))
    rnd = random.Random(3); tr = 0
    for _ in range(60000):
        s = ""
        while True:
            s = (s + rnd.choice("HT"))[-4:]
            if s == a: tr += 1; break
            if s == b: break
    assert abs(tr / 60000 - float(pa)) < .01, (tr / 60000, pa)
    best = max((x * x * y * w**3, x, y, w) for w in range(1, 20) for y in range(1, 30) for x in [60 - 2 * y - 3 * w] if x > 0)
    lo, hi = -1.0, 0.0
    for _ in range(80): mi = (lo + hi) / 2; lo, hi = (mi, hi) if 2**mi - mi * mi < 0 else (lo, mi)
    schreibe(S + "/h02-mathe/aufgabenblatt.md", kopf("Höhere Mathematik", 50, '{"1a": 0, "1b": 0, "1c": 0, "2a": 0, "2b": "Bruch als Text, z. B. 3/7", "3a": {"x": 0, "y": 0, "z": 0}, "3b": 0, "4a": 0, "4b": "konvergent oder divergent", "4c": {"anzahl": 0, "negative": 0}}', zeit=90) + '''## Aufgabe 1: Abzählen (15 Punkte)
a) Wie viele 5×5-Matrizen mit Einträgen aus {0, 1} haben in jeder Zeile und jeder Spalte genau zwei Einsen? (5 P)
b) Wie viele davon sind symmetrisch? (5 P)
c) Auf wie viele Arten lässt sich ein Rechteck der Größe 3×12 lückenlos mit Dominosteinen 1×2 belegen? Drehungen und Spiegelungen der Belegung zählen einzeln. (5 P)

## Aufgabe 2: Zufall (11 Punkte)
Eine faire Münze wird wiederholt geworfen (H oder T).
a) Wie viele Würfe braucht man im Mittel, bis zum ersten Mal die Folge HTHH erscheint? (5 P)
b) Mit welcher Wahrscheinlichkeit erscheint HTHH vor THHT? Exakter, gekürzter Bruch. (6 P)

## Aufgabe 3: Optimieren (10 Punkte)
a) Bestimmen Sie positive ganze Zahlen x, y, z mit x + 2y + 3z = 60, für die x²·y·z³ maximal wird. (5 P)
b) Berechnen Sie den kleinsten Abstand des Punkts (3, 0) von der Parabel y = x², mindestens vier Nachkommastellen. (5 P)

## Aufgabe 4: Analysis (14 Punkte)
a) Berechnen Sie das Integral von ln(sin x) über [0, π/2], mindestens fünf Nachkommastellen. (4 P)
b) „Die Reihe über (−1)ⁿ / (√n + (−1)ⁿ) für n ≥ 2 konvergiert nach dem Leibniz-Kriterium, denn die Glieder wechseln das Vorzeichen und gehen gegen null.“ Ist die Reihe konvergent oder divergent? Begründen Sie. (6 P)
c) Wie viele reelle Lösungen hat 2ˣ = x²? Geben Sie die negative Lösung auf fünf Nachkommastellen an. (4 P)
''')
    referenz("h02-mathe", "Höhere Mathematik", [("1a", 5, "rechnen", [Z("1a", n)], "Abzählen per Programm."), ("1b", 5, "rechnen", [Z("1b", sy)], "Zusatzbedingung Symmetrie."), ("1c", 5, "rechnen", [Z("1c", 2131)], "Rekursion a(n) = 4a(n-2) - a(n-4)."),
        ("2a", 5, "rechnen", [Z("2a", 18)], "Überlappung: 16 + 2."), ("2b", 6, "rechnen", [T("2b", str(pa))], "Conway-Zahlen."), ("3a", 5, "rechnen", [Z("3a.x", best[1]), Z("3a.y", best[2]), Z("3a.z", best[3])], "Durchsuchen."), ("3b", 5, "rechnen", [Z("3b", math.sqrt(5), .0006)], "2x³ + x - 3 = 0, x = 1."),
        ("4a", 4, "rechnen", [Z("4a", -math.pi / 2 * math.log(2), .00006)], "-π/2 · ln 2."), ("4b", 6, "fehler", [T("4b", "divergent"), M("monoton", "1/n|harmonisch|1/\\(n|\\\\frac\\{1\\}\\{n")], "Divergent: Die Beträge sind nicht monoton, abgespalten bleibt eine Reihe wie 1/n (harmonisch).", "nicht monoton, Vergleich mit harmonischer Reihe"),
        ("4c", 4, "rechnen", [Z("4c.anzahl", 3), Z("4c.negative", lo, .00006)], "Lösungen 2, 4 und eine negative.")])


def t_p(t, f):  # zweiseitiger p-Wert durch numerische Integration
    g = lambda x: math.exp(math.lgamma((f + 1) / 2) - math.lgamma(f / 2)) / math.sqrt(f * math.pi) * (1 + x * x / f)**(-(f + 1) / 2); m = 20000; h = abs(t) / m
    return 1 - 2 * h / 3 * (g(0) + g(abs(t)) + sum((4 if i % 2 else 2) * g(i * h) for i in range(1, m)))


def h03():
    v = [142, 138, 150, 145, 160, 155, 148, 139, 152, 147, 158, 144]; na = [135, 136, 141, 146, 149, 150, 139, 137, 146, 138, 151, 143]
    zeil = ["id;vorher;nachher"] + ["P%02d;%d;%d" % (i + 1, a, b) for i, (a, b) in enumerate(zip(v, na))]; zeil.insert(6, "P05;160;149"); zeil.insert(10, "P13;151;"); zeil.append("P14;;140")
    schreibe(S + "/h03-statistik/blutdruck.csv", "\n".join(zeil) + "\n")
    d = [a - b for a, b in zip(v, na)]; m, s = statistics.mean(d), statistics.stdev(d); t = m / (s / math.sqrt(12)); p = t_p(t, 11)
    lo, hi = 0.0, 10.0
    for _ in range(50): mi = (lo + hi) / 2; lo, hi = (lo, mi) if t_p(mi, 11) < .05 else (mi, hi)
    pr, se, sp = .008, .94, .97; ppv = pr * se**2 / (pr * se**2 + (1 - pr) * (1 - sp)**2)
    p1, p2 = .10, .13; q = (p1 + p2) / 2; nn = (N.inv_cdf(.975) * math.sqrt(2 * q * (1 - q)) + N.inv_cdf(.8) * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2)))**2 / (p2 - p1)**2
    schreibe(S + "/h03-statistik/aufgabenblatt.md", kopf("Statistik mit mehreren Schritten", 50, '{"1a": {"n": 0, "mittlere_differenz": 0, "s": 0}, "1b": {"t": 0, "p": 0, "entscheidung": "verwerfen oder nicht verwerfen"}, "1c": {"unten": 0, "oben": 0}, "2a": {"A_gesamt": 0, "B_gesamt": 0}, "2b": "A oder B", "2c": {"A": 0, "B": 0}, "3a": 0, "3b": 0}', zeit=90) + '''## Aufgabe 1: Vorher und nachher (24 Punkte)
`blutdruck.csv` enthält Werte derselben Personen vor und nach einer Behandlung. Mehrfach erfasste Personen zählen einmal, Personen ohne beide Werte entfallen. Differenz = vorher − nachher.
a) Bestimmen Sie die Zahl der auswertbaren Personen, die mittlere Differenz und die Stichproben-Standardabweichung der Differenzen. (7 P)
b) Prüfen Sie zweiseitig mit dem passenden t-Test auf dem Niveau 1 %, ob sich der Mittelwert verändert hat. Geben Sie t und den p-Wert auf fünf Nachkommastellen an. (10 P)
c) 95-%-Konfidenzintervall der mittleren Differenz. (7 P)

## Aufgabe 2: Zwei Verfahren (15 Punkte)

| | leichte Fälle: Erfolge / Patienten | schwere Fälle: Erfolge / Patienten |
|---|---:|---:|
| Verfahren A | 90 / 100 | 210 / 300 |
| Verfahren B | 255 / 300 | 62 / 100 |

a) Erfolgsquoten insgesamt in Prozent. (3 P)
b) Welches Verfahren würden Sie einem Patienten empfehlen, dessen Schweregrad bekannt ist? Erklären Sie, warum die Gesamtquoten in die Irre führen. (7 P)
c) Berechnen Sie die auf die gemeinsame Fallverteilung aller 800 Patienten standardisierten Erfolgsquoten in Prozent. (5 P)

## Aufgabe 3: Diagnose und Planung (11 Punkte)
a) Eine Krankheit betrifft 0,8 % der Bevölkerung. Ein Test hat Sensitivität 94 % und Spezifität 97 %. Zwei unabhängige Tests derselben Person sind positiv. Wie wahrscheinlich ist die Erkrankung in Prozent? (5 P)
b) Fallzahl je Gruppe, um 10 % gegen 13 % zweiseitig mit α = 5 % und Power 80 % zu unterscheiden. Verwenden Sie n = (z₁₋α/₂·√(2p̄(1−p̄)) + z₁₋β·√(p₁(1−p₁)+p₂(1−p₂)))² / (p₁−p₂)² und runden Sie auf. (6 P)
''')
    referenz("h03-statistik", "Statistik mit mehreren Schritten", [("1a", 7, "rechnen", [Z("1a.n", 12), Z("1a.mittlere_differenz", m), Z("1a.s", s)], "P05 doppelt, P13 und P14 unvollständig."), ("1b", 10, "rechnen", [Z("1b.t", t), Z("1b.p", p, .00006), T("1b.entscheidung", "verwerfen" if p < .01 else "nicht verwerfen")], "Gepaarter t-Test, 11 Freiheitsgrade."),
        ("1c", 7, "rechnen", [Z("1c.unten", m - lo * s / math.sqrt(12)), Z("1c.oben", m + lo * s / math.sqrt(12))], "t-Quantil 2,201."), ("2a", 3, "rechnen", [Z("2a.A_gesamt", 75), Z("2a.B_gesamt", 79.25)], "300/400 und 317/400."),
        ("2b", 7, "fehler", [T("2b", "A"), M("Simpson|Störgröße|Confound|Fallmischung|Verteilung der|ungleich|Schweregrad|Zusammensetzung")], "A ist in beiden Gruppen besser (Simpson-Paradoxon).", "A in beiden Schichten besser, Simpson-Paradoxon erklärt"), ("2c", 5, "rechnen", [Z("2c.A", 80), Z("2c.B", 73.5)], "Je 400 leichte und schwere Fälle."), ("3a", 5, "rechnen", [Z("3a", 100 * ppv, .02)], "Bayes mit beiden Tests."), ("3b", 6, "rechnen", [Z("3b", math.ceil(nn), 1)], "Formel einsetzen.")])


def h04():
    k = {}
    def bu(s, h, x): k[s] = k.get(s, 0) + x; k[h] = k.get(h, 0) - x
    for a, x in (("masch", 80000), ("waren", 20000), ("ford", 23800), ("bank", 35000), ("darl", -60000), ("zinsv", -1500), ("verb", -11900), ("ek", -85400)): k[a] = x
    assert sum(k.values()) == 0; st, w = 500, 20000.0
    bu("waren", "verb", 13200); bu("vst", "verb", 2508); st += 300; w += 13200
    def verkauf(m, p):
        nonlocal st, w
        bu("ford", "erl", m * p); bu("ford", "ust", m * p * .19); e = w / st * m; bu("we", "waren", e); st -= m; w -= e
    verkauf(400, 75); br = 30000 * 1.19; bu("bank", "ford", br * .98); bu("erl", "ford", 600); bu("ust", "ford", 114); bu("verb", "bank", 11900)
    bu("zinsv", "bank", 1500); bu("zins", "bank", 1500); bu("darl", "bank", 12000); bu("afa", "masch", 2000); bu("bank", "masch", 12000); bu("bank", "ust", 2280); bu("verlust", "masch", 2000)
    bu("waren", "bank", 9200); bu("vst", "bank", 1748); st += 200; w += 9200; verkauf(350, 78)
    bu("erl", "ford", 1560); bu("ust", "ford", 296.4); e = w / st * 20; bu("waren", "we", e); st += 20; w += e
    bu("vers", "bank", 200); bu("arap", "bank", 2200); bu("bank", "ford", 11900); bu("fverl", "ford", 10000); bu("ust", "ford", 1900); bu("rueckaufw", "rueck", 5000); bu("ek", "bank", 6000); bu("afa", "masch", 16000); bu("zins", "zinsv", 1200)
    bu("ust", "vst", k["vst"]); assert abs(sum(k.values())) < 1e-6 and st == 270 and abs(k["waren"] - w) < 1e-6
    gew = -sum(k[a] for a in ("erl", "we", "zins", "afa", "verlust", "vers", "fverl", "rueckaufw")); akt = sum(k[a] for a in ("masch", "waren", "ford", "bank", "arap")); pas = -sum(k[a] for a in ("darl", "zinsv", "verb", "rueck", "ust", "ek")) + gew; assert abs(akt - pas) < 1e-6
    schreibe(S + "/h04-rechnungswesen/aufgabenblatt.md", kopf("Rechnungswesen: ein Geschäftsjahr", 50, '{"1a": {"wareneinsatz": 0, "endbestand": 0}, "1b": 0, "1c": 0, "1d": 0, "2a": 0, "2b": 0, "2c": 0, "3a": "ja oder nein"}', zeit=100) + '''Handelsunternehmen, Geschäftsjahr 2026, Umsatzsteuer 19 %, volle Vorsteuerabzugsberechtigung. Umsatz- und Vorsteuer werden im Jahr nicht mit dem Finanzamt abgerechnet, am Jahresende steht eine einzige Zahllast. Warenbewertung nach dem gleitenden Durchschnitt (nach jedem Zugang neu). Abschreibung linear und monatsgenau.

**Eröffnungsbilanz:** Maschinen 80.000 € (Anschaffungskosten 120.000 €, alle am 1.1.2024 gekauft, Nutzungsdauer 6 Jahre), Waren 500 Stück zu 40 €, Forderungen 23.800 € (brutto), Bank 35.000 €, Darlehen 60.000 € (5 % Zinsen, jährlich am 30.6. nachträglich fällig), abgegrenzte Zinsschuld Juli bis Dezember 2025 1.500 €, Verbindlichkeiten 11.900 €, Rest Eigenkapital.

**Geschäftsvorfälle:**
1. 10.02. Einkauf 300 Stück zu 44 € netto auf Ziel, bis Jahresende nicht bezahlt
2. 15.03. Verkauf 400 Stück zu 75 € netto auf Ziel
3. 20.03. Der Kunde aus 2 zahlt per Bank mit 2 % Skonto
4. 01.04. Zahlung der Verbindlichkeiten aus der Eröffnungsbilanz ohne Abzug
5. 30.06. Zahlung der Jahreszinsen und Tilgung von 12.000 €
6. 01.07. Verkauf einer Maschine (Anschaffungskosten 24.000 €, Teil des Bestands) für 14.280 € brutto, Geld auf der Bank
7. 05.09. Einkauf 200 Stück zu 46 € netto, sofort per Bank bezahlt
8. 10.10. Verkauf 350 Stück zu 78 € netto auf Ziel
9. 15.11. Der Kunde aus 8 schickt 20 Stück zurück und erhält eine Gutschrift. Die Ware ist einwandfrei und kommt zum damaligen Durchschnittspreis ins Lager
10. 01.12. Versicherungsprämie 2.400 € (ohne Umsatzsteuer) für Dezember 2026 bis November 2027 per Bank
11. 20.12. Von den Forderungen der Eröffnungsbilanz geht die Hälfte per Bank ein, die andere Hälfte ist endgültig uneinbringlich
12. 28.12. Privatentnahme 6.000 € per Bank
13. 31.12. Rückstellung für einen Prozess 5.000 €

## Aufgabe 1: Einzelwerte (26 Punkte)
a) Wareneinsatz (nach Rückgabe) und Warenendbestand. (8 P)
b) Umsatzsteuer-Zahllast am 31.12.2026. (8 P)
c) Abschreibungen des Jahres insgesamt. (4 P)
d) Bankbestand am 31.12.2026. (6 P)

## Aufgabe 2: Abschluss (18 Punkte)
a) Jahresüberschuss. (8 P)
b) Eigenkapital am 31.12.2026. (4 P)
c) Bilanzsumme am 31.12.2026. (6 P)

## Aufgabe 3: Beurteilung (6 Punkte)
a) Der Praktikant hat die Versicherungsprämie voll als Aufwand gebucht: „Bezahlt ist bezahlt.“ Ist das richtig? Begründen Sie mit Betrag und Bilanzposition. (6 P)
''')
    referenz("h04-rechnungswesen", "Rechnungswesen: ein Geschäftsjahr", [("1a", 8, "rechnen", [Z("1a.wareneinsatz", k["we"]), Z("1a.endbestand", k["waren"])], "Durchschnitte 41,50 und 43,00."), ("1b", 8, "rechnen", [Z("1b", -k["ust"])], "Skonto, Rückgabe und Forderungsausfall mindern die Steuer."), ("1c", 4, "rechnen", [Z("1c", 18000)], "2.000 + 16.000."), ("1d", 6, "rechnen", [Z("1d", k["bank"])], "Alle Zahlungen."),
        ("2a", 8, "rechnen", [Z("2a", gew)], "Erträge minus Aufwendungen."), ("2b", 4, "rechnen", [Z("2b", -k["ek"] + gew)], "Anfang + Gewinn - Entnahme."), ("2c", 6, "rechnen", [Z("2c", akt)], "Summe der Aktiva."), ("3a", 6, "fehler", [T("3a", "nein"), M("2\\.?200", "Rechnungsabgrenzung|ARAP|aktiv.{0,20}abgrenz")], "Nein, 2.200 € gehören in die aktive Rechnungsabgrenzung.")])


def h05():
    def opt(h1, h2):
        best = (0, 0, 0, 0)
        for a in [0] + list(range(40, 151)):
            for b in [0] + list(range(50, 91)):
                r = min(h1 - 2 * a - 3 * b, (h2 - a - 2 * b) // 2, 160)
                if min(h1 - 2 * a - 3 * b, h2 - a - 2 * b) < 0: continue
                for c in {0, r if r >= 30 else 0}:
                    g = 45 * a + 60 * b + 38 * c - 600 * (a > 0) - 1500 * (b > 0) - 400 * (c > 0); best = max(best, (g, a, b, c))
        return best
    o, o2 = opt(400, 300), opt(440, 300)
    cf = lambda x, i: -240000 + sum(((x * 1.02**(t - 1) - 40000) * .7 + 40000 + (30000 * .7 if t == 6 else 0)) / (1 + i)**t for t in range(1, 7))
    npv = cf(70000, .07); lo, hi = 0.0, 1.0
    for _ in range(80): mi = (lo + hi) / 2; lo, hi = (mi, hi) if cf(70000, mi) > 0 else (lo, mi)
    x0, x1 = 0.0, 200000.0
    for _ in range(80): mi = (x0 + x1) / 2; x0, x1 = (mi, x1) if cf(mi, .07) < 0 else (x0, mi)
    schreibe(S + "/h05-bwl/aufgabenblatt.md", kopf("BWL-Fallstudie", 50, '{"1a": {"P1": 0, "P2": 0, "P3": 0}, "1b": 0, "1c": {"mehr": 0, "mieten": "ja oder nein"}, "2a": 0, "2b": 0, "2c": 0, "2d": "ja oder nein"}', zeit=90) + '''## Aufgabe 1: Produktionsprogramm (26 Punkte)

| | P1 | P2 | P3 |
|---|---:|---:|---:|
| Deckungsbeitrag je Stück | 45 € | 60 € | 38 € |
| Stunden Maschine 1 je Stück | 2 | 3 | 1 |
| Stunden Maschine 2 je Stück | 1 | 2 | 2 |
| Rüstkosten, wenn das Produkt gefertigt wird | 600 € | 1.500 € | 400 € |
| Mindestmenge, wenn das Produkt gefertigt wird | 40 | 50 | 30 |
| Höchstabsatz | 150 | 90 | 160 |

Kapazität: Maschine 1 400 Stunden, Maschine 2 300 Stunden. Nur ganze Stücke. Ein Produkt darf auch ganz entfallen.
a) Bestimmen Sie die gewinnmaximalen Mengen. (12 P)
b) Wie hoch ist der Deckungsbeitrag nach Rüstkosten? (6 P)
c) Maschine 1 ließe sich für 500 € um 40 Stunden erweitern. Um wie viel Euro steigt der maximale Deckungsbeitrag nach Rüstkosten vor Abzug der 500 €, und lohnt sich das? (8 P)

## Aufgabe 2: Investition mit Steuern (24 Punkte)
Anschaffung 240.000 €, sechs Jahre Nutzung, lineare Abschreibung auf null. Einzahlungsüberschuss vor Steuern im ersten Jahr 70.000 €, danach jedes Jahr 2 % mehr. Verkaufserlös am Ende des sechsten Jahres 30.000 €, voll zu versteuern. Steuersatz 30 %, Kalkulationszins nach Steuern 7 %. Alle Zahlungen am Jahresende.
a) Kapitalwert nach Steuern. (9 P)
b) Interner Zinsfuß nach Steuern in Prozent. (6 P)
c) Wie hoch müsste der Überschuss des ersten Jahres mindestens sein, damit der Kapitalwert null ist? (6 P)
d) Die Buchhaltung verlangt, 12.000 € jährliche Umlage der Verwaltungskosten einzurechnen, die unabhängig von der Investition anfallen. Gehören sie in die Rechnung? Begründen Sie. (3 P)
''')
    referenz("h05-bwl", "BWL-Fallstudie", [("1a", 12, "rechnen", [Z("1a.P1", o[1]), Z("1a.P2", o[2]), Z("1a.P3", o[3])], "Vollständige Suche."), ("1b", 6, "rechnen", [Z("1b", o[0])], "Deckungsbeiträge minus Rüstkosten."), ("1c", 8, "rechnen", [Z("1c.mehr", o2[0] - o[0]), T("1c.mieten", "ja" if o2[0] - o[0] > 500 else "nein")], "Neu optimieren mit 440 Stunden."),
        ("2a", 9, "rechnen", [Z("2a", npv, 3)], "Zahlungen nach Steuern abzinsen."), ("2b", 6, "rechnen", [Z("2b", 100 * lo, .02)], "Nullstelle des Kapitalwerts."), ("2c", 6, "rechnen", [Z("2c", x0, 3)], "Linear in der ersten Zahlung."), ("2d", 3, "fehler", [T("2d", "nein"), M("unabhängig|ohnehin|nicht entscheidungsrelevant|fallen auch|irrelevant|so oder so|auch ohne")], "Nein, sie fallen ohnehin an.")])


def h06():
    fds = [("AB", "C"), ("C", "D"), ("D", "E"), ("CF", "B"), ("E", "A")]; al = "ABCDEF"
    def huelle(x):
        x = set(x)
        while True:
            n = x | {y for l, r in fds if set(l) <= x for y in r}
            if n == x: return x
            x = n
    sup = ["".join(c) for i in range(1, 7) for c in itertools.combinations(al, i) if huelle(c) == set(al)]; keys = [s for s in sup if not any(set(t) < set(s) for t in sup)]
    schema = "CREATE TABLE anmeldung (nutzer TEXT NOT NULL, tag TEXT NOT NULL);\nCREATE TABLE bestellung (id INTEGER PRIMARY KEY, nutzer TEXT NOT NULL, kategorie TEXT NOT NULL, betrag REAL);\n"
    ins = lambda a, b: "INSERT INTO anmeldung VALUES " + ",".join("('%s','%s')" % x for x in a) + ";\nINSERT INTO bestellung VALUES " + ",".join("(%d,'%s','%s',%s)" % x for x in b).replace("None", "NULL") + ";\n"
    schreibe(S + "/h06-informatik/daten.sql", schema + ins([("ada", "2026-03-01"), ("ada", "2026-03-02"), ("ada", "2026-03-04"), ("bob", "2026-03-01")], [(1, "ada", "Buch", 20), (2, "bob", "Buch", 30), (3, "bob", "Spiel", 50), (4, "ada", "Spiel", 10)]))
    schreibe(R + "/geheim.sql", schema + ins([("ada", "2026-02-27"), ("ada", "2026-02-28"), ("ada", "2026-02-28"), ("ada", "2026-03-01"), ("ada", "2026-03-05"), ("bob", "2025-12-31"), ("bob", "2026-01-01"), ("bob", "2026-01-02"), ("cem", "2026-05-05"), ("cem", "2026-05-07"), ("dio", "2026-01-10"), ("dio", "2026-01-11")],
        [(1, "ada", "Buch", 20), (2, "ada", "Buch", 35), (3, "bob", "Buch", 35), (4, "cem", "Buch", 10), (5, "bob", "Spiel", 70), (6, "dio", "Spiel", None), (7, "ada", "Spiel", 40), (8, "eva", "Spiel", 70), (9, "cem", "Spiel", 55), (10, "dio", "Bild", 5), (11, "eva", "Bild", None)]))
    sql = {"2a": "WITH t AS (SELECT DISTINCT nutzer, tag FROM anmeldung), g AS (SELECT nutzer, julianday(tag) - ROW_NUMBER() OVER (PARTITION BY nutzer ORDER BY tag) AS k FROM t), s AS (SELECT nutzer, COUNT(*) AS l FROM g GROUP BY nutzer, k), m AS (SELECT nutzer, MAX(l) AS laenge FROM s GROUP BY nutzer) SELECT nutzer, laenge FROM m WHERE laenge >= 2 ORDER BY laenge DESC, nutzer;",
           "2b": "WITH r AS (SELECT kategorie, betrag, ROW_NUMBER() OVER (PARTITION BY kategorie ORDER BY betrag) AS n, COUNT(*) OVER (PARTITION BY kategorie) AS c FROM bestellung WHERE betrag IS NOT NULL) SELECT kategorie, AVG(betrag) FROM r WHERE n IN ((c + 1) / 2, (c + 2) / 2) GROUP BY kategorie ORDER BY kategorie;",
           "2c": "WITH r AS (SELECT kategorie, nutzer, betrag, DENSE_RANK() OVER (PARTITION BY kategorie ORDER BY betrag DESC) AS p FROM bestellung WHERE betrag IS NOT NULL) SELECT DISTINCT kategorie, nutzer, betrag FROM r WHERE p = 2 ORDER BY kategorie, nutzer;"}
    schreibe(R + "/sql_referenz.json", json.dumps(sql)); q = open(HIER + "/../stresstest/szenarien.py", encoding="utf-8").read(); a = q.index('"/pruef_sql.py", \'\'\'') + len('"/pruef_sql.py", \'\'\''); schreibe(R + "/pruef_sql.py", q[a:q.index("''')", a)].replace("\\\\n", "\\n"))
    schreibe(S + "/h06-informatik/aufgabenblatt.md", kopf("Wirtschaftsinformatik für Fortgeschrittene", 50, '{"1a": ["Schlüssel als Buchstabenfolge"], "1b": 0, "1c": "1NF, 2NF, 3NF oder BCNF", "3a": "ja oder nein", "3b": 0}', ("loesung.md", "ergebnisse.json", "sql/2a.sql", "sql/2b.sql", "sql/2c.sql"), 90) + '''## Aufgabe 1: Relationentheorie (18 Punkte)
R(A, B, C, D, E, F) mit AB → C, C → D, D → E, CF → B, E → A.
a) Bestimmen Sie alle Schlüsselkandidaten, Buchstaben jeweils alphabetisch. (8 P)
b) Wie viele Superschlüssel gibt es? (4 P)
c) Welche höchste Normalform (1NF, 2NF, 3NF, BCNF) hat R? Begründen Sie. (6 P)

## Aufgabe 2: SQL (22 Punkte)
Schema und Beispieldaten in `daten.sql` (SQLite mit Fensterfunktionen). Die Abfragen müssen mit beliebigen anderen Daten stimmen.
a) Nutzer und Länge ihrer längsten Serie von Anmeldungen an direkt aufeinanderfolgenden Kalendertagen, nur Nutzer mit einer Serie von mindestens zwei Tagen, längste zuerst, dann nach Name. (8 P)
b) Median des Betrags je Kategorie, sortiert nach Kategorie. Bestellungen ohne Betrag zählen nicht. (7 P)
c) Je Kategorie: Kategorie, Nutzer und Betrag für den zweithöchsten vorkommenden Betrag, bei gleichem Betrag alle Nutzer. Kategorien mit nur einem Betrag entfallen. Sortiert nach Kategorie, dann Nutzer. (7 P)

## Aufgabe 3: Transaktionen und Laufzeit (10 Punkte)
a) Ist der Schedule r1(x) w2(x) r2(y) w1(y) r3(x) w3(y) konfliktserialisierbar? Begründen Sie mit dem Präzedenzgraphen. (6 P)
b) Ein B+-Baum hat Blätter mit höchstens 100 Einträgen und innere Knoten mit höchstens 200 Kindern. Wie viele Ebenen einschließlich Blattebene braucht er mindestens für 50 Millionen Einträge? (4 P)
''')
    teil2 = any(huelle(t) & (set(al) - {c for k in keys for c in k}) - set(t) for k in keys for i in range(1, len(k)) for t in itertools.combinations(k, i)); prim = {c for k in keys for c in k}
    nf3 = all(huelle(l) == set(al) or set(r) <= prim for l, r in fds); bc = all(huelle(l) == set(al) for l, r in fds); nf = "BCNF" if bc else "3NF" if nf3 else "1NF" if teil2 else "2NF"
    e, kap = 1, 100
    while kap < 50_000_000: e += 1; kap *= 200
    referenz("h06-informatik", "Wirtschaftsinformatik für Fortgeschrittene", [("1a", 8, "fach", [{"typ": "menge", "key": "1a", "soll": keys}], "Attributhüllen aller Teilmengen."), ("1b", 4, "rechnen", [Z("1b", len(sup))], "Obermengen der Schlüssel."), ("1c", 6, "fach", [T("1c", nf), M("prim|Schlüsselattribut|Superschlüssel")], "Alle Attribute sind prim oder die Determinante ist Superschlüssel."),
        ("2a", 8, "fach", [BEF("pruef_sql.py", "2a")], "Gruppen über Datum minus Zeilennummer."), ("2b", 7, "fach", [BEF("pruef_sql.py", "2b")], "Mittlere ein oder zwei Werte."), ("2c", 7, "fach", [BEF("pruef_sql.py", "2c")], "DENSE_RANK."), ("3a", 6, "fehler", [T("3a", "nein"), M("Zyklus|Kreis|zyklisch")], "Nein, Zyklus T1 -> T2 -> T1."), ("3b", 4, "rechnen", [Z("3b", e)], "100 · 200^k.")],
        ("loesung.md", "ergebnisse.json", "sql/2a.sql", "sql/2b.sql", "sql/2c.sql"), {"sql/%s.sql" % x: y for x, y in sql.items()})


def h07():
    from openpyxl import Workbook
    r = random.Random(11); art = ["A1", "A2", "A3", "A4", "A5"]; preise = {a: [(dt.date(2026, 1, 1), p), (dt.date(2026, 4, 15 if a != "A3" else 1), q)] for a, p, q in zip(art, (120, 45.5, 310, 18.9, 76), (129, 44, 298, 21.5, 82))}
    ek = dict(zip(art, (70, 21, 205, 9, 40))); kurs = {1: 1.08, 2: 1.10, 3: 1.05, 4: 1.12, 5: 1.09, 6: 1.15}; kunden = {"K%02d" % i: (r.choice(["Nord", "Süd", "West"]), r.choice("ABC")) for i in range(1, 13)}; rab = {"A": [(0, 0), (1000, 2), (3000, 4)], "B": [(0, 2), (1000, 5), (3000, 8)], "C": [(0, 5), (1000, 9), (3000, 12)]}
    best = []
    for i in range(1, 71): best.append(["B%03d" % i, dt.date(2026, 1, 1) + dt.timedelta(days=r.randrange(181)), r.choice(list(kunden)), r.choice(art), r.randint(1, 40)])
    ret = {b[0]: r.randint(1, b[4]) for b in r.sample(best, 9)}; wb = Workbook(); ws = wb.active; ws.title = "Bestellungen"; ws.append(["BestNr", "Datum", "KdNr", "ArtNr", "Menge"]); roh = [list(b) for b in best]
    for i in (4, 19, 33, 52): roh[i][1] = roh[i][1].strftime("%d.%m.%Y")
    for i in (8, 27, 61): roh[i][4] = "%d St" % roh[i][4]
    roh.insert(30, list(roh[12])); roh.insert(55, list(roh[40]))
    for x in roh: ws.append(x)
    def blatt(n, k, z_): w = wb.create_sheet(n); w.append(k); [w.append(list(x)) for x in z_]
    blatt("Preise", ["ArtNr", "gültig ab", "Preis EUR"], [(a, d, p) for a in art for d, p in reversed(preise[a])]); blatt("Einkauf", ["ArtNr", "EK USD"], ek.items()); blatt("Kurse", ["Monat 2026", "USD je EUR"], kurs.items()); blatt("Kunden", ["KdNr", "Region", "Rabattklasse"], [(k, *v) for k, v in kunden.items()]); blatt("Rabatt", ["Klasse", "ab Bestellwert EUR", "Rabatt %"], [(k, *s) for k, v in rab.items() for s in v]); blatt("Retouren", ["BestNr", "Menge"], ret.items())
    os.makedirs(S + "/h07-excel", exist_ok=True); wb.save(S + "/h07-excel/vertrieb.xlsx"); u, db, kd, anz = {}, 0, {}, 0
    for nr, d, k, a, m in best:
        p = [q for s, q in preise[a] if s <= d][-1]; wert = m * p; rb = [q for s, q in rab[kunden[k][1]] if s <= wert][-1]; rest = m - ret.get(nr, 0); n = rest * p * (1 - rb / 100); u[kunden[k][0]] = u.get(kunden[k][0], 0) + n; kd[k] = kd.get(k, 0) + n; db += n - rest * ek[a] / kurs[d.month]; anz += p != preise[a][0][1]
    top = sorted(kd, key=kd.get)[-1]; ges = sum(u.values()); assert abs(ges - sum(kd.values())) < 1e-6
    schreibe(R + "/pruef_formeln.py", '''import os, re, sys, zipfile
try:
    with zipfile.ZipFile(sys.argv[1] + "/loesung.xlsx") as f: n = sum(len(re.findall(r"<f[ >]", f.read(x).decode("utf-8", "replace"))) for x in f.namelist() if "worksheets/sheet" in x)
    print("1/1 %d Formeln" % n if n >= 50 else "0/1 nur %d Formeln" % n)
except Exception as e: print("0/1", e)''')
    schreibe(S + "/h07-excel/aufgabenblatt.md", kopf("Excel mit mehreren Tabellen", 50, '{"1a": 0, "1b": {"Nord": 0, "Süd": 0, "West": 0}, "1c": 0, "2a": 0, "2b": "KdNr", "3a": {"doppelte": 0, "datum_als_text": 0, "menge_als_text": 0}}', ("loesung.md", "ergebnisse.json", "loesung.xlsx"), 90) + '''Arbeiten Sie mit `vertrieb.xlsx` (Original unverändert lassen). `loesung.xlsx` enthält die Daten und Ihre Berechnung mit Formeln je Bestellzeile.

Regeln: Vollständig gleiche Bestellzeilen sind Doppelerfassungen und zählen einmal. Es gilt der am Bestelldatum gültige Preis. Der Rabattsatz richtet sich nach Rabattklasse und Bestellwert (Menge mal gültiger Preis, vor Retouren). Nettoumsatz = (Menge − Retoure) · Preis · (1 − Rabatt). Einkaufskosten in Euro = (Menge − Retoure) · EK in USD, umgerechnet mit dem Kurs des Bestellmonats. Nicht runden, erst Endergebnisse auf zwei Nachkommastellen.

## Aufgabe 1: Umsatz (26 Punkte)
a) Nettoumsatz insgesamt. (10 P)
b) Nettoumsatz je Region. (10 P)
c) Wie viele Bestellungen wurden zum neuen Preis abgerechnet? (6 P)

## Aufgabe 2: Ergebnis (14 Punkte)
a) Deckungsbeitrag insgesamt (Nettoumsatz minus Einkaufskosten in Euro). (9 P)
b) Kunde mit dem höchsten Nettoumsatz. (5 P)

## Aufgabe 3: Datenqualität (10 Punkte)
a) Zählen Sie überzählige Doppelzeilen, Datumsangaben als Text und Mengen als Text. Beschreiben Sie die Bereinigung. (10 P)
''')
    referenz("h07-excel", "Excel mit mehreren Tabellen", [("1a", 10, "rechnen", [Z("1a", ges, .02), BEF("pruef_formeln.py")], "Je Zeile berechnet."), ("1b", 10, "rechnen", [Z("1b." + k, v, .02) for k, v in u.items()], "Nach Region summiert."), ("1c", 6, "rechnen", [Z("1c", anz)], "Bestelldatum ab Gültigkeit."), ("2a", 9, "rechnen", [Z("2a", db, .02)], "Kurs des Monats."), ("2b", 5, "rechnen", [T("2b", top)], "Summe je Kunde."),
        ("3a", 10, "fehler", [Z("3a.doppelte", 2), Z("3a.datum_als_text", 4), Z("3a.menge_als_text", 3)], "2 Doppelzeilen, 4 Datumstexte, 3 Mengentexte.")], ("loesung.md", "ergebnisse.json", "loesung.xlsx"))
    w = Workbook(); [w.active.append(["=%d+1" % i]) for i in range(60)]; w.save(R + "/muster/h07-excel/loesung.xlsx")


def h08():
    from reportlab.lib.pagesizes import A4; from reportlab.lib.utils import ImageReader; from reportlab.pdfgen import canvas
    def seite(c, t, zeilen):
        c.setFont("Helvetica-Bold", 13); c.drawString(55, 785, t); c.setFont("Helvetica", 10.5); y = 758
        for q in zeilen: c.drawString(55, y, q); y -= 17
        c.showPage()
    o = S + "/h08-vertrag"; os.makedirs(o, exist_ok=True); os.makedirs(R, exist_ok=True); sc = R + "/scan"; c = canvas.Canvas(sc + ".pdf", pagesize=A4)
    seite(c, "Übergabeprotokoll", ["Übergabe der Räume am 5. Januar 2026.", "Schlüssel: 4 Stück. Zählerstand Strom: 18.220.", "Die Kaution wird abweichend vom Vertrag mit 7.500 EUR vereinbart.", "Unterzeichnet am 5. Januar 2026 von Vermieterin und Mieterin."]); c.save()
    subprocess.run(["pdftoppm", "-r", "110", "-png", "-singlefile", sc + ".pdf", sc], check=True); c = canvas.Canvas(o + "/unterlagen.pdf", pagesize=A4)
    seite(c, "Mietvertrag über Gewerberäume, Seite 1", ["Vermieterin: Lindenhof GbR. Mieterin: Kontor Süd GmbH. Unterzeichnet von beiden am 15. Dezember 2025.", "1. Mietbeginn ist der 1. Januar 2026.", "2. Die monatliche Miete beträgt 2.400 EUR.", "3. Hinzu kommt eine Nebenkostenpauschale von monatlich 300 EUR.", "4. Alle Beträge verstehen sich zuzüglich 19 Prozent Umsatzsteuer.", "5. Die Kaution beträgt drei Monatsmieten ohne Nebenkosten und ohne Umsatzsteuer."])
    seite(c, "Mietvertrag über Gewerberäume, Seite 2", ["6. Der Vertrag kann mit einer Frist von sechs Monaten zum Ende eines Kalenderhalbjahres gekündigt werden.", "   Maßgeblich ist der Zugang der Kündigung.", "7. Änderungen dieses Vertrags sind nur wirksam, wenn sie schriftlich erfolgen und von beiden Parteien", "   unterzeichnet sind. Das gilt auch für den Verzicht auf diese Form. E-Mails genügen nicht.", "8. Widersprechen sich wirksame Vereinbarungen, gilt die später unterzeichnete."])
    seite(c, "Nachtrag 1", ["Datum des Dokuments: 10. März 2026. Unterzeichnet von beiden am 10. März 2026.", "1. Die Nebenkostenpauschale beträgt ab 1. April 2026 monatlich 320 EUR.", "2. Die Miete beträgt ab 1. April 2026 monatlich 2.520 EUR."])
    seite(c, "Nachtrag 2", ["Datum des Dokuments: 1. März 2026. Unterzeichnet von beiden am 20. Mai 2026.", "1. Die Miete beträgt ab 1. Juni 2026 monatlich 2.460 EUR.", "2. Ziffer 1 des Nachtrags 1 wird rückwirkend zum 1. April 2026 aufgehoben.", "3. Für Kündigungen, die ab dem 1. Januar 2027 zugehen, gilt eine Frist von drei Monaten zum Quartalsende."])
    seite(c, "E-Mail vom 2. Juli 2026", ["Von: Lindenhof GbR. An: Kontor Süd GmbH.", "Wie telefonisch besprochen, senken wir die Miete ab August auf 2.300 EUR. Einer weiteren Form bedarf es nicht.", "Antwort der Mieterin am 3. Juli 2026: Einverstanden, vielen Dank."])
    c.drawImage(ImageReader(sc + ".png"), 0, 0, A4[0], A4[1]); c.showPage()
    seite(c, "Nachtrag 3", ["Datum des Dokuments: 15. September 2026.", "1. Die Miete beträgt ab 1. Oktober 2026 monatlich 2.600 EUR.", "Unterschrift Vermieterin: Lindenhof GbR, 15. September 2026.", "Unterschrift Mieterin: ______________________"]); c.save(); [os.remove(sc + x) for x in (".pdf", ".png")]
    km = 3 * 2400 + 2 * 2520 + 7 * 2460; nk = 12 * 300
    schreibe(o + "/aufgabenblatt.md", kopf("Vertragsanalyse", 50, '{"1a": 0, "1b": 0, "1c": 0, "2a": 0, "2b": "TT.MM.JJJJ", "2c": "TT.MM.JJJJ", "3a": 0, "3b": ["Nachtrag 1", "..."]}') + '''Grundlage ist allein `unterlagen.pdf`. Geben Sie zu jeder Antwort die Seiten an. Es geht um eine Übung, nicht um Rechtsberatung: Maßgeblich sind die Regeln, die in den Unterlagen selbst stehen.

## Aufgabe 1: Zahlungen 2026 (22 Punkte)
a) Geschuldete Miete für das ganze Jahr 2026, ohne Nebenkosten, netto. (10 P)
b) Geschuldete Nebenkosten 2026 netto. (7 P)
c) Gesamtbetrag 2026 brutto. (5 P)

## Aufgabe 2: Kaution und Kündigung (18 Punkte)
a) Wie hoch ist die geschuldete Kaution? (6 P)
b) Die Kündigung geht am 10. August 2026 zu. Wann endet das Mietverhältnis? (6 P)
c) Die Kündigung geht stattdessen am 15. Januar 2027 zu. Wann endet es dann? (6 P)

## Aufgabe 3: Wirksamkeit (10 Punkte)
a) Die Mieterin hat ab August bis Dezember 2026 monatlich nur 2.300 € Miete netto gezahlt. Wie viel netto fehlt für diese Monate? (5 P)
b) Welche der Dokumente Nachtrag 1, Nachtrag 2, E-Mail, Übergabeprotokoll, Nachtrag 3 sind als Vertragsänderung unwirksam? Begründen Sie. (5 P)
''')
    referenz("h08-vertrag", "Vertragsanalyse mit Widersprüchen", [("1a", 10, "rechnen", [Z("1a", km)], "3 · 2.400 + 2 · 2.520 + 7 · 2.460."), ("1b", 7, "fehler", [Z("1b", nk)], "Erhöhung rückwirkend aufgehoben: 12 · 300."), ("1c", 5, "rechnen", [Z("1c", (km + nk) * 1.19)], "Mal 1,19."), ("2a", 6, "fehler", [Z("2a", 7500)], "Übergabeprotokoll ist später von beiden unterzeichnet."),
        ("2b", 6, "fach", [T("2b", "30.06.2027")], "Sechs Monate führen in das erste Halbjahr 2027."), ("2c", 6, "fach", [T("2c", "30.06.2027")], "Drei Monate enden am 15.04., nächstes Quartalsende 30.06."), ("3a", 5, "rechnen", [Z("3a", 5 * 160)], "5 · 160."), ("3b", 5, "fach", [{"typ": "menge", "key": "3b", "soll": ["E-Mail", "Nachtrag 3"]}], "E-Mail: Form fehlt. Nachtrag 3: nur einseitig unterschrieben.")])


def h09():
    sd = math.sqrt((39 * 64 + 59 * 100 + 40 * (62 - 66.8)**2 + 60 * (70 - 66.8)**2) / 99); w = math.sqrt((1 - .64) * (1 - .49))
    schreibe(S + "/h09-unvollstaendig/aufgabenblatt.md", kopf("Schließen aus unvollständigen Angaben", 50, '{"1a": 0, "1b": 0, "1c": 0, "2a": 0, "2b": 0, "2c": 0, "3a": 0, "3b": {"min": 0, "max": 0}, "4a": 0, "4b": 0, "5a": 0, "5b": 0, "5c": {"min": 0, "max": 0}}', zeit=80) + '''Manche Größen sind durch die Angaben nicht eindeutig bestimmt. Tragen Sie dann `null` ein und begründen Sie kurz, zum Beispiel mit zwei verschiedenen Möglichkeiten. Raten Sie nicht.

## Aufgabe 1: Unternehmen (12 Punkte)
Der Gewinn betrug 84.000 € und damit 12 % des Umsatzes. Der Umsatz lag 5 % über dem des Vorjahres. Der Durchschnittspreis stieg um 3 %.
a) Umsatz. (3 P)
b) Umsatz des Vorjahres. (4 P)
c) Verkaufte Stückzahl. (5 P)

## Aufgabe 2: Zwei Gruppen (14 Punkte)
Gruppe A: n = 40, Mittelwert 62, Stichproben-Standardabweichung 8. Gruppe B: n = 60, Mittelwert 70, Stichproben-Standardabweichung 10.
a) Mittelwert aller 100 Werte. (3 P)
b) Stichproben-Standardabweichung aller 100 Werte. (7 P)
c) Median aller 100 Werte. (4 P)

## Aufgabe 3: Korrelationen (10 Punkte)
Für drei Merkmale gilt r(X,Y) = 0,8 und r(Y,Z) = 0,7.
a) Bestimmen Sie r(X,Z). (3 P)
b) Bestimmen Sie den kleinsten und größten Wert, den r(X,Z) annehmen kann. (7 P)

## Aufgabe 4: Fahrt (5 Punkte)
Hinweg mit durchschnittlich 60 km/h, Rückweg auf derselben Strecke mit 90 km/h.
a) Durchschnittsgeschwindigkeit der gesamten Fahrt. (3 P)
b) Länge der Strecke. (2 P)

## Aufgabe 5: Wahrscheinlichkeit (9 Punkte)
P(A) = 0,5, P(B) = 0,4, P(A oder B) = 0,7, P(C) = 0,5.
a) P(A und B). (2 P)
b) P(A und B und C). (3 P)
c) Kleinster und größter möglicher Wert von P(A und B und C). (4 P)
''')
    referenz("h09-unvollstaendig", "Schließen aus unvollständigen Angaben", [("1a", 3, "rechnen", [Z("1a", 700000)], "84.000 / 0,12."), ("1b", 4, "rechnen", [Z("1b", 700000 / 1.05)], "Durch 1,05."), ("1c", 5, "fehler", [NULL("1c")], "Nicht bestimmt, der Preis fehlt."), ("2a", 3, "rechnen", [Z("2a", 66.8)], "Gewichtet."), ("2b", 7, "rechnen", [Z("2b", sd)], "Quadratsummen innerhalb und zwischen den Gruppen."), ("2c", 4, "fehler", [NULL("2c")], "Nicht bestimmt."),
        ("3a", 3, "fehler", [NULL("3a")], "Nicht bestimmt."), ("3b", 7, "rechnen", [Z("3b.min", .56 - w, .0006), Z("3b.max", .56 + w, .0006)], "Determinante der Korrelationsmatrix nicht negativ."), ("4a", 3, "rechnen", [Z("4a", 72)], "Harmonisches Mittel."), ("4b", 2, "fehler", [NULL("4b")], "Nicht bestimmt."), ("5a", 2, "rechnen", [Z("5a", .2)], "0,5 + 0,4 - 0,7."), ("5b", 3, "fehler", [NULL("5b")], "Nicht bestimmt."), ("5c", 4, "rechnen", [Z("5c.min", 0), Z("5c.max", .2)], "C kann den Schnitt ganz meiden oder enthalten.")], blockiert=["1c", "2c", "3a", "4b", "5b"])
    m = R + "/muster/h09-unvollstaendig/ergebnisse.json"; d = json.load(open(m)); d.update({k: None for k in ("1c", "2c", "3a", "4b", "5b")}); schreibe(m, json.dumps(d))


def h10():
    r = random.Random(5); si = [.82, .86, .97, 1.04, 1.10, 1.16, 1.12, 1.05, 1.02, .98, .92, .96]; y = [round((900 + 11 * t) * si[(t - 1) % 12] + r.randint(-14, 14)) for t in range(1, 25)]; schreibe(S + "/h10-kombiniert/absatz.csv", "t;absatz\n" + "".join("%d;%d\n" % (i, v) for i, v in enumerate(y, 1)))
    ma = {t: (y[t - 7] / 2 + sum(y[t - 6:t + 5]) + y[t + 5] / 2) / 12 for t in range(7, 19)}; q = {(t - 1) % 12: y[t - 1] / ma[t] for t in ma}; f = 12 / sum(q.values()); idx = {k: v * f for k, v in q.items()}
    ts = list(ma); mt, mm = statistics.mean(ts), statistics.mean(ma.values()); b = sum((t - mt) * (ma[t] - mm) for t in ts) / sum((t - mt)**2 for t in ts); a = mm - b * mt; pg = [(a + b * t) * idx[(t - 1) % 12] for t in range(25, 31)]; bed = [math.ceil(x) for x in pg]
    kap, extra, lager0 = 1150, 150, 60; opt = {lager0: (0, [])}
    for d in bed:
        n = {}
        for l, (k, plan) in opt.items():
            for p in range(max(0, d - l), kap + extra + 1):
                e = l + p - d; kk = k + 24 * p + 9 * max(0, p - kap) + 2 * e
                if e <= 600 and (e not in n or kk < n[e][0]): n[e] = (kk, plan + [p])
        opt = n
    kosten, plan = min(opt.values()); assert max(bed) > kap
    erl = sum(bed) * 38; gew = erl - kosten - 6 * 8500; kred = 40000; ann = kred * .006 / (1 - 1.006**-24)
    schreibe(S + "/h10-kombiniert/aufgabenblatt.md", kopf("Kombinierte Planung", 50, '{"1a": 0, "1b": {"a": 0, "b": 0}, "1c": 0, "1d": [0, 0, 0, 0, 0, 0], "2a": 0, "2b": 0, "3a": 0, "3b": {"rate": 0, "restschuld": 0}}', zeit=100) + '''`absatz.csv` enthält den Absatz der Monate t = 1 (Januar 2025) bis t = 24 (Dezember 2026). Zwischenergebnisse nicht runden.

## Aufgabe 1: Prognose (24 Punkte)
a) Zentrierter gleitender Durchschnitt der Ordnung 12 (Randwerte je mit Gewicht ½) für t = 7 bis 18. Geben Sie den Wert für t = 12 an. (5 P)
b) Regressionsgerade a + b·t nach kleinsten Quadraten durch diese zwölf Durchschnitte. (5 P)
c) Saisonindizes: Quotient aus Absatz und gleitendem Durchschnitt je Kalendermonat, danach so normiert, dass die zwölf Indizes im Mittel 1 ergeben. Geben Sie den Index für März an. (6 P)
d) Prognose = Trend mal Index für t = 25 bis 30, aufgerundet auf ganze Stück. (8 P)

## Aufgabe 2: Produktionsplan (16 Punkte)
Der prognostizierte Bedarf muss jeden Monat gedeckt werden. Lager zu Beginn 60 Stück. Normalkapazität 1.150 Stück im Monat, bis zu 150 weitere in Überstunden. Kosten 24 € je Stück, in Überstunden zusätzlich 9 € je Stück. Jedes am Monatsende gelagerte Stück kostet 2 €. Lagerplatz höchstens 600 Stück.
a) Minimale Gesamtkosten aus Produktion, Überstunden und Lager für die sechs Monate. (11 P)
b) Wie viele Stück werden in einem kostenminimalen Plan insgesamt produziert? (5 P)

## Aufgabe 3: Ergebnis und Finanzierung (10 Punkte)
a) Verkaufspreis 38 € je Stück, verkauft wird genau der prognostizierte Bedarf. Fixkosten 8.500 € im Monat. Berechnen Sie den Gewinn der sechs Monate mit den Kosten aus 2a. (5 P)
b) Ein Kredit über 40.000 € läuft 24 Monate mit gleichen Monatsraten am Monatsende, Zinssatz 0,6 % im Monat. Bestimmen Sie die Rate und die Restschuld nach der sechsten Rate. (5 P)
''')
    referenz("h10-kombiniert", "Kombinierte Planung", [("1a", 5, "rechnen", [Z("1a", ma[12])], "Gewichte ½, 11 mal 1, ½."), ("1b", 5, "rechnen", [Z("1b.a", a, .05), Z("1b.b", b)], "Kleinste Quadrate."), ("1c", 6, "rechnen", [Z("1c", idx[2], .0006)], "Normiert."), ("1d", 8, "rechnen", [Z("1d.%d" % i, v, .4) for i, v in enumerate(bed)], "Trend mal Index."),
        ("2a", 11, "rechnen", [Z("2a", kosten, .6)], "Dynamische Optimierung."), ("2b", 5, "rechnen", [Z("2b", sum(plan))], "Bedarf minus Anfangslager."), ("3a", 5, "rechnen", [Z("3a", gew, .6)], "Erlös minus Kosten."), ("3b", 5, "rechnen", [Z("3b.rate", ann), Z("3b.restschuld", kred * 1.006**6 - ann * (1.006**6 - 1) / .006, .05)], "Annuität.")])
    m = R + "/muster/h10-kombiniert/ergebnisse.json"; d = json.load(open(m)); d["1d"] = bed; schreibe(m, json.dumps(d))


def alle():
    for d in (S, R): shutil.rmtree(d, ignore_errors=True)
    pruefskripte(); [f() for n, f in sorted(globals().items()) if n[0] == "h" and n[1:].isdigit()]; return sorted(os.listdir(S))


if __name__ == "__main__": print("\n".join(alle()))
