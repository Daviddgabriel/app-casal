# App do casal — desenho (03/12/2026)

Nome do app: **D&D** (escolhido pelo David em 03/12). Repositório: `app-casal`.

## Por quê

Hoje anotações, lembretes, planejamento e contas do casal estão espalhados em vários apps.
O objetivo é **um lugar só**, com **login separado** para cada um. Sucesso = os dois param de abrir os outros apps.

## Objetivos

- Um app web para celular (instalável na tela inicial, PWA), usado por exatamente 2 pessoas.
- Cada registro tem **dono** e **visibilidade**: `pessoal` (só o dono vê), `casal` ou `casa` (os dois veem e editam).
- **Desenvolvimento e testes locais** no PC Debian do David; depois de testado, vai para uma **VPS** (decisão do David, 03/12). Em nenhum momento fica exposto na internet aberta.
- Na VPS, acesso só pela rede privada (Tailscale) numa rede **pessoal** do casal, separada da rede do trabalho.

## Não-objetivos

- Plano comercial de agregador (R$ 1,5–6 mil/mês): inviável; só o caminho gratuito de uso pessoal.
- Cofre de senhas: se quiserem, usar um gerenciador pronto (Bitwarden), não construir.
- App nativo em loja, cadastro público, mais de 2 usuários.
- Importar extrato OFX/CSV: só como plano B, se o Meu Pluggy deixar de ser gratuito.

## Anti-objetivos (falha mesmo funcionando)

- Um ver o conteúdo `pessoal` do outro por qualquer caminho do app (tela, URL digitada, API, admin).
- Dados do casal no git ou em qualquer serviço de terceiros além da VPS e da Pluggy (só leitura bancária, aceita pelo David em 03/12).
- Virar vários apps/vários logins de novo.
- Mexer nas stacks Docker da FKD que rodam no mesmo PC.

## Restrições

- Servidor de desenvolvimento: PC Debian 13 (Python 3.14, Docker 29) — o mesmo PC de trabalho, que já roda stacks da FKD (portas 545xx/546xx). O projeto usa nome de compose próprio, portas próprias, Postgres ligado só em `127.0.0.1`.
- Git: repositório pessoal, `user.email gabrielgalvao10@gmail.com` configurado **só no repo** deste projeto; nunca a conta da empresa. `.env`, backups e dados no `.gitignore`.
- Interface em português do Brasil, valores em R$ (BRL, vírgula decimal), datas dd/mm/aaaa, fuso America/Sao_Paulo (o do PC).
- **Mockup de todas as telas (as 3 fases) aprovado pelo David antes de qualquer implementação** (pedido explícito, 03/12).

## Abordagens consideradas

1. **Django + PostgreSQL (escolhida pelo Claude; o David pediu "logins e banco de dados")** — Django traz login, hash de senha, sessões e ORM prontos; menos código para o mesmo resultado; Postgres em Docker aguenta os dois escrevendo e tem `pg_dump`.
2. Next.js + SQLite/Postgres — stack que o David usa no trabalho, mas login, sessão e controle de acesso teriam de ser montados à mão.
3. Juntar apps prontos auto-hospedados (Actual Budget, Vikunja…) — descartado: vários apps e logins, é o problema atual.
4. Supabase local — descartado: ~10 containers para 2 pessoas.

## Decisões tomadas

**Arquitetura**
- Django (versão estável atual) + PostgreSQL, **tudo em `docker compose`** (app e banco), para subir igual no PC e na VPS com o mesmo arquivo.
- Páginas renderizadas no servidor (templates Django), CSS próprio pensado para celular, JS mínimo (service worker e push).
- Local: gunicorn/runserver em `127.0.0.1`, testes no navegador do PC (push e instalação no celular só testáveis na VPS ou com Tailscale).
- VPS: gunicorn em `127.0.0.1`; `tailscale serve` publica em HTTPS no endereço `*.ts.net` da tailnet pessoal. HTTPS é obrigatório para PWA e notificação. Firewall da VPS sem nenhuma porta do app aberta para a internet.
- Serviços sobem sozinhos com o PC (systemd ou `restart: unless-stopped`).

**Acesso e privacidade**
- 2 usuários criados por comando (`manage.py`), sem tela de cadastro.
- Todo modelo de conteúdo herda uma base com `dono` (FK usuário), `visibilidade` (`pessoal` | `casal` | `casa`), `criado_em`, `atualizado_em`.
- **Uma regra única** no servidor: `visiveis_para(usuario) = dono == usuario OR visibilidade IN (casal, casa)`. Toda listagem, detalhe, edição e exclusão passa por ela; objeto fora dela → 404.
- `pessoal`: só o dono lê/edita. `casal`/`casa`: os dois leem e editam.
- Django admin **não** é montado em URL (o superusuário veria tudo); gestão de usuários só pelo terminal.
- Só o **dono** muda a visibilidade de um item ou o apaga; o outro edita o conteúdo de itens `casal`/`casa` (decisão do Claude, 03/12).
- Lançamento segue a conta: dono e visibilidade vêm da conta. Gasto dividido é visível aos dois, mas o outro não vê a conta de origem. "Paguei" só oferece contas que o usuário vê (decisão do Claude, 03/12).
- Conta vencendo em ≤3 dias: aparece no Início e dispara um push genérico uma vez ("Você tem uma conta vencendo"); não cria registro de lembrete (decisão do Claude, 03/12).
- Quem tem acesso ao PC vê tudo pelo banco direto — aceito, a máquina é dos dois; sem criptografia por usuário.

**Notificações**
- Web Push (VAPID) via service worker. O conteúdo enviado é genérico ("Você tem um lembrete"); o texto só aparece ao abrir o app.
- Um agendador (timer systemd ou loop/cron dentro do container, a cada minuto) envia os lembretes vencidos.
- iPhone só recebe push com o app instalado na tela inicial (iOS 16.4+).

**Backup**
- `pg_dump` diário numa pasta da VPS fora do repo, guardando os últimos 30, e uma cópia puxada para o PC de casa (dado não fica só no provedor). Script de restauração documentado e testado antes da mudança para a VPS.
- Mudança PC → VPS: `pg_dump` no PC, restaurar na VPS, conferir com os dois logins.

## Fases (ordem aprovada pelo David)

**Fase 1 — parar de usar os outros apps**
- **Anotações**: texto livre, título opcional, visibilidade; botão "+" de anotação rápida em toda tela.
- **Lembretes**: título, data/hora, repetição (nenhuma, diária, semanal, mensal), visibilidade; notificação push para o dono (pessoal) ou para os dois (casal/casa); marcar como feito. Em lembrete casal/casa, **um marca "feito" e vale para os dois** (para o aviso dos dois); opção **"precisa dos dois"**: cada um marca a sua parte e só conclui quando os dois marcarem (decisão do David, 03/12).
- **Finanças**:
  - Contas (Nubank, Itaú, carteira…): nome, tipo, saldo inicial, visibilidade.
  - Lançamentos: conta, entrada/saída, valor (Decimal), data, categoria, descrição. Visibilidade herdada da conta.
  - Categorias: lista simples compartilhada pelos dois.
  - **Cartão de crédito** (cada um tem o seu, pessoal): conta do tipo cartão com dia de fechamento e vencimento; a compra conta no mês em que foi feita; pagar a fatura é transferência conta → cartão (não conta duas vezes). Tela de fatura por mês.
  - **Transferência** entre contas: não entra como entrada nem saída no resumo.
  - **Gasto dividido com o casal** (decisão do David, 03/12): no lançamento, "Dividir com o casal" (metade ou outro valor). A conta continua do dono; o outro vê só aquele gasto (descrição, valor, data, categoria, a parte dele) na finança dele e na do casal. Cada um conta só a sua parte nos gastos do mês. Saldo de acerto: "X te deve R$ Y" + botão "Acertar" (registra o acerto).
  - **Extratos automáticos (pedido do David, 03/12)** via **Meu Pluggy** (Open Finance, gratuito para uso pessoal — a confirmar nos termos da Pluggy): cada um conecta os próprios bancos e cartões no site do Meu Pluggy com o próprio consentimento; o app lê contas, saldos, transações e faturas por uma tarefa periódica (e botão "atualizar"). Conexão e tudo que vem dela é **pessoal** do dono. Transação importada não se repete (id da Pluggy); categoria sugerida pela Pluggy e editável; dá para marcar "dividir" depois. Lançamento manual continua (dinheiro, carteira). Consentimento vence (Open Finance: até 12 meses): o app avisa para reconectar. Chaves da Pluggy só no `.env` da VPS. **Decisão do David (03/12, noite): o servidor fica neste PC por enquanto (VPS adiada); o PC é dele, e ele aceita o banco real aqui.** Entra no fim da Fase 1, depois das finanças manuais funcionando.
  - Resumo do mês em três abas: **Minhas**, **Casal** e **Casa** — casa com total próprio, separado do casal (decisão do David, 03/12); casal e casa visíveis aos dois.
- **Contas a pagar**: descrição, valor, vencimento, recorrência mensal opcional, visibilidade (pessoal/casal/casa), "paguei" (registra data; opcionalmente gera o lançamento de saída numa conta). Vencendo em ≤3 dias aparece no Início e gera lembrete.
- **Início**: hoje (lembretes do dia, contas vencendo, saldo do mês) e atalhos para as áreas.

**Fase 2 — planejar**: metas (pessoais e do casal, com progresso), projetos, planos para o futuro, investimentos (lançados à mão), compromissos/agenda.

**Fase 3 — o resto**: evolução dos estudos, rotina fitness (pessoal e casal), hobbies/coisas para fazer, viagens com prós e contras e decisão a dois.

## Verificação mínima

- Teste automatizado de privacidade: com usuários A e B, B não consegue listar, abrir, editar nem excluir item `pessoal` de A por nenhuma URL; ambos veem e editam `casal`/`casa`. Roda para cada modelo novo.
- Teste do cálculo de saldo do mês.

## Deixado para o construtor

- Estrutura de apps Django, nomes de modelos/URLs, CSS.
- Biblioteca de push (ex.: `pywebpush`) e forma do agendador.
- Portas (evitar 545xx/546xx), nome do compose, pasta de backup.
- Visual: segue o mockup aprovado em 03/12: https://claude.ai/artifact/3fiqdo5CHLtfG57umeEWPN (gerador em `mockup/gen.py`, com o CSS base).
