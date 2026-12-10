"""Enfeites do README: a frase digitando e a divisória entre as seções.

Os dois saem nas cores do brand/tokens.json e no tema claro e no escuro, em
assets/enfeites/. O texto vira contorno da Mona Sans (glifos.json), com as
mesmas funções dos cards do Agora, porque o GitHub não carrega fontes em imagens.

- digitando-{tema}.svg: as FRASES, uma de cada vez, letra por letra, com cursor.
  A animação é SMIL (vale dentro de <img> em todos os navegadores); com
  prefers-reduced-motion, a camada animada some e fica só a 1ª frase, parada.
- divisoria-{tema}.svg: fio dourado com o redemoinho e a estrela da Noite
  Estrelada no centro; uma onda de brilho sai do redemoinho e as estrelas
  piscam. Só transform e opacity; com prefers-reduced-motion, tudo para.

    python3 .github/scripts/enfeites.py          gera os 4 arquivos
    python3 .github/scripts/enfeites.py --teste  autoteste
"""

import math
import os
import sys
from html import escape
from xml.etree import ElementTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agora import TEMAS, escreve, mede, tokens  # noqa: E402

SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "enfeites")
NOITE = tokens()["noite"]

# Uma frase por vez, alternando português e inglês. Até ~60 letras cabem.
FRASES = [
    "Troquei planilhas de obra por um app offline",
    "Swapped job-site sheets for an offline app",
    "Estudando JavaScript, base para o Dart",
    "Studying JavaScript as groundwork for Dart",
]

# ---------------------------------------------------------------- frase digitando

ALTURA, TAM, PESO = 44, 22, 450
LETRA, PAUSA, VAZIO = 0.055, 1.8, 0.4  # segundos por letra, com a frase inteira e com a linha vazia
BASE = ALTURA / 2 + TAM * 0.35
# Só a largura da frase mais longa (mais o cursor): no celular, a imagem encolhe menos.
LARGURA = round(max(mede(f, TAM, PESO) for f in FRASES)) + 24


def avancos(frase):
    """Posição x (px) do fim de cada letra, a partir do começo da frase."""
    x, saida = 0.0, []
    for c in frase:
        x += mede(c, TAM, PESO)
        saida.append(round(x, 1))
    return saida


def roteiro(frases):
    """(duração do ciclo, [(início, [fins das letras], x inicial)] por frase)."""
    t, saida = 0.0, []
    for f in frases:
        xs = avancos(f)
        saida.append((t, xs, round((LARGURA - xs[-1]) / 2, 1)))
        t += len(f) * LETRA + PAUSA + VAZIO
    return round(t, 3), saida


def tempos(pares, total):
    """keyTimes e values de um <animate> discreto: cada valor vale do seu tempo até o próximo."""
    kt = ";".join(f"{t / total:.4f}" for t, _ in pares)
    return kt, ";".join(str(v) for _, v in pares)


def digitando(tema):
    T = TEMAS[tema]
    cor, usados = T["ouro"], {}
    total, frases = roteiro(FRASES)
    camadas, cursor = [], []
    for i, (frase, (ini, xs, x0)) in enumerate(zip(FRASES, frases)):
        texto = escreve(frase, x0, BASE, TAM, PESO, cor, usados)
        # A máscara abre até o fim da letra j no tempo ini + j·LETRA e fecha depois da pausa.
        pares = [(0, 0), *((ini + j * LETRA, w + 1) for j, w in enumerate(xs, 1)),
                 (ini + len(xs) * LETRA + PAUSA, 0)]
        kt, vals = tempos(pares, total)
        camadas.append(
            f'<clipPath id="m{i}"><rect x="{x0 - 1}" y="0" width="0" height="{ALTURA}">'
            f'<animate attributeName="width" dur="{total}s" repeatCount="indefinite" calcMode="discrete"'
            f' keyTimes="{kt}" values="{vals}"/></rect></clipPath>'
            f'<g clip-path="url(#m{i})">{texto}</g>'
        )
        cursor += [(ini + j * LETRA, round(x0 + w + 2, 1)) for j, w in enumerate([0, *xs])]
    kt, vals = tempos(cursor, total)
    vals = ";".join(f"{v} 0" for v in vals.split(";"))
    parada = escreve(FRASES[0], frases[0][2], BASE, TAM, PESO, cor, usados)
    alt = " · ".join(FRASES)
    defs = "".join(f'<path id="{n}" d="{d}"/>' for n, d in usados.items())
    css = (".parado{display:none}"
           "@media (prefers-reduced-motion:reduce){.vivo{display:none}.parado{display:inline}}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGURA}" height="{ALTURA}" viewBox="0 0 {LARGURA} {ALTURA}"'
        f' role="img" aria-label="{escape(alt)}"><title>{escape(alt)}</title><style>{css}</style><defs>{defs}</defs>'
        f'<g class="vivo">{"".join(camadas)}'
        f'<g><animateTransform attributeName="transform" type="translate" dur="{total}s" repeatCount="indefinite"'
        f' calcMode="discrete" keyTimes="{kt}" values="{vals}"/>'
        f'<rect x="0" y="{BASE - TAM * 0.85:.1f}" width="2" height="{TAM * 1.05:.1f}" rx="1" fill="{cor}">'
        f'<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/>'
        f'</rect></g></g><g class="parado">{parada}</g></svg>\n'
    )


# ---------------------------------------------------------------- divisória

DL, DA = 820, 28  # a largura do painel de estatísticas
CX, CY = DL / 2, DA / 2
ESTRELAS = ((-268, -5, 0.0), (-150, 4, 1.7), (172, -4, 0.9), (290, 5, 2.6))  # dx, dy, atraso (s)


def espiral(voltas, r0, passo, giro=0.0):
    """Redemoinho: espiral de Arquimedes como polilinha, a partir do centro."""
    pontos, n = [], int(voltas * 36)
    for k in range(n + 1):
        a = k / 36 * 2 * math.pi
        r = r0 + passo * a
        pontos.append(f"{CX + r * math.cos(a + giro):.1f} {CY + r * math.sin(a + giro):.1f}")
    return "M" + "L".join(pontos)


def estrela(x, y, r):
    """Estrela de quatro pontas, como as do banner."""
    q = r * 0.28
    return (f"M{x:g} {y - r:g}Q{x + q:g} {y - q:g} {x + r:g} {y:g}Q{x + q:g} {y + q:g} {x:g} {y + r:g}"
            f"Q{x - q:g} {y + q:g} {x - r:g} {y:g}Q{x - q:g} {y - q:g} {x:g} {y - r:g}Z")


def divisoria(tema):
    T = TEMAS[tema]
    escuro = tema == "escuro"
    ouro = T["ouro_forma"] if escuro else T["ouro"]
    arco, traco = (NOITE["cobalto"], NOITE["brilho"]) if escuro else (NOITE["ultramar"], NOITE["cobalto"])
    luz = NOITE["estrela"] if escuro else T["ouro_forma"]
    brilho = NOITE["brilho"] if escuro else T["ouro_forma"]
    vao = 22  # espaço do redemoinho no meio do fio
    css = (
        ".tw{transform-box:fill-box;transform-origin:center;animation:tw 4.8s ease-in-out infinite}"
        "@keyframes tw{0%,100%{opacity:.35;transform:scale(.7)}50%{opacity:1;transform:scale(1)}}"
        ".onda{animation:onda 9s cubic-bezier(.45,0,.25,1) infinite;opacity:0}"
        f"@keyframes onda{{0%{{transform:translateX(0);opacity:0}}8%{{opacity:1}}"
        f"45%{{transform:translateX({CX - vao - 70:.0f}px);opacity:0}}100%{{transform:translateX({CX - vao - 70:.0f}px);opacity:0}}}}"
        "@media (prefers-reduced-motion:reduce){.tw,.onda{animation:none}.vivo{display:none}}"
    )
    estrelas = "".join(
        f'<path class="tw" style="animation-delay:{d}s" d="{estrela(CX + dx, CY + dy, 3)}" fill="{luz}"/>'
        for dx, dy, d in ESTRELAS
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{DL}" height="{DA}" viewBox="0 0 {DL} {DA}" role="img"'
        f' aria-label="Divisória / Divider"><title>Divisória / Divider</title><style>{css}</style><defs>'
        f'<linearGradient id="fe" x1="0" x2="1"><stop offset="0" stop-color="{ouro}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{ouro}" stop-opacity=".6"/></linearGradient>'
        f'<linearGradient id="fd" x1="1" x2="0"><stop offset="0" stop-color="{ouro}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{ouro}" stop-opacity=".6"/></linearGradient>'
        f'<linearGradient id="br"><stop offset="0" stop-color="{brilho}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{brilho}"/><stop offset="1" stop-color="{brilho}" stop-opacity="0"/></linearGradient>'
        f'</defs>'
        f'<rect x="0" y="{CY - .5}" width="{CX - vao}" height="1" fill="url(#fe)"/>'
        f'<rect x="{CX + vao}" y="{CY - .5}" width="{CX - vao}" height="1" fill="url(#fd)"/>'
        f'<g class="vivo"><rect class="onda" x="{CX + vao}" y="{CY - 1}" width="70" height="2" fill="url(#br)"/>'
        f'<g transform="matrix(-1 0 0 1 {DL} 0)"><rect class="onda" x="{CX + vao}" y="{CY - 1}" width="70" height="2"'
        f' fill="url(#br)"/></g></g>'
        f'<path d="{espiral(1.6, 1.2, 1.15)}" fill="none" stroke="{arco}" stroke-width="1.6" stroke-linecap="round"/>'
        f'<path d="{espiral(1.1, 1.2, 1.15, math.pi)}" fill="none" stroke="{traco}" stroke-width="1.1"'
        f' stroke-linecap="round"/>'
        f'<path d="{estrela(CX + 16, CY - 8, 3.4)}" fill="{luz}"/>{estrelas}</svg>\n'
    )


# ---------------------------------------------------------------- saída e autoteste

def arquivos():
    return {f"{nome}-{tema}.svg": gera(tema) for nome, gera in (("digitando", digitando), ("divisoria", divisoria))
            for tema in TEMAS}


def teste():
    total, frases = roteiro(FRASES)
    assert all(xs[-1] <= LARGURA - 20 for _, xs, _ in frases), "frase larga demais"
    assert total == round(sum(len(f) * LETRA + PAUSA + VAZIO for f in FRASES), 3)
    svgs = arquivos()
    assert sorted(svgs) == sorted(f"{n}-{t}.svg" for n in ("digitando", "divisoria") for t in TEMAS)
    for nome, svg in svgs.items():
        raiz = ElementTree.fromstring(svg)
        ids = {e.get("id") for e in raiz.iter() if e.get("id")}
        assert all(u.get("href")[1:] in ids for u in raiz.iter("{http://www.w3.org/2000/svg}use")), nome
        assert "prefers-reduced-motion" in svg and "None" not in svg and len(svg.encode()) < 40_000, nome
        for a in raiz.iter():
            if a.get("keyTimes"):
                kt = [float(k) for k in a.get("keyTimes").split(";")]
                assert kt[0] == 0 and kt == sorted(kt) and kt[-1] <= 1, (nome, kt)
                assert len(kt) == len(a.get("values").split(";")), nome
    assert 'fill="#8a6210"' in svgs["digitando-claro.svg"] and 'fill="#e8b84a"' in svgs["digitando-escuro.svg"]
    assert svgs["digitando-claro.svg"].count("<clipPath") == len(FRASES)
    print("enfeites: ok")


if __name__ == "__main__":
    if "--teste" in sys.argv:
        teste()
    else:
        os.makedirs(SAIDA, exist_ok=True)
        for nome, svg in arquivos().items():
            with open(os.path.join(SAIDA, nome), "w", encoding="utf-8", newline="\n") as f:
                f.write(svg)
