import java.util.ArrayList;
import java.util.List;

public class Red {
    private final long retardoMs;              // latencia simulada por mensaje
    private final boolean imprimir;            // mostrar cada mensaje en consola
    private final List<String> registro = new ArrayList<>();
    private int election = 0, ok = 0, coordinator = 0;
    private long inicio = System.nanoTime();

    public Red(long retardoMs, boolean imprimir) {
        this.retardoMs = retardoMs;
        this.imprimir = imprimir;
    }

    public void reiniciarReloj() {
        inicio = System.nanoTime();
    }

    public long msTranscurridos() {
        return (System.nanoTime() - inicio) / 1_000_000;
    }

    public boolean entregar(Proceso origen, Proceso destino, String tipo) {
        dormir(retardoMs);
        switch (tipo) {
            case "ELECTION" -> election++;
            case "OK" -> ok++;
            case "COORDINATOR" -> coordinator++;
        }
        boolean recibido = destino.isActivo();
        String linea = String.format("[%4d ms] P%d -> P%d : %-11s %s",
                msTranscurridos(), origen.getId(), destino.getId(), tipo,
                recibido ? "" : "(sin respuesta: P" + destino.getId() + " inactivo)");
        registro.add(linea);
        if (imprimir) System.out.println(linea);
        return recibido;
    }

    public void anotar(String texto) {
        String linea = String.format("[%4d ms] %s", msTranscurridos(), texto);
        registro.add(linea);
        if (imprimir) System.out.println(linea);
    }

    public static void dormir(long ms) {
        try { Thread.sleep(ms); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
    }

    public List<String> getRegistro() { return registro; }
    public int getElection() { return election; }
    public int getOk() { return ok; }
    public int getCoordinator() { return coordinator; }
    public int getTotal() { return election + ok + coordinator; }
}
