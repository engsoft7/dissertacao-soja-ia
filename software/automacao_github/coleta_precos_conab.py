# -*- coding: utf-8 -*-
"""Preço da soja em grão recebido pelo produtor, da CONAB: por semana e município, e por mês e estado.

A CONAB levanta toda semana os preços agropecuários e publica o resultado no
Portal de Informações Agropecuárias, em arquivos de texto abertos:

    PrecosSemanalMunicipio.txt       semana a semana, por município levantado
    PrecosSemanalRegiaoImediata.txt  semana a semana, por região geográfica imediata
    PrecosMensalUF.txt               média do mês, por unidade da federação

Os dois trazem todos os produtos e níveis de comercialização (varejo, atacado,
preço pago e preço recebido pelo produtor), em R$/kg. Daqui sai só a soja em
grão no preço recebido pelo produtor, nos cinco estados do produto
(software/api_backend/estados.py), também em R$/saca de 60 kg. É a reserva
oficial da Agrolink, que não tem contrato com o produto e já mudou de formato
sem aviso.

O portal ficou com o certificado emitido para outro nome de 23/10 a 15/11/2026
(visto pelo monitor das fontes), e a coleta esperou: baixar sem conferir o
certificado não garante que o arquivo é da CONAB. A verificação fica sempre
ligada. Desde então a troca volta por minutos ou horas (06 e 10/12/2026): a
coleta tenta de novo, com esperas crescentes, por até 15 minutos, e, se não
der, falha sem gravar nada e a próxima execução agendada tenta outra vez.

O formato, conferido em 16/11/2026: separador ";", campos com espaços à
direita, decimal com vírgula, valor vazio quando não houve cotação, e linhas em
UTF-8 misturadas com linhas em Latin-1 no mesmo arquivo. No arquivo semanal o
nível de comercialização vem cortado em 20 caracteres ("PREÇO RECEBIDO P/ PR");
no mensal, inteiro. Um cabeçalho diferente do esperado interrompe a coleta com
erro, e o workflow abre uma issue em vez de gravar dado lido errado.

Os CSVs gravados guardam o histórico: a cada coleta, as linhas novas entram e
as que a CONAB revisou são trocadas, mas uma semana que saia do arquivo dela
continua aqui.

Uso:
    python coleta_precos_conab.py --diagnostico
        baixa e resume, sem gravar nada
    python coleta_precos_conab.py --saida pesquisa/dados/conab [--resumo resumo.md]
        grava as séries semanal municipal, semanal regional e mensal por UF
"""
from __future__ import annotations

import argparse
import collections
import csv
import io
import re
import sys
import unicodedata
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Iterable, Iterator

import requests

PASTA = "https://portaldeinformacoes.conab.gov.br/downloads/arquivos/"
URL_SEMANAL = PASTA + "PrecosSemanalMunicipio.txt"
URL_MENSAL = PASTA + "PrecosMensalUF.txt"
URL_REGIONAL = PASTA + "PrecosSemanalRegiaoImediata.txt"
PAGINA = "https://portaldeinformacoes.conab.gov.br/download-arquivos.html"
UA = {"User-Agent": "AgroInteligencia-Dissertacao/1.0 (UFPA; pesquisa academica)"}


# Retry curto para falhas transitórias de rede (timeout, conexão, 429 e 5xx).
_REPETIR_HTTP = {429, 500, 502, 503, 504}

# Certificado: o portal divide o IP 160.238.29.73 com outros sites da CONAB e,
# de vez em quando, apresenta o certificado de um deles (barramento.conab.gov.br
# em 06/12/2026; em 10/12 o monitor das fontes viu o certificado certo às 01:04
# UTC e a coleta, às 01:43, o errado). A troca dura minutos ou horas. A coleta
# nunca aceita o certificado errado nem desliga a verificação: só tenta de novo,
# com uma conexão nova, esperando cada vez mais, até ESPERA_CERTIFICADO segundos
# no total. Se não voltar, falha e a próxima execução agendada tenta outra vez.
ESPERA_CERTIFICADO = 900
_PRIMEIRA_ESPERA_CERTIFICADO = 30


def esperas_certificado(total: float = ESPERA_CERTIFICADO) -> list[float]:
    """As esperas entre as tentativas com certificado inválido: 30, 60, 120... até somar `total`."""
    esperas: list[float] = []
    proxima = float(_PRIMEIRA_ESPERA_CERTIFICADO)
    while total > 0 and sum(esperas) + proxima <= total:
        esperas.append(proxima)
        proxima *= 2
    resto = total - sum(esperas)
    if total > 0 and resto >= 1 and (not esperas or resto < proxima):
        esperas.append(resto)
    return esperas


def _get(url: str, espera_certificado: float | None = None, **kwargs):
    """GET com verificação de certificado sempre ligada.

    Falha de rede, 429 e 5xx: até 3 tentativas, com backoff e respeito a
    Retry-After. Certificado inválido: novas tentativas espaçadas até somar
    `espera_certificado` segundos (padrão ESPERA_CERTIFICADO), sem nunca aceitar
    o certificado errado.
    """
    import time
    esperas_ssl = esperas_certificado(ESPERA_CERTIFICADO if espera_certificado is None else espera_certificado)
    tentativa = falhas_ssl = 0
    while True:
        try:
            resposta = requests.get(url, **kwargs)
            resposta.raise_for_status()
            return resposta
        except requests.exceptions.SSLError as erro:
            # Não desativar verify nem aceitar certificado incompatível: só tentar de novo.
            if falhas_ssl >= len(esperas_ssl):
                raise
            espera = esperas_ssl[falhas_ssl]
            falhas_ssl += 1
            print(f"Certificado inválido em {url} ({_motivo_ssl(erro)}); tentativa {falhas_ssl + 1} "
                  f"de {len(esperas_ssl) + 1} daqui a {espera:.0f} s.", file=sys.stderr, flush=True)
        except requests.exceptions.HTTPError as erro:
            status = getattr(erro.response, "status_code", None)
            if status not in _REPETIR_HTTP or tentativa == 2:
                raise
            tentativa += 1
            cabecalho = getattr(erro.response, "headers", {}).get("Retry-After")
            espera = None
            if cabecalho:
                try:
                    espera = float(cabecalho)
                except (TypeError, ValueError):
                    try:
                        espera = (parsedate_to_datetime(cabecalho) - datetime.now(timezone.utc)).total_seconds()
                    except (TypeError, ValueError, OverflowError):
                        espera = None
            espera = max(0.0, min(30.0, espera if espera is not None else 2 ** (tentativa - 1)))
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            if tentativa == 2:
                raise
            tentativa += 1
            espera = min(2 ** (tentativa - 1), 8)
        time.sleep(espera)


def _motivo_ssl(erro: BaseException) -> str:
    """A parte útil da mensagem do erro de certificado."""
    m = re.search(r"certificate verify failed: ([^(]*?)\s*\(_ssl", str(erro))
    return m.group(1).strip() if m else str(erro)[:200]
ESTADOS = ("PA", "MT", "MA", "TO", "RO")
SACA_KG = 60
# Faixa de plausibilidade em R$/saca, a mesma de precos_para.py: fora dela é
# erro de digitação ou de unidade, e a linha fica de fora (e aparece no resumo).
PRECO_MIN, PRECO_MAX = 40.0, 400.0

COLUNAS_SEMANAL = ("produto", "classificao_produto", "id_produto", "nom_municipio", "cod_ibge", "uf",
                   "regiao", "ano", "mes", "data_inicial_final_semana", "semana",
                   "dsc_nivel_comercializacao", "valor_produto_kg")
COLUNAS_MENSAL = ("produto", "classificao_produto", "id_produto", "uf", "regiao", "ano", "mes",
                  "dsc_nivel_comercializacao", "valor_produto_kg")
COLUNAS_REGIONAL = ("produto", "classificao_produto", "id_produto", "nom_regiao_imediata", "cod_ibge", "uf",
                    "regiao", "ano", "mes", "semana", "data_inicial_final_semana", "nivel_comercializacao",
                    "vlr_unidade_medida", "unidade_medida", "vlr_produto_kg")

ARQ_SEMANAL = "precos_soja_semanal_municipio.csv"
ARQ_MENSAL = "precos_soja_mensal_uf.csv"
ARQ_REGIONAL = "precos_soja_semanal_regiao_imediata.csv"
CAMPOS_SEMANAL = ("uf", "cod_ibge", "municipio", "inicio", "fim", "preco_kg", "preco_saca")
CAMPOS_MENSAL = ("uf", "ano", "mes", "preco_kg", "preco_saca")
CAMPOS_REGIONAL = ("uf", "cod_ibge_regiao", "regiao_imediata", "inicio", "fim", "preco_kg", "preco_saca", "unidade_medida", "valor_original")

_MINUSCULAS = {"DA", "DAS", "DE", "DO", "DOS", "E"}


class FormatoNovo(RuntimeError):
    """O arquivo da CONAB não tem o formato esperado: a coleta para em vez de gravar dado lido errado."""


def texto(bruto: bytes) -> str:
    """Uma linha do arquivo: UTF-8 quando for, senão Latin-1, porque o arquivo mistura os dois."""
    try:
        return bruto.decode("utf-8")
    except UnicodeDecodeError:
        return bruto.decode("cp1252", "replace")


def normaliza(s: str) -> str:
    """Sem acento, em maiúsculas e com um espaço só entre as palavras."""
    s = unicodedata.normalize("NFKD", s)
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).upper().split())


def numero(s: str) -> float | None:
    """'2,08' → 2.08; vazio ou ilegível → None."""
    s = s.strip()
    if not s:
        return None
    try:
        return float(s.replace(".", "").replace(",", ".")) if "," in s else float(s)
    except ValueError:
        return None


def semana(s: str) -> tuple[date, date]:
    """'17-11-2025 - 21-11-2025' → (17/11/2025, 21/11/2025)."""
    datas = re.findall(r"(\d{2})-(\d{2})-(\d{4})", s)
    if len(datas) != 2:
        raise ValueError(f"semana ilegível: {s!r}")
    ini, fim = (date(int(a), int(m), int(d)) for d, m, a in datas)
    if fim < ini:
        raise ValueError(f"semana invertida: {s!r}")
    return ini, fim


def nome_municipio(bruto: str, uf: str) -> str:
    """'PRIMAVERA DO LESTE-MT' → 'Primavera do Leste'; "ALTA FLORESTA D'OESTE-RO" → "Alta Floresta D'Oeste"."""
    n = bruto.strip()
    if n.upper().endswith("-" + uf.upper()):
        n = n[: -len(uf) - 1].strip()
    palavras = []
    for i, p in enumerate(n.split()):
        if i and p.upper() in _MINUSCULAS:
            palavras.append(p.lower())
        else:
            palavras.append("'".join(q[:1].upper() + q[1:].lower() for q in p.split("'")))
    return " ".join(palavras)


def registros(linhas: Iterable[bytes], colunas: tuple[str, ...],
              descartes: collections.Counter | None = None) -> Iterator[dict[str, str]]:
    """As linhas do arquivo como dicionários, depois de conferir o cabeçalho."""
    it = iter(linhas)
    for bruto in it:
        cabecalho = texto(bruto).lstrip("﻿").strip()
        if cabecalho:
            break
    else:
        raise FormatoNovo("arquivo vazio")
    nomes = tuple(c.strip().lower() for c in cabecalho.split(";"))
    if nomes != colunas:
        raise FormatoNovo(f"cabeçalho {nomes}; esperado {colunas}")
    for bruto in it:
        linha = texto(bruto).rstrip("\r\n")
        if not linha.strip():
            continue
        campos = [c.strip() for c in linha.split(";")]
        if len(campos) != len(colunas):
            if descartes is not None:
                descartes["linha com outro número de campos"] += 1
            continue
        yield dict(zip(colunas, campos))


def soja_recebido(r: dict[str, str]) -> bool:
    """Soja em grão, preço recebido pelo produtor.

    O teste é folgado de propósito: "EM GRÃOS" e "PREÇO RECEBIDO" chegam com
    acento, sem acento ou cortados, conforme a linha e o arquivo. Os outros
    níveis (varejo, atacado, preço pago pelo produtor) não têm "RECEBIDO".
    """
    return (normaliza(r["produto"]) == "SOJA" and normaliza(r["classificao_produto"]).startswith("EM GR")
            and "RECEBIDO" in normaliza(r["dsc_nivel_comercializacao"]))


def _preco(valor: str, descartes: collections.Counter) -> tuple[float, float] | None:
    kg = numero(valor)
    if kg is None:
        descartes["sem valor"] += 1
        return None
    saca = round(kg * SACA_KG, 2)
    if not PRECO_MIN <= saca <= PRECO_MAX:
        descartes["fora da faixa de R$ 40 a R$ 400 por saca"] += 1
        return None
    return kg, saca


def semanal_por_municipio(linhas: Iterable[bytes]) -> tuple[list[dict], collections.Counter]:
    """Soja em grão, preço recebido pelo produtor, por município e semana, nos estados do produto."""
    saida: dict[tuple, dict] = {}
    descartes: collections.Counter = collections.Counter()
    for r in registros(linhas, COLUNAS_SEMANAL, descartes):
        uf = r["uf"].upper()
        if uf not in ESTADOS or not soja_recebido(r):
            continue
        preco = _preco(r["valor_produto_kg"], descartes)
        if preco is None:
            continue
        try:
            ini, fim = semana(r["data_inicial_final_semana"])
        except ValueError:
            descartes["semana ilegível"] += 1
            continue
        chave = (uf, r["cod_ibge"], ini.isoformat())
        if chave in saida and saida[chave]["preco_kg"] != preco[0]:
            descartes["semana repetida com outro valor (vale a última)"] += 1
        saida[chave] = {"uf": uf, "cod_ibge": r["cod_ibge"], "municipio": nome_municipio(r["nom_municipio"], uf),
                        "inicio": ini.isoformat(), "fim": fim.isoformat(),
                        "preco_kg": preco[0], "preco_saca": preco[1]}
    return _ordena_semanal(saida.values()), descartes


def mensal_por_uf(linhas: Iterable[bytes]) -> tuple[list[dict], collections.Counter]:
    """Soja em grão, preço recebido pelo produtor, média do mês em cada estado do produto."""
    saida: dict[tuple, dict] = {}
    descartes: collections.Counter = collections.Counter()
    for r in registros(linhas, COLUNAS_MENSAL, descartes):
        uf = r["uf"].upper()
        if uf not in ESTADOS or not soja_recebido(r):
            continue
        preco = _preco(r["valor_produto_kg"], descartes)
        if preco is None:
            continue
        try:
            ano, mes = int(r["ano"]), int(r["mes"])
            if not 1 <= mes <= 12:
                raise ValueError
        except ValueError:
            descartes["mês ilegível"] += 1
            continue
        saida[(uf, ano, mes)] = {"uf": uf, "ano": ano, "mes": mes, "preco_kg": preco[0], "preco_saca": preco[1]}
    return _ordena_mensal(saida.values()), descartes


def semanal_por_regiao_imediata(linhas: Iterable[bytes]) -> tuple[list[dict], collections.Counter]:
    """Soja em grão recebida pelo produtor, por região geográfica imediata e semana.

    O código IBGE de seis dígitos identifica a região imediata, não um município.
    O preço oficial em R$/kg é mantido e convertido para R$/saca de 60 kg.
    Só aceita unidade kg para impedir conversão de unidade errada.
    """
    saida: dict[tuple, dict] = {}
    descartes: collections.Counter = collections.Counter()
    for r in registros(linhas, COLUNAS_REGIONAL, descartes):
        uf = r["uf"].strip().upper()
        if uf not in ESTADOS or normaliza(r["produto"]) != "SOJA":
            continue
        if not normaliza(r["classificao_produto"]).startswith("EM GR"):
            continue
        if "RECEBIDO" not in normaliza(r["nivel_comercializacao"]):
            continue
        unidade = normaliza(r["unidade_medida"])
        if unidade not in {"KG", "60 KG"}:
            descartes["unidade diferente de kg ou saca de 60 kg"] += 1
            continue
        preco = _preco(r["vlr_produto_kg"], descartes)
        if preco is None:
            continue
        try:
            ini, fim = semana(r["data_inicial_final_semana"])
        except ValueError:
            descartes["semana ilegível"] += 1
            continue
        codigo = r["cod_ibge"].strip()
        if not re.fullmatch(r"\d{6}", codigo):
            descartes["código IBGE regional inválido"] += 1
            continue
        regiao = " ".join(r["nom_regiao_imediata"].strip().split()).title()
        chave = (uf, codigo, ini.isoformat())
        if chave in saida and saida[chave]["preco_kg"] != preco[0]:
            descartes["semana regional repetida com outro valor (vale a última)"] += 1
        saida[chave] = {"uf": uf, "cod_ibge_regiao": codigo, "regiao_imediata": regiao,
                        "inicio": ini.isoformat(), "fim": fim.isoformat(),
                        "preco_kg": preco[0], "preco_saca": preco[1],
                        "unidade_medida": unidade, "valor_original": _formata(preco[0])}
    return sorted(saida.values(), key=lambda x: (x["uf"], x["regiao_imediata"], x["inicio"])), descartes

def _ordena_semanal(linhas: Iterable[dict]) -> list[dict]:
    return sorted(linhas, key=lambda x: (x["uf"], x["municipio"], x["cod_ibge"], x["inicio"]))


def _ordena_mensal(linhas: Iterable[dict]) -> list[dict]:
    return sorted(linhas, key=lambda x: (x["uf"], int(x["ano"]), int(x["mes"])))


def _formata(v) -> str:
    if isinstance(v, float):
        return f"{v:.4f}".rstrip("0").rstrip(".")
    return str(v)


def le_csv(caminho: Path) -> list[dict]:
    if not caminho.exists():
        return []
    with caminho.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def junta(antigas: list[dict], novas: list[dict], chave: tuple[str, ...]) -> list[dict]:
    """O histórico gravado mais a coleta de agora; na mesma chave, vale a coleta de agora."""
    por_chave = {tuple(str(l[c]) for c in chave): {k: _formata(v) for k, v in l.items()} for l in antigas}
    for l in novas:
        por_chave[tuple(str(l[c]) for c in chave)] = {k: _formata(v) for k, v in l.items()}
    return list(por_chave.values())


def grava(linhas: list[dict], campos: tuple[str, ...], caminho: Path) -> bool:
    """Grava o CSV; devolve se o conteúdo mudou."""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    for l in linhas:
        w.writerow({k: _formata(l[k]) for k in campos})
    novo = buf.getvalue()
    if caminho.exists() and caminho.read_text(encoding="utf-8") == novo:
        return False
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(novo, encoding="utf-8")
    return True


def _reais(v) -> str:
    return f"R$ {float(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _br(iso: str) -> str:
    a, m, d = iso.split("-")
    return f"{d}/{m}/{a}"


def resumo(semanal: list[dict], mensal: list[dict], regional: list[dict], descartes: collections.Counter) -> str:
    """O que há em cada estado, para o log e para o corpo do PR."""
    out = ["## Preço da soja em grão recebido pelo produtor (CONAB)", "",
           f"Fonte: [Portal de Informações Agropecuárias da CONAB]({PAGINA}), "
           "arquivos PrecosSemanalMunicipio.txt e PrecosMensalUF.txt. Valores em R$/saca de 60 kg.", ""]
    if semanal:
        out += ["### Por semana e município", "", "| UF | Município | Semanas | Desde | Última semana | Preço |",
                "|---|---|---:|---|---|---:|"]
        grupos = collections.defaultdict(list)
        for l in semanal:
            grupos[(l["uf"], l["municipio"])].append(l)
        for (uf, mun), ls in sorted(grupos.items()):
            ls = sorted(ls, key=lambda x: x["inicio"])
            out.append(f"| {uf} | {mun} | {len(ls)} | {_br(ls[0]['inicio'])} | "
                       f"{_br(ls[-1]['inicio'])} a {_br(ls[-1]['fim'])} | {_reais(ls[-1]['preco_saca'])} |")
        out.append("")
    if regional:
        out += ["### Preço semanal por região geográfica imediata", "",
                "| UF | Região imediata | Código IBGE regional | Última semana | Preço |",
                "|---|---|---:|---|---:|"]
        grupos = collections.defaultdict(list)
        for l in regional:
            grupos[(l["uf"], l["cod_ibge_regiao"], l["regiao_imediata"])].append(l)
        for (uf, codigo, nome), ls in sorted(grupos.items()):
            ultima = max(ls, key=lambda x: x["inicio"])
            inicio, fim = _br(ultima["inicio"]), _br(ultima["fim"])
            out.append(f"| {uf} | {nome} | {codigo} | {inicio} a {fim} | {_reais(ultima['preco_saca'])} |")
        out += ["", "A cotação é regional; não representa uma cotação municipal.", ""]
    if mensal:
        out += ["### Média do mês por estado", "", "| UF | Meses | Desde | Último mês | Preço |", "|---|---:|---|---|---:|"]
        grupos = collections.defaultdict(list)
        for l in mensal:
            grupos[l["uf"]].append(l)
        for uf, ls in sorted(grupos.items()):
            ls = sorted(ls, key=lambda x: (int(x["ano"]), int(x["mes"])))
            out.append(f"| {uf} | {len(ls)} | {int(ls[0]['mes']):02d}/{ls[0]['ano']} | "
                       f"{int(ls[-1]['mes']):02d}/{ls[-1]['ano']} | {_reais(ls[-1]['preco_saca'])} |")
        out.append("")
    sem_dado = [uf for uf in ESTADOS if uf not in {l["uf"] for l in semanal} | {l["uf"] for l in mensal} | {l["uf"] for l in regional}]
    if sem_dado:
        out += [f"Sem preço de soja em grão nos arquivos: {', '.join(sem_dado)}.", ""]
    if descartes:
        out += ["Linhas deixadas de fora: " + "; ".join(f"{n} {motivo}" for motivo, n in sorted(descartes.items())) + ".", ""]
    return "\n".join(out)


def baixa(url: str, espera_certificado: float | None = None) -> Iterator[bytes]:
    """As linhas do arquivo, com a verificação de certificado ligada (o padrão do requests)."""
    with _get(url, espera_certificado, headers=UA, timeout=(15, 180), stream=True) as r:
        r.raise_for_status()
        yield from r.iter_lines()


def ultima_semana_gravada(pasta: Path) -> str | None:
    """O fim da semana mais recente já gravada (série regional ou municipal), em ISO."""
    fins = [l.get("fim", "") for nome in (ARQ_REGIONAL, ARQ_SEMANAL) for l in le_csv(pasta / nome)]
    fins = [f for f in fins if re.fullmatch(r"\d{4}-\d{2}-\d{2}", f or "")]
    return max(fins) if fins else None


def tipo_da_falha(erro: BaseException) -> str:
    """Uma linha que diz o que falhou, para o log e para a issue."""
    if isinstance(erro, requests.exceptions.SSLError):
        return (f"certificado do portal da CONAB inválido ({_motivo_ssl(erro)}), mesmo depois de "
                "novas tentativas; a verificação continua ligada")
    if isinstance(erro, requests.exceptions.HTTPError):
        status = getattr(getattr(erro, "response", None), "status_code", "?")
        return f"o portal da CONAB respondeu HTTP {status}"
    if isinstance(erro, (requests.exceptions.Timeout, requests.exceptions.ConnectionError)):
        return f"portal da CONAB fora do ar ou lento ({type(erro).__name__})"
    if isinstance(erro, FormatoNovo):
        return f"formato novo nos arquivos da CONAB: {erro}"
    return f"{type(erro).__name__}: {erro}"


def relatorio_de_falha(erro: BaseException, pasta: Path | None) -> str:
    """O texto em Markdown que vai para a issue quando a coleta falha."""
    linhas = [f"**Motivo:** {tipo_da_falha(erro)}.", ""]
    ultima = ultima_semana_gravada(pasta) if pasta is not None else None
    if ultima:
        linhas.append(f"Nada foi gravado: o painel, a API e o app seguem com os preços da última coleta boa "
                      f"(semana até {_br(ultima)}).")
    else:
        linhas.append("Nada foi gravado: ficam os preços da última coleta boa.")
    if isinstance(erro, requests.exceptions.SSLError):
        linhas += ["", "O portal às vezes apresenta, por minutos ou horas, o certificado de outro site da CONAB "
                   "no mesmo servidor. A próxima execução agendada tenta de novo, e esta issue é fechada "
                   "sozinha quando a coleta voltar a funcionar."]
    return "\n".join(linhas) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--diagnostico", action="store_true", help="baixa e resume, sem gravar nada")
    ap.add_argument("--saida", type=Path, help="pasta onde gravar os CSVs (pesquisa/dados/conab)")
    ap.add_argument("--resumo", type=Path, help="grava também o resumo em Markdown neste arquivo")
    ap.add_argument("--falha", type=Path, help="se a coleta falhar, grava aqui o motivo em Markdown (para a issue)")
    ap.add_argument("--espera-certificado", type=float, default=ESPERA_CERTIFICADO, metavar="SEGUNDOS",
                    help=f"quanto esperar, ao todo, que o portal volte a apresentar o certificado certo "
                         f"(padrão: {ESPERA_CERTIFICADO})")
    args = ap.parse_args(argv)
    if not args.diagnostico and args.saida is None:
        ap.error("use --diagnostico ou --saida")

    try:
        semanal, d1 = semanal_por_municipio(baixa(URL_SEMANAL, args.espera_certificado))
        mensal, d2 = mensal_por_uf(baixa(URL_MENSAL, args.espera_certificado))
        regional, d3 = semanal_por_regiao_imediata(baixa(URL_REGIONAL, args.espera_certificado))
        if not semanal and not mensal and not regional:
            raise FormatoNovo("nenhuma linha de soja em grão (preço recebido pelo produtor) nos estados do produto")
    except (requests.exceptions.RequestException, FormatoNovo) as erro:
        print(f"FALHA na coleta: {tipo_da_falha(erro)}.", file=sys.stderr)
        print(f"Detalhe: {type(erro).__name__}: {str(erro)[:600]}", file=sys.stderr)
        if args.falha is not None:
            args.falha.write_text(relatorio_de_falha(erro, args.saida), encoding="utf-8")
        return 1

    if args.saida is not None and not args.diagnostico:
        semanal = _ordena_semanal(junta(le_csv(args.saida / ARQ_SEMANAL), semanal, ("uf", "cod_ibge", "inicio")))
        mensal = _ordena_mensal(junta(le_csv(args.saida / ARQ_MENSAL), mensal, ("uf", "ano", "mes")))
        regional = sorted(junta(le_csv(args.saida / ARQ_REGIONAL), regional,
                                 ("uf", "cod_ibge_regiao", "inicio")),
                          key=lambda x: (x["uf"], x["regiao_imediata"], x["inicio"]))
        mudou = [nome for nome, linhas, campos in ((ARQ_SEMANAL, semanal, CAMPOS_SEMANAL),
                                                   (ARQ_MENSAL, mensal, CAMPOS_MENSAL),
                                                   (ARQ_REGIONAL, regional, CAMPOS_REGIONAL))
                 if grava(linhas, campos, args.saida / nome)]
        print("Arquivos alterados:", ", ".join(mudou) if mudou else "nenhum")

    texto_resumo = resumo(semanal, mensal, regional, d1 + d2 + d3)
    print(texto_resumo)
    if args.resumo is not None:
        args.resumo.write_text(texto_resumo, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
