from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..forms import ComentarioForm
from ..models import Comentario

bp = Blueprint("comentarios", __name__)


@bp.route("/<int:comentario_id>/editar", methods=["GET", "POST"])
@login_required
def editar(comentario_id):
    comentario = db.get_or_404(Comentario, comentario_id)
    if not comentario.pode_editar(current_user):  # só quem escreveu pode editar
        abort(403)

    form = ComentarioForm(obj=comentario)
    if form.validate_on_submit():
        comentario.texto = form.texto.data
        comentario.nota = form.nota.data
        db.session.commit()
        flash("Comentário atualizado.", "success")
        return redirect(url_for("livros.detalhe", livro_id=comentario.livro_id) + "#comentarios")
    elif form.is_submitted():
        flash("Confira os campos destacados.", "error")

    return render_template("comentarios/editar.html", form=form, comentario=comentario)


@bp.post("/<int:comentario_id>/excluir")
@login_required
def excluir(comentario_id):
    comentario = db.get_or_404(Comentario, comentario_id)
    if not comentario.pode_excluir(current_user):  # autor ou administrador
        abort(403)
    livro_id = comentario.livro_id
    db.session.delete(comentario)
    db.session.commit()
    flash("Comentário excluído.", "info")
    return redirect(url_for("livros.detalhe", livro_id=livro_id) + "#comentarios")
