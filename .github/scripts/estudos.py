"""Reescreve o roadmap de estudos do README a partir do estudos.yml.

Uso no workflow:  yq -o=json estudos.yml | python3 .github/scripts/estudos.py
Autoteste local:  python3 .github/scripts/estudos.py --teste

Lê o estudos.yml já convertido em JSON pela entrada padrão (o yq vem
instalado nos runners do GitHub, então não precisa de pip) e troca só o
trecho entre os marcadores ESTUDOS:INICIO e ESTUDOS:FIM do README.md, e
os cards do campo agora entre AGORA:INICIO e AGORA:FIM (desenhados pelo
agora.py). Entre CREDENCIAIS:INICIO e CREDENCIAIS:FIM ficam, no mesmo
desenho, os cards do campo certificados e dos cursos em andamento (etapas
"estudando" com um curso no 1º link do onde), e a linha das conquistas do
GitHub (.github/conquistas.json). Campo vazio ou ausente simplesmente não aparece.
"""

import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
from html import escape
from xml.etree import ElementTree

from agora import LARGURA as LARGURA_CARD, cartoes as cartoes_agora, texto_alt

INICIO = "<!-- ESTUDOS:INICIO -->"
FIM = "<!-- ESTUDOS:FIM -->"
AGORA_INICIO = "<!-- AGORA:INICIO -->"
AGORA_FIM = "<!-- AGORA:FIM -->"
CREDENCIAIS_INICIO = "<!-- CREDENCIAIS:INICIO -->"
CREDENCIAIS_FIM = "<!-- CREDENCIAIS:FIM -->"

# A ordem daqui é a ordem da legenda. O roadmap mostra só três estados
# (✅ 🔄 ⬜): o "pausado" continua valendo, mas só entra na legenda quando
# alguma etapa ou subtema estiver pausado.
STATUS = {
    "concluido": "✅ Concluído / Done",
    "estudando": "🔄 Em andamento / In progress",
    "a_comecar": "⬜ Pendente / To do",
    "pausado": "⏸️ Pausado / Paused",
}
OPCIONAIS = ("pausado",)

# Imagens do roadmap: cada trilha vira um SVG desenhado aqui, em 4 versões
# (tema claro/escuro × largo/celular), trocadas pelo <picture> do README.
PASTA = "assets/estudos"
PASTA_AGORA = "assets/agora"
PASTA_CREDENCIAIS = "assets/credenciais"
CONQUISTAS = ".github/conquistas.json"  # gravado pelo conquistas.py
RAW = "https://raw.githubusercontent.com/IsaacGomes260653/IsaacGomes260653/main/"
# O GitHub não carrega fontes externas em imagens: pilha de fontes do sistema.
FONTE = '-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif'
MONO = 'ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace'
# Abaixo desta largura de tela a coluna do README fica estreita demais para a
# versão larga (o texto passaria a ter menos de 12px), e entra a de celular,
# que tem 280px: no celular a coluna do README tem ~260 a 300px, então ela
# aparece em tamanho natural ou quase.
QUEBRA = 1199

# Por status: (cor, borda do cartão, fundo do cartão, fundo do selo, texto do selo).
# "Estudando" usa o dourado da identidade do perfil (o mesmo do banner).
# Cores conferidas no validador de paleta (separação para daltonismo, visão
# normal e contraste); o cinza do "a começar" é neutro de propósito e o verde
# do "concluído" é escuro no tema claro para não se confundir com o dourado.
# Cada status também tem um ícone próprio, para a cor nunca ser a única pista.
TEMAS = {
    "claro": {
        "caixa": ("#f5f6f9", "#ffffff"), "contorno": "#d9dee8", "sombra": ("#0b1324", 0.10),
        "texto": "#1f2328", "suave": "#59636e", "trilho": "#d0d7de",
        "concluido": ("#0f5323", "#0f5323", "#f0f7f2", "#0f5323", "#ffffff"),
        "estudando": ("#8a6210", "#8a6210", "#ffffff", "#8a6210", "#ffffff"),
        "a_comecar": ("#8c959f", "#d0d7de", "#ffffff", "#6e7781", "#ffffff"),
        "pausado": ("#0969da", "#0969da", "#f1f6fe", "#0969da", "#ffffff"),
    },
    "escuro": {
        "caixa": ("#0f1a30", "#0b1324"), "contorno": "#22314f", "sombra": ("#000000", 0.45),
        "texto": "#e6edf3", "suave": "#9198a1", "trilho": "#30363d",
        "concluido": ("#2ea043", "#2ea043", "#12261b", "#2ea043", "#0d1117"),
        "estudando": ("#e8b84a", "#e8b84a", "#2a2414", "#e8b84a", "#0d1117"),
        "a_comecar": ("#6e7681", "#30363d", "#161b22", "#484f58", "#e6edf3"),
        "pausado": ("#58a6ff", "#58a6ff", "#0f2238", "#58a6ff", "#0d1117"),
    },
}

# Só CSS, que o GitHub deixa rodar dentro de imagens: o brilho da etapa atual
# pulsa e as barras enchem uma vez. Sem animação para quem pede menos movimento.
CSS = (
    f"text{{font-family:{FONTE}}}.m{{font-family:{MONO}}}"
    ".pulso{animation:pulso 2.4s ease-in-out infinite alternate}"
    "@keyframes pulso{from{opacity:.2}to{opacity:.85}}"
    ".enche{transform-box:fill-box;transform-origin:0 50%;animation:enche 1.4s cubic-bezier(.2,.7,.2,1) .3s both}"
    "@keyframes enche{from{transform:scaleX(0)}}"
    "@media (prefers-reduced-motion:reduce){.pulso,.enche{animation:none}}"
)

# Rótulos curtos dos cartões: 4 cartões lado a lado só cabem na imagem com
# nomes curtos. O estudos.yml só tem o título completo, então os apelidos
# ficam aqui, pela chave do título em português. Se um título mudar ou entrar
# uma etapa nova, o cartão mostra o título completo em vez de um apelido velho.
CURTOS = {
    "Lógica e sintaxe": ("Lógica", "Logic"),
    "Programação orientada a objetos": ("POO", "OOP"),
    "Assincronismo e APIs": ("Assíncrono", "Async"),
    "Projeto prático": ("Projeto", "Project"),
}

ESTRELA = "⭐ Prioridade / Priority"


def texto(valor):
    """Texto limpo, ou "" se vazio, ausente ou ainda um marcador PREENCHER."""
    s = "" if valor is None else str(valor).strip()
    return "" if s.strip("[]").upper() == "PREENCHER" else s


def junta(par, sep):
    """{"pt": ..., "en": ...} vira "PT<sep>EN", sem lado vazio nem repetido."""
    par = par or {}
    return sep.join(dict.fromkeys(t for t in (texto(par.get("pt")), texto(par.get("en"))) if t))


def bilingue(par):
    """Português e, logo abaixo, inglês em itálico."""
    par = par or {}
    pt, en = texto(par.get("pt")), texto(par.get("en"))
    return "<br>\n".join(filter(None, [pt, en and f"<em>{en}</em>"]))


def nome(item):
    """Título de etapa ou nome de subtema: texto simples ou {"pt": ..., "en": ...}."""
    valor = item.get("titulo") or item.get("nome")
    return junta(valor, " · ") if isinstance(valor, dict) else texto(valor)


def status(item, padrao=""):
    s = texto(item.get("status")) or padrao
    if s and s not in STATUS:
        raise SystemExit(f"status inválido {s!r} em {nome(item)!r}. Use: {' | '.join(STATUS)}")
    return s


def folhas(subtemas):
    """Subtemas sem itens: são eles que têm status próprio e entram na contagem."""
    for s in subtemas or []:
        if s.get("itens"):
            yield from folhas(s["itens"])
        else:
            yield s


def status_sub(s):
    """Subtema sem status está a começar. Grupo não tem status: sai dos itens."""
    if not s.get("itens"):
        return status(s, "a_comecar")
    todos = {status_sub(f) for f in folhas(s["itens"])}
    if todos == {"concluido"}:
        return "concluido"
    for x in ("estudando", "pausado"):
        if x in todos:
            return x
    return "estudando" if "concluido" in todos else "a_comecar"


def conta(subtemas, so_estrela=False):
    fs = [f for f in folhas(subtemas) if f.get("estrela") or not so_estrela]
    return sum(status_sub(f) == "concluido" for f in fs), len(fs)


def icone(s):
    return STATUS[s].split()[0]


def usados(dados):
    """Status que aparecem em alguma etapa ou subtema, e se há alguma ⭐."""
    achados, estrela = set(), False
    for trilha in dados.get("trilhas") or []:
        for e in trilha.get("etapas") or []:
            achados.add(status(e, "a_comecar"))
            for f in folhas(e.get("subtemas")):
                achados.add(status_sub(f))
                estrela = estrela or bool(f.get("estrela"))
    return achados, estrela


def chaves_legenda(dados):
    """✅ 🔄 ⬜ sempre; os opcionais (pausado) só quando aparecem."""
    achados, _ = usados(dados)
    return [s for s in STATUS if s not in OPCIONAIS or s in achados]


def html(t):
    """Texto do yml dentro de HTML (o <summary> não lê markdown): escapa e
    troca `código` por <code>."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(t, quote=False))


def link(item):
    """[nome](url), com o preço entre parênteses quando houver."""
    rotulo = nome(item)
    url, preco = texto(item.get("url")), texto(item.get("preco"))
    if rotulo and url:
        rotulo = f"[{rotulo}]({url})"
    else:
        rotulo = rotulo or (url and f"<{url}>")
    return rotulo and " ".join(filter(None, [rotulo, preco and f"({preco})"]))


def lista(subtemas, recuo=""):
    linhas = []
    for s in subtemas or []:
        rotulo = link(s)
        if not rotulo:
            continue
        codigo = texto(s.get("codigo"))  # onde está o código do estudo, se já tiver
        codigo = f" · [código / code]({codigo})" if codigo else ""
        if s.get("itens"):
            feitos, total = conta(s["itens"])
            linhas.append(f"{recuo}- {icone(status_sub(s))} **{rotulo}** · {feitos}/{total}{codigo}")
            linhas.append(lista(s["itens"], recuo + "  "))
        else:
            estrela = "⭐ " if s.get("estrela") else ""
            if status_sub(s) == "estudando":  # o item em andamento se destaca na lista
                rotulo = f"**{rotulo}**"
            linhas.append(f"{recuo}- {icone(status_sub(s))} {estrela}{rotulo}{codigo}")
    return "\n".join(filter(None, linhas))


def subtemas_recolhidos(subtemas):
    """Os subtemas de uma etapa. Cada grupo (subtema com itens) vira um
    <details> próprio, recolhido, com o contador no título; só fica aberto o
    grupo do item em andamento. Assim a etapa aberta mostra uma linha por
    grupo, e não dezenas de itens, o que importa no celular. Subtemas soltos
    seguidos viram uma lista comum."""
    partes, soltos = [], []

    def fecha():
        if soltos:
            partes.append(lista(soltos))
            soltos.clear()

    for s in subtemas or []:
        if not s.get("itens"):
            soltos.append(s)
            continue
        rotulo = html(nome(s))
        if not rotulo:
            continue
        fecha()
        url, codigo = texto(s.get("url")), texto(s.get("codigo"))
        if url:
            rotulo = f'<a href="{escape(url)}">{rotulo}</a>'
        codigo = f' · <a href="{escape(codigo)}">código / code</a>' if codigo else ""
        feitos, total = conta(s["itens"])
        abre = " open" if any(status_sub(f) == "estudando" for f in folhas(s["itens"])) else ""
        partes.append(f"<details{abre}>\n<summary>{icone(status_sub(s))} <b>{rotulo}</b> · {feitos}/{total}{codigo}"
                      f"</summary>\n\n{lista(s['itens'])}\n\n</details>")
    fecha()
    return "\n\n".join(partes)


def lados(valor):
    """(português, inglês) de um nome; o inglês cai no português quando falta."""
    if isinstance(valor, dict):
        pt, en = texto(valor.get("pt")), texto(valor.get("en"))
        return pt or en, en or pt
    return texto(valor), texto(valor)


def onde_estou(trilha):
    """📍 Agora / Now: o item em andamento, o grupo dele e a etapa, numa trilha
    em sequência (a etapa atual é a que está em andamento)."""
    for e in trilha.get("etapas") or []:
        numero = texto(e.get("numero"))
        if not numero or status(e) != "estudando":
            continue
        for s in e.get("subtemas") or []:
            for f in folhas([s]):
                if status_sub(f) != "estudando":
                    continue
                pt, en = lados(f.get("nome"))
                url = texto(f.get("url"))
                grupo = lados(s.get("nome")) if s is not f else ("", "")
                pt = " · ".join(filter(None, [f"[{pt}]({url})" if url else pt, grupo[0], f"etapa {numero}"]))
                en = " · ".join(filter(None, [en, grupo[1], f"stage {numero}"]))
                return f"📍 **Agora / Now:** {pt}<br>\n<em>{en}</em>"
    return ""


def progresso(e):
    feitos, total = conta(e.get("subtemas"))
    if not total:
        return ""
    cheio = round(10 * feitos / total)
    linha = f"**Progresso / Progress:** `{'█' * cheio}{'░' * (10 - cheio)}` {round(100 * feitos / total)}% · {feitos}/{total}" + (" ✅" if feitos else "")
    feitos, total = conta(e.get("subtemas"), so_estrela=True)
    return linha + (f" · ⭐ {feitos}/{total}" if total else "")


def onde(links):
    itens = list(filter(None, map(link, links or [])))
    return f"**Onde / Where:** {' · '.join(itens)}" if itens else ""


def extras(lista_extras):
    linhas = []
    for x in lista_extras or []:
        nota = x.get("nota") or {}
        pt, en = texto(nota.get("pt")), texto(nota.get("en"))
        rotulo = link(x)
        if rotulo:
            nota = " · ".join(filter(None, [pt, en and f"<em>{en}</em>"]))
            linhas.append(f"- {rotulo}" + (f" — {nota}" if nota else ""))
    return "#### Extras\n\n" + "\n".join(linhas) if linhas else ""


def rotulo_curto(etapa):
    """(português, inglês) do cartão; o inglês some quando é igual."""
    titulo = etapa.get("titulo") or {}
    pt, en = CURTOS.get(texto(titulo.get("pt")), (titulo.get("pt"), titulo.get("en")))
    pt, en = texto(pt), texto(en)
    return pt, en if en != pt else ""


def mede(t, tam, mono=False):
    """Largura aproximada do texto. Folgada de propósito: a fonte do sistema
    muda de aparelho para aparelho, e no Linux ela costuma ser mais larga."""
    return len(t) * tam * (0.6 if mono else 0.56)


def simbolo(s, x, y, cor):
    """Ícone do status centrado em (x, y): a cor nunca é a única pista."""
    if s == "concluido":
        return (f'<path d="M{x - 4.5:g} {y:g}l3 3.2 6-6.6" fill="none" stroke="{cor}"'
                ' stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
    if s == "estudando":
        return (f'<circle cx="{x:g}" cy="{y:g}" r="7.5" fill="none" stroke="{cor}" stroke-opacity=".4"'
                f' stroke-width="1.5"/><circle cx="{x:g}" cy="{y:g}" r="4" fill="{cor}"/>')
    if s == "pausado":
        return "".join(f'<rect x="{x + dx:g}" y="{y - 5:g}" width="3.2" height="10" rx="1" fill="{cor}"/>'
                       for dx in (-4.5, 1.3))
    return f'<circle cx="{x:g}" cy="{y:g}" r="5.5" fill="none" stroke="{cor}" stroke-width="1.8"/>'


def em_sequencia(trilha):
    """Trilha em etapas numeradas (Rumo ao Flutter): é a que vira imagem, com o
    caminho entre os cartões. As trilhas avulsas (Em paralelo, Trilhas futuras)
    ficam só na lista do README, que no celular é mais legível que uma grade de
    cartões e já mostra status, contador e itens."""
    etapas = trilha.get("etapas") or []
    return len(etapas) > 1 and all(texto(e.get("numero")) for e in etapas)


def dados_cartao(e):
    s = status(e, "a_comecar")
    feitos, total = conta(e.get("subtemas"))
    numero = texto(e.get("numero"))
    pt, en = rotulo_curto(e)
    linhas = [(pt, 15, "texto"), (en, 13, "suave")]
    return {"numero": numero, "status": s, "feitos": feitos, "total": total,
            "linhas": [l for l in linhas if l[0]]}


def altura_cartao(c):
    return 14 + 34 + sum(t + 6 for _, t, _ in c["linhas"]) + 34


def cartao(c, x, y, w, h, T):
    s = c["status"]
    cor, borda, fundo, selo, selo_txt = T[s]
    partes = []
    if s == "estudando":
        partes.append(f'<rect class="pulso" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="12" fill="none"'
                      f' stroke="{cor}" stroke-width="5" opacity=".6" filter="url(#brilho)"/>')
    partes.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="12" fill="{fundo}"'
                  f' stroke="{borda}" stroke-width="{2 if s == "estudando" else 1.2}"/>')
    a = 12 if w < 130 else 14   # respiro interno: menor no cartão estreito do celular
    direita, topo = x + w - a, y + a
    pct = f"{round(100 * c['feitos'] / c['total'])}%" if c["total"] and s == "estudando" else ""
    partes.append(f'<circle cx="{x + a + 12:g}" cy="{topo + 12:g}" r="12" fill="{selo}"/>'
                  f'<text class="m" x="{x + a + 12:g}" y="{topo + 16.5:g}" font-size="13" font-weight="700"'
                  f' text-anchor="middle" fill="{selo_txt}">{escape(c["numero"])}</text>')
    if pct:
        partes.append(f'<text class="m" x="{direita:g}" y="{topo + 16.5:g}" font-size="13" font-weight="700"'
                      f' text-anchor="end" fill="{T["texto"]}">{pct}</text>')
    partes.append(simbolo(s, direita - 7 - (mede(pct, 13, True) + 8 if pct else 0), topo + 12, cor))
    topo += 34
    for i, (t, tam, tinta) in enumerate(c["linhas"]):
        topo += tam + 2
        peso = ' font-weight="600"' if i == 0 else ""
        partes.append(f'<text x="{x + a:g}" y="{topo:g}" font-size="{tam}"{peso} fill="{T[tinta]}">{escape(t)}</text>')
        topo += 4
    if c["total"]:  # barra e contador sempre no pé do cartão, alinhados entre si
        base, bw = y + h - 20, w - 2 * a - 46
        partes.append(f'<rect x="{x + a:g}" y="{base:g}" width="{bw:g}" height="6" rx="3" fill="{T["trilho"]}"/>')
        if c["feitos"]:
            partes.append(f'<rect class="enche" x="{x + a:g}" y="{base:g}" width="{bw * c["feitos"] / c["total"]:.1f}"'
                          f' height="6" rx="3" fill="{cor}"/>')
        partes.append(f'<text class="m" x="{direita:g}" y="{base + 6:g}" font-size="13" text-anchor="end"'
                      f' fill="{T["suave"]}">{c["feitos"]}/{c["total"]}</text>')
    return "".join(partes)


def desenha(titulo, cartoes, colunas, largura, tema, texto_alt):
    """Caixa com título e cartões em "S": a 2ª fileira volta da direita para a
    esquerda, e a linha que liga os cartões fica colorida até a etapa atual. A
    legenda não entra na imagem: fica uma só, em texto, no topo do roadmap."""
    T = TEMAS[tema]
    m, p = (12, 20) if largura > 400 else (8, 12)   # m: folga para a sombra da caixa
    x0, y, iw = m + p, m + p, largura - 2 * (m + p)
    pt, en = titulo
    corpo = []
    if mede(f"{pt} · {en}", 18) * 1.05 <= iw:
        corpo.append(f'<text x="{x0}" y="{y + 18}" font-size="18" font-weight="700" fill="{T["texto"]}">{escape(pt)}'
                     f'<tspan font-weight="400" fill="{T["suave"]}"> · {escape(en)}</tspan></text>')
        y += 18
    else:
        corpo.append(f'<text x="{x0}" y="{y + 18}" font-size="18" font-weight="700" fill="{T["texto"]}">{escape(pt)}</text>'
                     f'<text x="{x0}" y="{y + 40}" font-size="15" fill="{T["suave"]}">{escape(en)}</text>')
        y += 40
    y += 20
    gx, gy = (24 if colunas > 2 else 12), 22
    cw, ch = (iw - (colunas - 1) * gx) / colunas, max(map(altura_cartao, cartoes))
    pos = []
    for i in range(len(cartoes)):
        fileira, k = divmod(i, colunas)
        col = colunas - 1 - k if fileira % 2 else k
        pos.append((x0 + col * (cw + gx), y + fileira * (ch + gy)))
    if len(cartoes) > 1:
        centros = [f"{px + cw / 2:g},{py + ch / 2:g}" for px, py in pos]
        andamento = [i for i, c in enumerate(cartoes) if c["status"] == "estudando"]
        feitas = [i for i, c in enumerate(cartoes) if c["status"] == "concluido"]
        atual = (andamento or feitas[-1:] or [0])[0]
        linha = ('<polyline points="{}" fill="none" stroke="{}" stroke-width="3"'
                 ' stroke-linejoin="round" stroke-linecap="round"/>')
        corpo.append(linha.format(" ".join(centros), T["trilho"]))
        if atual:
            corpo.append(linha.format(" ".join(centros[:atual + 1]), T["estudando"][0]))
    corpo += [cartao(c, px, py, cw, ch, T) for c, (px, py) in zip(cartoes, pos)]
    fileiras = -(-len(cartoes) // colunas)
    altura = round(y + fileiras * ch + (fileiras - 1) * gy + p + m)
    (c1, c2), (sombra, opacidade) = T["caixa"], T["sombra"]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}"'
        f' role="img" aria-label="{escape(texto_alt)}"><title>{escape(texto_alt)}</title><style>{CSS}</style><defs>'
        f'<linearGradient id="caixa" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/>'
        f'<stop offset="1" stop-color="{c2}"/></linearGradient>'
        f'<filter id="sombra" x="-10%" y="-10%" width="120%" height="120%"><feDropShadow dx="0" dy="2"'
        f' stdDeviation="5" flood-color="{sombra}" flood-opacity="{opacidade}"/></filter>'
        '<filter id="brilho" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="5"/></filter>'
        f'</defs><rect x="{m}" y="{m}" width="{largura - 2 * m}" height="{altura - 2 * m}" rx="16" fill="url(#caixa)"'
        f' stroke="{T["contorno"]}" filter="url(#sombra)"/>{"".join(corpo)}</svg>\n'
    )


def resumo(trilha):
    """Texto alternativo: o status e a contagem de cada etapa, em PT e EN."""
    pt, en = [], []
    for e in trilha.get("etapas") or []:
        c = dados_cartao(e)
        numero = c["numero"]
        nome_pt, nome_en = rotulo_curto(e)
        st_pt, st_en = STATUS[c["status"]].split(" ", 1)[1].split(" / ")
        conta_pt = f", {c['feitos']} de {c['total']} subtemas" if c["total"] else ""
        conta_en = f", {c['feitos']} of {c['total']} subtopics" if c["total"] else ""
        pt.append(" ".join(filter(None, [numero, nome_pt])) + f": {st_pt.lower()}{conta_pt}")
        en.append(" ".join(filter(None, [numero, nome_en or nome_pt])) + f": {st_en.lower()}{conta_en}")
    titulo = junta(trilha.get("curto") or trilha.get("titulo"), " · ")
    return f"{titulo}. " + "; ".join(pt) + ". / " + "; ".join(en) + "."


def imagens(dados):
    """{caminho do arquivo: svg} das trilhas em sequência, nas 4 versões."""
    saida = {}
    for trilha in dados.get("trilhas") or []:
        if not em_sequencia(trilha):
            continue
        cartoes = list(map(dados_cartao, trilha["etapas"]))
        par = trilha.get("curto") or trilha.get("titulo") or {}
        titulo = (texto(par.get("pt")), texto(par.get("en")))
        texto_alt = resumo(trilha)
        versoes = (("", 4, 800), ("-celular", 2, 280))
        for tema in TEMAS:
            for sufixo, colunas, largura in versoes:
                arquivo = f"{PASTA}/{texto(trilha.get('id')) or 'trilha'}{sufixo}-{tema}.svg"
                if arquivo in saida:
                    raise SystemExit(f"Duas trilhas gerariam {arquivo}: dê um id diferente a cada trilha")
                saida[arquivo] = desenha(titulo, cartoes, colunas, largura, tema, texto_alt)
    return saida


def figura(trilha, svgs):
    """<picture> com as 4 versões. O ?v= muda quando a imagem muda, para o
    cache do GitHub não mostrar uma versão velha."""
    base = f"{PASTA}/{texto(trilha.get('id')) or 'trilha'}"

    def url(sufixo):
        arquivo = f"{base}{sufixo}.svg"
        return f"{RAW}{arquivo}?v={hashlib.sha1(svgs[arquivo].encode()).hexdigest()[:8]}"

    return "\n".join([
        "<picture>",
        f'  <source media="(max-width: {QUEBRA}px) and (prefers-color-scheme: dark)" srcset="{url("-celular-escuro")}">',
        f'  <source media="(max-width: {QUEBRA}px)" srcset="{url("-celular-claro")}">',
        f'  <source media="(prefers-color-scheme: dark)" srcset="{url("-escuro")}">',
        f'  <img src="{url("-claro")}" alt="{escape(resumo(trilha))}">',
        "</picture>",
    ])


def etapa(e):
    s = status(e)
    numero = texto(e.get("numero"))
    titulo = " · ".join(filter(None, [numero, nome(e)]))
    rotulo = " — ".join(filter(None, [titulo and f"<b>{titulo}</b>", STATUS.get(s)]))
    feitos, total = conta(e.get("subtemas"))
    if total:
        rotulo += f" · {feitos}/{total}" + (" ✅" if feitos else "")
    corpo = [b for b in (
        bilingue(e.get("conteudo")), bilingue(e.get("nota")),
        progresso(e), subtemas_recolhidos(e.get("subtemas")), onde(e.get("onde")),
    ) if b]
    if not numero and not total:  # etapa avulsa e sem subtemas: bloco simples
        return "\n\n".join(filter(None, [rotulo, *corpo]))
    abre = " open" if s == "estudando" else ""
    return "\n\n".join([f"<details{abre}>\n<summary>{rotulo}</summary>", *corpo, "</details>"])


def painel(dados, data, svgs):
    _, estrela = usados(dados)
    blocos = [" · ".join([*(STATUS[s] for s in chaves_legenda(dados)), *([ESTRELA] if estrela else [])])]
    for trilha in dados.get("trilhas") or []:
        etapas = trilha.get("etapas") or []
        titulo = junta(trilha.get("titulo"), " · ")
        if em_sequencia(trilha):  # a imagem já traz o título da trilha
            blocos.append(figura(trilha, svgs))
            blocos += list(filter(None, [onde_estou(trilha)]))
            if texto(dados.get("painel")) and trilha is dados["trilhas"][0]:
                blocos.append(f'<sub>✏️ <a href="{escape(dados["painel"])}">Atualizar progresso · Update progress</a></sub>')
        elif titulo and etapas:
            blocos.append(f"#### {titulo}")
        blocos += [b for b in map(etapa, etapas) if b]
    blocos += list(filter(None, [extras(dados.get("extras"))]))
    blocos.append(
        f"<sub>Atualizado em / Updated on {data:%d/%m/%Y} · gerado automaticamente a partir do"
        ' <a href="estudos.yml">estudos.yml</a> / auto-generated from <a href="estudos.yml">estudos.yml</a></sub>'
    )
    return "\n".join([
        INICIO,
        "<!-- Gerado a partir do estudos.yml pelo workflow painel-estudos.yml."
        " Não edite aqui: edite o estudos.yml. -->",
        "",
        "\n\n".join(blocos),
        FIM,
    ])


def hoje_brasilia():
    # O Brasil não tem horário de verão desde 2019: UTC-3 o ano todo.
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).date()


def secao_de_cards(itens, pasta, inicio, fim, comentario, depois=()):
    """Um card por item, lado a lado, com as versões clara e escura trocadas
    pelo <picture>. Devolve (bloco do README, {arquivo: svg})."""
    itens = [{"pt": texto(i.get("pt")), "en": texto(i.get("en"))} for i in itens]
    dados_cards, svgs = cartoes_agora(itens)
    arquivos = {f"{pasta}/card-{n}-{tema}.svg": svg for (n, tema), svg in svgs.items()}

    def url(n, tema):
        arquivo = f"{pasta}/card-{n}-{tema}.svg"
        return f"{RAW}{arquivo}?v={hashlib.sha1(arquivos[arquivo].encode()).hexdigest()[:8]}"

    figuras = []
    for n, c in enumerate(dados_cards, 1):
        figura = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{url(n, "escuro")}">'
                  f'<img src="{url(n, "claro")}" width="{LARGURA_CARD}" alt="{escape(texto_alt(c))}"></picture>')
        figuras.append("  " + (f'<a href="{escape(c["link"])}">{figura}</a>' if c["link"] else figura))
    corpo = ['<p align="center">', *figuras, "</p>"] if figuras else []
    bloco = "\n".join([inicio, f"<!-- {comentario} -->", "", *corpo, *depois, fim])
    return bloco, arquivos


def agora(dados):
    """Seção Agora · Now."""
    return secao_de_cards(dados.get("agora") or [], PASTA_AGORA, AGORA_INICIO, AGORA_FIM,
                 "Gerado a partir do estudos.yml (campo agora).")


def cursos(dados):
    """Etapas em andamento com um curso no 1º link do onde: itens "Cursando" no formato do Agora."""
    itens = []
    for trilha in dados.get("trilhas") or []:
        for e in trilha.get("etapas") or []:
            primeiro = (e.get("onde") or [{}])[0]
            if status(e) != "estudando" or not texto(primeiro.get("url")):
                continue
            (pt, en), url = lados(e.get("titulo")), texto(primeiro.get("url"))
            casa = lados(primeiro.get("nome"))[0].split(" · ")[0]
            feitos, total = conta(e.get("subtemas"))
            itens.append({"pt": f"📘 Cursando **[{pt}]({url})**, {casa} · {feitos} de {total} aulas",
                          "en": f"Taking **[{en}]({url})**, {casa} · {feitos} of {total} lessons"})
    return itens


def linha_conquistas(conquistas):
    """Linha de texto com as conquistas do GitHub (nível só quando passa de 1)."""
    if not conquistas:
        return []
    nomes = " · ".join(c["nome"] + (f" ×{c['nivel']}" if c.get("nivel", 1) > 1 else "") for c in conquistas)
    link = f"https://github.com/{RAW.split('/')[3]}?tab=achievements"
    return ['<p align="center">',
            f'  🏅 <a href="{link}">Conquistas no GitHub · GitHub achievements</a>: {escape(nomes)}',
            "</p>"]


def credenciais(dados, conquistas):
    """Seção Certificados e cursos: certificados, cursos em andamento e conquistas do
    GitHub (menos as do campo conquistas_ocultas)."""
    ocultas = set(dados.get("conquistas_ocultas") or [])
    conquistas = [c for c in conquistas if c["nome"] not in ocultas]
    return secao_de_cards([*(dados.get("certificados") or []), *cursos(dados)], PASTA_CREDENCIAIS,
                 CREDENCIAIS_INICIO, CREDENCIAIS_FIM,
                 "Gerado a partir do estudos.yml (campo certificados e etapas em andamento) e do conquistas.json.",
                 [""] + linha_conquistas(conquistas) if conquistas else ())


def substitui(readme, bloco, inicio=INICIO, fim=FIM):
    padrao = re.compile(re.escape(inicio) + r".*?" + re.escape(fim), re.S)
    if not padrao.search(readme):
        raise SystemExit(f"Marcadores {inicio} / {fim} não encontrados no README.md")
    return padrao.sub(lambda _: bloco, readme, count=1)


def data_do_estudos():
    # Mudança ainda não commitada (a issue do painel acabou de mexer no yml): é de hoje.
    if subprocess.run(["git", "diff", "--quiet", "--", "estudos.yml"]).returncode:
        return hoje_brasilia()
    saida = subprocess.run(
        ["git", "log", "-1", "--format=%cs", "--", "estudos.yml"],
        capture_output=True, text=True,
    ).stdout.strip()
    return datetime.date.fromisoformat(saida) if saida else datetime.date.today()


def teste():
    dados = {"trilhas": [
        {"id": "t", "titulo": {"pt": "Trilha", "en": "Track"}, "etapas": [
            {"numero": 1, "titulo": {"pt": "Lógica e sintaxe", "en": "Logic and syntax"},
             "status": "estudando", "conteudo": {"pt": "Conteúdo", "en": "Content"},
             "onde": [{"nome": "DartPad", "url": "https://dartpad.dev"},
                      {"nome": "Curso", "url": "https://c", "preco": "US$ 99"}],
             "subtemas": [
                 {"nome": "Variables", "url": "https://v", "itens": [
                     {"nome": "Null safety", "status": "concluido", "estrela": True, "url": "https://v#n"},
                     {"nome": {"pt": "`final` × `const`", "en": "`final` vs `const`"}, "status": "estudando",
                      "estrela": True, "url": "https://v#f"},
                 ]},
                 {"nome": {"pt": "Ramos", "en": "Branches"}},
                 {"nome": "Pronto <T>", "codigo": "https://g", "itens": [
                     {"nome": "A", "status": "concluido", "codigo": "https://g/a"}]},
             ]},
            {"numero": 2, "titulo": {"pt": "Tópico novo", "en": "New topic"}, "status": "a_comecar",
             "conteudo": {"pt": "Só em português"}, "onde": []},
            {"numero": 3, "titulo": {"pt": "Sem status", "en": ""}, "progresso": 40, "proximo": "PREENCHER"},
        ]},
        {"id": "dados", "titulo": {"pt": "Dados", "en": "Data"}, "etapas": [
            {"titulo": {"pt": "Databricks", "en": "Databricks"}, "status": "pausado",
             "nota": {"pt": "Pausei.", "en": "Paused."}, "onde": []},
            {"titulo": {"pt": "AWS", "en": "AWS"}, "status": "a_comecar", "subtemas": [{"nome": "M1"}]},
            {"titulo": {"pt": "Git a fundo", "en": "Git in depth"}, "subtemas": [{"nome": "G1"}]},
        ]},
    ], "extras": [
        {"nome": "Udemy", "url": "https://u", "preco": "pago",
         "nota": {"pt": "Só em promoção", "en": "Only on sale"}},
    ]}
    svgs = imagens(dados)
    md = painel(dados, datetime.date(2026, 9, 24), svgs)
    assert md.splitlines()[3] == " · ".join([*STATUS.values(), ESTRELA])
    # A trilha em sequência vira imagem, que já traz o título: sem #### repetido. A avulsa (Dados)
    # fica só na lista, com o título em ####. A legenda é uma só, em texto, no topo.
    assert "#### Trilha · Track" not in md and "#### Dados · Data" in md
    assert "mermaid" not in md and md.count("<picture>") == 1
    assert (f'<source media="(max-width: {QUEBRA}px) and (prefers-color-scheme: dark)"'
            f' srcset="{RAW}{PASTA}/t-celular-escuro.svg?v=') in md
    assert f'<img src="{RAW}{PASTA}/t-claro.svg?v=' in md
    assert 'alt="Trilha · Track. 1 Lógica: em andamento, 2 de 4 subtemas; 2 Tópico novo: pendente;' in md
    assert "/ 1 Logic: in progress, 2 of 4 subtopics;" in md
    assert sorted(svgs) == sorted(f"{PASTA}/t{v}-{tema}.svg" for v in ("", "-celular") for tema in TEMAS)
    for arquivo, svg in svgs.items():
        ElementTree.fromstring(svg)                               # XML válido
        assert len(svg.encode()) < 40_000, arquivo
        assert min(map(float, re.findall(r'font-size="([\d.]+)"', svg))) >= 13, arquivo
        assert "prefers-reduced-motion" in svg and "None" not in svg, arquivo
    t, cel = svgs[f"{PASTA}/t-claro.svg"], svgs[f"{PASTA}/t-celular-claro.svg"]
    assert 'width="800"' in t and 'width="280"' in cel
    assert t.count("<polyline") == 1                              # a etapa 1 é a atual: nada pintado
    assert t.count('class="pulso"') == 1 and ">50%</text>" in t and ">2/4</text>" in t
    assert "Em andamento" not in t and "Pendente" not in cel     # sem legenda dentro da imagem
    sem_pausa = {"trilhas": [{"id": "s", "etapas": [{"numero": n, "status": "a_comecar"} for n in (1, 2)]}]}
    assert painel(sem_pausa, datetime.date(2026, 9, 24), imagens(sem_pausa)).splitlines()[3] == (
        "✅ Concluído / Done · 🔄 Em andamento / In progress · ⬜ Pendente / To do")  # sem pausa nem ⭐: 3 estados
    tres = {"id": "u", "etapas": [{"numero": n, "status": s}
                                  for n, s in ((1, "concluido"), (2, "concluido"), (3, "estudando"))]}
    pintada = imagens({"trilhas": [tres]})[f"{PASTA}/u-claro.svg"]
    assert pintada.count("<polyline") == 2 and 'stroke="#8a6210" stroke-width="3"' in pintada
    try:
        dupla = {"etapas": [{"numero": 1}, {"numero": 2}]}
        imagens({"trilhas": [dupla, dupla]})
    except SystemExit as erro:
        assert "id" in str(erro)
    else:
        raise AssertionError("duas trilhas sem id deveriam falhar")
    # Etapa atual e o grupo do item em andamento abertos; o resto recolhido (AWS e Git: avulsas com subtemas).
    assert md.count("<details open>") == 2 and md.count("<details>") == 5
    assert "Logic and syntax</b> — 🔄 Em andamento / In progress · 2/4 ✅</summary>" in md
    assert "**Progresso / Progress:** `█████░░░░░` 50% · 2/4 ✅ · ⭐ 1/2" in md
    assert ('<details open>\n<summary>🔄 <b><a href="https://v">Variables</a></b> · 1/2</summary>\n\n'
            "- ✅ ⭐ [Null safety](https://v#n)\n- 🔄 ⭐ **[`final` × `const` · `final` vs `const`](https://v#f)**\n\n</details>") in md
    assert ("</details>\n\n- ⬜ Ramos · Branches\n\n<details>\n<summary>✅ <b>Pronto &lt;T&gt;</b> · 1/1 · "
            '<a href="https://g">código / code</a></summary>\n\n- ✅ A · [código / code](https://g/a)\n\n</details>') in md
    assert ("📍 **Agora / Now:** [`final` × `const`](https://v#f) · Variables · etapa 1<br>\n"
            "<em>`final` vs `const` · Variables · stage 1</em>") in md and md.count("📍") == 1
    assert "[Curso](https://c) (US$ 99)" in md
    assert "<b>AWS</b> — ⬜ Pendente / To do · 0/1</summary>" in md and "- ⬜ M1" in md
    assert "⭐ 0/" not in md                                       # sem ⭐ na etapa: sem contador de ⭐
    assert "#### Extras\n\n- [Udemy](https://u) (pago) — Só em promoção · <em>Only on sale</em>" in md
    assert "Conteúdo<br>\n<em>Content</em>" in md
    assert "Só em português\n" in md and "<em></em>" not in md
    assert "**Onde / Where:** [DartPad](https://dartpad.dev)" in md and md.count("Onde / Where") == 1
    assert "<b>Databricks</b> — ⏸️ Pausado / Paused" in md
    assert "Pausei.<br>\n<em>Paused.</em>" in md
    assert "Updated on 24/09/2026" in md
    for proibido in ("PREENCHER", "progresso", "None", "[]", "{}", "<b></b>"):
        assert proibido not in md, proibido

    def gera(d):  # o que o main monta antes de gravar qualquer arquivo
        return painel(d, datetime.date(2026, 9, 24), imagens(d))

    try:
        gera({"trilhas": [{"etapas": [{"status": "estudnado"}]}]})
    except SystemExit as erro:
        assert "estudnado" in str(erro)
    else:
        raise AssertionError("status inválido deveria falhar")
    try:
        gera({"trilhas": [{"etapas": [{"subtemas": [{"nome": "X", "status": "feito"}]}]}]})
    except SystemExit as erro:
        assert "'feito' em 'X'" in str(erro)
    else:
        raise AssertionError("status inválido em subtema deveria falhar")
    assert "Atualizar progresso" not in md
    com_link = painel({**dados, "painel": "https://x/issues/1"}, datetime.date(2026, 9, 24), svgs)
    assert com_link.count('<a href="https://x/issues/1">Atualizar progresso · Update progress</a>') == 1
    lista_agora, cards = agora({"agora": [
        {"pt": "📱 Dev na **[ília](https://ilia.digital)**", "en": "Dev at **ília**"},
        {"pt": "Só PT", "en": "PREENCHER"},
        {"pt": "", "en": "Só EN"},
    ]})
    assert sorted(cards) == sorted(f"{PASTA_AGORA}/card-{n}-{tema}.svg" for n in (1, 2) for tema in TEMAS)
    assert lista_agora.count("<picture>") == 2 and "Só EN" not in lista_agora and "PREENCHER" not in lista_agora
    assert (f'<source media="(prefers-color-scheme: dark)" srcset="{RAW}{PASTA_AGORA}/card-1-escuro.svg?v='
            in lista_agora)
    assert f'<img src="{RAW}{PASTA_AGORA}/card-2-claro.svg?v=' in lista_agora
    assert 'alt="Dev na ília (Agora) / Dev at ília (Now)"' in lista_agora
    assert lista_agora.count("<a href=") == 1 and '<a href="https://ilia.digital"><picture>' in lista_agora
    assert agora({"agora": []})[0] == f"{AGORA_INICIO}\n<!-- Gerado a partir do estudos.yml (campo agora). -->\n\n{AGORA_FIM}"
    trocado = substitui(f"a\n{AGORA_INICIO}\nvelho\n{AGORA_FIM}\nb", lista_agora, AGORA_INICIO, AGORA_FIM)
    assert "velho" not in trocado and trocado.startswith("a\n") and trocado.endswith("\nb")
    readme = f"antes\n{INICIO}\nvelho\n{FIM}\ndepois"
    novo = substitui(readme, md)
    assert novo.startswith("antes\n") and novo.endswith("\ndepois") and "velho" not in novo
    try:
        substitui("sem marcadores", md)
    except SystemExit:
        pass
    else:
        raise AssertionError("deveria falhar sem marcadores")
    # Certificados, cursos em andamento e conquistas.
    trilhas = {"trilhas": [{"etapas": [
        {"titulo": {"pt": "Lógica", "en": "Logic"}, "status": "estudando",
         "subtemas": [{"nome": "a", "status": "concluido"}, {"nome": "b"}],
         "onde": [{"nome": "Alura · Lógica com JS", "url": "https://alura/x"}]},
        {"titulo": "Sem curso", "status": "estudando", "onde": [{"nome": "Livro"}]},
        {"titulo": "Parado", "status": "pausado", "onde": [{"nome": "Alura", "url": "https://alura/y"}]}]}]}
    assert cursos(trilhas) == [{"pt": "📘 Cursando **[Lógica](https://alura/x)**, Alura · 1 de 2 aulas",
                                "en": "Taking **[Logic](https://alura/x)**, Alura · 1 of 2 lessons"}]
    assert linha_conquistas([]) == []
    linha = "\n".join(linha_conquistas([{"nome": "Pull Shark", "nivel": 2}, {"nome": "YOLO", "nivel": 1}]))
    assert "Pull Shark ×2 · YOLO" in linha and "×1" not in linha
    assert 'href="https://github.com/IsaacGomes260653?tab=achievements"' in linha
    bloco, svgs = credenciais({**trilhas, "certificados": [{"pt": "🎓 Concluí o **[Curso](https://c)**, Cisco"}]},
                              [{"nome": "YOLO", "nivel": 1}])
    assert sorted(svgs) == sorted(f"{PASTA_CREDENCIAIS}/card-{n}-{t}.svg" for n in (1, 2) for t in TEMAS)
    assert bloco.startswith(CREDENCIAIS_INICIO) and bloco.endswith(CREDENCIAIS_FIM)
    assert bloco.count("<picture>") == 2 and "(Concluído) /" in bloco and "(Em curso) /" in bloco and "YOLO" in bloco
    assert "🏅" not in credenciais({}, [])[0]  # sem conquistas, sem linha
    sem_yolo = credenciais({"conquistas_ocultas": ["YOLO"]}, [{"nome": "YOLO"}, {"nome": "Quickdraw", "nivel": 1}])[0]
    assert "Quickdraw" in sem_yolo and "YOLO" not in sem_yolo
    assert "🏅" not in credenciais({"conquistas_ocultas": ["YOLO"]}, [{"nome": "YOLO"}])[0]
    print("ok")


if __name__ == "__main__":
    if "--teste" in sys.argv:
        teste()
        sys.exit()
    dados = json.load(sys.stdin)
    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    # Monta tudo antes de abrir para escrita: se o yml tiver um status
    # inválido, o README e as imagens ficam intactos em vez de serem apagados.
    svgs = imagens(dados)
    novo = substitui(readme, painel(dados, data_do_estudos(), svgs))
    if "agora" in dados:
        bloco, cards = agora(dados)
        novo = substitui(novo, bloco, AGORA_INICIO, AGORA_FIM)
        # Item que saiu do Agora leva o card junto.
        for velho in os.listdir(PASTA_AGORA) if os.path.isdir(PASTA_AGORA) else []:
            if f"{PASTA_AGORA}/{velho}" not in cards:
                os.remove(f"{PASTA_AGORA}/{velho}")
        svgs.update(cards)
    if CREDENCIAIS_INICIO in readme:
        conquistas = []
        if os.path.exists(CONQUISTAS):
            with open(CONQUISTAS, encoding="utf-8") as f:
                conquistas = json.load(f)
        bloco, cards = credenciais(dados, conquistas)
        novo = substitui(novo, bloco, CREDENCIAIS_INICIO, CREDENCIAIS_FIM)
        for velho in os.listdir(PASTA_CREDENCIAIS) if os.path.isdir(PASTA_CREDENCIAIS) else []:
            if f"{PASTA_CREDENCIAIS}/{velho}" not in cards:
                os.remove(f"{PASTA_CREDENCIAIS}/{velho}")
        svgs.update(cards)
    # Trilha que deixou de ter imagem (ou mudou de id) leva as imagens velhas junto.
    for velho in os.listdir(PASTA) if os.path.isdir(PASTA) else []:
        if velho.endswith(".svg") and f"{PASTA}/{velho}" not in svgs:
            os.remove(f"{PASTA}/{velho}")
    for arquivo, svg in svgs.items():
        os.makedirs(os.path.dirname(arquivo), exist_ok=True)
        with open(arquivo, "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
    with open("README.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(novo)
