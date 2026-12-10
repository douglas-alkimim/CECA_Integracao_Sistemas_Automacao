# Construção da supervisão

`Composition_Supervision.py` contém `Composition_Supervision()`. A composition cria o cliente `pymodbus`, o repositório `sqlite3`, a coordenação compartilhada e os três casos públicos. A instância só é publicada depois da montagem completa, sob trava por processo.
