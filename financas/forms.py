from django import forms

from core.acesso import visiveis
from financas.models import Categoria, Conta, Lancamento


class ContaForm(forms.ModelForm):
    class Meta:
        model = Conta
        fields = ["nome", "tipo", "saldo_inicial", "dia_fechamento", "dia_vencimento", "visibilidade"]
        widgets = {"nome": forms.TextInput(attrs={"class": "in"}),
                   "tipo": forms.Select(attrs={"class": "in"}),
                   "saldo_inicial": forms.NumberInput(attrs={"class": "in", "step": "0.01"}),
                   "dia_fechamento": forms.NumberInput(attrs={"class": "in", "min": 1, "max": 31}),
                   "dia_vencimento": forms.NumberInput(attrs={"class": "in", "min": 1, "max": 31}),
                   "visibilidade": forms.Select(attrs={"class": "in"})}

    def __init__(self, *args, usuario, **kw):
        super().__init__(*args, **kw)
        if self.instance.pk and self.instance.dono_id != usuario.pk:
            del self.fields["visibilidade"]  # só o dono muda a visibilidade
        else:
            self.fields["visibilidade"].required = False

    def clean(self):
        d = super().clean()
        if d.get("tipo") == Conta.Tipo.CARTAO:
            for campo in ("dia_fechamento", "dia_vencimento"):
                v = d.get(campo)
                if v is None and campo not in self.errors:
                    self.add_error(campo, "Obrigatório para cartão.")
                elif v is not None and not 1 <= v <= 31:
                    self.add_error(campo, "Informe um dia de 1 a 31.")
        return d


class LancamentoForm(forms.ModelForm):
    tipo = forms.ChoiceField(choices=Lancamento.Tipo.choices, initial="saida", widget=forms.RadioSelect)
    categoria = forms.ModelChoiceField(Categoria.objects.all(), required=False, empty_label="Sem categoria",
                                       widget=forms.RadioSelect)

    class Meta:
        model = Lancamento
        fields = ["tipo", "valor", "descricao", "conta", "conta_destino", "data", "categoria"]
        widgets = {"valor": forms.NumberInput(attrs={"class": "in", "step": "0.01", "min": "0.01", "inputmode": "decimal"}),
                   "descricao": forms.TextInput(attrs={"class": "in"}),
                   "conta": forms.Select(attrs={"class": "in"}),
                   "conta_destino": forms.Select(attrs={"class": "in"}),
                   "data": forms.DateInput(attrs={"class": "in", "type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, usuario, **kw):
        super().__init__(*args, **kw)
        contas = visiveis(Conta.objects.all(), usuario)
        self.fields["conta"].queryset = contas
        self.fields["conta_destino"].queryset = contas
        self.fields["conta_destino"].required = False
        self.fields["conta_destino"].label = "Conta de destino"

    def clean(self):
        d = super().clean()
        if d.get("tipo") == Lancamento.Tipo.TRANSFERENCIA:
            dest = d.get("conta_destino")
            if dest is None and "conta_destino" not in self.errors:
                self.add_error("conta_destino", "Escolha a conta de destino.")
            elif dest is not None and dest == d.get("conta"):
                self.add_error("conta_destino", "A conta de destino deve ser diferente da de origem.")
        else:
            d["conta_destino"] = None
        return d
