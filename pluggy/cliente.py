"""Cliente mínimo da API da Pluggy. Pesquisa feita em 2026-12-03, só em fontes oficiais.

(a) Uso pessoal é GRÁTIS: "Personal use with Meu Pluggy" (https://docs.pluggy.ai/en/docs/guides/meu-pluggy-personal-use)
    diz que é gratuito, sem due diligence, "não expira com o trial", até 5 conexões, só uso pessoal (sem uso comercial).
    https://www.pluggy.ai/pricing confirma "gratuitamente via conector MeuPluggy". README: https://github.com/pluggyai/meu-pluggy
    Limites: o Meu Pluggy atualiza os dados a cada 24 h e o item não pode ser atualizado à mão; GET /v2/items não existe
    para contas Meu Pluggy (não dá para listar itens).
(b) item_id: meu.pluggy.ai conecta o banco; no Dashboard da Pluggy (conta de desenvolvedor, com o mesmo login) cria-se uma
    Application, abre-se Applications > app > Demo > Connect Account > conector MeuPluggy (uma vez por banco). O id do item
    aparece em Demo > Connected Items: é ele que o usuário cola na tela de conexões. client_id/client_secret vêm da Application
    (o secret aparece uma vez). Para testar sem banco real, a mesma Demo oferece o conector Sandbox (dados falsos).
(c) Endpoints (base https://api.pluggy.ai, cabeçalho X-API-KEY; tempo de vida da apiKey não documentado, por isso reautentica em 401/403):
    - POST /auth {clientId, clientSecret} -> {apiKey}                    https://docs.pluggy.ai/reference/auth-create
    - GET /items/{id} -> status, executionStatus, lastUpdatedAt, consentExpiresAt, error{code,message}
                                                                          https://docs.pluggy.ai/reference/items-retrieve
      Consentimento do Meu Pluggy dura 1 ano; ao vencer: status LOGIN_ERROR, error.code USER_AUTHORIZATION_EXPIRED e as
      leituras voltam vazias; só renova repetindo o passo da Demo (a API não renova).
    - GET /accounts?itemId= (page/pageSize<=500) -> results[]: id, type BANK|CREDIT, subtype, number, name, marketingName,
      balance, currencyCode; creditData{balanceCloseDate, balanceDueDate, creditLimit...} só em CREDIT
                                                                          https://docs.pluggy.ai/reference/accounts-list
    - GET /transactions (paginado por página) está DEPRECADO e sai em 2026-12-31. Usamos GET /v2/transactions
      ?accountId=&dateFrom=yyyy-mm-dd (paginação por cursor: resposta traz `next` = query string pronta, null no fim)
      -> results[]: id, date, amount, description, descriptionRaw, category (texto em inglês, ex. "Groceries"; exige plano
      Pro do categorizador, por isso pode vir null), categoryId, type DEBIT|CREDIT.
                                                                          https://docs.pluggy.ai/reference/transactions-list-by-cursor
    - Pagamento de fatura: a doc de categorias (https://docs.pluggy.ai/docs/transaction-categories) lista "Credit card payment"
      dentro de "Transfers" (id 05000000), SEM publicar o id da subcategoria; por isso o código casa pelo NOME
      ("credit card payment", ou a tradução em pt). Conferir o id/tradução reais com GET /categories no sandbox.
    - GET /categories -> results[]: id, description, descriptionTranslated (pt), parentId.
                                                                          https://docs.pluggy.ai/reference/categories-list
    Sinal do amount (https://docs.pluggy.ai/docs/transactions): em CARTÃO DE CRÉDITO a compra é POSITIVA e pagamento/estorno
    é NEGATIVO (o oposto da conta bancária, onde a saída é negativa; a doc não define o sinal de BANK, assumido assim).
Segredos: client_id/secret vêm de settings (.env); nada de apiKey ou segredo em log nem em mensagem de erro.
"""
import requests

BASE = "https://api.pluggy.ai"
TIMEOUT = 20


class PluggyErro(Exception):
    """A mensagem já vem em português e é segura para mostrar ao usuário."""


class Pluggy:
    def __init__(self, client_id, client_secret):
        self.client_id, self.client_secret, self._key = client_id, client_secret, None

    def _enviar(self, metodo, url, **kw):
        try:
            return requests.request(metodo, url, headers={"X-API-KEY": self._key or ""}, timeout=TIMEOUT, **kw)
        except requests.RequestException:
            raise PluggyErro("Não consegui falar com a Pluggy. Tente de novo mais tarde.") from None

    def _autenticar(self):
        if not (self.client_id and self.client_secret):
            raise PluggyErro("As chaves da Pluggy não estão configuradas (PLUGGY_CLIENT_ID e PLUGGY_CLIENT_SECRET).")
        try:
            r = requests.post(f"{BASE}/auth", json={"clientId": self.client_id, "clientSecret": self.client_secret},
                              timeout=TIMEOUT)
        except requests.RequestException:
            raise PluggyErro("Não consegui falar com a Pluggy. Tente de novo mais tarde.") from None
        if r.status_code in (401, 403):
            raise PluggyErro("A Pluggy recusou as chaves. Confira PLUGGY_CLIENT_ID e PLUGGY_CLIENT_SECRET.")
        if r.status_code != 200:
            raise PluggyErro(f"A Pluggy respondeu com erro ({r.status_code}). Tente de novo mais tarde.")
        self._key = r.json()["apiKey"]

    def _get(self, caminho, params=None):
        if not self._key:
            self._autenticar()
        r = self._enviar("GET", BASE + caminho, params=params)
        if r.status_code in (401, 403):  # apiKey vencida: autentica de novo uma vez
            self._autenticar()
            r = self._enviar("GET", BASE + caminho, params=params)
        if r.status_code == 404:
            raise PluggyErro("A Pluggy não encontrou essa conexão. Confira o código do item.")
        if r.status_code != 200:
            raise PluggyErro(f"A Pluggy respondeu com erro ({r.status_code}). Tente de novo mais tarde.")
        return r.json()

    def item(self, item_id):
        return self._get(f"/items/{item_id}")

    def contas(self, item_id):
        return self._get("/accounts", {"itemId": item_id, "pageSize": 500})["results"]  # <= 500 contas por item

    def transacoes(self, account_id, desde):
        saida, caminho, params = [], "/v2/transactions", {"accountId": account_id, "dateFrom": desde.isoformat()}
        while True:
            d = self._get(caminho, params)
            saida += d["results"]
            if not d.get("next"):
                return saida
            caminho, params = "/v2/transactions" + d["next"], None  # `next` já é a query string pronta
