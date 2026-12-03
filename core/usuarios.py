from django.contrib.auth import get_user_model


def outro(usuario):
    """O único outro usuário ativo, ou None."""
    return get_user_model().objects.filter(is_active=True).exclude(pk=usuario.pk).first()
