# Revisão sistemática — atualização de dezembro de 2026

Esta pasta guarda a versão da revisão usada no artigo do V Simpósio
Internacional do NDAE (Tucuruí, 2026). Ela **não substitui** a codificação
original (`../codificacao_53_estudos.csv`), que continua sendo a base da
dissertação, dos slides da defesa e do artigo do ERAMIA, já submetido.

## O que mudou

Em dezembro de 2026 a revisão ganhou quatro etapas:

1. **Busca suplementar** em SciELO, BDTD e periódicos nacionais: 7 registros.
   Um foi incluído, Pereira, Beker e Schmoeller (2024). Dois foram excluídos
   pelos critérios e quatro são teses e dissertações, que ficaram fora por
   serem literatura cinzenta (`busca_suplementar.csv`).
2. **Leitura integral** de 20 dos 53 incluídos, sorteados com estratificação
   por ano. Um deles, Karuna et al. (2021), foi excluído porque modela só milho.
   A planilha dessa leitura não foi encontrada.
3. **Segunda codificação da seleção**, cega, nos 70 estudos triados: acordo em
   52 dos 70 (74%), kappa de Cohen de 0,47. Cinco estudos saíram por erros da
   seleção visíveis no próprio resumo (seção abaixo).
4. **Leitura integral dos 48** que restaram, no lugar da amostra de 20. Quatro
   estudos não confirmaram a inclusão no texto completo e saíram (seção abaixo).

O total passa a 44 (`alteracoes.csv`):

| | Original | Dezembro de 2026 |
|---|---|---|
| Avaliados pelo resumo integral | 70 | 77 (70 + 7 da busca suplementar) |
| Excluídos | 17 | 33 (17 + 1 na leitura integral da amostra + 5 na segunda codificação + 4 na leitura integral dos 48 + 6 da busca suplementar) |
| Incluídos | 53 | 44 |
| Estudos de 2021 / 2023 / 2024 | 7 / 10 / 15 | 3 / 8 / 12 |
| Redes recorrentes / convolucionais / Transformer | 42% / 38% / 17% | 43% / 39% / 18% |
| Random Forest / XGBoost / SVR / regressão linear | 34% / 17% / 19% / 17% | 43% / 23% / 20% / 20% |
| Redes rasas (MLP) | 19% | 14% |
| Climáticas / manejo / índices espectrais / solo | 43% / 32% / 30% / 23% | 45% / 34% / 34% / 23% |
| MODIS / Sentinel / Google Earth Engine | 21% / 21% / 9% | 25% / 23% / 11% |
| RMSE / R² / MAE | 34% / 25% / 19% | 41% / 30% / 23% |
| R² do melhor modelo informado | 16 estudos | 15 estudos (mediana 0,79) |

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `alteracoes.csv` | Os 10 estudos que saem e o que entra, com a etapa e o motivo |
| `codificacao_inclusoes.csv` | A codificação do estudo incluído, nas colunas da codificação original |
| `resumos_inclusoes.json` | O título e o resumo do estudo incluído, em português e em inglês (CC BY 4.0) |
| `busca_suplementar.csv` | Os 7 registros da busca suplementar, o destino e o endereço de cada um |
| `resultados.json` | O fluxo, os resultados agregados de cada etapa (os de dezembro como histórico) e os casos que o artigo nomeia |
| `codifica_dez2026.py` | Aplica as alterações à codificação original e confere tudo contra o artigo |
| `codificacao_dez2026.csv` | A codificação dos 44 na versão de dezembro, gerada pelo script |
| `segunda_codificacao_protocolo.md` | Como a segunda codificação cega dos 70 foi feita |
| `segunda_codificacao_70.csv` | A decisão original e a da segunda codificação, com critério e justificativa, para cada um dos 70 |
| `concordancia_selecao.py` | Recalcula o acordo e o kappa e confere com `resultados.json` |
| `leitura_integral_protocolo.md` | Protocolo da nova leitura integral dos 48, registrado antes da leitura |
| `lista_textos_completos.csv` | Os 48 estudos com código (E01 a E48) e acesso provável ao texto completo |
| `leitura_integral_48.csv` | A ficha da leitura integral de cada um dos 48, com a localização das evidências no texto |
| `leitura_integral_48.py` | Confere a planilha, recalcula as medidas da leitura integral e confere com `resultados.json` |
| `r2_melhor_modelo.csv` | Os 15 R² do melhor modelo (Figura 3 e Tabela 1), com o trecho de onde vem cada valor e o desenho de validação informado |
| `tabela1_e_geografia.py` | Recalcula a Tabela 1, o resumo da Figura 3 e a cobertura geográfica dos 44, e confere com `resultados.json` |

```
python pesquisa/02_revisao_sistematica/revisao_dez2026/codifica_dez2026.py
python pesquisa/02_revisao_sistematica/revisao_dez2026/concordancia_selecao.py
python pesquisa/02_revisao_sistematica/revisao_dez2026/leitura_integral_48.py
python pesquisa/02_revisao_sistematica/revisao_dez2026/tabela1_e_geografia.py
```

O script codifica o estudo incluído pelas regras de `../03_codifica_estudos.py`,
aplicadas ao título e ao resumo em inglês, e confere a linha da tabela. Depois
recalcula os percentuais das técnicas, variáveis, fontes e métricas, a
distribuição por ano e o fluxo, e sai com erro se algum número não bater com o
artigo. A auditoria de rastreabilidade
(`.github/workflows/auditoria-rastreabilidade.yml`) roda o script a cada
mudança nesta pasta, junto com `concordancia_selecao.py` e
`leitura_integral_48.py`.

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

Essa versão, ainda com 53 estudos, foi substituída no mesmo dia pela de 48 e
depois pela de 44, descritas a seguir.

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
  a produtividade a partir de genótipos de ensaios de soja e do clima. Ele
  saiu depois, na leitura integral dos 48.
- **1 estudo só de milho já excluído na leitura integral:** Karuna et al. (2021).
- **1 estudo excluído na seleção original que a segunda codificação inclui:**
  10.13052/jmm1550-4646.1837.

A dissertação, os slides da defesa e o artigo do ERAMIA usam a seleção
original, com os 53, e não mudam.

## Leitura integral dos 48 (6 de dezembro de 2026)

A planilha da leitura integral de dezembro, com os 20 estudos sorteados, não
foi encontrada. A leitura foi refeita nos 48 estudos do conjunto do artigo do
NDAE, com os textos completos reunidos pelo autor no Google Drive (de acesso
aberto ou pelo Portal de Periódicos CAPES), que não são versionados por terem
direitos autorais. O protocolo foi registrado antes da leitura
(`leitura_integral_protocolo.md`). Cada lote de 6 estudos foi lido por um
agente de inteligência artificial iniciado sem o contexto da revisão, que leu
primeiro só o título e o resumo e depois o texto completo, sem acesso à
codificação por resumo, aos resultados de dezembro nem ao artigo. Os 48 textos
foram obtidos e lidos.

| Medida | Dezembro (amostra de 20) | 6/12/2026 (os 48) |
|---|---|---|
| Técnica principal do resumo igual à do melhor modelo nos resultados | 17 de 20 (85%) | 41 de 43 (95%); 5 resumos não indicam a técnica |
| R² do resumo confirmado no texto completo | 6 de 6 | 12 de 15 (80%) |
| R² só no texto completo | 6 (30%) | 18 (38%) |
| R² em lugar nenhum | 8 (40%) | 15 (31%) |
| Desenho de validação descrito no resumo | — | 11 (23%) |
| Desenho de validação só no texto completo | 14 (70%) | 34 (71%) |
| Desenho de validação em lugar nenhum | — | 3 (6%) |
| Estudos com algum problema no R² ou na validação | — | 23 (48%) |

**Técnica diferente:** 10.1117/1.jrs.12.026029, cujo resumo recomenda o Random
Forest, pelo tempo de computação, mas cujo menor erro é do gradient boosting
(GBM); e Gharakhanlou e Perez (2024), cujo resumo dá o XGBoost como melhor,
mas na soja, no teste, o GBM tem menor RMSE e maior R².

**R² do resumo não confirmado:** 10.1109/igarss39084.2020.9324027, cujo
resumo diz "R² acima de 0,8" e cujos resultados só trazem o MAPE; Batistella
et al. (2023), em que resumo e resultados trocam os R² de MODIS (0,63) e MSI
(0,60); e 10.1002/agj2.21473, cujo resumo dá uma faixa (de 0,26 a mais de
0,70) que não corresponde a um modelo e a um conjunto.

**Desenho de validação:** divisão temporal em 19, divisão aleatória em treino e
teste em 13, divisão espacial em 5, validação cruzada aleatória em 5, um ano
deixado de fora em 3 e nenhum desenho descrito em 3. Os três maiores R² entre
os estudos brasileiros vêm de desenhos que misturam safras no treino e no
teste: 0,88 e 0,81 no MATOPIBA, com validação cruzada aleatória
(10.1002/agj2.20729 e 10.1002/jsfa.11713), e 0,81 no Paraná, com divisão
aleatória de 10.906 observações de 47 municípios em 15 safras (Pereira; Beker;
Schmoeller, 2024).

**Quatro estudos não confirmam a inclusão no texto completo:**

| DOI | Motivo |
|---|---|
| 10.1371/journal.pone.0252402 | Melhoramento genético: genótipos dos ensaios Uniform Soybean Tests (o caso limítrofe da segunda codificação) |
| 10.1007/s43621-024-00254-x | Sem resultado para a soja: classificação num conjunto de várias culturas, só com acurácia |
| 10.1109/igarss53475.2024.10641426 | Sem métrica da estimativa: avalia só métodos de explicabilidade (XAI) de uma CNN |
| 10.18011/bioeng.2024.v18.1211 | Parcela experimental com 16 cultivares, com medidas nas plantas e SPAD (sensor proximal) |

Os quatro saíram do conjunto do artigo do NDAE, que passa a 44. Nenhum deles
informa o R² no resumo, então a Figura 3 e a Tabela 1 do artigo não mudam. As
medidas acima são sobre os 48 lidos, como registrado no protocolo.

As categorias de técnica de modelos com atenção variaram entre os lotes (por
exemplo, LSTM com atenção como `Recorrentes` num lote e `Recorrentes+Transformer`
em outro), mas cada estudo foi codificado da mesma forma no resumo e nos
resultados, e a comparação não muda. As dúvidas do codificador estão na coluna
`observacao`.

**O DOI de Patel e Bunkar (2025) está certo.** O codificador anotou em
`observacao` que o PDF imprime 10.54386/jam.v27i2.2917, e não o ...2971 do
registro da OpenAlex usado na revisão. A consulta de 7/12/2026 à Crossref e ao
doi.org, feita pelo workflow `le-documentos-publicos.yml` (URLs em
`pesquisa/07_referencias/documentos_publicos.txt`), mostra que o 2971 resolve
para o artigo de Patel e Bunkar (J. Agrometeorol. 27(2):227–229) e que o 2917 é
outro artigo do mesmo número (tendência de chuva e temperatura no vale de
Nubra, Ladakh, p. 221–226). O erro está no PDF; nada muda na revisão.

## Tabela 1, Figura 3 e cobertura geográfica (10 de dezembro de 2026)

Os 15 valores de R² da Figura 3 e o desenho de validação de cada um, que
agrupa a Tabela 1, estavam só no script das figuras, fora do repositório.
Agora ficam em `r2_melhor_modelo.csv`, com o trecho do resumo (ou do texto
completo, para Wang et al., 2024) de onde vem cada número. `tabela1_e_geografia.py`
recalcula a tabela e a figura.

**A conferência achou um estudo no grupo errado.** O resumo de Fathi et al.
(2023), o 3D-ResNet-BiLSTM com R² de 0,791, diz que os modelos foram treinados
com 2019 e 2020 e avaliados em 2021. É, portanto, avaliação em ano não visto, e
não desenho não informado. A versão do artigo enviada em 9/12/2026 o pôs em
"não informado". A Tabela 1 correta é:

| Desenho de validação informado no resumo | n | R²: faixa | R²: mediana |
|---|---|---|---|
| Não informado | 6 | 0,63–0,88 | 0,73 |
| Conjunto de teste | 3 | 0,71–0,96 | 0,81 |
| Validação cruzada | 3 | 0,79–0,87 | 0,81 |
| Anos não vistos | 2 | 0,79–0,82 | 0,81 |
| Transferência entre regiões | 1 | 0,67 | 0,67 |
| Total | 15 | 0,63–0,96 | 0,79 |

O total, a faixa e a mediana geral não mudam, e a Figura 3 também não.

**Cobertura geográfica.** A frase "18 dos 44 estudos tratam só dos Estados
Unidos" vinha de uma codificação por resumo que não foi versionada: era o "19
dos 53" da versão original menos um estudo retirado, e não pode ser refeita. A
leitura do texto completo, versionada na coluna `pais` de
`leitura_integral_48.csv`, dá **22 só dos EUA**, 3 que comparam os EUA com o
Brasil, a Índia ou o Uruguai, **6 só do Brasil** (3 no Paraná, 1 em Goiás e 2
no MATOPIBA) e 13 de outros países ou sem país informado. O Brasil aparece em 8
estudos, contando a comparação com os EUA e o estudo global.

## O que ainda não está aqui

- **A planilha da leitura integral de dezembro.** A lista dos 20 estudos lidos
  na íntegra em dezembro, com a recodificação de cada um, não foi encontrada;
  os números de dezembro ficam em `resultados.json` como histórico. A leitura
  foi refeita nos 48 e está versionada (`leitura_integral_48.csv`). A lista da
  segunda codificação de dezembro também não foi encontrada, mas essa etapa foi
  refeita nos 70 e está versionada.
- **Uma identificação da busca suplementar é provável, não certa.** O
  registro de Crusiol et al. (2023) achado é um resumo expandido em anais da
  Embrapa Soja, não um artigo; o desfecho (excluído, parcela com drone) não
  muda. A de Guimarães foi confirmada: o PDF guardado na busca é o exemplar de
  defesa da dissertação, de novembro de 2019, depositada com DOI em 2020.

## Uso de inteligência artificial

A leitura integral dos 48 e a segunda codificação da seleção foram feitas por
inteligência artificial, sem um segundo revisor humano.
