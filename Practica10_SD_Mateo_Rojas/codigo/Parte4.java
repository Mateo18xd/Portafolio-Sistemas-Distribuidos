public class Parte4 {
    static final long RETARDO_MS = 20;   
    static final long TIMEOUT_MS = 300;

    public static void main(String[] args) {
        System.out.println("=== Parte 4: analisis de resultados ===");
        System.out.println("Escenario: falla el coordinador (proceso de mayor ID) y P2 la detecta");
        System.out.printf("Retardo por mensaje: %d ms | Timeout: %d ms%n%n", RETARDO_MS, TIMEOUT_MS);
        System.out.println("   N | ELECTION |  OK | COORDINATOR | Total | Nuevo coord. | Convergencia");
        System.out.println("-----+----------+-----+-------------+-------+--------------+-------------");
        for (int n : new int[]{5, 10, 15, 20}) {
            Red red = new Red(RETARDO_MS, false);
            SistemaBully s = new SistemaBully(n, red, TIMEOUT_MS);
            s.proceso(n).setActivo(false);
            red.reiniciarReloj();
            if (s.detectarFalla(s.proceso(2))) s.eleccion(s.proceso(2));
            long t = red.msTranscurridos();
            System.out.printf("%4d | %8d | %3d | %11d | %5d | %12s | %8d ms%n",
                    n, red.getElection(), red.getOk(), red.getCoordinator(), red.getTotal(),
                    "P" + s.getCoordinador().getId(), t);
        }
    }
}
