from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..forms import ComentarioForm, LivroForm
from ..models import GENEROS, Comentario, Livro
from ..utils import escapar_like

bp = Blueprint("livros", __name__)


@bp.route("/")
def index():
    q = request.args.get("q", "").strip()[:100]
    genero = request.args.get("genero", "")
    pagina = request.args.get("pagina", 1, type=int)

    consulta = db.select(Livro).order_by(Livro.criado_em.desc(), Livro.id.desc())
    if q:
        termo = f"%{escapar_like(q)}%"
        consulta = consulta.where(
            db.or_(
                Livro.titulo.ilike(termo, escape="\\"),
                Livro.autor.ilike(termo, escape="\\"),
            )
        )
    if genero in GENEROS:
        consulta = consulta.where(Livro.genero == genero)
    else:
        genero = ""

    paginacao = db.paginate(
        consulta,
        page=pagina,
        per_page=current_app.config["LIVROS_POR_PAGINA"],
        error_out=False,
    )
    return render_template("livros/index.html", paginacao=paginacao, q=q, genero=genero, generos=GENEROS)


@bp.route("/livros/<int:livro_id>", methods=["GET", "POST"])
def detalhe(livro_id):
    livro = db.get_or_404(Livro, livro_id)
    form = ComentarioForm()

    if request.method == "POST":
        if not current_user.is_authenticated:
            return current_app.login_manager.unauthorized()
        if form.validate_on_submit():
            db.session.add(
                Comentario(
                    texto=form.texto.data,
                    nota=form.nota.data,
                    livro_id=livro.id,
                    usuario_id=current_user.id,
                )
            )
            db.session.commit()
            flash("Comentário publicado.", "success")
            return redirect(url_for("livros.detalhe", livro_id=livro.id) + "#comentarios")
        flash("Não foi possível publicar. Confira os campos destacados.", "error")

    return render_template("livros/detalhe.html", livro=livro, form=form)


@bp.route("/livros/novo", methods=["GET", "POST"])
@login_required
def novo():
    form = LivroForm()
    if form.validate_on_submit():
        livro = Livro(
            titulo=form.titulo.data,
            autor=form.autor.data,
            ano=form.ano.data,
            genero=form.genero.data,
            sinopse=form.sinopse.data or "",
            capa_url=form.capa_url.data or "",
            usuario_id=current_user.id,
        )
        db.session.add(livro)
        db.session.commit()
        flash("Livro cadastrado.", "success")
        return redirect(url_for("livros.detalhe", livro_id=livro.id))
    elif form.is_submitted():
        flash("Confira os campos destacados.", "error")

    return render_template("livros/form.html", form=form, titulo_pagina="Cadastrar livro", acao="Cadastrar livro")


@bp.route("/livros/<int:livro_id>/editar", methods=["GET", "POST"])
@login_required
def editar(livro_id):
    livro = db.get_or_404(Livro, livro_id)
    if not livro.pode_editar(current_user):
        abort(403)

    form = LivroForm(obj=livro)
    if form.validate_on_submit():
        livro.titulo = form.titulo.data
        livro.autor = form.autor.data
        livro.ano = form.ano.data
        livro.genero = form.genero.data
        livro.sinopse = form.sinopse.data or ""
        livro.capa_url = form.capa_url.data or ""
        db.session.commit()
        flash("Alterações salvas.", "success")
        return redirect(url_for("livros.detalhe", livro_id=livro.id))
    elif form.is_submitted():
        flash("Confira os campos destacados.", "error")

    return render_template(
        "livros/form.html", form=form, livro=livro, titulo_pagina="Editar livro", acao="Salvar alterações"
    )


@bp.post("/livros/<int:livro_id>/excluir")
@login_required
def excluir(livro_id):
    livro = db.get_or_404(Livro, livro_id)
    if not livro.pode_editar(current_user):
        abort(403)
    db.session.delete(livro)
    db.session.commit()
    flash("Livro excluído, junto com os comentários dele.", "info")
    return redirect(url_for("livros.index"))
