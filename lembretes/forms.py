from django import forms

from core.forms import VisibilidadeMixin

from lembretes.models import Lembrete


class LembreteForm(VisibilidadeMixin, forms.ModelForm):
    quando = forms.DateTimeField(
        label="Quando", input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"],
        widget=forms.DateTimeInput(attrs={"type": "datetime-local", "class": "in"}, format="%Y-%m-%dT%H:%M"))

    class Meta:
        model = Lembrete
        fields = ["titulo", "quando", "repeticao", "visibilidade", "precisa_dos_dois"]
        widgets = {"titulo": forms.TextInput(attrs={"class": "in"}),
                   "repeticao": forms.Select(attrs={"class": "in"}),
                   "visibilidade": forms.Select(attrs={"class": "in"})}

    def __init__(self, *args, usuario, **kw):
        super().__init__(*args, **kw)
        self.usuario = usuario
        # só o dono muda a visibilidade: para os outros o campo some e o valor postado é ignorado
        self.dono_edita = not (self.instance.pk and self.instance.dono_id != usuario.pk)
        if self.dono_edita:
            self.fields["visibilidade"].required = False  # omitido => mantém o padrão (pessoal)
        else:
            del self.fields["visibilidade"]

    def clean(self):
        d = super().clean()
        vis = d.get("visibilidade") or self.instance.visibilidade
        if d.get("precisa_dos_dois") and vis == "pessoal":
            self.add_error("precisa_dos_dois", "Só vale para lembretes do casal ou da casa.")
        return d
