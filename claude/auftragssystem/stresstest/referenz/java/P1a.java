public class P1a { static int ok, n; interface L { void r() throws Throwable; }
 static void w(boolean b) { n++; if (b) ok++; } static boolean wirft(Class<?> c, L l) { try { l.r(); return false; } catch (Throwable t) { return c.isInstance(t); } }
 static Geraet g(double p) { return new Geraet("g1", p) { public double kaution() { return 1; } }; }
 public static void main(String[] a) throws Throwable { Geraet g = g(10); Verleihbar v = g; w(v.istVerfuegbar()); v.ausleihen("Eva"); w(!v.istVerfuegbar());
  w(wirft(NichtVerfuegbarException.class, () -> v.ausleihen("Tom"))); w(RuntimeException.class.isAssignableFrom(NichtVerfuegbarException.class)); v.zurueckgeben(); w(v.istVerfuegbar());
  w(wirft(IllegalArgumentException.class, () -> g(0))); w(g.getId().equals("g1") && g.getTagespreis() == 10); w(java.lang.reflect.Modifier.isAbstract(Geraet.class.getModifiers())); System.out.println(ok + "/" + n); } }