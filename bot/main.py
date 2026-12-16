"""
ROBÔ "O EMPREENDEDOR" - arquivo principal
=========================================
Roda uma rodada completa:
  1) escolhe o nicho da vez  2) coleta notícias  3) Haiku escreve
  4) gera o vídeo  5) sobe na R2  6) manda para o Buffer  7) anota no histórico

Uso:
  python -m bot.main            -> rodada normal (é o que o GitHub executa)
  python -m bot.main --teste    -> gera um vídeo de exemplo, sem internet e sem postar
"""
import os
import shutil
import random
import sys
import time
from pathlib import Path

from . import dados, grafico, tendencias, arte, config, noticias, publicar, redator

PASTA_SAIDA = Path(__file__).resolve().parent.parent / "saida"

NOTICIA_TESTE = {
    "titulo": "Vendas de carros elétricos no Brasil batem recorde em novembro e já superam 10% do mercado",
    "fonte": "Exemplo",
    "resumo": "Notícia fictícia usada apenas para testar a montagem do vídeo.",
    "link": "", "data": time.time(), "nicho": "AUTOMOTIVO",
}


def hora_brasilia() -> int:
    return time.gmtime(time.time() - 3 * 3600).tm_hour


def nicho_da_vez() -> list[str]:
    """Gira entre os nichos a cada hora; devolve a ordem de tentativa."""
    nichos = list(config.RODIZIO)
    inicio = (int(time.time() // 3600)) % len(nichos)
    ordem = nichos[inicio:] + nichos[:inicio]
    return list(dict.fromkeys(ordem))   # tira repetidos mantendo a ordem


def sortear_formato() -> str:
    escolhido = os.getenv("FORMATO", "auto").lower()
    if escolhido in config.FORMATOS:
        return escolhido
    nomes, pesos = zip(*config.FORMATOS.items())
    return random.choices(nomes, weights=pesos, k=1)[0]


def rodada_teste() -> None:
    # Textos fixos de exemplo (no uso real quem escreve é o Haiku)
    textos = {
        "manchete": "CARROS ELÉTRICOS JÁ SÃO MAIS DE 10% DAS VENDAS NO BRASIL",
        "comentario": "Quem ainda acha que é moda vai descobrir que é mercado.",
        "linha_apoio": "Recorde em novembro acende alerta nas montadoras tradicionais",
        "busca_imagem": "electric car charging",
    }
    video, capa = arte.gerar_video(textos, NOTICIA_TESTE, PASTA_SAIDA)
    card = arte.gerar_imagem(textos, NOTICIA_TESTE, PASTA_SAIDA)
    print("Texto do post:\n" + redator.texto_do_post(textos, NOTICIA_TESTE))
    print(f"\nVídeo: {video}\nCard:  {card}")


def rodada() -> None:
    hora = hora_brasilia()
    forcar = os.getenv("FORCAR", "nao").lower() == "sim"
    if not forcar and not (config.HORA_INICIO <= hora <= config.HORA_FIM):
        print(f"Fora do horário de postagem ({hora}h). Nada a fazer.")
        return

    feitos = 0
    quente = False
    escolha = None
    recentes = noticias.manchetes_recentes()

    # 0) ANÁLISE COM GRÁFICO em horários fixos
    if hora_de_analise(hora):
        try:
            if rodada_analise():
                definir_ritmo(False)
                return
        except Exception as erro:
            print("[ANÁLISE] falhou, seguindo o normal:", erro)

    # 1) PLANTÃO: acontecimento grande ainda não postado fura a fila
    plantao = None
    try:
        manchetes = noticias.coletar("PLANTÃO", limite=20, feeds=config.FEEDS_PLANTAO,
                                     idade_horas=config.IDADE_MAXIMA_PLANTAO_HORAS)
        print(f"[PLANTÃO] {len(manchetes)} manchetes recentes")
        idx = redator.verificar_plantao(manchetes, recentes)
        if idx is not None:
            plantao = [manchetes[idx]]
            print("[PLANTÃO] Acontecimento grande detectado:", manchetes[idx]["titulo"])
    except Exception as erro:
        print("[PLANTÃO] falhou, seguindo o rodízio normal:", erro)

    # 2) EM ALTA: assunto de política/economia que está bombando no X agora
    em_alta, lista_alta = [], []
    try:
        em_alta = tendencias.buscar()
        escolha = redator.escolher_tendencia(em_alta, recentes)
        if escolha:
            lista_alta = noticias.coletar("EM ALTA", feeds=[config._google_news(escolha["busca"])])
            if not lista_alta:   # busca muito específica: tenta só com o nome do assunto
                lista_alta = noticias.coletar("EM ALTA", feeds=[config._google_news(escolha["assunto"])])
            print(f"[EM ALTA] '{escolha['assunto']}': {len(lista_alta)} notícias")
    except Exception as erro:
        print("[EM ALTA] falhou, seguindo o rodízio normal:", erro)

    ordem = (["PLANTÃO"] if plantao else []) + (["EM ALTA"] if lista_alta else []) + nicho_da_vez()
    for nicho in ordem:
        if feitos >= config.POSTS_POR_EXECUCAO:
            break
        if nicho == "PLANTÃO":
            lista = plantao
        elif nicho == "EM ALTA":
            lista = lista_alta
        else:
            lista = noticias.coletar(nicho)
        print(f"[{nicho}] {len(lista)} notícias inéditas")
        if not lista:
            continue
        try:
            textos = redator.escrever(lista, nicho, recentes, em_alta)
        except Exception as erro:  # problema com a IA nesse tema: tenta o próximo
            print(f"[{nicho}] erro na IA, indo para o próximo tema: {erro}")
            continue
        if textos.get("pular"):
            print(f"[{nicho}] IA preferiu pular.")
            continue
        noticia = lista[textos["escolha"]]
        texto = redator.texto_do_post(textos, noticia)
        print("Post:\n" + texto)

        formato = sortear_formato()
        print("Formato:", formato)
        url = None
        arquivo = None
        chave = textos.get("grafico")
        if chave in dados.SERIES and formato != "video":
            try:   # notícia sobre um indicador: troca o card por um gráfico com dados oficiais
                pontos = dados.serie(chave)
                if len(pontos) > 12:
                    titulo = f"{dados.SERIES[chave]['nome']}: {dados.fmt(chave, pontos[-1][1])}"
                    arquivo = grafico.gerar(chave, pontos, titulo, PASTA_SAIDA)
                    formato = "imagem"
                    print(f"Gráfico anexado: {chave}")
            except Exception as erro:
                print("Gráfico falhou, segue sem:", erro)
        if arquivo:
            pass
        elif formato == "video" and not shutil.which("ffmpeg"):
            formato = "imagem"   # sem ffmpeg nesta rodada: posta o card no lugar do vídeo
        if arquivo:
            pass
        elif formato == "video":
            arquivo, _capa = arte.gerar_video(textos, noticia, PASTA_SAIDA)
        elif formato == "imagem":
            arquivo = arte.gerar_imagem(textos, noticia, PASTA_SAIDA)
        if arquivo:
            url = publicar.enviar_para_r2(arquivo)
            print("Mídia na nuvem:", url)
        id_post = publicar.postar_no_buffer(texto, url, formato)
        print(f"Enviado ao Buffer ({config.MODO}, {formato}): {id_post}")

        noticias.salvar_no_historico(noticia["titulo"], nicho, textos["manchete"], noticia["fonte"])
        feitos += 1
        if nicho == "PLANTÃO" or (nicho == "EM ALTA" and escolha and escolha.get("quente")):
            quente = True

    print(f"Rodada concluída: {feitos} post(s).")
    definir_ritmo(quente)


def hora_de_analise(hora: int) -> bool:
    minuto = time.gmtime().tm_min
    if os.getenv("FORMATO", "") == "analise":
        return True
    if hora not in config.HORAS_ANALISE or minuto >= 30:
        return False
    corte = time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() - 3 * 3600))
    return not any(h.get("nicho") == "ANÁLISE" and h.get("quando", "") >= corte
                   for h in noticias.carregar_historico())


def rodada_analise() -> bool:
    """Post de análise: gráfico com dados oficiais + texto escrito só com esses números."""
    usadas = [h["titulo"].split(":", 1)[1] for h in noticias.carregar_historico()
              if h.get("nicho") == "ANÁLISE" and ":" in h.get("titulo", "")]
    # primeiro as séries nunca usadas; depois as usadas há mais tempo
    ultima_vez = {c: i for i, c in enumerate(usadas)}
    ordem = sorted(dados.SERIES, key=lambda c: ultima_vez.get(c, -1))
    for chave in ordem:
        pontos = dados.serie(chave)
        print(f"[ANÁLISE] {chave}: {len(pontos)} pontos")
        if len(pontos) < 24:
            continue
        resumo = dados.resumo(chave, pontos)
        textos = redator.escrever_analise(resumo, dados.SERIES[chave]["angulo"])
        texto = redator.texto_do_post(textos, {})
        print("Post:\n" + texto)
        arquivo = grafico.gerar(chave, pontos, textos["titulo_grafico"], PASTA_SAIDA)
        url = publicar.enviar_para_r2(arquivo)
        id_post = publicar.postar_no_buffer(texto, url, "imagem")
        print(f"Enviado ao Buffer ({config.MODO}, análise): {id_post}")
        noticias.salvar_no_historico(f"ANÁLISE:{chave}", "ANÁLISE", textos["manchete"], "Banco Central")
        return True
    return False


ESTADO = Path(__file__).resolve().parent.parent / "data" / "estado.json"


def definir_ritmo(quente: bool) -> None:
    """Notícia quente: a próxima rodada vem em 15 min (até RAPIDAS_MAX vezes seguidas).
    Sem notícia quente: volta ao ritmo normal de hora em hora."""
    import json
    try:
        estado = json.loads(ESTADO.read_text())
    except Exception:
        estado = {}
    seguidas = estado.get("rapidas_seguidas", 0)
    rapido = quente and seguidas < config.RAPIDAS_MAX
    estado["rapidas_seguidas"] = seguidas + 1 if rapido else 0
    ESTADO.write_text(json.dumps(estado))
    ritmo = "rapido" if rapido else "normal"
    print(f"Ritmo da próxima rodada: {ritmo}")
    saida = os.getenv("GITHUB_OUTPUT")
    if saida:
        with open(saida, "a") as f:
            f.write(f"ritmo={ritmo}\n")


if __name__ == "__main__":
    if "--teste" in sys.argv:
        rodada_teste()
    else:
        rodada()
