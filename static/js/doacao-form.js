/*
 * Formulário de doação: mostra só os campos que fazem sentido para a
 * categoria e a forma de entrega escolhidas, e filtra os pontos de coleta
 * pela categoria. Sem JavaScript, todos os campos aparecem e o servidor valida.
 */
(function () {
  "use strict";

  var form = document.getElementById("form-doacao");
  if (!form) return;

  var pontoSelect = form.querySelector("select[name='ponto_coleta']");

  function valorMarcado(nome) {
    var marcado = form.querySelector("input[name='" + nome + "']:checked");
    return marcado ? marcado.value : "";
  }

  function alternar(elemento, visivel) {
    elemento.hidden = !visivel;
    elemento.querySelectorAll("input, select, textarea").forEach(function (campo) {
      campo.disabled = !visivel;
    });
  }

  function filtrarPontos(categoria) {
    if (!pontoSelect) return;
    var algumVisivel = false;
    Array.prototype.forEach.call(pontoSelect.options, function (opcao) {
      if (!opcao.value) return;
      var aceita = (opcao.getAttribute("data-aceita") || "").split(" ");
      var ok = !categoria || aceita.indexOf(categoria) !== -1;
      opcao.hidden = !ok;
      opcao.disabled = !ok;
      if (ok) algumVisivel = true;
      if (!ok && opcao.selected) pontoSelect.value = "";
    });
    pontoSelect.dataset.semOpcoes = algumVisivel ? "" : "sim";
  }

  function atualizar() {
    var categoria = valorMarcado("categoria");
    var modalidade = valorMarcado("modalidade");

    form.querySelectorAll("[data-categorias]").forEach(function (el) {
      var lista = el.getAttribute("data-categorias").split(" ");
      alternar(el, !categoria || lista.indexOf(categoria) !== -1);
    });
    form.querySelectorAll("[data-modalidade]").forEach(function (el) {
      alternar(el, !modalidade || el.getAttribute("data-modalidade") === modalidade);
    });
    filtrarPontos(categoria);
  }

  form.addEventListener("change", function (evento) {
    var nome = evento.target.name;
    if (nome === "categoria" || nome === "modalidade") atualizar();
  });

  atualizar();
})();
