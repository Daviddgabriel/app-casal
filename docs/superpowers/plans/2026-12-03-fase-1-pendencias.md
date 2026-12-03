# Fase 1 — pendências e decisões (registro da execução, 03/12/2026)

Copiado do ledger da execução. Itens 'minor (deferred)' são candidatos para o plano da VPS / Fase 2.

```
- Ruling: T1 skips git init/identity and the docs commit — done by controller — cost if wrong: none.
- Ruling: T1 compose has only `db` and `web`; `worker` service is added in T12 — avoids crash-loop — cost: T12 edits compose.yaml.
- Ruling: T2 adds a minimal login-required `/` view (placeholder "Início"), T4 styles it, T12 fills it — cost: trivial.
- Ruling: PrivacidadeMixin also requires `url_apagar(obj) -> str` — plan's own test uses it — cost: none.
- Ruling: T3 tests acesso functions with a test-only concrete model via `django.test.utils.isolate_apps` + `connection.schema_editor().create_model`; the mixin is first exercised for real in T5 — cost: mixin bugs surface in T5.
Task 3: minor (deferred): mixin 404 test passes with empty urls_do_objeto (add assertTrue(urls))
Task 3: minor (deferred): test_so_o_dono_apaga should also assert obj still exists
Task 3: minor (deferred): mixin lacks "owner sees own pessoal in list" counterpart
Task 3: minor (deferred): test_acesso setUpClass should register cleanup via addClassCleanup right after item_model()
Task 3: minor (deferred): testes_privacidade.py name matches test discovery pattern
Task 3: minor (deferred): mixin now requires obj.delete() to work on criar() result (PROTECT relations would break it)
Ruling: T4 links to Fase 1 areas not yet built use literal paths (/notas/, /lembretes/, /financas/, /contas/) not {% url %} — routes appear in T5–T11 — cost: later tasks may switch to {% url %}.
Ruling: NOME_APP default must be "[Nome do app]" (spec: name not chosen) — implementer invented "Casa de Nós" — cost: none.
Ruling: add whitenoise to serve static under gunicorn — app unstyled otherwise; one small standard dep — cost: one dependency.
Ruling: self-host Manrope (woff2 in core/static, OFL) instead of Google Fonts link — anti-goal: no third parties beyond VPS+Pluggy (Google would see every visit) — cost: ~100KB in repo.
Ruling: app name = "D&D" (David, 03/12) — NOME_APP default changes from "[Nome do app]" to "D&D"; carried into Task 5 dispatch (no controller code edits) — cost: none.
Task 4: review c292425..2ebb4f5 — Needs fixes. Ruling: Important 1 (SW never registered) assigned to Task 12 — plan puts push.js there; installability doesn't need it now — cost: no SW until T12.
Task 4: minor (deferred): brl uses ROUND_HALF_EVEN, None crashes, tiny negative shows "− R$ 0,00", no tests ≥1M/zero
Task 4: minor (deferred): empty first_name → blank tile/greeting; fall back to username
Task 4: minor (deferred): /entrar/ no rate limiting (VPS plan)
Task 4: minor (deferred): entrar.html duplicates base head; tudo.html repeats card markup ~20x
Task 5: minor (deferred): _abas.html links drop ?q= when switching tabs
Task 5: minor (deferred): notas lista passes unused form in context
Task 5: minor (deferred): no explicit test that ?q= doesn't surface other's pessoal (holds by construction)
Task 5: minor (deferred): untitled nota renders empty <b>
Task 6: minor (deferred): monthly clamp not anchored to original day (31→28→28)
Task 6: minor (deferred): proxima advances one period only — overdue repeating lembrete reappears as Atrasados after marking (worth fixing before release)
Task 6: minor (deferred): marking concluded non-repeating overwrites concluido_em; non-atomic parts check
Task 6: minor (deferred): empty first_name renders " feito, falta "
Task 7: Ruling: lançamento visibility single rule (load-bearing for T9/T10) — lancamentos_visiveis = conta visible OR conta_destino visible OR has divisão (T9); templates show the other conta's name only if visible to viewer; edit/delete still require both contas visible (_do_usuario). Carry into T9 dispatch — cost: one helper change in T9.
Task 7: minor (deferred): ContaForm/NotaForm visibilidade required=False lets POST "" save empty (fails closed) — add clean_visibilidade fallback
Task 7: minor (deferred → carry to T13): no DB CheckConstraints for valor>0 and destino rules; Pluggy import writes via ORM
Task 7: minor (deferred): test_transferencia_para_conta_pessoal_do_outro_recusada doesn't assert status/form error
Task 7: minor (deferred): skipped "+ nova" categoria chip (categorias seeded)
Task 7: product note: B can move a casal lançamento into B's own pessoal conta (not a leak) — mention to David at the end
Task 8: minor (deferred): hide "Pagar fatura" when total <= 0
Task 8: minor (deferred): stringformat:'.2f' on Decimal goes via float in cartao.html
Task 8: minor (deferred): prev/next tabs at year extremes silently fall back to current fatura
Ruling: T9 shows divided expenses + acerto on /financas/ in a minimal "Divididas com o casal" block (the tabs/summary come in T10); `?aba=casal` may be ignored until T10 — brief test asserts content on /financas/?aba=casal, which still works — cost: T10 re-homes the block.
Task 9: minor (deferred): nome_conta filter re-implements access rule instead of core.acesso predicate (drift risk)
Task 9: minor (deferred): concurrent Acertar POSTs can double-settle; settles click-time saldo, not displayed
Task 9: minor (deferred): outro() None + saldo != 0 → IntegrityError 500
Task 9: minor (deferred): divididas block lacks per-item "pago por"
Task 9: minor (deferred): field `dividir` shadows imported function name
Task 9: forward risk for T10: lancamentos_visiveis returns rows whose conta may be invisible to viewer; resumo must not total A's pessoal transfers into B's figures; add test for transfer A-pessoal→casal not naming A's conta.
Ruling: half-split formula duplicated 3x (calculo.py dividir, forms.py initial + clean) — load-bearing (money) — T10 extracts `calculo.metade(valor) -> Decimal` and uses it in all three — cost: tiny.
Ruling: T10 resumo "minhas" applies divisão adjustments only for divided lançamentos on PESSOAL contas (divided on casal/casa contas already count in those tabs) — spec silent — cost: edge case only.
Ruling: divididas count in casal/casa tabs ONLY when the divided lançamento's conta is pessoal (by Divisao.area); a divided lançamento on a casal/casa conta counts only in its conta's tab, area ignored — avoids double count across tabs, mirrors the "minhas" rule — cost: area meaningless on shared contas.
Ruling: accept test edits (T8 test contas pessoal; ContaPrivacidade fetches ?aba=<vis>) — required by tabbed screen — cost: none.
Ruling: acerto balance all-time, divididas list per selected month — matches mockup — cost: none.
Task 10: minor (deferred): test_cartao_mostra_fatura_e_link uses date.today() vs view localdate → flaky 21h–24h on boundary days
Task 10: minor (deferred): resumo_mes extra filter lacks explicit tipo=SAIDA; docstring vs visiveis() coherence
Task 11: minor (deferred, RECURRING in notas/financas/contas_pagar): visibilidade required=False lets POST "" store empty value — fix centrally (core form mixin / clean_visibilidade) before release
Task 11: minor (deferred): no test that Paguei select omits other's pessoal conta name
Task 11: minor (deferred): PagueiForm queryset Conta.objects.all() → existence oracle (400 vs 404)
Task 11: minor (deferred): recurring day drift 31→28→28; editing valor of paid conta doesn't update its lançamento
Ruling: T12 Step 5 (manual browser push check) cannot be done by a subagent — implementer verifies with compose up + curl on /, /push/inscrever/ and a one-shot `agendador --uma-vez` run with a fake subscription mocked; real browser check moves to T14's manual conference — cost: push UX unverified until T14.
Carry to T14: migrations aren't applied automatically (worker looped on missing tables) — LEIAME must include `migrate`, or web/worker start runs migrate.
Task 12: minor (deferred): payload via f-string → json.dumps; inactive dono still pushed; precisa_dos_dois partner already done still notified; "mes" via split of data_longa; vacuous assertNotIn("Segredo"); /push/remover/ unused (logout doesn't unsubscribe)
Task 12: minor (deferred): claim-then-all-sends-fail loses that notification (accepted trade-off)
Task 12: minor (deferred): endpoint hostname allows IP literals/localhost/internal names (https-only); allowlist of push services would close it — revisit in VPS plan
Ruling: T13 Step 5 (create Pluggy developer account + connect sandbox) needs David's credentials — implementer does Step 0 research + mocked tests only; real sandbox check is handed to David at the end — cost: integration unverified against real API until David connects.
Ruling: card payments — CREDIT negatives with Pluggy card-payment category are skipped; BANK card-payment debits become transferência to the conexão's single imported cartão, skipped if not uniquely resolvable (bank saldo still matches via saldo_inicial recompute) — protects reports from double count — cost: unresolved payments invisible in lists.
Ruling: Divisao on re-sync — scale parte_outro proportionally (ROUND_DOWN, keep 0<parte<=valor); if transaction stops being saída, delete Divisao AND record a pt-BR notice on the conexão — never silent — cost: one notice field.
Ruling: saldo_inicial read-only in ContaForm for contas with pluggy_id, with "O saldo segue o banco" note.
Ruling: include minors neutral "já adicionada" message and auth error wording only on 401/403 (privacy/clarity, same files).
Task 13: minor (deferred): Pluggy sync inside 60 s agendador loop can delay pushes; Adicionar race → 500; migration 0004 needs dev data check before migrate
Task 13: minor (deferred): dispensar-avisos endpoint untested; pre-fix CREDIT payment rows never re-updated; user-converted divided saída gets "mudou no banco" aviso
Task 13: OPEN for David (sandbox): confirm card-payment category name via GET /categories; BANK amount sign
Ruling: T14 — web service runs `migrate --noinput` before gunicorn (worker keeps retrying until tables exist); implementer generates VAPID keys into local .env with gerar_vapid; Step 4 two-login check done as (a) an automated cross-app privacy smoke test in core/tests and (b) a curl session smoke against running compose with two TEMPORARY users (generic names, deleted afterwards); the real-browser push check and real users are for David — cost: browser UX verified by David.
Ruling: include restaurar.sh safety backup before --clean (data-loss prevention) + LEIAME note to stop web/worker during restore — cost: tiny.
Task 14: minor (deferred): privacy geral test doesn't assert the acerto line for B
Task 14: fix round 1/5 (2 addressed, 1 new open: safety-backup rotation can delete the 30th-newest restore file; commits 728f2aa..6917214). Ruling: also validate dump with pg_restore -l before wiping (data-loss prevention).
Task 14: minor (deferred): "não é um backup válido" also shown when db container is down
Ruling: dividir allowed only on PESSOAL contas (form clean) AND saldo_acerto/divididas list filter conta__visibilidade="pessoal" — spec: divided = "a conta continua do dono" — cost: can't split on shared contas (they're already shared).
Ruling: saldo_contas excludes tipo=cartao (dark card = money available; cartão shows fatura aberta instead) — avoids depending on unverified CREDIT balance sign — cost: cartão's own saldo on its conta page may still drift until sandbox check.
Ruling: include restaurar.sh --single-transaction --exit-on-error (data integrity) and lock imported Pluggy contas to pessoal (spec: "tudo que vem dela é pessoal").
Final fix wave: re-review clean (commits 0de0201..fd0fe8b). Deferred: .dockerignore patterns top-level only (**/ for __pycache__/*.dump); owner can flip a pessoal conta with divisões to casal (debt drops out); proxima loop guard for invalid repeticao.
```
