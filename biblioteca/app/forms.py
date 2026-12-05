from datetime import date

from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    IntegerField,
    PasswordField,
    SelectField,
    StringField,
    TextAreaField,
)
from wtforms.validators import (
    URL,
    DataRequired,
    Email,
    EqualTo,
    Length,
    Optional,
    ValidationError,
)

from .extensions import db
from .models import GENEROS, User


def limpar(valor):
    """Remove espaços nas pontas antes de validar."""
    return valor.strip() if isinstance(valor, str) else valor


class InteiroField(IntegerField):
    """IntegerField com mensagem de erro em português."""

    def process_formdata(self, valuelist):
        try:
            super().process_formdata(valuelist)
        except ValueError:
            self.data = None
            raise ValueError("Informe um número inteiro.")


class RegistroForm(FlaskForm):
    nome = StringField(
        "Nome",
        filters=[limpar],
        validators=[
            DataRequired(message="Informe seu nome."),
            Length(min=2, max=80, message="O nome deve ter entre 2 e 80 caracteres."),
        ],
    )
    email = StringField(
        "E-mail",
        filters=[limpar],
        validators=[
            DataRequired(message="Informe seu e-mail."),
            Email(message="Informe um e-mail válido."),
            Length(max=120, message="O e-mail pode ter no máximo 120 caracteres."),
        ],
    )
    senha = PasswordField(
        "Senha",
        validators=[
            DataRequired(message="Crie uma senha."),
            Length(min=8, max=64, message="A senha deve ter entre 8 e 64 caracteres."),
        ],
    )
    confirmar = PasswordField(
        "Confirmar senha",
        validators=[
            DataRequired(message="Repita a senha."),
            EqualTo("senha", message="As senhas não são iguais."),
        ],
    )

    def validate_email(self, campo):
        existe = db.session.scalar(db.select(User.id).where(User.email == campo.data.lower()))
        if existe:
            raise ValidationError("Já existe uma conta com este e-mail.")


class LoginForm(FlaskForm):
    email = StringField(
        "E-mail",
        filters=[limpar],
        validators=[
            DataRequired(message="Informe seu e-mail."),
            Length(max=120, message="O e-mail pode ter no máximo 120 caracteres."),
        ],
    )
    senha = PasswordField(
        "Senha",
        validators=[DataRequired(message="Informe sua senha."), Length(max=64)],
    )
    lembrar = BooleanField("Manter conectado neste dispositivo")


class LivroForm(FlaskForm):
    titulo = StringField(
        "Título",
        filters=[limpar],
        validators=[
            DataRequired(message="Informe o título."),
            Length(max=150, message="O título pode ter no máximo 150 caracteres."),
        ],
    )
    autor = StringField(
        "Autor",
        filters=[limpar],
        validators=[
            DataRequired(message="Informe o autor."),
            Length(max=100, message="O autor pode ter no máximo 100 caracteres."),
        ],
    )
    ano = InteiroField("Ano de publicação (opcional)", validators=[Optional()])
    genero = SelectField(
        "Gênero",
        choices=[(g, g) for g in GENEROS],
        validators=[DataRequired(message="Escolha um gênero.")],
    )
    sinopse = TextAreaField(
        "Sinopse (opcional)",
        filters=[limpar],
        validators=[Optional(), Length(max=2000, message="A sinopse pode ter no máximo 2000 caracteres.")],
        render_kw={"rows": 6},
    )
    capa_url = StringField(
        "Link da capa (opcional)",
        filters=[limpar],
        validators=[
            Optional(),
            Length(max=300, message="O link pode ter no máximo 300 caracteres."),
            URL(message="Informe um link válido, como https://site.com/capa.jpg."),
        ],
    )

    def validate_ano(self, campo):
        if campo.data is None:
            return
        if campo.data < 1 or campo.data > date.today().year:
            raise ValidationError(f"Informe um ano entre 1 e {date.today().year}.")

    def validate_capa_url(self, campo):
        if campo.data and not campo.data.lower().startswith(("http://", "https://")):
            raise ValidationError("O link deve começar com http:// ou https://.")


class ComentarioForm(FlaskForm):
    texto = TextAreaField(
        "Seu comentário",
        filters=[limpar],
        validators=[
            DataRequired(message="Escreva seu comentário."),
            Length(min=3, max=1000, message="O comentário deve ter entre 3 e 1000 caracteres."),
        ],
        render_kw={"rows": 4},
    )
    nota = SelectField(
        "Nota",
        coerce=int,
        default=5,
        choices=[
            (5, "5 - Excelente"),
            (4, "4 - Muito bom"),
            (3, "3 - Bom"),
            (2, "2 - Fraco"),
            (1, "1 - Ruim"),
        ],
    )
