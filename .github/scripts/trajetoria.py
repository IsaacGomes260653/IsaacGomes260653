"""Linha do tempo "Trajetória" da seção Sobre mim do README.

Cada etapa tem o azulejo com o ícone dos cards do Agora, ligado à próxima por
um fio dourado; a etapa atual ganha a borda dourada e o ponto que pulsa dos
selos (o único movimento, parado para quem pede menos movimento). Texto em
contornos da Mona Sans, cores do brand/tokens.json, fundo transparente.

Saída em assets/trajetoria/: trajetoria-{tema}.svg (etapas lado a lado) e
trajetoria-celular-{tema}.svg (uma embaixo da outra).
    python3 .github/scripts/trajetoria.py          gera
    python3 .github/scripts/trajetoria.py --alt    texto alternativo do README
    python3 .github/scripts/trajetoria.py --teste  autoteste
"""

import os
import sys
from xml.etree import ElementTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agora import CSS, ICONES, TEMAS, escreve, mede  # noqa: E402

SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "trajetoria")

# (ícone, quando (pt, en), lugar, o que fiz (pt, en), atual). Só fatos já publicados no perfil.
# A formatura (dez/2028) fica no texto do Sobre mim: uma data futura no meio da linha embaralharia a ordem.
ETAPAS = [
    ("capacete", ("2026", "2026"), "GONAR Engenharia Civil", ("Criei o RanchoControl", "Built RanchoControl"), False),
    ("capelo", ("Em curso", "In progress"), "UniCEUB",
     ("Ciência da Computação", "Computer Science"), False),
    ("maleta", ("Agora", "Now"), "ília", ("Estagiário de Flutter", "Flutter intern"), True),
]

AZ, ICO = 44, 24  # azulejo e ícone
QUANDO, LUGAR, FEZ = 12, 16, 13  # corpos do texto
LAYOUTS = {"": 820, "-celular": 358}
RECUO = AZ + 16  # no celular, o texto fica à direita do azulejo


def linhas(etapa, largura):
    """As linhas de texto da etapa: (texto, corpo, peso, cor, recuo do ponto, espaço depois)."""
    _, (q_pt, q_en), lugar, (f_pt, f_en), atual = etapa
    ponto = 14 if atual else 0
    if q_pt == q_en:
        quando = [((q_pt, None), ponto)]
    elif ponto + mede(f"{q_pt} · {q_en}", QUANDO, 620) <= largura:
        quando = [((q_pt, q_en), ponto)]
    else:
        quando = [((q_pt, None), ponto), ((None, q_en), 0)]
    return quando, lugar, (f_pt, f_en)


def largura_do_texto(etapa, largura):
    """Até onde vai a linha mais longa da etapa."""
    quando, lugar, fez = linhas(etapa, largura)
    return max([mede(lugar, LUGAR, 620), *(mede(t, FEZ, 450) for t in fez),
                *(p + mede(" · ".join(x for x in q if x), QUANDO, 620) for q, p in quando)])


def bloco(etapa, x, y, largura, T, usados):
    """Desenha o texto da etapa a partir de (x, y) e devolve (partes, altura)."""
    quando, lugar, (f_pt, f_en) = linhas(etapa, largura)
    partes, y0 = [], y
    for (pt, en), ponto in quando:
        base = y + round(QUANDO * 0.8, 2)
        if ponto:  # o ponto dos selos, na altura do meio das letras
            cy = base - QUANDO * 0.36
            partes.append(f'<circle class="pulso" cx="{x + 4}" cy="{cy:g}" r="4" fill="{T["ouro"]}"/>'
                          f'<circle cx="{x + 4}" cy="{cy:g}" r="4" fill="{T["ouro"]}"/>')
        tx = x + ponto
        if pt:
            partes.append(escreve(pt, tx, base, QUANDO, 620, T["ouro"], usados))
            tx += mede(pt, QUANDO, 620) + 5
        if en:
            partes.append(escreve(f"· {en}" if pt else en, round(tx, 1), base, QUANDO, 450, T["suave"], usados))
        y += QUANDO + 6
    y += 2
    partes.append(escreve(lugar, x, y + round(LUGAR * 0.8, 2), LUGAR, 620, T["tinta"], usados))
    y += LUGAR + 8
    partes.append(escreve(f_pt, x, y + round(FEZ * 0.8, 2), FEZ, 450, T["apoio"], usados))
    y += FEZ + 5
    partes.append(escreve(f_en, x, y + round(FEZ * 0.8, 2), FEZ, 450, T["suave"], usados))
    y += FEZ
    return partes, y - y0


def azulejo(etapa, x, y, T):
    icone, *_, atual = etapa
    borda = f' stroke="{T["ouro"]}" stroke-width="1.5"' if atual else ""
    k = ICO / 24
    return (f'<rect x="{x:g}" y="{y:g}" width="{AZ}" height="{AZ}" rx="{AZ // 4}" fill="{T["azulejo"]}"{borda}/>'
            f'<g transform="translate({x + (AZ - ICO) / 2:g} {y + (AZ - ICO) / 2:g}) scale({k:g})" fill="none"'
            f' stroke="{T["ouro"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            f'{ICONES[icone]}</g>')


def fio(x1, y1, x2, y2, T):
    return (f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="{T["ouro"]}" stroke-opacity=".55"'
            f' stroke-width="1.5" stroke-linecap="round"/>')


def desenha(tema, sufixo):
    T = TEMAS[tema]
    larg = LAYOUTS[sufixo]
    usados, partes = {}, []
    if sufixo:  # celular: etapas empilhadas, fio vertical entre os azulejos
        y = 1
        for n, etapa in enumerate(ETAPAS):
            texto, alto = bloco(etapa, RECUO, y + 2, larg - RECUO, T, usados)
            partes += [azulejo(etapa, 1, y, T), *texto]
            fim = y + max(AZ, alto + 2)
            if n < len(ETAPAS) - 1:
                partes.append(fio(1 + AZ / 2, y + AZ + 8, 1 + AZ / 2, fim + 28 - 8, T))
            y = fim + 28
        altura = y - 28 + 1
    else:  # desktop: três colunas, fio horizontal na altura do centro dos azulejos
        col = larg / len(ETAPAS)
        altos = []
        for n, etapa in enumerate(ETAPAS):
            x = n * col + 1
            texto, alto = bloco(etapa, x, 1 + AZ + 18, col - 28, T, usados)
            partes += [azulejo(etapa, x, 1, T), *texto]
            altos.append(alto)
            if n < len(ETAPAS) - 1:
                partes.append(fio(x + AZ + 12, 1 + AZ / 2, x + col - 12, 1 + AZ / 2, T))
        altura = 1 + AZ + 18 + max(altos) + 2
        larg = round((len(ETAPAS) - 1) * col + 1 + max(AZ, largura_do_texto(ETAPAS[-1], col - 28)) + 2)  # centra o conjunto
    defs = "".join(f'<path id="{n}" d="{d}"/>' for n, d in usados.items())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{larg}" height="{altura:g}"'
            f' viewBox="0 0 {larg} {altura:g}" aria-hidden="true"><style>{CSS}</style>'
            f'<defs>{defs}</defs>{"".join(partes)}</svg>\n')


def alt():
    """Texto alternativo do README, em português e inglês."""
    pt = " → ".join(f"{lugar} ({q_pt.lower() if a else q_pt}): {f_pt}" for _, (q_pt, _), lugar, (f_pt, _), a in ETAPAS)
    en = " → ".join(f"{lugar} ({q_en.lower() if a else q_en}): {f_en}" for _, (_, q_en), lugar, (_, f_en), a in ETAPAS)
    return f"Trajetória: {pt} / Path: {en}"


def arquivos():
    return {f"trajetoria{s}-{t}.svg": desenha(t, s) for s in LAYOUTS for t in TEMAS}


def teste():
    assert all(icone in ICONES for icone, *_ in ETAPAS)
    assert sum(e[-1] for e in ETAPAS) == 1, "uma etapa atual só"
    svgs = arquivos()
    assert len(svgs) == 4
    for nome, svg in svgs.items():
        raiz = ElementTree.fromstring(svg)
        ids = {e.get("id") for e in raiz.iter() if e.get("id")}
        assert all(u.get("href")[1:] in ids for u in raiz.iter("{http://www.w3.org/2000/svg}use")), nome
        assert "None" not in svg and len(svg.encode()) < 60_000, (nome, len(svg.encode()))
        assert svg.count('class="pulso"') == 1 and "prefers-reduced-motion" in svg, nome
        assert svg.count("<line") == len(ETAPAS) - 1 and svg.count('stroke-width="1.5"') == len(ETAPAS), nome
    col = LAYOUTS[""] / len(ETAPAS) - 28  # nada passa da coluna no desktop nem da tela no celular
    for largura in (col, LAYOUTS["-celular"] - RECUO):
        for e in ETAPAS:
            assert largura_do_texto(e, largura) <= largura, (e[2], largura)
    assert "GONAR Engenharia Civil (2026): Criei o RanchoControl" in alt() and "ília (now): Flutter intern" in alt()
    print("trajetoria: ok")


if __name__ == "__main__":
    if "--teste" in sys.argv:
        teste()
    elif "--alt" in sys.argv:
        print(alt())
    else:
        os.makedirs(SAIDA, exist_ok=True)
        for nome, svg in arquivos().items():
            with open(os.path.join(SAIDA, nome), "w", encoding="utf-8", newline="\n") as f:
                f.write(svg)
