from decimal import Decimal

from django import forms
from django.core.validators import MinValueValidator

from metas.models import Meta
from viagens.models import Viagem


class ViagemForm(forms.ModelForm):
    class Meta:
        model = Viagem
        fields = ["titulo", "descricao", "dias", "epoca", "custo", "meta"]
        widgets = {"titulo": forms.TextInput(attrs={"class": "in"}), "descricao": forms.TextInput(attrs={"class": "in"}),
                   "dias": forms.NumberInput(attrs={"class": "in", "min": "1"}), "epoca": forms.TextInput(attrs={"class": "in"}),
                   "custo": forms.NumberInput(attrs={"class": "in", "step": "0.01", "min": "0", "inputmode": "decimal"}),
                   "meta": forms.Select(attrs={"class": "in"})}
        labels = {"titulo": "Destino", "custo": "Custo aproximado (opcional)", "meta": "Meta de dinheiro guardado (opcional)"}

    def __init__(self, *args, usuario=None, **kw):
        super().__init__(*args, **kw)
        # só metas em R$ que os dois veem; a pessoal nunca aparece
        self.fields["meta"].queryset = Meta.objects.filter(unidade="R$").exclude(visibilidade="pessoal")
        self.fields["meta"].label_from_instance = lambda m: m.titulo
