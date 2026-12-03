from django import forms

from core.forms import VisibilidadeMixin

from contas_pagar.models import ContaPagar


class ContaPagarForm(VisibilidadeMixin, forms.ModelForm):
    class Meta:
        model = ContaPagar
        fields = ["descricao", "valor", "vencimento", "recorrente_mensal", "visibilidade"]
        widgets = {"descricao": forms.TextInput(attrs={"class": "in"}),
                   "valor": forms.NumberInput(attrs={"class": "in", "step": "0.01", "min": "0.01", "inputmode": "decimal"}),
                   "vencimento": forms.DateInput(attrs={"class": "in", "type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, usuario, **kw):
        super().__init__(*args, **kw)
        # só o dono muda a visibilidade: para os outros o campo some e o valor postado é ignorado
        if self.instance.pk and self.instance.dono_id != usuario.pk:
            del self.fields["visibilidade"]
        else:
            self.fields["visibilidade"].required = False  # omitido => mantém o padrão do modelo (pessoal)

    def save(self, commit=True):
        if "vencimento" in self.changed_data:
            self.instance.aviso_enviado_em = None  # novo vencimento, novo aviso
        return super().save(commit)


class PagueiForm(forms.Form):
    conta = forms.ModelChoiceField(queryset=None, required=False)
    data = forms.DateField(required=False)

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        from financas.models import Conta
        self.fields["conta"].queryset = Conta.objects.all()  # a visibilidade é checada em regras.pagar (404)
