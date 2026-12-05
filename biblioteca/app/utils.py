from functools import wraps
from urllib.parse import urlparse

from flask import abort
from flask_login import current_user

from .extensions import login_manager


def admin_required(view):
    """Exige usuário logado E com papel de administrador."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return login_manager.unauthorized()
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def destino_seguro(destino):
    """Aceita apenas caminhos internos (evita open redirect no parâmetro ?next=)."""
    if not destino:
        return None
    partes = urlparse(destino)
    if partes.scheme or partes.netloc or not destino.startswith("/"):
        return None
    if destino.startswith("//") or "\\" in destino:
        return None
    return destino


def escapar_like(texto):
    """Escapa curingas do LIKE para que a busca trate % e _ como texto comum."""
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
