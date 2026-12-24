"""Dados oficiais para os gráficos (Banco Central, SGS).

A IA NUNCA inventa números do gráfico: tudo vem daqui, direto da fonte oficial.
"""
import time
from datetime import date

import requests

NAVEGADOR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
             "Accept": "application/json"}

# Catálogo de séries. "palavras" liga a série a notícias; "angulo" orienta a análise.
SERIES = {
    "divida": {
        "codigo": 13762, "nome": "Dívida bruta do governo geral", "unidade": "% do PIB",
        "tipo": "mensal", "decimais": 1, "sufixo": "%",
        "palavras": ["dívida pública", "divida publica", "dívida bruta", "endividamento",
                     "rombo fiscal", "déficit", "deficit", "arcabouço", "contas públicas"],
        "angulo": "evolução do endividamento público, comparando com o início do governo Lula 3",
    },
    "inflacao": {
        "codigo": 13522, "nome": "Inflação (IPCA) em 12 meses", "unidade": "%",
        "tipo": "mensal", "decimais": 2, "sufixo": "%",
        "palavras": ["ipca", "inflação", "inflacao"],
        "angulo": "inflação acumulada versus a meta de 3% do Banco Central",
    },
    "alimentos": {
        "codigo": 1635, "nome": "Alimentos e bebidas no IPCA, acumulado em 12 meses", "unidade": "%",
        "tipo": "mensal_var", "decimais": 1, "sufixo": "%",
        "palavras": ["alimentos", "comida", "carne", "cesta básica", "preço do café",
                     "preço do arroz", "supermercado"],
        "angulo": "quanto a comida subiu para o brasileiro",
    },
    "dolar": {
        "codigo": 1, "nome": "Dólar comercial", "unidade": "R$ por US$",
        "tipo": "diario", "decimais": 2, "prefixo": "R$ ",
        "palavras": ["dólar", "dolar", "câmbio", "cambio", "real se desvaloriza"],
        "angulo": "valor do real frente ao dólar",
    },
    "selic": {
        "codigo": 432, "nome": "Taxa Selic", "unidade": "% ao ano",
        "tipo": "diario", "decimais": 2, "sufixo": "%",
        "palavras": ["selic", "copom", "taxa de juros", "juros básicos"],
        "angulo": "custo do dinheiro para empresas e famílias",
    },
    "desemprego_sp": {
        "codigo": "4099", "nome": "Desemprego no estado de SP x Brasil", "unidade": "% da força de trabalho",
        "tipo": "sidra_uf", "decimais": 1, "sufixo": "%", "marco": "Governo Tarcísio",
        "palavras": ["desemprego em são paulo", "desemprego em sp", "emprego em são paulo"],
        "angulo": "desemprego no estado de São Paulo comparado com a média do Brasil",
    },
}

INICIO_LULA3 = date(2023, 1, 1)
COMPARACAO: dict[str, list] = {}   # série de comparação (ex.: Brasil) desenhada em cinza


def _sidra_uf(tabela: str, variavel: str, desde: date) -> tuple[list, list]:
    """PNAD trimestral (IBGE/SIDRA): devolve (São Paulo, Brasil)."""
    url = (f"https://apisidra.ibge.gov.br/values/t/{tabela}/n1/all/n3/35/v/{variavel}/p/all")
    for tentativa in range(3):
        try:
            r = requests.get(url, headers=NAVEGADOR, timeout=40)
            r.raise_for_status()
            sp, br = [], []
            for x in r.json()[1:]:
                per = x["D3C"]
                d = date(int(per[:4]), (int(per[4:]) - 1) * 3 + 3, 1)   # fim do trimestre
                if d < desde or x["V"] in ("...", "-", ""):
                    continue
                (sp if x["D1C"] == "35" else br).append((d, float(x["V"])))
            return sorted(sp), sorted(br)
        except Exception as erro:
            print(f"Dados: SIDRA {tabela} tentativa {tentativa + 1} falhou: {erro}")
            time.sleep(3)
    return [], []


def _baixar(codigo: int, desde: date) -> list[tuple[date, float]]:
    url = (f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
           f"?formato=json&dataInicial={desde:%d/%m/%Y}&dataFinal={date.today():%d/%m/%Y}")
    for tentativa in range(3):
        try:
            r = requests.get(url, headers=NAVEGADOR, timeout=30)
            r.raise_for_status()
            pontos = []
            for p in r.json():
                d, m, a = p["data"].split("/")
                if p.get("valor") not in (None, ""):
                    pontos.append((date(int(a), int(m), int(d)), float(p["valor"])))
            return pontos
        except Exception as erro:
            print(f"Dados: série {codigo} tentativa {tentativa + 1} falhou: {erro}")
            time.sleep(3)
    return []


def _mensal(pontos: list[tuple[date, float]]) -> list[tuple[date, float]]:
    """Último valor de cada mês (para séries diárias)."""
    por_mes = {}
    for d, v in pontos:
        if d <= date.today():
            por_mes[(d.year, d.month)] = v
    return [(date(a, m, 1), v) for (a, m), v in sorted(por_mes.items())]


def _acumulado_12m(pontos: list[tuple[date, float]]) -> list[tuple[date, float]]:
    """Transforma variações mensais (%) em acumulado de 12 meses (%)."""
    saida = []
    for i in range(11, len(pontos)):
        fator = 1.0
        for _, v in pontos[i - 11:i + 1]:
            fator *= 1 + v / 100
        saida.append((pontos[i][0], (fator - 1) * 100))
    return saida


def serie(chave: str, anos: int = 8) -> list[tuple[date, float]]:
    """Série mensal pronta para o gráfico, desde `anos` atrás."""
    info = SERIES[chave]
    desde = date(date.today().year - anos, 1, 1)
    if info["tipo"] == "mensal_var":
        desde = date(desde.year - 1, 1, 1)
    if info["tipo"] == "sidra_uf":
        pontos, brasil = _sidra_uf("4099", info["codigo"], desde)
        COMPARACAO[chave] = brasil
        return pontos
    pontos = _baixar(info["codigo"], desde)
    if info["tipo"] == "diario":
        pontos = _mensal(pontos)
    elif info["tipo"] == "mensal_var":
        pontos = _acumulado_12m(pontos)
    return pontos


def fmt(chave: str, v: float) -> str:
    info = SERIES[chave]
    num = f"{v:,.{info['decimais']}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{info.get('prefixo', '')}{num}{info.get('sufixo', '')}"


def resumo(chave: str, pontos: list[tuple[date, float]]) -> dict:
    """Números já calculados que a IA pode usar (e só eles)."""
    if SERIES[chave]["tipo"] == "sidra_uf":
        rot_t = lambda d: f"{(d.month - 1) // 3 + 1}º tri/{d.year}"
        br = dict(COMPARACAO.get(chave, []))
        fim = pontos[-1]
        maior = max(pontos, key=lambda p: p[1]); menor = min(pontos, key=lambda p: p[1])
        r = {"serie": SERIES[chave]["nome"], "unidade": SERIES[chave]["unidade"],
             "fonte": "IBGE (PNAD Contínua)",
             "sp_ultimo": f"{fmt(chave, fim[1])} no {rot_t(fim[0])}",
             "sp_maior": f"{fmt(chave, maior[1])} no {rot_t(maior[0])}",
             "sp_menor": f"{fmt(chave, menor[1])} no {rot_t(menor[0])}",
             "sp_inicio_grafico": f"{fmt(chave, pontos[0][1])} no {rot_t(pontos[0][0])}"}
        if fim[0] in br:
            r["brasil_mesmo_periodo"] = f"{fmt(chave, br[fim[0]])} no {rot_t(fim[0])}"
        antes = [p for p in pontos if p[0] < INICIO_LULA3]
        if antes:
            r["sp_antes_do_governo_tarcisio"] = f"{fmt(chave, antes[-1][1])} no {rot_t(antes[-1][0])}"
        return r
    meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    rot = lambda d: f"{meses[d.month - 1]}/{d.year}"
    ini, fim = pontos[0], pontos[-1]
    maior = max(pontos, key=lambda p: p[1])
    menor = min(pontos, key=lambda p: p[1])
    antes = [p for p in pontos if p[0] < INICIO_LULA3]
    lula = antes[-1] if antes else None
    ano_atras = [p for p in pontos if p[0] <= date(fim[0].year - 1, fim[0].month, 1)]
    r = {
        "serie": SERIES[chave]["nome"], "unidade": SERIES[chave]["unidade"],
        "fonte": "Banco Central (SGS)",
        "ultimo": f"{fmt(chave, fim[1])} em {rot(fim[0])}",
        "inicio_grafico": f"{fmt(chave, ini[1])} em {rot(ini[0])}",
        "maior_valor": f"{fmt(chave, maior[1])} em {rot(maior[0])}",
        "menor_valor": f"{fmt(chave, menor[1])} em {rot(menor[0])}",
    }
    if lula:
        r["antes_do_governo_lula3"] = f"{fmt(chave, lula[1])} em {rot(lula[0])}"
        r["variacao_desde_lula3"] = f"{fim[1] - lula[1]:+.1f} pontos".replace(".", ",")
    if ano_atras:
        r["um_ano_antes"] = f"{fmt(chave, ano_atras[-1][1])} em {rot(ano_atras[-1][0])}"
    return r


def serie_para_noticia(texto: str) -> str | None:
    """Se a notícia fala de um tema que temos em dados, devolve a chave da série."""
    t = texto.lower()
    for chave, info in SERIES.items():
        if any(p in t for p in info["palavras"]):
            return chave
    return None
