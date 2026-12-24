```java
import java.util.*;
interface Bewertbar { long wert(); }
class ZyklusException extends IllegalStateException { ZyklusException(String m) { super(m); } }
abstract class Posten implements Bewertbar { private final String bezeichnung; Paket paket; protected Posten(String b) { if (b == null || b.isBlank()) throw new IllegalArgumentException(); bezeichnung = b; } public String getBezeichnung() { return bezeichnung; } public Paket getPaket() { return paket; } }
class Artikel extends Posten { private final long e; private final int m; public Artikel(String b, long e, int m) { super(b); if (e < 0 || m < 1) throw new IllegalArgumentException(); this.e = e; this.m = m; } public long wert() { return Math.multiplyExact(e, (long) m); } }
class Paket extends Posten { private final int r; private final List<Posten> inhalt = new ArrayList<>(); public Paket(String b, int r) { super(b); if (r < 0 || r > 100) throw new IllegalArgumentException(); this.r = r; }
 public void fuegeHinzu(Posten p) { Objects.requireNonNull(p); for (Paket q = this; q != null; q = q.getPaket()) if (q == p) throw new ZyklusException("Zyklus"); if (p.paket != null || inhalt.size() >= 3) throw new IllegalStateException(); inhalt.add(p); p.paket = this; }
 public boolean entferne(Posten p) { for (int i = 0; i < inhalt.size(); i++) if (inhalt.get(i) == p) { inhalt.remove(i); p.paket = null; return true; } return false; }
 public List<Posten> getInhalt() { return List.copyOf(inhalt); }
 public long wert() { long s = 0; for (Posten p : inhalt) s = Math.addExact(s, p.wert()); return new java.math.BigDecimal(s).multiply(java.math.BigDecimal.valueOf(100 - r)).divide(java.math.BigDecimal.valueOf(100), 0, java.math.RoundingMode.HALF_UP).longValueExact(); } }
class Planer { private final TreeMap<String, Integer> d = new TreeMap<>(); private final Map<String, Set<String>> v = new HashMap<>();
 public void aufgabe(String n, int dauer, String... vg) { if (dauer < 1 || d.containsKey(n)) throw new IllegalArgumentException(); d.put(n, dauer); v.put(n, new TreeSet<>(Arrays.asList(vg))); }
 public List<String> reihenfolge() { for (Set<String> s : v.values()) for (String x : s) if (!d.containsKey(x)) throw new NoSuchElementException(x); List<String> l = new ArrayList<>(); while (l.size() < d.size()) { String w = null; for (String n : d.keySet()) if (!l.contains(n) && l.containsAll(v.get(n))) { w = n; break; } if (w == null) throw new ZyklusException("Zyklus"); l.add(w); } return l; }
 private Map<String, Integer> fruh() { Map<String, Integer> e = new HashMap<>(); for (String n : reihenfolge()) { int s = 0; for (String x : v.get(n)) s = Math.max(s, e.get(x)); e.put(n, s + d.get(n)); } return e; }
 public int gesamtdauer() { return fruh().values().stream().max(Integer::compare).orElse(0); }
 public int puffer(String n) { Map<String, Integer> e = fruh(); if (!d.containsKey(n)) throw new NoSuchElementException(); int g = gesamtdauer(); List<String> l = reihenfolge(); Collections.reverse(l); Map<String, Integer> s = new HashMap<>(); for (String x : l) { int t = g; for (String y : l) if (v.get(y).contains(x)) t = Math.min(t, s.get(y) - d.get(y)); s.put(x, t); } return s.get(n) - e.get(n); }
 public List<String> kritisch() { reihenfolge(); List<String> l = new ArrayList<>(); for (String n : d.keySet()) if (puffer(n) == 0) l.add(n); return l; } }
```
