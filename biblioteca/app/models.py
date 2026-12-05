from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db

GENEROS = [
    "Romance",
    "Ficção científica",
    "Fantasia",
    "Mistério",
    "Terror",
    "Biografia",
    "História",
    "Tecnologia",
    "Poesia",
    "Infantil",
    "Outro",
]


def agora():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    senha_hash = db.Column(db.String(256), nullable=False)
    papel = db.Column(db.String(10), nullable=False, default="leitor")  # "leitor" ou "admin"
    criado_em = db.Column(db.DateTime, nullable=False, default=agora)

    livros = db.relationship("Livro", back_populates="dono", cascade="all, delete-orphan")
    comentarios = db.relationship(
        "Comentario", back_populates="autor", cascade="all, delete-orphan"
    )

    def set_senha(self, senha):
        self.senha_hash = generate_password_hash(senha)

    def check_senha(self, senha):
        return check_password_hash(self.senha_hash, senha)

    @property
    def is_admin(self):
        return self.papel == "admin"


class Livro(db.Model):
    __tablename__ = "livros"

    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(150), nullable=False)
    autor = db.Column(db.String(100), nullable=False)
    ano = db.Column(db.Integer)
    genero = db.Column(db.String(40), nullable=False, default="Outro")
    sinopse = db.Column(db.Text, nullable=False, default="")
    capa_url = db.Column(db.String(300), nullable=False, default="")
    criado_em = db.Column(db.DateTime, nullable=False, default=agora)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)

    dono = db.relationship("User", back_populates="livros")
    comentarios = db.relationship(
        "Comentario",
        back_populates="livro",
        cascade="all, delete-orphan",
        order_by="Comentario.criado_em.desc()",
    )

    @property
    def media_nota(self):
        if not self.comentarios:
            return None
        return sum(c.nota for c in self.comentarios) / len(self.comentarios)

    def pode_editar(self, usuario):
        return usuario.is_authenticated and (usuario.id == self.usuario_id or usuario.is_admin)


class Comentario(db.Model):
    __tablename__ = "comentarios"
    __table_args__ = (db.CheckConstraint("nota BETWEEN 1 AND 5", name="ck_comentario_nota"),)

    id = db.Column(db.Integer, primary_key=True)
    texto = db.Column(db.Text, nullable=False)
    nota = db.Column(db.Integer, nullable=False)
    criado_em = db.Column(db.DateTime, nullable=False, default=agora)
    livro_id = db.Column(db.Integer, db.ForeignKey("livros.id"), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)

    livro = db.relationship("Livro", back_populates="comentarios")
    autor = db.relationship("User", back_populates="comentarios")

    def pode_editar(self, usuario):
        return usuario.is_authenticated and usuario.id == self.usuario_id

    def pode_excluir(self, usuario):
        return usuario.is_authenticated and (usuario.id == self.usuario_id or usuario.is_admin)
