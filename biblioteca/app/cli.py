import click

from .extensions import db
from .models import Comentario, Livro, User


def registrar_comandos(app):
    @app.cli.command("seed")
    def seed():
        """Cria usuários, livros e comentários de exemplo."""
        if db.session.scalar(db.select(db.func.count(User.id))):
            click.echo("O banco já tem dados. Nada foi alterado.")
            return

        admin = User(nome="Admin", email="admin@biblioteca.local", papel="admin")
        admin.set_senha("admin12345")
        leitora = User(nome="Marina", email="leitora@biblioteca.local")
        leitora.set_senha("leitora12345")
        db.session.add_all([admin, leitora])
        db.session.flush()

        livros = [
            Livro(titulo="Dom Casmurro", autor="Machado de Assis", ano=1899, genero="Romance",
                  sinopse="Bentinho conta a própria história e tenta provar que foi traído por Capitu. Quanto do que ele diz dá para acreditar?",
                  usuario_id=admin.id),
            Livro(titulo="Frankenstein", autor="Mary Shelley", ano=1818, genero="Terror",
                  sinopse="Um cientista dá vida a uma criatura e foge da responsabilidade. A criatura, abandonada, começa a cobrar.",
                  usuario_id=admin.id),
            Livro(titulo="Duna", autor="Frank Herbert", ano=1965, genero="Ficção científica",
                  sinopse="Paul Atreides chega a um planeta desértico onde a água vale mais que ouro e o poder se disputa na areia.",
                  usuario_id=leitora.id),
            Livro(titulo="O Hobbit", autor="J. R. R. Tolkien", ano=1937, genero="Fantasia",
                  sinopse="Bilbo Bolseiro sai de casa sem lenço de bolso e volta com um tesouro, um anel e muita história.",
                  usuario_id=leitora.id),
            Livro(titulo="O Pequeno Príncipe", autor="Antoine de Saint-Exupéry", ano=1943, genero="Infantil",
                  sinopse="Um piloto perdido no deserto encontra um menino que veio de outro planeta e tem muitas perguntas.",
                  usuario_id=admin.id),
        ]
        db.session.add_all(livros)
        db.session.flush()

        db.session.add_all([
            Comentario(texto="Li duas vezes e mudei de opinião sobre a Capitu na segunda.", nota=5,
                       livro_id=livros[0].id, usuario_id=leitora.id),
            Comentario(texto="Mais triste do que assustador, e é o que o torna bom.", nota=4,
                       livro_id=livros[1].id, usuario_id=leitora.id),
            Comentario(texto="O começo é lento, mas compensa muito.", nota=5,
                       livro_id=livros[2].id, usuario_id=admin.id),
        ])
        db.session.commit()
        click.echo("Pronto. Entre com admin@biblioteca.local / admin12345 "
                   "ou leitora@biblioteca.local / leitora12345.")
