"""Votos dos dois (M2M `querem`) e situação ideia → decidida → feita. Serve a Desejos e Viagens."""
from django.contrib.auth import get_user_model

SITUACOES = [("ideia", "Ideias"), ("decidida", "Decididas"), ("feita", "Feitas")]


def resumo(obj):
    querem = set(obj.querem.values_list("pk", flat=True))
    itens = [(u, u.pk in querem) for u in get_user_model().objects.filter(is_active=True).order_by("id")]
    os_dois = bool(itens) and all(q for _, q in itens)
    quem = [u for u, q in itens if q]
    if os_dois:
        texto = "Os dois querem"
    elif quem:
        texto = f"Só {quem[0].first_name or quem[0].username} quis"
    else:
        texto = "Ninguém marcou ainda"
    return {"itens": itens, "os_dois": os_dois, "texto": texto}


def pode_mudar(obj, para):
    """'decidida' exige os dois quererem; 'feita' exige estar decidida; 'ideia' sempre."""
    if para == "decidida":
        return resumo(obj)["os_dois"]
    if para == "feita":
        return obj.situacao == "decidida"
    return para == "ideia"
