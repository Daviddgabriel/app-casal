from decimal import Decimal

from django import forms
from django.core.validators import MinValueValidator

from estudos.models import Estudo, Sessao
from metas.forms import ProgressoForm  # noqa: F401  (mesmo "somar/definir" das metas)


class EstudoForm(forms.ModelForm):
    class Meta:
        model = Estudo
        fields = ["titulo", "alvo", "unidade", "atual", "proximo"]
        widgets = {"titulo": forms.TextInput(attrs={"class": "in"}),
                   "alvo": forms.NumberInput(attrs={"class": "in", "step": "0.01", "min": "0.01", "inputmode": "decimal"}),
                   "unidade": forms.TextInput(attrs={"class": "in", "placeholder": "h, aulas, capítulos…"}),
                   "atual": forms.NumberInput(attrs={"class": "in", "step": "0.01", "min": "0", "inputmode": "decimal"}),
                   "proximo": forms.TextInput(attrs={"class": "in"})}
        labels = {"alvo": "Meta (opcional)", "atual": "Já feito (exceto horas)", "proximo": "Próximo passo"}

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.fields["alvo"].validators.append(MinValueValidator(Decimal("0.01")))
        self.fields["atual"].validators.append(MinValueValidator(Decimal("0")))
        self.fields["atual"].required = False

    def clean_atual(self):
        a = self.cleaned_data.get("atual")
        return self.instance.atual or Decimal("0") if a is None else a


class SessaoForm(forms.ModelForm):
    class Meta:
        model = Sessao
        fields = ["data", "minutos"]
