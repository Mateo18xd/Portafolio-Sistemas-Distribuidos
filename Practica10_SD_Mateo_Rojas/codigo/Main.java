import java.util.ArrayList;
import java.util.List;
public class Main {
    public static void main(String[] args) {
        System.out.println("=== Practica Bully - Parte 1: sistema distribuido simulado ===");
        System.out.println("Java " + System.getProperty("java.version"));

        List<Proceso> procesos = new ArrayList<>();
        for (int i = 1; i <= 5; i++) {
            procesos.add(new Proceso(i));
        }

        System.out.println("Procesos creados: " + procesos.size());
        for (Proceso p : procesos) {
            System.out.println("  " + p);
        }
    }
}
