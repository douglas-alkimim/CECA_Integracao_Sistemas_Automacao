package tq.Operacao.Tools;
import tq.Operacao.Resposta;
/** Leituras autorizadas do estado local, histórico REST e intenção específica. */
public interface Canal {
    Resposta estado(int usuario);
    Resposta historico();
    Resposta intencao(String id);
}
