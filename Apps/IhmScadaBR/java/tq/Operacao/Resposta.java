package tq.Operacao;
/** DTO de consulta passiva, com status HTTP e documento JSON recebido. */
public final class Resposta {
    public final int status;
    public final String corpo;
    public Resposta(int status, String corpo) { this.status = status; this.corpo = corpo; }
}
