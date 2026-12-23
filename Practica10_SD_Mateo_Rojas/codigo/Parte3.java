public class Parte3 {
    public static void main(String[] args) {
        System.out.println("=== Parte 3: simulacion de falla del coordinador ===");
        Red red = new Red(50, true);
        SistemaBully sistema = new SistemaBully(5, red, 300);
        System.out.println("Coordinador inicial: P" + sistema.getCoordinador().getId());

        sistema.proceso(5).setActivo(false);
        System.out.println("Se desactiva P5 -> " + sistema.proceso(5));
        System.out.println("Registro de mensajes:");

        red.reiniciarReloj();
        if (sistema.detectarFalla(sistema.proceso(2))) {
            sistema.eleccion(sistema.proceso(2));
        }
        System.out.println("Nuevo coordinador: P" + sistema.getCoordinador().getId());
    }
}
