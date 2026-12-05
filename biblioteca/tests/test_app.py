import pytest

from app import create_app
from app.extensions import db
from app.models import Comentario, Livro, User


@pytest.fixture()
def app():
    app = create_app("config.TestConfig")
    yield app


@pytest.fixture()
def client(app):
    return app.test_client()


def criar_usuario(app, nome="Ana", email="ana@exemplo.com", senha="senha12345", papel="leitor"):
    with app.app_context():
        u = User(nome=nome, email=email, papel=papel)
        u.set_senha(senha)
        db.session.add(u)
        db.session.commit()
        return u.id


def entrar(client, email="ana@exemplo.com", senha="senha12345"):
    return client.post("/entrar", data={"email": email, "senha": senha})


DADOS_LIVRO = {"titulo": "Duna", "autor": "Frank Herbert", "genero": "Fantasia", "ano": "1965"}


def criar_livro(client, **extra):
    dados = {**DADOS_LIVRO, **extra}
    return client.post("/livros/novo", data=dados)


def test_home_publica(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Biblioteca Noturna" in r.text


def test_registro_login_logout(client):
    r = client.post("/registro", data={"nome": "Ana", "email": "Ana@Exemplo.com",
                                       "senha": "senha12345", "confirmar": "senha12345"})
    assert r.status_code == 302
    assert "Ana" in client.get("/").text
    assert client.post("/sair").status_code == 302
    assert "Entrar" in client.get("/").text
    r = entrar(client)
    assert r.status_code == 302


def test_registro_valida_dados(client, app):
    base = {"nome": "Ana", "email": "ana@exemplo.com", "senha": "senha12345", "confirmar": "senha12345"}
    assert "e-mail válido" in client.post("/registro", data={**base, "email": "isso-nao-e-email"}).text
    assert "entre 8 e 64" in client.post("/registro", data={**base, "senha": "123", "confirmar": "123"}).text
    assert "não são iguais" in client.post("/registro", data={**base, "confirmar": "outra-coisa"}).text
    criar_usuario(app)
    assert "Já existe uma conta" in client.post("/registro", data=base).text


def test_login_invalido_nao_revela_qual_campo(client, app):
    criar_usuario(app)
    assert "E-mail ou senha incorretos" in entrar(client, senha="errada123").text
    assert "E-mail ou senha incorretos" in entrar(client, email="nao@existe.com").text


def test_next_externo_e_ignorado(client, app):
    criar_usuario(app)
    r = client.post("/entrar?next=//evil.com", data={"email": "ana@exemplo.com", "senha": "senha12345"})
    assert r.headers["Location"] == "/"
    client.post("/sair")
    r = client.post("/entrar?next=/livros/novo", data={"email": "ana@exemplo.com", "senha": "senha12345"})
    assert r.headers["Location"] == "/livros/novo"


def test_cadastrar_livro_exige_login(client):
    r = client.get("/livros/novo")
    assert r.status_code == 302 and "/entrar" in r.headers["Location"]


def test_crud_livro(client, app):
    criar_usuario(app)
    entrar(client)
    r = criar_livro(client)
    assert r.status_code == 302
    with app.app_context():
        livro = db.session.scalar(db.select(Livro))
        livro_id = livro.id
        assert livro.ano == 1965
    assert "Duna" in client.get(f"/livros/{livro_id}").text

    r = client.post(f"/livros/{livro_id}/editar", data={**DADOS_LIVRO, "titulo": "Duna (edição nova)"})
    assert r.status_code == 302
    assert "Duna (edição nova)" in client.get("/").text

    assert client.post(f"/livros/{livro_id}/excluir").status_code == 302
    assert client.get(f"/livros/{livro_id}").status_code == 404


def test_validacao_livro(client, app):
    criar_usuario(app)
    entrar(client)
    assert "Informe o título" in criar_livro(client, titulo="").text
    assert "Informe um ano entre" in criar_livro(client, ano="3000").text
    assert "número inteiro" in criar_livro(client, ano="abc").text
    assert "link válido" in criar_livro(client, capa_url="javascript:alert(1)").text
    assert criar_livro(client, genero="Inexistente").status_code == 200  # volta ao formulário, não salva
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count(Livro.id))) == 0


def test_html_malicioso_e_escapado(client, app):
    criar_usuario(app)
    entrar(client)
    r = criar_livro(client, titulo="<script>alert(1)</script>")
    pagina = client.get(r.headers["Location"]).text
    assert "<script>alert(1)</script>" not in pagina
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in pagina


def test_busca_com_curingas_e_sql(client, app):
    criar_usuario(app)
    entrar(client)
    criar_livro(client)
    assert "Duna" in client.get("/?q=dun").text
    assert "Nenhum livro" in client.get("/?q=%25").text
    assert "Nenhum livro" in client.get("/?q=' OR 1=1 --").text


def test_so_o_dono_ou_admin_edita_livro(client, app):
    criar_usuario(app)
    criar_usuario(app, nome="Beto", email="beto@exemplo.com")
    criar_usuario(app, nome="Admin", email="admin@exemplo.com", papel="admin")
    entrar(client)
    livro_url = criar_livro(client).headers["Location"]
    client.post("/sair")

    entrar(client, "beto@exemplo.com")
    assert client.get(livro_url + "/editar").status_code == 403
    assert client.post(livro_url + "/excluir").status_code == 403
    client.post("/sair")

    entrar(client, "admin@exemplo.com")
    assert client.get(livro_url + "/editar").status_code == 200


def test_comentarios(client, app):
    criar_usuario(app)
    criar_usuario(app, nome="Beto", email="beto@exemplo.com")
    criar_usuario(app, nome="Admin", email="admin@exemplo.com", papel="admin")
    entrar(client)
    livro_url = criar_livro(client).headers["Location"]

    assert "entre 3 e 1000" in client.post(livro_url, data={"texto": "a", "nota": "5"}).text
    assert client.post(livro_url, data={"texto": "Muito bom", "nota": "9"}).status_code == 200  # nota fora de 1-5
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count(Comentario.id))) == 0

    assert client.post(livro_url, data={"texto": "Muito bom", "nota": "4"}).status_code == 302
    pagina = client.get(livro_url).text
    assert "Muito bom" in pagina and "Nota 4 de 5" in pagina
    with app.app_context():
        cid = db.session.scalar(db.select(Comentario.id))
    client.post("/sair")

    entrar(client, "beto@exemplo.com")
    assert client.get(f"/comentarios/{cid}/editar").status_code == 403
    assert client.post(f"/comentarios/{cid}/excluir").status_code == 403
    client.post("/sair")

    entrar(client)
    assert client.post(f"/comentarios/{cid}/editar", data={"texto": "Revisei minha opinião", "nota": "5"}).status_code == 302
    assert "Revisei minha opinião" in client.get(livro_url).text
    client.post("/sair")

    entrar(client, "admin@exemplo.com")
    assert client.post(f"/comentarios/{cid}/excluir").status_code == 302
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count(Comentario.id))) == 0


def test_comentar_sem_login_redireciona(client, app):
    criar_usuario(app)
    entrar(client)
    livro_url = criar_livro(client).headers["Location"]
    client.post("/sair")
    r = client.post(livro_url, data={"texto": "Oi", "nota": "5"})
    assert r.status_code == 302 and "/entrar" in r.headers["Location"]


def test_painel_admin(client, app):
    criar_usuario(app)
    criar_usuario(app, nome="Admin", email="admin@exemplo.com", papel="admin")
    assert client.get("/admin/usuarios").status_code == 302  # anônimo vai para o login

    entrar(client)
    assert client.get("/admin/usuarios").status_code == 403  # leitor
    client.post("/sair")

    entrar(client, "admin@exemplo.com")
    assert client.get("/admin/usuarios").status_code == 200
    with app.app_context():
        ana = db.session.scalar(db.select(User).where(User.email == "ana@exemplo.com")).id
    assert client.post(f"/admin/usuarios/{ana}/papel").status_code == 302
    with app.app_context():
        assert db.session.get(User, ana).papel == "admin"
    assert client.post(f"/admin/usuarios/{ana}/excluir").status_code == 302
    with app.app_context():
        assert db.session.get(User, ana) is None


def test_excluir_usuario_remove_livros_e_comentarios(client, app):
    criar_usuario(app)
    criar_usuario(app, nome="Admin", email="admin@exemplo.com", papel="admin")
    entrar(client)
    livro_url = criar_livro(client).headers["Location"]
    client.post(livro_url, data={"texto": "Gostei", "nota": "5"})
    client.post("/sair")
    entrar(client, "admin@exemplo.com")
    with app.app_context():
        ana = db.session.scalar(db.select(User).where(User.email == "ana@exemplo.com")).id
    client.post(f"/admin/usuarios/{ana}/excluir")
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count(Livro.id))) == 0
        assert db.session.scalar(db.select(db.func.count(Comentario.id))) == 0


def test_pagina_404_amigavel(client):
    r = client.get("/livros/9999")
    assert r.status_code == 404
    assert "Página não encontrada" in r.text
