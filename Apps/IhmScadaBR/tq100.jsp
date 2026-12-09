<%@ page contentType="application/json;charset=UTF-8" pageEncoding="UTF-8" trimDirectiveWhitespaces="true" import="com.serotonin.mango.Common,tq.Composicao,tq.Operacao.Resposta" %>
<%
response.setHeader("Cache-Control", "no-store");
if (!"GET".equals(request.getMethod())) { response.setStatus(405); return; }
if (Common.getUser(request) == null || !Common.getUser(request).isAdmin()) { response.setStatus(403); return; }
Resposta resultado = Composicao.instancia().consultar.executar(request.getParameter("consulta"), request.getParameter("id"), Common.getUser(request).getId());
response.setStatus(resultado.status);
out.print(resultado.corpo);
%>
