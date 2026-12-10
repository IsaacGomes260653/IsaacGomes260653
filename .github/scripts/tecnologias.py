"""Seção Tecnologias do README: ícones agrupados por área, nas cores do perfil.

Cada tecnologia é um azulejo (a caixa dos ícones dos cards do Agora) com o
ícone em dourado e o nome embaixo, em contornos da Mona Sans. O grupo Uso
tem azulejos maiores com borda dourada; Já usei em projetos, menores; o
estudo pausado, borda tracejada. Ícones do Simple
Icons (CC0) e um do Lucide (ISC), guardados no icones.json; para acrescentar
um, gere de novo o icones.json com o pacote simple-icons (o slug é o do site).
Fundo transparente: a imagem fica sobre o fundo do próprio GitHub.

Saída em assets/tecnologias/: tecnologias-{tema}.svg (desktop, título do
grupo à esquerda) e tecnologias-celular-{tema}.svg (título em cima).
    python3 .github/scripts/tecnologias.py          gera
    python3 .github/scripts/tecnologias.py --teste  autoteste
"""

import json
import os
import sys
from xml.etree import ElementTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agora import TEMAS, escreve, mede  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "..", "..", "assets", "tecnologias")

# (português, inglês, estilo, [(nome, ícone)]). Só o que está nos repositórios ou foi confirmado.
# "uso": o que uso de verdade, em azulejo grande com borda dourada; "projetos": o que já
# usei em projetos, menor; "pausado": estudo parado, com a borda tracejada.
GRUPOS = [
    ("Uso", "I use", "uso", [
        ("Dart", "dart"), ("Flutter", "flutter"), ("JavaScript", "javascript"), ("Git", "git"),
        ("GitHub Actions", "githubactions")]),
    ("Já usei em projetos", "Used in projects", "projetos", [
        ("Python", "python"), ("TypeScript", "typescript"), ("PHP", "php"), ("Java", "openjdk"), ("C", "c"),
        ("HTML", "html5"), ("CSS", "css"), ("React", "react"), ("Next.js", "nextdotjs"),
        ("Tailwind CSS", "tailwindcss"), ("Three.js", "threedotjs"), ("GSAP", "gsap"), ("Flask", "flask"),
        ("NestJS", "nestjs"), ("Prisma", "prisma"), ("MySQL", "mysql"), ("GitHub", "github"), ("Docker", "docker"),
        ("Trivy", "trivy"), ("Render", "render"), ("Pytest", "pytest"), ("VS Code", "codigo")]),
    ("Estudo pausado", "Paused studies", "pausado", [("Databricks", "databricks")]),
]

# Por estilo: azulejo, ícone e vão entre azulejos (px).
ESTILOS = {"uso": (52, 26, 18), "projetos": (36, 18, 10), "pausado": (36, 18, 10)}
TITULO, SUB = 14, 12  # título do grupo e a tradução
# Largura, coluna dos títulos (0: título em cima) e corpo do nome; no celular, 12px para ler na tela pequena.
LAYOUTS = {"": (820, 190, 11), "-celular": (358, 0, 12)}

with open(os.path.join(AQUI, "icones.json"), encoding="utf-8") as f:
    ICONES = json.load(f)["icones"]


def icone(slug, x, y, cor, tam):
    """O ícone no quadrado de 24 do Simple Icons, escalado para tam px."""
    k = tam / 24
    dado = ICONES[slug]
    if isinstance(dado, dict):  # Lucide: traço
        corpo = "".join(f'<path d="{d}"/>' for d in dado["traco"])
        return (f'<g transform="translate({x:g} {y:g}) scale({k:g})" fill="none" stroke="{cor}" stroke-width="2"'
                f' stroke-linecap="round" stroke-linejoin="round">{corpo}</g>')
    return f'<path transform="translate({x:g} {y:g}) scale({k:g})" fill="{cor}" d="{dado}"/>'


def largura_do(nome, rot, estilo):
    az, _, vao = ESTILOS[estilo]
    return max(az, mede(nome, rot, 450)) + vao


def cabe(linha, largura, rot, estilo):
    return sum(largura_do(n, rot, estilo) for n, _ in linha) - ESTILOS[estilo][2] <= largura


def linhas_de(itens, largura, rot, estilo):
    """Quebra os azulejos em linhas que cabem na largura, com o mesmo número de
    azulejos em cada uma (sem sobrar um sozinho na última), quando dá."""
    linhas, atual = [], []
    for item in itens:  # 1º: quantas linhas são precisas, enchendo cada uma
        if atual and not cabe([*atual, item], largura, rot, estilo):
            linhas.append(atual)
            atual = []
        atual.append(item)
    linhas = [*linhas, atual] if atual else linhas
    por = -(-len(itens) // max(len(linhas), 1))
    iguais = [itens[i:i + por] for i in range(0, len(itens), por)]
    return iguais if len(iguais) == len(linhas) and all(cabe(l, largura, rot, estilo) for l in iguais) else linhas


def azulejo(estilo, x, y, T):
    az = ESTILOS[estilo][0]
    borda = {"uso": f' stroke="{T["ouro"]}" stroke-width="1.5"',
             "pausado": f' stroke="{T["apoio"]}" stroke-width="1" stroke-dasharray="3 3"'}.get(estilo, "")
    return f'<rect x="{x:g}" y="{y}" width="{az}" height="{az}" rx="{round(az / 4)}" fill="{T["azulejo"]}"{borda}/>'


def desenha(tema, sufixo):
    T = TEMAS[tema]
    larg, col, rot = LAYOUTS[sufixo]
    usados, partes, y = {}, [], 0
    for n, (pt, en, estilo, itens) in enumerate(GRUPOS):
        az, ico, vao = ESTILOS[estilo]
        if n:
            y += 24
        if col:  # título à esquerda, na altura do centro do 1º azulejo
            ty = y + max(0, az / 2 - 18)
            partes.append(escreve(pt, 0, ty + 18, TITULO, 620, T["tinta"], usados))
            partes.append(escreve(en, 0, ty + 36, SUB, 450, T["suave"], usados))
            x0 = col
        else:
            partes.append(escreve(pt, 0, y + 14, TITULO, 620, T["tinta"], usados))
            w = mede(pt, TITULO, 620)
            partes.append(escreve(f"· {en}", w + 6, y + 14, SUB, 450, T["suave"], usados))
            y += 28
            x0 = 0
        cor = T["apoio"] if estilo == "pausado" else T["ouro"]
        for linha in linhas_de(itens, larg - x0, rot, estilo):
            x = x0
            for nome, slug in linha:
                w = largura_do(nome, rot, estilo) - vao
                ax = x + (w - az) / 2
                partes.append(azulejo(estilo, ax, y, T))
                partes.append(icone(slug, ax + (az - ico) / 2, y + (az - ico) / 2, cor, ico))
                nx = x + (w - mede(nome, rot, 450)) / 2
                partes.append(escreve(nome, round(nx, 1), y + az + 7 + rot * 0.8, rot, 450, T["apoio"], usados))
                x += w + vao
            y += az + 7 + rot + 12
        y -= 12
    y += 2  # a borda dourada não encosta no fim da imagem
    defs = "".join(f'<path id="{n}" d="{d}"/>' for n, d in usados.items())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{larg}" height="{y:g}" viewBox="0 0 {larg} {y:g}"'
            f' aria-hidden="true"><defs>{defs}</defs>{"".join(partes)}</svg>\n')


def alt():
    """Texto alternativo do README, em português e inglês."""
    pt = "; ".join(f"{p}: {', '.join(n for n, _ in i)}" for p, _, _, i in GRUPOS)
    en = "; ".join(f"{e}: {', '.join(n for n, _ in i)}" for _, e, _, i in GRUPOS)
    return f"Tecnologias. {pt} / Tech stack. {en}"


def arquivos():
    return {f"tecnologias{s}-{t}.svg": desenha(t, s) for s in LAYOUTS for t in TEMAS}


def teste():
    usados = {slug for *_, itens in GRUPOS for _, slug in itens}
    assert usados <= set(ICONES), usados - set(ICONES)
    nomes = [n for *_, itens in GRUPOS for n, _ in itens]
    assert len(nomes) == len(set(nomes)), "tecnologia repetida em dois grupos"
    svgs = arquivos()
    assert len(svgs) == 4
    for nome, svg in svgs.items():
        raiz = ElementTree.fromstring(svg)
        ids = {e.get("id") for e in raiz.iter() if e.get("id")}
        assert all(u.get("href")[1:] in ids for u in raiz.iter("{http://www.w3.org/2000/svg}use")), nome
        assert "None" not in svg and len(svg.encode()) < 120_000, (nome, len(svg.encode()))
    for sufixo, (larg, col, rot) in LAYOUTS.items():  # nenhuma linha passa da largura e nada se perde
        for *_, estilo, itens in GRUPOS:
            linhas = linhas_de(itens, larg - col, rot, estilo)
            assert all(cabe(l, larg - col, rot, estilo) for l in linhas) and sum(linhas, []) == itens, (sufixo, linhas)
    assert len(linhas_de(GRUPOS[0][3], 820 - 190, 11, "uso")) == 1  # os de uso numa linha só no desktop
    seis = [(f"N{i}", "c") for i in range(6)]  # 6 que cabem 5 por linha: 3 + 3, não 5 + 1
    az, _, vao = ESTILOS["projetos"]
    assert [len(l) for l in linhas_de(seis, 5 * (az + vao) - vao, 11, "projetos")] == [3, 3]
    claro, escuro = svgs["tecnologias-claro.svg"], svgs["tecnologias-escuro.svg"]
    assert 'stroke="#8a6210" stroke-width="1.5"' in claro and 'stroke="#e8b84a" stroke-width="1.5"' in escuro
    assert claro.count('stroke-width="1.5"') == len(GRUPOS[0][3]) and claro.count("stroke-dasharray") == 1
    assert "Uso: Dart, Flutter, JavaScript, Git, GitHub Actions" in alt() and "Paused studies: Databricks" in alt()
    print("tecnologias: ok")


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
