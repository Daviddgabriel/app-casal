from django import forms

from core.forms import VisibilidadeMixin

from notas.models import Nota


class NotaForm(VisibilidadeMixin, forms.ModelForm):
    class Meta:
        model = Nota
        fields = ["titulo", "texto", "visibilidade"]
        widgets = {"texto": forms.Textarea(attrs={"rows": 5, "class": "in"}),
                   "titulo": forms.TextInput(attrs={"class": "in"})}

    def __init__(self, *args, usuario, **kw):
        super().__init__(*args, **kw)
        # só o dono muda a visibilidade: para os outros o campo some e o valor postado é ignorado
        if self.instance.pk and self.instance.dono_id != usuario.pk:
            del self.fields["visibilidade"]
        else:
            self.fields["visibilidade"].required = False  # omitido => mantém o padrão do modelo (pessoal)
