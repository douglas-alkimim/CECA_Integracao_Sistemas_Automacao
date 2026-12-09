import { Abrir } from "./Operacao/UseCases/Abrir.js";
import { PainelScada } from "./Operacao/Tools/Implementations/PainelScada.js";
/** A inicialização síncrona do módulo publica uma composição por contexto do navegador. */
export class Composicao {
  static #unica;
  static instancia() {
    return new Composicao();
  }
  constructor() {
    if (Composicao.#unica) return Composicao.#unica;
    this.abrir = new Abrir(new PainelScada());
    Composicao.#unica = this;
  }
}
