# Fase 2 — planejar (03/12/2026)

Complementa `2026-12-03-app-casal-design.md` (vale tudo de lá: dono + visibilidade, regra única de acesso, 404, testes de privacidade por modelo, pt-BR, R$, tema claro/escuro). Telas: mockup aprovado (grupo "Fase 2 · planejar" em `mockup/gen.py`). David pediu "pode começar a fase 2" em 03/12.

## Por quê

A Fase 1 tirou o dia a dia dos outros apps. A Fase 2 é para o casal **planejar** no mesmo lugar: o que querem alcançar (metas), o que estão fazendo (projetos), onde querem chegar (futuro), quanto têm guardado (investimentos) e quando (agenda).

## Ordem de construção (chamada do Claude)

Agenda → Metas → Investimentos → Projetos → Futuro. Agenda primeiro porque é a que tira mais um app do celular (calendário); Futuro por último porque só liga metas e projetos.

## Decisões (todas chamadas do Claude, salvo indicação; o David pode corrigir)

**Agenda**
- Compromisso: título, data, hora (opcional = dia inteiro), local (opcional), visibilidade, "quem vai" (eu / ela / os dois; só em casal/casa).
- Aviso opcional (na hora, 15 min, 1 h, 1 dia antes): reaproveita o agendador e o push genérico dos lembretes ("Você tem um compromisso"), para o dono (pessoal) ou os dois (casal/casa).
- Tela: faixa da semana (7 dias, setas para semana anterior/seguinte) + lista dos dias com compromisso; Início ganha os compromissos de hoje no card "Hoje".
- Sem repetição.
- **Google Agenda (pedido do David, 03/12: "usamos a agenda do google, quero que apareça lá também")**: só ida, D&D → Google. Cada um conecta a própria conta Google (OAuth, uma vez); o app cria uma agenda secundária "D&D" na conta e só mexe nela (escopo `calendar.app.created`). Pessoal → agenda do dono; casal/casa → agenda de quem vai. Criar/editar/apagar no D&D reflete no Google pelo worker (até ~1 min), com o aviso escolhido virando lembrete do próprio Google. O que é criado direto no Google não volta para o D&D. Título, horário e local passam a ficar no Google: terceiro serviço com dados do casal, aceito pelo David. Credencial OAuth (Google Cloud, grátis) criada pelo David; chaves no `.env`.

**Metas**
- Meta: título, alvo numérico, unidade (livros, km, aulas, R$…), valor atual, prazo (opcional), visibilidade. Progresso = atual ÷ alvo.
- Atualizar progresso: botão "+ / definir valor" na própria meta. Meta concluída vai para "Concluídas".
- Meta em R$ pode ser **ligada a investimentos** (um ou mais): o valor atual passa a ser a soma do valor atual deles, só leitura.

**Investimentos** (lançados à mão, como no desenho original)
- Investimento: nome, tipo (renda fixa, renda variável, reserva, outro), valor atual, visibilidade.
- Aporte/resgate: data, valor, quem fez; soma/subtrai do valor atual. "Atualizar valor" corrige o valor atual (rendimento) sem virar aporte.
- Tela: patrimônio por aba (Meus / Casal), "onde está" com barra proporcional, últimos aportes, "aportado no mês".
- Aporte **não** mexe nas finanças (não é despesa do mês). Ligar a uma conta fica para depois.

**Projetos**
- Projeto: título, situação (Ideia, Em andamento, Pausado, Concluído), visibilidade, etapas (lista com marcar feito e reordenar não — ordem de criação).
- Próximo passo = primeira etapa não feita. Progresso = feitas ÷ total.

**Futuro**
- Plano: título, ano, descrição curta, visibilidade, meta ligada (opcional), projeto ligado (opcional). Tela agrupada por ano, mostrando o andamento da meta/projeto ligados.
- "Criar meta / projeto a partir do plano": botão que abre o formulário já ligado.

**Comum a todas**
- Mesmas abas e regras: pessoal só o dono; casal/casa os dois veem e editam; só o dono apaga e muda visibilidade.
- Menu "Tudo": os cartões "em breve" de Metas, Projetos, Futuro, Investimentos e Agenda viram links.

## Não-objetivos

Gráficos de evolução, cotação automática de investimentos, repetição de compromissos, trazer do Google para o D&D, anexos (fotos) fora das anotações.

## Verificação

Cada modelo novo entra no teste de privacidade (PrivacidadeMixin). Testes de cálculo: progresso de meta (inclusive ligada a investimentos), patrimônio e aportado no mês, próximo passo do projeto, aviso da agenda disparado uma vez.
