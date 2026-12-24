public class Statistik {

    static double durchschnitt(int[] werte) {
        long summe = 0;
        for (int i = 0; i < werte.length; i++) {
            summe = summe + werte[i];
        }
        return (double) summe / werte.length;
    }

    static int maximum(int[] werte) {
        int max = 0;
        for (int i = 0; i < werte.length; i++) {
            if (werte[i] > max) {
                max = werte[i];
            }
        }
        return max;
    }
}
