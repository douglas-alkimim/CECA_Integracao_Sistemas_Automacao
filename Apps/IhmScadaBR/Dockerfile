FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS importador
WORKDIR /app
COPY cliente_nativo.py instalar.py projeto.json ./
ENTRYPOINT ["python","-B","/app/instalar.py"]

FROM cmdviegas/scadabr:1.2@sha256:c673b8934fdf8c481288a3b484d5a952cb658fb1f6fb5cedaa2f8c870eb86cc9 AS compilacao
COPY recursos/ /tmp/tq100/uploads/
COPY java/ /tmp/tq100-src/
COPY tq100.jsp /tmp/tq100/tq100.jsp
RUN set -eu; mkdir -p /tmp/tq100/WEB-INF/classes /root/db; cd /tmp/tq100; \
    jar xf /root/tomcat/webapps/ScadaBR.war WEB-INF/classes WEB-INF/lib; \
    find /tmp/tq100-src -name '*.java' > /tmp/tq100-fontes; \
    javac -encoding UTF-8 -cp 'WEB-INF/classes:WEB-INF/lib/*:/root/tomcat/lib/*' -d WEB-INF/classes @/tmp/tq100-fontes; \
    sed -i 's|^db.url=.*|db.url=/root/db/scadabrDB|' WEB-INF/classes/env.properties; \
    jar uf /root/tomcat/webapps/ScadaBR.war WEB-INF/classes/env.properties WEB-INF/classes/tq uploads tq100.jsp

FROM cmdviegas/scadabr:1.2@sha256:c673b8934fdf8c481288a3b484d5a952cb658fb1f6fb5cedaa2f8c870eb86cc9 AS supervisor
ENV TZ=America/Sao_Paulo
ENV BACKEND_URL=http://backend:8000
COPY --from=compilacao /root/tomcat/webapps/ScadaBR.war /root/tomcat/webapps/ScadaBR.war
RUN mkdir -p /root/db
