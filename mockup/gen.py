import json, os, sys
from datetime import datetime, timezone

ROOT = sys.argv[1]
P = os.path.join(ROOT, "project")

CSS = """body{margin:0}
a{color:#1F4FA8}
.s{width:390px;height:844px;background:#F7F6F3;font-family:Manrope,system-ui,sans-serif;color:#1C1B22;display:flex;flex-direction:column;overflow:hidden;font-size:14px;line-height:1.4}
.top{padding:22px 20px 10px;display:flex;align-items:flex-end;justify-content:space-between;gap:12px}
.h1{font-size:26px;font-weight:800;margin:0;letter-spacing:-.02em;line-height:1.1}
.sub{font-size:13px;color:#5E5B66;margin:4px 0 0}
.body{flex:1;overflow:hidden;padding:4px 16px 14px;display:flex;flex-direction:column;gap:10px}
.card{background:#fff;border-radius:16px;padding:14px;border:1px solid #E7E4DE;display:flex;flex-direction:column;gap:10px}
.ct{font-size:13px;font-weight:800;margin:0;display:flex;justify-content:space-between;align-items:center}
.tag{font-size:11px;font-weight:700;padding:3px 8px;border-radius:99px;white-space:nowrap}
.p{background:#E3ECFB;color:#1F4FA8}.c{background:#FBE3E6;color:#9E2138}.k{background:#FBF0D9;color:#6E4A00}.j{background:#ECE7F8;color:#4B3596}
.seg{display:flex;background:#ECEAE5;border-radius:12px;padding:4px;gap:4px}
.seg a{flex:1;text-align:center;padding:9px 4px;border-radius:9px;font-size:13px;font-weight:700;color:#5E5B66;text-decoration:none}
.seg a.on{background:#fff;color:#1C1B22}
.nav{display:flex;justify-content:space-around;align-items:center;background:#fff;border-top:1px solid #E7E4DE;padding:6px 6px 18px}
.nav a{display:flex;flex-direction:column;align-items:center;gap:2px;font-size:11px;font-weight:700;color:#5E5B66;text-decoration:none;min-width:58px;min-height:46px;justify-content:center}
.nav a.on{color:#1C1B22}
.fab{width:50px;height:50px;border-radius:50%;background:#1C1B22;color:#fff;display:flex;align-items:center;justify-content:center}
.row{display:flex;align-items:center;gap:10px}
.sp{flex:1;min-width:0}
.amt{font-variant-numeric:tabular-nums;font-weight:800;white-space:nowrap}
.mut{color:#5E5B66;font-size:12px}
.li{display:flex;align-items:center;gap:10px;padding:2px 0}
.li+.li{border-top:1px solid #F0EEE9;padding-top:10px}
.bar{height:8px;background:#ECEAE5;border-radius:9px;overflow:hidden}
.bar i{display:block;height:100%;border-radius:9px}
.av{width:24px;height:24px;border-radius:50%;font-size:11px;font-weight:800;display:inline-flex;align-items:center;justify-content:center;color:#fff;flex:none}
.d{background:#2F6BD8}.e{background:#B8334B}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 16px;border-radius:12px;background:#1C1B22;color:#fff;font-weight:800;font-size:14px;text-decoration:none;border:0;font-family:inherit}
.btn2{background:#fff;color:#1C1B22;border:1px solid #D9D5CD}
.chk{width:22px;height:22px;border-radius:50%;border:2px solid #B9B5AD;flex:none;background:#fff}
.chk.ok{background:#1C1B22;border-color:#1C1B22}
.in{width:100%;box-sizing:border-box;font:16px Manrope,system-ui,sans-serif;padding:12px;border:1px solid #D9D5CD;border-radius:12px;background:#fff;color:#1C1B22}
.lbl{font-size:12px;font-weight:700;color:#5E5B66;display:block;margin-bottom:4px}
.back{font-size:13px;font-weight:700;text-decoration:none;color:#5E5B66}
.pos{color:#1E7A46}.neg{color:#9E2138}"""

I = {
 "home": '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"></path>',
 "wallet": '<rect x="3" y="6" width="18" height="14" rx="3"></rect><path d="M16 13h2M3 10h18"></path>',
 "bell": '<path d="M6 16v-5a6 6 0 0 1 12 0v5l2 2H4z"></path><path d="M10 21h4"></path>',
 "grid": '<rect x="4" y="4" width="7" height="7" rx="2"></rect><rect x="13" y="4" width="7" height="7" rx="2"></rect><rect x="4" y="13" width="7" height="7" rx="2"></rect><rect x="13" y="13" width="7" height="7" rx="2"></rect>',
 "plus": '<path d="M12 5v14M5 12h14"></path>',
 "search": '<circle cx="11" cy="11" r="6"></circle><path d="M20 20l-4.5-4.5"></path>',
 "repeat": '<path d="M4 12a7 7 0 0 1 12-5l2 2M20 12a7 7 0 0 1-12 5l-2-2"></path><path d="M18 4v5h-5M6 20v-5h5"></path>',
}

def ic(n, s=22):
    return f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{I[n]}</svg>'

def nav(on):
    items = [("Inicio", "home", "Início"), ("Financas", "wallet", "Finanças"), None, ("Lembretes", "bell", "Lembretes"), ("Menu", "grid", "Tudo")]
    out = []
    for it in items:
        if it is None:
            out.append(f'<a href="Anotacoes.dc.html" aria-label="Nova anotação"><span class="fab">{ic("plus", 24)}</span></a>')
            continue
        f, i, t = it
        cls = ' class="on"' if f == on else ''
        out.append(f'<a href="{f}.dc.html"{cls}>{ic(i)}<span>{t}</span></a>')
    return '<nav class="nav">' + ''.join(out) + '</nav>'

def seg(opts, on):
    return '<div class="seg">' + ''.join(f'<a href="#"{" class=\"on\"" if o == on else ""}>{o}</a>' for o in opts) + '</div>'

TAG = {"Minha": "p", "Meu": "p", "Pessoal": "p", "Casal": "c", "Casa": "k", "Juntos": "j"}
def tag(t):
    return f'<span class="tag {TAG.get(t, "j")}">{t}</span>'

def bar(pct, color):
    return f'<div class="bar"><i style="width:{pct}%;background:{color}"></i></div>'

def page(title, inner, navon=None):
    n = nav(navon) if navon is not None else ''
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700;800&amp;display=swap">
<style>
{CSS}
</style>
</helmet>
<div class="s">
{inner}
{n}
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":390,"height":844}}}}'>
class Component extends DCLogic {{
renderVals() {{ return {{}}; }}
}}
</script>
</body>
</html>
"""

def top(h, sub="", right=""):
    s = f'<p class="sub">{sub}</p>' if sub else ''
    return f'<div class="top"><div><h1 class="h1">{h}</h1>{s}</div>{right}</div>'

S = {}

# ---------- FASE 1 ----------
S["Main"] = ("Entrar", f"""
<div style="flex:1;display:flex;flex-direction:column;justify-content:center;padding:0 28px;gap:22px">
<div style="display:flex;align-items:center;gap:0">
<span style="width:56px;height:56px;border-radius:50%;background:#2F6BD8;display:block"></span>
<span style="width:56px;height:56px;border-radius:50%;background:#B8334B;display:block;margin-left:-18px;mix-blend-mode:multiply"></span>
</div>
<div><h1 class="h1" style="font-size:34px">[Nome do app]</h1><p class="sub" style="font-size:15px">Tudo da nossa vida num lugar só.</p></div>
<div><span class="lbl">Quem é você?</span>
<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px">
<button class="card" style="align-items:center;border:2px solid #1C1B22;font-family:inherit;cursor:pointer"><span class="av d" style="width:44px;height:44px;font-size:18px">D</span><b>David</b></button>
<button class="card" style="align-items:center;font-family:inherit;cursor:pointer"><span class="av e" style="width:44px;height:44px;font-size:18px">E</span><b>Esposa</b></button>
</div></div>
<div><label class="lbl" for="senha">Senha</label><input id="senha" class="in" type="password" value="••••••••"></div>
<a class="btn" href="Inicio.dc.html">Entrar</a>
<p class="mut" style="text-align:center;margin:0">Só abre na rede de casa ou pelo Tailscale.<br>Cada um vê só o seu e o que é do casal.</p>
</div>""", None)

S["Inicio"] = ("Início", top("Bom dia, David", "Quinta, 3 de dezembro", '<span class="av d" style="width:36px;height:36px;font-size:15px">D</span>') + f"""
<div class="body">
<div class="card" style="flex-direction:row;align-items:center;padding:10px 14px"><span class="mut sp" style="font-size:14px">Anotar algo rápido…</span>{ic("plus",20)}</div>
<div class="card"><p class="ct">Hoje <a href="Lembretes.dc.html" class="mut">ver tudo</a></p>
<div class="li"><span class="chk"></span><span class="sp">Levar o carro na revisão</span><span class="amt mut">09:00</span>{tag("Minha")}</div>
<div class="li"><span class="chk"></span><span class="sp">Ligar para o encanador</span><span class="amt mut">14:00</span>{tag("Casa")}</div>
<div class="li"><span class="chk ok"></span><span class="sp" style="text-decoration:line-through;color:#8A8690">Jantar com os pais dela</span><span class="amt mut">20:00</span>{tag("Casal")}</div>
</div>
<div class="card"><p class="ct">Vencendo <a href="ContasPagar.dc.html" class="mut">contas a pagar</a></p>
<div class="li"><span class="sp"><b>Internet</b><br><span class="mut">amanhã, 04/12</span></span>{tag("Casa")}<span class="amt">R$ 119,90</span></div>
<div class="li"><span class="sp"><b>Fatura Nubank</b><br><span class="mut">em 3 dias, 06/12</span></span>{tag("Minha")}<span class="amt">R$ 1.842,30</span></div>
</div>
<div class="card"><p class="ct">Dezembro até agora <a href="Financas.dc.html" class="mut">finanças</a></p>
<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px">
<div><span class="mut">Minhas contas</span><div class="amt" style="font-size:20px">R$ 2.310,00</div>{bar(64,"#2F6BD8")}<span class="mut">gastei 36% da entrada</span></div>
<div><span class="mut">Do casal</span><div class="amt" style="font-size:20px">R$ 4.120,50</div>{bar(48,"#B8334B")}<span class="mut">gastamos 52%</span></div>
</div></div>
</div>""", "Inicio")

def grp(title, cls, items):
    chips = ''.join(f'<a href="{h}.dc.html" class="card" style="padding:12px;text-decoration:none;color:#1C1B22;font-weight:700;font-size:13px">{t}</a>' for t, h in items)
    return f'<div><p class="ct" style="margin:0 0 6px"><span class="tag {cls}" style="font-size:12px">{title}</span></p><div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px">{chips}</div></div>'

S["Menu"] = ("Tudo", top("Tudo", "Cada área no seu lugar") + f"""
<div class="body" style="gap:14px">
{grp("Minha área · só eu vejo","p",[("Metas","Metas"),("Finanças","Financas"),("Investimentos","Investimentos"),("Agenda","Agenda"),("Estudos","Estudos"),("Projetos","Projetos"),("Fitness","Fitness"),("Anotações","Anotacoes"),("Lembretes","Lembretes")])}
{grp("Casal · nós dois","c",[("Metas","Metas"),("Finanças","Financas"),("Investimentos","Investimentos"),("Projetos","Projetos"),("Futuro","Futuro"),("Contas a pagar","ContasPagar"),("Fitness a dois","Fitness")])}
{grp("Casa · nós dois","k",[("Contas da casa","ContasPagar"),("Anotações","Anotacoes"),("Lembretes","Lembretes")])}
{grp("Para decidir juntos","j",[("Desejos e hobbies","Desejos"),("Viagens","Viagens")])}
<div class="card" style="gap:8px"><b>Tema</b>{seg(["Automático","Claro","Escuro"],"Automático")}<span class="mut">Automático segue o tema do aparelho. Cada um escolhe o seu.</span></div>
<p class="mut" style="margin:0">Último backup: hoje, 03:00 · <a href="Main.dc.html">Sair</a></p>
</div>""", "Menu")

def note(t, body, when, tg):
    return f'<div class="card" style="gap:6px"><div class="row"><b class="sp">{t}</b>{tag(tg)}</div><span style="color:#3E3B44">{body}</span><span class="mut">{when}</span></div>'

S["Anotacoes"] = ("Anotações", top("Anotações", "", f'<span aria-label="Buscar" style="padding:8px">{ic("search")}</span>') + f"""
<div class="body">
{seg(["Todas","Minhas","Casal","Casa"],"Todas")}
<div class="card" style="gap:8px;border:2px solid #1C1B22"><textarea class="in" rows="2" style="border:0;padding:0;resize:none" aria-label="Nova anotação">Comprar filtro da geladeira</textarea>
<div class="row"><span class="mut sp">Quem vê:</span><span class="tag p">Minha</span><span class="tag c" style="opacity:.55">Casal</span><span class="tag k" style="opacity:.55">Casa</span><a class="btn" href="#" style="min-height:36px;padding:0 12px">Salvar</a></div></div>
{note("Medidas da sala","Parede da TV: 3,20 m · sofá cabe até 2,40 m","ontem","Casa")}
{note("Presentes de Natal","Mãe: livro de receitas · Pai: camisa polo M · Sobrinhos: Lego","2 dias","Casal")}
{note("Ideias do trabalho","Automatizar o relatório de horas, testar o MCP do ERP","seg, 30/11","Minha")}
{note("Senha do Wi-Fi visitas","CasaVisita2026","25/11","Casa")}
</div>""", "")

def rem(t, h, tg, rep="", ok=False, who=""):
    st = ' style="text-decoration:line-through;color:#8A8690"' if ok else ''
    r = f'<span class="mut row" style="gap:4px">{ic("repeat",14)}{rep}</span>' if rep else ''
    return f'<div class="li"><span class="chk{" ok" if ok else ""}"></span><span class="sp"><span{st}>{t}</span>{r}</span><span class="amt mut">{h}</span>{tag(tg)}</div>'

S["Lembretes"] = ("Lembretes", top("Lembretes", "Avisa no celular de quem vê o lembrete", '<a class="btn" href="#" style="min-height:40px;padding:0 12px">+ Novo</a>') + f"""
<div class="body">
{seg(["Todos","Meus","Casal","Casa"],"Todos")}
<div class="card"><p class="ct">Hoje · qui 03/12</p>
{rem("Levar o carro na revisão","09:00","Minha")}
{rem("Ligar para o encanador","14:00","Casa")}
{rem("Tomar vitamina D","22:00","Minha","todo dia")}
{rem("Jantar com os pais dela","20:00","Casal",ok=True)}
</div>
<div class="card"><p class="ct">Amanhã · sex 04/12</p>
{rem("Pagar internet","10:00","Casa","todo mês")}
<div class="li"><span class="chk" style="background:linear-gradient(90deg,#1C1B22 50%,#fff 50%);border-color:#1C1B22"></span><span class="sp">Assinar o contrato do aluguel<br><span class="mut">precisa dos dois · <span class="av d" style="width:18px;height:18px;font-size:9px">D</span> feito, falta a esposa</span></span><span class="amt mut">18:00</span>{tag("Casa")}</div>
</div>
<div class="card"><p class="ct">Próximos dias</p>
{rem("Aniversário de namoro","sáb 12/12","Casal","todo ano")}
{rem("Trocar refil do filtro","seg 14/12","Casa")}
</div>
</div>""", "Lembretes")

def acct(n, tg, v):
    return f'<div class="li"><span class="sp"><b>{n}</b></span>{tag(tg)}<span class="amt">{v}</span></div>'

def cat(n, v, pct, col):
    return f'<div style="display:flex;flex-direction:column;gap:4px"><div class="row"><span class="sp">{n}</span><span class="amt">{v}</span></div>{bar(pct,col)}</div>'

S["Financas"] = ("Finanças", top("Finanças", "‹  Dezembro 2026  ›", '<a class="btn" href="Lancamento.dc.html" style="min-height:40px;padding:0 12px">+ Lançar</a>') + f"""
<div class="body">
{seg(["Minhas","Casal","Casa"],"Minhas")}
<div class="card" style="background:#1C1B22;color:#fff;border:0"><span style="font-size:12px;color:#C9C6CF">Saldo nas minhas contas</span>
<div class="amt" style="font-size:32px;letter-spacing:-.02em">R$ 6.482,15</div>
<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px"><div><span style="font-size:12px;color:#C9C6CF">Entrou no mês</span><div class="amt" style="color:#8FE0B0">+ R$ 6.400,00</div></div><div><span style="font-size:12px;color:#C9C6CF">Saiu no mês</span><div class="amt" style="color:#FFB3C0">− R$ 2.318,40</div></div></div></div>
<div class="card"><p class="ct">Contas</p>
{acct("Nubank","Minha","R$ 4.120,15")}{acct("Itaú salário","Minha","R$ 2.200,00")}{acct("Carteira","Minha","R$ 162,00")}
<a href="Cartao.dc.html" class="li" style="text-decoration:none;color:#1C1B22"><span class="sp"><b>Cartão Nubank</b><br><span class="mut">fatura aberta · vence 06/01</span></span>{tag("Minha")}<span class="amt neg">R$ 1.237,80</span></a></div>
<div class="card" style="border:2px solid #B8334B"><p class="ct">Divididas com o casal <span class="mut">dezembro</span></p>
<div class="li"><span class="sp">Você pagou <b>4 gastos</b> divididos</span><span class="amt">R$ 640,20</span></div>
<div class="li"><span class="sp">Ela pagou <b>2 gastos</b> divididos</span><span class="amt">R$ 15,80</span></div>
<div class="row" style="background:#FBE3E6;border-radius:12px;padding:10px 12px"><span class="sp"><b>Esposa te deve</b><br><span class="mut" style="color:#6B1A2A">metade da diferença</span></span><span class="amt" style="font-size:18px;color:#9E2138">R$ 312,20</span><a class="btn" href="#" style="min-height:36px;padding:0 12px">Acertar</a></div></div>
<div class="card"><p class="ct">Para onde foi <span class="mut">conta só a sua parte</span></p>
{cat("Mercado","R$ 812,30",100,"#2F6BD8")}{cat("Transporte","R$ 498,00",61,"#2F6BD8")}</div>
</div>""", "Financas")

def buy(d, t, cat_, v, split=False):
    s = f'<span class="tag c">dividida · sua parte R$ {split}</span>' if split else ''
    return f'<div class="li"><span class="sp"><b>{t}</b><br><span class="mut">{d} · {cat_}</span> {s}</span><span class="amt">R$ {v}</span></div>'

S["Cartao"] = ("Cartão Nubank", f'<div class="top"><a class="back" href="Financas.dc.html">‹ Finanças</a><span></span></div>' + top("Cartão Nubank", "Só eu vejo · limite R$ 8.000") + f"""
<div class="body">
<div class="seg"><a href="#">Novembro</a><a href="#" class="on">Dezembro</a><a href="#">Janeiro</a></div>
<div class="card" style="flex-direction:row;align-items:center"><div class="sp"><span class="mut">Fatura de dezembro · aberta</span><div class="amt" style="font-size:26px">R$ 1.237,80</div><span class="mut">fecha 28/12 · vence 06/01</span></div></div>
<div class="card"><p class="ct">Compras</p>
{buy("02/12","Supermercado","Mercado","486,40","243,20")}
{buy("01/12","Gasolina","Transporte","250,00")}
{buy("29/11","Restaurante","Lazer","198,00","99,00")}
{buy("29/11","Farmácia","Saúde","87,40")}
{buy("28/11","Netflix","Assinaturas","59,90","29,95")}</div>
<p class="mut" style="margin:0">A compra conta no mês em que foi feita. Pagar a fatura é uma transferência da conta para o cartão, então não conta duas vezes.</p>
<a class="btn btn2" href="#">Pagar fatura de novembro · R$ 1.842,30</a>
</div>""", "")

def chip(t, on=False):
    st = "background:#1C1B22;color:#fff;border-color:#1C1B22" if on else ""
    return f'<span class="tag" style="border:1px solid #D9D5CD;padding:8px 12px;font-size:13px;{st}">{t}</span>'

S["Lancamento"] = ("Novo lançamento", f'<div class="top"><a class="back" href="Financas.dc.html">‹ Finanças</a><span></span></div>' + f"""
<div class="body" style="gap:14px">
<div class="seg"><a href="#">Entrada</a><a href="#" class="on">Saída</a><a href="#">Transferência</a></div>
<div style="text-align:center;padding:4px 0"><span class="mut">Valor</span><div class="amt neg" style="font-size:40px;letter-spacing:-.02em">R$ 486,40</div></div>
<div><label class="lbl" for="desc">Descrição</label><input id="desc" class="in" value="Supermercado"></div>
<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px">
<div><label class="lbl" for="conta">Conta</label><select id="conta" class="in"><option>Cartão Nubank</option><option>Nubank</option><option>Carteira</option></select></div>
<div><label class="lbl" for="data">Data</label><input id="data" class="in" value="02/12/2026"></div></div>
<div><span class="lbl">Categoria</span><div style="display:flex;flex-wrap:wrap;gap:8px">{chip("Mercado",True)}{chip("Saúde")}{chip("Transporte")}{chip("Casa")}{chip("Lazer")}{chip("+ nova")}</div></div>
<div class="card" style="border:2px solid #B8334B;gap:8px"><div class="row"><b class="sp">Dividir com o casal</b><span style="width:46px;height:28px;border-radius:99px;background:#B8334B;display:flex;justify-content:flex-end;padding:3px;box-sizing:border-box"><span style="width:22px;height:22px;border-radius:50%;background:#fff;display:block"></span></span></div>
<div class="seg"><a href="#" class="on">Metade</a><a href="#">Outro valor</a></div>
<div class="row"><span class="sp mut">Sua parte</span><span class="amt">R$ 243,20</span></div>
<div class="row"><span class="sp mut">Parte da esposa</span><span class="amt">R$ 243,20</span></div></div>
<p class="mut" style="margin:0">A conta continua só sua. A esposa vê só este gasto, na finança dela e na do casal.</p>
<a class="btn" href="Financas.dc.html">Salvar saída</a>
</div>""", None)

def bill(n, due, tg, v, paid=False, late=False):
    if paid:
        right = '<span class="mut" style="font-weight:700">pago 01/12</span>'
        st = 'opacity:.55'
    else:
        right = '<a class="btn btn2" href="#" style="min-height:36px;padding:0 10px;font-size:13px">Paguei</a>'
        st = ''
    d = f'<span class="mut"{" style=\"color:#9E2138;font-weight:700\"" if late else ""}>{due}</span>'
    return f'<div class="li" style="{st}"><span class="sp"><b>{n}</b><br>{d}</span>{tag(tg)}<span class="amt">{v}</span>{right}</div>'

S["ContasPagar"] = ("Contas a pagar", top("Contas a pagar", "Dezembro 2026", '<a class="btn" href="#" style="min-height:40px;padding:0 12px">+ Conta</a>') + f"""
<div class="body">
{seg(["Todas","Minhas","Casal","Casa"],"Todas")}
<div class="card" style="flex-direction:row;align-items:center"><div class="sp"><span class="mut">Falta pagar em dezembro</span><div class="amt" style="font-size:24px">R$ 3.214,20</div></div><div style="text-align:right"><span class="mut">Pago</span><div class="amt">R$ 2.480,00</div></div></div>
<div class="card"><p class="ct">Esta semana</p>
{bill("Internet","amanhã, 04/12","Casa","R$ 119,90")}
{bill("Fatura Nubank","sáb, 06/12","Minha","R$ 1.842,30")}
{bill("Condomínio","venceu 02/12","Casa","R$ 690,00",late=True)}</div>
<div class="card"><p class="ct">Mais adiante</p>
{bill("Plano de saúde","15/12","Casal","R$ 412,00")}
{bill("Luz","18/12","Casa","R$ 150,00")}
{bill("Aluguel","01/12","Casa","R$ 2.480,00",paid=True)}</div>
<p class="mut" style="margin:0">Todo mês: a conta volta sozinha no mês seguinte. "Paguei" pode lançar a saída numa conta.</p>
</div>""", "")

# ---------- FASE 2 ----------
def goal(t, tg, cur, pct, col, extra=""):
    return f'<div class="card" style="gap:8px"><div class="row"><b class="sp">{t}</b>{tag(tg)}</div>{bar(pct,col)}<div class="row"><span class="mut sp">{cur}</span><span class="amt" style="font-size:13px">{pct}%</span></div>{extra}</div>'

S["Metas"] = ("Metas", top("Metas", "2026 · faltam 28 dias", '<a class="btn" href="#" style="min-height:40px;padding:0 12px">+ Meta</a>') + f"""
<div class="body">
{seg(["Minhas","Casal"],"Minhas")}
{goal("Ler 12 livros","Minha","9 de 12 livros",75,"#2F6BD8")}
{goal("Correr 10 km sem parar","Minha","melhor: 7,5 km",75,"#2F6BD8")}
{goal("Terminar o curso de Python","Minha","16 de 25 aulas",64,"#2F6BD8")}
<p class="ct" style="margin:6px 0 0">Do casal</p>
{goal("Reserva de emergência","Casal","R$ 18.600 de R$ 30.000",62,"#B8334B",'<span class="mut">ligada a: Investimentos do casal</span>')}
{goal("Viagem de aniversário","Casal","R$ 4.100 de R$ 6.000",68,"#B8334B")}
</div>""", "")

def proj(t, tg, st, done, tot, nxt):
    pct = round(done*100/tot)
    col = "#2F6BD8" if tg == "Meu" else "#B8334B"
    return f'<div class="card" style="gap:8px"><div class="row"><b class="sp">{t}</b>{tag(tg)}</div><div class="row"><span class="tag" style="background:#ECEAE5;color:#3E3B44">{st}</span><span class="mut sp">{done} de {tot} etapas</span></div>{bar(pct,col)}<span class="mut">Próximo passo: <b style="color:#1C1B22">{nxt}</b></span></div>'

S["Projetos"] = ("Projetos", top("Projetos", "Pessoais e do casal", '<a class="btn" href="#" style="min-height:40px;padding:0 12px">+ Projeto</a>') + f"""
<div class="body">
{seg(["Todos","Meus","Casal"],"Todos")}
{proj("Montar o escritório em casa","Meu","Em andamento",3,5,"comprar a cadeira")}
{proj("App do casal","Meu","Em andamento",1,6,"aprovar as telas")}
{proj("Organizar as fotos do casamento","Casal","Pausado",2,4,"escolher as do álbum")}
{proj("Plantas da varanda","Casal","Ideia",0,3,"ver luz da varanda")}
</div>""", "")

def fut(year, items):
    rows = ''.join(f'<div class="li"><span class="sp"><b>{t}</b><br><span class="mut">{d}</span></span>{tag("Casal")}</div>' for t, d in items)
    return f'<div style="display:flex;gap:12px"><div style="width:52px;flex:none;font-weight:800;font-size:18px;padding-top:12px">{year}</div><div class="card sp">{rows}</div></div>'

S["Futuro"] = ("Planos para o futuro", top("Futuro", "Onde queremos chegar, juntos", '<a class="btn" href="#" style="min-height:40px;padding:0 12px">+ Plano</a>') + f"""
<div class="body">
{fut("2027",[("Trocar de carro","guardar R$ 800/mês · meta ligada"),("Pós-graduação dele","começar em março")])}
{fut("2028",[("Entrada do apartamento","R$ 80 mil · 20% do valor")])}
{fut("2030",[("Viagem longa de 30 dias","Europa ou Japão, decidir até 2028")])}
<div class="card" style="gap:6px"><b>Como um plano vira ação</b><span class="mut" style="font-size:13px">Cada plano pode gerar uma meta (com valor) e um projeto (com etapas). O plano mostra o andamento dos dois.</span></div>
</div>""", "")

def inv(n, tp, v, pct):
    return f'<div style="display:flex;flex-direction:column;gap:4px"><div class="row"><span class="sp"><b>{n}</b> <span class="mut">{tp}</span></span><span class="amt">{v}</span></div>{bar(pct,"#B8334B")}</div>'

S["Investimentos"] = ("Investimentos", top("Investimentos", "Valores lançados à mão · atualizado 01/12", '<a class="btn" href="#" style="min-height:40px;padding:0 12px">+ Aporte</a>') + f"""
<div class="body">
{seg(["Meus","Casal"],"Casal")}
<div class="card" style="background:#B8334B;color:#fff;border:0"><span style="font-size:12px;color:#FFE3E8">Patrimônio do casal</span>
<div class="amt" style="font-size:32px;letter-spacing:-.02em">R$ 41.250,00</div>
<span style="font-size:13px;color:#FFE3E8">+ R$ 1.200,00 aportados em novembro</span></div>
<div class="card"><p class="ct">Onde está</p>
{inv("Tesouro Selic","renda fixa","R$ 18.600,00",100)}{inv("CDB 110% CDI","renda fixa","R$ 12.400,00",67)}{inv("Fundos imobiliários","renda variável","R$ 7.050,00",38)}{inv("Poupança","reserva","R$ 3.200,00",17)}</div>
<div class="card"><p class="ct">Últimos aportes</p>
<div class="li"><span class="sp">Tesouro Selic<br><span class="mut">28/11 · <span class="av d" style="width:18px;height:18px;font-size:9px">D</span> David</span></span><span class="amt pos">+ R$ 700,00</span></div>
<div class="li"><span class="sp">FII<br><span class="mut">15/11 · <span class="av e" style="width:18px;height:18px;font-size:9px">E</span> Esposa</span></span><span class="amt pos">+ R$ 500,00</span></div></div>
</div>""", "")

def day(d, n, on=False):
    st = "background:#1C1B22;color:#fff" if on else "background:#fff"
    return f'<div style="{st};border-radius:12px;padding:8px 0;text-align:center;border:1px solid #E7E4DE"><div style="font-size:11px;font-weight:700">{d}</div><div class="amt" style="font-size:17px">{n}</div></div>'

def ev(h, t, who, tg):
    avs = ''.join(f'<span class="av {w}">{w.upper() if w=="d" else "E"}</span>' for w in who)
    return f'<div class="li"><span class="amt" style="width:46px">{h}</span><span class="sp"><b>{t}</b></span><span class="row" style="gap:2px">{avs}</span>{tag(tg)}</div>'

S["Agenda"] = ("Agenda", top("Agenda", "Dezembro 2026", '<a class="btn" href="#" style="min-height:40px;padding:0 12px">+ Compromisso</a>') + f"""
<div class="body">
<div style="display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px">{day("seg","30")}{day("ter","1")}{day("qua","2")}{day("qui","3",True)}{day("sex","4")}{day("sáb","5")}{day("dom","6")}</div>
<div class="card"><p class="ct">Quinta, 3</p>
{ev("09:00","Revisão do carro",["d"],"Minha")}
{ev("15:30","Dentista",["e"],"Casal")}
{ev("20:00","Jantar com os pais dela",["d","e"],"Casal")}</div>
<div class="card"><p class="ct">Sábado, 5</p>
{ev("10:00","Feira e mercado do mês",["d","e"],"Casa")}
{ev("19:00","Aniversário do Rafa",["d","e"],"Casal")}</div>
<p class="mut" style="margin:0">Compromisso só seu aparece só para você. Os do casal aparecem para os dois, com quem vai.</p>
</div>""", "")

# ---------- FASE 3 ----------
def heat():
    import random
    r = random.Random(7)
    cells = ''.join(f'<span style="aspect-ratio:1;border-radius:4px;background:{["#ECEAE5","#BFD3F6","#7FA6EC","#2F6BD8"][r.choice([0,1,1,2,2,3,3])]}"></span>' for _ in range(35))
    return f'<div style="display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:4px">{cells}</div>'

def study(t, h, pct, nxt):
    return f'<div class="card" style="gap:8px"><div class="row"><b class="sp">{t}</b><span class="amt mut">{h}</span></div>{bar(pct,"#2F6BD8")}<span class="mut">{nxt}</span></div>'

S["Estudos"] = ("Estudos", top("Estudos", "Só eu vejo", '<a class="btn" href="#" style="min-height:40px;padding:0 12px">+ Sessão</a>') + f"""
<div class="body">
<div class="card"><p class="ct">Últimas 5 semanas <span class="mut">18 dias estudados</span></p>{heat()}
<div class="row"><span class="mut sp">Esta semana</span><span class="amt">4 h 20 min</span></div></div>
{study("Inglês","42 h no ano",70,"meta: 60 h · aula de conversação sex")}
{study("Curso de Python","16/25 aulas",64,"próxima: módulo de testes")}
{study("Livro: Mãos à obra com Django","cap. 7 de 12",58,"anotações ligadas: 6")}
</div>""", "")

def wk(d, t, done, tg="Minha"):
    return f'<div class="li"><span class="chk{" ok" if done else ""}"></span><span style="width:36px;font-weight:800">{d}</span><span class="sp">{t}</span>{tag(tg)}</div>'

S["Fitness"] = ("Fitness", top("Fitness", "Semana de 30/11 a 06/12", '<a class="btn" href="#" style="min-height:40px;padding:0 12px">+ Treino</a>') + f"""
<div class="body">
{seg(["Minha","Casal"],"Minha")}
<div class="card" style="flex-direction:row;align-items:center;gap:16px">
<svg width="76" height="76" viewBox="0 0 76 76" role="img" aria-label="3 de 5 treinos"><circle cx="38" cy="38" r="31" fill="none" stroke="#ECEAE5" stroke-width="9"></circle><circle cx="38" cy="38" r="31" fill="none" stroke="#2F6BD8" stroke-width="9" stroke-linecap="round" stroke-dasharray="116.9 194.8" transform="rotate(-90 38 38)"></circle><text x="38" y="44" text-anchor="middle" font-family="Manrope" font-weight="800" font-size="18" fill="#1C1B22">3/5</text></svg>
<div class="sp"><b>3 de 5 treinos</b><br><span class="mut">corrida: 14,2 km na semana</span><br><span class="mut">peso: 81,4 kg (−0,6)</span></div></div>
<div class="card"><p class="ct">Rotina</p>
{wk("Seg","Musculação: peito e tríceps",True)}
{wk("Ter","Corrida leve 5 km",True)}
{wk("Qua","Musculação: costas",True)}
{wk("Sex","Musculação: perna",False)}
{wk("Sáb","Caminhada no parque juntos",False,"Casal")}</div>
</div>""", "")

def wish(t, d, votes, st, tg="Juntos"):
    v = ''.join(f'<span class="av {c}" style="{"" if ok else "opacity:.3"}">{c.upper() if c=="d" else "E"}</span>' for c, ok in votes)
    return f'<div class="card" style="gap:6px"><div class="row"><b class="sp">{t}</b><span class="row" style="gap:2px">{v}</span></div><span class="mut">{d}</span><div class="row"><span class="tag" style="background:#ECEAE5;color:#3E3B44">{st}</span></div></div>'

S["Desejos"] = ("Desejos e hobbies", top("Desejos", "Coisas que queremos fazer", '<a class="btn" href="#" style="min-height:40px;padding:0 12px">+ Ideia</a>') + f"""
<div class="body">
{seg(["Ideias","Decididas","Feitas"],"Ideias")}
{wish("Aula de dança a dois","Sábado de manhã · ~R$ 300/mês",[("d",True),("e",True)],"Os dois querem")}
{wish("Comprar um caiaque","~R$ 2.500 · precisa de lugar para guardar",[("d",True),("e",False)],"Só o David quis")}
{wish("Fazer pão de fermentação natural","Hobby da cozinha · barato",[("d",False),("e",True)],"Só a esposa quis")}
{wish("Maratona de filmes do Studio","Um por sexta",[("d",True),("e",True)],"Os dois querem")}
<p class="mut" style="margin:0">Cada um marca se quer. Quando os dois querem, dá para passar para "Decididas" e virar projeto, meta ou lembrete.</p>
</div>""", "")

def trip(t, d, c, pros, cons, votes, href="#"):
    v = ''.join(f'<span class="av {x}" style="{"" if ok else "opacity:.3"}">{x.upper() if x=="d" else "E"}</span>' for x, ok in votes)
    return f'<a href="{href}" class="card" style="gap:8px;text-decoration:none;color:#1C1B22"><div class="row"><b class="sp" style="font-size:16px">{t}</b><span class="row" style="gap:2px">{v}</span></div><span class="mut">{d}</span><div class="row"><span class="amt">{c}</span><span class="sp"></span><span class="tag" style="background:#E2F3E8;color:#1E5C37">{pros} prós</span><span class="tag c">{cons} contras</span></div></a>'

S["Viagens"] = ("Viagens", top("Viagens", "Para onde queremos ir", '<a class="btn" href="#" style="min-height:40px;padding:0 12px">+ Viagem</a>') + f"""
<div class="body">
{seg(["Ideias","Decididas","Feitas"],"Ideias")}
{trip("Chapada dos Veadeiros","5 dias · melhor de maio a setembro","~R$ 4.800",5,2,[("d",True),("e",True)],"ViagemDetalhe.dc.html")}
{trip("Buenos Aires","6 dias · qualquer época","~R$ 7.200",4,3,[("d",True),("e",False)])}
{trip("Jericoacoara","7 dias · julho a janeiro","~R$ 6.100",4,2,[("d",False),("e",True)])}
{trip("Japão","20 dias · plano de 2030","~R$ 45.000",6,4,[("d",True),("e",True)])}
</div>""", "")

def pc(items, good):
    col = "#1E5C37" if good else "#9E2138"
    sym = "+" if good else "−"
    return ''.join(f'<div class="li"><span style="color:{col};font-weight:800;width:14px">{sym}</span><span class="sp">{t}</span><span class="av {w}" style="width:18px;height:18px;font-size:9px">{w.upper() if w=="d" else "E"}</span></div>' for t, w in items)

S["ViagemDetalhe"] = ("Chapada dos Veadeiros", f'<div class="top"><a class="back" href="Viagens.dc.html">‹ Viagens</a><span></span></div>' + top("Chapada dos Veadeiros", "5 dias · Alto Paraíso, GO") + f"""
<div class="body">
<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px">
<div class="card" style="gap:2px;padding:10px"><span class="mut">Custo</span><b class="amt">~R$ 4.800</b></div>
<div class="card" style="gap:2px;padding:10px"><span class="mut">Época</span><b>mai–set</b></div>
<div class="card" style="gap:2px;padding:10px"><span class="mut">Guardado</span><b class="amt">R$ 1.900</b></div></div>
<div class="card" style="gap:6px"><p class="ct">Prós</p>{pc([("Cachoeiras e trilhas","d"),("Dá para ir de carro","d"),("Pousadas boas e baratas","e"),("Perto, só 230 km","e"),("Céu estrelado","e")],True)}</div>
<div class="card" style="gap:6px"><p class="ct">Contras</p>{pc([("Trilhas pesadas para ela","e"),("Chuva de out a abr","d")],False)}</div>
<div class="card" style="flex-direction:row;align-items:center"><span class="sp"><b>Os dois querem</b><br><span class="mut">David ✓ · Esposa ✓</span></span><a class="btn" href="#">Decidir: vamos</a></div>
</div>""", "")

DARK = [
 (".s{width:390px;height:844px;background:#F7F6F3", ".s{width:390px;height:844px;background:#121116"),
 ("color:#1C1B22;display:flex;flex-direction:column;overflow:hidden", "color:#ECEAF2;display:flex;flex-direction:column;overflow:hidden"),
 (".card{background:#fff;border-radius:16px;padding:14px;border:1px solid #E7E4DE", ".card{background:#1E1D24;border-radius:16px;padding:14px;border:1px solid #2E2C35"),
 (".sub{font-size:13px;color:#5E5B66", ".sub{font-size:13px;color:#A7A3AF"),
 (".mut{color:#5E5B66", ".mut{color:#A7A3AF"),
 (".p{background:#E3ECFB;color:#1F4FA8}.c{background:#FBE3E6;color:#9E2138}.k{background:#FBF0D9;color:#6E4A00}.j{background:#ECE7F8;color:#4B3596}", ".p{background:#1D2C4A;color:#A9C4F7}.c{background:#3D1C25;color:#F5AEBD}.k{background:#3A2F14;color:#EBC873}.j{background:#2A2444;color:#C4B4F3}"),
 (".seg{display:flex;background:#ECEAE5", ".seg{display:flex;background:#2A2830"),
 (".seg a{flex:1;text-align:center;padding:9px 4px;border-radius:9px;font-size:13px;font-weight:700;color:#5E5B66", ".seg a{flex:1;text-align:center;padding:9px 4px;border-radius:9px;font-size:13px;font-weight:700;color:#A7A3AF"),
 (".seg a.on{background:#fff;color:#1C1B22}", ".seg a.on{background:#3B3944;color:#ECEAF2}"),
 (".nav{display:flex;justify-content:space-around;align-items:center;background:#fff;border-top:1px solid #E7E4DE", ".nav{display:flex;justify-content:space-around;align-items:center;background:#1A1920;border-top:1px solid #2E2C35"),
 (".nav a{display:flex;flex-direction:column;align-items:center;gap:2px;font-size:11px;font-weight:700;color:#5E5B66", ".nav a{display:flex;flex-direction:column;align-items:center;gap:2px;font-size:11px;font-weight:700;color:#A7A3AF"),
 (".nav a.on{color:#1C1B22}", ".nav a.on{color:#ECEAF2}"),
 (".fab{width:50px;height:50px;border-radius:50%;background:#1C1B22;color:#fff", ".fab{width:50px;height:50px;border-radius:50%;background:#ECEAF2;color:#121116"),
 (".li+.li{border-top:1px solid #F0EEE9", ".li+.li{border-top:1px solid #2E2C35"),
 (".bar{height:8px;background:#ECEAE5", ".bar{height:8px;background:#2E2C35"),
 (".btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 16px;border-radius:12px;background:#1C1B22;color:#fff", ".btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 16px;border-radius:12px;background:#ECEAF2;color:#121116"),
 (".btn2{background:#fff;color:#1C1B22;border:1px solid #D9D5CD}", ".btn2{background:#1E1D24;color:#ECEAF2;border:1px solid #45424D}"),
 (".chk{width:22px;height:22px;border-radius:50%;border:2px solid #B9B5AD;flex:none;background:#fff}", ".chk{width:22px;height:22px;border-radius:50%;border:2px solid #6A6673;flex:none;background:#1E1D24}"),
 (".chk.ok{background:#1C1B22;border-color:#1C1B22}", ".chk.ok{background:#ECEAF2;border-color:#ECEAF2}"),
 (".in{width:100%;box-sizing:border-box;font:16px Manrope,system-ui,sans-serif;padding:12px;border:1px solid #D9D5CD;border-radius:12px;background:#fff;color:#1C1B22}", ".in{width:100%;box-sizing:border-box;font:16px Manrope,system-ui,sans-serif;padding:12px;border:1px solid #45424D;border-radius:12px;background:#1E1D24;color:#ECEAF2}"),
 (".lbl{font-size:12px;font-weight:700;color:#5E5B66", ".lbl{font-size:12px;font-weight:700;color:#A7A3AF"),
 (".back{font-size:13px;font-weight:700;text-decoration:none;color:#5E5B66}", ".back{font-size:13px;font-weight:700;text-decoration:none;color:#A7A3AF}"),
 (".pos{color:#1E7A46}.neg{color:#9E2138}", ".pos{color:#74D69C}.neg{color:#F5AEBD}"),
 ("a{color:#1F4FA8}", "a{color:#A9C4F7}"),
 ('class="card" style="background:#1C1B22;color:#fff;border:0"', 'class="card" style="background:#2B2933;color:#ECEAF2;border:1px solid #3B3944"'),
 ("text-decoration:none;color:#1C1B22", "text-decoration:none;color:#ECEAF2"),
 ('fill="#1C1B22"', 'fill="#ECEAF2"'),
 ('stroke="#ECEAE5"', 'stroke="#2E2C35"'),
 ("background:#ECEAE5;color:#3E3B44", "background:#2E2C35;color:#D3D0DA"),
 ("color:#3E3B44", "color:#D3D0DA"),
 ("background:#FBE3E6;border-radius:12px", "background:#3D1C25;border-radius:12px"),
 ("color:#6B1A2A", "color:#F5AEBD"),
 ("color:#8A8690", "color:#8F8B98"),
 ("background:#E2F3E8;color:#1E5C37", "background:#173324;color:#8FE0B0"),
 ("background:#1C1B22;color:#fff;border-color:#1C1B22", "background:#ECEAF2;color:#121116;border-color:#ECEAF2"),
 ("linear-gradient(90deg,#1C1B22 50%,#fff 50%);border-color:#1C1B22", "linear-gradient(90deg,#ECEAF2 50%,#1E1D24 50%);border-color:#ECEAF2"),
 ("color:#1C1B22", "color:#ECEAF2"),
]
def escuro(html):
    for a, b in DARK:
        html = html.replace(a, b)
    return html

ROWS = [
 ("f1", "Fase 1 · parar de usar os outros apps", ["Main","Inicio","Menu","Anotacoes","Lembretes","Financas","Cartao","Lancamento","ContasPagar"]),
 ("f2", "Fase 2 · planejar", ["Metas","Projetos","Futuro","Investimentos","Agenda"]),
 ("f3", "Fase 3 · o resto da vida", ["Estudos","Fitness","Desejos","Viagens","ViagemDetalhe"]),
 ("f4", "Tema escuro", ["InicioEscuro","FinancasEscuro","LembretesEscuro","MenuEscuro","LancamentoEscuro"]),
]

boards, order, notes = {}, [], {}
y = 0
for nid, label, names in ROWS:
    notes[nid] = {"x": 0, "y": y - 300, "text": label, "kind": "title1", "maxW": 9 * 470 - 80}
    for i, n in enumerate(names):
        path = f"{n}.dc.html"
        boards[path] = {"x": i * 470, "y": y, "w": 390, "h": 844, "title": S[n[:-6] if n.endswith("Escuro") else n][0] + (" (escuro)" if n.endswith("Escuro") else "")}
        order.append(path)
        base = n[:-len("Escuro")] if n.endswith("Escuro") else n
        html = page(S[base][0], S[base][1], S[base][2])
        if n.endswith("Escuro"):
            html = escuro(html)
        with open(os.path.join(P, path), "w") as f:
            f.write(html)
    y += 844 + 120 + 300

idx = {"v": 3, "createdOnFiles": {"v": 1, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")},
       "title": "App do casal: telas", "launch": {"view": "canvas"}, "pages": [], "boards": boards,
       "order": order, "notes": notes, "designSystems": []}
with open(os.path.join(P, "canvas.json"), "w") as f:
    json.dump(idx, f, ensure_ascii=False, indent=1)
print(len(order), "artboards")
