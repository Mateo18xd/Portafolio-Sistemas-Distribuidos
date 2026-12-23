import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

public class SistemaBully {
    private final List<Proceso> procesos = new ArrayList<>();
    private final Red red;
    private final long timeoutMs;              // espera maxima por un OK
    private Proceso coordinador;
    private final Set<Integer> yaConvocaron = new HashSet<>();

    public SistemaBully(int n, Red red, long timeoutMs) {
        this.red = red;
        this.timeoutMs = timeoutMs;
        for (int i = 1; i <= n; i++) procesos.add(new Proceso(i));
        coordinador = procesos.get(n - 1);     // el de mayor ID inicia como coordinador
    }

    public List<Proceso> getProcesos() { return procesos; }
    public Proceso getCoordinador() { return coordinador; }
    public Proceso proceso(int id) { return procesos.get(id - 1); }

         public boolean detectarFalla(Proceso detector) {
        red.anotar("P" + detector.getId() + " verifica al coordinador P" + coordinador.getId());
        if (!coordinador.isActivo()) {
            Red.dormir(timeoutMs);
            red.anotar("P" + detector.getId() + " no recibe respuesta: el coordinador P"
                    + coordinador.getId() + " fallo");
            return true;
        }
        return false;
    }

         public void eleccion(Proceso p) {
        if (!yaConvocaron.add(p.getId())) return;   // cada proceso convoca una sola vez
        red.anotar("P" + p.getId() + " inicia una eleccion");
        List<Proceso> respondieron = new ArrayList<>();
        for (Proceso q : procesos) {
            if (q.getId() > p.getId()) {
                boolean recibido = p.enviarMensaje(q, "ELECTION", red);
                if (recibido) {
                    q.enviarMensaje(p, "OK", red);
                    respondieron.add(q);
                }
            }
        }
        if (respondieron.isEmpty()) {
            Red.dormir(timeoutMs);                  // espera un OK que no llega
            anunciar(p);
        } else {
            for (Proceso q : respondieron) eleccion(q);  // los de ID mayor continuan
        }
    }

    private void anunciar(Proceso nuevo) {
        coordinador = nuevo;
        red.anotar("P" + nuevo.getId() + " no recibe OK: se proclama coordinador");
        for (Proceso q : procesos) {
            if (q != nuevo && q.isActivo()) nuevo.enviarMensaje(q, "COORDINATOR", red);
        }
    }
}
