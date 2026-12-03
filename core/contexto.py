from django.conf import settings


def nome_app(request):
    return {"NOME_APP": settings.NOME_APP}
