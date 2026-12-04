from django import forms

from desejos.models import Ideia


class IdeiaForm(forms.ModelForm):
    class Meta:
        model = Ideia
        fields = ["titulo", "descricao", "custo"]
        widgets = {"titulo": forms.TextInput(attrs={"class": "in"}),
                   "descricao": forms.TextInput(attrs={"class": "in"}),
                   "custo": forms.NumberInput(attrs={"class": "in", "step": "0.01", "min": "0", "inputmode": "decimal"})}
        labels = {"custo": "Custo aproximado (opcional)"}
