// Pede confirmação antes de enviar formulários marcados com data-confirmar (ex.: excluir).
document.addEventListener("submit", function (evento) {
  var mensagem = evento.target.getAttribute("data-confirmar");
  if (mensagem && !window.confirm(mensagem)) {
    evento.preventDefault();
  }
});
