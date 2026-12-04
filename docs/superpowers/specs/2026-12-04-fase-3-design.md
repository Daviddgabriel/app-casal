# Fase 3 — o resto (04/12/2026)

Complementa `2026-12-03-app-casal-design.md` e segue as regras da Fase 2 (`2026-12-03-fase-2-design.md`): dono + visibilidade, regra única de acesso, 404, teste de privacidade por modelo, pt-BR, R$, tema claro/escuro. Telas: grupo "Fase 3 · o resto da vida" em `mockup/gen.py` (já aprovado). David aprovou esta proposta em 04/12 ("pode escrever").

## Por quê

Tirar do papel e de outros apps o que sobra da vida do casal: o que cada um estuda, a rotina de treinos, as vontades de fazer coisas juntos e as viagens que estão decidindo.

## Ordem (chamada do Claude)

Estudos → Fitness → Desejos e hobbies → Viagens. Viagens por último porque reaproveita os votos de Desejos e liga a metas.

## Decisões (chamadas do Claude, aprovadas pelo David em 04/12)

**Estudos** — sempre pessoal (o formulário não oferece visibilidade).
- Estudo: título, alvo (opcional) e unidade (h, aulas, capítulos…), quanto já fez, próximo passo (texto).
- "+ Sessão": data e minutos estudados.
- Quando a unidade é "h", o progresso vem das sessões (soma das horas); nas outras unidades o progresso é manual, com "+" e "definir" como nas metas.
- Tela: quadrinho das últimas 5 semanas (dias com estudo, mais forte quanto mais tempo), dias estudados, horas desta semana, progresso de cada estudo.

**Fitness** — abas Minha (meus treinos + os do casal) e Casal (casal/casa).
- Treino: data, descrição, km (opcional), feito (marcar).
- Semana seg–dom com setas; resumo "N de M treinos" e km da semana.
- "Repetir a rotina da semana passada": copia os treinos **do próprio usuário** da semana anterior para os mesmos dias da semana mostrada, desmarcados, sem duplicar o que já existe igual.
- Peso: registro com data e kg, só do dono (nunca aparece para o outro); mostra o último e a diferença para o anterior.

**Desejos e hobbies** — sempre do casal.
- Ideia: título, descrição curta, custo aproximado (opcional); cada um marca "quero".
- Situação: Ideias → Decididas → Feitas. "Decidir" só aparece quando os dois querem.

**Viagens** — sempre do casal.
- Viagem: destino, descrição curta, dias, melhor época, custo estimado, meta em R$ ligada (opcional, só metas do casal/casa); cada um marca "quero".
- Prós e contras: texto e quem escreveu; quem escreveu ou o dono da viagem apaga.
- "Guardado" = valor atual da meta ligada.
- Situação: Ideias → Decididas ("Decidir: vamos", só quando os dois querem) → Feitas.

**Comum**: só o dono apaga; Desejos/Viagens/Estudos não mostram o campo visibilidade. Menu "Tudo": Estudos, Fitness, Fitness a dois, Desejos e hobbies e Viagens viram links.

## Não-objetivos

Gráficos de evolução, integração com relógio/Strava, transformar ideia decidida direto em projeto/meta, rotina que se repete sozinha.

## Verificação

Teste de privacidade para cada modelo (inclusive Peso, só do dono). Testes de cálculo: horas e quadrinho dos estudos, "N de M" e km da semana, repetir semana sem duplicar, votos/decidir só com os dois, guardado da viagem sem vazar meta pessoal.
