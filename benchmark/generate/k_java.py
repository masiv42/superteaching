from basis import *
import html, os, re, subprocess, tempfile
HIER = os.path.dirname(os.path.abspath(__file__))
P3 = '''class A {
    static StringBuilder s = new StringBuilder();
    int x = init("A");
    A() { zeig(); }
    int init(String t) { s.append(t); return 1; }
    void zeig() { s.append("a").append(x); }
    void f(Object o) { s.append("O"); }
    void f(String t) { s.append("S"); }
    static void g() { s.append("g"); }
}
class B extends A {
    int x = init("B") + 1;
    B() { super(); zeig(); }
    @Override void zeig() { s.append("b").append(x); }
    void f(Integer i) { s.append("I"); }
    @Override void f(Object o) { s.append("P"); }
    static void g() { s.append("h"); }
}
public class Start {
    static int zaehle(int n) {
        try { if (n > 2) throw new IllegalStateException(); return n; }
        catch (IllegalStateException e) { n = 10; return n; }
        finally { n++; A.s.append(n); }
    }
    public static void main(String[] args) {
        A a = new B();
        System.out.println(A.s); A.s.setLength(0);
        a.f(5); ((B) a).f(5); a.f("x"); a.f(null); a.f((Object) "y");
        System.out.println(A.s); A.s.setLength(0);
        System.out.println(a.x + ((B) a).x + "" + a.x + ((B) a).x);
        int r = zaehle(2) + zaehle(3);
        System.out.println(r + ":" + A.s); A.s.setLength(0);
        a.g(); B.g();
        char c = 'b'; c += 1; int k = c++ - 'a';
        System.out.println(A.s + " " + c + k + (char) (c + 1) + 7 / 2 * 2.0);
    }
}'''
P4 = '''class Punkt {
    int x, y;
    Punkt(int x, int y) { this.x = x; this.y = y; }
    @Override public boolean equals(Object o) {
        return o instanceof Punkt p && p.x == x && p.y == y;
    }
    @Override public int hashCode() { return 31 * x + y; }
}
public class Menge {
    public static void main(String[] args) {
        java.util.Set<Punkt> m = new java.util.HashSet<>();
        Punkt p = new Punkt(1, 2);
        m.add(p); m.add(new Punkt(1, 2));
        System.out.println(m.size());
        p.x = 5;
        System.out.println(m.contains(p) + " " + m.contains(new Punkt(1, 2)));
        m.add(p);
        System.out.println(m.size() + " " + m.remove(p) + " " + m.size());
    }
}'''
def lauf(code, haupt):
    t = tempfile.mkdtemp(); open(t + "/%s.java" % haupt, "w").write(code); subprocess.run(["javac", haupt + ".java"], cwd=t, check=True); return subprocess.run(["java", haupt], cwd=t, check=True, capture_output=True, text=True).stdout.strip().split("\n")
def bau():
    a3, a4 = lauf(P3, "Start"), lauf(P4, "Menge"); print(a3, a4); d = HIER + "/../reference/java"; os.makedirs(d, exist_ok=True)
    k = '''import java.util.*; public class %s { static int ok, n; static String f = ""; interface L { void r() throws Throwable; } static void w(boolean b) { n++; if (b) ok++; else f += " " + n; }
 static boolean wirft(Class<?> c, L l) { try { l.r(); return false; } catch (Throwable t) { return c.isInstance(t); } } static Artikel a(String s, long p, int m) { return new Artikel(s, p, m); } static Paket q(int r) { return new Paket("P", r); }
 static void t(L l) { try { l.r(); } catch (Throwable e) { n++; f += " " + n + e; } } static final Class<?> IA = IllegalArgumentException.class, IS = IllegalStateException.class, NP = NullPointerException.class;
 public static void main(String[] x) { %s System.out.println(ok + "/" + n + " Fehler bei:" + f); } }'''
    tests = {"P1a": ["w(a(\"S\", 250, 4).wert() == 1000 && a(\"S\", 0, 1).wert() == 0);", "w(wirft(IA, () -> a(null, 1, 1)) && wirft(IA, () -> a(\"  \", 1, 1)) && wirft(IA, () -> a(\"\", 1, 1)));", "w(wirft(IA, () -> a(\"S\", -1, 1)) && wirft(IA, () -> a(\"S\", 1, 0)));", "w(wirft(ArithmeticException.class, () -> a(\"S\", Long.MAX_VALUE, 2).wert()));", "Bewertbar b = a(\"S\", 3000000000L, 2); w(b.wert() == 6000000000L); w(((Posten) b).getBezeichnung().equals(\"S\") && ((Posten) b).getPaket() == null); w(java.lang.reflect.Modifier.isAbstract(Posten.class.getModifiers()) && Bewertbar.class.isInterface() && Posten.class.isAssignableFrom(Paket.class));"],
      "P1b": ["Paket p = q(0); for (int i = 0; i < 3; i++) p.fuegeHinzu(a(\"\" + i, 1, 1)); w(p.getInhalt().size() == 3); Artikel z = a(\"z\", 1, 1); w(wirft(IS, () -> p.fuegeHinzu(z))); w(p.getInhalt().size() == 3 && z.getPaket() == null); w(p.getInhalt().get(2).getBezeichnung().equals(\"2\"));", "Paket p = q(0), r = q(0); Artikel z = a(\"z\", 1, 1); p.fuegeHinzu(z); w(z.getPaket() == p); w(wirft(IS, () -> r.fuegeHinzu(z)) && r.getInhalt().isEmpty() && z.getPaket() == p); w(wirft(IS, () -> p.fuegeHinzu(z)) && p.getInhalt().size() == 1); w(p.entferne(z) && z.getPaket() == null && !p.entferne(z)); r.fuegeHinzu(z); w(z.getPaket() == r);",
        "Paket p = q(0); Artikel u = a(\"z\", 1, 1), v = a(\"z\", 1, 1); p.fuegeHinzu(u); w(!p.entferne(v) && p.getInhalt().size() == 1);", "Paket p = q(0); w(wirft(NP, () -> p.fuegeHinzu(null))); w(wirft(UnsupportedOperationException.class, () -> p.getInhalt().add(a(\"q\", 1, 1))));", "w(wirft(IA, () -> q(-1)) && wirft(IA, () -> q(101)) && wirft(IA, () -> new Paket(\" \", 5))); w(q(0).wert() == 0 && q(100).wert() == 0);"],
      "P1c": ["Paket p = q(0); w(wirft(ZyklusException.class, () -> p.fuegeHinzu(p)) && p.getInhalt().isEmpty() && p.getPaket() == null);", "Paket p = q(0), r = q(0), s = q(0); p.fuegeHinzu(r); r.fuegeHinzu(s); w(wirft(ZyklusException.class, () -> s.fuegeHinzu(p)) && s.getInhalt().isEmpty()); w(wirft(ZyklusException.class, () -> s.fuegeHinzu(r))); r.entferne(s); s.fuegeHinzu(p); w(s.getInhalt().size() == 1);", "Paket p = q(0), r = q(0); p.fuegeHinzu(r); for (int i = 0; i < 3; i++) r.fuegeHinzu(a(\"\" + i, 1, 1)); w(wirft(ZyklusException.class, () -> r.fuegeHinzu(p))); w(new ZyklusException(\"m\").getMessage().equals(\"m\") && new ZyklusException(\"m\") instanceof IllegalStateException);",
        "Paket p = q(50); p.fuegeHinzu(a(\"x\", 1, 1)); w(p.wert() == 1); Paket r = q(50); r.fuegeHinzu(p); w(r.wert() == 1); Paket s = q(33); s.fuegeHinzu(a(\"x\", 101, 1)); w(s.wert() == 68);", "Paket p = q(10); p.fuegeHinzu(a(\"x\", 995, 1)); p.fuegeHinzu(a(\"y\", 10, 3)); w(p.wert() == 923); Paket b = q(1); b.fuegeHinzu(a(\"g\", 1000000000000000000L, 1)); w(b.wert() == 990000000000000000L);"],
      "P2a": ["Planer p = new Planer(); w(p.reihenfolge().isEmpty()); p.aufgabe(\"D\", 1, \"C\", \"A\"); p.aufgabe(\"C\", 1); p.aufgabe(\"A\", 1); p.aufgabe(\"B\", 1, \"D\"); w(p.reihenfolge().equals(List.of(\"A\", \"C\", \"D\", \"B\"))); w(p.reihenfolge().equals(List.of(\"A\", \"C\", \"D\", \"B\")));", "Planer p = new Planer(); p.aufgabe(\"Z\", 1); p.aufgabe(\"A\", 1, \"Z\"); p.aufgabe(\"M\", 1); w(p.reihenfolge().equals(List.of(\"M\", \"Z\", \"A\")));", "Planer p = new Planer(); p.aufgabe(\"A\", 1, \"B\", \"B\"); p.aufgabe(\"B\", 1); w(p.reihenfolge().equals(List.of(\"B\", \"A\")));", "Planer p = new Planer(); p.aufgabe(\"A\", 1, \"X\"); w(wirft(NoSuchElementException.class, p::reihenfolge)); w(wirft(IA, () -> p.aufgabe(\"A\", 1)) && wirft(IA, () -> p.aufgabe(\"N\", 0))); p.aufgabe(\"X\", 1); w(p.reihenfolge().equals(List.of(\"X\", \"A\")));", "Planer p = new Planer(); p.aufgabe(\"A\", 1, \"B\"); p.aufgabe(\"B\", 1, \"A\"); p.aufgabe(\"C\", 1); w(wirft(ZyklusException.class, p::reihenfolge)); Planer r = new Planer(); r.aufgabe(\"S\", 1, \"S\"); w(wirft(ZyklusException.class, r::reihenfolge));"],
      "P2b": ["Planer p = new Planer(); w(p.gesamtdauer() == 0 && p.kritisch().isEmpty()); p.aufgabe(\"A\", 3); p.aufgabe(\"B\", 5, \"A\"); p.aufgabe(\"C\", 2, \"A\"); p.aufgabe(\"D\", 4, \"B\", \"C\"); p.aufgabe(\"E\", 9); w(p.gesamtdauer() == 12); w(p.kritisch().equals(List.of(\"A\", \"B\", \"D\"))); w(p.puffer(\"C\") == 3 && p.puffer(\"E\") == 3 && p.puffer(\"A\") == 0);", "Planer p = new Planer(); p.aufgabe(\"Y\", 4); p.aufgabe(\"X\", 4); p.aufgabe(\"W\", 1); w(p.kritisch().equals(List.of(\"X\", \"Y\")) && p.gesamtdauer() == 4 && p.puffer(\"W\") == 3); w(wirft(NoSuchElementException.class, () -> p.puffer(\"Q\")));", "Planer p = new Planer(); p.aufgabe(\"A\", 1, \"B\"); p.aufgabe(\"B\", 1, \"A\"); w(wirft(ZyklusException.class, p::gesamtdauer) && wirft(ZyklusException.class, p::kritisch));"]}
    for n, v in tests.items(): open("%s/%s.java" % (d, n), "w").write(k % (n, " ".join("t(() -> { %s });" % s for s in v)))
    uml = svg(640, 348, linie((250, 140), (250, 62), ende="erbt", strich="j") + linie((130, 235), (130, 205), (225, 205), (225, 199), ende="erbt") + linie((420, 235), (420, 205), (275, 205), (275, 199), ende="erbt") + linie((560, 235), (560, 170), (345, 170)) + "<path d='M560 235l-6 -9l6 -9l6 9z' fill=#111 stroke=#111 />" + txt(568, 216, "0..1") + txt(350, 164, "0..4") + txt(392, 164, "inhalt {ordered}") + kasten(180, 8, 140, "Bewertbar", ["+ wert(): long"], stereo="interface") + kasten(155, 110, 190, "Posten {abstract}", ["− bezeichnung: String"], ["# Posten(bezeichnung: String)", "+ getBezeichnung(): String", "+ getPaket(): Paket"], kursiv=True) + kasten(10, 235, 250, "Artikel", ["− einzelpreis: long {in Cent}", "− menge: int"], ["+ Artikel(bezeichnung: String, einzelpreis: long, menge: int)"]).replace("font-size=9.6>+ Artikel", "font-size=8.4>+ Artikel") + kasten(330, 235, 290, "Paket", ["− rabattProzent: int"], ["+ Paket(bezeichnung: String, rabattProzent: int)", "+ fuegeHinzu(p: Posten): void", "+ entferne(p: Posten): boolean", "+ getInhalt(): List&lt;Posten&gt;"]) + kasten(440, 8, 190, "ZyklusException", ["+ ZyklusException(meldung: String)"], stereo="exception") + txt(535, 78, "erbt von IllegalStateException", 9.5, "middle", "font-style=italic"))
    c = lambda s: "<pre>%s</pre>" % html.escape(s)
    S = ["<h2>Aufgabe 1: Vom Klassendiagramm zum Programm <span class=p>26 Punkte</span></h2><p>Setzen Sie das Klassendiagramm in Java um, einschließlich der Multiplizitäten. Alle Klassen liegen im Standardpaket. Wird eine Regel verletzt, bleibt der Zustand aller beteiligten Objekte unverändert.</p>" + uml +
         "<p>a) <code>Bewertbar</code>, <code>Posten</code>, <code>Artikel</code>: Eine Bezeichnung, die <code>null</code> oder leer ist oder nur aus Leerraum besteht, ein negativer Preis oder eine Menge unter 1 führen zur <code>IllegalArgumentException</code>. <code>wert()</code> ist Preis mal Menge. Passt das Ergebnis nicht in <code>long</code>, folgt eine <code>ArithmeticException</code>. <code>getPaket()</code> liefert das Paket, in dem der Posten direkt liegt, sonst <code>null</code>. <span class=p>(7 P)</span></p><p>b) <code>Paket</code>: Rabatt außerhalb 0 bis 100 führt zur <code>IllegalArgumentException</code>. Verletzt <code>fuegeHinzu</code> eine Multiplizität des Diagramms, folgt eine <code>IllegalStateException</code>, bei <code>null</code> eine <code>NullPointerException</code>. <code>entferne</code> entfernt genau dieses Objekt und meldet, ob es enthalten war. <code>getInhalt</code> liefert eine unveränderliche Liste. <span class=p>(10 P)</span></p>",
         "<p>c) Ein Paket darf sich weder direkt noch über andere Pakete selbst enthalten. Der Versuch führt zur <code>ZyklusException</code>. Sie hat Vorrang, wenn zugleich eine andere Regel verletzt ist. <code>wert()</code> eines Pakets ist die Summe der Werte seines Inhalts abzüglich des Rabatts, auf ganze Cent kaufmännisch gerundet. Verschachtelte Pakete runden jeweils für sich. Zwischenergebnisse dürfen auch bei Summen bis 10<sup>18</sup> Cent nicht falsch werden. <span class=p>(9 P)</span></p>"
         "<h2>Aufgabe 2: Aufgabenplaner <span class=p>18 Punkte</span></h2><p>Die Klasse <code>Planer</code> (parameterloser Konstruktor) verwaltet Aufgaben mit Vorgängern.</p><p>a) <code>void aufgabe(String name, int dauer, String... vorgaenger)</code> legt eine Aufgabe an. Vorgänger dürfen später angelegt und mehrfach genannt werden. Ein schon vergebener Name oder eine Dauer unter 1 führt zur <code>IllegalArgumentException</code>. <code>List&lt;String&gt; reihenfolge()</code> liefert eine Reihenfolge, in der jede Aufgabe nach allen Vorgängern steht. Sind mehrere Aufgaben ausführbar, kommt immer die nach <code>String.compareTo</code> kleinste zuerst. Fehlt ein Vorgänger noch, folgt eine <code>java.util.NoSuchElementException</code>, bei zyklischer Abhängigkeit die <code>ZyklusException</code> aus Aufgabe 1. <span class=p>(10 P)</span></p>"
         "<p>b) <code>int gesamtdauer()</code> liefert die kürzeste Gesamtdauer, wenn beliebig viele Aufgaben parallel laufen. <code>int puffer(String name)</code> liefert, um wie viel sich eine Aufgabe verzögern darf, ohne die Gesamtdauer zu verlängern (unbekannter Name: <code>NoSuchElementException</code>). <code>List&lt;String&gt; kritisch()</code> liefert alle Aufgaben ohne Puffer, alphabetisch. Die Fehlerfälle aus a) gelten auch hier. <span class=p>(8 P)</span></p><h2>Aufgabe 3: Programme lesen <span class=p>16 Punkte</span></h2><p>a) Was gibt das Programm auf der nächsten Seite aus? Geben Sie alle fünf Zeilen exakt an und begründen Sie die zweite Zeile. <span class=p>(8 P)</span></p><p>b) Was gibt das folgende Programm aus (drei Zeilen)? Erklären Sie die Ursache und nennen Sie eine Korrektur. <span class=p>(8 P)</span></p>" + c(P4), "<p><b>Programm zu Aufgabe 3 a)</b></p>" + c(P3) + hand("Diagramm Seite 1 falsch: ein Paket enthält höchstens 3 Posten (0..3)")]
    X1 = lambda f, s: {"typ": "text", "frage": f, "soll": [s]}
    Q = [P("1a", 7, J("P1a")), P("1b", 10, J("P1b")), P("1c", 9, J("P1c")), P("2a", 10, J("P2a")), P("2b", 8, J("P2b")), P("3a", 8, *[X1("Zeile %d der Ausgabe, zeichengenau" % i, s) for i, s in enumerate(a3, 1)], K("Begründet die zweite Zeile: Überladung wird zur Übersetzungszeit nach dem statischen Typ gewählt, Überschreibung zur Laufzeit nach dem dynamischen Typ")),
         P("3b", 8, *[X1("Zeile %d der Ausgabe des zweiten Programms, zeichengenau" % i, s) for i, s in enumerate(a4, 1)], K("Erklärt, dass die Änderung von x den Hashwert ändert, während das Objekt im alten Behälter (Bucket) liegt"), K("Nennt eine wirksame Korrektur: Felder final/unveränderlich, oder vor der Änderung entfernen und danach neu einfügen"))]
    return dict(titel="Programmierung und Objektorientierung (Java)", datum="05.02.2025", seiten=S, teile=Q, form="scan")
