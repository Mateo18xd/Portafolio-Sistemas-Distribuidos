
public class Proceso {
    private final int id;     
    private boolean activo;   

    public Proceso(int id) {
        this.id = id;
        this.activo = true;    
    }

    public int getId() {
        return id;
    }

    public boolean isActivo() {
        return activo;
    }

    public void setActivo(boolean activo) {
        this.activo = activo;
    }

    public boolean enviarMensaje(Proceso destino, String tipo, Red red) {
        return red.entregar(this, destino, tipo);
    }

    @Override
    public String toString() {
        return "P" + id + " [" + (activo ? "activo" : "inactivo") + "]";
    }
}
