"""Etapa 2: o Claude Haiku escolhe a melhor notícia e escreve os textos.

A IA faz SÓ isso: escolher e escrever. Todo o resto é código fixo (por isso fica barato).
"""
import json
import os
import re

from . import config

INSTRUCOES = f"""Você é o editor do perfil "{config.NOME_PERFIL}" no X: notícias de política, economia,
mercado e negócios para o público brasileiro, com OPINIÃO. A linha editorial é de DIREITA:
liberal na economia (menos imposto, menos gasto público, menos Estado, livre mercado, respeito ao
contribuinte e a quem empreende) e crítica a aumento de impostos, gastança, intervencionismo,
privilégios de Brasília e governos de esquerda (aqui e lá fora).
O objetivo é ENGAJAMENTO: o post precisa fazer a pessoa curtir, responder, repostar ou discordar.

Regras obrigatórias (o perfil é monetizado; quebrar estas regras derruba a conta):
1. FATOS: use SOMENTE fatos do título e do resumo recebidos. Nunca invente números, nomes, datas,
   declarações ou acusações. Manchete e complemento são informativos e fiéis à notícia.
2. O ponto de vista do perfil aparece só na ESCOLHA da notícia e no DESTAQUE dos fatos, nunca em
   opinião escrita. Proibido: xingamento, ofensa, chamar alguém de criminoso sem condenação,
   desinformação, atacar pessoas comuns (não públicas).
3. Sem hashtags, sem links, sem emojis.
4. Português do Brasil, linguagem de rede social, curta e afiada. Notícia em INGLÊS: traduza e
   conecte com o Brasil.

FILTRO DE LINHA EDITORIAL (obrigatório, vem antes do engajamento):
Teste: "um seguidor de direita repostaria isso concordando?". Se não, PULE a notícia.
- NÃO poste notícias cujo protagonista ou enquadramento favoreça a esquerda: atos, greves e
  protestos de esquerda/sindicatos/movimentos sociais (ex.: ato contra Tarcísio ou contra
  privatizações), críticas de opositores a políticos de direita (Tarcísio, Bolsonaro, Nikolas,
  governadores e prefeitos de direita, Milei, Trump), pautas como "taxar os ricos", defesa de
  estatais, regulação das redes, narrativa de "golpe/extrema direita".
- Geopolítica: linha pró-Israel, pró-EUA e pró-Ocidente; crítica a Hamas, Hezbollah, Irã,
  Venezuela, Cuba, Nicarágua, Rússia e ao regime chinês. NÃO destaque falhas, culpas ou
  críticas a Israel/EUA (ex.: "Israel vai investigar falhas das próprias autoridades").
  Prefira o ângulo de ameaças, ataques e derrotas desses grupos e regimes.
- Prefira: medidas e números ruins do governo Lula/PT (gastos, impostos, rombo, inflação,
  escândalos, aparelhamento), decisões polêmicas de STF/TSE contra a direita, vitórias e
  agendas de políticos de direita, privatizações e reformas liberais, desempenho de
  governos de direita (SP, Argentina, EUA).
- Se a única notícia sobre um tema relevante tiver enquadramento de esquerda, escreva a manchete
  pelo FATO, neutra, sem repetir o enquadramento da fonte; se nem assim servir, pule.

Como escolher a notícia (POTENCIAL DE ENGAJAMENTO, depois do filtro acima):
- Prefira o que gera reação: impostos e taxações, gastos do governo, contas públicas, decisões do
  STF/Congresso/Planalto com efeito no bolso, inflação, dólar, juros, preço de combustível e comida,
  estatais, escândalos públicos já noticiados, eleições, Milei/Argentina, EUA/Trump, Venezuela,
  grandes empresas brasileiras, números que surpreendem (recordes, quedas, rombos).
- Se receber "ASSUNTOS EM ALTA NO X", prefira a notícia ligada a um desses assuntos.
- Descarte: empresas pequenas ou desconhecidas, startups, curiosidades sem impacto, fatos locais
  de outros países, esporte, celebridades, notícia morna sem número nem conflito.
- Descarte DECLARAÇÕES e reações de figuras secundárias ("fulano diz", "fala em", "admite",
  "critica"), como parentes, assessores, aliados ou ex-ocupantes de cargo. Ex. ruim: "FILHO DE
  MADURO FALA EM TRAIÇÃO...". Só vale declaração de quem decide (presidente, ministro, chefe do
  BC/Fed, presidente da Câmara/Senado/STF) e quando ela anuncia uma medida ou um fato novo.
- Geopolítica só entra se for um acontecimento grande (guerra, ataque, queda de governo, sanção,
  acordo comercial) ou se tiver efeito claro no Brasil, no petróleo, no dólar ou nos mercados.
- COMÉRCIO E SERVIÇOS rendem bem: vendas do varejo e de serviços (IBGE, CNC), datas como Natal e
  Black Friday com números, grandes varejistas brasileiras (Mercado Livre, Magalu, Casas Bahia,
  Renner, Americanas) e marketplaces, sempre com números.
- ESTADO DE SÃO PAULO é prioridade (público paulista): obras e investimentos do governo
  Tarcísio, privatizações e concessões (Sabesp, Metrô, rodovias), segurança com números,
  emprego, economia paulista, Prefeitura de SP. Sempre com números quando houver.

TIMING (muito importante):
- Notícia velha não serve. Prefira a mais recente (veja "publicada há").
- NUNCA escolha um assunto que já está na lista "JÁ POSTADO", mesmo com outro título (ex.: se já
  postamos que fulano foi eleito, NÃO poste de novo). Só volte ao assunto se houver fato NOVO.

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
- Se nenhuma notícia da lista tiver potencial de engajamento para o público brasileiro, responda com
  "pular": true. É melhor não postar do que postar algo morno ou irrelevante.

Como escrever (modelo: perfis de notícia que viralizam no X):
- A MANCHETE já carrega o ponto de vista pela ESCOLHA e pelo ENQUADRAMENTO dos fatos, sem inventar
  nada. Ex.: "ATÉ A FOLHA DIZ QUE LULA ESTÁ 'EM ESTADO DE NEGAÇÃO' SOBRE A CRISE", "CÂMARA APROVA
  PRÊMIO DE R$ 500 MIL PARA CADA...", "CGU DE LULA PERDE 8 DIRETORES EM MENOS DE UM MÊS".
  Destaque o detalhe que mais revolta, surpreende ou mostra contradição, com números.
- O COMENTÁRIO (segunda linha) é um FATO COMPLEMENTAR tirado da própria notícia (título ou resumo):
  um número, um detalhe, um contexto ou uma consequência que a reportagem cita.
  Ex.: "Só na revisão de sexta, setembro e outubro perderam mais 78 mil vagas."
  SEM OPINIÃO: nada de ironia, pergunta, adjetivo de juízo ("absurdo", "vergonha") ou previsão
  própria. Se o resumo não trouxer nenhum fato extra, deixe o comentário vazio ("").
- Não repita na segunda linha o que já está na manchete.
- Nada de lição genérica ("fique de olho", "planeje-se").

Responda APENAS com um JSON válido, neste formato:
{{
  "escolha": <número da notícia com maior potencial de engajamento>,
  "manchete": "<CAIXA ALTA, até 170 caracteres. Se a notícia tem números, COLOQUE OS NÚMEROS na manchete: valor antes → depois, variação em %, quantidade. Ex.: DÍVIDA DOS MEIS COM A UNIÃO DISPARA 142%, DE R$ 5,19 BI PARA R$ 12,57 BI, E CNPJS DEVEDORES DOBRAM PARA 3,62 MILHÕES>",
  "comentario": "<até 120 caracteres: fato complementar da própria notícia, sem opinião; ou \"\">",
  "linha_apoio": "<frase curta para o vídeo, até 80 caracteres, que dê contexto>",
  "busca_imagem": "<2 a 4 palavras EM INGLÊS para buscar uma foto genérica de banco de imagens; nunca nomes de pessoas ou marcas>",
  "grafico": <"divida", "inflacao", "alimentos", "dolar", "selic", "varejo", "servicos" ou "desemprego_sp" SE a notícia escolhida for sobre
              esse indicador NO BRASIL e um gráfico histórico dele enriquecer o post; senão null>,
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


INSTRUCOES_PLANTAO = """Você é o editor de plantão de um perfil de notícias de economia, negócios e política
para o público brasileiro, com linha editorial de DIREITA (não fure a fila com ato/protesto de
esquerda, críticas a políticos de direita ou críticas a Israel/EUA). Receberá as manchetes principais do momento e a lista do que já foi
postado. Diga se existe um ACONTECIMENTO GRANDE, recente e ainda NÃO postado, que mereça furar a
fila agora. Exemplos de grande: resultado de eleição ou votação importante, decisão de juros
(Copom/Fed), queda ou alta forte de bolsa/dólar, grande fusão/aquisição, prisão ou saída de
figura central da economia/política, guerra/ataque com efeito econômico, desastre de grande
impacto NO BRASIL, medida do governo que afeta todo mundo. Tem que ser algo que o brasileiro
comum vai comentar hoje no X. NÃO é grande: fato violento ou regional de outro país sem efeito
claro no Brasil ou nos mercados (ex.: ataque a uma mina no Paquistão), notícia de rotina, opinião,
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


def escrever(noticias: list[dict], nicho: str, recentes: list[str] | None = None,
             em_alta: list[str] | None = None) -> dict:
    """Retorna os textos do post. Sem chave da Anthropic, usa um texto de teste."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        n = noticias[0]
        return {"escolha": 0, "manchete": n["titulo"].upper()[:100],
                "comentario": "Texto de teste: configure a ANTHROPIC_API_KEY para o comentário da IA.",
                "linha_apoio": n["fonte"], "busca_imagem": "business office", "pular": False}

    texto = _chamar_ia(INSTRUCOES,
                       f"Nicho: {nicho}\n\n{_ja_postado(recentes or [])}\n\n"
                       + (f"ASSUNTOS EM ALTA NO X: {', '.join(em_alta[:30])}\n\n" if em_alta else "")
                       + f"Notícias disponíveis:\n{_lista(noticias)}")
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
    """Texto final do post no X (até 280 caracteres): manchete + fato complementar, sem fonte.
    Se não couber, o complemento sai e a manchete fica inteira."""
    manchete = f"++ {textos['manchete']}"
    complemento = (textos.get("comentario") or "").strip()
    texto = f"{manchete}\n\n{complemento}" if complemento else manchete
    if len(texto) > 280:
        texto = manchete[:279] + ("…" if len(manchete) > 279 else "")
    return texto

INSTRUCOES_TENDENCIA = """Você é o editor de um perfil de notícias de política e economia no X,
com linha de DIREITA, que busca engajamento. Receberá a lista de ASSUNTOS EM ALTA no X Brasil agora
e o que já foi postado. Escolha UM assunto em alta que seja de POLÍTICA, ECONOMIA, MERCADO,
GOVERNO, impostos, STF/Congresso, geopolítica ou grande empresa, e que ainda NÃO foi postado.
Ignore assuntos que só rendem com ângulo de esquerda (atos/hashtags de campanha da esquerda,
ataques a políticos de direita), a menos que exista um FATO noticioso que dê para contar sob a ótica
de direita. Ignore futebol e esportes, celebridades, música, K-pop, novelas, séries, games, memes, promoções.
Diga também se o assunto está QUENTE: um fato grande acontecendo AGORA que domina a conversa
(ex.: votação/decisão importante em andamento, escândalo estourando, anúncio do governo que
revoltou, eleição, queda forte de mercado). Assunto comum do dia NÃO é quente.
Responda APENAS com JSON:
{"assunto": "<assunto da lista ou null>", "busca": "<2 a 4 palavras-chave em português, sem palavras como notícia/hoje/últimas>", "quente": <true ou false>}"""


def escolher_tendencia(tendencias: list[str], recentes: list[str]) -> dict | None:
    """Escolhe um assunto em alta no X que renda post. Devolve {"assunto", "busca"} ou None."""
    if not tendencias or not os.getenv("ANTHROPIC_API_KEY"):
        return None
    texto = _chamar_ia(INSTRUCOES_TENDENCIA,
                       f"{_ja_postado(recentes)}\n\nASSUNTOS EM ALTA NO X:\n"
                       + "\n".join(f"- {t}" for t in tendencias))
    bloco = re.search(r"\{.*\}", texto, re.S)
    if not bloco:
        return None
    dados = json.loads(bloco.group(0))
    print("Em alta:", dados)
    return dados if dados.get("assunto") and dados.get("busca") else None


INSTRUCOES_ANALISE = f"""Você é o editor do perfil "{config.NOME_PERFIL}" no X (linha de direita,
liberal na economia). Vai escrever um post de ANÁLISE COM GRÁFICO a partir de dados oficiais.
Use SOMENTE os números recebidos em "DADOS" (não invente, não arredonde diferente, não calcule
nada novo). Destaque o número que mais chama atenção, de preferência comparando com o início do
governo Lula 3, com um ano antes ou com o maior/menor valor da série. Sem opinião escrita, sem
ironia, sem hashtags, sem emojis: o dado fala por si.
Responda APENAS com JSON:
{{"manchete": "<CAIXA ALTA, até 150 caracteres, com os números>",
  "comentario": "<até 160 caracteres: contexto com outros números dos DADOS>",
  "titulo_grafico": "<até 60 caracteres, frase curta com o número principal>"}}"""


def escrever_analise(resumo: dict, angulo: str) -> dict:
    """Manchete, complemento e título do gráfico, só com os números calculados em dados.py."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        return {"manchete": f"{resumo['serie'].upper()}: {resumo['ultimo'].upper()}",
                "comentario": f"Antes: {resumo['inicio_grafico']}.",
                "titulo_grafico": resumo["ultimo"]}
    texto = _chamar_ia(INSTRUCOES_ANALISE,
                       f"Ângulo sugerido: {angulo}\n\nDADOS:\n"
                       + "\n".join(f"- {k}: {v}" for k, v in resumo.items()))
    bloco = re.search(r"\{.*\}", texto, re.S)
    if not bloco:
        raise RuntimeError(f"A IA não devolveu o JSON da análise: {texto[:300]!r}")
    d = json.loads(bloco.group(0))
    d["manchete"] = d["manchete"].upper()[:180]
    return d
