from datetime import date

from flask import Flask, render_template

from .extensions import csrf, db, login_manager


def create_app(config_object="config.Config"):
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_object)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Entre na sua conta para continuar."
    login_manager.login_message_category = "info"

    from .models import User

    @login_manager.user_loader
    def carregar_usuario(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    from .admin.routes import bp as admin_bp
    from .auth.routes import bp as auth_bp
    from .comentarios.routes import bp as comentarios_bp
    from .livros.routes import bp as livros_bp

    app.register_blueprint(livros_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(comentarios_bp, url_prefix="/comentarios")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @app.template_filter("nota_br")
    def nota_br(valor):
        return f"{valor:.1f}".replace(".", ",")

    @app.template_filter("data_br")
    def data_br(valor):
        return valor.strftime("%d/%m/%Y")

    @app.context_processor
    def globais():
        return {"ano_atual": date.today().year}

    @app.after_request
    def cabecalhos_de_seguranca(resposta):
        resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
        resposta.headers.setdefault("X-Frame-Options", "DENY")
        resposta.headers.setdefault("Referrer-Policy", "same-origin")
        resposta.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' https: http: data:; "
            "style-src 'self' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; script-src 'self'; "
            "form-action 'self'; frame-ancestors 'none'",
        )
        return resposta

    def pagina_de_erro(codigo, titulo, mensagem):
        def tratar(_erro):
            return render_template("errors/erro.html", codigo=codigo, titulo=titulo, mensagem=mensagem), codigo

        return tratar

    app.register_error_handler(
        403, pagina_de_erro(403, "Acesso negado", "Você não tem permissão para fazer isso.")
    )
    app.register_error_handler(
        404, pagina_de_erro(404, "Página não encontrada", "Esse endereço não existe ou o livro foi removido.")
    )
    app.register_error_handler(
        500, pagina_de_erro(500, "Algo deu errado", "Tente novamente em alguns instantes.")
    )

    from .cli import registrar_comandos

    registrar_comandos(app)

    with app.app_context():
        db.create_all()

    return app
