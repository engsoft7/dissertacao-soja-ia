# Revisão sistemática — atualização de dezembro de 2026

Esta pasta guarda a versão da revisão usada no artigo do V Simpósio
Internacional do NDAE (Tucuruí, 2026). Ela **não substitui** a codificação
original (`../codificacao_53_estudos.csv`), que continua sendo a base da
dissertação, dos slides da defesa e do artigo do ERAMIA, já submetido.

## O que mudou

Em dezembro de 2026 a revisão ganhou três etapas:

1. **Busca suplementar** em SciELO, BDTD e periódicos nacionais: 7 registros.
   Um foi incluído, Pereira, Beker e Schmoeller (2024). Dois foram excluídos
   pelos critérios e quatro são teses, que ficaram fora por serem literatura
   cinzenta (`busca_suplementar.csv`).
2. **Leitura integral** de 20 dos 53 incluídos, sorteados com estratificação
   por ano. Um deles, Karuna et al. (2021), foi excluído porque modela só milho.
3. **Segunda codificação da seleção**, independente, em 20 dos 70 estudos
   triados: acordo em 18 dos 20 (90%), kappa de Cohen de 0,74.

O total continua 53 (`alteracoes.csv`):

| | Original | Dezembro de 2026 |
|---|---|---|
| Avaliados pelo resumo integral | 70 | 77 (70 + 7 da busca suplementar) |
| Excluídos | 17 | 24 (17 + 1 na leitura integral + 6 da busca suplementar) |
| Incluídos | 53 | 53 |
| Estudos de 2021 / 2024 | 7 / 15 | 6 / 16 |
| Redes recorrentes / convolucionais | 42% / 38% | 40% / 36% |
| Random Forest / XGBoost / regressão linear | 34% / 17% / 17% | 36% / 19% / 19% |
| Redes rasas (MLP) | 19% | 17% |
| Solo | 23% | 21% |
| RMSE / R² | 34% / 25% | 36% / 26% |

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `alteracoes.csv` | O estudo que sai e o que entra, com a etapa e o motivo |
| `codificacao_inclusoes.csv` | A codificação do estudo incluído, nas colunas da codificação original |
| `busca_suplementar.csv` | Os 7 registros da busca suplementar e o destino de cada um |
| `resultados.json` | O fluxo, os resultados agregados das duas amostras e os casos que o artigo nomeia |
| `codifica_dez2026.py` | Aplica a troca à codificação original e confere tudo contra o artigo |
| `codificacao_53_estudos_dez2026.csv` | A codificação dos 53 na versão de dezembro, gerada pelo script |

```
python pesquisa/02_revisao_sistematica/revisao_dez2026/codifica_dez2026.py
```

O script recalcula os percentuais da Figura 2, a distribuição por ano e o
fluxo, e sai com erro se algum número não bater com o artigo. A auditoria de
rastreabilidade (`.github/workflows/auditoria-rastreabilidade.yml`) roda o
script a cada mudança nesta pasta.

## O que ainda não está aqui

- **A codificação de Pereira et al. (2024) foi reconstruída, não lida do
  resumo.** Com os outros 52 estudos fixos, cada coluna admite um único valor
  que reproduz o percentual publicado no artigo, e o script confere isso coluna
  a coluna: Random Forest, XGBoost, regressão linear, variáveis climáticas,
  RMSE e R² valem 1; o resto vale 0. Falta versionar o resumo do estudo e
  confirmar a linha pelas regras de `../03_codifica_estudos.py`.
- **As planilhas estudo a estudo das duas amostras.** O repositório guarda os
  resultados agregados e os casos nomeados no artigo (`resultados.json`), mas
  não a lista dos 20 estudos lidos na íntegra, com a recodificação de cada um,
  nem a dos 20 da segunda codificação. Sem elas, o acordo de 17 em 20, os
  percentuais de omissão e o kappa de 0,74 não podem ser recalculados a partir
  do repositório.
- **Os identificadores dos registros 2 a 7 da busca suplementar** (DOI ou
  endereço no repositório institucional).

## Uso de inteligência artificial

A recodificação pela leitura integral e a segunda codificação da seleção foram
feitas por inteligência artificial, sem um segundo revisor humano. A amostra é
pequena e o intervalo de confiança dos percentuais, largo.
