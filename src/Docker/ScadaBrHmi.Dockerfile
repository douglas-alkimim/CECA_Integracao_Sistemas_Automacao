FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS importador
WORKDIR /app
COPY Apps/IhmScadaBR/cliente_nativo.py Apps/IhmScadaBR/instalar.py ./
COPY Apps/IhmScadaBR/Config/projeto.json ./Config/projeto.json
RUN pip install --no-cache-dir PyYAML==6.0.4
COPY Config/scadabr.yaml /Config/scadabr.yaml
ENTRYPOINT ["python","-B","/app/instalar.py"]

FROM cmdviegas/scadabr:1.2@sha256:c673b8934fdf8c481288a3b484d5a952cb658fb1f6fb5cedaa2f8c870eb86cc9 AS preparacao
COPY Apps/IhmScadaBR/main.js /tmp/tq100/uploads/main.js
COPY Apps/IhmScadaBR/Boundaries/Browser/ /tmp/tq100/uploads/Boundaries/Browser/
COPY Apps/IhmScadaBR/Composition/ /tmp/tq100/uploads/Composition/
COPY Apps/IhmScadaBR/Domains/ /tmp/tq100/uploads/Domains/
RUN set -eu; mkdir -p /tmp/tq100/WEB-INF/classes /root/db; cd /tmp/tq100; \
    jar xf /root/tomcat/webapps/ScadaBR.war WEB-INF/classes; \
    sed -i 's|^db.url=.*|db.url=/root/db/scadabrDB|' WEB-INF/classes/env.properties; \
    jar uf /root/tomcat/webapps/ScadaBR.war WEB-INF/classes/env.properties uploads

FROM cmdviegas/scadabr:1.2@sha256:c673b8934fdf8c481288a3b484d5a952cb658fb1f6fb5cedaa2f8c870eb86cc9 AS supervisor
ENV TZ=America/Sao_Paulo
ENV BACKEND_URL=http://backend:8000
COPY --from=preparacao /root/tomcat/webapps/ScadaBR.war /root/tomcat/webapps/ScadaBR.war
RUN mkdir -p /root/db
