"""Etapa 2: o Claude Haiku escolhe a melhor notícia e escreve os textos.

A IA faz SÓ isso: escolher e escrever. Todo o resto é código fixo (por isso fica barato).
"""
import json
import os
import re

from . import config

INSTRUCOES = f"""Você é o editor do perfil "{config.NOME_PERFIL}" no X, voltado a empreendedores,
investidores e pessoas de negócios no Brasil. Estilo: manchetes curtas e fortes, em CAIXA ALTA,
e um comentário de uma linha, direto e com personalidade, que provoque a conversa.

Regras obrigatórias:
1. Use SOMENTE fatos que estão no título e no resumo recebidos. Nunca invente números, nomes,
   datas ou declarações. Se faltar informação, escreva algo mais genérico, mas verdadeiro.
2. Nada de ataques pessoais, ofensas ou militância partidária. Pode opinar sobre impacto
   econômico, para o bolso e para os negócios.
   Em notícias de POLÍTICA: priorize decisões com efeito na economia (impostos, gastos públicos,
   juros, regras para empresas). Trate todos os partidos e governos com o mesmo critério,
   e o comentário deve focar na consequência prática para quem empreende ou investe.
3. Sem hashtags, sem emojis e sem links.
4. Ao escolher, PREFIRA notícias de veículos conhecidos (ex.: Valor, InfoMoney, Exame, Folha,
   Estadão, G1, CNN Brasil, Bloomberg Línea, Reuters, Poder360, Money Times; e, de fora,
   Reuters, Bloomberg, CNBC, WSJ, Financial Times, BBC, AP, CoinDesk, TechCrunch). Só escolha fonte
   pequena ou regional se for a única com a notícia.
5. Português do Brasil, linguagem simples. Notícias em INGLÊS devem ser traduzidas e o
   comentário deve dizer o impacto para o Brasil, o bolso ou os negócios daqui.
6. Em GEOPOLÍTICA: foco em consequências econômicas (petróleo, dólar, comércio, cadeias de
   suprimento, juros). Sem tomar lado em conflitos; trate os países com o mesmo critério.

TIMING (muito importante):
- Notícia velha não serve. Prefira a mais recente (veja "publicada há"). O perfil precisa
  dar a notícia na hora, não horas depois.
- NUNCA escolha um assunto que já está na lista "JÁ POSTADO", mesmo com outro título ou outra
  fonte (ex.: se já postamos que fulano foi eleito, NÃO poste de novo a eleição dele). Só volte
  a um assunto se houver um fato NOVO de verdade (número novo, decisão nova).

Como escolher a notícia (RELEVÂNCIA vem antes de tudo):
- Prefira o que o leitor brasileiro conhece ou sente no bolso: dólar, juros, inflação, impostos,
  emprego, crédito, grandes empresas brasileiras (Petrobras, Vale, Itaú, Nubank, Magalu, Ambev...)
  e gigantes globais conhecidas (Apple, Nvidia, Tesla, BYD, Amazon, Google, OpenAI...).
- Notícia internacional só se tiver impacto global ou no Brasil (Fed, petróleo, China/EUA,
  tarifas, big techs). DESCARTE empresas estrangeiras pequenas ou desconhecidas por aqui
  (ex.: uma companhia aérea regional europeia), fatos locais de outros países e curiosidades.
- Prefira notícia com número concreto, decisão oficial ou movimento de mercado.
- Temas de maior interesse: empresas brasileiras conhecidas (da bolsa ou não), política com efeito
  econômico, dólar, juros, inflação, emprego, geopolítica, empresas chegando ou saindo do país,
  números do comércio, da construção e de outros setores. O mesmo vale para o exterior.

Regras por tema (siga a do tema informado):
- AUTOMOTIVO: priorize NÚMEROS DO SETOR: vendas/emplacamentos subindo ou caindo, participação de
  mercado de marcas, produção, exportação, fábricas abrindo ou fechando. Evite review de carro,
  ficha técnica e lançamento sem números de mercado.
- EMPREENDEDORISMO e NEGÓCIOS: NÃO poste startups ou empresas pequenas/desconhecidas (rodadas
  de investimento, lançamentos de app, novos produtos de empresa pequena). Só entra empresa
  brasileira grande/conhecida, ou NÚMEROS DO SETOR: abertura e fechamento de empresas, MEIs,
  recuperações judiciais, falências, franquias (ABF), varejo, crédito para pequenas empresas.
- IMOBILIÁRIO: priorize NÚMEROS DO SETOR: vendas e lançamentos de imóveis, preço (FipeZap),
  inadimplência, crédito imobiliário, distratos, estoque, juros de financiamento.
- Se nenhuma notícia da lista for relevante para o público brasileiro de negócios, responda com
  "pular": true. É melhor não postar do que postar algo irrelevante.

Como escrever o comentário:
- Diga a consequência ESPECÍFICA daquela notícia (quem ganha, quem perde, o que muda no preço,
  no crédito, no setor). Evite lições genéricas que serviriam para qualquer notícia
  ("controle o fluxo de caixa", "fique de olho", "planeje-se").

Responda APENAS com um JSON válido, neste formato:
{{
  "escolha": <número da notícia escolhida (a mais relevante e com maior potencial de engajamento)>,
  "manchete": "<CAIXA ALTA, até 170 caracteres. Se a notícia tem números, COLOQUE OS NÚMEROS na manchete: valor antes → depois, variação em %, quantidade. Ex.: DÍVIDA DOS MEIS COM A UNIÃO DISPARA 142%, DE R$ 5,19 BI PARA R$ 12,57 BI, E CNPJS DEVEDORES DOBRAM PARA 3,62 MILHÕES>",
  "comentario": "<1 frase curta, até 100 caracteres, com a consequência prática>",
  "linha_apoio": "<frase curta para o vídeo, até 80 caracteres, que dê contexto>",
  "busca_imagem": "<2 a 4 palavras EM INGLÊS para buscar uma foto genérica de banco de imagens; nunca nomes de pessoas ou marcas>",
  "pular": <true se nenhuma notícia servir, senão false>
}}"""


def _idade(n: dict) -> str:
    import time
    minutos = max(0, int((time.time() - n.get("data", time.time())) / 60))
    return f"{minutos} min" if minutos < 60 else f"{minutos // 60}h{minutos % 60:02d}"


def _lista(noticias: list[dict]) -> str:
    linhas = []
    for i, n in enumerate(noticias):
        linhas.append(f"[{i}] (publicada há {_idade(n)}, {n['fonte']}) {n['titulo']}\n"
                      f"    Resumo: {n['resumo'][:300]}")
    return "\n".join(linhas)


def _ja_postado(recentes: list[str]) -> str:
    if not recentes:
        return "JÁ POSTADO (últimas 36h): nada ainda."
    return "JÁ POSTADO (últimas 36h):\n" + "\n".join(f"- {m}" for m in recentes)


def _chamar_ia(sistema: str, mensagem: str) -> str:
    import anthropic
    resposta = anthropic.Anthropic().messages.create(
        model=config.MODELO_IA, max_tokens=4000, system=sistema,
        messages=[{"role": "user", "content": mensagem}])
    return "".join(b.text for b in resposta.content if getattr(b, "type", "") == "text")


INSTRUCOES_PLANTAO = """Você é o editor de plantão de um perfil de notícias de economia e negócios
para o público brasileiro. Receberá as manchetes principais do momento e a lista do que já foi
postado. Diga se existe um ACONTECIMENTO GRANDE, recente e ainda NÃO postado, que mereça furar a
fila agora. Exemplos de grande: resultado de eleição ou votação importante, decisão de juros
(Copom/Fed), queda ou alta forte de bolsa/dólar, grande fusão/aquisição, prisão ou saída de
figura central da economia/política, guerra/ataque com efeito econômico, desastre de grande
impacto, medida do governo que afeta todo mundo. NÃO é grande: notícia de rotina, opinião,
esporte, celebridade, crime comum, curiosidade, assunto já postado (mesmo com outro título).
Responda APENAS com JSON: {"urgente": <número da notícia ou null>, "motivo": "<curto>"}"""


def verificar_plantao(noticias: list[dict], recentes: list[str]) -> int | None:
    """Retorna o índice de uma notícia URGENTE ainda não postada, ou None."""
    if not noticias or not os.getenv("ANTHROPIC_API_KEY"):
        return None
    texto = _chamar_ia(INSTRUCOES_PLANTAO,
                       f"{_ja_postado(recentes)}\n\nManchetes do momento:\n{_lista(noticias)}")
    bloco = re.search(r"\{.*\}", texto, re.S)
    if not bloco:
        return None
    dados = json.loads(bloco.group(0))
    print("Plantão:", dados)
    idx = dados.get("urgente")
    if isinstance(idx, int) and 0 <= idx < len(noticias):
        return idx
    return None


def escrever(noticias: list[dict], nicho: str, recentes: list[str] | None = None) -> dict:
    """Retorna os textos do post. Sem chave da Anthropic, usa um texto de teste."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        n = noticias[0]
        return {"escolha": 0, "manchete": n["titulo"].upper()[:100],
                "comentario": "Texto de teste: configure a ANTHROPIC_API_KEY para o comentário da IA.",
                "linha_apoio": n["fonte"], "busca_imagem": "business office", "pular": False}

    texto = _chamar_ia(INSTRUCOES,
                       f"Nicho: {nicho}\n\n{_ja_postado(recentes or [])}\n\n"
                       f"Notícias disponíveis:\n{_lista(noticias)}")
    bloco = re.search(r"\{.*\}", texto, re.S)
    if not bloco:
        raise RuntimeError(f"A IA não devolveu o JSON esperado: {texto[:300]!r}")
    dados = json.loads(bloco.group(0))
    if dados.get("pular") or dados.get("escolha") is None or not dados.get("manchete"):
        return {"pular": True}
    dados["escolha"] = max(0, min(int(dados["escolha"]), len(noticias) - 1))
    dados["manchete"] = dados["manchete"].upper()[:180]
    return dados


def texto_do_post(textos: dict, noticia: dict) -> str:
    """Monta o texto final do post no X (limite de 280 caracteres).
    Se não couber, o comentário sai primeiro; a manchete com os números é preservada."""
    manchete = f"++ {textos['manchete']}"
    rodape = f"\n\nFonte: {noticia['fonte']}"
    comentario = f"\n\n{textos.get('comentario', '')}" if textos.get("comentario") else ""
    if len(manchete) + len(comentario) + len(rodape) > 280:
        comentario = ""
    texto = manchete + comentario + rodape
    if len(texto) > 280:
        texto = manchete[: 280 - len(rodape) - 1] + "…" + rodape
    return texto
