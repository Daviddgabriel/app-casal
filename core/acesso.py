"""Única regra de acesso a conteúdo: o pessoal só o dono vê. Sempre 404, nunca 403."""
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404

from core.models import Visibilidade


def visiveis(qs, usuario):
    return qs.filter(Q(dono=usuario) | Q(visibilidade__in=[Visibilidade.CASAL, Visibilidade.CASA]))


def obter_visivel(qs, usuario, **lookup):
    return get_object_or_404(visiveis(qs, usuario), **lookup)


def obter_do_dono(qs, usuario, **lookup):
    return get_object_or_404(qs.filter(dono=usuario), **lookup)
