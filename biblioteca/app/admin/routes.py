from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user

from ..extensions import db
from ..models import User
from ..utils import admin_required

bp = Blueprint("admin", __name__)


@bp.route("/usuarios")
@admin_required
def usuarios():
    lista = db.session.scalars(db.select(User).order_by(User.nome)).all()
    return render_template("admin/usuarios.html", usuarios=lista)


@bp.post("/usuarios/<int:user_id>/papel")
@admin_required
def alterar_papel(user_id):
    usuario = db.get_or_404(User, user_id)
    if usuario.id == current_user.id:
        flash("Você não pode alterar o seu próprio papel.", "error")
    else:
        usuario.papel = "leitor" if usuario.is_admin else "admin"
        db.session.commit()
        flash(f"{usuario.nome} agora é {usuario.papel}.", "success")
    return redirect(url_for("admin.usuarios"))


@bp.post("/usuarios/<int:user_id>/excluir")
@admin_required
def excluir_usuario(user_id):
    usuario = db.get_or_404(User, user_id)
    if usuario.id == current_user.id:
        flash("Você não pode excluir a própria conta por aqui.", "error")
    else:
        nome = usuario.nome
        db.session.delete(usuario)
        db.session.commit()
        flash(f"Conta de {nome} excluída, com os livros e comentários dela.", "info")
    return redirect(url_for("admin.usuarios"))
