/** Instala a sessão de apresentação no iframe da vista nativa. */
export class Abrir {
  constructor(painel) {
    this.painel = painel;
  }
  executar() {
    this.painel.iniciar();
  }
}
