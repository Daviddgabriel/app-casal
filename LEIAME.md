# D&D — app do casal

## Primeira vez
```
cp .env.example .env        # preencha DJANGO_SECRET_KEY e POSTGRES_PASSWORD
docker compose up -d --build
docker compose exec web python manage.py criar_usuario <login> <nome>   # rode 2 vezes, um por pessoa
docker compose run --rm web python manage.py gerar_vapid               # cole as 2 linhas no .env, com VAPID_EMAIL=seu@email (com ou sem mailto:)
docker compose up -d                                                    # para ler o .env novo
```
As tabelas são criadas sozinhas ao subir (`migrate` roda no início do `web`).

## Dia a dia
Abra http://127.0.0.1:8090 (só acessível neste computador).

## Testes
`docker compose run --rm web python manage.py test`

## Backup e restauração
- `./scripts/backup.sh` grava `backups/app-casal-AAAA-MM-DD.dump` (banco) e `…-fotos.tar.gz` (pasta `media/`, fotos das anotações) e guarda os 30 últimos de cada. O restaurar repõe as fotos junto quando acha o `-fotos.tar.gz` do mesmo dia.
- Antes de restaurar: `docker compose stop web worker`. Depois: `./scripts/restaurar.sh backups/arquivo.dump` (faz um backup de segurança, pede que você digite RESTAURAR e substitui os dados atuais). Depois: `docker compose start web worker`.
- Copie a pasta `backups/` para outro lugar de vez em quando.

## Pluggy (só sandbox, sem banco real)
1. Conta em dashboard.pluggy.ai, crie uma Application e copie Client ID e Client Secret para `PLUGGY_CLIENT_ID` / `PLUGGY_CLIENT_SECRET` no `.env`; `docker compose up -d`.
2. Applications > app > Demo > Connect Account > conector Sandbox. Copie o id do item em Connected Items.
3. Em /financas/conexoes/ cole o id e clique Adicionar (já sincroniza), ou `docker compose run --rm web python manage.py sincronizar_pluggy`.
4. Confira contas e lançamentos em Finanças; no cartão, o sinal e as categorias.

## Google Agenda (só ida: D&D -> Google)
1. console.cloud.google.com: crie um projeto e ative a **Google Calendar API**.
2. Tela de consentimento OAuth: tipo **Externo**, em "Usuários de teste" coloque os dois e-mails.
3. Credenciais > Criar credenciais > ID do cliente OAuth > **Aplicativo da Web**. Em "URIs de redirecionamento autorizados" adicione só `http://localhost:8090/agenda/google/retorno/` e, quando o domínio estiver no ar, `https://dd.galvao.app.br/agenda/google/retorno/` (o Google só aceita http em localhost; IP da rede não serve). Até o domínio existir, conecte pelo navegador do PC em `http://localhost:8090`: cada pessoa entra no D&D com o próprio usuário ali e conecta o próprio Google.
4. Copie o ID e o segredo para `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` no `.env`; `docker compose up -d`.
5. Em Tudo > Google Agenda, cada pessoa clica em Conectar. Os compromissos de quem vai passam para a agenda "D&D" do Google em até 1 minuto. Em modo de teste o Google pede para reconectar a cada 7 dias.
6. "Desconectar" deixa a agenda "D&D" e os eventos antigos no seu Google (apague lá se quiser). Enquanto uma conta mostrar "reconectar", a agenda dela não é atualizada (nem remoções).

## Pendências para o David
- **Push no navegador:** em Início, clique "Ativar avisos neste aparelho"; crie um lembrete para daqui a 2 minutos; a notificação deve mostrar só o texto genérico ("Você tem um lembrete"). Depois entre como a outra pessoa no mesmo navegador e confirme que o aparelho passa a receber os avisos dela.
- **Sandbox da Pluggy:** conferir o nome da categoria "Credit card payment" via `GET /categories` e o sinal dos valores em contas BANK.
- Quem abrir o painel da Pluggy vê as conexões das duas pessoas.
