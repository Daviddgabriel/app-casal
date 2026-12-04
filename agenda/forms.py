from django import forms

from core.forms import VisibilidadeMixin

from agenda.models import Compromisso


class CompromissoForm(VisibilidadeMixin, forms.ModelForm):
    class Meta:
        model = Compromisso
        fields = ["titulo", "data", "hora", "local", "visibilidade", "quem_vai", "aviso_min"]
        widgets = {
            "titulo": forms.TextInput(attrs={"class": "in"}),
            "data": forms.DateInput(attrs={"type": "date", "class": "in"}, format="%Y-%m-%d"),
            "hora": forms.TimeInput(attrs={"type": "time", "class": "in"}, format="%H:%M"),
            "local": forms.TextInput(attrs={"class": "in"}),
            "visibilidade": forms.Select(attrs={"class": "in"}),
            "quem_vai": forms.Select(attrs={"class": "in"}),
            "aviso_min": forms.Select(attrs={"class": "in"}),
        }

    def __init__(self, *args, usuario, **kw):
        super().__init__(*args, **kw)
        # só o dono muda a visibilidade: para os outros o campo some e o valor postado é ignorado
        if self.instance.pk and self.instance.dono_id != usuario.pk:
            del self.fields["visibilidade"]
        else:
            self.fields["visibilidade"].required = False  # omitido => mantém o padrão (pessoal)
        self.fields["quem_vai"].label = "Quem vai (só vale para casal e casa)"
