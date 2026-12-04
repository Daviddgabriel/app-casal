from django import forms

from core.forms import VisibilidadeMixin
from projetos.models import Projeto


class ProjetoForm(VisibilidadeMixin, forms.ModelForm):
    class Meta:
        model = Projeto
        fields = ["titulo", "situacao", "visibilidade"]
        widgets = {"titulo": forms.TextInput(attrs={"class": "in"}), "situacao": forms.Select(attrs={"class": "in"}),
                   "visibilidade": forms.Select(attrs={"class": "in"})}

    def __init__(self, *args, usuario, **kw):
        super().__init__(*args, **kw)
        if self.instance.pk and self.instance.dono_id != usuario.pk:
            del self.fields["visibilidade"]
        else:
            self.fields["visibilidade"].required = False


class EtapaForm(forms.Form):
    texto = forms.CharField(max_length=200)  # CharField já faz strip; vazio -> erro
