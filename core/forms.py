class VisibilidadeMixin:
    """POST com visibilidade vazia não apaga o valor: mantém o atual ou cai em pessoal."""

    def clean_visibilidade(self):
        return self.cleaned_data.get("visibilidade") or self.instance.visibilidade or "pessoal"
