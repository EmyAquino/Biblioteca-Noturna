Abra http://127.0.0.1:5000

Contas criadas pelo `seed`:

| Papel | E-mail | Senha |
|---|---|---|
| Administrador | admin@biblioteca.local | admin12345 |
| Leitor | leitora@biblioteca.local | leitora12345 |


## Estrutura

```
biblioteca/
├── app/
│   ├── __init__.py          # fábrica da aplicação
│   ├── extensions.py
│   ├── models.py            # User, Livro, Comentario
│   ├── forms.py             # validação
│   ├── utils.py             # admin_required, redirecionamento seguro
│   ├── cli.py               # comando seed
│   ├── auth/  livros/  comentarios/  admin/   # rotas
│   ├── templates/
│   └── static/              # css e js
├── tests/test_app.py
├── config.py
├── requirements.txt
└── run.py
```
