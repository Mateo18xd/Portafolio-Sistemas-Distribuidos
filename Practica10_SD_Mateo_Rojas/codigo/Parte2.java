public class Parte2 {
    public static void main(String[] args) {
        System.out.println("=== Parte 2: implementacion basica ===");
        Red red = new Red(50, true);
        SistemaBully sistema = new SistemaBully(5, red, 300);

        System.out.println("Lista de procesos:");
        for (Proceso p : sistema.getProcesos()) System.out.println("  " + p);
        System.out.println("Coordinador inicial: P" + sistema.getCoordinador().getId());

        System.out.println("Prueba de la funcion enviarMensaje (P1 -> P5):");
        red.reiniciarReloj();
        sistema.proceso(1).enviarMensaje(sistema.getCoordinador(), "PING", red);
    }
}
