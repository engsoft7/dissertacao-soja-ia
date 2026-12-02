# -*- coding: utf-8 -*-
"""
Núcleo do painel de estimativa de produtividade da soja no Pará.

Decisões metodológicas (ver dissertação, seção 6):

1. A estimativa combina um MODELO DE REFERÊNCIA (média histórica do município
   somada à tendência tecnológica) com uma correção prevista por Aprendizado de
   Máquina a partir de variáveis climáticas e espectrais.

2. A validação é temporal (leave-one-year-out). Nunca se usa amostragem
   aleatória: como cada município aparece em várias safras, um split aleatório
   coloca o mesmo município no treino e no teste, o modelo memoriza sua média e
   a métrica resultante é otimista e inválida.

3. O painel exibe SEMPRE a margem de erro. Uma estimativa sem incerteza declarada
   não é informação útil para decisão.

4. Sinaliza-se quando a produtividade oficial (PAM/IBGE) repete o valor da safra
   anterior. Cerca de 40% dos pares de safras consecutivas nos municípios
   paraenses apresentam esse padrão, o que limita a confiabilidade do valor
   observado e, por consequência, da estimativa calibrada sobre ele.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

# Sobe quando o painel passa a depender de algo novo deste módulo: o app.py
# recarrega o módulo se a versão em memória for mais velha (Streamlit Cloud).
VERSAO_DO_MODULO = 4  # 4: max_iter ampliado após diagnóstico de convergência nos estados

FEATURES = [
    "NDVI_mean", "NDVI_max", "EVI_mean", "EVI_max",
    "precip_total", "etp_total", "balanco_hidrico",
    "temp_mean", "temp_max", "srad_mean",
]
ALVO = "rendimento_kg_ha"


# --------------------------------------------------------------------- dados
def carregar(caminho: str) -> pd.DataFrame:
    df = pd.read_csv(caminho)
    df["balanco_hidrico"] = df["precip_total"] - df["etp_total"]
    df = df.dropna(subset=FEATURES + [ALVO]).reset_index(drop=True)
    return df.sort_values(["municipio", "ano"]).reset_index(drop=True)


# ---------------------------------------------------- modelo de referência
def _tendencia(anos: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Inclinação da tendência tecnológica e ano médio, ajustados no treino."""
    lin = LinearRegression().fit(anos.reshape(-1, 1), y)
    return float(lin.coef_[0]), float(anos.mean())


def _baseline(df_treino: pd.DataFrame, municipios: pd.Series, anos: pd.Series) -> np.ndarray:
    """Média histórica do município + tendência. Não usa clima nem NDVI."""
    slope, ano_medio = _tendencia(df_treino["ano"].values, df_treino[ALVO].values)
    medias = df_treino.groupby("municipio")[ALVO].mean()
    geral = df_treino[ALVO].mean()
    return np.array([
        medias.get(m, geral) + slope * (a - ano_medio)
        for m, a in zip(municipios, anos)
    ])


# O regressor da correção, declarado em dados e não dentro da chamada. Estava
# escrito duas vezes — em treinar() e em validar() —, e duas cópias de um
# hiperparâmetro é uma que pode ficar para trás sem ninguém ver.
#
# Fica aqui em cima, e em literais, para que o teste de procedência das métricas
# consiga lê-lo sem importar o sklearn: o job de testes instala só pytest,
# pandas e requests, de propósito, e carregar a biblioteca inteira para conferir
# um nome e cinco números sairia caro em todo push.
REGRESSOR = "MLPRegressor"
HIPERPARAMETROS = {"hidden_layer_sizes": (64, 32), "alpha": 0.01,
                   "max_iter": 1600, "early_stopping": True, "random_state": 42}


def _regressor() -> MLPRegressor:
    return MLPRegressor(**HIPERPARAMETROS)


def assinatura_do_modelo() -> dict:
    """Identidade do regressor, para gravar junto com as métricas.

    É o que permite descobrir que as métricas publicadas pertencem a outro
    modelo — que foi o que aconteceu entre 26/07/2026 e 18/09/2026.
    """
    return {"classe": REGRESSOR,
            "parametros": {k: str(v) for k, v in sorted(HIPERPARAMETROS.items())}}


# ------------------------------------------------------------------- modelo
class Estimador:
    """Baseline + correção climática aprendida sobre o resíduo.

    O modelo é o Perceptron Multicamadas, e não outro: é o que a Tabela 6 da
    dissertação documenta para a base completa do Pará, e é dele que saem as
    métricas que o painel informa. Entre 26/07/2026 e esta revisão o painel
    rodou uma Random Forest, trocada para dar resposta aos cursores de clima,
    mas as métricas gravadas continuaram sendo as do MLP — o painel previa com
    um modelo e informava a precisão de outro.

    O custo de voltar está registrado: a correção que o MLP soma à referência
    é de 0,65 kg/ha em média, contra 94,0 kg/ha da Random Forest. O simulador
    de clima, portanto, quase não move a previsão. Isso não é defeito de
    implementação — é o achado da dissertação aparecendo no produto: sobre uma
    variável-alvo que repete o valor em 40,1% dos pares de safras sucessivas,
    não há o que o clima explique além do que o histórico já explicava.
    """

    def __init__(self) -> None:
        self.scaler: StandardScaler | None = None
        self.modelo: MLPRegressor | None = None
        self.df: pd.DataFrame | None = None
        self.rmse: float | None = None
        self.mae: float | None = None
        self.r2: float | None = None
        self.r2_baseline: float | None = None
        # Faixa observada de cada preditor no treino. O cenário climático do
        # simulador fica preso a ela porque fora dali a resposta não se apoia
        # em dado nenhum: a rede prolonga a superfície que ajustou, sem nada
        # que a sustente. Simular chuva zero, por exemplo, já produziu colheita
        # ACIMA da média.
        self.faixas: dict[str, tuple[float, float]] = {}

    def treinar(self, df: pd.DataFrame) -> "Estimador":
        self.df = df
        base = _baseline(df, df["municipio"], df["ano"])
        residuo = df[ALVO].values - base
        self.scaler = StandardScaler().fit(df[FEATURES].values)
        self.modelo = _regressor().fit(
            self.scaler.transform(df[FEATURES].values), residuo)
        self.faixas = {f: (float(df[f].min()), float(df[f].max())) for f in FEATURES}
        self.associacao = associacao_climatica(df)
        return self

    def cenario(self, fator_chuva: float, delta_temp: float) -> dict:
        """Quanto um ano com a chuva multiplicada por [fator_chuva] e a
        temperatura [delta_temp] °C acima do normal do município muda a
        estimativa, pelo que a base mostra (associacao_climatica)."""
        return efeito_do_cenario(self.associacao, fator_chuva, delta_temp)

    def validar(self, df: pd.DataFrame) -> dict:
        """Leave-one-year-out. É a única métrica que o painel reporta."""
        anos = [a for a in sorted(df["ano"].unique()) if (df["ano"] == a).sum() >= 4]
        y_obs, y_est, y_base = [], [], []
        for ano in anos:
            treino, teste = df[df["ano"] != ano], df[df["ano"] == ano]
            b_tr = _baseline(treino, treino["municipio"], treino["ano"])
            b_te = _baseline(treino, teste["municipio"], teste["ano"])
            sc = StandardScaler().fit(treino[FEATURES].values)
            mdl = _regressor()
            mdl.fit(sc.transform(treino[FEATURES].values), treino[ALVO].values - b_tr)
            y_obs += list(teste[ALVO].values)
            y_est += list(b_te + mdl.predict(sc.transform(teste[FEATURES].values)))
            y_base += list(b_te)
        y_obs, y_est, y_base = map(np.array, (y_obs, y_est, y_base))
        self.rmse = float(np.sqrt(mean_squared_error(y_obs, y_est)))
        self.mae = float(mean_absolute_error(y_obs, y_est))
        self.r2 = float(r2_score(y_obs, y_est))
        self.r2_baseline = float(r2_score(y_obs, y_base))
        return {
            "rmse": self.rmse, "mae": self.mae, "r2": self.r2,
            "r2_baseline": self.r2_baseline,
            "rrmse": self.rmse / y_obs.mean() * 100,
            "n": len(y_obs), "anos_testados": len(anos),
        }

    def limitar_clima(self, clima: dict) -> tuple[dict, list[str]]:
        """Prende cada preditor à faixa vista no treino.

        Devolve o clima limitado e a lista de variáveis que precisaram ser
        presas. Quem chama deve avisar o usuário quando a lista não for vazia:
        ali o modelo está fora do domínio em que foi ajustado.
        """
        if not self.faixas:
            return dict(clima), []
        limitado, fora = dict(clima), []
        for f, (menor, maior) in self.faixas.items():
            if f not in limitado:
                continue
            v = float(limitado[f])
            if v < menor or v > maior:
                limitado[f] = menor if v < menor else maior
                fora.append(f)
        return limitado, fora

    def estimar(self, municipio: str, ano: int, clima: dict | None = None) -> dict:
        """Estimativa pontual, sempre acompanhada da margem de erro."""
        if self.modelo is None or self.df is None:
            raise RuntimeError("chame treinar() antes de estimar()")

        base = float(_baseline(self.df, pd.Series([municipio]), pd.Series([ano]))[0])

        hist = self.df[self.df["municipio"] == municipio]
        if clima is None:
            if hist.empty:
                x = self.df[FEATURES].mean().values
            else:
                x = hist[FEATURES].mean().values
            origem = "médias históricas do município"
            fora_da_faixa = []
        else:
            clima, fora_da_faixa = self.limitar_clima(clima)
            x = np.array([clima[f] for f in FEATURES], dtype=float)
            origem = "clima informado para a safra"

        correcao = float(self.modelo.predict(self.scaler.transform(x.reshape(1, -1)))[0])
        estimativa = base + correcao
        margem = self.rmse if self.rmse else float("nan")
        return {
            "estimativa_kg_ha": estimativa,
            "baseline_kg_ha": base,
            "correcao_climatica_kg_ha": correcao,
            "margem_kg_ha": margem,
            "fora_da_faixa": fora_da_faixa,
            "intervalo": (estimativa - margem, estimativa + margem),
            "origem_das_variaveis": origem,
        }


# ------------------------------------------------- cenário climático
# O simulador perguntava à rede o que aconteceria com a chuva mudada e todo o
# resto no normal. Nos dados, um ano mais seco também é mais quente, mais
# ensolarado e menos verde (no Maranhão, a anomalia de chuva tem correlação de
# −0,67 com a de radiação), e essa combinação quase não existe: a rede
# respondia a ela ao contrário do que a base mostra (menos chuva, mais soja no
# Maranhão). E os controles iam a ±50% de chuva e +3 °C, quando um município
# raramente foge mais de 20% a 30% da sua chuva normal, e de −0,7 a +1,2 °C.
#
# O cenário passa a sair direto dos dados: o quanto a produtividade fugiu da
# referência, em média, por 1% de chuva e por 1 °C acima do normal do próprio
# município, as duas juntas. Só conta o coeficiente cujo IC95 (reamostragem de
# safras, como na Tabela 6) não inclui o zero; o outro vale zero, e a tela diz
# que a base não mostra efeito claro. Fora da faixa de 5% a 95% das anomalias
# observadas no estado, o cenário é preso ao limite e marcado.
CHUVA, TEMPERATURA = "precip_total", "temp_mean"


def associacao_climatica(df: pd.DataFrame, reamostragens: int = 1000, semente: int = 42) -> dict:
    """Associação da anomalia de chuva (%) e de temperatura (°C) com o resíduo da referência."""
    medias = df.groupby("municipio")[[CHUVA, TEMPERATURA]].transform("mean")
    x = np.column_stack([(df[CHUVA] / medias[CHUVA] - 1) * 100, df[TEMPERATURA] - medias[TEMPERATURA]])
    y = df[ALVO].values - _baseline(df, df["municipio"], df["ano"])
    coef = LinearRegression().fit(x, y).coef_
    anos = df["ano"].values
    unicos = np.unique(anos)
    por_ano = {a: np.where(anos == a)[0] for a in unicos}
    rng = np.random.default_rng(semente)
    amostras = []
    for _ in range(reamostragens):
        idx = np.concatenate([por_ano[a] for a in rng.choice(unicos, len(unicos))])
        amostras.append(LinearRegression().fit(x[idx], y[idx]).coef_)
    lo, hi = np.percentile(amostras, [2.5, 97.5], axis=0)
    faixa = np.percentile(x, [5, 95], axis=0)
    saida = {}
    for i, (nome, unidade) in enumerate((("chuva", "kg/ha por 1% de chuva"), ("temperatura", "kg/ha por °C"))):
        saida[nome] = {"kg_ha": float(coef[i]), "ic95": [float(lo[i]), float(hi[i])], "unidade": unidade,
                       "vale": bool(lo[i] > 0 or hi[i] < 0),
                       "faixa": [float(faixa[0][i]), float(faixa[1][i])]}
    saida["registros"] = int(len(df))
    return saida


def efeito_do_cenario(assoc: dict, fator_chuva: float, delta_temp: float) -> dict:
    """Efeito do cenário, em kg/ha, com as variáveis que precisaram ser presas à faixa observada."""
    pedido = {"chuva": (fator_chuva - 1) * 100, "temperatura": float(delta_temp)}
    fora, efeito, usado = [], 0.0, {}
    for nome, valor in pedido.items():
        a = assoc[nome]
        menor, maior = a["faixa"]
        v = min(max(valor, menor), maior)
        if abs(v - valor) > 1e-9:
            fora.append(CHUVA if nome == "chuva" else TEMPERATURA)
        usado[nome] = v
        if a["vale"]:
            efeito += a["kg_ha"] * v
    return {"delta_kg_ha": efeito, "fora_da_faixa": fora, "usado": usado}


# ---------------------------------------------- qualidade do dado oficial
REAMOSTRAGENS_SAFRAS = 2000


def sensibilidade_climatica(df: pd.DataFrame, variavel: str = "precip_total") -> dict:
    """Associação entre um preditor climático e a produtividade observada.

    Serve para a interface do simulador dizer o que o modelo pode prometer.
    É calculado da base, e não fixado em código, porque a base se atualiza
    mensalmente e um valor digitado envelheceria sem avisar.
    """
    x, y = df[variavel].values, df[ALVO].values
    r = float(np.corrcoef(x, y)[0, 1])
    # O p de Pearson trata cada registro como independente, e os municípios de
    # uma mesma safra não são: o clima de um ano é parecido no estado inteiro.
    # Com a safra 2025 na base, ele caiu para 0,020 e passou a contradizer o
    # "não é distinguível de zero" do painel. O teste reamostra safras
    # inteiras, como o IC95 da Tabela 6, com semente fixa para o número não
    # mudar de uma execução para outra.
    anos = df["ano"].values
    unicos = np.unique(anos)
    por_ano = {a: np.where(anos == a)[0] for a in unicos}
    rng = np.random.default_rng(42)
    amostras = []
    for _ in range(REAMOSTRAGENS_SAFRAS):
        i = np.concatenate([por_ano[a] for a in rng.choice(unicos, len(unicos))])
        amostras.append(np.corrcoef(x[i], y[i])[0, 1])
    amostras = np.array(amostras)
    ic95 = np.percentile(amostras, [2.5, 97.5])
    p = min(1.0, 2 * min(float((amostras <= 0).mean()), float((amostras >= 0).mean())))
    tercos = pd.qcut(df[variavel], 3, labels=["menor", "medio", "maior"])
    desvio = (df[ALVO].values - _baseline(df, df["municipio"], df["ano"]))
    por_terco = pd.Series(desvio).groupby(tercos.values, observed=True).mean()
    return {
        "variavel": variavel,
        "r": r,
        "p": p,
        "ic95": [float(ic95[0]), float(ic95[1])],
        "teste": "reamostragem de safras",
        "n": int(len(df)),
        "amplitude_kg_ha": float(por_terco.max() - por_terco.min()),
    }


def diagnostico_pam(df: pd.DataFrame, municipio: str) -> dict:
    """Detecta repetição de valores na série oficial de um município."""
    serie = df[df["municipio"] == municipio].sort_values("ano")
    v = serie[ALVO].values
    if len(v) < 2:
        return {"pares": 0, "repetidos": 0, "taxa": 0.0, "maior_sequencia": 0, "anos_repetidos": []}

    iguais = np.diff(v) == 0
    anos_rep = serie["ano"].values[1:][iguais].tolist()

    maior = atual = 1
    for i in range(1, len(v)):
        atual = atual + 1 if v[i] == v[i - 1] else 1
        maior = max(maior, atual)

    return {
        "pares": len(v) - 1,
        "repetidos": int(iguais.sum()),
        "taxa": float(iguais.mean() * 100),
        "maior_sequencia": int(maior),
        "anos_repetidos": anos_rep,
    }


def taxa_repeticao_estadual(df: pd.DataFrame) -> float:
    rep = tot = 0
    for _, d in df.groupby("municipio"):
        v = d.sort_values("ano")[ALVO].values
        if len(v) < 2:
            continue
        rep += int((np.diff(v) == 0).sum())
        tot += len(v) - 1
    return rep / tot * 100 if tot else 0.0
