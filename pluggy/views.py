import uuid
from datetime import timedelta

from django import forms
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.acesso import obter_do_dono
from financas.models import Conta
from pluggy import sync
from pluggy.models import ConexaoPluggy

MEU_PLUGGY = "https://meu.pluggy.ai"


class ConexaoForm(forms.Form):
    item_id = forms.CharField(label="Código do item (id)", max_length=80,
                              widget=forms.TextInput(attrs={"class": "in", "placeholder": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"}))

    def clean_item_id(self):
        v = self.cleaned_data["item_id"].strip()
        try:
            v = str(uuid.UUID(v))
        except ValueError:
            raise forms.ValidationError("Cole o id do item como aparece na Pluggy (letras, números e hifens).") from None
        if ConexaoPluggy.objects.filter(item_id=v).exists():
            raise forms.ValidationError("Não foi possível adicionar esta conexão.")
        return v


def _resultado(request, novos, cx):
    if novos is None:
        messages.error(request, cx.erro)
    else:
        messages.success(request, f"Importação concluída: {novos} lançamento(s) novo(s).")


def lista(request):
    form = ConexaoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        cx = ConexaoPluggy.objects.create(dono=request.user, item_id=form.cleaned_data["item_id"])
        _resultado(request, sync.atualizar(cx), cx)
        return redirect("/financas/conexoes/")
    limite = timezone.now() + timedelta(days=30)
    conexoes = list(ConexaoPluggy.objects.filter(dono=request.user).order_by("-id"))
    for c in conexoes:
        c.lista_avisos = c.avisos.splitlines()
        c.reconectar = c.status != ConexaoPluggy.Status.OK or bool(
            c.consentimento_expira_em and c.consentimento_expira_em < limite)
    sem_dias = Conta.objects.filter(dono=request.user, tipo=Conta.Tipo.CARTAO, pluggy_id__isnull=False).filter(
        Q(dia_fechamento=None) | Q(dia_vencimento=None))
    return render(request, "pluggy/conexoes.html", {"nav": "financas", "form": form, "conexoes": conexoes,
                                                    "cartoes_sem_dias": sem_dias, "meu_pluggy": MEU_PLUGGY})


@require_POST
def atualizar(request, pk):
    cx = obter_do_dono(ConexaoPluggy.objects.all(), request.user, pk=pk)
    _resultado(request, sync.atualizar(cx), cx)
    return redirect("/financas/conexoes/")


@require_POST
def remover(request, pk):
    obter_do_dono(ConexaoPluggy.objects.all(), request.user, pk=pk).delete()  # contas e lançamentos importados ficam
    messages.success(request, "Conexão removida. O que já foi importado continua em Finanças.")
    return redirect("/financas/conexoes/")


@require_POST
def dispensar_avisos(request, pk):
    cx = obter_do_dono(ConexaoPluggy.objects.all(), request.user, pk=pk)
    cx.avisos = ""
    cx.save()
    return redirect("/financas/conexoes/")
