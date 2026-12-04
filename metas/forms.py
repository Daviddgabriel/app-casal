from decimal import Decimal

from django import forms
from django.core.validators import MinValueValidator

from core.forms import VisibilidadeMixin
from metas.models import Meta, investimentos_elegiveis

_din = lambda **kw: forms.NumberInput(attrs={"class": "in", "step": "0.01", "inputmode": "decimal", **kw})


class MetaForm(VisibilidadeMixin, forms.ModelForm):
    class Meta:
        model = Meta
        fields = ["titulo", "alvo", "unidade", "atual", "prazo", "investimentos", "visibilidade"]
        widgets = {"titulo": forms.TextInput(attrs={"class": "in"}), "alvo": _din(min="0.01"),
                   "unidade": forms.TextInput(attrs={"class": "in", "placeholder": "livros, R$…"}),
                   "atual": _din(min="0"), "prazo": forms.DateInput(attrs={"class": "in", "type": "date"}, format="%Y-%m-%d"),
                   "investimentos": forms.CheckboxSelectMultiple, "visibilidade": forms.Select(attrs={"class": "in"})}
        labels = {"atual": "Já alcançado", "investimentos": "Ligar a investimentos (soma os valores)"}

    def __init__(self, *args, usuario, **kw):
        super().__init__(*args, **kw)
        self.dono = self.instance.dono if self.instance.pk else usuario
        self.fields["alvo"].validators.append(MinValueValidator(Decimal("0.01")))
        self.fields["atual"].validators.append(MinValueValidator(Decimal("0")))
        self.fields["atual"].required = False
        self.fields["investimentos"].required = False
        self.fields["investimentos"].label_from_instance = lambda i: i.nome
        vis = self.instance.visibilidade if self.instance.pk else "pessoal"
        # só o dono troca a visibilidade; a lista mostra o que cabe na visibilidade atual (o clean refiltra na final)
        self.fields["investimentos"].queryset = investimentos_elegiveis(vis, self.dono)
        if self.instance.pk and self.instance.dono_id != usuario.pk:
            del self.fields["visibilidade"]
        else:
            self.fields["visibilidade"].required = False
            if not self.instance.pk or vis == "pessoal":  # dono pode mudar p/ casal: oferece também os de casal/casa
                self.fields["investimentos"].queryset = investimentos_elegiveis("pessoal", self.dono)

    def clean_atual(self):
        a = self.cleaned_data.get("atual")
        return self.instance.atual or Decimal("0") if a is None else a  # vazio mantém o valor atual

    def clean(self):
        d = super().clean()
        if "investimentos" in d:
            vis = d.get("visibilidade") or self.instance.visibilidade or "pessoal"
            if (d.get("unidade") or "").strip() != "R$":
                d["investimentos"] = self.fields["investimentos"].queryset.none()
            else:  # ligação não elegível some em silêncio
                d["investimentos"] = d["investimentos"].filter(pk__in=investimentos_elegiveis(vis, self.dono))
        return d


class ProgressoForm(forms.Form):
    modo = forms.ChoiceField(choices=[("somar", "somar"), ("definir", "definir")])
    valor = forms.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0"))

    def clean(self):
        d = super().clean()
        if d.get("modo") == "somar" and d.get("valor") is not None and d["valor"] <= 0:
            self.add_error("valor", "Informe um valor maior que zero.")
        return d

    def novo(self, atual):
        """Novo valor do progresso, ou None se o form é inválido ou o resultado não cabe no banco (12 dígitos)."""
        if not self.is_valid():
            return None
        v = self.cleaned_data["valor"]
        novo = atual + v if self.cleaned_data["modo"] == "somar" else v
        return novo if novo < 10 ** 10 else None
