package tq.Operacao.Tools.Implementations;
import com.serotonin.mango.Common;
import com.serotonin.mango.db.dao.DataPointDao;
import com.serotonin.mango.db.dao.DataSourceDao;
import com.serotonin.mango.rt.dataImage.DataPointRT;
import com.serotonin.mango.rt.dataImage.PointValueTime;
import com.serotonin.mango.rt.event.EventInstance;
import com.serotonin.mango.rt.event.type.DataSourceEventType;
import com.serotonin.mango.vo.DataPointVO;
import com.serotonin.mango.vo.dataSource.http.HttpRetrieverDataSourceVO;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.UUID;
import tq.Operacao.Resposta;
import tq.Operacao.Tools.Canal;

/** Combina metadados nativos do Retriever com as consultas passivas permitidas pelo contrato REST. */
public final class CanaisScada implements Canal {
    private final String backend;
    public CanaisScada(String backend) { this.backend = backend == null ? "http://backend:8000" : backend.replaceAll("/+$", ""); }

    public Resposta estado(int usuario) {
        try {
            HttpRetrieverDataSourceVO fonte = (HttpRetrieverDataSourceVO)new DataSourceDao().getDataSource("DS_PLANTA_HTTP");
            if (fonte == null) return new Resposta(503, "{}");
            String estado = fonte.isEnabled() ? "ativa" : "pausada";
            for (EventInstance evento : Common.ctx.getEventManager().getActiveEventsByUser(usuario)) {
                if (fonte.isEnabled() && evento.isActive() && evento.getEventType() instanceof DataSourceEventType
                    && evento.getEventType().getReferenceId1() == fonte.getId()) estado = "falha";
            }
            DataPointVO ponto = new DataPointDao().getDataPoint("DP_FOTO_TQ100");
            DataPointRT ativo = ponto == null ? null : Common.ctx.getRuntimeManager().getDataPoint(ponto.getId());
            PointValueTime valor = ativo == null ? null : ativo.getPointValue();
            String foto = valor == null ? "null" : valor.getStringValue();
            long periodo = Common.getMillis(fonte.getUpdatePeriodType(), fonte.getUpdatePeriods());
            return new Resposta(200, "{\"fonte\":\"" + estado + "\",\"periodo_ms\":" + periodo + ",\"foto\":" + foto + "}");
        } catch (RuntimeException erro) { return new Resposta(503, "{}"); }
    }

    public Resposta historico() { return get("/planta/medicoes/historico?quantidade=120"); }

    public Resposta intencao(String id) {
        try {
            if (id == null || !UUID.fromString(id).toString().equalsIgnoreCase(id)) return new Resposta(422, "{}");
            return get("/planta/comandos/intencoes/" + id);
        } catch (IllegalArgumentException erro) { return new Resposta(422, "{}"); }
    }

    private Resposta get(String caminho) {
        HttpURLConnection conexao = null;
        try {
            conexao = (HttpURLConnection)new URL(backend + caminho).openConnection();
            conexao.setInstanceFollowRedirects(false);
            conexao.setConnectTimeout(2000);
            conexao.setReadTimeout(3000);
            conexao.setUseCaches(false);
            int status = conexao.getResponseCode();
            if (status == 204 || status >= 400) return new Resposta(status, "{}");
            try (InputStream entrada = conexao.getInputStream(); ByteArrayOutputStream saida = new ByteArrayOutputStream()) {
                byte[] dados = new byte[8192];
                int quantidade;
                while ((quantidade = entrada.read(dados)) != -1) {
                    if (saida.size() + quantidade > 1024 * 1024) return new Resposta(502, "{}");
                    saida.write(dados, 0, quantidade);
                }
                return new Resposta(status, new String(saida.toByteArray(), StandardCharsets.UTF_8));
            }
        } catch (IOException erro) { return new Resposta(503, "{}"); }
        finally { if (conexao != null) conexao.disconnect(); }
    }
}
