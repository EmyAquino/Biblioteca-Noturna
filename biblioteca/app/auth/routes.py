from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..forms import LoginForm, RegistroForm
from ..models import User
from ..utils import destino_seguro

bp = Blueprint("auth", __name__)


@bp.route("/registro", methods=["GET", "POST"])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for("livros.index"))

    form = RegistroForm()
    if form.validate_on_submit():
        usuario = User(nome=form.nome.data, email=form.email.data.lower())
        usuario.set_senha(form.senha.data)
        db.session.add(usuario)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Já existe uma conta com este e-mail.", "error")
        else:
            login_user(usuario)
            flash("Conta criada. Você já está conectado.", "success")
            return redirect(url_for("livros.index"))
    elif form.is_submitted():
        flash("Confira os campos destacados.", "error")

    return render_template("auth/registro.html", form=form)


@bp.route("/entrar", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("livros.index"))

    form = LoginForm()
    if form.validate_on_submit():
        usuario = db.session.scalar(
            db.select(User).where(User.email == form.email.data.lower())
        )
        # Mesma mensagem para e-mail inexistente e senha errada (não revela quais contas existem).
        if usuario and usuario.check_senha(form.senha.data):
            login_user(usuario, remember=form.lembrar.data)
            flash(f"Bem-vindo de volta, {usuario.nome}.", "success")
            return redirect(destino_seguro(request.args.get("next")) or url_for("livros.index"))
        flash("E-mail ou senha incorretos.", "error")
    elif form.is_submitted():
        flash("Confira os campos destacados.", "error")

    return render_template("auth/login.html", form=form)


@bp.post("/sair")
@login_required
def logout():
    logout_user()
    flash("Você saiu da conta.", "info")
    return redirect(url_for("livros.index"))
