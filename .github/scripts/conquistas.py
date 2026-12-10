"""Conquistas do GitHub (Pull Shark, YOLO...) lidas da página pública do perfil.

A API do GitHub não lista conquistas, então o script lê a aba de conquistas do
perfil (sem token) e grava .github/conquistas.json, que o estudos.py transforma
numa linha da seção Certificados. Se a página mudar ou não responder, o arquivo
anterior fica como está e o workflow segue: nunca falha por causa disto.
    python3 .github/scripts/conquistas.py          atualiza o .github/conquistas.json
    python3 .github/scripts/conquistas.py --teste  autoteste
"""

import json
import os
import re
import sys
import urllib.request

USUARIO = "IsaacGomes260653"
URL = f"https://github.com/{USUARIO}?tab=achievements"
ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "conquistas.json")

# Cada conquista é um <a href="/usuario?achievement=slug&tab=achievements"> com a imagem
# (alt="Achievement: Nome") e, se houver, o nível (x2, x3...). A página repete cada uma.
LINK = re.compile(r'<a [^>]*href="/' + USUARIO + r'\?achievement=([a-z0-9-]+)&amp;tab=achievements"[^>]*>(.*?)</a>', re.S)
NOME = re.compile(r'alt="Achievement: ([^"]+)"')
NIVEL = re.compile(r'achievement-tier-label[^>]*>\s*x(\d+)\s*<')


def le(html):
    """[{"nome", "nivel"}] na ordem da página, sem repetir."""
    vistas = {}
    for slug, corpo in LINK.findall(html):
        nome = NOME.search(corpo)
        if nome and slug not in vistas:
            nivel = NIVEL.search(corpo)
            vistas[slug] = {"nome": nome.group(1), "nivel": int(nivel.group(1)) if nivel else 1}
    return list(vistas.values())


def baixa():
    pedido = urllib.request.Request(URL, headers={"User-Agent": "perfil-readme-conquistas"})
    with urllib.request.urlopen(pedido, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def teste():
    html = (f'<a class="x" href="/{USUARIO}?achievement=pull-shark&amp;tab=achievements"><img alt="Achievement: Pull Shark">'
            '<span class="Label achievement-tier-label achievement-tier-label--bronze">x2</span></a>'
            f'<a href="/{USUARIO}?achievement=yolo&amp;tab=achievements"><img alt="Achievement: YOLO"></a>'
            f'<a href="/{USUARIO}?achievement=pull-shark&amp;tab=achievements"><img alt="Achievement: Pull Shark"></a>'
            '<a href="/outra?achievement=yolo&amp;tab=achievements"><img alt="Achievement: Alheia"></a>')
    assert le(html) == [{"nome": "Pull Shark", "nivel": 2}, {"nome": "YOLO", "nivel": 1}], le(html)
    assert le("<html>mudou tudo</html>") == []
    print("conquistas: ok")


if __name__ == "__main__":
    if "--teste" in sys.argv:
        teste()
        sys.exit()
    try:
        conquistas = le(baixa())
    except Exception as erro:  # rede ou página fora do ar: fica o arquivo anterior
        print(f"::warning::conquistas não lidas ({erro}); mantido o arquivo anterior")
        sys.exit()
    if not conquistas:
        print("::warning::a página de conquistas mudou de formato; mantido o arquivo anterior")
        sys.exit()
    with open(ARQUIVO, "w", encoding="utf-8", newline="\n") as f:
        json.dump(conquistas, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"conquistas: {', '.join(c['nome'] for c in conquistas)}")
