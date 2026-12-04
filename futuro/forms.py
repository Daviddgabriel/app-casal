from django import forms

from core.forms import VisibilidadeMixin
from futuro.models import Plano, elegiveis
from metas.models import Meta
from projetos.models import Projeto


class PlanoForm(VisibilidadeMixin, forms.ModelForm):
    class Meta:
        model = Plano
        fields = ["titulo", "ano", "descricao", "meta", "projeto", "visibilidade"]
        widgets = {"titulo": forms.TextInput(attrs={"class": "in"}), "descricao": forms.TextInput(attrs={"class": "in"}),
                   "ano": forms.NumberInput(attrs={"class": "in"}),
                   "meta": forms.Select(attrs={"class": "in"}), "projeto": forms.Select(attrs={"class": "in"}),
                   "visibilidade": forms.Select(attrs={"class": "in"})}

    def __init__(self, *args, usuario, **kw):
        super().__init__(*args, **kw)
        self.dono = self.instance.dono if self.instance.pk else usuario
        vis = self.instance.visibilidade if self.instance.pk else "pessoal"
        if self.instance.pk and self.instance.dono_id != usuario.pk:
            del self.fields["visibilidade"]
        else:
            self.fields["visibilidade"].required = False
            if not self.instance.pk or vis == "pessoal":  # dono pode mudar p/ casal: o clean refiltra na final
                vis = "pessoal"
        self.fields["ano"].widget.attrs.update(min=2000, max=2100)
        self.fields["meta"].label_from_instance = self.fields["projeto"].label_from_instance = lambda o: o.titulo
        self.fields["meta"].queryset = elegiveis(Meta, vis, self.dono)
        self.fields["projeto"].queryset = elegiveis(Projeto, vis, self.dono)

    def clean(self):
        d = super().clean()
        vis = d.get("visibilidade") or self.instance.visibilidade or "pessoal"
        for campo, modelo in (("meta", Meta), ("projeto", Projeto)):  # ligação não elegível some em silêncio
            if d.get(campo) and not elegiveis(modelo, vis, self.dono).filter(pk=d[campo].pk).exists():
                d[campo] = None
        return d
