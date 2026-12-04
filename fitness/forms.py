from django import forms

from core.forms import VisibilidadeMixin
from fitness.models import Pesagem, Treino


class TreinoForm(VisibilidadeMixin, forms.ModelForm):
    class Meta:
        model = Treino
        fields = ["data", "descricao", "km", "visibilidade"]
        widgets = {"data": forms.DateInput(attrs={"type": "date", "class": "in"}, format="%Y-%m-%d"),
                   "descricao": forms.TextInput(attrs={"class": "in"}),
                   "km": forms.NumberInput(attrs={"class": "in", "step": "0.01", "min": "0", "inputmode": "decimal"}),
                   "visibilidade": forms.Select(attrs={"class": "in"})}
        labels = {"km": "Km (opcional)"}

    def __init__(self, *args, usuario, **kw):
        super().__init__(*args, **kw)
        # só o dono muda a visibilidade: para os outros o campo some e o valor postado é ignorado
        if self.instance.pk and self.instance.dono_id != usuario.pk:
            del self.fields["visibilidade"]
        else:
            self.fields["visibilidade"].required = False  # omitido => mantém o padrão (pessoal)


class PesagemForm(forms.ModelForm):
    class Meta:
        model = Pesagem
        fields = ["data", "kg"]
