"""Seção Tecnologias do README: ícones agrupados por área, nas cores do perfil.

Cada tecnologia é um azulejo (a caixa dos ícones dos cards do Agora) com o
ícone em dourado e o nome embaixo, em contornos da Mona Sans. Ícones do Simple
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

# (português, inglês, [(nome, ícone)]). Só o que está nos repositórios ou foi confirmado.
GRUPOS = [
    ("Linguagens", "Languages", [
        ("Python", "python"), ("JavaScript", "javascript"), ("TypeScript", "typescript"), ("Dart", "dart"),
        ("PHP", "php"), ("Java", "openjdk"), ("C", "c"), ("HTML", "html5"), ("CSS", "css")]),
    ("Front-end e mobile", "Front end and mobile", [
        ("React", "react"), ("Next.js", "nextdotjs"), ("Tailwind CSS", "tailwindcss"), ("Three.js", "threedotjs"),
        ("GSAP", "gsap"), ("Flutter", "flutter")]),
    ("Back-end e dados", "Back end and data", [
        ("Flask", "flask"), ("NestJS", "nestjs"), ("Prisma", "prisma"), ("MySQL", "mysql")]),
    ("DevOps e ferramentas", "DevOps and tools", [
        ("Git", "git"), ("GitHub", "github"), ("GitHub Actions", "githubactions"), ("Docker", "docker"),
        ("Trivy", "trivy"), ("Render", "render"), ("Pytest", "pytest"), ("VS Code", "codigo")]),
]

AZ, ICO, ROT = 44, 22, 11      # azulejo, ícone e corpo do nome (px)
VAO, LINHA = 14, AZ + 8 + 14   # entre azulejos; altura de uma linha de azulejos com o nome
TITULO, SUB = 14, 12           # título do grupo e a tradução
LAYOUTS = {"": (820, 190), "-celular": (358, 0)}  # largura e coluna dos títulos (0: título em cima)

with open(os.path.join(AQUI, "icones.json"), encoding="utf-8") as f:
    ICONES = json.load(f)["icones"]


def icone(slug, x, y, cor):
    """O ícone no quadrado de 24 do Simple Icons, escalado para ICO px."""
    k = ICO / 24
    dado = ICONES[slug]
    if isinstance(dado, dict):  # Lucide: traço
        corpo = "".join(f'<path d="{d}"/>' for d in dado["traco"])
        return (f'<g transform="translate({x:g} {y:g}) scale({k:g})" fill="none" stroke="{cor}" stroke-width="2"'
                f' stroke-linecap="round" stroke-linejoin="round">{corpo}</g>')
    return f'<path transform="translate({x:g} {y:g}) scale({k:g})" fill="{cor}" d="{dado}"/>'


def largura_do(nome):
    return max(AZ, mede(nome, ROT, 450)) + VAO


def linhas_de(itens, largura):
    """Quebra os azulejos em linhas que cabem na largura."""
    linhas, atual, x = [], [], 0
    for item in itens:
        w = largura_do(item[0])
        if atual and x + w - VAO > largura:
            linhas.append(atual)
            atual, x = [], 0
        atual.append(item)
        x += w
    return [*linhas, atual] if atual else linhas


def desenha(tema, sufixo):
    T = TEMAS[tema]
    larg, col = LAYOUTS[sufixo]
    usados, partes, y = {}, [], 0
    for n, (pt, en, itens) in enumerate(GRUPOS):
        if n:
            y += 22
        if col:  # título à esquerda, na altura do centro do 1º azulejo
            partes.append(escreve(pt, 0, y + 18, TITULO, 620, T["tinta"], usados))
            partes.append(escreve(en, 0, y + 36, SUB, 450, T["suave"], usados))
            x0 = col
        else:
            partes.append(escreve(pt, 0, y + 14, TITULO, 620, T["tinta"], usados))
            w = mede(pt, TITULO, 620)
            partes.append(escreve(f"· {en}", w + 6, y + 14, SUB, 450, T["suave"], usados))
            y += 28
            x0 = 0
        for linha in linhas_de(itens, larg - x0):
            x = x0
            for nome, slug in linha:
                w = largura_do(nome) - VAO
                ax = x + (w - AZ) / 2
                partes.append(f'<rect x="{ax:g}" y="{y}" width="{AZ}" height="{AZ}" rx="11" fill="{T["azulejo"]}"/>')
                partes.append(icone(slug, ax + (AZ - ICO) / 2, y + (AZ - ICO) / 2, T["ouro"]))
                nx = x + (w - mede(nome, ROT, 450)) / 2
                partes.append(escreve(nome, round(nx, 1), y + AZ + 8 + ROT * 0.8, ROT, 450, T["apoio"], usados))
                x += w + VAO
            y += LINHA + 6
        y -= 6
    defs = "".join(f'<path id="{n}" d="{d}"/>' for n, d in usados.items())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{larg}" height="{y}" viewBox="0 0 {larg} {y}"'
            f' aria-hidden="true"><defs>{defs}</defs>{"".join(partes)}</svg>\n')


def alt():
    """Texto alternativo do README, em português e inglês."""
    pt = "; ".join(f"{p}: {', '.join(n for n, _ in i)}" for p, _, i in GRUPOS)
    en = "; ".join(f"{e}: {', '.join(n for n, _ in i)}" for _, e, i in GRUPOS)
    return f"Tecnologias. {pt} / Tech stack. {en}"


def arquivos():
    return {f"tecnologias{s}-{t}.svg": desenha(t, s) for s in LAYOUTS for t in TEMAS}


def teste():
    usados = {slug for *_, itens in GRUPOS for _, slug in itens}
    assert usados <= set(ICONES), usados - set(ICONES)
    svgs = arquivos()
    assert len(svgs) == 4
    for nome, svg in svgs.items():
        raiz = ElementTree.fromstring(svg)
        ids = {e.get("id") for e in raiz.iter() if e.get("id")}
        assert all(u.get("href")[1:] in ids for u in raiz.iter("{http://www.w3.org/2000/svg}use")), nome
        assert "None" not in svg and len(svg.encode()) < 120_000, (nome, len(svg.encode()))
    for sufixo, (larg, col) in LAYOUTS.items():  # nenhuma linha passa da largura
        for *_, itens in GRUPOS:
            for linha in linhas_de(itens, larg - col):
                assert sum(largura_do(n) for n, _ in linha) - VAO <= larg - col, (sufixo, linha)
    assert len(linhas_de(GRUPOS[0][2], LAYOUTS[""][0] - LAYOUTS[""][1])) == 1  # linguagens numa linha no desktop
    assert 'fill="#8a6210"' in svgs["tecnologias-claro.svg"] and 'fill="#e8b84a"' in svgs["tecnologias-escuro.svg"]
    assert "VS Code" in alt() and alt().count("Docker") == 2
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
