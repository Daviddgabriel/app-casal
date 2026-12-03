from django import forms

from core.forms import VisibilidadeMixin

from core.acesso import visiveis
from financas.calculo import dividir, metade
from financas.models import Categoria, Conta, Divisao, Lancamento


class ContaForm(VisibilidadeMixin, forms.ModelForm):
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
        if self.instance.pluggy_id:  # o saldo vem do banco e é recalculado a cada importação
            self.fields["saldo_inicial"].disabled = True
            self.fields["saldo_inicial"].help_text = "O saldo segue o banco."
        if self.instance.pluggy_id or (self.instance.pk and self.instance.dono_id != usuario.pk):
            del self.fields["visibilidade"]  # importada fica pessoal; só o dono muda a visibilidade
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

    dividir = forms.BooleanField(required=False, label="Dividir com o casal")
    modo = forms.ChoiceField(choices=[("metade", "Metade"), ("outro", "Outro valor")], initial="metade",
                             required=False, widget=forms.RadioSelect)
    parte_outro = forms.DecimalField(max_digits=12, decimal_places=2, required=False, label="Parte do outro (R$)",
                                     widget=forms.NumberInput(attrs={"class": "in", "step": "0.01", "inputmode": "decimal"}))
    area = forms.ChoiceField(choices=Divisao.Area.choices, initial="casal", required=False, widget=forms.RadioSelect)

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
        div = getattr(self.instance, "divisao", None) if self.instance.pk else None
        if div and not self.is_bound:
            meia = metade(self.instance.valor)
            self.initial.update(dividir=True, area=div.area, parte_outro=div.parte_outro,
                                modo="metade" if div.parte_outro == meia else "outro")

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
        if d.get("tipo") != Lancamento.Tipo.SAIDA:
            d["dividir"] = False  # só saída se divide
        c = d.get("conta")
        if d.get("dividir") and c is not None and c.visibilidade != "pessoal":
            self.add_error("dividir", "Só dá para dividir gasto de conta pessoal.")
            d["dividir"] = False
        v = d.get("valor")
        if d.get("dividir") and v is not None:
            if d.get("modo") == "outro":
                p, campo = d.get("parte_outro"), "parte_outro"
            else:
                p, campo = metade(v), None
            if p is None or not 0 < p <= v:
                self.add_error(campo, "A parte do outro deve ser maior que zero e até o total do gasto.")
        return d

    def salvar_divisao(self, lanc):
        """Chamar depois de lanc.save(): cria, atualiza ou remove a divisão."""
        d = self.cleaned_data
        if not d["dividir"]:
            Divisao.objects.filter(lancamento=lanc).delete()
        else:
            dividir(lanc, d["parte_outro"] if d["modo"] == "outro" else None, d.get("area") or "casal")
