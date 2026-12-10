"""Enfeites do README: a frase digitando e a divisória entre as seções.

Os dois saem nas cores do brand/tokens.json e no tema claro e no escuro, em
assets/enfeites/. O texto vira contorno da Mona Sans (glifos.json), com as
mesmas funções dos cards do Agora, porque o GitHub não carrega fontes em imagens.

- digitando-{tema}.svg: as FRASES, uma de cada vez, letra por letra, com cursor.
  A animação é SMIL (vale dentro de <img> em todos os navegadores); com
  prefers-reduced-motion, a camada animada some e fica só a 1ª frase, parada.
- divisoria-{tema}.svg: fio dourado com o redemoinho e a estrela da Noite
  Estrelada no centro e estrelas paradas; o único movimento é uma onda de
  brilho que sai do redemoinho. Só transform e opacity; com
  prefers-reduced-motion, a onda para.
  Sai em duas larguras: desktop e celular (divisoria-celular-{tema}.svg).

    python3 .github/scripts/enfeites.py          gera os 6 arquivos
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
    "Estagiário de Flutter na ília",
    "Flutter intern at ília",
    "CI/CD com GitHub Actions nos meus projetos",
    "CI/CD with GitHub Actions in my projects",
    "Projetos web do banco de dados à interface",
    "Web projects from the database to the interface",
]

# ---------------------------------------------------------------- frase digitando

ALTURA, TAM, PESO = 44, 22, 450
LETRA, PAUSA, VAZIO = 0.055, 3.0, 0.4  # segundos por letra, com a frase inteira (tempo de ler) e com a linha vazia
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
    """(duração do ciclo, [(início, [fins das letras])] por frase)."""
    t, saida = 0.0, []
    for f in frases:
        saida.append((t, avancos(f)))
        t += len(f) * LETRA + PAUSA + VAZIO
    return round(t, 3), saida


def tempos(pares, total):
    """keyTimes e values de um <animate> discreto: cada valor vale do seu tempo até o próximo."""
    kt = ";".join(f"{t / total:.4f}" for t, _ in pares)
    return kt, ";".join(str(v) for _, v in pares)


def centro(w):
    return round((LARGURA - w) / 2, 1)


def digitando(tema):
    T = TEMAS[tema]
    cor, usados = T["ouro"], {}
    total, frases = roteiro(FRASES)
    camadas, cursor = [], []
    for i, (frase, (ini, xs)) in enumerate(zip(FRASES, frases)):
        texto = escreve(frase, 0, BASE, TAM, PESO, cor, usados)
        # Letra j no tempo ini + j·LETRA: a máscara abre até o fim dela e o trecho digitado
        # fica sempre centralizado, como as linhas do README. Depois da pausa, a máscara fecha.
        passos = [(ini + j * LETRA, w) for j, w in enumerate(xs, 1)]
        mascara = [(0, 0), *((t, w + 1) for t, w in passos), (ini + len(xs) * LETRA + PAUSA, 0)]
        desloca = [(0, f"{centro(0)} 0"), *((t, f"{centro(w)} 0") for t, w in passos)]
        (km, vm), (kd, vd) = tempos(mascara, total), tempos(desloca, total)
        camadas.append(
            f'<clipPath id="m{i}"><rect x="-1" y="0" width="0" height="{ALTURA}">'
            f'<animate attributeName="width" dur="{total}s" repeatCount="indefinite" calcMode="discrete"'
            f' keyTimes="{km}" values="{vm}"/></rect></clipPath>'
            f'<g clip-path="url(#m{i})"><animateTransform attributeName="transform" type="translate" dur="{total}s"'
            f' repeatCount="indefinite" calcMode="discrete" keyTimes="{kd}" values="{vd}"/>{texto}</g>'
        )
        cursor += [(ini + j * LETRA, round((LARGURA + w) / 2 + 2, 1)) for j, w in enumerate([0, *xs])]
    kt, vals = tempos(cursor, total)
    vals = ";".join(f"{v} 0" for v in vals.split(";"))
    parada = escreve(FRASES[0], centro(frases[0][1][-1]), BASE, TAM, PESO, cor, usados)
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

# Desktop na largura do painel de estatísticas; no celular, mais estreita, para o
# redemoinho não virar um borrão quando a imagem encolhe até a tela.
LARGURAS = {"": 820, "-celular": 480}
DA = 28
CY = DA / 2
ESTRELAS = ((-0.327, -5), (-0.183, 4), (0.21, -4), (0.354, 5))  # posição (fração da largura) e altura


def espiral(cx, voltas, r0, passo, giro=0.0):
    """Redemoinho: espiral de Arquimedes como polilinha, a partir do centro."""
    pontos, n = [], int(voltas * 36)
    for k in range(n + 1):
        a = k / 36 * 2 * math.pi
        r = r0 + passo * a
        pontos.append(f"{cx + r * math.cos(a + giro):.1f} {CY + r * math.sin(a + giro):.1f}")
    return "M" + "L".join(pontos)


def estrela(x, y, r):
    """Estrela de quatro pontas, como as do banner."""
    q = r * 0.28
    return (f"M{x:g} {y - r:g}Q{x + q:g} {y - q:g} {x + r:g} {y:g}Q{x + q:g} {y + q:g} {x:g} {y + r:g}"
            f"Q{x - q:g} {y + q:g} {x - r:g} {y:g}Q{x - q:g} {y - q:g} {x:g} {y - r:g}Z")


def divisoria(tema, dl=820):
    """Estrelas e redemoinho parados; o único movimento é a onda de brilho que sai do centro."""
    T = TEMAS[tema]
    escuro = tema == "escuro"
    cx = dl / 2
    ouro = T["ouro_forma"] if escuro else T["ouro"]
    arco, traco = (NOITE["cobalto"], NOITE["brilho"]) if escuro else (NOITE["ultramar"], NOITE["cobalto"])
    luz = NOITE["estrela"] if escuro else T["ouro_forma"]
    miuda = NOITE["estrela"] if escuro else T["ouro"]  # no claro, o dourado claro sumia no branco
    brilho = NOITE["brilho"] if escuro else T["ouro_forma"]
    vao, onda = 22, 70
    percurso = cx - vao - onda
    css = (
        ".onda{animation:onda 9s cubic-bezier(.45,0,.25,1) infinite;opacity:0}"
        f"@keyframes onda{{0%{{transform:translateX(0);opacity:0}}8%{{opacity:1}}"
        f"45%{{transform:translateX({percurso:.0f}px);opacity:0}}100%{{transform:translateX({percurso:.0f}px);opacity:0}}}}"
        "@media (prefers-reduced-motion:reduce){.onda{animation:none}.vivo{display:none}}"
    )
    estrelas = "".join(f'<path d="{estrela(cx + f * dl, CY + dy, 2.6)}" fill="{miuda}"/>' for f, dy in ESTRELAS)
    return (
        # Decorativa: no README ela vai com alt="", e aqui fica escondida dos leitores de tela.
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{dl}" height="{DA}" viewBox="0 0 {dl} {DA}"'
        f' aria-hidden="true"><style>{css}</style><defs>'
        f'<linearGradient id="fe" x1="0" x2="1"><stop offset="0" stop-color="{ouro}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{ouro}" stop-opacity=".6"/></linearGradient>'
        f'<linearGradient id="fd" x1="1" x2="0"><stop offset="0" stop-color="{ouro}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{ouro}" stop-opacity=".6"/></linearGradient>'
        f'<linearGradient id="br"><stop offset="0" stop-color="{brilho}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{brilho}"/><stop offset="1" stop-color="{brilho}" stop-opacity="0"/></linearGradient>'
        f'</defs>'
        f'<rect x="0" y="{CY - .5}" width="{cx - vao}" height="1" fill="url(#fe)"/>'
        f'<rect x="{cx + vao}" y="{CY - .5}" width="{cx - vao}" height="1" fill="url(#fd)"/>'
        f'<g class="vivo"><rect class="onda" x="{cx + vao}" y="{CY - 1}" width="{onda}" height="2" fill="url(#br)"/>'
        f'<g transform="matrix(-1 0 0 1 {dl} 0)"><rect class="onda" x="{cx + vao}" y="{CY - 1}" width="{onda}" height="2"'
        f' fill="url(#br)"/></g></g>'
        f'<path d="{espiral(cx, 1.6, 1.2, 1.15)}" fill="none" stroke="{arco}" stroke-width="1.6" stroke-linecap="round"/>'
        f'<path d="{espiral(cx, 1.1, 1.2, 1.15, math.pi)}" fill="none" stroke="{traco}" stroke-width="1.1"'
        f' stroke-linecap="round"/>'
        f'<path d="{estrela(cx + 16, CY - 8, 3.4)}" fill="{luz}"/>{estrelas}</svg>\n'
    )


# ---------------------------------------------------------------- saída e autoteste

def arquivos():
    saida = {f"digitando-{tema}.svg": digitando(tema) for tema in TEMAS}
    saida.update({f"divisoria{tam}-{tema}.svg": divisoria(tema, dl) for tam, dl in LARGURAS.items() for tema in TEMAS})
    return saida


def teste():
    total, frases = roteiro(FRASES)
    assert all(xs[-1] <= LARGURA - 20 for _, xs in frases), "frase larga demais"
    assert total == round(sum(len(f) * LETRA + PAUSA + VAZIO for f in FRASES), 3)
    svgs = arquivos()
    assert sorted(svgs) == sorted(f"{n}-{t}.svg" for n in ("digitando", "divisoria", "divisoria-celular") for t in TEMAS)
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
