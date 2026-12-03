import logging
from datetime import date, datetime, timedelta
from decimal import ROUND_DOWN, Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from core.models import Visibilidade
from financas.calculo import saldo_conta
from financas.models import Categoria, Conta, Divisao, Lancamento
from pluggy.cliente import Pluggy, PluggyErro

log = logging.getLogger(__name__)

# categoria da Pluggy (em minúsculas, inglês ou pt) -> nome local; o que não estiver aqui vira "Outros".
# ponytail: tabela escrita a partir dos exemplos da doc; conferir com GET /categories no sandbox e completar.
MAPA_CATEGORIAS = {
    **dict.fromkeys(["groceries", "supermarkets", "supermarket", "mercado", "supermercado"], "Mercado"),
    **dict.fromkeys(["transportation", "transport", "transporte", "taxi and ride-hailing", "public transportation",
                     "gas stations", "automotive", "parking", "tolls and in vehicle payment", "transporte público"], "Transporte"),
    **dict.fromkeys(["entertainment", "leisure", "lazer", "entretenimento", "eating out", "restaurants", "restaurantes",
                     "travel", "viagens"], "Lazer"),
    **dict.fromkeys(["health", "healthcare", "saúde", "pharmacy", "farmácia", "drugstore"], "Saúde"),
    **dict.fromkeys(["housing", "house", "casa", "moradia", "rent", "aluguel", "utilities", "home"], "Casa"),
    **dict.fromkeys(["subscriptions", "subscription", "assinaturas", "streaming", "digital services", "serviços digitais"], "Assinaturas"),
    **dict.fromkeys(["income", "renda", "salary", "salário", "salary/pro-labore", "proceeds interests and dividends"], "Renda"),
}
JANELA_PADRAO = timedelta(days=90)
MARGEM = timedelta(days=7)  # relê alguns dias para trás: transação pendente pode mudar
INTERVALO = timedelta(hours=6)
CONSENTIMENTO = "A autorização do Meu Pluggy venceu. Reconecte no Meu Pluggy."


def categoria_local(nome_pluggy):
    nome = MAPA_CATEGORIAS.get((nome_pluggy or "").strip().lower(), "Outros")
    return Categoria.objects.get_or_create(nome=nome)[0]


def _dec(x):
    return Decimal(str(x)).quantize(Decimal("0.01"))


def _data(s):
    return date.fromisoformat(s[:10])


def _upsert_conta(conexao, a):
    cartao = a.get("type") == "CREDIT"
    nome = (a.get("marketingName") or a.get("name") or a.get("number") or "Conta Pluggy")[:80]
    c = Conta.objects.filter(pluggy_id=a["id"]).first()
    if c is None:
        c = Conta(pluggy_id=a["id"], dono=conexao.dono, visibilidade=Visibilidade.PESSOAL)
    elif c.dono_id != conexao.dono_id:
        return None  # conta de outro dono: não toca
    c.nome, c.tipo = nome, Conta.Tipo.CARTAO if cartao else Conta.Tipo.CORRENTE
    if cartao:
        cd = a.get("creditData") or {}
        if c.dia_fechamento is None and cd.get("balanceCloseDate"):
            c.dia_fechamento = _data(cd["balanceCloseDate"]).day
        if c.dia_vencimento is None and cd.get("balanceDueDate"):
            c.dia_vencimento = _data(cd["balanceDueDate"]).day
    c.save()
    return c


PAGAMENTO_FATURA = {"credit card payment", "pagamento de cartão de crédito", "pagamento de fatura"}


def _escalar(parte, antigo, novo):
    """Mantém a proporção da divisão (para baixo, ao centavo), sempre entre R$ 0,01 e o valor."""
    p = (parte * novo / antigo).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    return min(max(p, Decimal("0.01")), novo)


def _upsert_lancamento(conta, cartao, t, dono, cartao_unico=None, avisos=None):
    valor = _dec(t["amount"])
    if valor == 0:
        return False
    pagamento = (t.get("category") or "").strip().lower() in PAGAMENTO_FATURA and valor < 0
    if pagamento and (cartao or cartao_unico is None):
        return False  # lado do cartão já é a transferência do banco; sem cartão único não há destino
    # banco: saída é negativa; cartão: compra é positiva (https://docs.pluggy.ai/docs/transactions)
    saida = (valor > 0) if cartao else (valor < 0)
    campos = {"valor": abs(valor), "data": _data(t["date"]), "descricao": (t.get("description") or "")[:140]}
    l = Lancamento.objects.filter(pluggy_id=t["id"]).first()
    if l is None:
        extra = {"tipo": Lancamento.Tipo.TRANSFERENCIA, "conta_destino": cartao_unico} if pagamento else \
            {"tipo": Lancamento.Tipo.SAIDA if saida else Lancamento.Tipo.ENTRADA}
        Lancamento.objects.create(conta=conta, pluggy_id=t["id"], criado_por=dono,
                                  categoria=categoria_local(t.get("category")), **campos, **extra)
        return True
    antigo = l.valor
    for k, v in campos.items():  # categoria, conta e a conversão em transferência ficam como o usuário deixou
        setattr(l, k, v)
    if l.tipo != Lancamento.Tipo.TRANSFERENCIA:
        l.tipo = Lancamento.Tipo.SAIDA if saida else Lancamento.Tipo.ENTRADA
    l.save()
    d = Divisao.objects.filter(lancamento=l).first()
    if d and l.tipo != Lancamento.Tipo.SAIDA:
        d.delete()
        if avisos is not None:
            avisos.append(f"Um gasto dividido mudou no banco e deixou de ser dividido: {l.descricao} ({l.data:%d/%m/%Y})")
    elif d and l.valor != antigo:
        d.parte_outro = _escalar(d.parte_outro, antigo, l.valor)
        d.save()
    return False


def sincronizar(conexao, desde, cliente=None):
    """Importa contas e lançamentos da conexão. Devolve quantos lançamentos são novos. Levanta PluggyErro."""
    cli = cliente or Pluggy(settings.PLUGGY_CLIENT_ID, settings.PLUGGY_CLIENT_SECRET)
    item = cli.item(conexao.item_id)
    exp = item.get("consentExpiresAt")
    conexao.consentimento_expira_em = parse_datetime(exp) if exp else None
    if item.get("status") == "LOGIN_ERROR":
        raise PluggyErro(CONSENTIMENTO)
    dados = [(a, cli.transacoes(a["id"], desde)) for a in cli.contas(conexao.item_id)]
    novos, avisos = 0, []
    with transaction.atomic():
        contas = []
        for a, transacoes in dados:
            conta = _upsert_conta(conexao, a)
            if conta is None:
                raise PluggyErro("Esta conexão tem contas de outra pessoa.")
            contas.append((conta, a.get("type") == "CREDIT", transacoes, a))
        cartoes = [c for c, cartao, _, _ in contas if cartao]
        cartao_unico = cartoes[0] if len(cartoes) == 1 else None
        for conta, cartao, transacoes, a in contas:
            for t in transacoes:
                novos += _upsert_lancamento(conta, cartao, t, conexao.dono, cartao_unico, avisos)
            if not cartao and a.get("balance") is not None:  # saldo inicial = o que falta para bater com o saldo do banco
                conta.saldo_inicial = _dec(a["balance"]) - (saldo_conta(conta) - conta.saldo_inicial)
                conta.save(update_fields=["saldo_inicial", "atualizado_em"])
    if avisos:  # só depois do commit: se o lote falhar, nada foi desfeito e nada é avisado
        conexao.avisos = "\n".join(filter(None, [conexao.avisos, *avisos]))
    return novos


def atualizar(conexao, agora=None, cliente=None):
    """sincronizar() que nunca levanta: grava status e mensagem na conexão. Devolve os lançamentos novos ou None se falhou."""
    agora = agora or timezone.now()
    desde = timezone.localdate(conexao.ultima_sync) - MARGEM if conexao.ultima_sync else timezone.localdate(agora) - JANELA_PADRAO
    conexao.ultima_tentativa = agora
    try:
        novos = sincronizar(conexao, desde, cliente)
    except PluggyErro as e:
        conexao.status, conexao.erro = conexao.Status.ERRO, str(e)
        novos = None
    except Exception:
        log.exception("Falha inesperada ao sincronizar a conexão %s", conexao.pk)
        conexao.status, conexao.erro = conexao.Status.ERRO, "Algo deu errado ao importar. Tente de novo mais tarde."
        novos = None
    else:
        conexao.status, conexao.erro, conexao.ultima_sync = conexao.Status.OK, "", agora
    conexao.save()
    return novos


def sincronizar_vencidas(agora):
    """Agendador: cada conexão no máximo a cada 6 h (conta tentativa, para erro não virar martelada)."""
    from django.db.models import Q
    from pluggy.models import ConexaoPluggy
    for cx in ConexaoPluggy.objects.filter(Q(ultima_tentativa=None) | Q(ultima_tentativa__lte=agora - INTERVALO)).select_related("dono"):
        atualizar(cx, agora)
