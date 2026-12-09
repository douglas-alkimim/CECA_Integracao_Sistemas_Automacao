package tq.Operacao.UseCases;
import tq.Operacao.Resposta;
import tq.Operacao.Tools.Canal;
/** Executa uma leitura do supervisório sem iniciar aquisição nem enviar comando. */
public final class Consultar {
    private final Canal canal;
    public Consultar(Canal canal) { this.canal = canal; }
    public Resposta executar(String consulta, String id, int usuario) {
        if ("estado".equals(consulta)) return canal.estado(usuario);
        if ("historico".equals(consulta)) return canal.historico();
        if ("intencao".equals(consulta)) return canal.intencao(id);
        return new Resposta(404, "{}");
    }
}
