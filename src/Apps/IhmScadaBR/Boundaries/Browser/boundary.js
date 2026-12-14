import { Composition_Operation } from "../../Composition/Composition_Operation.js";

/** Abre a interface de operação neste contexto do navegador. */
export function iniciar() {
  const operacao = Composition_Operation.instancia();
  operacao.abrir.executar();
}
