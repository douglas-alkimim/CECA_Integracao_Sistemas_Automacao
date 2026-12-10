import { Abrir } from "../Domains/Operation/UseCases/Abrir.js";
import { PainelScada } from "../Domains/Operation/Tools/Implementations/PainelScada.js";

/** A inicialização síncrona do módulo publica uma composição por contexto do navegador. */
export class Composition_Operation {
  static #unica;
  static instancia() {
    return new Composition_Operation();
  }
  constructor() {
    if (Composition_Operation.#unica) return Composition_Operation.#unica;
    this.abrir = new Abrir(new PainelScada());
    Composition_Operation.#unica = this;
  }
}
