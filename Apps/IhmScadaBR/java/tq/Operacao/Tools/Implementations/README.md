# Leitura da plataforma

`CanaisScada.java` consulta o estado e os eventos da fonte pela API Java do ScadaBR e a foto já lida. Histórico e resultado do UUID usam os dois caminhos GET passivos do backend. Cada consulta abre e fecha sua própria conexão.
