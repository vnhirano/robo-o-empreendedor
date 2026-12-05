"""Assuntos em alta no X (Brasil), lidos do trends24.in. Plano B: Google Trends."""
import html
import re
from urllib.parse import unquote

import requests

NAVEGADOR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"}


def _trends24() -> list[str]:
    r = requests.get("https://trends24.in/brazil/", headers=NAVEGADOR, timeout=20)
    r.raise_for_status()
    # a primeira lista da página é a da última hora
    nomes = re.findall(r'href="https?://(?:twitter|x)\.com/search\?q=([^"]+)"', r.text)
    vistos, saida = set(), []
    for n in nomes:
        n = html.unescape(unquote(n)).strip()
        if n.lower() not in vistos:
            vistos.add(n.lower())
            saida.append(n)
        if len(saida) >= 50:
            break
    return saida


def _google_trends() -> list[str]:
    r = requests.get("https://trends.google.com/trending/rss?geo=BR", headers=NAVEGADOR, timeout=20)
    r.raise_for_status()
    return [html.unescape(t) for t in re.findall(r"<title>([^<]+)</title>", r.text)[1:31]]


def buscar() -> list[str]:
    for nome, fn in (("X (trends24)", _trends24), ("Google Trends", _google_trends)):
        try:
            lista = fn()
            if lista:
                print(f"Em alta ({nome}): {', '.join(lista[:15])}...")
                return lista
        except Exception as erro:
            print(f"Em alta: {nome} falhou: {erro}")
    return []
