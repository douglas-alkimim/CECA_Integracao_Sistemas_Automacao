# Construção da supervisão

`supervisao.py` contém `ComposicaoSupervisao()`. A composition cria o cliente Modbus, o repositório SQLAlchemy, a coordenação compartilhada e os três casos públicos. A instância só é publicada depois da montagem completa, sob trava por processo.
