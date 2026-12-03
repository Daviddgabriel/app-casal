from django import forms

from core.forms import VisibilidadeMixin
from core.fotos import preparar_foto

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


MAX_FOTOS = 10
def fotos_do_post(request):
    arquivos = request.FILES.getlist("fotos")
    if len(arquivos) > MAX_FOTOS:
        raise forms.ValidationError(f"Envie no máximo {MAX_FOTOS} fotos por vez.")
    return [preparar_foto(a) for a in arquivos]
