# Revisão sistemática — atualização de dezembro de 2026

Esta pasta guarda a versão da revisão usada no artigo do V Simpósio
Internacional do NDAE (Tucuruí, 2026). Ela **não substitui** a codificação
original (`../codificacao_53_estudos.csv`), que continua sendo a base da
dissertação, dos slides da defesa e do artigo do ERAMIA, já submetido.

## O que mudou

Em dezembro de 2026 a revisão ganhou três etapas:

1. **Busca suplementar** em SciELO, BDTD e periódicos nacionais: 7 registros.
   Um foi incluído, Pereira, Beker e Schmoeller (2024). Dois foram excluídos
   pelos critérios e quatro são teses e dissertações, que ficaram fora por
   serem literatura cinzenta (`busca_suplementar.csv`).
2. **Leitura integral** de 20 dos 53 incluídos, sorteados com estratificação
   por ano. Um deles, Karuna et al. (2021), foi excluído porque modela só milho.
3. **Segunda codificação da seleção**, cega, nos 70 estudos triados: acordo em
   52 dos 70 (74%), kappa de Cohen de 0,47. Cinco estudos saíram por erros da
   seleção visíveis no próprio resumo (seção abaixo).

O total passa a 48 (`alteracoes.csv`):

| | Original | Dezembro de 2026 |
|---|---|---|
| Avaliados pelo resumo integral | 70 | 77 (70 + 7 da busca suplementar) |
| Excluídos | 17 | 29 (17 + 1 na leitura integral + 5 na segunda codificação + 6 da busca suplementar) |
| Incluídos | 53 | 48 |
| Estudos de 2021 / 2023 / 2024 | 7 / 10 / 15 | 4 / 8 / 15 |
| Redes recorrentes / convolucionais / Transformer | 42% / 38% / 17% | 42% / 38% / 19% |
| Random Forest / XGBoost / SVR / regressão linear | 34% / 17% / 19% / 17% | 40% / 21% / 21% / 21% |
| Redes rasas (MLP) | 19% | 17% |
| Climáticas / manejo / índices espectrais / solo | 43% / 32% / 30% / 23% | 46% / 33% / 31% / 21% |
| MODIS / Sentinel / Google Earth Engine | 21% / 21% / 9% | 23% / 23% / 10% |
| RMSE / R² / MAE | 34% / 25% / 19% | 38% / 27% / 21% |
| R² do melhor modelo informado | 16 estudos | 15 estudos (mediana 0,79) |

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `alteracoes.csv` | Os 6 estudos que saem e o que entra, com a etapa e o motivo |
| `codificacao_inclusoes.csv` | A codificação do estudo incluído, nas colunas da codificação original |
| `resumos_inclusoes.json` | O título e o resumo do estudo incluído, em português e em inglês (CC BY 4.0) |
| `busca_suplementar.csv` | Os 7 registros da busca suplementar, o destino e o endereço de cada um |
| `resultados.json` | O fluxo, os resultados agregados das duas amostras e os casos que o artigo nomeia |
| `codifica_dez2026.py` | Aplica as alterações à codificação original e confere tudo contra o artigo |
| `codificacao_dez2026.csv` | A codificação dos 48 na versão de dezembro, gerada pelo script |
| `segunda_codificacao_protocolo.md` | Como a segunda codificação cega dos 70 foi feita |
| `segunda_codificacao_70.csv` | A decisão original e a da segunda codificação, com critério e justificativa, para cada um dos 70 |
| `concordancia_selecao.py` | Recalcula o acordo e o kappa e confere com `resultados.json` |
| `leitura_integral_protocolo.md` | Protocolo da nova leitura integral dos 48, registrado antes da leitura |
| `lista_textos_completos.csv` | Os 48 estudos com código (E01 a E48) e acesso provável ao texto completo |

```
python pesquisa/02_revisao_sistematica/revisao_dez2026/codifica_dez2026.py
python pesquisa/02_revisao_sistematica/revisao_dez2026/concordancia_selecao.py
```

O script codifica o estudo incluído pelas regras de `../03_codifica_estudos.py`,
aplicadas ao título e ao resumo em inglês, e confere a linha da tabela. Depois
recalcula os percentuais das técnicas, variáveis, fontes e métricas, a
distribuição por ano e o fluxo, e sai com erro se algum número não bater com o
artigo. A auditoria de rastreabilidade
(`.github/workflows/auditoria-rastreabilidade.yml`) roda o script a cada
mudança nesta pasta, junto com `concordancia_selecao.py`.

## Correção de 6 de dezembro de 2026

A primeira versão desta pasta reconstruiu a linha de Pereira et al. (2024) a
partir dos percentuais impressos no artigo. Com o resumo em mãos
(`resumos_inclusoes.json`), as regras do `03` divergiram dela em duas colunas:

- **RMSE vale 0.** O resumo só informa o R²; o RMSE aparece apenas na seção de
  métodos.
- **Manejo vale 1.** O padrão `management` casa com "agricultural management",
  que no resumo é a finalidade do estudo, não uma variável. É um falso
  positivo da regra, mas ela vale igual para os 53, então fica como está.

A primeira codificação tinha lido o estudo além do resumo, contra o método que o
artigo descreve. A linha passou a seguir as regras, e o artigo do NDAE foi
corrigido: RMSE de 36% para 34% (resumo, abstract e seção 3) e manejo de 30%
para 32% (seção 3). Os dois voltam a ser iguais aos da codificação original,
porque o estudo excluído, Karuna et al. (2021), também tinha manejo 1 e RMSE 0.

Essa versão, ainda com 53 estudos, foi substituída no mesmo dia pela de 48,
descrita a seguir.

## Segunda codificação cega dos 70 triados (6 de dezembro de 2026)

A lista dos 20 estudos da segunda codificação de dezembro (acordo de 18 em 20,
kappa de 0,74, publicados na primeira versão do artigo) não foi encontrada.
Para que o acordo possa ser recalculado a partir do repositório, a segunda
codificação foi refeita nos 70 estudos triados por um agente de inteligência
artificial iniciado sem o contexto da revisão, que recebeu só título, ano,
veículo e resumo, sem a decisão original (`segunda_codificacao_protocolo.md`).

| | Segunda: inclui | Segunda: exclui |
|---|---|---|
| Original: incluído | 36 | 17 |
| Original: excluído | 1 | 16 |

Acordo em 52 dos 70 (74%), kappa de Cohen de 0,47 (concordância moderada).
Das 18 discordâncias, 5 são erros da seleção visíveis no próprio resumo, e
esses estudos saíram do conjunto:

| DOI | Motivo |
|---|---|
| 10.61463/ijset.icmmsa-2023.101 | Versão em congresso de Khan et al. (2023), já incluído pela versão em periódico; sem resumo |
| 10.1109/icot54518.2021.9680618 | Modela só milho |
| 10.3389/fpls.2022.1096619 | Sensor proximal: contagem de vagens por planta com YOLOv5 |
| 10.3390/rs13132555 | Melhoramento genético: fenotipagem hiperespectral |
| 10.4025/actasciagron.v46i1.67040 | Sensor proximal: fotos de smartphone |

As outras 13 dependem da interpretação dos critérios e ficaram como estavam:

- **10 por escala:** 7 estudos em talhão e 3 experimentos de campo, sem VANT
  nem sensor proximal. O Quadro 3 da dissertação exige escala regional, mas a
  seleção original e o artigo do NDAE aceitam talhão com satélite.
- **1 caso limítrofe de melhoramento:** 10.1371/journal.pone.0252402, que prevê
  a produtividade a partir de genótipos de ensaios de soja e do clima.
- **1 estudo só de milho já excluído na leitura integral:** Karuna et al. (2021).
- **1 estudo excluído na seleção original que a segunda codificação inclui:**
  10.13052/jmm1550-4646.1837.

A dissertação, os slides da defesa e o artigo do ERAMIA usam a seleção
original, com os 53, e não mudam.

## O que ainda não está aqui

- **A planilha estudo a estudo da leitura integral.** O repositório guarda os
  resultados agregados e os casos nomeados no artigo (`resultados.json`), mas
  não a lista dos 20 estudos lidos na íntegra, com a recodificação de cada um.
  Sem ela, o acordo de 17 em 20 e os percentuais de omissão não podem ser
  recalculados a partir do repositório. A leitura integral será refeita nos
  48 (`leitura_integral_protocolo.md`) assim que os textos completos forem
  reunidos. A lista da segunda codificação de dezembro também não foi
  encontrada, mas essa etapa foi refeita nos 70 e está versionada.
- **Uma identificação da busca suplementar é provável, não certa.** O
  registro de Crusiol et al. (2023) achado é um resumo expandido em anais da
  Embrapa Soja, não um artigo; o desfecho (excluído, parcela com drone) não
  muda. A de Guimarães foi confirmada: o PDF guardado na busca é o exemplar de
  defesa da dissertação, de novembro de 2019, depositada com DOI em 2020.

## Uso de inteligência artificial

A recodificação pela leitura integral e a segunda codificação da seleção foram
feitas por inteligência artificial, sem um segundo revisor humano. A amostra da
leitura integral é pequena e o intervalo de confiança dos percentuais, largo.
