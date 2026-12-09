package tq;
import tq.Operacao.UseCases.Consultar;
import tq.Operacao.Tools.Implementations.CanaisScada;
/** Grafo único por classloader. A construção é repetível após falha de configuração. */
public final class Composicao {
    private static Composicao unica;
    public final Consultar consultar;
    private Composicao() { consultar = new Consultar(new CanaisScada(System.getenv("BACKEND_URL"))); }
    public static synchronized Composicao instancia() {
        // Uma falha de construção deixa a referência nula para a próxima chamada.
        if (unica == null) unica = new Composicao();
        return unica;
    }
}
