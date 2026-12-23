public abstract class Geraet implements Verleihbar { private final String id; private final double tagespreis; private String kunde;
 public Geraet(String id, double p) { if (p <= 0) throw new IllegalArgumentException("Preis"); this.id = id; tagespreis = p; }
 public String getId() { return id; } public double getTagespreis() { return tagespreis; } public abstract double kaution();
 public boolean istVerfuegbar() { return kunde == null; } public void ausleihen(String k) { if (kunde != null) throw new NichtVerfuegbarException(id); kunde = k; } public void zurueckgeben() { kunde = null; } }