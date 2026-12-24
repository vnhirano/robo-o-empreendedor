"""Infográfico 1080x1350 com dados oficiais, na identidade visual do perfil."""
import textwrap
import time
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib import font_manager

from . import config, dados

PASTA_FONTES = Path(__file__).resolve().parent.parent / "assets" / "fonts"
for f in PASTA_FONTES.glob("Inter-*.otf"):
    font_manager.fontManager.addfont(str(f))
FONTE = "Inter"

FUNDO = config.COR_FUNDO
OURO = config.COR_DESTAQUE
CINZA = config.COR_SECUNDARIA
BRANCO = "#FFFFFF"
GRADE = "#1E2630"


def gerar(chave: str, pontos: list[tuple[date, float]], titulo: str, pasta_saida: Path) -> Path:
    info = dados.SERIES[chave]
    pasta_saida.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor=FUNDO)

    # Cabeçalho: selo OE + nome do perfil
    fig.patches.append(matplotlib.patches.FancyBboxPatch(
        (0.055, 0.915), 0.075, 0.06, boxstyle="round,pad=0,rounding_size=0.012",
        transform=fig.transFigure, facecolor=BRANCO, edgecolor="none"))
    fig.text(0.0925, 0.948, "OE", fontfamily=FONTE, fontweight=900, fontsize=22,
             color=FUNDO, ha="center", va="center")
    fig.patches.append(matplotlib.patches.Rectangle(
        (0.072, 0.924), 0.041, 0.005, transform=fig.transFigure, facecolor=OURO))
    fig.text(0.15, 0.955, config.NOME_PERFIL, fontfamily=FONTE, fontweight=900,
             fontsize=22, color=BRANCO, va="center")
    fig.text(0.15, 0.928, config.ARROBA, fontfamily=FONTE, fontweight=500,
             fontsize=15, color=CINZA, va="center")

    # Título (curto, escrito a partir dos números) e subtítulo com a série
    linhas = textwrap.wrap(titulo.upper(), 30)[:3]
    fig.text(0.055, 0.875, "\n".join(linhas), fontfamily=FONTE, fontweight=900,
             fontsize=34, color=BRANCO, va="top", linespacing=1.15)
    y_sub = 0.875 - 0.045 * len(linhas) - 0.02
    fig.patches.append(matplotlib.patches.Rectangle(
        (0.055, y_sub - 0.004), 0.06, 0.005, transform=fig.transFigure, facecolor=OURO))
    fig.text(0.055, y_sub - 0.02, f"{info['nome']} ({info['unidade']})", fontfamily=FONTE,
             fontweight=700, fontsize=16, color=CINZA, va="top")

    # Gráfico
    comp = dados.COMPARACAO.get(chave)
    topo = y_sub - (0.095 if comp else 0.06)
    ax = fig.add_axes([0.09, 0.11, 0.84, topo - 0.11], facecolor=FUNDO)
    xs = [p[0] for p in pontos]
    ys = [p[1] for p in pontos]
    if comp:
        ax.plot([p[0] for p in comp], [p[1] for p in comp], color=CINZA, linewidth=2.5, alpha=0.8)
        ax.annotate(info.get("rotulo_comp", "Brasil"), (comp[-1][0], comp[-1][1]), xytext=(8, 0), textcoords="offset points",
                    fontfamily=FONTE, fontweight=700, fontsize=15, color=CINZA, va="center")
    ax.plot(xs, ys, color=OURO, linewidth=4, solid_capstyle="round")
    if comp:   # legenda: principal em dourado, comparação em cinza
        principal = "SP" if info.get("principal") == "sp" else "Brasil"
        ax.text(0.0, 1.04, f"— {principal}", transform=ax.transAxes, fontfamily=FONTE,
                fontweight=900, fontsize=16, color=OURO, va="bottom")
        ax.text(0.16, 1.04, f"— {info.get('rotulo_comp', 'Brasil')}", transform=ax.transAxes,
                fontfamily=FONTE, fontweight=900, fontsize=16, color=CINZA, va="bottom")
    base = min(ys + [p[1] for p in (comp or [])])
    ax.fill_between(xs, ys, base - (max(ys) - base) * 0.08, color=OURO, alpha=0.08)
    ax.scatter([xs[-1]], [ys[-1]], s=140, color=OURO, zorder=5, edgecolor=FUNDO, linewidth=3)
    from matplotlib import patheffects
    caindo = len(ys) > 3 and ys[-1] < ys[-4]
    ax.annotate(dados.fmt(chave, ys[-1]), (xs[-1], ys[-1]), xytext=(0, -40 if caindo else 22),
                textcoords="offset points", ha="right", fontfamily=FONTE, fontweight=900,
                fontsize=24, color=OURO,
                path_effects=[patheffects.withStroke(linewidth=8, foreground=FUNDO)])

    if xs[0] < dados.INICIO_LULA3 < xs[-1]:
        ax.axvline(dados.INICIO_LULA3, color=CINZA, linestyle=(0, (4, 4)), linewidth=1.5)
        ax.text(dados.INICIO_LULA3, 0.98, "  " + info.get("marco", "Governo Lula 3"), transform=ax.get_xaxis_transform(),
                fontfamily=FONTE, fontweight=700, fontsize=14, color=CINZA, va="top")
    if min(ys) < 0 < max(ys):
        ax.axhline(0, color=BRANCO, linewidth=1, alpha=0.4)
    if chave == "inflacao":
        ax.axhline(3, color=BRANCO, linestyle=(0, (2, 3)), linewidth=1.2, alpha=0.6)
        ax.text(xs[0], 3, " Meta: 3%", fontfamily=FONTE, fontsize=13, color=BRANCO,
                alpha=0.8, va="bottom")

    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.spines["bottom"].set_color(GRADE)
    ax.grid(axis="y", color=GRADE, linewidth=1)
    ax.tick_params(colors=CINZA, labelsize=14, length=0)
    for rotulo in ax.get_xticklabels() + ax.get_yticklabels():
        rotulo.set_fontfamily(FONTE)
    ax.xaxis.set_major_locator(mdates.YearLocator(2 if len(xs) > 60 else 1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda v, _: f"{v:,.0f}".replace(",", ".") if abs(v) >= 10 else f"{v:.1f}".replace(".", ",")))

    # Rodapé
    fig.lines.append(matplotlib.lines.Line2D([0.055, 0.945], [0.07, 0.07], transform=fig.transFigure,
                                             color=GRADE, linewidth=1.5))
    fig.text(0.055, 0.04, f"SIGA {config.ARROBA.upper()}", fontfamily=FONTE, fontweight=900,
             fontsize=17, color=OURO, va="center")
    fonte_dados = info.get("fonte_nome", "Banco Central (SGS)")
    fig.text(0.945, 0.04, f"Fonte: {fonte_dados}", fontfamily=FONTE, fontweight=500,
             fontsize=14, color=CINZA, va="center", ha="right")

    arq = pasta_saida / f"{time.strftime('%Y%m%d-%H%M%S')}-grafico.png"
    fig.savefig(arq, facecolor=FUNDO)
    plt.close(fig)
    return arq
