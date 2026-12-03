from django.http import HttpResponse


def inicio(request):
    return HttpResponse("<!doctype html><title>Início</title><h1>Início</h1>")
