from decimal import Decimal

from django import forms
from django.core.validators import MinValueValidator

from core.forms import VisibilidadeMixin
from investimentos.models import Investimento

_din = lambda **kw: forms.NumberInput(attrs={"class": "in", "step": "0.01", "inputmode": "decimal", **kw})


class InvestimentoForm(VisibilidadeMixin, forms.ModelForm):
    class Meta:
        model = Investimento
        fields = ["nome", "tipo", "valor_atual", "visibilidade"]
        widgets = {"nome": forms.TextInput(attrs={"class": "in"}), "tipo": forms.Select(attrs={"class": "in"}),
                   "valor_atual": _din(min="0"), "visibilidade": forms.Select(attrs={"class": "in"})}
        labels = {"valor_atual": "Valor inicial (R$)"}

    def __init__(self, *args, usuario, **kw):
        super().__init__(*args, **kw)
        if "valor_atual" in self.fields:
            self.fields["valor_atual"].validators.append(MinValueValidator(Decimal("0")))
        if self.instance.pk:  # depois de criado, o valor só muda por aporte, resgate ou "Atualizar valor"
            del self.fields["valor_atual"]
        if self.instance.pk and self.instance.dono_id != usuario.pk:
            del self.fields["visibilidade"]
        else:
            self.fields["visibilidade"].required = False


class ValorForm(forms.Form):
    valor = forms.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"), label="Valor (R$)", widget=_din(min="0"))


class MovimentoForm(forms.Form):
    valor = forms.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"), label="Valor (R$)", widget=_din(min="0.01"))
    data = forms.DateField(label="Data", widget=forms.DateInput(attrs={"class": "in", "type": "date"}, format="%Y-%m-%d"))
